"""Build the solver and function-plotting pages for the main window."""

import math

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.predefined_function import PredefinedFunction
from core.solver import LinearEquation


def _create_page(page: QWidget, title: str, subtitle: str) -> QVBoxLayout:
    page.setObjectName("workspacePage")
    layout = QVBoxLayout(page)
    layout.setContentsMargins(26, 22, 26, 22)
    layout.setSpacing(16)

    title_label = QLabel(title)
    title_label.setObjectName("workspaceTitle")
    subtitle_label = QLabel(subtitle)
    subtitle_label.setObjectName("workspaceSubtitle")
    layout.addWidget(title_label)
    layout.addWidget(subtitle_label)
    return layout


def _create_card() -> tuple[QFrame, QVBoxLayout]:
    card = QFrame()
    card.setObjectName("workspaceCard")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(20, 18, 20, 18)
    layout.setSpacing(12)
    return card, layout


def _create_input(placeholder: str) -> QLineEdit:
    field = QLineEdit()
    field.setObjectName("workspaceInput")
    field.setPlaceholderText(placeholder)
    return field


class HomePage(QWidget):
    """A simple landing page with shortcuts to the implemented workspaces."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("workspacePage")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 22, 26, 22)
        layout.setSpacing(18)

        title = QLabel("Scientific Calculator")
        title.setObjectName("workspaceTitle")
        subtitle = QLabel(
            "Calculate expressions, solve linear systems, and plot functions."
        )
        subtitle.setObjectName("workspaceSubtitle")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        card, card_layout = _create_card()
        card_title = QLabel("Your workspace")
        card_title.setObjectName("sectionTitle")
        card_layout.addWidget(card_title)

        actions = QHBoxLayout()
        self.calculator_button = QPushButton("Open Calculator")
        self.calculator_button.setObjectName("primaryButton")
        self.solver_button = QPushButton("Solve a System")
        self.solver_button.setObjectName("primaryButton")
        self.plotter_button = QPushButton("Plot a Function")
        self.plotter_button.setObjectName("primaryButton")
        actions.addWidget(self.calculator_button)
        actions.addWidget(self.solver_button)
        actions.addWidget(self.plotter_button)
        card_layout.addLayout(actions)
        layout.addWidget(card)

        note = QLabel(
            "The linear solver supports two equations in x and y. "
            "The function plotter includes seven predefined functions."
        )
        note.setObjectName("workspaceSubtitle")
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addStretch(1)


class SystemSolverPage(QWidget):
    """Two-equation input form and result display."""

    solve_requested = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        layout = _create_page(
            self,
            "Linear System Solver",
            "Enter the coefficients for two equations in two unknowns.",
        )

        input_card, input_layout = _create_card()
        heading = QLabel("EQUATION COEFFICIENTS")
        heading.setObjectName("sectionLabel")
        input_layout.addWidget(heading)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)
        self.a1_edit = _create_input("a₁")
        self.b1_edit = _create_input("b₁")
        self.c1_edit = _create_input("c₁")
        self.a2_edit = _create_input("a₂")
        self.b2_edit = _create_input("b₂")
        self.c2_edit = _create_input("c₂")

        grid.addWidget(self._row_label("Eq 1"), 0, 0)
        grid.addWidget(self.a1_edit, 0, 1)
        grid.addWidget(self._row_label("x +"), 0, 2)
        grid.addWidget(self.b1_edit, 0, 3)
        grid.addWidget(self._row_label("y ="), 0, 4)
        grid.addWidget(self.c1_edit, 0, 5)
        grid.addWidget(self._row_label("Eq 2"), 1, 0)
        grid.addWidget(self.a2_edit, 1, 1)
        grid.addWidget(self._row_label("x +"), 1, 2)
        grid.addWidget(self.b2_edit, 1, 3)
        grid.addWidget(self._row_label("y ="), 1, 4)
        grid.addWidget(self.c2_edit, 1, 5)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)
        grid.setColumnStretch(5, 1)
        input_layout.addLayout(grid)
        layout.addWidget(input_card)

        self.solve_button = QPushButton("Solve System")
        self.solve_button.setObjectName("primaryButton")
        self.solve_button.clicked.connect(
            lambda _checked=False: self.solve_requested.emit()
        )
        button_row = QHBoxLayout()
        button_row.addStretch(1)
        button_row.addWidget(self.solve_button)
        layout.addLayout(button_row)

        result_card, result_layout = _create_card()
        result_header = QHBoxLayout()
        result_title = QLabel("RESULTS VECTOR")
        result_title.setObjectName("sectionLabel")
        self.status_label = QLabel("READY")
        self.status_label.setObjectName("statusBadge")
        result_header.addWidget(result_title)
        result_header.addStretch(1)
        result_header.addWidget(self.status_label)
        result_layout.addLayout(result_header)
        self.result_label = QLabel("x = ?       y = ?")
        self.result_label.setObjectName("workspaceResult")
        result_layout.addWidget(self.result_label)
        self.error_label = QLabel("")
        self.error_label.setObjectName("workspaceError")
        self.error_label.setWordWrap(True)
        result_layout.addWidget(self.error_label)
        layout.addWidget(result_card)
        layout.addStretch(1)

    @staticmethod
    def _row_label(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("fieldLabel")
        return label

    @staticmethod
    def _read_number(field: QLineEdit, name: str) -> float:
        text = field.text().strip()
        if not text:
            raise ValueError(f"{name} is required.")
        try:
            value = float(text)
        except ValueError as error:
            raise ValueError(f"{name} must be a number.") from error
        if not math.isfinite(value):
            raise ValueError(f"{name} must be finite.")
        return value

    def read_equations(self) -> tuple[LinearEquation, LinearEquation]:
        """Read and validate the two coefficient rows."""
        eq1 = LinearEquation(
            self._read_number(self.a1_edit, "a₁"),
            self._read_number(self.b1_edit, "b₁"),
            self._read_number(self.c1_edit, "c₁"),
        )
        eq2 = LinearEquation(
            self._read_number(self.a2_edit, "a₂"),
            self._read_number(self.b2_edit, "b₂"),
            self._read_number(self.c2_edit, "c₂"),
        )
        return eq1, eq2

    def show_result(self, x: float, y: float) -> None:
        """Display a successful unique solution."""
        self.error_label.clear()
        self.status_label.setText("UNIQUE SOLUTION")
        self.status_label.setProperty("state", "success")
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)
        self.result_label.setText(f"x = {x:.4f}       y = {y:.4f}")

    def show_error(self, message: str) -> None:
        """Display a validation or solver error without hiding the inputs."""
        self.status_label.setText("CHECK INPUT")
        self.status_label.setProperty("state", "error")
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)
        self.result_label.setText("x = ?       y = ?")
        self.error_label.setText(message)


class FunctionPlotterPage(QWidget):
    """Function selector, interval inputs, and embedded Matplotlib canvas."""

    plot_requested = pyqtSignal()

    def __init__(self, figure: Figure) -> None:
        super().__init__()
        layout = _create_page(
            self,
            "Function Plotter",
            "Visualize a predefined function over an interval you choose.",
        )

        controls_card, controls_layout = _create_card()
        function_row = QHBoxLayout()
        function_label = QLabel("FUNCTION")
        function_label.setObjectName("sectionLabel")
        self.function_combo = QComboBox()
        self.function_combo.setObjectName("workspaceInput")
        self.function_combo.addItems(PredefinedFunction.available_functions())
        self.function_combo.setCurrentText("Sine")
        function_row.addWidget(function_label)
        function_row.addWidget(self.function_combo, 1)
        controls_layout.addLayout(function_row)

        domain_row = QHBoxLayout()
        range_label = QLabel("X-AXIS RANGE")
        range_label.setObjectName("sectionLabel")
        start_label = QLabel("START X")
        start_label.setObjectName("fieldLabel")
        self.start_edit = _create_input("-10")
        self.start_edit.setText("-10")
        end_label = QLabel("END X")
        end_label.setObjectName("fieldLabel")
        self.end_edit = _create_input("10")
        self.end_edit.setText("10")
        self.plot_button = QPushButton("Plot Function")
        self.plot_button.setObjectName("primaryButton")
        self.plot_button.clicked.connect(
            lambda _checked=False: self.plot_requested.emit()
        )
        domain_row.addWidget(range_label)
        domain_row.addWidget(start_label)
        domain_row.addWidget(self.start_edit)
        domain_row.addWidget(end_label)
        domain_row.addWidget(self.end_edit)
        domain_row.addStretch(1)
        domain_row.addWidget(self.plot_button)
        controls_layout.addLayout(domain_row)
        layout.addWidget(controls_card)

        graph_card, graph_layout = _create_card()
        self.canvas = FigureCanvasQTAgg(figure)
        self.canvas.setObjectName("plotCanvas")
        graph_layout.addWidget(self.canvas)
        layout.addWidget(graph_card, 1)
        self.error_label = QLabel("")
        self.error_label.setObjectName("workspaceError")
        self.error_label.setWordWrap(True)
        layout.addWidget(self.error_label)

    def show_error(self, message: str) -> None:
        """Show a plot validation error while retaining the last successful graph."""
        self.error_label.setText(message)
