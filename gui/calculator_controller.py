"""Connect the calculator interface to parsing and mathematical evaluation."""

import math
import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core import AngleMode, ErrorHandler, ExpressionParser, MathEngine
from core.plot import GraphPlotter
from core.solver import SystemSolver
from gui.ui import Ui_ScientificCalculatorWindow
from gui.workspaces import FunctionPlotterPage, HomePage, SystemSolverPage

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
        self._window.resize(1180, 850)
        self._window.setMinimumSize(1080, 720)
        self._ui = Ui_ScientificCalculatorWindow()
        self._ui.setupUi(self._window)
        self._parser = ExpressionParser()
        self._calc_engine = MathEngine()
        self._error_handler = ErrorHandler()
        self._plotter = GraphPlotter()
        self._solver: SystemSolver | None = None
        self._angle_group = QButtonGroup(self._window)
        self._angle_group.setExclusive(True)
        self._angle_group.addButton(self._ui.degreesButton)
        self._angle_group.addButton(self._ui.radiansButton)

        self._build_workspace_shell()
        self.init_ui()
        self._connect_signals()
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
        self._solver_page.solve_requested.connect(self.on_solve_clicked)
        self._plotter_page.plot_requested.connect(self.on_plot_clicked)
        self._home_page.calculator_button.clicked.connect(
            lambda: self._show_workspace("Calculator")
        )
        self._home_page.solver_button.clicked.connect(
            lambda: self._show_workspace("System Solver")
        )
        self._home_page.plotter_button.clicked.connect(
            lambda: self._show_workspace("Function Plotter")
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
        self._plotter_page = FunctionPlotterPage(self._plotter.figure)

        pages = {
            "Home": self._home_page,
            "Calculator": self._calculator_page,
            "System Solver": self._solver_page,
            "Function Plotter": self._plotter_page,
        }

        root = QWidget()
        root.setObjectName("appRoot")
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebarPanel")
        sidebar.setFixedWidth(220)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(18, 22, 18, 18)
        sidebar_layout.setSpacing(10)

        brand = QLabel("Scientific\nCalculator")
        brand.setObjectName("appBrand")
        sidebar_layout.addWidget(brand)
        section_label = QLabel("WORKSPACE")
        section_label.setObjectName("sidebarSectionLabel")
        sidebar_layout.addWidget(section_label)

        self._navigation_group = QButtonGroup(sidebar)
        self._navigation_group.setExclusive(True)
        self._navigation_buttons: dict[str, QPushButton] = {}
        self._workspace_pages = pages
        self._workspace_stack = QStackedWidget()

        for name, page in pages.items():
            button = QPushButton(name)
            button.setProperty("navButton", True)
            button.setCheckable(True)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self._navigation_group.addButton(button)
            self._navigation_buttons[name] = button
            button.clicked.connect(
                lambda _checked=False, target=name: self._show_workspace(target)
            )
            sidebar_layout.addWidget(button)
            self._workspace_stack.addWidget(page)

        sidebar_layout.addStretch(1)
        footer = QLabel("EE202 • OOP Project\nPyQt Desktop Interface")
        footer.setObjectName("sidebarFooter")
        sidebar_layout.addWidget(footer)

        root_layout.addWidget(sidebar)
        root_layout.addWidget(self._workspace_stack, 1)
        self._window.setCentralWidget(root)
        self._show_workspace("Calculator")

    def _show_workspace(self, name: str) -> None:
        """Switch pages and keep the active navigation item in sync."""
        self._workspace_stack.setCurrentWidget(self._workspace_pages[name])
        self._navigation_buttons[name].setChecked(True)

    def on_solve_clicked(self) -> None:
        """Read two equations, solve them, and display the result or error."""
        try:
            eq1, eq2 = self._solver_page.read_equations()
            self._solver = SystemSolver(eq1, eq2)
            x, y = self._solver.solve()
        except ValueError as error:
            self._solver_page.show_error(str(error))
            return

        self._solver_page.show_result(x, y)

    def on_plot_clicked(self) -> None:
        """Plot the selected predefined function over the entered interval."""
        try:
            self._plotter.plot(
                self._plotter_page.function_combo.currentText(),
                self._plotter_page.start_edit.text(),
                self._plotter_page.end_edit.text(),
            )
        except ValueError as error:
            self._plotter_page.show_error(str(error))
            return

        self._plotter_page.error_label.clear()
        self._plotter_page.canvas.draw()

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
