import sys
from pathlib import Path

from PyQt6.QtCore import pyqtSlot
from PyQt6.QtWidgets import QApplication, QMainWindow

from core import AngleMode
from gui import (
    Ui_ScientificCalculatorWindow,
    install_ui_refinements,
)
from gui.calculator_controller import CalculatorController

PROJECT_ROOT = Path(__file__).resolve().parent


class CalculatorWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.ui = Ui_ScientificCalculatorWindow()
        self.ui.setupUi(self)
        self.ui.expressionInput.setReadOnly(True)
        self.ui_refinements = install_ui_refinements(self, self.ui)
        self.controller = CalculatorController()
        self._connect_signals()

        stylesheet_path = PROJECT_ROOT / "qt_designer" / "style.qss"
        self.setStyleSheet(stylesheet_path.read_text(encoding="utf-8"))

    def _connect_signals(self) -> None:
        token_buttons = {
            "sinButton": "sin(",
            "cosButton": "cos(",
            "tanButton": "tan(",
            "openParenthesisButton": "(",
            "closeParenthesisButton": ")",
            "powerButton": "^",
            "squareRootButton": "√x(",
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
            button = getattr(self.ui, button_name)
            button.clicked.connect(
                lambda _checked=False, key_token=token: self._insert_token(key_token)
            )

        self.ui.clearButton.clicked.connect(self._clear_expression)
        self.ui.backspaceButton.clicked.connect(self._delete_token)
        self.ui.signButton.clicked.connect(self._toggle_sign)
        self.ui.equalsButton.clicked.connect(self._calculate)
        self.ui.degreesButton.toggled.connect(self._select_degrees)
        self.ui.radiansButton.toggled.connect(self._select_radians)

    @pyqtSlot(str)
    def _insert_token(self, token: str) -> None:
        self.controller.on_token_button_clicked(
            token, self.ui.expressionInput.cursorPosition()
        )

    @pyqtSlot()
    def _clear_expression(self) -> None:
        self.controller.on_clear_clicked()

    @pyqtSlot()
    def _delete_token(self) -> None:
        self.controller.on_delete_clicked(self.ui.expressionInput.cursorPosition())

    @pyqtSlot()
    def _toggle_sign(self) -> None:
        self.controller.on_toggle_sign_clicked(self.ui.expressionInput.cursorPosition())

    @pyqtSlot()
    def _calculate(self) -> None:
        self.controller.on_calculate_clicked()

    @pyqtSlot(bool)
    def _select_degrees(self, checked: bool) -> None:
        if checked:
            self.controller.on_angle_mode_toggled(AngleMode.DEGREE)

    @pyqtSlot(bool)
    def _select_radians(self, checked: bool) -> None:
        if checked:
            self.controller.on_angle_mode_toggled(AngleMode.RADIAN)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Scientific Calculator")
    window = CalculatorWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
