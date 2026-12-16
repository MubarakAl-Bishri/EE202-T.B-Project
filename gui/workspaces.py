"""Build the calculator's workspace pages and shared navigation shell."""

from collections.abc import Callable
from typing import ClassVar

from matplotlib.backend_bases import MouseButton, MouseEvent
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFocusEvent
from PyQt6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core.predefined_function import PREDEFINED_FUNCTIONS, PredefinedFunction


def _create_page(page: QWidget, title: str, subtitle: str) -> QVBoxLayout:
    page.setObjectName("workspacePage")
    layout = QVBoxLayout(page)
    layout.setContentsMargins(20, 18, 20, 18)
    layout.setSpacing(12)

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
    layout.setContentsMargins(16, 14, 16, 14)
    layout.setSpacing(8)
    return card, layout


def _create_input(placeholder: str) -> QLineEdit:
    field = QLineEdit()
    field.setObjectName("workspaceInput")
    field.setPlaceholderText(placeholder)
    return field


def build_workspace_shell(
    window: QMainWindow, pages: dict[str, QWidget]
) -> tuple[dict[str, QPushButton], QStackedWidget]:
    """Place workspace pages behind a shared sidebar and return their controls."""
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

    navigation_group = QButtonGroup(sidebar)
    navigation_group.setExclusive(True)
    navigation_buttons: dict[str, QPushButton] = {}
    workspace_stack = QStackedWidget()

    for name, page in pages.items():
        button = QPushButton(name)
        button.setProperty("navButton", True)
        button.setCheckable(True)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        navigation_group.addButton(button)
        navigation_buttons[name] = button
        sidebar_layout.addWidget(button)
        workspace_stack.addWidget(page)

    sidebar_layout.addStretch(1)
    footer = QLabel("EE202 • OOP Project\nPyQt Desktop Interface")
    footer.setObjectName("sidebarFooter")
    sidebar_layout.addWidget(footer)

    root_layout.addWidget(sidebar)
    root_layout.addWidget(workspace_stack, 1)
    window.setCentralWidget(root)
    return navigation_buttons, workspace_stack


class FunctionKeypad(QWidget):
    """Emit common function text for insertion into an expression field."""

    symbol_clicked = pyqtSignal(str)
    SYMBOLS = (
        ("x", "x"),
        ("^", "^"),
        ("(", "("),
        (")", ")"),
        ("sin", "sin("),
        ("cos", "cos("),
        ("tan", "tan("),
        ("ln", "ln("),
        ("log", "log("),
        ("exp", "exp("),
        ("sqrt", "sqrt("),
        ("abs", "abs("),
        ("π", "pi"),
    )

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("functionKeypad")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        for label, symbol in self.SYMBOLS:
            button = QPushButton(label)
            button.setProperty("functionKeyButton", True)
            button.setMinimumHeight(36)
            button.clicked.connect(
                lambda _checked=False, value=symbol: self.symbol_clicked.emit(value)
            )
            layout.addWidget(button)


class WorkspaceTile(QPushButton):
    """A full-card workspace button with an icon, title, and description."""

    def __init__(self, symbol: str, title: str, description: str) -> None:
        super().__init__()
        self.setObjectName("homeTile")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(title)
        self.setAccessibleDescription(description)
        self.setMinimumHeight(64)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 6, 10, 6)
        layout.setSpacing(4)
        layout.addStretch(1)

        heading = QHBoxLayout()
        icon = QLabel(symbol)
        icon.setObjectName("homeTileIcon")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setFixedSize(34, 34)
        title_label = QLabel(title)
        title_label.setObjectName("homeTileTitle")
        title_label.setWordWrap(True)
        arrow = QLabel("↗")
        arrow.setObjectName("homeTileArrow")
        for label in (icon, title_label, arrow):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        heading.addWidget(icon)
        heading.addWidget(title_label, 1)
        heading.addWidget(arrow)
        layout.addLayout(heading)

        detail = QLabel(description)
        detail.setObjectName("homeTileDescription")
        detail.setWordWrap(True)
        detail.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout.addWidget(detail)
        layout.addStretch(1)


class HomePage(QWidget):
    """Dashboard with workspace launchers and recent calculator activity."""

    entry_selected = pyqtSignal(str, str, str, str)

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("workspacePage")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(16)

        title = QLabel("Scientific Calculator")
        title.setObjectName("workspaceTitle")
        subtitle = QLabel(
            "Calculate, visualize, and explore from one scientific workspace."
        )
        subtitle.setObjectName("workspaceSubtitle")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        self.dashboard_layout = QVBoxLayout()
        self.dashboard_layout.setSpacing(10)
        layout.addLayout(self.dashboard_layout, 1)

        launch_card, launch_layout = _create_card()
        self.launch_card = launch_card
        self.launch_card.setMinimumWidth(0)
        launch_layout.setContentsMargins(16, 10, 16, 10)
        launch_layout.setSpacing(6)
        self.launch_card.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        launch_title = QLabel("Quick launch")
        launch_title.setObjectName("sectionTitle")
        launch_title.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed
        )
        launch_subtitle = QLabel("Choose a tool to get started.")
        launch_subtitle.setObjectName("workspaceSubtitle")
        launch_subtitle.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed
        )
        launch_layout.addWidget(launch_title)
        launch_layout.addWidget(launch_subtitle)
        launch_grid = QGridLayout()
        launch_grid.setHorizontalSpacing(12)
        launch_grid.setVerticalSpacing(6)
        for column in range(4):
            launch_grid.setColumnStretch(column, 1)
        for row in range(3):
            launch_grid.setRowStretch(row, 1)

        self.calculator_button = self._add_workspace_tile(
            launch_grid,
            0,
            0,
            4,
            "±",
            "Calculator",
            "Evaluate expressions with scientific functions.",
        )
        self.solver_button = self._add_workspace_tile(
            launch_grid,
            1,
            0,
            2,
            "x/y",
            "System Solver",
            "Solve two equations in two unknowns.",
        )
        self.plotter_button = self._add_workspace_tile(
            launch_grid,
            1,
            2,
            2,
            "∿",
            "Function Plotter",
            "Explore presets or graph a custom function.",
        )
        self.calculus_button = self._add_workspace_tile(
            launch_grid,
            2,
            0,
            2,
            "∫",
            "Calculus",
            "Differentiate or integrate functions of x.",
        )
        self.history_button = self._add_workspace_tile(
            launch_grid,
            2,
            2,
            2,
            "↻",
            "History",
            "Review and replay saved calculator actions.",
        )
        launch_layout.addLayout(launch_grid, 1)
        self.dashboard_layout.addWidget(launch_card, 1)

        recent_card, recent_layout = _create_card()
        self.recent_card = recent_card
        self.recent_card.setMinimumWidth(0)
        self.recent_card.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        recent_header = QHBoxLayout()
        recent_title = QLabel("Recent activity")
        recent_title.setObjectName("sectionTitle")
        recent_title.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed
        )
        recent_header.addWidget(recent_title)
        recent_header.addStretch(1)
        recent_layout.addLayout(recent_header)
        recent_subtitle = QLabel(
            "Recent calculator, solver, plotter, and calculus actions."
        )
        recent_subtitle.setObjectName("workspaceSubtitle")
        recent_subtitle.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed
        )
        recent_layout.addWidget(recent_subtitle)
        self.recent_list = QListWidget()
        self.recent_list.setObjectName("homeRecentList")
        self.recent_list.setWordWrap(True)
        self.recent_list.setMinimumWidth(0)
        self.recent_list.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.recent_list.setCursor(Qt.CursorShape.PointingHandCursor)
        self.recent_list.itemClicked.connect(self._on_recent_item_clicked)
        recent_layout.addWidget(self.recent_list, 1)
        self.recent_empty_label = QLabel(
            "No activity yet.\nYour calculations will appear here."
        )
        self.recent_empty_label.setObjectName("homeRecentEmpty")
        self.recent_empty_label.setWordWrap(True)
        self.recent_empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        recent_layout.addWidget(self.recent_empty_label, 1)
        self.view_history_button = QPushButton("View all history  →")
        self.view_history_button.setObjectName("homeHistoryButton")
        recent_layout.addWidget(self.view_history_button)
        recent_layout.setContentsMargins(16, 10, 16, 10)
        recent_layout.setSpacing(6)
        self.dashboard_layout.addWidget(recent_card, 1)
        self.refresh_recent([])

    @staticmethod
    def _add_workspace_tile(
        grid: QGridLayout,
        row: int,
        column: int,
        column_span: int,
        symbol: str,
        title: str,
        description: str,
    ) -> WorkspaceTile:
        """Create one full-card launcher and place it in the dashboard grid."""
        tile = WorkspaceTile(symbol, title, description)
        grid.addWidget(tile, row, column, 1, column_span)
        return tile

    def refresh_recent(self, entries: list[tuple[str, ...]]) -> None:
        """Show the four newest stored actions."""
        self.recent_list.clear()
        for entry in entries[:4]:
            kind, expression, details, timestamp = entry[:4]
            action = entry[4] if len(entry) > 4 else "Expression evaluation"
            context = entry[5] if len(entry) > 5 else "{}"
            item = QListWidgetItem(
                f"{action}: {expression}  =  {details}\n{kind}  ·  {timestamp}"
            )
            item.setData(Qt.ItemDataRole.UserRole, action)
            item.setData(Qt.ItemDataRole.UserRole + 1, kind)
            item.setData(Qt.ItemDataRole.UserRole + 2, expression)
            item.setData(Qt.ItemDataRole.UserRole + 3, context)
            item.setToolTip(f"{action}: {expression} = {details}")
            self.recent_list.addItem(item)

        has_entries = self.recent_list.count() > 0
        self.recent_list.setVisible(has_entries)
        self.recent_empty_label.setVisible(not has_entries)

    def _on_recent_item_clicked(self, item: QListWidgetItem) -> None:
        action = item.data(Qt.ItemDataRole.UserRole)
        kind = item.data(Qt.ItemDataRole.UserRole + 1)
        expression = item.data(Qt.ItemDataRole.UserRole + 2)
        context = item.data(Qt.ItemDataRole.UserRole + 3)
        if action is not None and kind is not None and expression is not None:
            self.entry_selected.emit(action, kind, expression, context or "{}")


class _SolverEquationInput(QLineEdit):
    focus_received = pyqtSignal()

    def focusInEvent(self, event: QFocusEvent) -> None:
        super().focusInEvent(event)
        self.focus_received.emit()


class SystemSolverPage(QWidget):
    """Equation editor and result display for arbitrary equation systems."""

    solve_requested = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        layout = _create_page(
            self,
            "System Solver",
            "Enter one equation per row. Unknown variables are detected automatically.",
        )

        input_card, input_layout = _create_card()
        self.input_card = input_card
        input_card.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding
        )
        heading = QLabel("EQUATION SYSTEM")
        heading.setObjectName("sectionLabel")
        input_layout.addWidget(heading)
        self.equation_scroll = QScrollArea()
        self.equation_scroll.setWidgetResizable(True)
        self.equation_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.equation_scroll.setMinimumHeight(200)
        self.equation_scroll.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        equation_container = QWidget()
        self.equations_layout = QVBoxLayout()
        self.equations_layout.setSpacing(8)
        self.equation_fields: list[QLineEdit] = []
        self._active_equation_field: QLineEdit | None = None
        equation_container.setLayout(self.equations_layout)
        self.equation_scroll.setWidget(equation_container)
        input_layout.addWidget(self.equation_scroll)

        self.add_equation_button = QPushButton("Add Equation")
        self.add_equation_button.setObjectName("secondaryButton")
        self.remove_equation_button = QPushButton("Remove Equation")
        self.remove_equation_button.setObjectName("secondaryButton")
        equation_controls = QHBoxLayout()
        equation_controls.addWidget(self.add_equation_button)
        equation_controls.addWidget(self.remove_equation_button)
        equation_controls.addStretch(1)
        input_layout.addLayout(equation_controls)
        self.function_keypad = FunctionKeypad()
        self.function_keypad.symbol_clicked.connect(self._insert_function)
        input_layout.addWidget(self.function_keypad)
        self.add_equation_button.clicked.connect(self.add_equation)
        self.remove_equation_button.clicked.connect(self.remove_equation)
        self.add_equation()
        self.add_equation()
        layout.addWidget(input_card, 1)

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
        self.result_card = result_card
        result_header = QHBoxLayout()
        result_title = QLabel("RESULTS")
        result_title.setObjectName("sectionLabel")
        self.status_label = QLabel("READY")
        self.status_label.setObjectName("statusBadge")
        result_header.addWidget(result_title)
        result_header.addStretch(1)
        result_header.addWidget(self.status_label)
        result_layout.addLayout(result_header)
        self.result_label = QLabel("")
        self.result_label.setObjectName("workspaceResult")
        self.result_label.setWordWrap(True)
        result_layout.addWidget(self.result_label)
        self.error_label = QLabel("")
        self.error_label.setObjectName("workspaceError")
        self.error_label.setWordWrap(True)
        result_layout.addWidget(self.error_label)
        layout.addWidget(result_card)

    def add_equation(self) -> None:
        """Append one equation input to the system."""
        row = QHBoxLayout()
        label = QLabel(f"Eq {len(self.equation_fields) + 1}")
        label.setObjectName("fieldLabel")
        field = _SolverEquationInput()
        field.setObjectName("workspaceInput")
        field.setPlaceholderText("Example: x + y = 5")
        field.focus_received.connect(
            lambda field=field: setattr(self, "_active_equation_field", field)
        )
        row.addWidget(label)
        row.addWidget(field, 1)
        self.equations_layout.addLayout(row)
        self.equation_fields.append(field)
        self._active_equation_field = field
        self.remove_equation_button.setEnabled(len(self.equation_fields) > 1)

    def remove_equation(self) -> None:
        """Remove the last equation input, keeping at least one row."""
        if len(self.equation_fields) <= 1:
            return
        self.equation_fields.pop()
        self._active_equation_field = self.equation_fields[-1]
        row = self.equations_layout.takeAt(self.equations_layout.count() - 1)
        if row is not None:
            while row.count():
                item = row.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.deleteLater()
        self.remove_equation_button.setEnabled(len(self.equation_fields) > 1)

    def read_equations(self) -> list[str]:
        """Read every equation without silently ignoring empty inputs."""
        equations = [field.text().strip() for field in self.equation_fields]
        if any(not equation for equation in equations):
            raise ValueError("Enter every equation in the system.")
        return equations

    def _insert_function(self, function: str) -> None:
        """Insert a common function into the focused equation field."""
        field = self._active_equation_field or self.equation_fields[-1]
        field.insert(function)

    def show_result(self, result: str, *, multiple: bool = False) -> None:
        """Display one or more symbolic solutions."""
        self.error_label.clear()
        self.status_label.setText("MULTIPLE SOLUTIONS" if multiple else "SOLVED")
        self.status_label.setProperty("state", "success")
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)
        self.result_label.setText(result)

    def show_error(self, message: str) -> None:
        """Display a validation or solver error without hiding the inputs."""
        self.status_label.setText("CHECK INPUT")
        self.status_label.setProperty("state", "error")
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)
        self.result_label.clear()
        self.error_label.setText(message)


class FunctionPlotterPage(QWidget):
    """Function controls, graph appearance options, and embedded Matplotlib canvas."""

    plot_requested = pyqtSignal()
    export_requested = pyqtSignal()
    reset_view_requested = pyqtSignal()
    PREDEFINED_EXPRESSIONS: ClassVar[dict[str, str]] = {
        name: expression
        for name, (_equation, expression) in PREDEFINED_FUNCTIONS.items()
    }

    def __init__(
        self,
        figure: Figure,
        *,
        resample_callback: Callable[[], None] | None = None,
    ) -> None:
        super().__init__()
        layout = _create_page(
            self,
            "Function Plotter",
            "Plot a predefined or custom function over an interval you choose.",
        )

        self.expression_card, expression_layout = _create_card()
        self.expression_card.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed
        )
        expression_row = QHBoxLayout()
        expression_row.setSpacing(8)
        self.function_combo = QComboBox()
        self.function_combo.setObjectName("workspaceInput")
        self.function_combo.addItems(PredefinedFunction.available_functions())
        self.function_combo.addItem("Custom")
        self.function_combo.setCurrentText("Sine")
        self.function_combo.setFixedWidth(180)
        self.custom_edit = _create_input("Example: sin(x) + x^2")
        self.custom_edit.setText(self.PREDEFINED_EXPRESSIONS["Sine"])
        self.custom_edit.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.export_button = QPushButton("Save Graph")
        self.export_button.setObjectName("secondaryButton")
        self.export_button.setProperty("compactButton", True)
        self.export_button.setFixedWidth(120)
        self.export_button.clicked.connect(
            lambda _checked=False: self.export_requested.emit()
        )
        expression_row.addWidget(self._style_label("PRESET"))
        expression_row.addWidget(self.function_combo)
        expression_row.addWidget(self._style_label("f(x) ="))
        expression_row.addWidget(self.custom_edit, 1)
        expression_row.addWidget(self.export_button)
        expression_layout.addLayout(expression_row)

        self.function_keypad = FunctionKeypad()
        self.function_keypad.symbol_clicked.connect(self.custom_edit.insert)
        expression_layout.addWidget(self.function_keypad)
        layout.addWidget(self.expression_card)

        self.main_content_layout = QHBoxLayout()
        self.main_content_layout.setSpacing(12)
        self.graph_card, graph_layout = _create_card()
        self.graph_card.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        graph_layout.setContentsMargins(12, 10, 12, 10)
        self.canvas = FigureCanvasQTAgg(figure)
        self.canvas.setObjectName("plotCanvas")
        self.canvas.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        graph_layout.addWidget(self.canvas, 1)
        if resample_callback is not None:
            self.canvas.mpl_connect("resize_event", lambda _event: resample_callback())
        self._pan_origin: (
            tuple[float, float, tuple[float, float], tuple[float, float]] | None
        ) = None
        self.canvas.mpl_connect("button_press_event", self._start_pan)
        self.canvas.mpl_connect("motion_notify_event", self._pan_graph)
        self.canvas.mpl_connect("button_release_event", self._stop_pan)
        self.canvas.mpl_connect("scroll_event", self._zoom_graph)
        self.main_content_layout.addWidget(self.graph_card, 4)

        self.settings_card, settings_layout = _create_card()
        self.settings_card.setFixedWidth(200)
        self.settings_card.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding
        )
        settings_title = QLabel("Graph Settings")
        settings_title.setObjectName("sectionTitle")
        settings_layout.addWidget(settings_title)
        self.reset_view_button = QPushButton("Reset View")
        self.reset_view_button.setObjectName("secondaryButton")
        self.reset_view_button.setProperty("compactButton", True)
        self.reset_view_button.clicked.connect(
            lambda _checked=False: self.reset_view_requested.emit()
        )
        settings_layout.addWidget(self.reset_view_button)
        self.start_edit = _create_input("-10")
        self.start_edit.setText("-10")
        self.end_edit = _create_input("10")
        self.end_edit.setText("10")
        self.line_style_combo = QComboBox()
        self.line_style_combo.setObjectName("workspaceInput")
        self.line_style_combo.addItem("Solid", "-")
        self.line_style_combo.addItem("Dashed", "--")
        self.line_style_combo.addItem("Dotted", ":")
        self.marker_combo = QComboBox()
        self.marker_combo.setObjectName("workspaceInput")
        self.marker_combo.addItem("None", "None")
        self.marker_combo.addItem("Point", ".")
        self.marker_combo.addItem("Circle", "o")
        self.marker_combo.addItem("Cross", "x")
        self.color_combo = QComboBox()
        self.color_combo.setObjectName("workspaceInput")
        self.color_combo.addItem("Blue", "#3b82f6")
        self.color_combo.addItem("Red", "#ef4444")
        self.color_combo.addItem("Green", "#22c55e")
        self.color_combo.addItem("Purple", "#a855f7")
        for label, control in (
            ("START X", self.start_edit),
            ("END X", self.end_edit),
            ("LINE STYLE", self.line_style_combo),
            ("MARKER", self.marker_combo),
            ("COLOR", self.color_combo),
        ):
            settings_layout.addWidget(self._style_label(label))
            settings_layout.addWidget(control)
        settings_layout.addStretch(1)
        self.main_content_layout.addWidget(self.settings_card, 1)
        layout.addLayout(self.main_content_layout, 1)

        self.error_label = QLabel("")
        self.error_label.setObjectName("workspaceError")
        self.error_label.setWordWrap(True)
        layout.addWidget(self.error_label)

        self.function_combo.currentTextChanged.connect(
            self._set_custom_expression_for_function
        )
        self.custom_edit.textChanged.connect(self._sync_function_selection)
        self.start_edit.textChanged.connect(self._request_plot)
        self.end_edit.textChanged.connect(self._request_plot)
        self.line_style_combo.currentIndexChanged.connect(self._request_plot)
        self.marker_combo.currentIndexChanged.connect(self._request_plot)
        self.color_combo.currentIndexChanged.connect(self._request_plot)

    def _start_pan(self, event: MouseEvent) -> None:
        """Begin panning when the left mouse button is pressed over the graph."""
        if (
            event.inaxes is not self.canvas.figure.axes[0]
            or event.button != MouseButton.LEFT
        ):
            return
        axes = event.inaxes
        self._pan_origin = (
            event.x,
            event.y,
            axes.get_xlim(),
            axes.get_ylim(),
        )
        self.canvas.setCursor(Qt.CursorShape.ClosedHandCursor)

    def _pan_graph(self, event: MouseEvent) -> None:
        """Move both axes with the pointer while the left button is held."""
        if self._pan_origin is None:
            return

        start_x, start_y, x_limits, y_limits = self._pan_origin
        axes = self.canvas.figure.axes[0]
        width = axes.bbox.width
        height = axes.bbox.height
        if width <= 0 or height <= 0:
            return

        delta_x = -(event.x - start_x) * (x_limits[1] - x_limits[0]) / width
        delta_y = -(event.y - start_y) * (y_limits[1] - y_limits[0]) / height
        axes.set_xlim(x_limits[0] + delta_x, x_limits[1] + delta_x)
        axes.set_ylim(y_limits[0] + delta_y, y_limits[1] + delta_y)
        self.canvas.draw_idle()

    def _stop_pan(self, _event: MouseEvent) -> None:
        """Stop panning and restore the default mouse cursor."""
        if self._pan_origin is not None:
            self._pan_origin = None
            self.canvas.unsetCursor()

    def _zoom_graph(self, event: MouseEvent) -> None:
        """Zoom around the mouse position when the wheel is scrolled."""
        if (
            event.inaxes is not self.canvas.figure.axes[0]
            or event.xdata is None
            or event.ydata is None
        ):
            return

        scale = 1.2 ** (-event.step)
        axes = event.inaxes
        x_start, x_end = axes.get_xlim()
        y_start, y_end = axes.get_ylim()
        axes.set_xlim(
            event.xdata + (x_start - event.xdata) * scale,
            event.xdata + (x_end - event.xdata) * scale,
        )
        axes.set_ylim(
            event.ydata + (y_start - event.ydata) * scale,
            event.ydata + (y_end - event.ydata) * scale,
        )
        self.canvas.draw_idle()

    def _set_custom_expression_for_function(self, function_name: str) -> None:
        """Keep the custom field matched to the selected preset or custom mode."""
        if function_name == "Custom":
            matching_function = self._matching_predefined_function(
                self.custom_edit.text()
            )
            if matching_function is not None:
                self.function_combo.setCurrentText(matching_function)
            else:
                self.plot_requested.emit()
            return

        expression = self.PREDEFINED_EXPRESSIONS.get(function_name)
        if expression is None:
            return

        was_blocked = self.custom_edit.blockSignals(True)
        self.custom_edit.setText(expression)
        self.custom_edit.blockSignals(was_blocked)
        self.plot_requested.emit()

    def _sync_function_selection(self, expression: str) -> None:
        """Keep the dropdown on a preset or the explicit Custom selection."""
        function_name = self._matching_predefined_function(expression)
        if function_name is None:
            if self.function_combo.currentText() != "Custom":
                self.function_combo.setCurrentText("Custom")
            else:
                self.plot_requested.emit()
            return

        if self.function_combo.currentText() != function_name:
            self.function_combo.setCurrentText(function_name)
        else:
            self.plot_requested.emit()

    @classmethod
    def _matching_predefined_function(cls, expression: str) -> str | None:
        return next(
            (
                name
                for name, predefined_expression in cls.PREDEFINED_EXPRESSIONS.items()
                if expression == predefined_expression
            ),
            None,
        )

    def _request_plot(self, *_args: object) -> None:
        """Request a graph refresh after a control changes."""
        self.plot_requested.emit()

    def show_error(self, message: str) -> None:
        """Show a plot validation error while retaining the last successful graph."""
        self.error_label.setText(message)

    @staticmethod
    def _style_label(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("sectionLabel")
        return label


class HistoryPage(QWidget):
    """Display saved calculator actions in newest-first order."""

    entry_selected = pyqtSignal(str, str, str, str)

    def __init__(self) -> None:
        super().__init__()
        layout = _create_page(
            self,
            "Calculation History",
            "Saved actions can be reopened and rerun in their original workspace.",
        )
        card, card_layout = _create_card()
        self.entries_list = QListWidget()
        self.entries_list.setObjectName("historyList")
        self.entries_list.setCursor(Qt.CursorShape.PointingHandCursor)
        self.entries_list.itemClicked.connect(self._on_item_clicked)
        card_layout.addWidget(self.entries_list)
        layout.addWidget(card, 1)

    def refresh(self, entries: list[tuple[str, ...]]) -> None:
        """Replace the displayed rows with the latest database entries."""
        self.entries_list.clear()
        for entry in entries:
            kind, expression, details, timestamp = entry[:4]
            action = entry[4] if len(entry) > 4 else "Expression evaluation"
            context = entry[5] if len(entry) > 5 else "{}"
            item = QListWidgetItem(
                f"{timestamp}  |  {action}: {expression} = {details} ({kind})"
            )
            item.setData(Qt.ItemDataRole.UserRole, action)
            item.setData(Qt.ItemDataRole.UserRole + 1, kind)
            item.setData(Qt.ItemDataRole.UserRole + 2, expression)
            item.setData(Qt.ItemDataRole.UserRole + 3, context)
            self.entries_list.addItem(item)

    def _on_item_clicked(self, item: QListWidgetItem) -> None:
        """Emit the action and stored input needed to replay it."""
        action = item.data(Qt.ItemDataRole.UserRole)
        kind = item.data(Qt.ItemDataRole.UserRole + 1)
        expression = item.data(Qt.ItemDataRole.UserRole + 2)
        context = item.data(Qt.ItemDataRole.UserRole + 3)
        if action is not None and kind is not None and expression is not None:
            self.entry_selected.emit(action, kind, expression, context or "{}")


class CalculusPage(QWidget):
    """Provide differentiation and integration controls in a compact workspace."""

    operation_requested = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        layout = _create_page(
            self,
            "Calculus",
            "Differentiate or integrate a function of x.",
        )

        self.mode_toggle = QWidget()
        self.mode_toggle.setObjectName("angleModeButtonsContainer")
        self.mode_toggle.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed
        )
        mode_layout = QHBoxLayout(self.mode_toggle)
        mode_layout.setContentsMargins(6, 4, 6, 4)
        mode_layout.setSpacing(4)
        self.differentiation_button = QPushButton("Differentiation")
        self.differentiation_button.setObjectName("calculusModeButton")
        self.differentiation_button.setCheckable(True)
        self.differentiation_button.setChecked(True)
        self.differentiation_button.setMinimumSize(160, 38)
        self.integration_button = QPushButton("Integration")
        self.integration_button.setObjectName("calculusModeButton")
        self.integration_button.setCheckable(True)
        self.integration_button.setMinimumSize(140, 38)
        self._mode_group = QButtonGroup(self)
        self._mode_group.setExclusive(True)
        self._mode_group.addButton(self.differentiation_button)
        self._mode_group.addButton(self.integration_button)
        mode_layout.addWidget(self.differentiation_button)
        mode_layout.addWidget(self.integration_button)
        layout.addWidget(self.mode_toggle, alignment=Qt.AlignmentFlag.AlignLeft)

        self.input_card, input_layout = _create_card()
        self.input_card.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed
        )
        input_row = QHBoxLayout()
        input_row.setSpacing(8)
        self.differentiation_edit = _create_input("Example: sin(x) + x^2")
        self.integration_edit = _create_input("Example: sin(x) + x^2")
        self.integration_edit.hide()
        input_row.addWidget(self.differentiation_edit, 1)
        input_row.addWidget(self.integration_edit, 1)
        self.order_control = QWidget()
        order_layout = QHBoxLayout(self.order_control)
        order_layout.setContentsMargins(0, 0, 0, 0)
        order_layout.setSpacing(6)
        order_layout.addWidget(self._label("ORDER (DEFAULT 1)"))
        self.order_edit = _create_input("1")
        self.order_edit.setText("1")
        self.order_edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.order_edit.setFixedWidth(64)
        order_layout.addWidget(self.order_edit)
        input_row.addWidget(self.order_control)
        self.operation_button = QPushButton("Differentiate")
        self.operation_button.setObjectName("primaryButton")
        self.operation_button.setFixedWidth(140)
        self.operation_button.setProperty("compactButton", True)
        self.operation_button.clicked.connect(
            lambda _checked=False: self.operation_requested.emit()
        )
        input_row.addWidget(self.operation_button)
        input_layout.addLayout(input_row)

        self.integration_controls = QWidget()
        integration_controls_layout = QHBoxLayout(self.integration_controls)
        integration_controls_layout.setContentsMargins(0, 0, 0, 0)
        integration_controls_layout.setSpacing(8)
        toggle_container = QWidget()
        toggle_container.setObjectName("angleModeButtonsContainer")
        toggle_layout = QHBoxLayout(toggle_container)
        toggle_layout.setContentsMargins(6, 4, 6, 4)
        toggle_layout.setSpacing(4)
        self.indefinite_button = QPushButton("Indefinite")
        self.indefinite_button.setObjectName("indefiniteButton")
        self.indefinite_button.setCheckable(True)
        self.indefinite_button.setChecked(True)
        self.indefinite_button.setMinimumHeight(38)
        self.definite_button = QPushButton("Definite")
        self.definite_button.setObjectName("definiteButton")
        self.definite_button.setCheckable(True)
        self.definite_button.setMinimumHeight(38)
        self._integral_type_group = QButtonGroup(self)
        self._integral_type_group.setExclusive(True)
        self._integral_type_group.addButton(self.indefinite_button)
        self._integral_type_group.addButton(self.definite_button)
        toggle_layout.addWidget(self.indefinite_button)
        toggle_layout.addWidget(self.definite_button)
        integration_controls_layout.addWidget(toggle_container)

        self.bounds_widget = QWidget()
        bounds_layout = QHBoxLayout(self.bounds_widget)
        bounds_layout.setContentsMargins(0, 0, 0, 0)
        bounds_layout.setSpacing(8)
        self.lower_label = self._label("Lower")
        self.lower_edit = _create_input("0 or a")
        self.upper_label = self._label("Upper")
        self.upper_edit = _create_input("1 or b")
        bounds_layout.addWidget(self.lower_label)
        bounds_layout.addWidget(self.lower_edit, 1)
        bounds_layout.addWidget(self.upper_label)
        bounds_layout.addWidget(self.upper_edit, 1)
        self.bounds_widget.setVisible(False)
        integration_controls_layout.addWidget(self.bounds_widget, 1)
        input_layout.addWidget(self.integration_controls)
        self.integration_controls.hide()

        self.function_keypad = FunctionKeypad()
        self.function_keypad.symbol_clicked.connect(self._insert_expression_symbol)
        input_layout.addWidget(self.function_keypad)

        self.differentiation_button.toggled.connect(
            lambda checked: checked and self._update_mode()
        )
        self.integration_button.toggled.connect(
            lambda checked: checked and self._update_mode()
        )
        self.definite_button.toggled.connect(self._update_bound_visibility)
        layout.addWidget(self.input_card)

        self.result_card, result_layout = _create_card()
        self.result_card.setFixedHeight(160)
        result_title = QLabel("RESULT")
        result_title.setObjectName("sectionLabel")
        result_layout.addWidget(result_title)
        self.result_label = QLabel("")
        self.result_label.setObjectName("workspaceResult")
        self.result_label.setTextFormat(Qt.TextFormat.PlainText)
        self.result_label.setWordWrap(True)
        result_layout.addWidget(self.result_label)
        self.error_label = QLabel("")
        self.error_label.setObjectName("workspaceError")
        self.error_label.setWordWrap(True)
        result_layout.addWidget(self.error_label)
        layout.addWidget(self.result_card)
        layout.addStretch(1)

    @property
    def expression_edit(self) -> QLineEdit:
        """Return the expression field for the selected operation."""
        if self.is_differentiation:
            return self.differentiation_edit
        return self.integration_edit

    @property
    def is_differentiation(self) -> bool:
        """Whether differentiation mode is selected."""
        return self.differentiation_button.isChecked()

    @property
    def is_definite_integral(self) -> bool:
        """Whether the definite-integral toggle is selected."""
        return self.definite_button.isChecked()

    def _update_bound_visibility(self, _checked: bool = False) -> None:
        self.bounds_widget.setVisible(
            self.integration_button.isChecked() and self.definite_button.isChecked()
        )
        self.order_control.setVisible(
            self.is_differentiation or not self.is_definite_integral
        )

    def _update_mode(self) -> None:
        """Show the selected expression field and its matching action controls."""
        is_differentiation = self.is_differentiation
        self.differentiation_edit.setVisible(is_differentiation)
        self.integration_edit.setVisible(not is_differentiation)
        self.integration_controls.setVisible(not is_differentiation)
        self.operation_button.setText(
            "Differentiate" if is_differentiation else "Integrate"
        )
        self._update_bound_visibility()

    def _insert_expression_symbol(self, symbol: str) -> None:
        """Insert a keypad symbol into the currently active expression."""
        self.expression_edit.insert(symbol)

    @staticmethod
    def _label(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("sectionLabel")
        return label

    def show_result(self, result: str) -> None:
        """Display a successful symbolic result."""
        self.error_label.clear()
        self.result_label.setText(result)

    def show_error(self, message: str) -> None:
        """Display a validation or calculus error."""
        self.result_label.clear()
        self.error_label.setText(message)
