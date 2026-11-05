import re

from core.enums import ErrorType, MathFunction


class ErrorHandler:
    """
    Purpose: The safety net. Intercepts bad user inputs and mathematical paradoxes,
    turning fatal Python crashes into polite UI warnings.
    """

    def __init__(self) -> None:
        self._history: list[str] = []

    def validate_syntax(self, tokens: list[str]) -> bool:
        """
        Purpose: Scans the parser's token list before evaluation to ensure mathematical validity.
        Inputs: tokens (list[str]) - The proposed mathematical expression.
        Outputs: bool - True if safe to evaluate, False if syntax is broken.
        How to Handle: Count opening and closing brackets to ensure they match. Check that the last token is not a trailing operator (e.g., '+').
        Edge/Base Cases:
        - Empty inputs.
        - Dangling operators at the end of the list.
        - Unbalanced brackets (e.g., `(5+3`).
        """
        if not tokens:
            return False

        function_names = {function.value for function in MathFunction}
        normalized_tokens: list[str] = []
        index = 0

        while index < len(tokens):
            token = tokens[index]
            if not isinstance(token, str):
                return False

            if token in function_names:
                if index + 1 >= len(tokens) or tokens[index + 1] != "(":
                    return False
                normalized_tokens.append(f"{token}(")
                index += 2
                continue

            normalized_tokens.append(token)
            index += 1

        operators = {"+", "-", "*", "/", "^"}
        function_tokens = {f"{name}(" for name in function_names}
        depth = 0
        expecting_operand = True

        for token in normalized_tokens:
            if token in function_tokens or token == "(":
                depth += 1
                expecting_operand = True
            elif token == ")":
                if depth == 0 or expecting_operand:
                    return False
                depth -= 1
                expecting_operand = False
            elif token in operators:
                if token in {"+", "-"} and expecting_operand:
                    continue
                if expecting_operand:
                    return False
                expecting_operand = True
            elif self._is_operand(token):
                expecting_operand = False
            else:
                return False

        return depth == 0 and not expecting_operand

    @staticmethod
    def _is_operand(token: str) -> bool:
        if token in {"π", "e"}:
            return True

        try:
            float(token)
        except ValueError:
            return bool(re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+|[πe])+", token))
        return True

    def translate_exception(self, e: Exception) -> tuple[ErrorType, str]:
        """
        Purpose: Maps standard Python exceptions to custom UI error messages.
        Inputs: e (Exception) - The raw Python error raised by MathEngine (e.g., ZeroDivisionError, ValueError).
        Outputs: tuple[ErrorType, str] - An Enum identifier and a user-friendly string (e.g., "Cannot divide by zero").
        How to Handle: Use `isinstance(e, ZeroDivisionError)` to check the error type and return the corresponding enum and string mapping.
        """
        if isinstance(e, ZeroDivisionError):
            error = (ErrorType.DIV_ZERO, "Cannot divide by zero.")
        elif isinstance(e, SyntaxError):
            error = (ErrorType.SYNTAX_ERROR, "Invalid expression syntax.")
        elif isinstance(e, TypeError):
            error = (
                ErrorType.NON_NUMERIC_INPUT,
                "Expression contains a non-numeric value.",
            )
        elif isinstance(e, ValueError):
            detail = str(e).lower()
            if (
                "empty expression" in detail
                or "empty mathematical expression" in detail
            ):
                error = (ErrorType.EMPTY_INPUT, "Enter an expression.")
            elif "invalid number" in detail:
                error = (
                    ErrorType.NON_NUMERIC_INPUT,
                    "Expression contains a non-numeric value.",
                )
            elif any(
                phrase in detail
                for phrase in (
                    "mismatched parentheses",
                    "unexpected token",
                    "unexpected end",
                    "empty parentheses",
                    "unsupported operator",
                )
            ):
                error = (ErrorType.SYNTAX_ERROR, "Invalid expression syntax.")
            elif (
                "domain" in detail or "undefined" in detail or "invalid input" in detail
            ):
                error = (
                    ErrorType.DOMAIN_ERROR,
                    "The operation is outside its valid domain.",
                )
            else:
                error = (
                    ErrorType.INVALID_INPUT,
                    "The operation could not be completed.",
                )
        elif isinstance(e, ArithmeticError):
            error = (
                ErrorType.DOMAIN_ERROR,
                "The operation is outside its valid domain.",
            )
        else:
            error = (ErrorType.INVALID_INPUT, "The operation could not be completed.")

        self._history.append(error[1])
        return error

    def get_history(self) -> str:
        """
        Purpose: Retrieves a log of previous errors encountered during the session.
        Inputs: None
        Outputs: str - A formatted string of past errors.
        """
        return "\n".join(self._history)

    def delete_history(self) -> None:
        """
        Purpose: Clears the active error log.
        Inputs/Outputs: None
        Side Effects: Wipes the internal error history list.
        """
        self._history.clear()
