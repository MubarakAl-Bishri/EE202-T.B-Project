"""Connect the calculator interface to parsing and mathematical evaluation."""

import math
import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QButtonGroup, QMainWindow

from core import AngleMode, ErrorHandler, ExpressionParser, MathEngine
from gui.ui import Ui_ScientificCalculatorWindow

_DISPLAY_OPERATORS = {
    "*": "\N{MULTIPLICATION SIGN}",
    "/": "\N{DIVISION SIGN}",
}


class CalculatorController:
    """Own the calculator window and coordinate its GUI and core services."""

    def __init__(self) -> None:
        application = QApplication.instance()
        if application is None:
            application = QApplication(sys.argv)
        self._application = application
        self._application.setApplicationName("Scientific Calculator")

        self._window = QMainWindow()
        self._ui = Ui_ScientificCalculatorWindow()
        self._ui.setupUi(self._window)
        self._parser = ExpressionParser()
        self._calc_engine = MathEngine()
        self._error_handler = ErrorHandler()
        self._angle_group = QButtonGroup(self._window)
        self._angle_group.setExclusive(True)
        self._angle_group.addButton(self._ui.degreesButton)
        self._angle_group.addButton(self._ui.radiansButton)

        self.init_ui()
        self._connect_signals()
        stylesheet_path = (
            Path(__file__).resolve().parents[1] / "qt_designer" / "style.qss"
        )
        self._window.setStyleSheet(stylesheet_path.read_text(encoding="utf-8"))

    def run(self) -> int:
        """Show the calculator and start the Qt event loop."""
        self._window.show()
        return self._application.exec()

    def init_ui(self) -> None:
        """Initialize angle mode, expression display, and initial result."""
        mode = (
            AngleMode.RADIAN if self._ui.radiansButton.isChecked() else AngleMode.DEGREE
        )
        self._calc_engine.set_angle_mode(mode)
        self._ui.expressionInput.setReadOnly(True)
        self._ui.expressionInput.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._ui.resultLabel.setWordWrap(True)
        self._set_result_text("0")
        self._sync_display()

    def _connect_signals(self) -> None:
        token_buttons = {
            "sinButton": "sin(",
            "cosButton": "cos(",
            "tanButton": "tan(",
            "openParenthesisButton": "(",
            "closeParenthesisButton": ")",
            "powerButton": "^",
            "squareRootButton": "√(",
            "asinButton": "asin(",
            "acosButton": "acos(",
            "atanButton": "atan(",
            "digit7Button": "7",
            "digit8Button": "8",
            "digit9Button": "9",
            "divideButton": "/",
            "naturalLogButton": "ln(",
            "logButton": "log(",
            "exponentialButton": "e^x(",
            "digit4Button": "4",
            "digit5Button": "5",
            "digit6Button": "6",
            "multiplyButton": "*",
            "piButton": "π",
            "eulerButton": "e",
            "digit1Button": "1",
            "digit2Button": "2",
            "digit3Button": "3",
            "subtractButton": "-",
            "reciprocalButton": "1/x(",
            "squareButton": "x²(",
            "cubeButton": "x³(",
            "digit0Button": "0",
            "decimalButton": ".",
            "addButton": "+",
        }
        for button_name, token in token_buttons.items():
            button = getattr(self._ui, button_name)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.clicked.connect(
                lambda _checked=False, value=token: self.on_token_button_clicked(value)
            )

        for button in (
            self._ui.clearButton,
            self._ui.backspaceButton,
            self._ui.signButton,
            self._ui.equalsButton,
            self._ui.degreesButton,
            self._ui.radiansButton,
        ):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self._ui.clearButton.clicked.connect(self.on_clear_clicked)
        self._ui.backspaceButton.clicked.connect(self.on_delete_clicked)
        self._ui.signButton.clicked.connect(self.on_toggle_sign_clicked)
        self._ui.equalsButton.clicked.connect(self.on_calculate_clicked)
        self._ui.degreesButton.toggled.connect(
            lambda checked: checked and self.on_angle_mode_toggled(AngleMode.DEGREE)
        )
        self._ui.radiansButton.toggled.connect(
            lambda checked: checked and self.on_angle_mode_toggled(AngleMode.RADIAN)
        )

    def on_token_button_clicked(self, token: str) -> None:
        """Append keypad input or apply a scientific-operation shortcut."""
        if not token:
            return

        if token == "e^x(":
            self._parser.insert_exponential()
        elif token in {"x²(", "x³("}:
            exponent = 2 if token == "x²(" else 3
            if not self._parser.apply_power(exponent):
                return
        elif token == "1/x(":
            self._parser.apply_reciprocal()
        else:
            if not self._parser.token_list and token in {"*", "/", "^"}:
                return
            self._parser.add_token(token)

        self._set_result_text("0")
        self._sync_display()

    def on_delete_clicked(self) -> None:
        """Delete the final token or digit from the expression."""
        self._parser.delete_token()
        self._set_result_text("0")
        self._sync_display()

    def on_clear_clicked(self) -> None:
        """Clear the expression and reset the result."""
        self._parser.clear()
        self._set_result_text("0")
        self._sync_display()

    def on_angle_mode_toggled(self, mode: AngleMode) -> None:
        """Set the calculation engine's trigonometric angle mode."""
        self._calc_engine.set_angle_mode(mode)

    def on_calculate_clicked(self) -> None:
        """Validate and evaluate the current expression."""
        tokens = self._parser.token_list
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
            result = self._calc_engine.evaluate(tokens)
            if not math.isfinite(result):
                raise OverflowError("The result is not finite.")
        except (ArithmeticError, TypeError, ValueError) as error:
            _, message = self._error_handler.translate_exception(error)
            self._show_error(message)
            return

        self._set_result_text(self._format_result(result))
        self._sync_display()

    def on_toggle_sign_clicked(self) -> None:
        """Toggle the sign of the final operand."""
        self._parser.toggle_sign()
        self._set_result_text("0")
        self._sync_display()

    def _show_error(self, message: str) -> None:
        self._set_result_text(message, is_error=True)

    def _set_result_text(self, text: str, *, is_error: bool = False) -> None:
        label = self._ui.resultLabel
        label.setProperty("error", is_error)
        label.style().unpolish(label)
        label.style().polish(label)
        label.setText(text)

    def _sync_display(self) -> None:
        expression = self._parser.display_string
        for operator, glyph in _DISPLAY_OPERATORS.items():
            expression = expression.replace(operator, glyph)
        self._ui.expressionInput.setText(expression)

    @staticmethod
    def _format_result(result: float) -> str:
        return "0" if result == 0 else format(result, ".12g")
