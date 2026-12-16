"""Connect the calculator interface to parsing and mathematical evaluation."""

import json
import math
import re
import sys
from pathlib import Path

from PyQt6.QtCore import QEvent, QObject, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QKeyEvent
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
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
        self._plot_history_timer = QTimer(self._window)
        self._plot_history_timer.setSingleShot(True)
        self._plot_history_timer.setInterval(3000)
        self._pending_plot_error: str | None = None
        self._pending_plot_details = ""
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
        self._plot_history_timer.timeout.connect(self._save_pending_plot_history)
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

    def on_solve_clicked(self, *, record_history: bool = True) -> None:
        """Solve the entered linear or nonlinear equation system."""
        page = self._solver_page
        equations = [field.text().strip() for field in page.equation_fields]
        expression = "\n".join(equations)
        context = {"equations": equations}
        try:
            solutions = SystemSolver.solve_equations(page.read_equations())
        except (ArithmeticError, TypeError, ValueError) as error:
            message = self._error_handler.message_for(error)
            self._show_workspace_error(page, error)
            if record_history:
                self._history.add_error(
                    expression,
                    message,
                    action="System solver",
                    context=context,
                )
                self._refresh_history_views()
            return

        result = "\n".join(
            f"Solution {index}: "
            + ", ".join(f"{name} = {value}" for name, value in solution.items())
            for index, solution in enumerate(solutions, start=1)
        )
        page.show_result(result, multiple=len(solutions) > 1)
        if record_history:
            self._history.add_calculation(
                expression,
                result,
                action="System solver",
                context=context,
            )
            self._refresh_history_views()

    def on_plot_clicked(self, *_args: object, record_history: bool = True) -> None:
        """Plot the selected predefined or custom function with current styling."""
        if record_history:
            self._plot_history_timer.start()
        else:
            self._plot_history_timer.stop()
        self._pending_plot_error = None
        self._pending_plot_details = ""
        function_name = self._plotter_page.function_combo.currentText()
        custom_expression = self._plotter_page.custom_edit.text()
        if (
            function_name in self._plotter_page.PREDEFINED_EXPRESSIONS
            and custom_expression
            == self._plotter_page.PREDEFINED_EXPRESSIONS[function_name]
        ):
            custom_expression = ""
        elif not custom_expression.strip():
            error = ValueError("Enter or select a function.")
            self._pending_plot_error = self._error_handler.message_for(error)
            self._pending_plot_details = self._pending_plot_error
            self._show_workspace_error(self._plotter_page, error)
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
            self._pending_plot_error = self._error_handler.message_for(error)
            self._pending_plot_details = self._pending_plot_error
            self._show_workspace_error(self._plotter_page, error)
            return

        self._plotter_page.error_label.clear()
        self._plotter_page.canvas.draw()
        self._pending_plot_details = self._plotter.axes.get_title()

    def _save_pending_plot_history(self) -> None:
        page = self._plotter_page
        function_name = page.function_combo.currentText()
        expression = page.custom_edit.text()
        context = {
            "function_name": function_name,
            "custom_expression": expression,
            "start": page.start_edit.text(),
            "end": page.end_edit.text(),
            "line_style": page.line_style_combo.currentData(),
            "marker": page.marker_combo.currentData(),
            "color": page.color_combo.currentData(),
            "x_limits": list(self._plotter.axes.get_xlim()),
            "y_limits": list(self._plotter.axes.get_ylim()),
        }
        if self._pending_plot_error is not None:
            self._history.add_error(
                expression,
                self._pending_plot_error,
                action="Plotting",
                context=context,
            )
        else:
            self._history.add_calculation(
                expression,
                self._pending_plot_details,
                action="Plotting",
                context=context,
            )
        self._refresh_history_views()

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

    def on_calculus_clicked(self, *, record_history: bool = True) -> None:
        """Run the selected calculus operation and show its symbolic result."""
        page = self._calculus_page
        expression = page.expression_edit.text()
        operation = (
            CalculusOperation.DERIVATIVE
            if page.is_differentiation
            else CalculusOperation.INTEGRAL
        )
        action = "Differentiation" if page.is_differentiation else "Integration"
        is_definite = not page.is_differentiation and page.is_definite_integral
        order_text = page.order_edit.text() if not is_definite else "1"
        context = {
            "operation": (
                "differentiate"
                if page.is_differentiation
                else "integrate_definite"
                if is_definite
                else "integrate_indefinite"
            ),
            "order": order_text,
            "definite": is_definite,
            "lower_bound": page.lower_edit.text(),
            "upper_bound": page.upper_edit.text(),
        }
        try:
            order = self._error_handler.validate_calculus_order(order_text)
            parsed_expression = self._error_handler.parse_symbolic(
                expression,
                symbols={"x": self._calculus_engine.variable},
            )
            if operation == CalculusOperation.DERIVATIVE:
                result = self._calculus_engine.differentiate(parsed_expression, order)
            elif not page.is_definite_integral:
                result = self._calculus_engine.integrate_indefinite(
                    parsed_expression, order
                )
            else:
                lower_bound = self._error_handler.parse_symbolic(
                    page.lower_edit.text(), allow_symbols=True
                )
                upper_bound = self._error_handler.parse_symbolic(
                    page.upper_edit.text(), allow_symbols=True
                )
                result = self._calculus_engine.integrate_definite(
                    parsed_expression,
                    lower_bound,
                    upper_bound,
                )
        except (ArithmeticError, TypeError, ValueError) as error:
            self._show_workspace_error(page, error)
            if record_history:
                self._history.add_error(
                    expression,
                    self._error_handler.message_for(error),
                    action=action,
                    context=context,
                )
                self._refresh_history_views()
            return

        page.show_result(result)
        if record_history:
            self._history.add_calculation(
                expression,
                result,
                action=action,
                context=context,
            )
            self._refresh_history_views()

    def _show_workspace_error(
        self,
        page: SystemSolverPage | FunctionPlotterPage | CalculusPage,
        error: Exception,
    ) -> None:
        """Route workspace failures through the shared error-message handler."""
        page.show_error(self._error_handler.message_for(error))

    def on_history_entry_selected(
        self,
        action: str,
        kind: str,
        expression: str | None = None,
        context_json: str = "{}",
    ) -> None:
        """Restore the saved inputs and rerun the selected action."""
        if expression is None:
            expression = action
            action = "Expression evaluation"
        try:
            context = json.loads(context_json)
        except json.JSONDecodeError as error:
            raise ValueError("The saved history action is invalid.") from error
        if not isinstance(context, dict):
            raise ValueError("The saved history action is invalid.")

        if action == "System solver":
            equations = context.get("equations", expression.splitlines())
            if not isinstance(equations, list) or not all(
                isinstance(equation, str) for equation in equations
            ):
                raise ValueError("The saved system of equations is invalid.")
            self._show_workspace("System Solver")
            page = self._solver_page
            while len(page.equation_fields) < len(equations):
                page.add_equation()
            while len(page.equation_fields) > len(equations):
                page.remove_equation()
            for field, equation in zip(page.equation_fields, equations, strict=True):
                field.setText(equation)
            self.on_solve_clicked(record_history=False)
            return

        if action == "Plotting":
            self._show_workspace("Function Plotter")
            page = self._plotter_page
            controls = (
                page.function_combo,
                page.custom_edit,
                page.start_edit,
                page.end_edit,
                page.line_style_combo,
                page.marker_combo,
                page.color_combo,
            )
            previous_signals = [control.blockSignals(True) for control in controls]
            try:
                function_name = context.get("function_name", "Custom")
                if not isinstance(function_name, str):
                    function_name = "Custom"
                if page.function_combo.findText(function_name) < 0:
                    function_name = "Custom"
                page.function_combo.setCurrentText(function_name)
                page.custom_edit.setText(
                    str(context.get("custom_expression", expression))
                )
                page.start_edit.setText(str(context.get("start", "-10")))
                page.end_edit.setText(str(context.get("end", "10")))
                self._set_combo_data(page.line_style_combo, context.get("line_style"))
                self._set_combo_data(page.marker_combo, context.get("marker"))
                self._set_combo_data(page.color_combo, context.get("color"))
            finally:
                for control, was_blocked in zip(
                    controls, previous_signals, strict=True
                ):
                    control.blockSignals(was_blocked)
            self.on_plot_clicked(record_history=False)
            for key, set_limits in (
                ("x_limits", self._plotter.axes.set_xlim),
                ("y_limits", self._plotter.axes.set_ylim),
            ):
                limits = context.get(key)
                if (
                    isinstance(limits, list)
                    and len(limits) == 2
                    and all(
                        isinstance(limit, (int, float)) and math.isfinite(limit)
                        for limit in limits
                    )
                    and limits[0] < limits[1]
                ):
                    set_limits(*limits)
            page.canvas.draw_idle()
            return

        if action in {"Differentiation", "Integration"}:
            self._show_workspace("Calculus")
            page = self._calculus_page
            operation = context.get("operation")
            if action == "Differentiation" or operation == "differentiate":
                page.differentiation_button.setChecked(True)
                page.differentiation_edit.setText(expression)
            else:
                page.integration_button.setChecked(True)
                page.integration_edit.setText(expression)
                (
                    page.definite_button
                    if context.get("definite", operation == "integrate_definite")
                    else page.indefinite_button
                ).setChecked(True)
                page.lower_edit.setText(str(context.get("lower_bound", "")))
                page.upper_edit.setText(str(context.get("upper_bound", "")))
            order = context.get("order", "1")
            page.order_edit.setText(str(order))
            self.on_calculus_clicked(record_history=False)
            return

        self._show_workspace("Calculator")
        self._ui.expressionInput.setText(expression)
        self._ui.expressionInput.setCursorPosition(len(expression))
        angle_mode = context.get("angle_mode", AngleMode.DEGREE.value)
        mode = (
            AngleMode.RADIAN
            if angle_mode == AngleMode.RADIAN.value
            else AngleMode.DEGREE
        )
        self._calc_engine.set_angle_mode(mode)
        self._ui.radiansButton.setChecked(mode == AngleMode.RADIAN)
        self._ui.degreesButton.setChecked(mode == AngleMode.DEGREE)
        self._calculate_expression(record_history=False)
        self._ui.expressionInput.setFocus()

    @staticmethod
    def _set_combo_data(combo: QComboBox, value: object) -> None:
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)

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
        context = {"angle_mode": self._calc_engine.angle_mode.value}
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
                self._history.add_error(
                    expression,
                    message,
                    action="Expression evaluation",
                    context=context,
                )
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
                self._history.add_error(
                    expression,
                    message,
                    action="Expression evaluation",
                    context=context,
                )
                self._refresh_history_views()
            return

        result_text = self._format_result(result)
        self._set_result_text(result_text)
        if record_history:
            self._history.add_calculation(
                expression,
                result_text,
                action="Expression evaluation",
                context=context,
            )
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
