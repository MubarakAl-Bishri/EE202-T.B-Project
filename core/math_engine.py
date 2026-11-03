from .enums import AngleMode


class MathEngine:
    """
    Purpose: The core computational brain. Receives clean, validated lists of tokens
    and applies mathematical rules to return a final numerical answer.
    """

    def __init__(self) -> None: ...

    def evaluate(self, tokenList: list[str]) -> float:
        """
        Purpose: The master coordinator for a calculation. Routes operations to PEMDAS, arithmetic, or trig.
        Inputs: tokenList (list[str]) - The parsed mathematical expression.
        Outputs: float - The final calculated result.
        How to Handle: Identify nested brackets first, resolve trigonometric functions, then pass the remaining list to `applyPEMDAS()`.
        Edge/Base Cases:
        - Single-token lists (e.g., ["5"]) should simply return 5.0.
        """
        ...

    def applyPEMDAS(self, tokens: list[str]) -> float:
        """
        Purpose: Enforces the correct mathematical order of operations.
        Inputs: tokens (list[str]) - A bracket-free mathematical expression.
        Outputs: float - The evaluated result.
        How to Handle: Scan the list. Perform all multiplication and division first by replacing the operator and neighboring numbers with the result. Then perform addition and subtraction.
        Edge/Base Cases:
        - Expressions with implicit multiplication (if your parser allows them) must be handled.
        """
        ...

    def setAngleMode(self, mode: AngleMode) -> None:
        """
        Purpose: Updates the engine's trigonometric calculation mode.
        Inputs: mode (AngleMode) - DEG or RAD.
        Outputs: None
        Side Effects: Updates the internal `self.angle_mode` variable.
        """
        pass

    def executeTrig(self, func: str, val: float) -> float:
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

    def executeArithmetic(self, op: str, a: float, b: float) -> float:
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
