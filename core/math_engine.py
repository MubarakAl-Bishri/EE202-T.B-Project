"""Evaluate calculator expressions and supported mathematical functions."""

import math
import re

from core.enums import AngleMode, MathFunction


class MathEngine:
    """
    Purpose: Evaluate tokenized mathematical expressions and function calls.
    Inputs: None.
    Outputs: MathEngine - An engine initialized in degree mode.
    Side Effects: Stores the latest calculation result and current angle mode.
    How to Handle: Validate expression tokens before calling `evaluate`.
    Edge/Base Cases: Invalid syntax and unsupported operations raise exceptions.
    """

    # Treat floating-point noise smaller than this threshold as zero.
    RESULT_EPSILON = 1e-12

    def __init__(self) -> None:
        """Initialize the result state and default angle mode.

        Inputs: None.
        Outputs: None.
        Side Effects: Sets the current result to zero and angle mode to degrees.
        How to Handle: Change the angle mode with `set_angle_mode` when needed.
        Edge/Base Cases: None.
        """
        self._current_result: float = 0.0
        # Calculator trigonometric buttons use degrees unless the user selects radians.
        self._angle_mode: AngleMode = AngleMode.DEGREE  # Default to degrees

    @property
    def current_result(self) -> float:
        """Return the most recent successful calculation result."""
        return self._current_result

    @property
    def angle_mode(self) -> AngleMode:
        """Return the angle mode used for trigonometric calculations."""
        return self._angle_mode

    def evaluate(self, token_list: list[str]) -> float:
        """
        Purpose: Evaluate a complete tokenized expression.
        Inputs: token_list (list[str]) - The parsed mathematical expression.
        Outputs: float - The final numerical result.
        Side Effects: Updates `self.current_result` after successful evaluation.
        How to Handle: Normalize functions and constants, insert implicit
            multiplication, evaluate nested parentheses and functions, then pass
            the remaining expression to `apply_pemdas`.
        Edge/Base Cases: Empty expressions, mismatched parentheses, invalid tokens,
            and invalid function domains raise exceptions.
        """
        if not token_list:
            raise ValueError("Cannot evaluate an empty expression.")

        # Normalize a private copy so caller-owned parser tokens remain unchanged.
        tokens = token_list.copy()

        # Normalize function tokens.
        # ExpressionParser may provide "sin(" as one token.
        # Build the supported function set once for normalization and call detection.
        functions = {function.value for function in MathFunction}

        normalized = []

        for token in tokens:
            # The parser stores a function and its opening parenthesis as one token;
            # split them here so the evaluator can process parenthesis nesting.
            if token.endswith("(") and token[:-1] in functions:
                normalized.extend([token[:-1], "("])
            else:
                # Constants may be joined to digits in a single parser token.
                normalized.extend(self._split_constant_token(token))

        # Make products such as 2π or 3(4) explicit for the arithmetic parser.
        tokens = self._insert_implicit_multiplication(normalized, functions)

        # Replace mathematical constants.
        # Convert display constants to their Python floating-point values as needed.
        constants = {"π": math.pi, "e": math.e}

        # Process parentheses from the innermost expression outward.
        while "(" in tokens or ")" in tokens:
            if ")" not in tokens:
                raise ValueError("Mismatched parentheses: missing closing parenthesis.")

            # Resolve the leftmost closing parenthesis first, which guarantees
            # that its innermost matching opening parenthesis is evaluated first.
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

            # Replace constants in this subexpression before passing it to PEMDAS.
            inner_tokens = [
                str(constants[token]) if token in constants else token
                for token in inner_tokens
            ]

            # Evaluate the expression inside the parentheses.
            inner_result = self.apply_pemdas(inner_tokens)

            # Check whether the parentheses belong to a function.
            # A function name immediately before '(' owns this parenthesized value.
            function_index = open_index - 1

            if function_index >= 0 and tokens[function_index] in functions:
                # Convert the string name to its enum so dispatch uses known functions.
                function = tokens[function_index]

                function = MathFunction(function)

                # Keep function families routed to their specialized implementations.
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

                # Collapse the complete call so any enclosing expression can proceed.
                tokens[function_index : close_index + 1] = [str(result)]

            else:
                # Plain parentheses only group arithmetic and have no function step.
                tokens[open_index : close_index + 1] = [str(inner_result)]

        # Replace constants outside parentheses.
        # Parentheses are resolved; convert any constants that remain at top level.
        tokens = [
            str(constants[token]) if token in constants else token for token in tokens
        ]

        # Evaluate the remaining expression.
        final_result = self.apply_pemdas(tokens)
        # Remove tiny residuals caused by floating-point approximation (for example
        # cos(90°)) so they display and chain as exact zero.
        if abs(final_result) <= self.RESULT_EPSILON:
            final_result = 0.0

        # Save the result for chained calculations.
        self._current_result = final_result

        return final_result

    @staticmethod
    def _split_constant_token(token: str) -> list[str]:
        """Split concatenated numeric literals and constants into tokens.

        Inputs: token (str) - A token that may combine digits and π/e constants.
        Outputs: list[str] - Separate sign, number, and constant tokens as needed.
        Side Effects: None.
        How to Handle: Preserve valid numeric tokens and split only fully
            recognized constant/numeric sequences.
        Edge/Base Cases: Return the original token when the entire string cannot
            be parsed by the supported pattern.
        """
        # Keep the original value so unsupported patterns can be returned unchanged.
        original_token = token
        if token in {"π", "e"}:
            return [token]

        try:
            # Already-valid numbers need no splitting.
            float(token)
        except ValueError:
            pass
        else:
            return [token]

        # Separate a leading sign before finding any adjacent number/constant pieces.
        sign = []
        if token.startswith(("+", "-")):
            sign = [token[0]]
            token = token[1:]

        # Find numeric and constant fragments, then verify they cover the whole token.
        parts = re.findall(r"\d+(?:\.\d*)?|\.\d+|[πe]", token)
        if not parts or "".join(parts) != token:
            return [original_token]

        return sign + parts

    @staticmethod
    def _insert_implicit_multiplication(
        tokens: list[str], functions: set[str]
    ) -> list[str]:
        """Insert multiplication between adjacent operands and groups.

        Inputs: tokens (list[str]) - Normalized expression tokens.
            functions (set[str]) - Supported function names.
        Outputs: list[str] - Tokens with implicit products made explicit.
        Side Effects: None.
        How to Handle: Add '*' when an operand-ending token precedes an operand
            or function-opening token.
        Edge/Base Cases: Empty and single-token sequences are returned unchanged.
        """

        def is_number(token: str) -> bool:
            """Check whether a token is a float-convertible number."""
            try:
                float(token)
            except ValueError:
                return False
            # Keep the success path explicit so failed conversions return False.
            return True

        def ends_operand(token: str) -> bool:
            """Check whether a token can end an operand."""
            return token in {"π", "e", ")"} or is_number(token)

        def starts_operand(token: str) -> bool:
            """Check whether a token can begin an operand."""
            return token in {"π", "e", "("} or token in functions or is_number(token)

        # Insert '*' only at boundaries where both neighboring tokens are operands.
        result = []
        for token in tokens:
            if result and ends_operand(result[-1]) and starts_operand(token):
                result.append("*")
            result.append(token)
        return result

    def apply_pemdas(self, tokens: list[str]) -> float:
        """
        Purpose: Evaluate an expression without parentheses using operator precedence.
        Inputs: tokens (list[str]) - A bracket-free mathematical expression.
        Outputs: float - The evaluated result.
        Side Effects: None.
        How to Handle: Parse unary signs and binary operators according to
            precedence, with exponentiation treated as right-associative.
        Edge/Base Cases: Empty expressions and unexpected tokens raise ValueError;
            division by zero raises ZeroDivisionError.
        """
        if not tokens:
            raise ValueError("Empty mathematical expression.")

        # Parsing advances this index as operands and operators are consumed.
        tokens = tokens.copy()
        position = 0

        # Larger precedence values bind more tightly; '^' is handled as right-associative.
        precedence = {"+": 1, "-": 1, "*": 2, "/": 2, "^": 3}

        def parse_expression(min_precedence: int = 0) -> float:
            """Parse and evaluate one expression from the current token position.

            Inputs: min_precedence (int) - Minimum operator precedence to consume.
            Outputs: float - The parsed subexpression's result.
            Side Effects: Advances the enclosing parser's token position.
            How to Handle: Recurse for unary operands and binary right operands.
            Edge/Base Cases: Raise ValueError when the token sequence ends early.
            """
            nonlocal position

            if position >= len(tokens):
                raise ValueError("Unexpected end of expression.")

            token = tokens[position]

            # Handle unary operators.
            if token in ("+", "-"):
                # Unary signs bind to the next operand before binary operators.
                position += 1
                operand = parse_expression(3)

                left = -operand if token == "-" else operand

            else:
                try:
                    # Most operands are ordinary numeric literals.
                    left = float(token)
                except ValueError as err:
                    # Resolve named constants only after float conversion fails.
                    if token == "π":
                        left = math.pi
                    elif token == "e":
                        left = math.e
                    else:
                        raise ValueError(f"Invalid number: {token}") from err

                position += 1

            while position < len(tokens) and tokens[position] == "%":
                left /= 100
                position += 1

            # Process binary operators.
            while position < len(tokens):
                operator = tokens[position]

                # Anything outside the grammar is invalid rather than silently skipped.
                if operator not in precedence:
                    raise ValueError(f"Unexpected token: {operator}")

                current_precedence = precedence[operator]

                if current_precedence < min_precedence:
                    # Leave lower-precedence work to the caller's recursive frame.
                    break

                position += 1

                # Equal precedence on '^' makes exponentiation right-associative;
                # incrementing the threshold makes other operators left-associative.
                next_precedence = (
                    current_precedence if operator == "^" else current_precedence + 1
                )

                right = parse_expression(next_precedence)

                if operator == "^":
                    # Exponentiation is handled directly because it is not binary arithmetic.
                    left = left**right
                else:
                    left = self.execute_arithmetic(operator, left, right)

            return left

        # Start at the lowest precedence so the parser consumes the full expression.
        result = parse_expression()

        if position != len(tokens):
            # A valid parse must account for every input token.
            raise ValueError(f"Unexpected token: {tokens[position]}")

        return float(result)

    def set_angle_mode(self, mode: AngleMode) -> None:
        """
        Purpose: Updates the engine's trigonometric calculation mode.
        Inputs: mode (AngleMode) - Degree or radian mode.
        Outputs: None.
        Side Effects: Updates the internal `self.angle_mode` value.
        How to Handle: Set the mode before evaluating trigonometric functions.
        Edge/Base Cases: None.
        """
        self._angle_mode = mode

    def execute_trig(self, func: MathFunction, val: float) -> float:
        """
        Purpose: Calculates sine, cosine, tangent, and their inverses.
        Inputs:
            - func (MathFunction): The trigonometric function to evaluate.
            - val (float): The numerical input.
        Outputs: float - The evaluated trig result.
        Side Effects: None.
        How to Handle: Convert input angles to radians for direct trig functions
            in degree mode; convert inverse results back to degrees in that mode.
        Edge/Base Cases:
        - Tangent is undefined where cosine is zero.
        - Inverse sine and cosine require inputs in the range [-1, 1].
        - Unsupported function values raise ValueError.
        """
        if func in {MathFunction.SIN, MathFunction.COS, MathFunction.TAN}:
            # Python's trig functions always take radians.
            angle = math.radians(val) if self.angle_mode == AngleMode.DEGREE else val

            if func == MathFunction.SIN:
                result = math.sin(angle)
            elif func == MathFunction.COS:
                result = math.cos(angle)
            else:
                # Avoid returning an unstable, enormous value near an asymptote.
                if abs(math.cos(angle)) < self.RESULT_EPSILON:
                    raise ValueError("tan is undefined")
                result = math.tan(angle)
            # Normalize tiny trig residuals such as cos(90 degrees) to zero.
            return 0.0 if abs(result) <= self.RESULT_EPSILON else result

        if func in {MathFunction.ASIN, MathFunction.ACOS, MathFunction.ATAN}:
            # Inverse sine and cosine are only real-valued over this interval.
            if func in {MathFunction.ASIN, MathFunction.ACOS} and not -1 <= val <= 1:
                raise ValueError("Invalid input")

            if func == MathFunction.ASIN:
                result = math.asin(val)
            elif func == MathFunction.ACOS:
                result = math.acos(val)
            else:
                result = math.atan(val)

            # Python returns inverse-trig angles in radians; convert for degree mode.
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
        Side Effects: None.
        How to Handle: Apply the requested operation to the left and right
            operands.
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
            # Raise explicitly so the UI can report a consistent divide-by-zero error.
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
        Side Effects: None.
        How to Handle: Dispatch to the requested natural log, base-10 log, or
            exponential operation.
        Edge/Base Cases:
        - Logarithms require a positive input.
        - Unsupported function values raise ValueError.
        """
        if func in {MathFunction.LN, MathFunction.LOG} and val <= 0:
            # Python's real logarithms are undefined for zero and negative inputs.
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
        Side Effects: None.
        How to Handle: Dispatch to the requested power, square root, or reciprocal.
        Edge/Base Cases:
        - Square roots require a non-negative input.
        - Reciprocal of zero raises ZeroDivisionError.
        - Unsupported function values raise ValueError.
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
            # All currently supported root buttons represent a square root.
            if val < 0:
                raise ValueError("Domain error: Square root of a negative number")
            return math.sqrt(val)

        raise ValueError("Invalid operation")
