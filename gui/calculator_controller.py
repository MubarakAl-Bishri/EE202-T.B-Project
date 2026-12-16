"""Connect the calculator interface to parsing and mathematical evaluation."""

import math
import re
import sys
from pathlib import Path

from PyQt6.QtCore import QEvent, QObject, Qt, pyqtSignal
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFileDialog,
    QMainWindow,
    QMessageBox,
)

from core import (
    AngleMode,
    CalculatorShortcut,
    CalculusEngine,
    CalculusOperation,
    ErrorHandler,
    ExpressionParser,
    HistoryManager,
    MathEngine,
)
from core.plot import GraphPlotter
from core.solver import SystemSolver
from gui.ui import Ui_ScientificCalculatorWindow
from gui.workspaces import (
    CalculusPage,
    FunctionPlotterPage,
    HistoryPage,
    HomePage,
    SystemSolverPage,
    build_workspace_shell,
)

_DISPLAY_OPERATORS = {
    "*": "\N{MULTIPLICATION SIGN}",
    "/": "\N{DIVISION SIGN}",
}


class _CalculatorInputFilter(QObject):
    """Intercept Space for calculation while leaving normal editing keys intact."""

    calculate_requested = pyqtSignal()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if (
            isinstance(event, QKeyEvent)
            and event.type() == QEvent.Type.KeyPress
            and event.key() == Qt.Key.Key_Space
        ):
            self.calculate_requested.emit()
            return True
        return super().eventFilter(watched, event)


class CalculatorController:
    """Own the calculator window and coordinate its GUI and core services."""

    def __init__(self) -> None:
        application = QApplication.instance()
        if application is None:
            application = QApplication(sys.argv)
        self._application = application
        self._application.setApplicationName("Scientific Calculator")

        self._window = QMainWindow()
        self._window.resize(1180, 850)
        self._window.setMinimumSize(1080, 720)
        self._ui = Ui_ScientificCalculatorWindow()
        self._ui.setupUi(self._window)
        self._parser = ExpressionParser()
        self._calc_engine = MathEngine()
        self._error_handler = ErrorHandler()
        self._history = HistoryManager()
        self._calculus_engine = CalculusEngine()
        self._plotter = GraphPlotter()
        self._angle_group = QButtonGroup(self._window)
        self._angle_group.setExclusive(True)
        self._angle_group.addButton(self._ui.degreesButton)
        self._angle_group.addButton(self._ui.radiansButton)

        self._build_workspace_shell()
        self.init_ui()
        self._connect_signals()
        self._application.aboutToQuit.connect(self._history.close)
        stylesheet_path = (
            Path(__file__).resolve().parents[1] / "qt_designer" / "style.qss"
        )
        self._window.setStyleSheet(stylesheet_path.read_text(encoding="utf-8"))
        self._plotter.plot("Sine", -10, 10)
        self._plotter_page.canvas.draw()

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
        self._ui.expressionInput.setReadOnly(False)
        self._ui.expressionInput.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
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
        self._ui.expressionInput.returnPressed.connect(self.on_calculate_clicked)
        self._ui.expressionInput.textEdited.connect(
            lambda _text: self._set_result_text("0")
        )
        self._input_filter = _CalculatorInputFilter(self._window)
        self._input_filter.calculate_requested.connect(self.on_space_shortcut)
        self._ui.expressionInput.installEventFilter(self._input_filter)
        self._ui.degreesButton.toggled.connect(
            lambda checked: checked and self.on_angle_mode_toggled(AngleMode.DEGREE)
        )
        self._ui.radiansButton.toggled.connect(
            lambda checked: checked and self.on_angle_mode_toggled(AngleMode.RADIAN)
        )
        for name, button in self._navigation_buttons.items():
            button.clicked.connect(
                lambda _checked=False, target=name: self._show_workspace(target)
            )
        self._solver_page.solve_requested.connect(self.on_solve_clicked)
        self._plotter_page.plot_requested.connect(self.on_plot_clicked)
        self._plotter_page.export_requested.connect(self.on_export_clicked)
        self._plotter_page.reset_view_requested.connect(self.on_reset_plot_view)
        self._calculus_page.operation_requested.connect(self.on_calculus_clicked)
        self._history_page.entry_selected.connect(self.on_history_entry_selected)
        self._home_page.entry_selected.connect(self.on_history_entry_selected)
        self._home_page.view_history_button.clicked.connect(
            lambda: self._show_workspace("History")
        )
        self._home_page.calculator_button.clicked.connect(
            lambda: self._show_workspace("Calculator")
        )
        self._home_page.solver_button.clicked.connect(
            lambda: self._show_workspace("System Solver")
        )
        self._home_page.plotter_button.clicked.connect(
            lambda: self._show_workspace("Function Plotter")
        )
        self._home_page.calculus_button.clicked.connect(
            lambda: self._show_workspace("Calculus")
        )
        self._home_page.history_button.clicked.connect(
            lambda: self._show_workspace("History")
        )

    def _build_workspace_shell(self) -> None:
        """Place the existing calculator and new workspaces in shared navigation."""
        calculator_page = self._window.takeCentralWidget()
        if calculator_page is None:
            raise RuntimeError(
                "The calculator interface did not create a central page."
            )
        self._calculator_page = calculator_page
        self._home_page = HomePage()
        self._solver_page = SystemSolverPage()
        self._plotter_page = FunctionPlotterPage(
            self._plotter.figure,
            resample_callback=self._plotter.resample_current_view,
        )
        self._calculus_page = CalculusPage()
        self._history_page = HistoryPage()
        self._workspace_pages = {
            "Home": self._home_page,
            "Calculator": self._calculator_page,
            "System Solver": self._solver_page,
            "Function Plotter": self._plotter_page,
            "Calculus": self._calculus_page,
            "History": self._history_page,
        }
        (
            self._navigation_buttons,
            self._workspace_stack,
        ) = build_workspace_shell(self._window, self._workspace_pages)
        self._show_workspace("Home")

    def _show_workspace(self, name: str) -> None:
        """Switch pages and keep the active navigation item in sync."""
        if name in {"Home", "History"}:
            self._refresh_history_views()
        self._workspace_stack.setCurrentWidget(self._workspace_pages[name])
        self._navigation_buttons[name].setChecked(True)

    def _refresh_history_views(self) -> None:
        """Refresh both places that present saved calculator activity."""
        entries = self._history.get_entries()
        self._history_page.refresh(entries)
        self._home_page.refresh_recent(entries)

    def on_solve_clicked(self) -> None:
        """Solve the entered linear or nonlinear equation system."""
        try:
            solutions = SystemSolver.solve_equations(self._solver_page.read_equations())
        except (ArithmeticError, TypeError, ValueError) as error:
            self._show_workspace_error(self._solver_page, error)
            return

        result = "\n".join(
            f"Solution {index}: "
            + ", ".join(f"{name} = {value}" for name, value in solution.items())
            for index, solution in enumerate(solutions, start=1)
        )
        self._solver_page.show_result(result, multiple=len(solutions) > 1)

    def on_plot_clicked(self, *_args: object) -> None:
        """Plot the selected predefined or custom function with current styling."""
        function_name = self._plotter_page.function_combo.currentText()
        custom_expression = self._plotter_page.custom_edit.text()
        if (
            function_name in self._plotter_page.PREDEFINED_EXPRESSIONS
            and custom_expression
            == self._plotter_page.PREDEFINED_EXPRESSIONS[function_name]
        ):
            custom_expression = ""
        elif not custom_expression.strip():
            self._show_workspace_error(
                self._plotter_page, ValueError("Enter or select a function.")
            )
            return

        try:
            self._plotter.plot(
                function_name,
                self._plotter_page.start_edit.text(),
                self._plotter_page.end_edit.text(),
                custom_expression=custom_expression,
                line_style=self._plotter_page.line_style_combo.currentData(),
                marker=self._plotter_page.marker_combo.currentData(),
                color=self._plotter_page.color_combo.currentData(),
            )
        except (ArithmeticError, TypeError, ValueError) as error:
            self._show_workspace_error(self._plotter_page, error)
            return

        self._plotter_page.error_label.clear()
        self._plotter_page.canvas.draw()

    def on_reset_plot_view(self) -> None:
        """Restore the plot's default, origin-centered view."""
        self._plotter.reset_view()
        self._plotter_page.canvas.draw_idle()

    def on_export_clicked(self) -> None:
        """Choose an image path and export the current graph."""
        path, _selected_filter = QFileDialog.getSaveFileName(
            self._window,
            "Save Graph",
            "graph.png",
            "PNG image (*.png);;PDF document (*.pdf);;SVG image (*.svg)",
        )
        if not path:
            return
        try:
            self._plotter.save(path)
        except (OSError, ValueError) as error:
            self._show_workspace_error(
                self._plotter_page, ValueError(f"Could not save graph: {error}")
            )
            return
        self._plotter_page.error_label.clear()
        QMessageBox.information(self._window, "Graph saved", f"Graph saved to:\n{path}")

    def on_calculus_clicked(self) -> None:
        """Run the selected calculus operation and show its symbolic result."""
        page = self._calculus_page
        expression = page.expression_edit.text()
        operation = (
            CalculusOperation.DERIVATIVE
            if page.is_differentiation
            else CalculusOperation.INTEGRAL
        )
        try:
            if operation == CalculusOperation.DERIVATIVE:
                result = self._calculus_engine.differentiate(expression)
            elif not page.is_definite_integral:
                result = self._calculus_engine.integrate_indefinite(expression)
            else:
                result = self._calculus_engine.integrate_definite(
                    expression,
                    page.lower_edit.text(),
                    page.upper_edit.text(),
                )
        except (ArithmeticError, TypeError, ValueError) as error:
            self._show_workspace_error(page, error)
            return

        page.show_result(result)

    def _show_workspace_error(
        self,
        page: SystemSolverPage | FunctionPlotterPage | CalculusPage,
        error: Exception,
    ) -> None:
        """Route workspace failures through the shared error-message handler."""
        page.show_error(self._error_handler.message_for(error))

    def on_history_entry_selected(self, expression: str, kind: str) -> None:
        """Restore a history entry to the calculator and recalculate successes."""
        self._show_workspace("Calculator")
        self._ui.expressionInput.setText(expression)
        self._ui.expressionInput.setCursorPosition(len(expression))
        if kind == "Calculation":
            self._calculate_expression(record_history=False)
        else:
            self._set_result_text("0")
        self._ui.expressionInput.setFocus()

    def on_token_button_clicked(self, token: str) -> None:
        """Insert keypad input at the cursor or apply a scientific shortcut."""
        if not token:
            return

        self._parser.set_expression_text(self._ui.expressionInput.text())
        if token == CalculatorShortcut.EXPONENTIAL.value:
            self._parser.insert_exponential()
            self._sync_display()
        elif token in {
            CalculatorShortcut.SQUARE.value,
            CalculatorShortcut.CUBE.value,
        }:
            exponent = 2 if token == CalculatorShortcut.SQUARE.value else 3
            if not self._parser.apply_power(exponent):
                return
            self._sync_display()
        elif token == CalculatorShortcut.RECIPROCAL.value:
            self._parser.apply_reciprocal()
            self._sync_display()
        elif token == ".":
            self._insert_decimal_point()
        else:
            if not self._parser.token_list and token in {"*", "/", "^", "%"}:
                return
            display_token = token
            for operator, glyph in _DISPLAY_OPERATORS.items():
                display_token = display_token.replace(operator, glyph)
            self._ui.expressionInput.insert(display_token)

        self._set_result_text("0")

    def _insert_decimal_point(self) -> None:
        """Insert a decimal at the cursor without creating an invalid number."""
        field = self._ui.expressionInput
        if field.hasSelectedText():
            field.insert("0.")
            return

        prefix = field.text()[: field.cursorPosition()]
        number_match = re.search(r"\d*\.?\d*$", prefix)
        current_number = number_match.group() if number_match else ""
        if "." in current_number:
            return
        field.insert("." if current_number else "0.")

    def on_delete_clicked(self) -> None:
        """Delete the selection or character before the calculator cursor."""
        self._ui.expressionInput.backspace()
        self._set_result_text("0")

    def on_clear_clicked(self) -> None:
        """Clear the expression and reset the result."""
        self._parser.clear()
        self._ui.expressionInput.clear()
        self._set_result_text("0")

    def on_angle_mode_toggled(self, mode: AngleMode) -> None:
        """Set the calculation engine's trigonometric angle mode."""
        self._calc_engine.set_angle_mode(mode)

    def on_calculate_clicked(self) -> None:
        """Validate and evaluate the current expression."""
        self._calculate_expression(record_history=True)

    def _calculate_expression(self, *, record_history: bool) -> None:
        """Evaluate input and optionally add the attempt to the saved history."""
        expression = self._ui.expressionInput.text()
        self._parser.set_expression_text(expression)
        tokens = self._parser.token_list
        if not self._error_handler.validate_syntax(tokens):
            error = (
                ValueError("Empty expression")
                if not tokens
                else SyntaxError("Invalid expression syntax.")
            )
            message = self._error_handler.message_for(error)
            self._show_error(message)
            if record_history:
                self._history.add_error(expression, message)
                self._refresh_history_views()
            return

        try:
            result = self._calc_engine.evaluate(tokens)
            if not math.isfinite(result):
                raise OverflowError("The result is not finite.")
        except (ArithmeticError, TypeError, ValueError) as error:
            message = self._error_handler.message_for(error)
            self._show_error(message)
            if record_history:
                self._history.add_error(expression, message)
                self._refresh_history_views()
            return

        result_text = self._format_result(result)
        self._set_result_text(result_text)
        if record_history:
            self._history.add_calculation(expression, result_text)
            self._refresh_history_views()

    def on_toggle_sign_clicked(self) -> None:
        """Toggle the sign of the final operand."""
        self._parser.set_expression_text(self._ui.expressionInput.text())
        self._parser.toggle_sign()
        self._sync_display()
        self._set_result_text("0")

    def on_space_shortcut(self) -> None:
        """Calculate when Space is pressed from the calculator workspace."""
        if self._workspace_stack.currentWidget() == self._calculator_page:
            self.on_calculate_clicked()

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
        self._ui.expressionInput.setCursorPosition(len(expression))

    @staticmethod
    def _format_result(result: float) -> str:
        return "0" if result == 0 else format(result, ".12g")
