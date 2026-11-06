import math

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QSizePolicy

from core import AngleMode, ErrorHandler, ExpressionParser, MathEngine
from gui.ui import Ui_ScientificCalculatorWindow

_DISPLAY_OPERATORS = {
    "*": "\N{MULTIPLICATION SIGN}",
    "/": "\N{DIVISION SIGN}",
}


class CalculatorController:
    MAX_EXPRESSION_LENGTH = 256

    def __init__(self, ui: Ui_ScientificCalculatorWindow) -> None:
        self.ui = ui
        self.parser = ExpressionParser()
        self.calc_engine = MathEngine()
        self.error_handler = ErrorHandler()

    def init_ui(self) -> None:
        mode = (
            AngleMode.RADIAN if self.ui.radiansButton.isChecked() else AngleMode.DEGREE
        )
        self.calc_engine.set_angle_mode(mode)
        self.ui.expressionInput.setReadOnly(True)
        self._sync_display(0)
        self.ui.resultLabel.setWordWrap(True)
        self.ui.resultLabel.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.ui.resultLabel.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        self._set_result_text("0")

    def on_token_button_clicked(
        self, token: str, cursor_position: int | None = None
    ) -> None:
        if not token:
            return

        current_expression = self.parser.display_string
        raw_cursor = (
            len(current_expression)
            if cursor_position is None
            else self._display_to_raw_position(cursor_position)
        )

        if token == "e^x(":
            if len(current_expression) + 4 > self.MAX_EXPRESSION_LENGTH:
                self._show_error(
                    f"Expressions are limited to {self.MAX_EXPRESSION_LENGTH} characters."
                )
                return
            exponent_cursor = self.parser.insert_exponential(raw_cursor)
            self._set_result_text("0")
            self._sync_display(exponent_cursor)
            return

        if token in {"x²(", "x³("}:
            exponent = 2 if token == "x²(" else 3
            if (
                len(current_expression) + len(str(exponent)) + 3
                > self.MAX_EXPRESSION_LENGTH
            ):
                self._show_error(
                    f"Expressions are limited to {self.MAX_EXPRESSION_LENGTH} characters."
                )
                return
            if self.parser.apply_power(exponent, raw_cursor):
                self._set_result_text("0")
                self._sync_display()
            return

        if token == "1/x(":
            if len(current_expression) + 6 > self.MAX_EXPRESSION_LENGTH:
                self._show_error(
                    f"Expressions are limited to {self.MAX_EXPRESSION_LENGTH} characters."
                )
                return
            self.parser.apply_reciprocal(raw_cursor)
            self._set_result_text("0")
            self._sync_display()
            return

        if not current_expression and token in {"*", "/", "^"}:
            return

        if (
            len(current_expression) + len(token) + bool(self.parser.token_list)
            > self.MAX_EXPRESSION_LENGTH
        ):
            self._show_error(
                f"Expressions are limited to {self.MAX_EXPRESSION_LENGTH} characters."
            )
            return

        self.parser.add_token(token, raw_cursor)
        self._set_result_text("0")
        updated_expression = self.parser.display_string
        if updated_expression == current_expression:
            next_position = raw_cursor
        elif raw_cursor >= len(current_expression):
            next_position = None
        else:
            next_position = self._inserted_token_cursor(
                current_expression, updated_expression, raw_cursor, token
            )
        self._sync_display(next_position)

    def on_delete_clicked(self, cursor_position: int | None = None) -> None:
        old_display = self.ui.expressionInput.text()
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
        self.parser.delete_token(raw_cursor)
        new_display, _, _, _ = self._expression_rendering()
        self._sync_display()
        if cursor_position is not None:
            self.ui.expressionInput.setCursorPosition(
                self._position_after_display_change(
                    old_display, new_display, display_position
                )
            )
        self._set_result_text("0")

    @staticmethod
    def _position_after_display_change(
        old_display: str, new_display: str, position: int
    ) -> int:
        prefix_length = 0
        while (
            prefix_length < len(old_display)
            and prefix_length < len(new_display)
            and old_display[prefix_length] == new_display[prefix_length]
        ):
            prefix_length += 1

        suffix_length = 0
        while (
            suffix_length < len(old_display) - prefix_length
            and suffix_length < len(new_display) - prefix_length
            and old_display[-suffix_length - 1] == new_display[-suffix_length - 1]
        ):
            suffix_length += 1

        old_change_end = len(old_display) - suffix_length
        new_change_end = len(new_display) - suffix_length
        if position <= prefix_length:
            return position
        if position >= old_change_end:
            return new_change_end + position - old_change_end
        return prefix_length

    def on_clear_clicked(self) -> None:
        self.parser.clear()
        self._sync_display(0)
        self._set_result_text("0")

    def on_angle_mode_toggled(self, mode: AngleMode) -> None:
        self.calc_engine.set_angle_mode(mode)

    def on_calculate_clicked(self) -> None:
        tokens = self.parser.token_list.copy()

        if not self.error_handler.validate_syntax(tokens):
            error = (
                ValueError("Empty expression")
                if not tokens
                else SyntaxError("Invalid expression syntax.")
            )
            _, message = self.error_handler.translate_exception(error)
            self._show_error(message)
            return

        try:
            result = self.calc_engine.evaluate(tokens)
            if not math.isfinite(result):
                raise OverflowError("The result is not finite.")
        except (ArithmeticError, TypeError, ValueError) as error:
            _, message = self.error_handler.translate_exception(error)
            self._show_error(message)
            return

        self._set_result_text(self._format_result(result))
        self._sync_display()

    def on_toggle_sign_clicked(self, cursor_position: int | None = None) -> None:
        raw_cursor = (
            None
            if cursor_position is None
            else self._display_to_raw_position(cursor_position)
        )
        updated_cursor = self.parser.toggle_sign(raw_cursor)
        self._set_result_text("0")
        self._sync_display(raw_cursor if updated_cursor is None else updated_cursor)

    def _show_error(self, message: str) -> None:
        self._set_result_text(message, is_error=True)

    def _set_result_text(self, text: str, *, is_error: bool = False) -> None:
        label = self.ui.resultLabel
        label.setProperty("error", is_error)
        label.style().unpolish(label)
        label.style().polish(label)
        label.setText(text)

    def _expression_rendering(
        self,
    ) -> tuple[str, list[int], list[int], list[tuple[int, int, int]]]:
        tokens = self.parser.token_list
        canonical = self.parser.display_string
        rendered: list[str] = []
        script_depths: list[int] = []
        raw_to_display = [0] * (len(canonical) + 1)
        display_to_raw = [0]
        raw_position = 0
        token_script_depths = [0] * len(tokens)
        for index, token in enumerate(tokens[:-1]):
            if token != "^":
                continue
            exponent_start = index + 1
            if tokens[exponent_start] in {"+", "-"}:
                exponent_start += 1
            if exponent_start >= len(tokens):
                continue

            exponent_depth = token_script_depths[index] + 1
            if "(" in tokens[exponent_start]:
                depth = 0
                exponent_end = exponent_start
                for exponent_index in range(exponent_start, len(tokens)):
                    exponent_end = exponent_index
                    depth += tokens[exponent_index].count("(")
                    depth -= tokens[exponent_index].count(")")
                    if depth == 0:
                        break
            else:
                exponent_end = exponent_start

            if exponent_start > index + 1:
                token_script_depths[index + 1] = max(
                    token_script_depths[index + 1], exponent_depth
                )
            for exponent_index in range(exponent_start, exponent_end + 1):
                token_script_depths[exponent_index] = max(
                    token_script_depths[exponent_index], exponent_depth
                )

        def is_unary_sign(index: int) -> bool:
            return tokens[index] in {"+", "-"} and (
                index == 0
                or tokens[index - 1] in {"+", "-", "*", "/", "^", "("}
                or tokens[index - 1].endswith("(")
            )

        for index, token in enumerate(tokens):
            if index:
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
                    rendered.append("^")
                    script_depths.append(0)
                    raw_position += 1
                    raw_to_display[raw_position] = len(rendered)
                    display_to_raw.append(raw_position)
                elif token != "^":
                    rendered.append(_DISPLAY_OPERATORS.get(character, character))
                    script_depths.append(token_script_depths[index])
                    raw_position += 1
                    raw_to_display[raw_position] = len(rendered)
                    display_to_raw.append(raw_position)
                else:
                    raw_position += 1
                    raw_to_display[raw_position] = len(rendered)
                    display_to_raw[-1] = raw_position

        script_ranges: list[tuple[int, int, int]] = []
        range_start: int | None = None
        range_depth = 0
        for position, depth in enumerate((*script_depths, 0)):
            if depth == range_depth and depth > 0:
                continue
            if range_depth > 0 and range_start is not None:
                script_ranges.append((range_start, position, range_depth))
                range_start = None
            if depth > 0:
                range_start = position
            range_depth = depth

        return "".join(rendered), raw_to_display, display_to_raw, script_ranges

    def _display_to_raw_position(self, position: int) -> int:
        _, _, display_to_raw, _ = self._expression_rendering()
        position = max(0, min(position, len(display_to_raw) - 1))
        return display_to_raw[position]

    def _sync_display(self, raw_cursor_position: int | None = None) -> None:
        display, raw_to_display, _, script_ranges = self._expression_rendering()
        self.ui.expressionInput.setText(display)
        self.ui.expressionInput.set_script_ranges(script_ranges)
        if raw_cursor_position is None:
            position = len(display)
        else:
            raw_position = max(0, min(raw_cursor_position, len(raw_to_display) - 1))
            position = raw_to_display[raw_position]
        self.ui.expressionInput.setCursorPosition(position)

    @staticmethod
    def _inserted_token_cursor(
        old_expression: str,
        new_expression: str,
        old_position: int,
        token: str,
    ) -> int:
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
            return min(old_position + len(token), len(new_expression))
        return inserted_at + len(token)

    @staticmethod
    def _format_result(result: float) -> str:
        return "0" if result == 0 else format(result, ".12g")
