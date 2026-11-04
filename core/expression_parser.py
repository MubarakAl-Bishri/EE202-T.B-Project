from collections.abc import Callable

import sympy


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

    def toggle_sign(self, cursor_position: int | None = None) -> None:
        """
        Purpose: Toggles the active number token between positive and negative.
        Inputs: cursor_position (int, optional) - The target index in the expression.
        Outputs: None
        Side Effects: Modifies a specific token inside the internal buffer.
        How to Handle: Locate the number token at the cursor position. If it starts
        with '-', remove the negative sign; otherwise, prepend '-'.
        Edge/Base Cases:
        - Triggering on an empty expression inserts a minus sign for the next number.
        - Triggering on an operator or outside the expression does nothing.
        """
        if not self.tokens:
            self.tokens = ["-"]
            return

        token_index = None
        if cursor_position is None:
            token_index = len(self.tokens) - 1
        elif cursor_position >= 0:
            position = 0
            for index, token in enumerate(self.tokens):
                token_end = position + len(token)
                if position <= cursor_position <= token_end:
                    token_index = index
                    break
                position = token_end + 1

        if token_index is None:
            return

        token = self.tokens[token_index]
        if token not in {"π", "e", "-π", "-e", "+π", "+e", "-"}:
            try:
                float(token)
            except ValueError:
                return

        if token == "-":
            token = ""
        elif token.startswith("-"):
            token = token[1:]
        elif token.startswith("+"):
            token = f"-{token[1:]}"
        else:
            token = f"-{token}"
        if token:
            self.tokens[token_index] = token
        else:
            self.tokens.pop(token_index)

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
