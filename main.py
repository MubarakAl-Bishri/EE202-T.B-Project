import sys
from pathlib import Path

from PyQt6.QtCore import (
    QEasingCurve,
    QEvent,
    Qt,
    QTimer,
    QVariantAnimation,
    pyqtSignal,
    pyqtSlot,
)
from PyQt6.QtGui import QColor, QPainter, QTextCharFormat, QTextCursor
from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QMainWindow,
    QTextEdit,
    QToolButton,
    QWidget,
)

from core import AngleMode
from gui import (
    Ui_ScientificCalculatorWindow,
    install_ui_refinements,
)
from gui.calculator_controller import CalculatorController

PROJECT_ROOT = Path(__file__).resolve().parent


class CaretOverlay(QWidget):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._opacity = 1.0
        self._animation = QVariantAnimation(self)
        self._animation.setStartValue(1.0)
        self._animation.setKeyValueAt(0.5, 0.12)
        self._animation.setEndValue(1.0)
        flash_time = QApplication.cursorFlashTime()
        self._animation.setDuration(flash_time if flash_time > 0 else 1000)
        self._animation.setLoopCount(-1)
        self._animation.setEasingCurve(QEasingCurve.Type.InOutSine)
        self._animation.valueChanged.connect(self._set_opacity)
        self._animation.start()

    def _set_opacity(self, opacity: float) -> None:
        self._opacity = opacity
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        color = QColor("#60A5FA")
        color.setAlphaF(self._opacity)
        painter.fillRect(self.rect(), color)


class RichExpressionEdit(QTextEdit):
    calculateRequested = pyqtSignal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setAcceptRichText(False)
        self.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setMinimumHeight(60)
        self.setMaximumHeight(64)
        self.document().setDocumentMargin(12)
        self.setCursorWidth(0)
        self._script_ranges: list[tuple[int, int, int]] = []
        self._vertical_cursor_stack: list[tuple[int, int]] = []
        self._active_script_depth = 0
        self._caret = CaretOverlay(self.viewport())
        self.cursorPositionChanged.connect(self._update_caret)
        self.selectionChanged.connect(self._update_caret)
        self.textChanged.connect(self._update_caret)
        self._update_caret()

    def text(self) -> str:
        return self.toPlainText()

    def setText(self, text: str) -> None:
        self._vertical_cursor_stack.clear()
        self._active_script_depth = 0
        self.setCurrentCharFormat(QTextCharFormat())
        self.setPlainText(text)
        self.setCurrentCharFormat(QTextCharFormat())

    def cursorPosition(self) -> int:
        return self.textCursor().position()

    def setCursorPosition(self, position: int) -> None:
        cursor = self.textCursor()
        cursor.setPosition(max(0, min(position, len(self.toPlainText()))))
        self.setTextCursor(cursor)

    def hasSelectedText(self) -> bool:
        return self.textCursor().hasSelection()

    def selectionStart(self) -> int:
        return self.textCursor().selectionStart()

    def selectedText(self) -> str:
        return self.textCursor().selectedText()

    def set_script_ranges(self, ranges: list[tuple[int, int, int]]) -> None:
        position = self.textCursor().position()
        self._script_ranges = ranges
        document_cursor = QTextCursor(self.document())
        for start, end, depth in ranges:
            document_cursor.setPosition(start)
            document_cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
            char_format = QTextCharFormat()
            char_format.setVerticalAlignment(
                QTextCharFormat.VerticalAlignment.AlignSuperScript
            )
            base_point_size = self.font().pointSizeF()
            if base_point_size <= 0:
                base_point_size = self.font().pixelSize() * 0.75
            char_format.setFontPointSize(max(9, base_point_size * 1.25**depth))
            char_format.setBaselineOffset(base_point_size * depth)
            document_cursor.mergeCharFormat(char_format)
        self.setCursorPosition(position)
        self._update_caret()

    def _update_caret(self, *_args) -> None:
        if not hasattr(self, "_caret"):
            return
        cursor = self.textCursor()
        if cursor.hasSelection():
            self._caret.hide()
            return

        cursor_rect = self.cursorRect(cursor)
        depth = max(
            (
                script_depth
                for start, end, script_depth in self._script_ranges
                if start <= cursor.position() <= end
            ),
            default=0,
        )
        height = min(22, max(12, cursor_rect.height() - 8))
        top = cursor_rect.top() + 7 - 7 * depth
        top = max(0, min(top, self.viewport().height() - height))
        self._caret.setGeometry(cursor_rect.left(), top, 2, height)
        self._caret.show()
        self._caret.raise_()
        self._caret.update()

    def move_script_cursor(self, move_up: bool) -> None:
        position = self.cursorPosition()
        if move_up:
            candidates = [
                script_range
                for script_range in self._script_ranges
                if script_range[2] > self._active_script_depth
                and (
                    script_range[0] <= position <= script_range[1]
                    or script_range[0] >= position
                )
            ]
            if not candidates:
                return
            start, end, depth = min(
                candidates, key=lambda span: abs(span[0] - position)
            )
            self._vertical_cursor_stack.append((position, self._active_script_depth))
            self._active_script_depth = depth
            self.setCursorPosition(min(start + 1, end))
            return

        if self._vertical_cursor_stack:
            anchor, self._active_script_depth = self._vertical_cursor_stack.pop()
            self.setCursorPosition(anchor)
            return

        current_range = max(
            (
                script_range
                for script_range in self._script_ranges
                if script_range[0] < position <= script_range[1]
            ),
            key=lambda script_range: script_range[2],
            default=None,
        )
        if current_range is not None:
            self._active_script_depth = max(0, current_range[2] - 1)
            self.setCursorPosition(current_range[0])

    def reset_script_navigation(self) -> None:
        self._vertical_cursor_stack.clear()
        self._active_script_depth = 0

    def keyPressEvent(self, event) -> None:
        if event.key() in {Qt.Key.Key_Return, Qt.Key.Key_Enter}:
            self.calculateRequested.emit()
            event.accept()
            return
        super().keyPressEvent(event)

    def mousePressEvent(self, event) -> None:
        self.reset_script_navigation()
        super().mousePressEvent(event)


class CalculatorWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.ui = Ui_ScientificCalculatorWindow()
        self.ui.setupUi(self)
        self._install_cursor_controls()
        QApplication.instance().installEventFilter(self)
        self.ui_refinements = install_ui_refinements(self, self.ui)
        self.controller = CalculatorController(self.ui)
        self.controller.init_ui()
        self._connect_signals()
        self.ui_refinements.page_stack.currentChanged.connect(
            self._focus_expression_on_calculator_page
        )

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
            button = getattr(self.ui, button_name)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.clicked.connect(
                lambda _checked=False, key_token=token: self._insert_token(key_token)
            )

        for button in (
            self.ui.clearButton,
            self.ui.backspaceButton,
            self.ui.signButton,
            self.ui.equalsButton,
            self.ui.degreesButton,
            self.ui.radiansButton,
        ):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.ui.clearButton.clicked.connect(self._clear_expression)
        self.ui.backspaceButton.clicked.connect(self._delete_token)
        self.ui.signButton.clicked.connect(self._toggle_sign)
        self.ui.equalsButton.clicked.connect(self._calculate)
        self.cursorLeftButton.clicked.connect(lambda: self._move_cursor(-1))
        self.cursorRightButton.clicked.connect(lambda: self._move_cursor(1))
        self.ui.degreesButton.toggled.connect(self._select_degrees)
        self.ui.radiansButton.toggled.connect(self._select_radians)

    def _install_cursor_controls(self) -> None:
        old_expression_input = self.ui.expressionInput
        expression_input = RichExpressionEdit(self.ui.displayFrame)
        expression_input.setObjectName(old_expression_input.objectName())
        expression_input.setAlignment(Qt.AlignmentFlag.AlignLeft)
        expression_input.setPlaceholderText(old_expression_input.placeholderText())
        expression_input.setReadOnly(old_expression_input.isReadOnly())
        expression_input.calculateRequested.connect(self._calculate)
        self.ui.expressionInput = expression_input

        self.cursorLeftButton = QToolButton(self.ui.displayFrame)
        self.cursorLeftButton.setObjectName("cursorLeftButton")
        self.cursorLeftButton.setText("←")
        self.cursorLeftButton.setToolTip("Move cursor left")
        self.cursorLeftButton.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.cursorRightButton = QToolButton(self.ui.displayFrame)
        self.cursorRightButton.setObjectName("cursorRightButton")
        self.cursorRightButton.setText("→")
        self.cursorRightButton.setToolTip("Move cursor right")
        self.cursorRightButton.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        expression_layout = QHBoxLayout()
        expression_layout.setContentsMargins(0, 0, 0, 0)
        expression_layout.setSpacing(8)
        expression_layout.addWidget(self.cursorLeftButton)
        expression_layout.addWidget(expression_input, 1)
        expression_layout.addWidget(self.cursorRightButton)

        self.ui.displayVerticalLayout.removeWidget(old_expression_input)
        self.ui.displayVerticalLayout.insertLayout(1, expression_layout)
        old_expression_input.deleteLater()

    @pyqtSlot()
    def _move_cursor(self, offset: int) -> None:
        expression_input = self.ui.expressionInput
        expression_input.reset_script_navigation()
        text = expression_input.text()
        position = expression_input.cursorPosition() + offset
        while 0 < position < len(text) and text[position] == " ":
            position += offset
        expression_input.setCursorPosition(
            max(0, min(position, len(expression_input.text())))
        )
        expression_input.setFocus()

    def eventFilter(self, watched, event) -> bool:
        if (
            event.type() != QEvent.Type.KeyPress
            or not self.isActiveWindow()
            or self.ui_refinements.page_stack.currentWidget().objectName()
            != "calculatorPage"
            or not (
                watched is self
                or (isinstance(watched, QWidget) and self.isAncestorOf(watched))
            )
        ):
            return super().eventFilter(watched, event)

        modifiers = event.modifiers()
        if modifiers & Qt.KeyboardModifier.AltModifier:
            return super().eventFilter(watched, event)

        key = event.key()
        expression_input = self.ui.expressionInput
        if (
            modifiers
            & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier)
            and key == Qt.Key.Key_A
        ):
            expression_input.setFocus()
            expression_input.selectAll()
        elif key in {Qt.Key.Key_Backspace, Qt.Key.Key_Delete}:
            selection_start = expression_input.selectionStart()
            selected_text = expression_input.selectedText()
            if (
                selected_text
                and selection_start == 0
                and len(selected_text) == len(expression_input.text())
            ):
                self._clear_expression()
            elif key == Qt.Key.Key_Backspace:
                self._delete_token()
            else:
                self._delete_forward()
        elif key in {Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space}:
            self._calculate()
        elif key == Qt.Key.Key_Left:
            self._move_cursor(-1)
        elif key == Qt.Key.Key_Right:
            self._move_cursor(1)
        elif key == Qt.Key.Key_Up:
            expression_input.move_script_cursor(True)
        elif key == Qt.Key.Key_Down:
            expression_input.move_script_cursor(False)
        else:
            token = self._keyboard_token(event)
            if token is None:
                return super().eventFilter(watched, event)
            self._insert_token(token)

        self.ui.expressionInput.setFocus()
        event.accept()
        return True

    @staticmethod
    def _keyboard_token(event) -> str | None:
        key = event.key()
        modifiers = event.modifiers()
        if event.text() in {"*", "^", "(", ")"}:
            return event.text()
        if modifiers & Qt.KeyboardModifier.ShiftModifier:
            if key == Qt.Key.Key_8:
                return "*"
            if key == Qt.Key.Key_6:
                return "^"
            if key == Qt.Key.Key_9:
                return "("
            if key == Qt.Key.Key_0:
                return ")"
            if event.text() == "+":
                return "+"
            return None

        digit_keys = {
            Qt.Key.Key_0: "0",
            Qt.Key.Key_1: "1",
            Qt.Key.Key_2: "2",
            Qt.Key.Key_3: "3",
            Qt.Key.Key_4: "4",
            Qt.Key.Key_5: "5",
            Qt.Key.Key_6: "6",
            Qt.Key.Key_7: "7",
            Qt.Key.Key_8: "8",
            Qt.Key.Key_9: "9",
        }
        if key in digit_keys:
            return digit_keys[key]
        if key == Qt.Key.Key_Minus or event.text() == "-":
            return "-"
        if key == Qt.Key.Key_Slash or event.text() == "/":
            return "/"
        if key == Qt.Key.Key_Plus or event.text() == "+":
            return "+"
        return None

    @pyqtSlot(int)
    def _focus_expression_on_calculator_page(self, _page_index: int) -> None:
        if (
            self.ui_refinements.page_stack.currentWidget().objectName()
            == "calculatorPage"
        ):
            QTimer.singleShot(0, self.ui.expressionInput.setFocus)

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
    def _delete_forward(self) -> None:
        expression_input = self.ui.expressionInput
        position = expression_input.cursorPosition()
        self.controller.on_delete_clicked(
            min(position + 1, len(expression_input.text()))
        )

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
