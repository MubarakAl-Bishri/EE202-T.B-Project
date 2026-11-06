"""Connect calculator UI events to expression parsing and evaluation."""

import math

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QSizePolicy

from core import AngleMode, ErrorHandler, ExpressionParser, MathEngine
from gui.ui import Ui_ScientificCalculatorWindow

_DISPLAY_OPERATORS = {
    # Keep parser operators ASCII while rendering familiar calculator glyphs.
    "*": "\N{MULTIPLICATION SIGN}",
    "/": "\N{DIVISION SIGN}",
}


class CalculatorController:
    """Connect calculator widgets to parsing, evaluation, and result display."""

    # Bound input size so accidental or pasted expressions stay manageable.
    MAX_EXPRESSION_LENGTH = 256

    def __init__(self, ui: Ui_ScientificCalculatorWindow) -> None:
        """Create the controller and its calculation helpers.

        Inputs: ui (Ui_ScientificCalculatorWindow) - The generated calculator UI.
        Outputs: None.
        Side Effects: Creates parser, engine, and error-handler instances.
        How to Handle: Call `init_ui` after construction to initialize widget state.
        Edge/Base Cases: None.
        """
        # Retain the widgets and create one shared set of calculation services.
        self._ui = ui
        self._parser = ExpressionParser()
        self._calc_engine = MathEngine()
        self._error_handler = ErrorHandler()

    def init_ui(self) -> None:
        """Initialize calculator display settings and angle mode.

        Inputs: None.
        Outputs: None.
        Side Effects: Configures the expression and result widgets and engine mode.
        How to Handle: Call once after the UI widgets have been created.
        Edge/Base Cases: The checked radians button selects radian mode; otherwise
            degree mode is used.
        """
        # Keep the engine's initial mode consistent with the currently checked button.
        mode = (
            AngleMode.RADIAN if self._ui.radiansButton.isChecked() else AngleMode.DEGREE
        )
        self._calc_engine.set_angle_mode(mode)
        # Input is edited through calculator buttons so raw and rendered positions
        # can be kept synchronized by the controller.
        self._ui.expressionInput.setReadOnly(True)
        self._sync_display(0)
        self._ui.resultLabel.setWordWrap(True)
        self._ui.resultLabel.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self._ui.resultLabel.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        self._set_result_text("0")

    def on_token_button_clicked(
        self, token: str, cursor_position: int | None = None
    ) -> None:
        """Handle insertion of a keypad token or calculator shortcut.

        Inputs: token (str) - Button token or shortcut identifier.
            cursor_position (int | None) - Display cursor position, or None to
            insert at the expression's end.
        Outputs: None.
        Side Effects: May update parser tokens, result text, expression display,
            and cursor position.
        How to Handle: Enforce expression-length limits and route specialized
            shortcuts to their parser operations.
        Edge/Base Cases: Empty tokens and leading binary operators are ignored.
        """
        if not token:
            return

        # Capture the current expression and translate the GUI's display cursor,
        # whose glyphs/spaces may differ from the parser's canonical text.
        current_expression = self._parser.display_string
        raw_cursor = (
            len(current_expression)
            if cursor_position is None
            else self._display_to_raw_position(cursor_position)
        )

        if token == "e^x(":
            # Apply the shortcut's reserved length allowance before changing tokens.
            if len(current_expression) + 4 > self.MAX_EXPRESSION_LENGTH:
                self._show_error(
                    f"Expressions are limited to {self.MAX_EXPRESSION_LENGTH} characters."
                )
                return
            exponent_cursor = self._parser.insert_exponential(raw_cursor)
            self._set_result_text("0")
            self._sync_display(exponent_cursor)
            return

        if token in {"x²(", "x³("}:
            # These shortcuts act on a complete operand instead of inserting a
            # literal function token.
            exponent = 2 if token == "x²(" else 3
            if (
                len(current_expression) + len(str(exponent)) + 3
                > self.MAX_EXPRESSION_LENGTH
            ):
                self._show_error(
                    f"Expressions are limited to {self.MAX_EXPRESSION_LENGTH} characters."
                )
                return
            if self._parser.apply_power(exponent, raw_cursor):
                self._set_result_text("0")
                self._sync_display()
            return

        if token == "1/x(":
            # Reciprocal insertion adds a fixed six-character template at most.
            if len(current_expression) + 6 > self.MAX_EXPRESSION_LENGTH:
                self._show_error(
                    f"Expressions are limited to {self.MAX_EXPRESSION_LENGTH} characters."
                )
                return
            self._parser.apply_reciprocal(raw_cursor)
            self._set_result_text("0")
            self._sync_display()
            return

        # A binary operator cannot begin a meaningful calculator expression.
        if not current_expression and token in {"*", "/", "^"}:
            return

        # Account for an inter-token display space when the expression is nonempty.
        if (
            len(current_expression) + len(token) + bool(self._parser.token_list)
            > self.MAX_EXPRESSION_LENGTH
        ):
            self._show_error(
                f"Expressions are limited to {self.MAX_EXPRESSION_LENGTH} characters."
            )
            return

        # Let the parser handle number grouping and cursor-aware insertion.
        self._parser.add_token(token, raw_cursor)
        self._set_result_text("0")
        updated_expression = self._parser.display_string
        if updated_expression == current_expression:
            # Duplicate/invalid edits may leave the expression untouched.
            next_position = raw_cursor
        elif raw_cursor >= len(current_expression):
            # An insertion at the end should leave the cursor at the new end.
            next_position = None
        else:
            # For an interior edit, find the insertion's new canonical position.
            next_position = self._inserted_token_cursor(
                current_expression, updated_expression, raw_cursor, token
            )
        self._sync_display(next_position)

    def on_delete_clicked(self, cursor_position: int | None = None) -> None:
        """Delete the token character or item immediately before the cursor.

        Inputs: cursor_position (int | None) - Display cursor position, or None
            to delete from the end.
        Outputs: None.
        Side Effects: Updates parser tokens, the expression display, cursor, and
            result label.
        How to Handle: Convert display positions to parser positions before
            deleting and then synchronize the rendered expression.
        Edge/Base Cases: Cursor positions are clamped to the displayed expression.
        """
        # Save both cursor coordinate systems before mutating the parser.
        old_display = self._ui.expressionInput.text()
        display_position = (
            len(old_display)
            if cursor_position is None
            else max(0, min(cursor_position, len(old_display)))
        )
        raw_cursor = (
            None
            if cursor_position is None
            else self._display_to_raw_position(cursor_position)
        )
        self._parser.delete_token(raw_cursor)
        # Compute the new rendered string so the visible cursor can be restored
        # relative to the changed part rather than jumping to the end.
        new_display, _, _, _ = self._expression_rendering()
        self._sync_display()
        if cursor_position is not None:
            self._ui.expressionInput.setCursorPosition(
                self._position_after_display_change(
                    old_display, new_display, display_position
                )
            )
        self._set_result_text("0")

    @staticmethod
    def _position_after_display_change(
        old_display: str, new_display: str, position: int
    ) -> int:
        """Map a cursor position across a localized display-string edit.

        Inputs: old_display (str) - Expression before the edit.
            new_display (str) - Expression after the edit.
            position (int) - Cursor position before the edit.
        Outputs: int - Corresponding cursor position in the updated display.
        Side Effects: None.
        How to Handle: Preserve positions in the unchanged prefix or suffix.
        Edge/Base Cases: Positions inside the changed region move to its start.
        """
        prefix_length = 0
        while (
            prefix_length < len(old_display)
            and prefix_length < len(new_display)
            and old_display[prefix_length] == new_display[prefix_length]
        ):
            # The unchanged prefix identifies the beginning of the edited region.
            prefix_length += 1

        suffix_length = 0
        while (
            suffix_length < len(old_display) - prefix_length
            and suffix_length < len(new_display) - prefix_length
            and old_display[-suffix_length - 1] == new_display[-suffix_length - 1]
        ):
            # The unchanged suffix lets positions after the edit keep their offset.
            suffix_length += 1

        # Derive the changed-region boundaries in both old and new strings.
        old_change_end = len(old_display) - suffix_length
        new_change_end = len(new_display) - suffix_length
        if position <= prefix_length:
            return position
        if position >= old_change_end:
            return new_change_end + position - old_change_end
        # A cursor that was inside removed text moves to the start of the edit.
        return prefix_length

    def on_clear_clicked(self) -> None:
        """Clear the expression and reset the result display.

        Inputs: None.
        Outputs: None.
        Side Effects: Clears parser tokens and updates both calculator displays.
        How to Handle: Reset the cursor to the beginning of the expression.
        Edge/Base Cases: Clearing an empty expression is safe.
        """
        self._parser.clear()
        self._sync_display(0)
        self._set_result_text("0")

    def on_angle_mode_toggled(self, mode: AngleMode) -> None:
        """Update the engine's angle mode from the selected UI option.

        Inputs: mode (AngleMode) - The selected degree or radian mode.
        Outputs: None.
        Side Effects: Updates the calculation engine's angle mode.
        How to Handle: Pass the mode represented by the checked selector.
        Edge/Base Cases: None.
        """
        self._calc_engine.set_angle_mode(mode)

    def on_calculate_clicked(self) -> None:
        """Validate and evaluate the current expression.

        Inputs: None.
        Outputs: None.
        Side Effects: Displays either the formatted result or a translated error.
        How to Handle: Validate syntax before evaluation and reject non-finite
            results.
        Edge/Base Cases: Empty, malformed, or mathematically invalid expressions
            are shown as user-facing errors.
        """
        tokens = self._parser.token_list.copy()

        # Reject malformed expressions before invoking the math engine.
        if not self._error_handler.validate_syntax(tokens):
            error = (
                ValueError("Empty expression")
                if not tokens
                else SyntaxError("Invalid expression syntax.")
            )
            _, message = self._error_handler.translate_exception(error)
            self._show_error(message)
            return

        try:
            # Reject infinities and NaN even if an operation returned them without
            # raising (for example, an overflowing exponential).
            result = self._calc_engine.evaluate(tokens)
            if not math.isfinite(result):
                raise OverflowError("The result is not finite.")
        except (ArithmeticError, TypeError, ValueError) as error:
            # Translate calculation failures into text intended for the result label.
            _, message = self._error_handler.translate_exception(error)
            self._show_error(message)
            return

        self._set_result_text(self._format_result(result))
        self._sync_display()

    def on_toggle_sign_clicked(self, cursor_position: int | None = None) -> None:
        """Toggle the sign of the operand at the current cursor position.

        Inputs: cursor_position (int | None) - Display cursor position, or None
            to use the expression's end.
        Outputs: None.
        Side Effects: May update parser tokens and synchronizes display and cursor.
        How to Handle: Translate the display cursor to a parser-token position.
        Edge/Base Cases: If there is no operand, retain the cursor position.
        """
        raw_cursor = (
            None
            if cursor_position is None
            else self._display_to_raw_position(cursor_position)
        )
        # The parser returns a cursor when it found an operand; otherwise preserve
        # the previous cursor location.
        updated_cursor = self._parser.toggle_sign(raw_cursor)
        self._set_result_text("0")
        self._sync_display(raw_cursor if updated_cursor is None else updated_cursor)

    def _show_error(self, message: str) -> None:
        """Display an error message using the result label's error styling.

        Inputs: message (str) - User-facing error text.
        Outputs: None.
        Side Effects: Updates and restyles the result label.
        How to Handle: Use for validation and calculation errors.
        Edge/Base Cases: None.
        """
        self._set_result_text(message, is_error=True)

    def _set_result_text(self, text: str, *, is_error: bool = False) -> None:
        """Update the result label and its error-state styling.

        Inputs: text (str) - Text to display.
            is_error (bool) - Whether the label should use error styling.
        Outputs: None.
        Side Effects: Changes the result label property, style, and text.
        How to Handle: Set the error property before refreshing the widget style.
        Edge/Base Cases: Normal results clear the error state by default.
        """
        label = self._ui.resultLabel
        # Qt style sheets may cache property-dependent styles; repolish after change.
        label.setProperty("error", is_error)
        label.style().unpolish(label)
        label.style().polish(label)
        label.setText(text)

    def _expression_rendering(
        self,
    ) -> tuple[str, list[int], list[int], list[tuple[int, int, int]]]:
        """Render parser tokens and build cursor and superscript mappings.

        Inputs: None.
        Outputs: tuple - Rendered expression, raw-to-display positions,
            display-to-raw positions, and superscript display ranges.
        Side Effects: None.
        How to Handle: Render operators as display glyphs and track exponent
            depth while preserving cursor mappings to parser text.
        Edge/Base Cases: An empty expression returns an empty rendered string and
            position mappings for the empty buffer.
        """
        # Build the display from canonical tokens while retaining index mappings
        # back to the parser's space-separated string.
        tokens = self._parser.token_list
        canonical = self._parser.display_string
        rendered: list[str] = []
        script_depths: list[int] = []
        # Each canonical cursor boundary maps to a visible boundary and vice versa.
        raw_to_display = [0] * (len(canonical) + 1)
        display_to_raw = [0]
        raw_position = 0
        # Determine superscript depth before rendering so nested powers can stack.
        token_script_depths = [0] * len(tokens)
        for index, token in enumerate(tokens[:-1]):
            if token != "^":
                continue
            # A unary sign directly following '^' belongs to its exponent.
            exponent_start = index + 1
            if tokens[exponent_start] in {"+", "-"}:
                exponent_start += 1
            if exponent_start >= len(tokens):
                continue

            # Nested powers increase the superscript depth relative to their base.
            exponent_depth = token_script_depths[index] + 1
            if "(" in tokens[exponent_start]:
                # Parenthesized exponents span tokens until their nesting returns to zero.
                depth = 0
                exponent_end = exponent_start
                for exponent_index in range(exponent_start, len(tokens)):
                    exponent_end = exponent_index
                    depth += tokens[exponent_index].count("(")
                    depth -= tokens[exponent_index].count(")")
                    if depth == 0:
                        break
            else:
                # A non-group exponent is the single following token.
                exponent_end = exponent_start

            if exponent_start > index + 1:
                # Keep the exponent's unary sign in the same superscript as its value.
                token_script_depths[index + 1] = max(
                    token_script_depths[index + 1], exponent_depth
                )
            for exponent_index in range(exponent_start, exponent_end + 1):
                token_script_depths[exponent_index] = max(
                    token_script_depths[exponent_index], exponent_depth
                )

        def is_unary_sign(index: int) -> bool:
            """Check whether the token at an index acts as a unary sign."""
            return tokens[index] in {"+", "-"} and (
                index == 0
                or tokens[index - 1] in {"+", "-", "*", "/", "^", "("}
                or tokens[index - 1].endswith("(")
            )

        for index, token in enumerate(tokens):
            if index:
                # Suppress separators around powers, inside superscripts, and
                # between a unary sign and the operand it qualifies.
                suppress_space = (
                    token == "^"
                    or tokens[index - 1] == "^"
                    or (
                        token_script_depths[index] > 0
                        and token_script_depths[index - 1] > 0
                    )
                    or (index > 0 and is_unary_sign(index - 1))
                )
                raw_to_display[raw_position] = len(rendered)
                # A token separator exists in canonical text even when the UI
                # intentionally omits it from the rendered expression.
                raw_position += 1
                if suppress_space:
                    raw_to_display[raw_position] = len(rendered)
                    display_to_raw[-1] = raw_position
                else:
                    rendered.append(" ")
                    script_depths.append(0)
                    raw_to_display[raw_position] = len(rendered)
                    display_to_raw.append(raw_position)

            for character in token:
                raw_to_display[raw_position] = len(rendered)
                if token == "^" and index == len(tokens) - 1:
                    # Preserve a trailing power operator visibly so the user can
                    # see and continue an incomplete exponent expression.
                    rendered.append("^")
                    script_depths.append(0)
                    raw_position += 1
                    raw_to_display[raw_position] = len(rendered)
                    display_to_raw.append(raw_position)
                elif token != "^":
                    # Render display-only operator symbols while tracking the
                    # superscript depth for each visible character.
                    rendered.append(_DISPLAY_OPERATORS.get(character, character))
                    script_depths.append(token_script_depths[index])
                    raw_position += 1
                    raw_to_display[raw_position] = len(rendered)
                    display_to_raw.append(raw_position)
                else:
                    # Interior power markers control formatting but are hidden.
                    raw_position += 1
                    raw_to_display[raw_position] = len(rendered)
                    display_to_raw[-1] = raw_position

        # Compress per-character depth into contiguous ranges for the display widget.
        script_ranges: list[tuple[int, int, int]] = []
        range_start: int | None = None
        range_depth = 0
        for position, depth in enumerate((*script_depths, 0)):
            if depth == range_depth and depth > 0:
                continue
            if range_depth > 0 and range_start is not None:
                # Close the previous superscript run when its depth changes.
                script_ranges.append((range_start, position, range_depth))
                range_start = None
            if depth > 0:
                # Begin a new run at the first character with this superscript depth.
                range_start = position
            range_depth = depth

        return "".join(rendered), raw_to_display, display_to_raw, script_ranges

    def _display_to_raw_position(self, position: int) -> int:
        """Convert a rendered cursor position to a parser-string position.

        Inputs: position (int) - Cursor position in the rendered expression.
        Outputs: int - Corresponding position in the parser's canonical text.
        Side Effects: None.
        How to Handle: Use the display mapping and clamp the requested position.
        Edge/Base Cases: Positions outside the rendered string map to an endpoint.
        """
        _, _, display_to_raw, _ = self._expression_rendering()
        # Clamp GUI coordinates because the mapping has one entry per display boundary.
        position = max(0, min(position, len(display_to_raw) - 1))
        return display_to_raw[position]

    def _sync_display(self, raw_cursor_position: int | None = None) -> None:
        """Refresh the expression widget from parser tokens.

        Inputs: raw_cursor_position (int | None) - Parser-string cursor position,
            or None to place the cursor at the display's end.
        Outputs: None.
        Side Effects: Updates the rendered expression, superscript ranges, and
            display cursor.
        How to Handle: Rebuild the display and map the requested cursor position.
        Edge/Base Cases: Cursor positions are clamped to valid expression bounds.
        """
        display, raw_to_display, _, script_ranges = self._expression_rendering()
        # Refresh both visible text and its superscript styling metadata together.
        self._ui.expressionInput.setText(display)
        self._ui.expressionInput.set_script_ranges(script_ranges)
        if raw_cursor_position is None:
            # Default button actions place the caret after the latest input.
            position = len(display)
        else:
            # Parser and display positions differ when spaces or glyph substitutions
            # are hidden, so translate through the precomputed mapping.
            raw_position = max(0, min(raw_cursor_position, len(raw_to_display) - 1))
            position = raw_to_display[raw_position]
        self._ui.expressionInput.setCursorPosition(position)

    @staticmethod
    def _inserted_token_cursor(
        old_expression: str,
        new_expression: str,
        old_position: int,
        token: str,
    ) -> int:
        """Find the cursor position immediately after an inserted token.

        Inputs: old_expression (str) - Expression before insertion.
            new_expression (str) - Expression after insertion.
            old_position (int) - Previous parser cursor position.
            token (str) - Token that was inserted.
        Outputs: int - Cursor position after the inserted token.
        Side Effects: None.
        How to Handle: Search for the inserted token after the unchanged prefix.
        Edge/Base Cases: If it cannot be located, return a clamped position based
            on the previous cursor.
        """
        # Find the unchanged prefix to avoid matching a repeated token earlier
        # in the expression than the position where insertion occurred.
        prefix_length = 0
        while (
            prefix_length < old_position
            and prefix_length < len(old_expression)
            and prefix_length < len(new_expression)
            and old_expression[prefix_length] == new_expression[prefix_length]
        ):
            prefix_length += 1

        inserted_at = new_expression.find(token, prefix_length)
        if inserted_at == -1:
            # Number merging or token normalization can prevent an exact substring match.
            return min(old_position + len(token), len(new_expression))
        # Place the caret immediately after the first inserted-token match.
        return inserted_at + len(token)

    @staticmethod
    def _format_result(result: float) -> str:
        """Format a numerical result for the calculator display.

        Inputs: result (float) - Calculation result.
        Outputs: str - Compact decimal representation.
        Side Effects: None.
        How to Handle: Use up to 12 significant digits and normalize zero.
        Edge/Base Cases: Positive and negative zero display as '0'.
        """
        return "0" if result == 0 else format(result, ".12g")
