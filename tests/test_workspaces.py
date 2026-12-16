import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from matplotlib.backend_bases import MouseButton, MouseEvent
from matplotlib.figure import Figure
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
)

from core.history_manager import HistoryManager
from core.plot import GraphPlotter
from gui.calculator_controller import CalculatorController
from gui.workspaces import (
    CalculusPage,
    FunctionKeypad,
    FunctionPlotterPage,
    HistoryPage,
    HomePage,
    SystemSolverPage,
    WorkspaceTile,
)


class WorkspaceWidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.application = QApplication.instance() or QApplication([])

    def test_function_keypad_inserts_at_the_expression_cursor(self) -> None:
        field = QLineEdit()
        field.setText("ab")
        field.setCursorPosition(1)
        keypad = FunctionKeypad()
        keypad.symbol_clicked.connect(field.insert)
        keypad.show()
        self.application.processEvents()

        button = next(
            button
            for button in keypad.findChildren(QPushButton)
            if button.text() == "sin"
        )
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)

        self.assertEqual(field.text(), "asin(b")
        self.assertIsInstance(keypad.layout(), QHBoxLayout)
        self.assertEqual(keypad.layout().count(), len(FunctionKeypad.SYMBOLS))
        self.assertGreaterEqual(button.height(), 36)

    def test_home_dashboard_launchers_and_recent_items(self) -> None:
        page = HomePage()
        stylesheet = Path(__file__).parents[1] / "qt_designer" / "style.qss"
        page.setStyleSheet(stylesheet.read_text(encoding="utf-8"))
        page.resize(760, 710)
        page.show()
        self.application.processEvents()

        self.assertEqual(len(page.findChildren(WorkspaceTile)), 5)
        self.assertEqual(
            page.launch_card.sizePolicy().verticalPolicy(),
            QSizePolicy.Policy.Expanding,
        )
        self.assertEqual(
            page.recent_card.sizePolicy().verticalPolicy(),
            QSizePolicy.Policy.Expanding,
        )
        self.assertEqual(page.findChildren(QScrollArea), [])
        self.assertTrue(page.recent_list.isHidden())
        self.assertFalse(page.recent_empty_label.isHidden())
        self.assertIsInstance(page.dashboard_layout, QVBoxLayout)

        clicked_tiles: list[bool] = []
        page.calculator_button.clicked.connect(
            lambda checked: clicked_tiles.append(checked)
        )
        title_label = page.calculator_button.findChild(QLabel, "homeTileTitle")
        QTest.mouseClick(
            page.calculator_button,
            Qt.MouseButton.LeftButton,
            pos=title_label.geometry().center(),
        )
        self.assertEqual(clicked_tiles, [False])

        card_heights = (page.launch_card.height(), page.recent_card.height())
        page.resize(760, 1000)
        self.application.processEvents()
        self.assertGreater(page.launch_card.height(), card_heights[0])
        self.assertGreater(page.recent_card.height(), card_heights[1])
        page.resize(760, 710)

        page.refresh_recent(
            [
                ("Calculation", "3*34", "102", "2026-12-06 10:00:00"),
                ("Error", "asin(2)", "Invalid input", "2026-12-06 10:01:00"),
                ("Calculation", "8/2", "4", "2026-12-06 10:02:00"),
                ("Calculation", "2^3", "8", "2026-12-06 10:03:00"),
                ("Calculation", "5+5", "10", "2026-12-06 10:04:00"),
            ]
        )
        self.assertEqual(page.recent_list.count(), 4)
        self.assertFalse(page.recent_list.isHidden())
        self.assertTrue(page.recent_empty_label.isHidden())
        self.application.processEvents()
        self.assertEqual(page.recent_list.verticalScrollBar().maximum(), 0)
        card_gap = (
            page.recent_card.geometry().top() - page.launch_card.geometry().bottom() - 1
        )
        self.assertLessEqual(card_gap, page.dashboard_layout.spacing() + 4)
        self.assertLessEqual(page.recent_card.geometry().bottom(), page.height() - 22)

        selected_entries: list[tuple[str, str, str, str]] = []
        page.entry_selected.connect(
            lambda action, kind, expression, context: selected_entries.append(
                (action, kind, expression, context)
            )
        )
        page.recent_list.itemClicked.emit(page.recent_list.item(0))
        self.assertEqual(
            selected_entries,
            [("Expression evaluation", "Calculation", "3*34", "{}")],
        )
        page.resize(960, 710)
        self.application.processEvents()
        self.assertGreater(
            page.recent_card.geometry().top(),
            page.launch_card.geometry().bottom(),
        )
        self.assertEqual(
            page.recent_card.geometry().x(), page.launch_card.geometry().x()
        )
        self.assertEqual(page.recent_card.width(), page.launch_card.width())
        self.assertEqual(page.recent_card.height(), page.launch_card.height())
        self.assertLessEqual(page.recent_card.geometry().bottom(), page.height() - 22)

    def test_controller_opens_on_the_home_page(self) -> None:
        history = HistoryManager(":memory:")
        with patch("gui.calculator_controller.HistoryManager", return_value=history):
            controller = CalculatorController()

        try:
            self.assertIs(
                controller._workspace_stack.currentWidget(), controller._home_page
            )
            self.assertTrue(controller._navigation_buttons["Home"].isChecked())
        finally:
            controller._application.aboutToQuit.disconnect(controller._history.close)
            controller._history.close()
            controller._window.close()

    def test_controller_calculates_and_records_successes_and_errors(self) -> None:
        history = HistoryManager(":memory:")
        with patch("gui.calculator_controller.HistoryManager", return_value=history):
            controller = CalculatorController()

        try:
            controller._navigation_buttons["Calculator"].click()
            self.assertIs(
                controller._workspace_stack.currentWidget(), controller._calculator_page
            )
            controller._ui.expressionInput.setText("2 + 3")
            controller._ui.equalsButton.click()
            self.assertEqual(controller._ui.resultLabel.text(), "5")
            self.assertEqual(
                history.get_entries()[0][:3], ("Calculation", "2 + 3", "5")
            )

            controller.on_history_entry_selected("2 + 3", "Calculation")
            self.assertEqual(len(history.get_entries()), 1)

            controller._ui.expressionInput.setText("1 / 0")
            controller._ui.equalsButton.click()
            self.assertEqual(
                controller._ui.resultLabel.text(), "Cannot divide by zero."
            )
            self.assertEqual(
                history.get_entries()[0][:3],
                (
                    "Error",
                    "1 / 0",
                    "Cannot divide by zero.",
                ),
            )
        finally:
            controller._application.aboutToQuit.disconnect(controller._history.close)
            controller._history.close()
            controller._window.close()

    def test_calculus_mode_toggle_and_definite_bounds(self) -> None:
        page = CalculusPage()
        page.show()
        self.application.processEvents()

        self.assertFalse(hasattr(page, "tabs"))
        self.assertTrue(page.differentiation_button.isChecked())
        self.assertTrue(page.is_differentiation)
        self.assertIs(page.expression_edit, page.differentiation_edit)
        self.assertEqual(page.operation_button.text(), "Differentiate")
        for button in (page.differentiation_button, page.integration_button):
            self.assertGreaterEqual(button.height(), 38)
            self.assertGreaterEqual(
                button.contentsRect().width(),
                button.fontMetrics().horizontalAdvance(button.text()),
            )
        self.assertEqual(
            page.input_card.sizePolicy().verticalPolicy(),
            QSizePolicy.Policy.Fixed,
        )
        self.assertEqual(page.input_card.layout().spacing(), 8)
        self.assertEqual(page.result_card.layout().spacing(), 8)
        self.assertEqual(page.result_card.height(), 160)
        self.assertTrue(page.bounds_widget.isHidden())
        self.assertIsInstance(page.order_edit, QLineEdit)
        self.assertEqual(page.order_edit.text(), "1")
        self.assertFalse(page.order_control.isHidden())

        page.integration_button.click()
        self.assertFalse(page.is_differentiation)
        self.assertIs(page.expression_edit, page.integration_edit)
        self.assertEqual(page.operation_button.text(), "Integrate")
        self.assertFalse(page.integration_controls.isHidden())
        self.assertGreaterEqual(page.indefinite_button.height(), 38)
        self.assertTrue(page.bounds_widget.isHidden())

        page.definite_button.click()
        self.assertFalse(page.bounds_widget.isHidden())
        self.assertTrue(page.order_control.isHidden())
        page.indefinite_button.click()
        self.assertTrue(page.bounds_widget.isHidden())
        self.assertFalse(page.order_control.isHidden())

        page.differentiation_button.click()
        self.assertTrue(page.integration_controls.isHidden())
        self.assertIs(page.expression_edit, page.differentiation_edit)

    def test_solver_page_has_dynamic_equations_and_calculus_style_function_buttons(
        self,
    ) -> None:
        page = SystemSolverPage()

        self.assertEqual(len(page.equation_fields), 2)
        self.assertFalse(hasattr(page, "linear_button"))
        self.assertFalse(hasattr(page, "nonlinear_button"))
        self.assertIsInstance(page.function_keypad, FunctionKeypad)
        self.assertEqual(
            page.function_keypad.layout().count(),
            len(FunctionKeypad.SYMBOLS),
        )
        page.add_equation()
        self.assertEqual(len(page.equation_fields), 3)
        page.remove_equation()
        self.assertEqual(len(page.equation_fields), 2)
        self.assertEqual(
            page.input_card.sizePolicy().verticalPolicy(),
            QSizePolicy.Policy.Expanding,
        )
        self.assertGreaterEqual(page.equation_scroll.minimumHeight(), 200)
        self.assertLess(
            page.layout().indexOf(page.input_card),
            page.layout().indexOf(page.result_card),
        )

    def test_controller_solves_equations_with_scientific_notation(self) -> None:
        history = HistoryManager(":memory:")
        with patch("gui.calculator_controller.HistoryManager", return_value=history):
            controller = CalculatorController()

        try:
            page = controller._solver_page
            page.equation_fields[0].setText("1e3*x + y = 1002")
            page.equation_fields[1].setText("x + y = 3")

            controller.on_solve_clicked()

            self.assertIn("x = 1", page.result_label.text())
            self.assertIn("y = 2", page.result_label.text())
            self.assertEqual(page.error_label.text(), "")

            page.equation_fields[0].setText("x^2 + y^2 = 25")
            page.equation_fields[1].setText("y = 3")
            controller.on_solve_clicked()

            self.assertEqual(page.status_label.text(), "MULTIPLE SOLUTIONS")
            self.assertIn("x = -4", page.result_label.text())
            self.assertIn("x = 4", page.result_label.text())
        finally:
            controller._application.aboutToQuit.disconnect(controller._history.close)
            controller._history.close()
            controller._window.close()

    def test_controller_records_and_replays_solver_history(self) -> None:
        history = HistoryManager(":memory:")
        with patch("gui.calculator_controller.HistoryManager", return_value=history):
            controller = CalculatorController()

        try:
            page = controller._solver_page
            page.equation_fields[0].setText("x + y = 3")
            page.equation_fields[1].setText("x - y = 1")
            controller.on_solve_clicked()

            entry = history.get_entries()[0]
            self.assertEqual(entry[4], "System solver")
            self.assertEqual(
                json.loads(entry[5]), {"equations": ["x + y = 3", "x - y = 1"]}
            )
            previous_count = len(history.get_entries())
            controller._history_page.entries_list.itemClicked.emit(
                controller._history_page.entries_list.item(0)
            )
            self.assertIs(
                controller._workspace_stack.currentWidget(), controller._solver_page
            )
            self.assertIn("x = 2", page.result_label.text())
            self.assertEqual(len(history.get_entries()), previous_count)
        finally:
            controller._application.aboutToQuit.disconnect(controller._history.close)
            controller._history.close()
            controller._window.close()

    def test_controller_applies_order_to_derivative_and_indefinite_integral(
        self,
    ) -> None:
        history = HistoryManager(":memory:")
        with patch("gui.calculator_controller.HistoryManager", return_value=history):
            controller = CalculatorController()

        try:
            page = controller._calculus_page
            page.differentiation_edit.setText("x^4")
            page.order_edit.setText("2")
            controller.on_calculus_clicked()
            self.assertIn("12", page.result_label.text())
            self.assertIn("x", page.result_label.text())
            self.assertNotIn("**", page.result_label.text())
            self.assertEqual(history.get_entries()[0][4], "Differentiation")
            self.assertEqual(
                json.loads(history.get_entries()[0][5]),
                {
                    "operation": "differentiate",
                    "order": "2",
                    "definite": False,
                    "lower_bound": "",
                    "upper_bound": "",
                },
            )

            page.integration_button.click()
            page.integration_edit.setText("1")
            page.order_edit.setText("2")
            controller.on_calculus_clicked()
            self.assertIn("C₁", page.result_label.text())
            self.assertIn("C₂", page.result_label.text())
            entries_before_replay = len(history.get_entries())
            history_item = controller._history_page.entries_list.item(0)
            controller._history_page.entries_list.itemClicked.emit(history_item)
            self.assertIs(
                controller._workspace_stack.currentWidget(), controller._calculus_page
            )
            self.assertEqual(page.order_edit.text(), "2")
            self.assertEqual(len(history.get_entries()), entries_before_replay)

            page.order_edit.setText("invalid")
            controller.on_calculus_clicked()
            self.assertIn("integer from 1 to 10", page.error_label.text())
        finally:
            controller._application.aboutToQuit.disconnect(controller._history.close)
            controller._history.close()
            controller._window.close()

    def test_controller_reset_view_button_centers_the_plot_on_origin(self) -> None:
        history = HistoryManager(":memory:")
        with patch("gui.calculator_controller.HistoryManager", return_value=history):
            controller = CalculatorController()

        try:
            page = controller._plotter_page
            axes = controller._plotter.axes
            self.assertFalse(hasattr(page, "navigation_toolbar"))
            axes.set_xlim(2, 4)
            axes.set_ylim(3, 5)

            page.reset_view_button.click()
            self.application.processEvents()

            self.assertEqual(axes.get_xlim(), (-10, 10))
            self.assertAlmostEqual(sum(axes.get_ylim()), 0)
        finally:
            controller._application.aboutToQuit.disconnect(controller._history.close)
            controller._history.close()
            controller._window.close()

    def test_plotter_keeps_dropdown_and_custom_expression_in_sync(self) -> None:
        page = FunctionPlotterPage(GraphPlotter().figure)
        requested_plots: list[bool] = []
        page.plot_requested.connect(lambda: requested_plots.append(True))

        self.assertEqual(page.function_combo.count(), 8)
        self.assertEqual(page.function_combo.currentText(), "Sine")
        page.function_combo.setCurrentText("Quadratic")
        self.assertEqual(page.custom_edit.text(), "x^2")
        page.function_combo.setCurrentText("Custom")
        self.assertEqual(page.function_combo.currentText(), "Quadratic")

        page.custom_edit.setText("x^3 + 1")
        self.assertEqual(page.function_combo.currentText(), "Custom")
        page.custom_edit.setText("pi*x")
        self.assertEqual(page.function_combo.currentText(), "Custom")
        self.assertGreaterEqual(page.function_combo.currentIndex(), 0)
        self.assertTrue(requested_plots)

        figure = GraphPlotter().plot("Sine", -1, 1, custom_expression="pi*x")
        self.assertIsInstance(figure, Figure)

    def test_plotter_graph_and_settings_use_the_horizontal_split(self) -> None:
        page = FunctionPlotterPage(GraphPlotter().figure)

        self.assertIsInstance(page.main_content_layout, QHBoxLayout)
        self.assertEqual(page.main_content_layout.stretch(0), 4)
        self.assertEqual(page.main_content_layout.stretch(1), 1)
        self.assertEqual(page.settings_card.width(), 200)
        self.assertEqual(
            page.graph_card.sizePolicy().verticalPolicy(),
            QSizePolicy.Policy.Expanding,
        )
        self.assertEqual(
            page.expression_card.sizePolicy().verticalPolicy(),
            QSizePolicy.Policy.Fixed,
        )
        self.assertEqual(
            page.graph_card.layout().spacing(),
            8,
        )
        self.assertEqual(
            page.settings_card.sizePolicy().horizontalPolicy(),
            QSizePolicy.Policy.Fixed,
        )
        self.assertEqual(page.expression_card.layout().spacing(), 8)
        self.assertEqual(page.settings_card.layout().spacing(), 8)

    def test_graph_mouse_wheel_zoom_is_centered_on_the_pointer(self) -> None:
        plotter = GraphPlotter()
        plotter.plot("Sine", -5, 5)
        page = FunctionPlotterPage(
            plotter.figure,
            resample_callback=plotter.resample_current_view,
        )
        page.canvas.draw()
        axes = plotter.axes
        x_before, y_before = axes.get_xlim(), axes.get_ylim()
        mouse_x, mouse_y = axes.transData.transform((0, 0))
        event = MouseEvent(
            "scroll_event",
            page.canvas,
            mouse_x,
            mouse_y,
            button="up",
            step=1,
        )

        page._zoom_graph(event)
        self.application.processEvents()

        x_after, y_after = axes.get_xlim(), axes.get_ylim()
        self.assertLess(x_after[1] - x_after[0], x_before[1] - x_before[0])
        self.assertLess(y_after[1] - y_after[0], y_before[1] - y_before[0])
        self.assertLess(abs(x_after[0] + x_after[1]), 1e-10)

    def test_graph_drag_pans_both_axes_without_a_toolbar(self) -> None:
        plotter = GraphPlotter()
        plotter.plot("Sine", -5, 5)
        page = FunctionPlotterPage(plotter.figure)
        page.canvas.draw()
        axes = plotter.axes
        x_before, y_before = axes.get_xlim(), axes.get_ylim()
        mouse_x, mouse_y = axes.transData.transform((0, 0))
        press = MouseEvent(
            "button_press_event",
            page.canvas,
            mouse_x,
            mouse_y,
            button=MouseButton.LEFT,
        )
        page._start_pan(press)
        motion = MouseEvent(
            "motion_notify_event",
            page.canvas,
            mouse_x + 20,
            mouse_y + 20,
            button=MouseButton.LEFT,
        )

        page._pan_graph(motion)
        page._stop_pan(motion)
        self.application.processEvents()

        self.assertLess(sum(axes.get_xlim()), sum(x_before))
        self.assertLess(sum(axes.get_ylim()), sum(y_before))
        self.assertIsNone(page._pan_origin)
        self.assertFalse(hasattr(page, "navigation_toolbar"))

    def test_controller_plots_custom_selection_without_preset_lookup(self) -> None:
        plotter = GraphPlotter()
        page = FunctionPlotterPage(plotter.figure)
        controller = object.__new__(CalculatorController)
        controller._plotter_page = page
        controller._plotter = plotter
        controller._plot_history_timer = QTimer()
        controller._pending_plot_error = None
        controller._pending_plot_details = ""
        page.custom_edit.setText("x^2 + 1")

        controller.on_plot_clicked(record_history=False)

        self.assertEqual(page.function_combo.currentText(), "Custom")
        self.assertEqual(page.error_label.text(), "")
        self.assertIn("f(x) = x^2 + 1", plotter.axes.get_title())

    def test_controller_debounces_and_replays_plot_history(self) -> None:
        history = HistoryManager(":memory:")
        with patch("gui.calculator_controller.HistoryManager", return_value=history):
            controller = CalculatorController()

        try:
            page = controller._plotter_page
            page.custom_edit.setText("x^2 + 1")
            controller._plotter.axes.set_xlim(-1, 1)
            controller._plotter.axes.set_ylim(0, 2)
            self.assertTrue(controller._plot_history_timer.isActive())
            self.assertEqual(controller._plot_history_timer.interval(), 3000)
            controller._plot_history_timer.timeout.emit()

            entry = history.get_entries()[0]
            self.assertEqual(entry[4], "Plotting")
            self.assertEqual(json.loads(entry[5])["custom_expression"], "x^2 + 1")
            previous_count = len(history.get_entries())
            controller._history_page.entries_list.itemClicked.emit(
                controller._history_page.entries_list.item(0)
            )
            self.assertIs(
                controller._workspace_stack.currentWidget(), controller._plotter_page
            )
            self.assertIn("f(x) = x^2 + 1", controller._plotter.axes.get_title())
            self.assertEqual(controller._plotter.axes.get_xlim(), (-1, 1))
            self.assertEqual(controller._plotter.axes.get_ylim(), (0, 2))
            self.assertEqual(len(history.get_entries()), previous_count)
        finally:
            controller._application.aboutToQuit.disconnect(controller._history.close)
            controller._history.close()
            controller._window.close()

    def test_history_items_emit_the_stored_expression_and_kind(self) -> None:
        page = HistoryPage()
        page.refresh(
            [
                ("Calculation", "3*34", "102", "2026-12-06 10:00:00"),
                ("Error", "asin(2)", "Invalid input", "2026-12-06 10:01:00"),
            ]
        )
        selected_entries: list[tuple[str, str, str, str]] = []
        page.entry_selected.connect(
            lambda action, kind, expression, context: selected_entries.append(
                (action, kind, expression, context)
            )
        )
        item = page.entries_list.item(0)

        page.entries_list.itemClicked.emit(item)

        self.assertEqual(item.data(Qt.ItemDataRole.UserRole), "Expression evaluation")
        self.assertEqual(
            selected_entries,
            [("Expression evaluation", "Calculation", "3*34", "{}")],
        )
        error_item = page.entries_list.item(1)
        page.entries_list.itemClicked.emit(error_item)
        self.assertEqual(error_item.data(Qt.ItemDataRole.UserRole + 2), "asin(2)")
        self.assertEqual(
            selected_entries[-1],
            ("Expression evaluation", "Error", "asin(2)", "{}"),
        )


if __name__ == "__main__":
    unittest.main()
