"""Validation and user-facing error translation for calculator expressions."""

import re

from core.enums import ErrorType, MathFunction


class ErrorHandler:
    """
    Purpose: Validate expression syntax and translate calculation failures for the UI.
    Inputs: None.
    Outputs: ErrorHandler - A handler with an empty error history.
    Side Effects: Stores translated error messages during the session.
    How to Handle: Validate tokens before evaluation and translate raised exceptions.
    Edge/Base Cases: Unknown exceptions are mapped to a generic invalid-input message.
    """

    def __init__(self) -> None:
        """Initialize an empty error history.

        Inputs: None.
        Outputs: None.
        Side Effects: Creates the internal error-history list.
        How to Handle: Record user-facing messages through `translate_exception`.
        Edge/Base Cases: None.
        """
        self._history: list[str] = []

    def validate_syntax(self, tokens: list[str]) -> bool:
        """
        Purpose: Scans the parser's token list before evaluation to ensure mathematical validity.
        Inputs: tokens (list[str]) - The proposed mathematical expression.
        Outputs: bool - True if safe to evaluate, False if syntax is broken.
        Side Effects: None.
        How to Handle: Count opening and closing brackets to ensure they match. Check that the last token is not a trailing operator (e.g., '+').
        Edge/Base Cases:
        - Empty inputs.
        - Dangling operators at the end of the list.
        - Unbalanced brackets (e.g., `(5+3`).
        """
        # Empty input is incomplete even though there are no individual bad tokens.
        if not tokens:
            return False

        # Use enum values to recognize only function names supported by the engine.
        function_names = {function.value for function in MathFunction}
        normalized_tokens: list[str] = []
        index = 0

        # Normalize legacy two-token calls like ["sin", "("] to the parser's "sin(" form.
        while index < len(tokens):
            token = tokens[index]
            # Reject non-string entries before any string comparison or regex checks.
            if not isinstance(token, str):
                return False

            if token in function_names:
                # A function name is valid only when it is followed by its argument group.
                if index + 1 >= len(tokens) or tokens[index + 1] != "(":
                    return False
                normalized_tokens.append(f"{token}(")
                # Consume the function name and opening parenthesis together.
                index += 2
                continue

            # Keep all ordinary tokens in order for the grammar pass below.
            normalized_tokens.append(token)
            index += 1

        # Operators and function-opening forms accepted by the expression grammar.
        operators = {"+", "-", "*", "/", "^"}
        postfix_operators = {"%"}
        function_tokens = {f"{name}(" for name in function_names}
        # `depth` tracks matching parentheses; `expecting_operand` tracks grammar state.
        depth = 0
        expecting_operand = True

        for token in normalized_tokens:
            if token in function_tokens or token == "(":
                # Opening a group means its first token must provide an operand.
                depth += 1
                expecting_operand = True
            elif token == ")":
                # A group cannot close before opening or immediately after an operator.
                if depth == 0 or expecting_operand:
                    return False
                depth -= 1
                expecting_operand = False
            elif token in operators:
                # Plus and minus may be unary when the expression expects an operand.
                if token in {"+", "-"} and expecting_operand:
                    continue
                # Binary operators need a left operand and make a right operand required.
                if expecting_operand:
                    return False
                expecting_operand = True
            elif token in postfix_operators:
                if expecting_operand:
                    return False
                expecting_operand = False
            elif self._is_operand(token):
                # A valid operand completes the current term.
                expecting_operand = False
            else:
                # Unknown names, punctuation, and unsupported tokens are invalid.
                return False

        # All groups must be closed and the final token must complete an operand.
        return depth == 0 and not expecting_operand

    @staticmethod
    def _is_operand(token: str) -> bool:
        """Check whether a token is a supported numeric operand or constant.

        Inputs: token (str) - The expression token to inspect.
        Outputs: bool - True for valid numeric and π/e token forms.
        Side Effects: None.
        How to Handle: Accept float-convertible values or the supported constant
            pattern.
        Edge/Base Cases: Invalid and empty tokens return False.
        """
        if token in {"π", "e"}:
            return True

        try:
            # Accept standard signed integer/decimal representations directly.
            float(token)
        except ValueError:
            # Also accept joined forms such as 2π or e2, which the engine later splits.
            return bool(re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+|[πe])+", token))
        return True

    def translate_exception(self, e: Exception) -> tuple[ErrorType, str]:
        """
        Purpose: Maps standard Python exceptions to custom UI error messages.
        Inputs: e (Exception) - The raw Python error raised by MathEngine (e.g., ZeroDivisionError, ValueError).
        Outputs: tuple[ErrorType, str] - An Enum identifier and a user-friendly string (e.g., "Cannot divide by zero").
        Side Effects: Appends the translated message to the error history.
        How to Handle: Use `isinstance(e, ZeroDivisionError)` to check the error type and return the corresponding enum and string mapping.
        Edge/Base Cases: Unrecognized exception types map to a generic invalid-input error.
        """
        # Match the most specific exception classes before their broader parents;
        # for example, ZeroDivisionError is also an ArithmeticError.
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
            # ValueError messages identify whether the issue is syntax, domain, or input.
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
            # Recognize the evaluator's syntax-related failures by their stable phrases.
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
            # Domain and undefined-operation messages receive a domain classification.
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

        # Keep the same user-facing text returned to the caller in the history log.
        self._history.append(error[1])
        return error

    def get_history(self) -> str:
        """
        Purpose: Retrieve the error messages recorded during this session.
        Inputs: None.
        Outputs: str - Error messages joined with newline characters.
        Side Effects: None.
        How to Handle: Display the returned string when error history is needed.
        Edge/Base Cases: An empty history produces an empty string.
        """
        return "\n".join(self._history)

    def delete_history(self) -> None:
        """
        Purpose: Clear the active error history.
        Inputs: None.
        Outputs: None.
        Side Effects: Empties the internal error-history list.
        How to Handle: Call when the session's previous messages should be discarded.
        Edge/Base Cases: Clearing an already empty history is safe.
        """
        self._history.clear()
