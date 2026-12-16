"""Validation and user-facing error translation for calculator expressions."""

import math
import re
from collections.abc import Callable

import numpy as np
import sympy

from core.enums import ErrorType
from core.function_catalog import function_names


class ErrorHandler:
    """Centralize expression validation, evaluation helpers, and error messages."""

    MAX_CALCULUS_ORDER = 10

    @classmethod
    def validate_calculus_order(cls, order: int | str) -> int:
        """Validate and return a supported derivative or repeated-integral order."""
        if isinstance(order, str) and re.fullmatch(r"\d+", order.strip()):
            order = int(order.strip())
        if type(order) is not int or not 1 <= order <= cls.MAX_CALCULUS_ORDER:
            raise ValueError(
                f"Order must be an integer from 1 to {cls.MAX_CALCULUS_ORDER}."
            )
        return order

    @staticmethod
    def validate_syntax(tokens: list[str]) -> bool:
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

        # Use the shared catalog to recognize supported function names and aliases.
        supported_functions = set(function_names())
        normalized_tokens: list[str] = []
        index = 0

        # Normalize legacy two-token calls like ["sin", "("] to the parser's "sin(" form.
        while index < len(tokens):
            token = tokens[index]
            # Reject non-string entries before any string comparison or regex checks.
            if not isinstance(token, str):
                return False

            if token in supported_functions:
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
        function_tokens = {f"{name}(" for name in supported_functions}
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
            elif ErrorHandler._is_operand(token):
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
            float(token)
        except ValueError:
            return bool(re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+|[πe])+", token))
        return True

    @staticmethod
    def validate_interval(start: float | str, end: float | str) -> tuple[float, float]:
        """Convert interval bounds to finite numbers and require start < end."""
        try:
            start_value = float(start)
            end_value = float(end)
        except (TypeError, ValueError) as error:
            raise ValueError("Start and end must be numbers.") from error

        if not (math.isfinite(start_value) and math.isfinite(end_value)):
            raise ValueError("Start and end must be finite numbers.")
        if start_value >= end_value:
            raise ValueError("Start must be less than end.")
        return start_value, end_value

    @staticmethod
    def parse_symbolic(
        expression: str,
        *,
        allow_symbols: bool = False,
        symbols: dict[str, sympy.Symbol] | None = None,
    ) -> sympy.Expr:
        """Validate and parse a symbolic expression through the shared parser."""
        from core.expression_parser import ExpressionParser

        return ExpressionParser.parse_symbolic(
            expression, allow_symbols=allow_symbols, symbols=symbols
        )

    @staticmethod
    def compile_numpy(expression: str) -> Callable[[np.ndarray], object]:
        """Validate and compile an expression for repeated NumPy evaluation."""
        from core.expression_parser import ExpressionParser

        return ExpressionParser.compile_numpy(expression)

    @staticmethod
    def evaluate_compiled(
        function: Callable[[np.ndarray], object], x_values: np.ndarray
    ) -> np.ndarray:
        """Evaluate a compiled expression and normalize evaluation failures."""
        from core.expression_parser import ExpressionParser

        return ExpressionParser.evaluate_compiled(function, x_values)

    @classmethod
    def evaluate_numpy(cls, expression: str, x_values: np.ndarray) -> np.ndarray:
        """Validate and evaluate an expression over NumPy x-values."""
        return cls.evaluate_compiled(cls.compile_numpy(expression), x_values)

    def translate_exception(self, e: Exception) -> tuple[ErrorType, str]:
        """
        Purpose: Maps standard Python exceptions to custom UI error messages.
        Inputs: e (Exception) - The raw Python error raised by MathEngine (e.g., ZeroDivisionError, ValueError).
        Outputs: tuple[ErrorType, str] - An Enum identifier and a user-friendly string (e.g., "Cannot divide by zero").
        Side Effects: None.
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
            if "0 divided by 0" in detail or "indeterminate" in detail:
                error = (
                    ErrorType.UNDEFINED_0_0,
                    "0 divided by 0 is indeterminate.",
                )
            elif (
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

        return error

    def message_for(self, error: Exception) -> str:
        """Return a user-facing message without maintaining a second history."""
        if isinstance(error, ValueError):
            detail = str(error).strip()
            normalized = detail.lower()
            if "0 divided by 0" in normalized or "indeterminate" in normalized:
                return "0 divided by 0 is indeterminate."
            if normalized in {
                "empty expression",
                "cannot evaluate an empty expression.",
            }:
                return "Enter an expression."
            if any(
                phrase in normalized
                for phrase in (
                    "mismatched parentheses",
                    "unexpected token",
                    "unexpected end",
                    "empty parentheses",
                    "unsupported operator",
                )
            ):
                return "Invalid expression syntax."
            if (
                "domain" in normalized
                or "undefined" in normalized
                or normalized == "invalid input"
            ):
                return self.translate_exception(error)[1]
            if detail:
                return detail
        return self.translate_exception(error)[1]
