"""Runtime behavior and page navigation for the Scientific Calculator UI.

Call install_ui_refinements(window, ui) immediately after ui.setupUi(window).
The generated UI remains the source of the calculator's existing widgets.
"""

from typing import ClassVar

from PyQt6.QtCore import QEasingCurve, QEvent, QObject, QPropertyAnimation, Qt
from PyQt6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QGridLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)


class UIRefinements(QObject):
    EXPANDED_WIDTH = 260
    COLLAPSED_WIDTH = 72
    AUTO_COLLAPSE_WIDTH = 1180

    PAGES: ClassVar[dict[str, tuple[str, str]]] = {
        "home": ("Home", "Welcome to your scientific workspace."),
        "calculator": (
            "Scientific Calculator",
            "Basic operations, trigonometry, logarithms, powers, and constants.",
        ),
        "linear_solver": ("Linear Solver", "Solve linear equations. Coming soon."),
        "system_solver": ("System Solver", "Solve systems of equations. Coming soon."),
        "function_plotter": (
            "Function Plotter",
            "Explore and plot mathematical functions. Coming soon.",
        ),
        "calculus_engine": (
            "Calculus Engine",
            "Explore differentiation and integration. Coming soon.",
        ),
    }

    NAVIGATION: ClassVar[list[tuple[str, str, str, str]]] = [
        ("homeNavigationButton", "⌂", "Home", "home"),
        ("calculatorNavigationButton", "▦", "Calculator", "calculator"),
        ("linearSolverNavigationButton", "x=", "Linear Solver", "linear_solver"),
        ("systemSolverNavigationButton", "⠿", "System Solver", "system_solver"),
        (
            "functionPlotterNavigationButton",
            "⌁",
            "Function Plotter",
            "function_plotter",
        ),
        ("calculusEngineNavigationButton", "∫", "Calculus Engine", "calculus_engine"),
    ]

    def __init__(self, window, ui):
        super().__init__(window)

        self.window = window
        self.ui = ui
        self._collapsed = False
        self._last_width = self.window.width()
        self._original_nav_text = {}
        self._sidebar_label_text = {}
        self._sidebar_label_heights = {}
        self._sidebar_animation = QPropertyAnimation(
            ui.sidebarFrame, b"maximumWidth", window
        )
        self._sidebar_animation.setDuration(180)
        self._sidebar_animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._sidebar_animation.finished.connect(self._finish_sidebar_animation)

        self._remove_custom_title_strip()
        self._configure_angle_selector()
        self._build_pages()
        self._configure_sidebar()
        self._configure_keypad()
        self.window.setMinimumSize(900, 724)
        self.window.installEventFilter(self)
        self._on_resize()

    def _remove_custom_title_strip(self):
        # Keep the native OS title bar and its native minimize/maximize/close controls.
        # The in-app title strip duplicates the app title, so hide it entirely.
        title_bar = getattr(self.ui, "titleBar", None)
        if title_bar is not None:
            title_bar.hide()
            title_bar.setMaximumHeight(0)
        for name in ("minimizeButton", "maximizeButton", "closeButton"):
            button = getattr(self.ui, name, None)
            if button is not None:
                button.hide()
                button.setEnabled(False)
        self.window.setWindowTitle("Scientific Calculator")

    def _configure_angle_selector(self):
        self.angle_group = QButtonGroup(self.window)
        self.angle_group.setExclusive(True)
        for button in (self.ui.degreesButton, self.ui.radiansButton):
            button.setCheckable(True)
            button.setMinimumWidth(0)
            self.angle_group.addButton(button)
        if (
            not self.ui.degreesButton.isChecked()
            and not self.ui.radiansButton.isChecked()
        ):
            self.ui.degreesButton.setChecked(True)

    def _build_pages(self):
        content = self.ui.contentVerticalLayout
        if content.count() == 0:
            return

        # Keep the original header (page title/subtitle) in place. Move the
        # existing calculator controls/display/keypad into a scrollable page.
        header_item = content.takeAt(0)
        self.page_stack = QStackedWidget(self.window)
        self.page_stack.setObjectName("workspacePageStack")

        calculator_page = QWidget()
        calculator_page.setObjectName("calculatorPage")
        calculator_layout = QVBoxLayout(calculator_page)
        calculator_layout.setContentsMargins(0, 0, 0, 0)
        calculator_layout.setSpacing(12)

        while content.count():
            item = content.takeAt(0)
            if item.layout() is not None:
                calculator_layout.addLayout(item.layout())
            elif item.widget() is not None:
                calculator_layout.addWidget(item.widget())
            # Empty spacers are intentionally discarded; layouts own spacing.

        calculator_page.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum
        )
        self.page_stack.addWidget(calculator_page)
        self._page_indices = {"calculator": 0}

        self._home_page = self._make_home_page()
        self.page_stack.addWidget(self._home_page)
        self._page_indices["home"] = 1

        for key in (
            "linear_solver",
            "system_solver",
            "function_plotter",
            "calculus_engine",
        ):
            self.page_stack.addWidget(self._make_placeholder_page(key))
            self._page_indices[key] = self.page_stack.count() - 1

        self.workspace_scroll = QScrollArea()
        self.workspace_scroll.setObjectName("workspaceScrollArea")
        self.workspace_scroll.setWidgetResizable(True)
        self.workspace_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.workspace_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.workspace_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.workspace_scroll.setWidget(self.page_stack)

        # Restore the existing page header as the first item, then insert the
        # scrollable page host beneath it.
        content.addItem(header_item)
        content.addWidget(self.workspace_scroll, 1)
        self.show_page("home")

    def _make_home_page(self):
        page = QWidget()
        page.setObjectName("homePage")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(4, 12, 4, 12)
        layout.setSpacing(14)

        heading = QLabel("Choose a workspace")
        heading.setObjectName("homeHeading")
        layout.addWidget(heading)

        description = QLabel(
            "Select one of the tools below to open its workspace. "
            "The calculator is available now; the other tools are coming soon."
        )
        description.setObjectName("homeDescription")
        description.setWordWrap(True)
        layout.addWidget(description)

        cards = QGridLayout()
        cards.setHorizontalSpacing(12)
        cards.setVerticalSpacing(12)
        entries = [
            (
                "▦",
                "Scientific Calculator",
                "Perform scientific calculations.",
                "calculator",
            ),
            ("x=", "Linear Solver", "Solve linear equations.", "linear_solver"),
            (
                "⠿",
                "System Solver",
                "Solve multiple equations together.",
                "system_solver",
            ),
            (
                "⌁",
                "Function Plotter",
                "Visualize mathematical functions.",
                "function_plotter",
            ),
            (
                "∫",
                "Calculus Engine",
                "Differentiation and integration.",
                "calculus_engine",
            ),
        ]
        for i, (symbol, title, detail, key) in enumerate(entries):
            card = QPushButton(f"{symbol}   {title}\n{detail}")
            card.setObjectName("workspaceHomeCard")
            card.setProperty("workspacePage", key)
            card.setMinimumHeight(104)
            card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            card.setToolTip(f"Open {title}")
            card.clicked.connect(
                lambda checked=False, page_key=key: self.show_page(page_key)
            )
            cards.addWidget(card, i // 2, i % 2)
        layout.addLayout(cards)
        layout.addStretch(1)
        return page

    def _make_placeholder_page(self, key):
        title, description = self.PAGES[key]
        page = QWidget()
        page.setObjectName(f"{key}Page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 32, 8, 32)
        layout.addStretch(1)
        title_label = QLabel(title)
        title_label.setObjectName("placeholderPageTitle")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)
        message = QLabel("Coming soon")
        message.setObjectName("comingSoonLabel")
        message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(message)
        detail = QLabel(description)
        detail.setObjectName("placeholderPageDescription")
        detail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        detail.setWordWrap(True)
        layout.addWidget(detail)
        layout.addStretch(1)
        return page

    def show_page(self, key):
        if key not in self._page_indices:
            return
        self.page_stack.setCurrentIndex(self._page_indices[key])
        title, subtitle = self.PAGES[key]
        self.ui.pageTitleLabel.setText(title)
        self.ui.pageSubtitleLabel.setText(subtitle)
        for object_name, _, _, page_key in self.NAVIGATION:
            button = getattr(self.ui, object_name, None)
            if button is not None:
                button.setProperty("activePage", page_key == key)
                button.style().unpolish(button)
                button.style().polish(button)
        self.current_page = key

    def _configure_sidebar(self):
        sidebar = self.ui.sidebarFrame
        sidebar.setMinimumWidth(0)
        sidebar.setMaximumWidth(self.EXPANDED_WIDTH)
        self.toggle_button = QToolButton(sidebar)
        self.toggle_button.setObjectName("sidebarToggleButton")
        self.toggle_button.setText("☰   Collapse sidebar")
        self.toggle_button.setToolTip("Collapse navigation sidebar")
        self.toggle_button.setMinimumHeight(38)
        self.toggle_button.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.ui.sidebarVerticalLayout.insertWidget(0, self.toggle_button)
        self.toggle_button.clicked.connect(self.toggle_sidebar)

        for object_name, _, label, key in self.NAVIGATION:
            button = getattr(self.ui, object_name, None)
            if button is None:
                continue
            self._original_nav_text[object_name] = button.text()
            button.setToolTip(label)
            button.clicked.connect(
                lambda checked=False, page_key=key: self.show_page(page_key)
            )

        for name in (
            "workspaceSectionLabel",
            "projectInfoLabel",
            "technologyInfoLabel",
        ):
            widget = getattr(self.ui, name, None)
            if widget is not None:
                self._sidebar_label_text[name] = widget.text()
                self._sidebar_label_heights[name] = widget.sizeHint().height()
                widget.setMinimumHeight(self._sidebar_label_heights[name])

    def toggle_sidebar(self):
        self._set_sidebar_collapsed(not self._collapsed, animate=True)

    def _set_sidebar_collapsed(self, collapsed, animate):
        if collapsed == self._collapsed and self.ui.sidebarFrame.maximumWidth() == (
            self.COLLAPSED_WIDTH if collapsed else self.EXPANDED_WIDTH
        ):
            return
        self._collapsed = collapsed
        sidebar = self.ui.sidebarFrame
        target = self.COLLAPSED_WIDTH if collapsed else self.EXPANDED_WIDTH
        self._sidebar_animation.stop()
        if animate:
            sidebar.setMinimumWidth(0)
            self._sidebar_animation.setStartValue(sidebar.width())
            self._sidebar_animation.setEndValue(target)
            self._sidebar_animation.start()
        else:
            sidebar.setMaximumWidth(target)
            sidebar.setMinimumWidth(target)

        self.toggle_button.setToolTip(
            "Expand sidebar" if collapsed else "Collapse sidebar"
        )
        self.toggle_button.setText("☰" if collapsed else "☰   Collapse sidebar")
        for object_name, icon, label, _ in self.NAVIGATION:
            button = getattr(self.ui, object_name, None)
            if button is not None:
                button.setText(
                    icon if collapsed else self._original_nav_text[object_name]
                )
                button.setToolTip(label)
                button.setMinimumWidth(38 if collapsed else 0)
        for name in (
            "workspaceSectionLabel",
            "projectInfoLabel",
            "technologyInfoLabel",
        ):
            widget = getattr(self.ui, name, None)
            if widget is not None:
                widget.setText("" if collapsed else self._sidebar_label_text[name])
        self.ui.sidebarFooterLine.setVisible(not collapsed)
        self.ui.sidebarVerticalLayout.setContentsMargins(
            8 if collapsed else 24,
            24,
            8 if collapsed else 24,
            20,
        )

    def _finish_sidebar_animation(self):
        target = self.COLLAPSED_WIDTH if self._collapsed else self.EXPANDED_WIDTH
        self.ui.sidebarFrame.setMinimumWidth(target)

    def _configure_keypad(self):
        grid = getattr(self.ui, "keypadGridLayout", None)
        if grid is None:
            return
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)
        grid.setContentsMargins(0, 0, 0, 0)
        for col in range(grid.columnCount()):
            grid.setColumnStretch(col, 1)
        for index in range(grid.count()):
            item = grid.itemAt(index)
            widget = item.widget() if item else None
            if widget is not None:
                widget.setMinimumWidth(0)
                widget.setMinimumHeight(46)
                widget.setProperty("keypadButton", True)
                widget.setSizePolicy(
                    QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
                )

    def _on_resize(self):
        width = self.window.width()
        shrinking_past_threshold = (
            width < self._last_width
            and self._last_width >= self.AUTO_COLLAPSE_WIDTH
            and width < self.AUTO_COLLAPSE_WIDTH
        )
        self._last_width = width
        if shrinking_past_threshold and not self._collapsed:
            self._set_sidebar_collapsed(True, animate=False)

    def eventFilter(self, watched, event):
        if watched is self.window and event.type() == QEvent.Type.Resize:
            self._on_resize()
        return False


def install_ui_refinements(window, ui):
    controller = UIRefinements(window, ui)
    window._ui_refinements = controller
    return controller
