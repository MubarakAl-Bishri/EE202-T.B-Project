from core import AngleMode


class MathEngine:
    """
    Purpose: The core computational brain. Receives clean, validated lists of tokens
    and applies mathematical rules to return a final numerical answer.
    """

    def __init__(self) -> None: ...

    def evaluate(self, token_list: list[str]) -> float:
        """
        Purpose: The master coordinator for a calculation. Routes operations to PEMDAS, basic arithmetic, and trig[cite: 21].
        Inputs: token_list (list[str]) - The parsed mathematical expression.
        Outputs: float - The final calculated result[cite: 15].
        Side Effects: *UPDATED* Updates `self.current_result` with the final calculated answer before returning it[cite: 19, 22].
        How to Handle: *UPDATED* Use recursion or a stack to find and evaluate the deepest nested parentheses first. Substitute mathematical constants ('π', 'e') with `math.pi` and `math.e`. Evaluate all unary functions (trig, log, roots) on their adjacent values, pass the flattened list to `apply_pemdas()`, save the final output to `self.current_result`, and return the float[cite: 19, 22].
        """
        ...

    def apply_pemdas(self, tokens: list[str]) -> float:
        """
        Purpose: Enforces the correct mathematical order of operations[cite: 20].
        Inputs: tokens (list[str]) - A bracket-free mathematical expression.
        Outputs: float - The evaluated result[cite: 15].
        How to Handle: *UPDATED* Scan the list for Exponents ('^') first and resolve them. Then perform all multiplication and division. Finally, perform addition and subtraction.
        """
        ...

    def set_angle_mode(self, mode: AngleMode) -> None:
        """
        Purpose: Updates the engine's trigonometric calculation mode.
        Inputs: mode (AngleMode) - DEG or RAD.
        Outputs: None
        Side Effects: Updates the internal `self.angle_mode` variable.
        """
        pass

    def execute_trig(self, func: str, val: float) -> float:
        """
        Purpose: Calculates sine, cosine, tangent, and their inverses.
        Inputs:
            - func (str): The trigonometric function name (e.g., 'sin').
            - val (float): The numerical input.
        Outputs: float - The evaluated trig result.
        How to Handle: Check `self.angle_mode`. If DEG, convert `val` to radians using `math.radians()` before calling Python's `math.sin()` or `math.cos()`.
        Edge/Base Cases:
        - Tan(90) in degrees (undefined).
        - Domain errors for inverse trig functions (e.g., asin(2)).
        """
        ...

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
        ...

    def execute_log_exp(self, func: str, val: float) -> float:
        """
        Purpose: Evaluates natural logarithms, base-10 logarithms, and exponentials.
        Inputs:
            - func (str): The function name ('ln', 'log', 'e^x').
            - val (float): The numerical input.
        Outputs: float - The calculated result.
        Edge/Base Cases:
        - Logarithms of zero or negative numbers must raise a ValueError/DomainError to be caught by the ErrorHandler.
        """
        if func in ("ln", "log") and val <= 0:
            raise ValueError("Domain error: Logarithm of zero or negative number")
            
        if func == "ln":
            return math.log(val)
        elif func == "log":
            return math.log10(val)
        elif func == "e^x":
            return math.exp(val)
            
        raise ValueError("Invalid operation")

    def execute_power_root(self, func: str, val: float) -> float:
        """
        Purpose: Evaluates unary powers, roots, and inverse operations.
        Inputs:
            - func (str): The function name ('x²', 'x³', '1/x', '√x').
            - val (float): The numerical input.
        Outputs: float - The calculated result.
        Edge/Base Cases:
        - Square root of a negative number (must raise a DomainError).
        - 1/x when x is 0 (must raise a ZeroDivisionError).
        """
        if func == "x²":
            return val ** 2
        elif func == "x³":
            return val ** 3
        elif func == "1/x":
            if val == 0:
                raise ZeroDivisionError("Cannot divide by zero")
            return 1 / val
        elif func == "√x":
            if val < 0:
                raise ValueError("Domain error: Square root of a negative number")
            return math.sqrt(val)
            
        raise ValueError("Invalid operation")
