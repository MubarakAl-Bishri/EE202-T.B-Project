"""Tokenize and edit calculator expressions before mathematical evaluation."""

import re
from collections.abc import Callable

import sympy

from core.enums import MathFunction


class ExpressionParser:
    """
    Purpose: Manage calculator input as logical mathematical tokens.
    Inputs: None.
    Outputs: ExpressionParser - A parser with an initially empty token buffer.
    Side Effects: Stores and updates the expression's tokens.
    How to Handle: Add, remove, or transform tokens through the parser methods.
    Edge/Base Cases: The token buffer may be empty while the user is beginning input.
    """

    def __init__(self) -> None:
        """Initialize the parser with an empty expression.

        Inputs: None.
        Outputs: None.
        Side Effects: Creates an empty internal token list.
        How to Handle: Start each new parser instance with no expression tokens.
        """
        self._tokens: list[str] = []

    def add_token(self, token: str, cursor_position: int | None = None) -> None:
        """
        Purpose: Insert new input at the specified cursor position and group
            consecutive digits into whole numbers.
        Inputs:
            - token (str): A single character or function string from the GUI.
            - cursor_position (int, optional): The target insertion index.
        Outputs: None.
        Side Effects: Updates the internal list of tokens by inserting or appending the new token.
        How to Handle: *UPDATED* Explicitly recognize the constants 'π' and 'e' as valid numeric operands, not variables or functions. If inserting adjacent to an existing digit, concatenate them.
        Edge/Base Cases:
        - Prevent inserting a decimal point into a number that already has one.
        """
        # check if the token is a valid number or constant, if yes group it with the previous number if applicable, like "3" and "4" becoming "34", or "3.1" and "4" becoming "3.14"
        is_valid_num = token.isdigit() or token in {"π", "e"}

        # Handle cursor position
        if cursor_position is not None:
            # The space between tokens is not represented in the token list, so we need to map the cursor position to the correct token index.
            display = " ".join(self._tokens)
            # ignore out-of-bounds cursor positions, less than 0 or greater than the length of the display string
            if cursor_position < 0 or cursor_position > len(display):
                return

            start = 0
            # enumerate is a built-in function that returns both the index and the value of each item in an iterable, in this case, the tokens list. This allows us to keep track of the position of each token as we iterate through them.
            # This loop link the tokens list with the display string, allowing us to determine where to insert the new token based on the cursor position.
            for i, old_token in enumerate(self._tokens):
                # The end position of the current token in the display string is calculated by adding the length of the old_token to the start position.
                # This is necessary because the display string is a concatenation of all tokens with spaces in between, so we need to account for the length of each token to find its position in the display string.
                end = start + len(old_token)

                # For numeric tokens
                # If the cursor position falls within the range of the current token, we determine the offset within that token where the new token should be inserted.
                if cursor_position <= end:
                    offset = cursor_position - start
                    if (
                        # lstrip("-") removes any leading '-' from the old_token, replace(".", "", 1) removes the first occurrence of '.' from the old_token, and isdigit() checks if the resulting string is a digit.
                        # This condition checks if the old_token is a valid number (including negative numbers and decimals).
                        # example: old_token = "-3.14" -> old_token.lstrip("-") = "3.14" -> old_token.lstrip("-").replace(".", "", 1) = "314" -> old_token.lstrip("-").replace(".", "", 1).isdigit() = True
                        old_token.lstrip("-").replace(".", "", 1).isdigit()
                        # The condition checks if the old_token is not a negative number with the cursor at the start (offset == 0).
                        # This prevents inserting a new token before the '-' sign of a negative number.
                        # example: old_token = "-3.14", offset = 0 -> old_token.startswith("-") = True, offset == 0 = True -> not (old_token.startswith("-") and offset == 0) = False
                        and not (old_token.startswith("-") and offset == 0)
                        # The new token must be a valid number or a decimal point.
                        # This allows for the concatenation of digits and the insertion of a decimal point into an existing number.
                        # example: token = "4" -> token.isdigit() = True, token in {"π", "e"} = False -> is_valid_num = True
                        and (is_valid_num or token == ".")
                    ):
                        # .. is not allowed in a number, so if the new token is a decimal point and the old_token already contains a decimal point, we return without making any changes.
                        if token == "." and "." in old_token:
                            return
                        # Now just concatenate the new token with the old_token at the specified offset, effectively inserting it into the correct position within the number.
                        new_token = old_token[:offset] + token + old_token[offset:]

                        # .5 becomes 0.5, so if the new token starts with a decimal point, we prepend a '0' to it.
                        if new_token.startswith("."):
                            new_token = "0" + new_token

                        # Add the new token to the tokens list, replacing the old token at index i.
                        self._tokens[i] = new_token

                    # Non numeric tokens (like operators or function names)
                    # Are handled by splitting the old_token at the offset and inserting the new token in between.
                    elif old_token.lstrip("-").replace(".", "", 1).isdigit() and (
                        # the cursor is not at the start or end of the old_token, meaning we are inserting in the middle of a number.
                        # for example, if old_token = "3+4" and cursor_position is at the '+' sign, we want to split the old_token into "3" and "4" and insert the new token in between.
                        0 < offset < len(old_token)
                    ):
                        left = old_token[:offset]
                        right = old_token[offset:]

                        # 0.5 to 0.5
                        if right.startswith("."):
                            right = "0" + right
                        # "123" cursor at 1, token = "+" -> "1+23" so token list becomes ["1", "+", "23"], it was one token and now its three
                        self._tokens[i : i + 1] = [left, token, right]

                    # If the cursor is at the start of the old_token, we insert the new token before it. If it's at the end, we insert it after.
                    elif offset == 0:
                        self._tokens.insert(i, token)

                    elif offset == len(old_token):
                        self._tokens.insert(i + 1, token)

                    return
                # moving the start position to the end of the current token plus one for the space that will be added when joining tokens for display.
                start = end + 1
            # If the cursor position is beyond the last token, we append the new token to the end of the tokens list.
            # it ignore if the loop fails to find a valid insertion point, which can happen if the cursor is at the very end of the display string.
            if self._tokens:
                return
        # Handle the case where the cursor position is not specified or the tokens list is empty.
        if self._tokens == []:
            if token == ".":
                self._tokens.append("0.")
            else:
                self._tokens.append(token)
            return

        # Maybe what you inserted when the list is empty is a full token like "sin(" or "cos(" or "tan(" or "log(" or "ln(" or "sqrt(" or "π" or "e" or a number like "3" or "4.5" or an operator like "+" or "-" or "*" or "/" or "^"
        # so we need to check if the last token is a number or a constant, and if the new token is a number or a decimal point, we concatenate them. Otherwise, we just append the new token to the list.
        last_token = self._tokens[-1]
        # Check if the last token is a valid number or constant, and if the new token is a valid number or a decimal point.
        # If so, concatenate them. Otherwise, append the new token to the list.
        if (is_valid_num and last_token.lstrip("-").replace(".", "").isdigit()) or (
            token == "." and "." not in last_token and last_token.lstrip("-").isdigit()
        ):
            self._tokens[-1] += token

        elif token == "." and "." in last_token:
            return

        elif token == ".":
            self._tokens.append("0.")

        else:
            self._tokens.append(token)

    def delete_token(self, cursor_position: int | None = None) -> None:
        """
        Purpose: Remove the entry immediately before the active cursor position so
            users can edit the middle of an expression.
        Inputs: cursor_position (int, optional) - The current index of the cursor within the expression. Defaults to None, which targets the final entry in the buffer.
        Outputs: None.
        Side Effects: Mutates the internal expression buffer by removing the specified character or block, and shifts all subsequent tokens to close the gap.
        How to Handle: Map the GUI cursor position to a parser-token index. Remove
            one character from a multi-character number, or remove a complete
            operator or function block.
        Edge/Base Cases:
        - Triggering a delete when cursor_position is 0 (cursor is at the very beginning; nothing to delete on the left).
        - Handling out-of-bounds cursor indices.
        - Deleting from an empty expression is safe.
        """
        # Guard clause: empty token list
        # An empty expression has no token to remove, so there is nothing to mutate.
        if not self._tokens:
            return

        # Cursor positions are measured in the joined display string, including
        # one visible separator space between each pair of parser tokens.
        display_str = self.display_string

        # Without an explicit cursor, backspace behaves as though it is at the end.
        if cursor_position is None:
            cursor_position = len(display_str)

        # Backspace removes the character to the left; at position zero, none exists.
        if cursor_position <= 0:
            return

        # Keep stale GUI cursor positions within the current expression.
        if cursor_position > len(display_str):
            cursor_position = len(display_str)

        # Convert the insertion-style cursor to the index of the preceding character.
        target_char_idx = cursor_position - 1
        # Track each token's start in the display string as tokens are traversed.
        current_pos = 0

        for i, token in enumerate(self._tokens):
            # Token boundaries exclude the space displayed after each token.
            token_start = current_pos
            token_end = current_pos + len(token)

            # Include token_end so backspace on a separator removes the token before it.
            if token_start <= target_char_idx <= token_end:
                # Translate the display index into a character offset within the token.
                rel_idx = (
                    (len(token) - 1)
                    if target_char_idx == token_end
                    else (target_char_idx - token_start)
                )

                # Function tokens represent an opening call, so remove through its
                # matching close parenthesis rather than leaving an invalid fragment.
                if self._is_function_token(token):
                    close_index = self._matching_close(i)
                    del self._tokens[
                        i : close_index + 1 if close_index is not None else i + 1
                    ]
                    return

                # Preserve the remaining digits when editing a multi-character number.
                if self._is_number(token) and len(token) > 1:
                    new_token = token[:rel_idx] + token[rel_idx + 1 :]
                    # A lone sign is not a useful numeric token, so remove it too.
                    if new_token and new_token != "-":
                        self._tokens[i] = new_token
                    else:
                        self._tokens.pop(i)
                else:
                    # Operators, function fragments, and single-character numbers
                    # are represented by one indivisible parser token.
                    self._tokens.pop(i)
                return

            # Skip the display-only separator before considering the next token.
            current_pos = token_end + 1

    @staticmethod
    def _is_number(token: str) -> bool:
        """Return whether a token can be converted directly to a number.

        Inputs: token (str) - The token to inspect.
        Outputs: bool - True when `float(token)` succeeds, otherwise False.
        Side Effects: None.
        How to Handle: Treat conversion failures as a non-numeric token.
        Edge/Base Cases: Constants such as 'π' and 'e' are not handled here.
        """
        try:
            # float accepts integer and decimal strings, including signed values.
            float(token)
            return True
        except ValueError:
            # Constants and function names do not convert directly to floats.
            return False

    def clear(self) -> None:
        """
        Purpose: Reset the parser's expression state.
        Inputs: None.
        Outputs: None.
        Side Effects: Empties the internal token list.
        How to Handle: Remove all tokens without replacing the parser instance.
        Edge/Base Cases: Clearing an already empty expression is safe.
        """
        self._tokens.clear()

    @property
    def display_string(self) -> str:
        """
        Purpose: Formats the token list into a readable string for the GUI display.
        Inputs: None.
        Outputs: str - The tokens joined with spaces for display.
        Side Effects: None.
        How to Handle: Join the current tokens without changing the token list.
        Edge/Base Cases: An empty token list produces an empty string.
        """
        return " ".join(self._tokens)

    @property
    def token_list(self) -> list[str]:
        """
        Purpose: Returns the finalized, grouped list of components for the MathEngine.
        Inputs: None.
        Outputs: list[str] - A copy of the parser's tokens.
        Side Effects: None.
        How to Handle: Read the grouped tokens without exposing parser state.
        Edge/Base Cases: Mutating the returned list does not change parser state.
        """
        return self._tokens.copy()

    @staticmethod
    def _is_function_token(token: str) -> bool:
        """Check whether a token names a function and includes its opening parenthesis.

        Inputs: token (str) - The token to inspect.
        Outputs: bool - True for tokens such as 'sin(' or 'sqrt('.
        Side Effects: None.
        How to Handle: Compare against the supported MathFunction values.
        Edge/Base Cases: Bare function names without '(' are not function tokens.
        """
        # Include the opening parenthesis because the parser stores calls as one token.
        return token in {f"{function.value}(" for function in MathFunction}

    @staticmethod
    def _is_opening_token(token: str) -> bool:
        """Check whether a token opens a parenthesized expression.

        Inputs: token (str) - The token to inspect.
        Outputs: bool - True for '(' and supported function-opening tokens.
        Side Effects: None.
        How to Handle: Use this when tracking nested expression depth.
        Edge/Base Cases: Closing parentheses return False.
        """
        # Function-opening tokens increase nesting depth just like a plain '('.
        return token == "(" or ExpressionParser._is_function_token(token)

    @staticmethod
    def _is_operand_token(token: str) -> bool:
        """Check whether a token represents a numeric operand or constant.

        Inputs: token (str) - The token to inspect.
        Outputs: bool - True for supported numbers and π/e constant forms.
        Side Effects: None.
        How to Handle: Accept float-convertible values and supported constant strings.
        Edge/Base Cases: Invalid or empty strings return False.
        """
        if token in {"π", "e", "-π", "-e", "+π", "+e"}:
            return True
        try:
            # Fast path for ordinary numbers before checking mixed constants.
            float(token)
        except ValueError:
            # The pattern allows signed decimal forms and joined π/e constant forms.
            return bool(re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+|[πe])+", token))
        return True

    def _matching_close(self, start: int) -> int | None:
        """Find the closing parenthesis matching an opening token.

        Inputs: start (int) - Token index of the opening parenthesis or function.
        Outputs: int | None - Matching closing-token index, or None if unmatched.
        Side Effects: None.
        How to Handle: Track nested opening and closing tokens from `start` onward.
        Edge/Base Cases: Return None if no matching close token exists.
        """
        # Count every opening construct so nested function calls and parentheses
        # share the same matching logic.
        depth = 0
        for index in range(start, len(self._tokens)):
            if self._is_opening_token(self._tokens[index]):
                depth += 1
            elif self._tokens[index] == ")":
                depth -= 1
                # The first return to depth zero closes the requested construct.
                if depth == 0:
                    return index
        # An unmatched opening token has no closing token in the expression.
        return None

    def _operand_spans(self) -> list[tuple[int, int, int, int, bool]]:
        """Build token and display ranges for complete operands and groups.

        Inputs: None.
        Outputs: list[tuple[int, int, int, int, bool]] - Token start/end, display
            start/end, and whether each span represents a group.
        Side Effects: None.
        How to Handle: Include numeric operands, closed groups, and compound powers.
        Edge/Base Cases: Unmatched groups do not produce spans.
        """
        # Map every token index to its range in the space-separated display text.
        offsets: list[tuple[int, int]] = []
        position = 0
        for token in self._tokens:
            offsets.append((position, position + len(token)))
            # Account for the separator that display_string inserts after this token.
            position += len(token) + 1

        # Each span stores token start/end, display start/end, and group status.
        spans = []
        for index, token in enumerate(self._tokens):
            if self._is_opening_token(token):
                close_index = self._matching_close(index)
                if close_index is not None:
                    # A closed function or parenthesized expression is one operand.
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
                # A literal or constant occupies exactly one parser token.
                spans.append(
                    (index, index + 1, offsets[index][0], offsets[index][1], False)
                )

        # Add compound power spans iteratively so an exponent can itself be a power.
        known_spans = set(spans)
        changed = True
        while changed:
            # Repeat until no new base^exponent combinations can be formed.
            changed = False
            for base_span in tuple(spans):
                base_start, base_end = base_span[:2]
                # A span is a power base only when '^' immediately follows it.
                if base_end >= len(self._tokens) or self._tokens[base_end] != "^":
                    continue

                # A leading sign belongs to the exponent operand, not to the operator.
                exponent_start = base_end + 1
                if exponent_start < len(self._tokens) and self._tokens[
                    exponent_start
                ] in {"+", "-"}:
                    exponent_start += 1

                for exponent_span in tuple(spans):
                    # Only combine spans that begin at the expected exponent index.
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
                        # The new span can be a base in a further nested power.
                        spans.append(combined)
                        known_spans.add(combined)
                        changed = True
        return spans

    def _find_operand_span(
        self, cursor_position: int | None
    ) -> tuple[int, int, int, int, bool] | None:
        """Find the operand span nearest to the display cursor.

        Inputs: cursor_position (int | None) - Cursor position in the displayed
            expression, or None to use the end of the expression.
        Outputs: tuple | None - The selected operand span, or None if none exists.
        Side Effects: None.
        How to Handle: Prefer containing groups, then containing operands, then
            the nearest span.
        Edge/Base Cases: Empty expressions and a trailing operator have no target.
        """
        if not self._tokens:
            return None
        if cursor_position is None:
            # Default edits to the final operand when no cursor was supplied.
            cursor_position = len(self.display_string)
        # Clamp stale or invalid cursor coordinates before comparing spans.
        cursor_position = max(0, min(cursor_position, len(self.display_string)))

        spans = self._operand_spans()
        # Prefer the largest containing group so a cursor inside parentheses
        # selects that complete group rather than one of its inner literals.
        containing_groups = [
            span for span in spans if span[4] and span[2] <= cursor_position <= span[3]
        ]
        if containing_groups:
            return max(containing_groups, key=lambda span: span[3] - span[2])

        # If no containing group exists, prefer the smallest literal span at the cursor.
        containing_operands = [
            span for span in spans if span[2] <= cursor_position <= span[3]
        ]
        if containing_operands:
            return min(containing_operands, key=lambda span: span[3] - span[2])

        if cursor_position == len(self.display_string) and self._tokens[-1] in {
            "+",
            "-",
            "*",
            "/",
            "^",
        }:
            # Do not toggle the operand before a trailing operator as if it were
            # the operand the user is about to enter.
            return None

        # For a cursor between operands, select whichever span has the nearest edge.
        return min(
            spans,
            key=lambda span: min(
                abs(cursor_position - span[2]), abs(cursor_position - span[3])
            ),
            default=None,
        )

    def toggle_sign(self, cursor_position: int | None = None) -> int | None:
        """
        Purpose: Toggle the sign of the complete operand at the cursor.
        Inputs: cursor_position (int | None) - Cursor position in the displayed
            expression, or None to use the end.
        Outputs: int | None - Updated cursor position, or None if no operand is found.
        Side Effects: Adds, removes, or changes a unary minus in the token list.
        How to Handle: Apply the sign to a whole operand or grouped expression.
        Edge/Base Cases: An empty expression becomes a leading minus; an unmatched
            operator position may have no operand to toggle.
        """
        if not self._tokens:
            # A sign button on an empty display starts a negative expression.
            self._tokens = ["-"]
            return 1
        if self._tokens == ["-"]:
            # Pressing the sign button again cancels the just-entered leading sign.
            self._tokens.clear()
            return 0

        # Resolve the cursor to a complete literal or grouped expression first.
        span = self._find_operand_span(cursor_position)
        if span is None:
            return None

        start, end, _, _, is_group = span
        if not is_group and end == start + 1:
            # A numeric token may already include its sign; a separate preceding
            # '-' should only be removed when it is unary.
            sign_index = start - 1
            sign_is_unary = sign_index == 0 or (
                sign_index > 0
                and (
                    self._tokens[sign_index - 1] in {"+", "-", "*", "/", "^", "("}
                    or self._is_opening_token(self._tokens[sign_index - 1])
                )
            )
            if sign_index >= 0 and self._tokens[sign_index] == "-" and sign_is_unary:
                self._tokens.pop(sign_index)
                end -= 1
                # Recompute the cursor location after removing the separate sign.
                return len(" ".join(self._tokens[:end]))

            token = self._tokens[start]
            if token.startswith("-"):
                # Remove an existing sign stored inside the number token.
                self._tokens[start] = token[1:]
            elif token.startswith("+"):
                # Replace an explicit positive sign instead of stacking signs.
                self._tokens[start] = f"-{token[1:]}"
            else:
                # Store the toggled sign with the numeric token.
                self._tokens[start] = f"-{token}"
            return len(" ".join(self._tokens[: start + 1]))

        # For grouped or compound operands, signs are separate parser tokens.
        sign_index = start - 1
        sign_is_unary = sign_index == 0 or (
            sign_index > 0
            and (
                self._tokens[sign_index - 1] in {"+", "-", "*", "/", "^", "("}
                or self._is_opening_token(self._tokens[sign_index - 1])
            )
        )
        if sign_index >= 0 and self._tokens[sign_index] == "-" and sign_is_unary:
            self._tokens.pop(sign_index)
            end -= 1
        else:
            self._tokens.insert(start, "-")
            end += 1
        # Return the cursor immediately after the modified operand.
        return len(" ".join(self._tokens[:end]))

    def apply_power(self, exponent: int, cursor_position: int | None = None) -> bool:
        """Apply a power shortcut to the complete operand at the cursor.

        Inputs: exponent (int) - Power to apply, typically 2 or 3.
            cursor_position (int | None) - Cursor position in the displayed
            expression, or None to use the end.
        Outputs: bool - True if an operand was found and changed.
        Side Effects: Inserts a power operator and exponent into the token list.
        How to Handle: Group compound or negative operands before exponentiation.
        Edge/Base Cases: Return False when the expression has no applicable operand.
        """
        span = self._find_operand_span(cursor_position)
        if span is None:
            return False

        start, end, _, _, _ = span
        # Compound powers and negative literals need parentheses to preserve
        # the intended order of operations when the new power is appended.
        needs_grouping = "^" in self._tokens[start:end]
        if (
            end == start + 1
            and self._tokens[start].startswith("-")
            and self._is_operand_token(self._tokens[start])
        ):
            needs_grouping = True

        # Include a separate unary minus in the grouped base, but not a binary minus.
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
            # Replace the full base with a parenthesized power expression.
            self._tokens[start:end] = [
                "(",
                *self._tokens[start:end],
                ")",
                "^",
                str(exponent),
            ]
            return True

        # A single positive operand can take the exponent directly.
        self._tokens[end:end] = ["^", str(exponent)]
        return True

    def apply_reciprocal(self, cursor_position: int | None = None) -> None:
        """Wrap the selected operand in a reciprocal expression.

        Inputs: cursor_position (int | None) - Cursor position in the displayed
            expression, or None to use the end.
        Outputs: None.
        Side Effects: Replaces an operand or inserts the start of `1/(...)`.
        How to Handle: Include a unary minus with its operand when wrapping it.
        Edge/Base Cases: With no selected operand, insert a new reciprocal template.
        """
        span = self._find_operand_span(cursor_position)
        if span is None:
            if not self._tokens:
                # Begin an empty reciprocal template; the user can enter its value.
                self._tokens.extend(["1", "/", "("])
                return

            insertion_index = len(self._tokens)
            if self._tokens[-1] in {"+", "-", "*", "/", "^"}:
                # After an operator, a reciprocal is the next operand.
                self._tokens[insertion_index:insertion_index] = ["1", "/", "("]
            else:
                # After an existing operand, multiply by the new reciprocal.
                self._tokens.extend(["*", "1", "/", "("])
            return

        start, end, _, _, _ = span
        # Keep a unary minus inside the reciprocal's grouped operand.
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

        # Replace the selected operand with an editable 1/(operand) structure.
        self._tokens[start:end] = ["1", "/", "(", *self._tokens[start:end], ")"]

    def insert_exponential(self, cursor_position: int | None = None) -> int:
        """Insert an exponential base and exponent operator.

        Inputs: cursor_position (int | None) - Cursor position in the displayed
            expression, or None to use the end.
        Outputs: int - Display cursor position immediately after the exponent
            operator.
        Side Effects: Inserts or splits tokens to create an `e^` expression.
        How to Handle: Place the insertion at the cursor and preserve any split
            operand text.
        Edge/Base Cases: Clamp cursor positions to the displayed expression bounds.
        """
        # Use the expression end by default and clamp explicit cursor requests.
        cursor_position = (
            len(self.display_string)
            if cursor_position is None
            else max(0, min(cursor_position, len(self.display_string)))
        )

        # Find whether the cursor is inside a token or between two tokens.
        token_start = 0
        insertion_index = len(self._tokens)
        for index, token in enumerate(self._tokens):
            token_end = token_start + len(token)
            if token_start <= cursor_position <= token_end:
                offset = cursor_position - token_start
                if 0 < offset < len(token) and self._is_operand_token(token):
                    # Split a number at the cursor so e^ can be inserted between
                    # its left and right portions without losing either portion.
                    left, right = token[:offset], token[offset:]
                    replacement = [left, "e", "^"]
                    if right:
                        replacement.append(right)
                    self._tokens[index : index + 1] = replacement
                    caret_index = index + 2
                    # Return the display position just after the inserted '^'.
                    return len(" ".join(self._tokens[: caret_index + 1]))
                # At a token boundary, choose the adjacent token insertion slot.
                insertion_index = index if offset == 0 else index + 1
                break

            if cursor_position <= token_end + 1:
                # A cursor in the separator is positioned after this token.
                insertion_index = index + 1
                break
            # Advance over both token text and its display separator.
            token_start = token_end + 1

        # Insert the exponential template in the resolved slot.
        self._tokens[insertion_index:insertion_index] = ["e", "^"]
        return len(" ".join(self._tokens[: insertion_index + 2]))

    def set_tokens_from_result(self, result: float) -> None:
        """
        Purpose: Prepares the parser for chained calculations after an equals sign is pressed.
        Inputs: result (float) - The final answer from the MathEngine.
        Outputs: None.
        Side Effects: Overwrites the internal token list with a single string representation of the result.
        How to Handle: Clear the current token list. Convert the float result to a string (e.g., `str(result)`) and insert it as the only item in the list. This ensures that if the user presses an operator next, it applies to the previous answer.
        Edge/Base Cases:
        - Formatting floating-point numbers to avoid unnecessary trailing zeros on the display (e.g., safely converting "10.0" to "10").
        """
        # Use an integer string for whole-valued results to avoid a trailing '.0'.
        self._tokens = [str(int(result)) if result.is_integer() else str(result)]

    def to_sympy_expr(self) -> sympy.Expr:
        """Convert the current tokenized expression to a SymPy expression.

        Inputs: None.
        Outputs: sympy.Expr - The symbolic form of the current expression.
        Side Effects: None.
        How to Handle: Preserve mathematical operators, functions, and constants
            supported by the parser.
        Edge/Base Cases: The implementation is not provided in this class.
        """
        ...

    def expr_to_numpy_func(self, expr: sympy.Expr) -> Callable:
        """Convert a SymPy expression into a callable numerical function.

        Inputs: expr (sympy.Expr) - The symbolic expression to convert.
        Outputs: Callable - A function that evaluates the expression numerically.
        Side Effects: None.
        How to Handle: Use NumPy-compatible evaluation for the expression.
        Edge/Base Cases: The implementation is not provided in this class.
        """
        ...

    def extract_coefficients(self) -> list[float]:
        """Extract numeric coefficients from the current expression.

        Inputs: None.
        Outputs: list[float] - Coefficients in expression order.
        Side Effects: None.
        How to Handle: Return coefficients in the format expected by callers.
        Edge/Base Cases: The implementation is not provided in this class.
        """
        ...

    def format_string_function(self) -> str:
        """Format the current expression as a function string.

        Inputs: None.
        Outputs: str - A formatted representation for downstream use.
        Side Effects: None.
        How to Handle: Preserve the expression's function and operator meaning.
        Edge/Base Cases: The implementation is not provided in this class.
        """
        ...
