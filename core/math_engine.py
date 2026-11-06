import math
import re

from core.enums import AngleMode, MathFunction


class MathEngine:
    """
    Purpose: The core computational brain. Receives clean, validated lists of tokens
    and applies mathematical rules to return a final numerical answer.
    """

    RESULT_EPSILON = 1e-12

    def __init__(self) -> None:
        self.current_result: float = 0.0
        self.angle_mode: AngleMode = AngleMode.DEGREE  # Default to degrees

    def evaluate(self, token_list: list[str]) -> float:
        """
        Purpose: The master coordinator for a calculation. Routes operations to PEMDAS, basic arithmetic, and trig[cite: 21].
        Inputs: token_list (list[str]) - The parsed mathematical expression.
        Outputs: float - The final calculated result[cite: 15].
        Side Effects: *UPDATED* Updates `self.current_result` with the final calculated answer before returning it[cite: 19, 22].
        How to Handle: *UPDATED* Use recursion or a stack to find and evaluate the deepest nested parentheses first. Substitute mathematical constants ('π', 'e') with `math.pi` and `math.e`. Evaluate all unary functions (trig, log, roots) on their adjacent values, pass the flattened list to `apply_pemdas()`, save the final output to `self.current_result`, and return the float[cite: 19, 22].
        """
        """
        Evaluates a complete expression received from ExpressionParser.

        Handles:
        - Nested parentheses.
        - Function calls such as sin(30).
        - Mathematical constants π and e.
        - PEMDAS.
        - Updating current_result.
        """

        if not token_list:
            raise ValueError("Cannot evaluate an empty expression.")

        tokens = token_list.copy()

        # Normalize function tokens.
        # ExpressionParser may provide "sin(" as one token.
        functions = {function.value for function in MathFunction}

        normalized = []

        for token in tokens:
            if token.endswith("(") and token[:-1] in functions:
                normalized.extend([token[:-1], "("])
            else:
                normalized.extend(self._split_constant_token(token))

        tokens = self._insert_implicit_multiplication(normalized, functions)

        # Replace mathematical constants.
        constants = {"π": math.pi, "e": math.e}

        # Process parentheses from the innermost expression outward.
        while "(" in tokens or ")" in tokens:
            if ")" not in tokens:
                raise ValueError("Mismatched parentheses: missing closing parenthesis.")

            close_index = tokens.index(")")

            open_index = None

            for i in range(close_index - 1, -1, -1):
                if tokens[i] == "(":
                    open_index = i
                    break

            if open_index is None:
                raise ValueError(
                    "Mismatched parentheses: unexpected closing parenthesis."
                )

            # Extract the expression inside the parentheses.
            inner_tokens = tokens[open_index + 1 : close_index]

            if not inner_tokens:
                raise ValueError("Empty parentheses are not allowed.")

            # Convert constants inside the expression.
            inner_tokens = [
                str(constants[token]) if token in constants else token
                for token in inner_tokens
            ]

            # Evaluate the expression inside the parentheses.
            inner_result = self.apply_pemdas(inner_tokens)

            # Check whether the parentheses belong to a function.
            function_index = open_index - 1

            if function_index >= 0 and tokens[function_index] in functions:
                function = tokens[function_index]

                function = MathFunction(function)

                if function in {
                    MathFunction.SIN,
                    MathFunction.COS,
                    MathFunction.TAN,
                    MathFunction.ASIN,
                    MathFunction.ACOS,
                    MathFunction.ATAN,
                }:
                    result = self.execute_trig(function, inner_result)

                elif function in {
                    MathFunction.LN,
                    MathFunction.LOG,
                    MathFunction.EXPONENTIAL,
                }:
                    result = self.execute_log_exp(function, inner_result)

                else:
                    result = self.execute_power_root(function, inner_result)

                # Replace function and parentheses with the result.
                tokens[function_index : close_index + 1] = [str(result)]

            else:
                # Replace ordinary parentheses with their result.
                tokens[open_index : close_index + 1] = [str(inner_result)]

        # Replace constants outside parentheses.
        tokens = [
            str(constants[token]) if token in constants else token for token in tokens
        ]

        # Evaluate the remaining expression.
        final_result = self.apply_pemdas(tokens)
        if abs(final_result) <= self.RESULT_EPSILON:
            final_result = 0.0

        # Save the result for chained calculations.
        self.current_result = final_result

        return final_result

    @staticmethod
    def _split_constant_token(token: str) -> list[str]:
        original_token = token
        if token in {"π", "e"}:
            return [token]

        try:
            float(token)
        except ValueError:
            pass
        else:
            return [token]

        sign = []
        if token.startswith(("+", "-")):
            sign = [token[0]]
            token = token[1:]

        parts = re.findall(r"\d+(?:\.\d*)?|\.\d+|[πe]", token)
        if not parts or "".join(parts) != token:
            return [original_token]

        return sign + parts

    @staticmethod
    def _insert_implicit_multiplication(
        tokens: list[str], functions: set[str]
    ) -> list[str]:
        def is_number(token: str) -> bool:
            try:
                float(token)
            except ValueError:
                return False
            return True

        def ends_operand(token: str) -> bool:
            return token in {"π", "e", ")"} or is_number(token)

        def starts_operand(token: str) -> bool:
            return token in {"π", "e", "("} or token in functions or is_number(token)

        result = []
        for token in tokens:
            if result and ends_operand(result[-1]) and starts_operand(token):
                result.append("*")
            result.append(token)
        return result

    def apply_pemdas(self, tokens: list[str]) -> float:
        """
        Purpose: Enforces the correct mathematical order of operations[cite: 20].
        Inputs: tokens (list[str]) - A bracket-free mathematical expression.
        Outputs: float - The evaluated result[cite: 15].
        How to Handle: *UPDATED* Scan the list for Exponents ('^') first and resolve them. Then perform all multiplication and division. Finally, perform addition and subtraction.
        """
        """
        Evaluates a bracket-free mathematical expression using PEMDAS.

        Supports:
        - Addition and subtraction.
        - Multiplication and division.
        - Exponentiation (right-associative).
        - Unary positive and negative signs.
        - Negative numerical tokens.
        """

        if not tokens:
            raise ValueError("Empty mathematical expression.")

        tokens = tokens.copy()
        position = 0

        precedence = {"+": 1, "-": 1, "*": 2, "/": 2, "^": 3}

        def parse_expression(min_precedence: int = 0) -> float:
            nonlocal position

            if position >= len(tokens):
                raise ValueError("Unexpected end of expression.")

            token = tokens[position]

            # Handle unary operators.
            if token in ("+", "-"):
                position += 1
                operand = parse_expression(3)

                left = -operand if token == "-" else operand

            else:
                try:
                    left = float(token)
                except ValueError as err:
                    if token == "π":
                        left = math.pi
                    elif token == "e":
                        left = math.e
                    else:
                        raise ValueError(f"Invalid number: {token}") from err

                position += 1

            # Process binary operators.
            while position < len(tokens):
                operator = tokens[position]

                if operator not in precedence:
                    raise ValueError(f"Unexpected token: {operator}")

                current_precedence = precedence[operator]

                if current_precedence < min_precedence:
                    break

                position += 1

                next_precedence = (
                    current_precedence if operator == "^" else current_precedence + 1
                )

                right = parse_expression(next_precedence)

                if operator == "^":
                    left = left**right
                else:
                    left = self.execute_arithmetic(operator, left, right)

            return left

        result = parse_expression()

        if position != len(tokens):
            raise ValueError(f"Unexpected token: {tokens[position]}")

        return float(result)

    def set_angle_mode(self, mode: AngleMode) -> None:
        """
        Purpose: Updates the engine's trigonometric calculation mode.
        Inputs: mode (AngleMode) - DEG or RAD.
        Outputs: None
        Side Effects: Updates the internal `self.angle_mode` variable.
        """
        self.angle_mode = mode

    def execute_trig(self, func: MathFunction, val: float) -> float:
        """
        Purpose: Calculates sine, cosine, tangent, and their inverses.
        Inputs:
            - func (MathFunction): The trigonometric function to evaluate.
            - val (float): The numerical input.
        Outputs: float - The evaluated trig result.
        How to Handle: Check `self.angle_mode`. If DEG, convert `val` to radians using `math.radians()` before calling Python's `math.sin()` or `math.cos()`.
        Edge/Base Cases:
        - Tan(90) in degrees (undefined).
        - Domain errors for inverse trig functions (e.g., asin(2)).
        """
        if func in {MathFunction.SIN, MathFunction.COS, MathFunction.TAN}:
            angle = math.radians(val) if self.angle_mode == AngleMode.DEGREE else val

            if func == MathFunction.SIN:
                result = math.sin(angle)
            elif func == MathFunction.COS:
                result = math.cos(angle)
            else:
                if abs(math.cos(angle)) < self.RESULT_EPSILON:
                    raise ValueError("tan is undefined")
                result = math.tan(angle)
            return 0.0 if abs(result) <= self.RESULT_EPSILON else result

        if func in {MathFunction.ASIN, MathFunction.ACOS, MathFunction.ATAN}:
            if func in {MathFunction.ASIN, MathFunction.ACOS} and not -1 <= val <= 1:
                raise ValueError("Invalid input")

            if func == MathFunction.ASIN:
                result = math.asin(val)
            elif func == MathFunction.ACOS:
                result = math.acos(val)
            else:
                result = math.atan(val)

            if self.angle_mode == AngleMode.DEGREE:
                result = math.degrees(result)
            return result

        raise ValueError("Invalid operation")

    def execute_arithmetic(self, op: str, a: float, b: float) -> float:
        """
        Purpose: Handles standard binary operations.
        Inputs:
            - op (str): The operator ('+', '-', '*', '/').
            - a (float): Left operand.
            - b (float): Right operand.
        Outputs: float - The calculated result.
        Edge/Base Cases:
        - If `op` is '/' and `b` is 0.0, this MUST raise a `ZeroDivisionError` so the ErrorHandler can intercept it.
        """
        if op == "+":
            return a + b

        elif op == "-":
            return a - b

        elif op == "*":
            return a * b

        elif op == "/":
            if b == 0:
                raise ZeroDivisionError("Cannot divide by zero.")
            return a / b

        else:
            raise ValueError(f"Unsupported operator: {op}")

    def execute_log_exp(self, func: MathFunction, val: float) -> float:
        """
        Purpose: Evaluates natural logarithms, base-10 logarithms, and exponentials.
        Inputs:
            - func (MathFunction): The logarithmic or exponential function.
            - val (float): The numerical input.
        Outputs: float - The calculated result.
        Edge/Base Cases:
        - Logarithms of zero or negative numbers must raise a ValueError/DomainError to be caught by the ErrorHandler.
        """
        if func in {MathFunction.LN, MathFunction.LOG} and val <= 0:
            raise ValueError("Domain error: Logarithm of zero or negative number")

        if func == MathFunction.LN:
            return math.log(val)
        elif func == MathFunction.LOG:
            return math.log10(val)
        elif func == MathFunction.EXPONENTIAL:
            return math.exp(val)

        raise ValueError("Invalid operation")

    def execute_power_root(self, func: MathFunction, val: float) -> float:
        """
        Purpose: Evaluates unary powers, roots, and inverse operations.
        Inputs:
            - func (MathFunction): The power, root, or reciprocal function.
            - val (float): The numerical input.
        Outputs: float - The calculated result.
        Edge/Base Cases:
        - Square root of a negative number (must raise a DomainError).
        - 1/x when x is 0 (must raise a ZeroDivisionError).
        """
        if func == MathFunction.SQUARE:
            return val**2
        elif func == MathFunction.CUBE:
            return val**3
        elif func == MathFunction.RECIPROCAL:
            if val == 0:
                raise ZeroDivisionError("Cannot divide by zero")
            return 1 / val
        elif func in {
            MathFunction.SQRT,
            MathFunction.ROOT_SYMBOL,
            MathFunction.ROOT_X,
        }:
            if val < 0:
                raise ValueError("Domain error: Square root of a negative number")
            return math.sqrt(val)

        raise ValueError("Invalid operation")
