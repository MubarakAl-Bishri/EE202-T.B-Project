import re
from collections.abc import Callable

import sympy

from core.enums import MathFunction


class ExpressionParser:
    """
    Purpose: The translator. Manages the raw input stream, turning character-by-character
    string inputs into logical mathematical groupings (tokens) and symbolic expressions.
    """

    def __init__(self) -> None:
        """Constructor: Initializes the internal state of the parser,
        including an empty token list and any necessary flags for input validation.
        """
        self.tokens: list[str] = []
        pass

    def add_token(self, token: str, cursor_position: int | None = None) -> None:
        """
        Purpose: Inserts new input at the specified cursor position and groups consecutive digits into whole numbers[cite: 18].
        Inputs:
            - token (str): A single character or function string from the GUI.
            - cursor_position (int, optional): The target insertion index.
        Outputs: None[cite: 14].
        Side Effects: Updates the internal list of tokens by inserting or appending the new token.
        How to Handle: *UPDATED* Explicitly recognize the constants 'π' and 'e' as valid numeric operands, not variables or functions. If inserting adjacent to an existing digit, concatenate them.
        Edge/Base Cases:
        - Prevent inserting a decimal point into a number that already has one.
        """
        is_valid_num = token.isdigit() or token in {"π", "e"}

        # Handle cursor position
        if cursor_position is not None:
            display = " ".join(self.tokens)

            if cursor_position < 0 or cursor_position > len(display):
                return

            start = 0

            for i, old_token in enumerate(self.tokens):
                end = start + len(old_token)

                if cursor_position <= end:
                    offset = cursor_position - start
                    if (
                        old_token.lstrip("-").replace(".", "", 1).isdigit()
                        and not (old_token.startswith("-") and offset == 0)
                        and (is_valid_num or token == ".")
                    ):
                        if token == "." and "." in old_token:
                            return

                        new_token = old_token[:offset] + token + old_token[offset:]

                        if new_token.startswith("."):
                            new_token = "0" + new_token

                        self.tokens[i] = new_token

                    elif old_token.lstrip("-").replace(".", "", 1).isdigit() and (
                        0 < offset < len(old_token)
                    ):
                        left = old_token[:offset]
                        right = old_token[offset:]

                        if right.startswith("."):
                            right = "0" + right

                        self.tokens[i : i + 1] = [left, token, right]

                    elif offset == 0:
                        self.tokens.insert(i, token)

                    elif offset == len(old_token):
                        self.tokens.insert(i + 1, token)

                    return

                start = end + 1

            if self.tokens:
                return

        if self.tokens == []:
            if token == ".":
                self.tokens.append("0.")
            else:
                self.tokens.append(token)
            return

        last_token = self.tokens[-1]

        if (is_valid_num and last_token.lstrip("-").replace(".", "").isdigit()) or (
            token == "." and "." not in last_token and last_token.lstrip("-").isdigit()
        ):
            self.tokens[-1] += token

        elif token == "." and "." in last_token:
            return

        elif token == ".":
            self.tokens.append("0.")

        else:
            self.tokens.append(token)

    def delete_token(self, cursor_position: int | None = None) -> None:
        """
        Purpose: Removes the entry immediately preceding the active cursor position, allowing users to edit the middle of a mathematical expression rather than only deleting from the end[cite: 19].
        Inputs: cursor_position (int, optional) - The current index of the cursor within the expression. Defaults to None, which targets the final entry in the buffer.
        Outputs: None[cite: 14].
        Side Effects: Mutates the internal expression buffer by removing the specified character or block, and shifts all subsequent tokens to close the gap.
        How to Handle: Map the GUI's string-based cursor_position to the corresponding index in the parser's token list. If the target is within a multi-digit number, remove only the specific character preceding the cursor. If the target is an operator or a complete function block (e.g., 'sin('), remove the entire token[cite: 20].
        Edge/Base Cases:
        - Triggering a delete when cursor_position is 0 (cursor is at the very beginning; nothing to delete on the left).
        - Handling out-of-bounds cursor indices.
        - Executing a delete when the expression buffer is already empty must be handled safely without crashing the application[cite: 20].
        """
        # Guard clause: empty token list
        if not self.tokens:
            return

        display_str = self.display_string

        # Default to deleting from the very end if position is not specified
        if cursor_position is None:
            cursor_position = len(display_str)

        # Guard clauses: cursor at start or negative index
        if cursor_position <= 0:
            return

        # Clamp out-of-bounds cursor positions to display string boundary
        if cursor_position > len(display_str):
            cursor_position = len(display_str)

        target_char_idx = cursor_position - 1
        current_pos = 0

        for i, token in enumerate(self.tokens):
            token_start = current_pos
            token_end = current_pos + len(token)

            # Check if target index lands on this token or the trailing space after it
            if token_start <= target_char_idx <= token_end:
                # If landing on the space separator between tokens, target the end of this token
                rel_idx = (
                    (len(token) - 1)
                    if target_char_idx == token_end
                    else (target_char_idx - token_start)
                )

                if self._is_function_token(token):
                    close_index = self._matching_close(i)
                    del self.tokens[
                        i : close_index + 1 if close_index is not None else i + 1
                    ]
                    return

                # Check if token is a numeric literal (multi-character or decimal number)
                if self._is_number(token) and len(token) > 1:
                    new_token = token[:rel_idx] + token[rel_idx + 1 :]
                    if new_token and new_token != "-":
                        self.tokens[i] = new_token
                    else:
                        self.tokens.pop(i)
                else:
                    # Function block ('sin('), operator ('+'), or single digit -> delete whole token
                    self.tokens.pop(i)
                return

            current_pos = token_end + 1  # +1 accounts for the space added by join()

    @staticmethod
    def _is_number(token: str) -> bool:
        """Helper to determine if a token is a numeric value."""
        try:
            float(token)
            return True
        except ValueError:
            return False

    def clear(self) -> None:
        """
        Purpose: Resets the parser's state.
        Inputs/Outputs: None
        Side Effects: Empties the internal token list.
        How to Handle: Empty the internal token list.
        """
        self.tokens.clear()

    @property
    def display_string(self) -> str:
        """
        Purpose: Formats the token list into a readable string for the GUI display.
        Inputs: None
        Outputs: str - The fully concatenated expression (e.g., "5 + 3 * sin(90)").
        Side Effects: None
        How to Handle: Use string joining (e.g., `" ".join(self.tokens)`) to format the list for presentation.
        """
        return " ".join(self.tokens)

    @property
    def token_list(self) -> list[str]:
        """
        Purpose: Returns the finalized, grouped list of components for the MathEngine.
        Inputs: None
        Outputs: list[str] - The internal token list (e.g., ["12", "+", "5"]).
        """
        return self.tokens

    @staticmethod
    def _is_function_token(token: str) -> bool:
        return token in {f"{function.value}(" for function in MathFunction}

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
        for index in range(start, len(self.tokens)):
            if self._is_opening_token(self.tokens[index]):
                depth += 1
            elif self.tokens[index] == ")":
                depth -= 1
                if depth == 0:
                    return index
        return None

    def _operand_spans(self) -> list[tuple[int, int, int, int, bool]]:
        offsets: list[tuple[int, int]] = []
        position = 0
        for token in self.tokens:
            offsets.append((position, position + len(token)))
            position += len(token) + 1

        spans = []
        for index, token in enumerate(self.tokens):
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
                spans.append(
                    (index, index + 1, offsets[index][0], offsets[index][1], False)
                )

        known_spans = set(spans)
        changed = True
        while changed:
            changed = False
            for base_span in tuple(spans):
                base_start, base_end = base_span[:2]
                if base_end >= len(self.tokens) or self.tokens[base_end] != "^":
                    continue

                exponent_start = base_end + 1
                if exponent_start < len(self.tokens) and self.tokens[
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

    def _find_operand_span(
        self, cursor_position: int | None
    ) -> tuple[int, int, int, int, bool] | None:
        if not self.tokens:
            return None
        if cursor_position is None:
            cursor_position = len(self.display_string)
        cursor_position = max(0, min(cursor_position, len(self.display_string)))

        spans = self._operand_spans()
        containing_groups = [
            span for span in spans if span[4] and span[2] <= cursor_position <= span[3]
        ]
        if containing_groups:
            return max(containing_groups, key=lambda span: span[3] - span[2])

        containing_operands = [
            span for span in spans if span[2] <= cursor_position <= span[3]
        ]
        if containing_operands:
            return min(containing_operands, key=lambda span: span[3] - span[2])

        if cursor_position == len(self.display_string) and self.tokens[-1] in {
            "+",
            "-",
            "*",
            "/",
            "^",
        }:
            return None

        return min(
            spans,
            key=lambda span: min(
                abs(cursor_position - span[2]), abs(cursor_position - span[3])
            ),
            default=None,
        )

    def toggle_sign(self, cursor_position: int | None = None) -> int | None:
        """
        Toggle the sign of the complete operand under or immediately before the cursor.
        """
        if not self.tokens:
            self.tokens = ["-"]
            return 1
        if self.tokens == ["-"]:
            self.tokens.clear()
            return 0

        span = self._find_operand_span(cursor_position)
        if span is None:
            return None

        start, end, _, _, is_group = span
        if not is_group and end == start + 1:
            sign_index = start - 1
            sign_is_unary = sign_index == 0 or (
                sign_index > 0
                and (
                    self.tokens[sign_index - 1] in {"+", "-", "*", "/", "^", "("}
                    or self._is_opening_token(self.tokens[sign_index - 1])
                )
            )
            if sign_index >= 0 and self.tokens[sign_index] == "-" and sign_is_unary:
                self.tokens.pop(sign_index)
                end -= 1
                return len(" ".join(self.tokens[:end]))

            token = self.tokens[start]
            if token.startswith("-"):
                self.tokens[start] = token[1:]
            elif token.startswith("+"):
                self.tokens[start] = f"-{token[1:]}"
            else:
                self.tokens[start] = f"-{token}"
            return len(" ".join(self.tokens[: start + 1]))

        sign_index = start - 1
        sign_is_unary = sign_index == 0 or (
            sign_index > 0
            and (
                self.tokens[sign_index - 1] in {"+", "-", "*", "/", "^", "("}
                or self._is_opening_token(self.tokens[sign_index - 1])
            )
        )
        if sign_index >= 0 and self.tokens[sign_index] == "-" and sign_is_unary:
            self.tokens.pop(sign_index)
            end -= 1
        else:
            self.tokens.insert(start, "-")
            end += 1
        return len(" ".join(self.tokens[:end]))

    def apply_power(self, exponent: int, cursor_position: int | None = None) -> bool:
        """Apply a square/cube shortcut to the complete operand at the cursor."""
        span = self._find_operand_span(cursor_position)
        if span is None:
            return False

        start, end, _, _, _ = span
        needs_grouping = "^" in self.tokens[start:end]
        if (
            end == start + 1
            and self.tokens[start].startswith("-")
            and self._is_operand_token(self.tokens[start])
        ):
            needs_grouping = True

        sign_index = start - 1
        sign_is_unary = sign_index == 0 or (
            sign_index > 0
            and (
                self.tokens[sign_index - 1] in {"+", "-", "*", "/", "^", "("}
                or self._is_opening_token(self.tokens[sign_index - 1])
            )
        )
        if sign_index >= 0 and self.tokens[sign_index] == "-" and sign_is_unary:
            start = sign_index
            needs_grouping = True

        if needs_grouping:
            self.tokens[start:end] = [
                "(",
                *self.tokens[start:end],
                ")",
                "^",
                str(exponent),
            ]
            return True

        self.tokens[end:end] = ["^", str(exponent)]
        return True

    def apply_reciprocal(self, cursor_position: int | None = None) -> None:
        """Insert a ratio or replace the current operand with its reciprocal."""
        span = self._find_operand_span(cursor_position)
        if span is None:
            if not self.tokens:
                self.tokens.extend(["1", "/", "("])
                return

            insertion_index = len(self.tokens)
            if self.tokens[-1] in {"+", "-", "*", "/", "^"}:
                self.tokens[insertion_index:insertion_index] = ["1", "/", "("]
            else:
                self.tokens.extend(["*", "1", "/", "("])
            return

        start, end, _, _, _ = span
        sign_index = start - 1
        if sign_index >= 0 and self.tokens[sign_index] == "-":
            sign_is_unary = sign_index == 0 or self.tokens[sign_index - 1] in {
                "+",
                "-",
                "*",
                "/",
                "^",
                "(",
            }
            if sign_is_unary:
                start = sign_index

        self.tokens[start:end] = ["1", "/", "(", *self.tokens[start:end], ")"]

    def insert_exponential(self, cursor_position: int | None = None) -> int:
        """Insert an e base and exponent operator, returning the exponent caret."""
        cursor_position = (
            len(self.display_string)
            if cursor_position is None
            else max(0, min(cursor_position, len(self.display_string)))
        )

        token_start = 0
        insertion_index = len(self.tokens)
        for index, token in enumerate(self.tokens):
            token_end = token_start + len(token)
            if token_start <= cursor_position <= token_end:
                offset = cursor_position - token_start
                if 0 < offset < len(token) and self._is_operand_token(token):
                    left, right = token[:offset], token[offset:]
                    replacement = [left, "e", "^"]
                    if right:
                        replacement.append(right)
                    self.tokens[index : index + 1] = replacement
                    caret_index = index + 2
                    return len(" ".join(self.tokens[: caret_index + 1]))
                insertion_index = index if offset == 0 else index + 1
                break

            if cursor_position <= token_end + 1:
                insertion_index = index + 1
                break
            token_start = token_end + 1

        self.tokens[insertion_index:insertion_index] = ["e", "^"]
        return len(" ".join(self.tokens[: insertion_index + 2]))

    def set_tokens_from_result(self, result: float) -> None:
        """
        Purpose: Prepares the parser for chained calculations after an equals sign is pressed.
        Inputs: result (float) - The final answer calculated by the MathEngine.
        Outputs: None.
        Side Effects: Overwrites the internal token list with a single string representation of the result.
        How to Handle: Clear the current token list. Convert the float result to a string (e.g., `str(result)`) and insert it as the only item in the list. This ensures that if the user presses an operator next, it applies to the previous answer.
        Edge/Base Cases:
        - Formatting floating-point numbers to avoid unnecessary trailing zeros on the display (e.g., safely converting "10.0" to "10").
        """
        self.tokens = [str(int(result)) if result.is_integer() else str(result)]

    def to_sympy_expr(self) -> sympy.Expr: ...

    def expr_to_numpy_func(self, expr: sympy.Expr) -> Callable: ...

    def extract_coefficients(self) -> list[float]: ...

    def format_string_function(self) -> str: ...
