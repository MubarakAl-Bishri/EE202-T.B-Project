"""Parse mathematical expressions and edit calculator input."""

import ast
import io
import math
import operator
import re
import tokenize
from collections.abc import Callable
from typing import ClassVar

import numpy as np
import sympy

from core.function_catalog import (
    canonicalize_function_calls,
    function_names,
    resolve_function,
)


class ExpressionParser:
    """Parse safe expressions and store keypad input as calculator tokens."""

    _BINARY_OPERATORS: ClassVar[dict[type[ast.operator], Callable]] = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.Mod: operator.mod,
    }
    _UNARY_OPERATORS: ClassVar[dict[type[ast.unaryop], Callable]] = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    def __init__(self) -> None:
        self._tokens: list[str] = []

    def set_expression_text(self, text: str) -> None:
        """Convert editable calculator text into the evaluator's token format."""
        text = text.replace("\N{MULTIPLICATION SIGN}", "*")
        text = text.replace("\N{DIVISION SIGN}", "/").replace("\N{MINUS SIGN}", "-")
        supported_functions = function_names()
        tokens: list[str] = []
        number_pattern = re.compile(r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")
        position = 0

        while position < len(text):
            if text[position].isspace():
                position += 1
                continue

            function_token = next(
                (
                    f"{name}("
                    for name in supported_functions
                    if text.startswith(f"{name}(", position)
                ),
                None,
            )
            if function_token is not None:
                tokens.append(function_token)
                position += len(function_token)
                continue

            number_match = number_pattern.match(text, position)
            if number_match:
                number = number_match.group()
                if tokens and self._is_number(tokens[-1]) and number.startswith("."):
                    tokens.append(".")
                    position += 1
                else:
                    tokens.append(number)
                    position = number_match.end()
                continue

            character = text[position]
            if character in {"+", "-", "*", "/", "^", "%", "(", ")", "π", "e"}:
                tokens.append(character)
                position += 1
                continue

            if character.isalpha():
                end = position + 1
                while end < len(text) and text[end].isalpha():
                    end += 1
                name = text[position:end]
                tokens.append("π" if name == "pi" else name)
                position = end
                continue

            tokens.append(character)
            position += 1

        self._tokens = tokens

    @classmethod
    def parse_symbolic(
        cls,
        expression: str,
        *,
        allow_symbols: bool = False,
        symbols: dict[str, sympy.Symbol] | None = None,
    ) -> sympy.Expr:
        """Parse a restricted math expression into a SymPy expression."""
        normalized = (
            cls._normalize_expression(canonicalize_function_calls(expression))
            .replace("^", "**")
            .strip()
        )
        if not normalized or len(normalized) > 200:
            raise ValueError("Enter a non-empty expression of at most 200 characters.")

        try:
            syntax_tree = ast.parse(normalized, mode="eval")
        except SyntaxError as error:
            raise ValueError("Enter a valid mathematical expression.") from error

        known_symbols = symbols or {}

        def parse_node(node: ast.AST) -> sympy.Expr:
            if isinstance(node, ast.Expression):
                return parse_node(node.body)
            if isinstance(node, ast.Name):
                if node.id == "pi" or node.id == "π":
                    return sympy.pi
                if node.id == "e":
                    return sympy.E
                if node.id in known_symbols:
                    return known_symbols[node.id]
                if (
                    allow_symbols
                    and node.id.isidentifier()
                    and not node.id.startswith("_")
                ):
                    return sympy.Symbol(node.id)
                raise ValueError(f"Unknown name '{node.id}'.")
            if isinstance(node, ast.Constant) and type(node.value) in (int, float):
                if isinstance(node.value, float) and not math.isfinite(node.value):
                    raise ValueError("Numeric values must be finite.")
                if isinstance(node.value, float):
                    return sympy.Rational(str(node.value))
                return sympy.Integer(node.value)
            if isinstance(node, ast.BinOp):
                operation = cls._BINARY_OPERATORS.get(type(node.op))
                if operation is None:
                    raise ValueError("This operator is not supported.")
                left = parse_node(node.left)
                right = parse_node(node.right)
                if isinstance(node.op, ast.Div) and left == 0 and right == 0:
                    raise ValueError("0 divided by 0 is indeterminate.")
                return operation(left, right)
            if isinstance(node, ast.UnaryOp):
                operation = cls._UNARY_OPERATORS.get(type(node.op))
                if operation is None:
                    raise ValueError("This unary operator is not supported.")
                return operation(parse_node(node.operand))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                function = resolve_function(node.func.id)
                if function is None or len(node.args) != 1 or node.keywords:
                    raise ValueError("Use a supported one-argument math function.")
                return function.symbolic(parse_node(node.args[0]))
            raise ValueError("Enter a valid mathematical expression.")

        try:
            return parse_node(syntax_tree)
        except (RecursionError, TypeError) as error:
            raise ValueError("The expression is too complex to process.") from error

    @classmethod
    def _normalize_expression(cls, expression: str) -> str:
        """Normalize display symbols and implicit products before parsing."""
        normalized = (
            expression.replace("\N{MULTIPLICATION SIGN}", "*")
            .replace("\N{DIVISION SIGN}", "/")
            .replace("\N{MINUS SIGN}", "-")
            .replace("π", "pi")
        )
        try:
            tokens = [
                token
                for token in tokenize.generate_tokens(io.StringIO(normalized).readline)
                if token.type
                not in {
                    tokenize.ENCODING,
                    tokenize.ENDMARKER,
                    tokenize.NEWLINE,
                    tokenize.NL,
                }
            ]
        except tokenize.TokenError:
            return normalized

        expanded_tokens: list[tuple[int, str]] = []
        supported_functions = function_names()
        for index, token in enumerate(tokens):
            if (
                token.type == tokenize.NAME
                and index + 1 < len(tokens)
                and tokens[index + 1].string == "("
                and resolve_function(token.string) is None
            ):
                suffix = next(
                    (
                        name
                        for name in supported_functions
                        if len(token.string) > len(name) and token.string.endswith(name)
                    ),
                    None,
                )
                if suffix is not None:
                    prefix = token.string[: -len(suffix)]
                    expanded_tokens.extend(
                        (
                            (tokenize.NAME, prefix),
                            (tokenize.OP, "*"),
                            (tokenize.NAME, suffix),
                        )
                    )
                    continue
            expanded_tokens.append((token.type, token.string))

        normalized_tokens: list[tuple[int, str]] = []
        previous: tuple[int, str] | None = None
        for token_type, token_string in expanded_tokens:
            if previous is not None:
                previous_ends_operand = (
                    previous[0]
                    in {
                        tokenize.NAME,
                        tokenize.NUMBER,
                    }
                    or previous[1] == ")"
                )
                current_starts_operand = (
                    token_type
                    in {
                        tokenize.NAME,
                        tokenize.NUMBER,
                    }
                    or token_string == "("
                )
                is_function_call = previous[0] == tokenize.NAME and token_string == "("
                if (
                    previous_ends_operand
                    and current_starts_operand
                    and not is_function_call
                ):
                    normalized_tokens.append((tokenize.OP, "*"))
            normalized_tokens.append((token_type, token_string))
            previous = (token_type, token_string)

        return tokenize.untokenize(normalized_tokens)

    @classmethod
    def compile_numpy(cls, expression: str) -> Callable[[np.ndarray], object]:
        """Compile a supported expression for repeated NumPy evaluation."""
        from core.error_handler import ErrorHandler

        symbol = sympy.Symbol("x")
        parsed = ErrorHandler.parse_symbolic(expression, symbols={"x": symbol})
        return sympy.lambdify(symbol, parsed, modules="numpy")

    @staticmethod
    def evaluate_compiled(
        function: Callable[[np.ndarray], object], x_values: np.ndarray
    ) -> np.ndarray:
        """Evaluate a compiled expression over NumPy x-values."""
        try:
            return np.asarray(function(x_values), dtype=float)
        except (ArithmeticError, TypeError, ValueError, OverflowError) as error:
            raise ValueError(
                "The function cannot be evaluated for this interval."
            ) from error

    @classmethod
    def evaluate_numpy(cls, expression: str, x_values: np.ndarray) -> np.ndarray:
        """Evaluate a supported expression over NumPy x-values."""
        return cls.evaluate_compiled(cls.compile_numpy(expression), x_values)

    def add_token(self, token: str) -> None:
        """Append keypad input and group adjacent digits into one number."""
        if token == ".":
            if self._tokens and self._is_number(self._tokens[-1]):
                if "." not in self._tokens[-1]:
                    self._tokens[-1] += token
            else:
                self._tokens.append("0.")
            return

        if (
            (token.isdigit() or token in {"π", "e"})
            and self._tokens
            and self._tokens[-1].lstrip("-").replace(".", "").isdigit()
        ):
            self._tokens[-1] += token
        else:
            self._tokens.append(token)

    def delete_token(self) -> None:
        """Remove the last digit, operator, or complete function call."""
        if not self._tokens:
            return

        index = len(self._tokens) - 1
        token = self._tokens[index]
        if self._is_function_token(token):
            close_index = self._matching_close(index)
            del self._tokens[
                index : close_index + 1 if close_index is not None else None
            ]
        elif self._is_number(token) and len(token) > 1:
            shortened = token[:-1]
            if shortened and shortened != "-":
                self._tokens[index] = shortened
            else:
                self._tokens.pop()
        else:
            self._tokens.pop()

    @staticmethod
    def _is_number(token: str) -> bool:
        try:
            float(token)
        except ValueError:
            return False
        return True

    def clear(self) -> None:
        """Remove all expression tokens."""
        self._tokens.clear()

    @property
    def display_string(self) -> str:
        """Return the tokens joined for display."""
        return " ".join(self._tokens)

    @property
    def token_list(self) -> list[str]:
        """Return a copy of the tokens for evaluation."""
        return self._tokens.copy()

    @staticmethod
    def _is_function_token(token: str) -> bool:
        return token in {f"{name}(" for name in function_names()}

    @staticmethod
    def _is_opening_token(token: str) -> bool:
        return token == "(" or ExpressionParser._is_function_token(token)

    @staticmethod
    def _is_operand_token(token: str) -> bool:
        if token in {"π", "e", "-π", "-e", "+π", "+e"}:
            return True
        try:
            float(token)
        except ValueError:
            return bool(re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+|[πe])+", token))
        return True

    def _matching_close(self, start: int) -> int | None:
        depth = 0
        for index in range(start, len(self._tokens)):
            if self._is_opening_token(self._tokens[index]):
                depth += 1
            elif self._tokens[index] == ")":
                depth -= 1
                if depth == 0:
                    return index
        return None

    def _operand_spans(self) -> list[tuple[int, int, int, int, bool]]:
        offsets: list[tuple[int, int]] = []
        position = 0
        for token in self._tokens:
            offsets.append((position, position + len(token)))
            position += len(token) + 1

        spans: list[tuple[int, int, int, int, bool]] = []
        for index, token in enumerate(self._tokens):
            if self._is_opening_token(token):
                close_index = self._matching_close(index)
                if close_index is not None:
                    spans.append(
                        (
                            index,
                            close_index + 1,
                            offsets[index][0],
                            offsets[close_index][1],
                            True,
                        )
                    )
            elif self._is_operand_token(token):
                spans.append((index, index + 1, *offsets[index], False))

        known_spans = set(spans)
        changed = True
        while changed:
            changed = False
            for base_span in tuple(spans):
                base_start, base_end = base_span[:2]
                if base_end >= len(self._tokens) or self._tokens[base_end] != "^":
                    continue

                exponent_start = base_end + 1
                if exponent_start < len(self._tokens) and self._tokens[
                    exponent_start
                ] in {"+", "-"}:
                    exponent_start += 1

                for exponent_span in tuple(spans):
                    if exponent_span[0] != exponent_start:
                        continue
                    combined = (
                        base_start,
                        exponent_span[1],
                        offsets[base_start][0],
                        offsets[exponent_span[1] - 1][1],
                        True,
                    )
                    if combined not in known_spans:
                        spans.append(combined)
                        known_spans.add(combined)
                        changed = True
        return spans

    def _last_operand_span(self) -> tuple[int, int, int, int, bool] | None:
        if not self._tokens or self._tokens[-1] in {"+", "-", "*", "/", "^"}:
            return None

        position = len(self.display_string)
        spans = self._operand_spans()
        containing_groups = [
            span for span in spans if span[4] and span[2] <= position <= span[3]
        ]
        if containing_groups:
            return max(containing_groups, key=lambda span: span[3] - span[2])

        containing_operands = [span for span in spans if span[2] <= position <= span[3]]
        if containing_operands:
            return min(containing_operands, key=lambda span: span[3] - span[2])
        return max(spans, key=lambda span: span[3], default=None)

    def toggle_sign(self) -> None:
        """Toggle the sign of the final operand."""
        if not self._tokens:
            self._tokens.append("-")
            return
        if self._tokens == ["-"]:
            self._tokens.clear()
            return

        span = self._last_operand_span()
        if span is None:
            return

        start, end, _, _, is_group = span
        sign_index = start - 1
        sign_is_unary = sign_index == 0 or (
            sign_index > 0
            and (
                self._tokens[sign_index - 1] in {"+", "-", "*", "/", "^", "("}
                or self._is_opening_token(self._tokens[sign_index - 1])
            )
        )

        if not is_group and end == start + 1:
            if sign_index >= 0 and self._tokens[sign_index] == "-" and sign_is_unary:
                self._tokens.pop(sign_index)
                return

            token = self._tokens[start]
            if token.startswith("-"):
                self._tokens[start] = token[1:]
            elif token.startswith("+"):
                self._tokens[start] = f"-{token[1:]}"
            else:
                self._tokens[start] = f"-{token}"
            return

        if sign_index >= 0 and self._tokens[sign_index] == "-" and sign_is_unary:
            self._tokens.pop(sign_index)
        else:
            self._tokens.insert(start, "-")

    def apply_power(self, exponent: int) -> bool:
        """Raise the final complete operand to the requested power."""
        span = self._last_operand_span()
        if span is None:
            return False

        start, end, _, _, _ = span
        needs_grouping = "^" in self._tokens[start:end]
        if (
            end == start + 1
            and self._tokens[start].startswith("-")
            and self._is_operand_token(self._tokens[start])
        ):
            needs_grouping = True

        sign_index = start - 1
        sign_is_unary = sign_index == 0 or (
            sign_index > 0
            and (
                self._tokens[sign_index - 1] in {"+", "-", "*", "/", "^", "("}
                or self._is_opening_token(self._tokens[sign_index - 1])
            )
        )
        if sign_index >= 0 and self._tokens[sign_index] == "-" and sign_is_unary:
            start = sign_index
            needs_grouping = True

        if needs_grouping:
            self._tokens[start:end] = [
                "(",
                *self._tokens[start:end],
                ")",
                "^",
                str(exponent),
            ]
        else:
            self._tokens[end:end] = ["^", str(exponent)]
        return True

    def apply_reciprocal(self) -> None:
        """Wrap the final operand in a reciprocal expression."""
        span = self._last_operand_span()
        if span is None:
            if not self._tokens:
                self._tokens.extend(["1", "/", "("])
            else:
                if self._tokens[-1] not in {"+", "-", "*", "/", "^"}:
                    self._tokens.append("*")
                self._tokens.extend(["1", "/", "("])
            return

        start, end, _, _, _ = span
        sign_index = start - 1
        if sign_index >= 0 and self._tokens[sign_index] == "-":
            sign_is_unary = sign_index == 0 or self._tokens[sign_index - 1] in {
                "+",
                "-",
                "*",
                "/",
                "^",
                "(",
            }
            if sign_is_unary:
                start = sign_index

        self._tokens[start:end] = ["1", "/", "(", *self._tokens[start:end], ")"]

    def insert_exponential(self) -> None:
        """Append the editable base and exponent operator for e to the power x."""
        self._tokens.extend(["e", "^"])
