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


class UiRefinements(QObject):
    """Add workspace navigation and responsive behavior to the generated UI."""

    # Width limits are shared by button toggles and automatic responsive collapse.
    EXPANDED_WIDTH = 260
    COLLAPSED_WIDTH = 72
    AUTO_COLLAPSE_WIDTH = 1180

    # Page metadata drives both navigation headers and placeholder descriptions.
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

    # Each tuple maps a generated button name to its icon, label, and page key.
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
        """Prepare the window and install its UI refinements.

        Inputs: window - Calculator main window.
            ui - Generated calculator UI instance attached to the window.
        Outputs: None.
        Side Effects: Configures widgets, installs event filtering, and creates
            page and sidebar state.
        How to Handle: Instantiate after the generated UI's `setupUi` call.
        Edge/Base Cases: Resize handling runs after all refinements are installed.
        """
        super().__init__(window)

        # Keep strong references to the window and generated widgets used below.
        self.window = window
        self.ui = ui
        # Cache the current width and original labels for responsive restoration.
        self._collapsed = False
        self._last_width = self.window.width()
        self._original_nav_text = {}
        self._sidebar_label_text = {}
        self._sidebar_label_heights = {}
        # Animate the sidebar's width property rather than rebuilding the layout.
        self._sidebar_animation = QPropertyAnimation(
            ui.sidebarFrame, b"maximumWidth", window
        )
        self._sidebar_animation.setDuration(180)
        self._sidebar_animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._sidebar_animation.finished.connect(self._finish_sidebar_animation)

        # Apply refinements in dependency order: base widgets, pages, then controls.
        self._remove_custom_title_strip()
        self._configure_angle_selector()
        self._build_pages()
        self._configure_sidebar()
        self._configure_keypad()
        self.window.setMinimumSize(900, 740)
        self.window.installEventFilter(self)
        self._on_resize()

    def _remove_custom_title_strip(self):
        """Hide the in-window title strip and use the native window controls.

        Inputs: None.
        Outputs: None.
        Side Effects: Hides title-strip widgets and sets the window title.
        How to Handle: Leave native operating-system window controls available.
        Edge/Base Cases: Missing optional title-strip widgets are skipped.
        """
        # Keep the native OS title bar and its native minimize/maximize/close controls.
        # The in-app title strip duplicates the app title, so hide it entirely.
        title_bar = getattr(self.ui, "titleBar", None)
        if title_bar is not None:
            # Hide the duplicate in-app strip without removing the native title bar.
            title_bar.hide()
            title_bar.setMaximumHeight(0)
        for name in ("minimizeButton", "maximizeButton", "closeButton"):
            button = getattr(self.ui, name, None)
            if button is not None:
                # Disable generated controls because the native window owns these actions.
                button.hide()
                button.setEnabled(False)
        self.window.setWindowTitle("Scientific Calculator")

    def _configure_angle_selector(self):
        """Make the degree and radian buttons an exclusive selection group.

        Inputs: None.
        Outputs: None.
        Side Effects: Configures both angle buttons and selects degrees if neither
            button is selected.
        How to Handle: Keep the selector's initial state consistent with the engine.
        Edge/Base Cases: Preserve an existing selection.
        """
        self.angle_group = QButtonGroup(self.window)
        # Exclusive grouping prevents DEG and RAD from both being active.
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
        """Move calculator controls into a workspace stack with navigation pages.

        Inputs: None.
        Outputs: None.
        Side Effects: Reorganizes the content layout and creates home and
            placeholder pages.
        How to Handle: Preserve the existing header and host pages in a scroll area.
        Edge/Base Cases: Leave the layout unchanged when it contains no items.
        """
        content = self.ui.contentVerticalLayout
        if content.count() == 0:
            return

        # Keep the original header (page title/subtitle) in place. Move the
        # existing calculator controls/display/keypad into a scrollable page.
        header_item = content.takeAt(0)
        # The stack owns each workspace page; the scroll area hosts the full stack.
        self.page_stack = QStackedWidget(self.window)
        self.page_stack.setObjectName("workspacePageStack")

        calculator_page = QWidget()
        calculator_page.setObjectName("calculatorPage")
        calculator_layout = QVBoxLayout(calculator_page)
        calculator_layout.setContentsMargins(0, 0, 0, 0)
        calculator_layout.setSpacing(12)

        while content.count():
            # Transfer existing calculator controls into the calculator page.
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
        # Keep page keys mapped to stack indices for direct navigation.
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
            # Other workspaces remain navigable while their features are pending.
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
        # The page stack becomes the scroll area's only child.
        self.workspace_scroll.setWidget(self.page_stack)

        # Restore the existing page header as the first item, then insert the
        # scrollable page host beneath it.
        content.addItem(header_item)
        content.addWidget(self.workspace_scroll, 1)
        self.show_page("home")

    def _make_home_page(self):
        """Create the workspace landing page and its navigation cards.

        Inputs: None.
        Outputs: QWidget - Home page containing tool cards.
        Side Effects: Connects each card to its matching page-navigation action.
        How to Handle: Add the returned page to the workspace page stack.
        Edge/Base Cases: Cards for unavailable tools navigate to their placeholder
            pages.
        """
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
        # Keep card content and destinations together so one loop builds the grid.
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
            # Capture the page key now so each button keeps its own destination.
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
        """Create a placeholder page for a registered workspace.

        Inputs: key (str) - Page identifier defined in `PAGES`.
        Outputs: QWidget - A page with its title and availability description.
        Side Effects: None.
        How to Handle: Add the page to the stack and register its page index.
        Edge/Base Cases: Unknown keys raise KeyError.
        """
        title, description = self.PAGES[key]
        page = QWidget()
        page.setObjectName(f"{key}Page")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(8, 32, 8, 32)
        # Stretch around the labels to center placeholder content vertically.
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
        """Select a workspace page and update its header and navigation state.

        Inputs: key (str) - Page identifier to display.
        Outputs: None.
        Side Effects: Updates the page stack, page header, active navigation styles,
            and current-page state.
        How to Handle: Ignore keys that are not registered in the page stack.
        Edge/Base Cases: An unknown page key leaves the current page unchanged.
        """
        if key not in self._page_indices:
            return
        # Change the visible page and synchronize the shared header labels.
        self.page_stack.setCurrentIndex(self._page_indices[key])
        title, subtitle = self.PAGES[key]
        self.ui.pageTitleLabel.setText(title)
        self.ui.pageSubtitleLabel.setText(subtitle)
        for object_name, _, _, page_key in self.NAVIGATION:
            # Refresh each available button's active state and style.
            button = getattr(self.ui, object_name, None)
            if button is not None:
                button.setProperty("activePage", page_key == key)
                button.style().unpolish(button)
                button.style().polish(button)
        self.current_page = key

    def _configure_sidebar(self):
        """Configure the sidebar toggle and navigation buttons.

        Inputs: None.
        Outputs: None.
        Side Effects: Adds the toggle button, connects navigation handlers, and
            stores original label text and dimensions.
        How to Handle: Retain original navigation labels for collapsed-state restore.
        Edge/Base Cases: Missing optional navigation or label widgets are skipped.
        """
        sidebar = self.ui.sidebarFrame
        # Allow the animation to shrink below the generated UI's minimum width.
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

        # Save current labels before any collapse can replace them with icons.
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
            # Cache sidebar text and heights so hidden labels can be restored cleanly.
            widget = getattr(self.ui, name, None)
            if widget is not None:
                self._sidebar_label_text[name] = widget.text()
                self._sidebar_label_heights[name] = widget.sizeHint().height()
                widget.setMinimumHeight(self._sidebar_label_heights[name])

    def toggle_sidebar(self):
        """Toggle the sidebar between expanded and collapsed states.

        Inputs: None.
        Outputs: None.
        Side Effects: Starts a sidebar width animation and updates its labels.
        How to Handle: Delegate the state change to `_set_sidebar_collapsed`.
        Edge/Base Cases: Repeated toggles reverse the current collapsed state.
        """
        self._set_sidebar_collapsed(not self._collapsed, animate=True)

    def _set_sidebar_collapsed(self, collapsed, animate):
        """Apply the requested sidebar state, optionally animating its width.

        Inputs: collapsed (bool) - Whether the sidebar should be collapsed.
            animate (bool) - Whether to animate the width change.
        Outputs: None.
        Side Effects: Updates sidebar width, text, tooltips, margins, and visibility.
        How to Handle: Stop any active animation before applying the new target.
        Edge/Base Cases: Return early when the requested state and width are already
            current.
        """
        if collapsed == self._collapsed and self.ui.sidebarFrame.maximumWidth() == (
            self.COLLAPSED_WIDTH if collapsed else self.EXPANDED_WIDTH
        ):
            return
        self._collapsed = collapsed
        sidebar = self.ui.sidebarFrame
        # Select the target width once for both the animated and immediate paths.
        target = self.COLLAPSED_WIDTH if collapsed else self.EXPANDED_WIDTH
        self._sidebar_animation.stop()
        if animate:
            # Permit shrinking, then animate from the current visual width.
            sidebar.setMinimumWidth(0)
            self._sidebar_animation.setStartValue(sidebar.width())
            self._sidebar_animation.setEndValue(target)
            self._sidebar_animation.start()
        else:
            # Responsive auto-collapse applies the final width without animation.
            sidebar.setMaximumWidth(target)
            sidebar.setMinimumWidth(target)

        # Update toggle affordance and replace text labels with icons when compact.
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
            # Empty text saves space but the cached labels restore on expansion.
            widget = getattr(self.ui, name, None)
            if widget is not None:
                widget.setText("" if collapsed else self._sidebar_label_text[name])
        self.ui.sidebarFooterLine.setVisible(not collapsed)
        # Reduce horizontal padding along with the sidebar width.
        self.ui.sidebarVerticalLayout.setContentsMargins(
            8 if collapsed else 24,
            24,
            8 if collapsed else 24,
            20,
        )

    def _finish_sidebar_animation(self):
        """Set the sidebar's minimum width to its final animated width.

        Inputs: None.
        Outputs: None.
        Side Effects: Applies the collapsed or expanded minimum width.
        How to Handle: Connect this method to the sidebar animation's finished event.
        Edge/Base Cases: The target width is derived from the current collapsed state.
        """
        target = self.COLLAPSED_WIDTH if self._collapsed else self.EXPANDED_WIDTH
        self.ui.sidebarFrame.setMinimumWidth(target)

    def _configure_keypad(self):
        """Apply consistent spacing and sizing to keypad buttons.

        Inputs: None.
        Outputs: None.
        Side Effects: Updates keypad layout spacing and each button's size policy.
        How to Handle: Configure the grid only when it exists.
        Edge/Base Cases: If the UI has no keypad grid, return without changes.
        """
        grid = getattr(self.ui, "keypadGridLayout", None)
        if grid is None:
            return
        # Remove generated spacing so refinements control the keypad grid geometry.
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)
        grid.setContentsMargins(0, 0, 0, 0)
        for col in range(grid.columnCount()):
            # Give each column equal room to expand with its parent widget.
            grid.setColumnStretch(col, 1)
        for index in range(grid.count()):
            # Layout items can be spacers, so only configure actual widgets.
            item = grid.itemAt(index)
            widget = item.widget() if item else None
            if widget is not None:
                # Keep every key visible and evenly sized as the window changes.
                widget.setMinimumWidth(0)
                widget.setMinimumHeight(46)
                widget.setProperty("keypadButton", True)
                widget.setSizePolicy(
                    QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
                )

    def _on_resize(self):
        """Automatically collapse the sidebar when shrinking below its threshold.

        Inputs: None.
        Outputs: None.
        Side Effects: Updates the recorded window width and may collapse the sidebar.
        How to Handle: Collapse only when a shrinking window crosses the threshold.
        Edge/Base Cases: Expanding or resizing while already below the threshold
            does not trigger an additional collapse.
        """
        width = self.window.width()
        shrinking_past_threshold = (
            width < self._last_width
            and self._last_width >= self.AUTO_COLLAPSE_WIDTH
            and width < self.AUTO_COLLAPSE_WIDTH
        )
        # Store the width before applying the auto-collapse transition.
        self._last_width = width
        if shrinking_past_threshold and not self._collapsed:
            self._set_sidebar_collapsed(True, animate=False)

    def eventFilter(self, watched, event):
        """Handle window resize events and allow normal event processing.

        Inputs: watched - Object whose event is being filtered.
            event - Qt event received by the watched object.
        Outputs: bool - False so the event continues through normal processing.
        Side Effects: May update sidebar state after a window resize.
        How to Handle: Respond only to resize events from the main window.
        Edge/Base Cases: Other events and watched objects pass through unchanged.
        """
        if watched is self.window and event.type() == QEvent.Type.Resize:
            # Only window resize events affect the responsive sidebar.
            self._on_resize()
        # Do not consume the event; Qt still needs to deliver normal resize handling.
        return False


def install_ui_refinements(window, ui):
    """Create and retain the runtime refinements for a calculator window.

    Inputs: window - Calculator main window.
        ui - Generated calculator UI instance.
    Outputs: UiRefinements - The installed refinements controller.
    Side Effects: Stores the controller on the window to retain its lifetime.
    How to Handle: Call immediately after `ui.setupUi(window)`.
    Edge/Base Cases: Repeated calls create and attach a new controller.
    """
    # Keep a reference on the window so the QObject controller is not collected.
    controller = UiRefinements(window, ui)
    window._ui_refinements = controller
    return controller
