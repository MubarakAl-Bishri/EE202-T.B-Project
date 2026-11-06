import math
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QEvent, QPoint, Qt
from PyQt6.QtGui import QImage, QKeyEvent, QPainter, QTextCharFormat
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMainWindow

from core import AngleMode
from gui.calculator_controller import CalculatorController
from gui.ui import Ui_ScientificCalculatorWindow
from main import CalculatorWindow, RichExpressionEdit


class TestCalculatorController(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self) -> None:
        self.window = QMainWindow()
        self.ui = Ui_ScientificCalculatorWindow()
        self.ui.setupUi(self.window)
        old_expression_input = self.ui.expressionInput
        self.ui.expressionInput = RichExpressionEdit(self.ui.displayFrame)
        self.ui.expressionInput.setObjectName(old_expression_input.objectName())
        self.ui.expressionInput.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.ui.displayVerticalLayout.replaceWidget(
            old_expression_input, self.ui.expressionInput
        )
        old_expression_input.deleteLater()
        self.controller = CalculatorController(self.ui)
        self.controller.init_ui()

    @staticmethod
    def _format_at(widget: RichExpressionEdit, position: int) -> int:
        block = widget.document().begin()
        iterator = block.begin()
        while not iterator.atEnd():
            fragment = iterator.fragment()
            if (
                fragment.position()
                <= position
                < fragment.position() + len(fragment.text())
            ):
                return fragment.charFormat().verticalAlignment()
            iterator += 1
        raise AssertionError(f"No character format at position {position}")

    @classmethod
    def _window_format_at(cls, window: CalculatorWindow, position: int) -> int:
        return cls._format_at(window.ui.expressionInput, position)

    def test_keypad_input_updates_expression_and_cursor(self) -> None:
        self.controller.on_token_button_clicked("1", 0)
        self.controller.on_token_button_clicked("+", 1)
        self.controller.on_token_button_clicked("2", 3)

        self.assertEqual(self.controller._parser.token_list, ["1", "+", "2"])
        self.assertEqual(self.ui.expressionInput.text(), "1 + 2")
        self.assertEqual(self.ui.expressionInput.cursorPosition(), 5)

    def test_multiple_insertions_at_cursor_preserve_the_insertion_point(self) -> None:
        for token in ("1", "2", "3", "4"):
            self.controller.on_token_button_clicked(token)

        self.controller.on_token_button_clicked("9", 2)
        self.controller.on_token_button_clicked(
            "8", self.ui.expressionInput.cursorPosition()
        )

        self.assertEqual(self.ui.expressionInput.text(), "129834")
        self.assertEqual(self.ui.expressionInput.cursorPosition(), 4)

    def test_evaluate_displays_answer_and_supports_chaining(self) -> None:
        for token in ("6", "/", "2"):
            self.controller.on_token_button_clicked(token)

        self.assertEqual(self.ui.expressionInput.text(), "6 ÷ 2")
        self.controller.on_calculate_clicked()

        self.assertEqual(self.ui.resultLabel.text(), "3")
        self.assertEqual(self.controller._parser.token_list, ["6", "/", "2"])

        self.controller.on_token_button_clicked("+")
        self.controller.on_token_button_clicked("4")
        self.controller.on_calculate_clicked()

        self.assertEqual(self.ui.resultLabel.text(), "7")
        self.assertEqual(self.controller._parser.token_list, ["6", "/", "2", "+", "4"])

    def test_caret_stays_visible_when_expression_field_is_not_focused(self) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        window.ui.digit1Button.click()
        self.app.processEvents()

        self.assertEqual(window.ui.expressionInput.cursorPosition(), 1)

        line_edit = window.ui.expressionInput
        line_edit.clearFocus()
        self.assertFalse(line_edit.hasFocus())
        self.assertTrue(line_edit._caret.isVisible())
        self.assertEqual(line_edit._caret.geometry().x(), line_edit.cursorRect().left())
        self.assertEqual(line_edit._caret.width(), 2)
        window.close()

    def test_expression_and_result_are_left_aligned(self) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        self.assertEqual(
            window.ui.expressionInput.alignment()
            & Qt.AlignmentFlag.AlignHorizontal_Mask,
            Qt.AlignmentFlag.AlignLeft,
        )
        self.assertEqual(
            window.ui.resultLabel.alignment() & Qt.AlignmentFlag.AlignHorizontal_Mask,
            Qt.AlignmentFlag.AlignLeft,
        )
        window.close()

    def test_long_error_message_wraps_in_available_result_width(self) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        label = window.ui.resultLabel
        label.setFixedWidth(150)
        label.setText("This error message wraps onto another line")
        self.app.processEvents()

        self.assertTrue(label.wordWrap())
        self.assertGreater(label.height(), label.fontMetrics().height())
        window.close()

    def test_caret_position_matches_the_left_aligned_text_boundary(self) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        line_edit = window.ui.expressionInput
        line_edit.setText("12 + 34")
        caret_positions = []
        for position in range(len(line_edit.text()) + 1):
            line_edit.setCursorPosition(position)
            caret_positions.append(line_edit.cursorRect().left())
        self.assertEqual(caret_positions, sorted(caret_positions))
        self.assertLess(caret_positions[0], caret_positions[-1])
        window.close()

    def test_new_number_after_answer_appends_to_the_previous_term(self) -> None:
        self.controller.on_token_button_clicked("2")
        self.controller.on_calculate_clicked()
        self.controller.on_token_button_clicked("5")

        self.assertEqual(self.ui.expressionInput.text(), "25")
        self.assertEqual(self.controller._parser.token_list, ["25"])

    def test_angle_mode_change_recalculates_the_preserved_expression(self) -> None:
        for token in ("sin(", "9", "0", ")"):
            self.controller.on_token_button_clicked(token)

        self.controller.on_calculate_clicked()
        self.assertEqual(self.ui.resultLabel.text(), "1")
        self.controller.on_angle_mode_toggled(AngleMode.RADIAN)
        self.controller.on_calculate_clicked()

        self.assertEqual(self.ui.resultLabel.text(), format(math.sin(90), ".12g"))
        self.assertEqual(self.controller._parser.token_list, ["sin(", "90", ")"])

    def test_radian_sine_of_pi_is_normalized_to_zero(self) -> None:
        self.controller.on_angle_mode_toggled(AngleMode.RADIAN)
        for token in ("sin(", "π", ")"):
            self.controller.on_token_button_clicked(token)

        self.controller.on_calculate_clicked()

        self.assertEqual(self.ui.resultLabel.text(), "0")

    def test_power_shortcuts_use_the_previous_operand_and_render_superscripts(
        self,
    ) -> None:
        for token in ("5", "x²("):
            self.controller.on_token_button_clicked(token)

        self.assertEqual(self.ui.expressionInput.text(), "52")
        self.assertEqual(
            self._format_at(
                self.ui.expressionInput,
                1,
            ),
            QTextCharFormat.VerticalAlignment.AlignSuperScript,
        )
        self.controller.on_calculate_clicked()
        self.assertEqual(self.ui.resultLabel.text(), "25")

        self.controller.on_clear_clicked()
        for token in ("2", "x³("):
            self.controller.on_token_button_clicked(token)

        self.assertEqual(self.ui.expressionInput.text(), "23")
        self.controller.on_calculate_clicked()
        self.assertEqual(self.ui.resultLabel.text(), "8")

    def test_exponential_button_starts_an_e_power_and_accepts_exponent_input(
        self,
    ) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        window.ui.exponentialButton.click()
        self.assertEqual(window.ui.expressionInput.text(), "e^")
        self.assertEqual(window.ui.expressionInput.cursorPosition(), 2)

        window.ui.digit2Button.click()
        window.ui.equalsButton.click()

        self.assertEqual(window.ui.expressionInput.text(), "e2")
        self.assertEqual(
            self._window_format_at(window, 1),
            QTextCharFormat.VerticalAlignment.AlignSuperScript,
        )
        self.assertEqual(window.ui.resultLabel.text(), format(math.e**2, ".12g"))
        window.close()

    def test_square_root_button_opens_a_root_without_placeholder_x(self) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        self.assertEqual(window.ui.squareRootButton.text(), "√")
        window.ui.squareRootButton.click()
        window.ui.digit9Button.click()
        window.ui.closeParenthesisButton.click()
        window.ui.equalsButton.click()

        self.assertEqual(window.ui.expressionInput.text(), "√( 9 )")
        self.assertEqual(window.ui.resultLabel.text(), "3")
        window.close()

    def test_reciprocal_button_builds_a_ratio_for_new_denominator(self) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        window.ui.reciprocalButton.click()
        window.ui.digit4Button.click()
        window.ui.closeParenthesisButton.click()
        window.ui.equalsButton.click()

        self.assertEqual(window.ui.expressionInput.text(), "1 ÷ ( 4 )")
        self.assertEqual(window.ui.resultLabel.text(), "0.25")
        window.close()

    def test_reciprocal_button_wraps_the_current_operand_as_a_ratio(self) -> None:
        self.controller.on_token_button_clicked("4")
        self.controller.on_token_button_clicked("1/x(")
        self.controller.on_calculate_clicked()

        self.assertEqual(self.ui.expressionInput.text(), "1 ÷ ( 4 )")
        self.assertEqual(self.ui.resultLabel.text(), "0.25")

        self.controller.on_clear_clicked()
        self.controller.on_token_button_clicked("2")
        self.controller.on_token_button_clicked("^")

        self.assertEqual(self.ui.expressionInput.text(), "2^")
        self.controller.on_token_button_clicked("3")

        self.assertEqual(self.ui.expressionInput.text(), "23")
        self.controller.on_calculate_clicked()
        self.assertEqual(self.ui.resultLabel.text(), "8")

    def test_sign_toggle_negates_a_parenthesized_operand_as_a_whole(self) -> None:
        for token in ("1", "+", "(", "2", "+", "3", ")"):
            self.controller.on_token_button_clicked(token)

        self.controller.on_toggle_sign_clicked(len(self.ui.expressionInput.text()))

        self.assertEqual(
            self.controller._parser.token_list, ["1", "+", "-", "(", "2", "+", "3", ")"]
        )
        self.controller.on_calculate_clicked()
        self.assertEqual(self.ui.resultLabel.text(), "-4")

    def test_sign_toggle_at_empty_expression_keeps_cursor_after_unary_minus(
        self,
    ) -> None:
        self.controller.on_toggle_sign_clicked(self.ui.expressionInput.cursorPosition())
        self.controller.on_token_button_clicked(
            "5", self.ui.expressionInput.cursorPosition()
        )
        self.controller.on_token_button_clicked(
            "x²(", self.ui.expressionInput.cursorPosition()
        )
        self.controller.on_calculate_clicked()

        self.assertEqual(self.ui.resultLabel.text(), "25")
        self.assertEqual(self.ui.expressionInput.text(), "( -5 )2")

    def test_sign_toggle_can_remove_a_sign_from_the_current_number(self) -> None:
        self.controller.on_toggle_sign_clicked(self.ui.expressionInput.cursorPosition())
        self.controller.on_token_button_clicked(
            "5", self.ui.expressionInput.cursorPosition()
        )
        self.controller.on_toggle_sign_clicked(self.ui.expressionInput.cursorPosition())

        self.assertEqual(self.controller._parser.token_list, ["5"])
        self.assertEqual(self.ui.expressionInput.text(), "5")

    def test_invalid_expression_is_shown_in_red_result_without_replacing_input(
        self,
    ) -> None:
        self.controller.on_token_button_clicked("2")
        self.controller.on_token_button_clicked("+")
        expression = self.ui.expressionInput.text()

        self.controller.on_calculate_clicked()

        self.assertEqual(self.ui.expressionInput.text(), expression)
        self.assertEqual(self.ui.resultLabel.text(), "Invalid expression syntax.")
        self.assertTrue(self.ui.resultLabel.property("error"))

        self.controller.on_token_button_clicked("3")
        self.assertEqual(self.ui.resultLabel.text(), "0")
        self.assertFalse(self.ui.resultLabel.property("error"))

    def test_arithmetic_error_is_shown_in_result_output(self) -> None:
        for token in ("1", "/", "0"):
            self.controller.on_token_button_clicked(token)

        self.controller.on_calculate_clicked()

        self.assertEqual(self.ui.resultLabel.text(), "Cannot divide by zero.")
        self.assertTrue(self.ui.resultLabel.property("error"))

    def test_division_by_sine_of_pi_shows_error_in_radian_mode(self) -> None:
        self.controller.on_angle_mode_toggled(AngleMode.RADIAN)
        for token in (
            "(",
            "5",
            "(",
            "7",
            ")",
            "-",
            "3",
            "sin(",
            "π",
            ")",
            ")",
            "/",
            "sin(",
            "π",
            ")",
        ):
            self.controller.on_token_button_clicked(token)

        self.controller.on_calculate_clicked()

        self.assertEqual(self.ui.resultLabel.text(), "Cannot divide by zero.")
        self.assertTrue(self.ui.resultLabel.property("error"))

    def test_empty_expression_shows_validation_message(self) -> None:
        self.controller.on_calculate_clicked()

        self.assertEqual(self.ui.resultLabel.text(), "Enter an expression.")
        self.assertTrue(self.ui.resultLabel.property("error"))

    def test_clear_and_delete_update_the_backend_and_display(self) -> None:
        for token in ("1", "2", "+", "3"):
            self.controller.on_token_button_clicked(token)
        self.controller.on_delete_clicked()

        self.assertEqual(self.ui.expressionInput.text(), "12 +")

        self.controller.on_clear_clicked()

        self.assertEqual(self.controller._parser.token_list, [])
        self.assertEqual(self.ui.expressionInput.text(), "")
        self.assertEqual(self.ui.resultLabel.text(), "0")

    def test_deleting_function_name_removes_its_argument_and_closing_parenthesis(
        self,
    ) -> None:
        for token in ("7", "tan(", "77", ")"):
            self.controller.on_token_button_clicked(token)

        self.controller.on_delete_clicked(cursor_position=4)

        self.assertEqual(self.controller._parser.token_list, ["7"])
        self.assertEqual(self.ui.expressionInput.text(), "7")

    def test_cursor_navigation_controls_and_physical_arrow_keys(self) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()
        for token in ("1", "2", "3"):
            window.controller.on_token_button_clicked(token)

        line_edit = window.ui.expressionInput
        line_edit.setFocus()
        line_edit.setCursorPosition(2)
        window.cursorLeftButton.click()
        self.assertEqual(line_edit.cursorPosition(), 1)
        window.cursorRightButton.click()
        self.assertEqual(line_edit.cursorPosition(), 2)

        QTest.keyClick(line_edit, Qt.Key.Key_Left)
        self.assertEqual(line_edit.cursorPosition(), 1)

    def test_keypad_fits_inside_window_at_minimum_size(self) -> None:
        window = CalculatorWindow()
        window.resize(900, 724)
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        scroll_area = window.ui_refinements.workspace_scroll
        calculator_page = window.ui_refinements.page_stack.currentWidget()
        last_button = window.ui.addButton
        button_bottom = last_button.mapTo(
            calculator_page, QPoint(0, last_button.height())
        ).y()

        self.assertEqual(window.height(), 740)
        self.assertLessEqual(calculator_page.height(), scroll_area.viewport().height())
        self.assertLessEqual(button_bottom, calculator_page.height())
        window.close()

    def test_backspace_keeps_cursor_inside_function_after_clearing_argument(
        self,
    ) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        for token in ("sin(", "4", "5", ")"):
            window.controller.on_token_button_clicked(token)

        line_edit = window.ui.expressionInput
        QTest.keyClick(line_edit, Qt.Key.Key_Return)
        QTest.keyClick(line_edit, Qt.Key.Key_Left)
        QTest.keyClick(line_edit, Qt.Key.Key_Backspace)
        QTest.keyClick(line_edit, Qt.Key.Key_Backspace)
        self.app.processEvents()

        self.assertEqual(line_edit.text(), "sin( )")
        self.assertEqual(line_edit.cursorPosition(), line_edit.text().index(")"))

        QTest.keyClick(line_edit, Qt.Key.Key_7)
        self.app.processEvents()

        self.assertEqual(line_edit.text(), "sin( 7 )")
        self.assertEqual(window.controller._parser.token_list, ["sin(", "7", ")"])
        window.close()

    def test_up_and_down_move_into_and_out_of_superscript(self) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        for token in ("5", "^", "2"):
            window.controller.on_token_button_clicked(token)
        line_edit = window.ui.expressionInput
        line_edit.setCursorPosition(1)

        QTest.keyClick(line_edit, Qt.Key.Key_Up)
        self.assertEqual(line_edit.cursorPosition(), 2)
        self.assertEqual(
            self._window_format_at(window, 1),
            QTextCharFormat.VerticalAlignment.AlignSuperScript,
        )

        QTest.keyClick(line_edit, Qt.Key.Key_Down)
        self.assertEqual(line_edit.cursorPosition(), 1)
        window.close()

    def test_up_and_down_navigate_nested_superscript_levels(self) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        for token in ("5", "^", "(", "2", "^", "3", ")"):
            window.controller.on_token_button_clicked(token)

        line_edit = window.ui.expressionInput
        line_edit.setCursorPosition(1)
        QTest.keyClick(line_edit, Qt.Key.Key_Up)
        self.assertEqual(line_edit.cursorPosition(), 2)

        QTest.keyClick(line_edit, Qt.Key.Key_Up)
        self.assertEqual(line_edit.cursorPosition(), 4)
        self.assertEqual(
            self._window_format_at(window, 3),
            QTextCharFormat.VerticalAlignment.AlignSuperScript,
        )

        QTest.keyClick(line_edit, Qt.Key.Key_Down)
        self.assertEqual(line_edit.cursorPosition(), 2)
        QTest.keyClick(line_edit, Qt.Key.Key_Down)
        self.assertEqual(line_edit.cursorPosition(), 1)
        window.close()

    def test_enter_key_validates_and_calculates_expression(self) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        for token in ("2", "+", "3"):
            window.controller.on_token_button_clicked(token)

        QTest.keyClick(window.ui.expressionInput, Qt.Key.Key_Return)

        self.assertEqual(window.ui.resultLabel.text(), "5")

        window.controller.on_clear_clicked()
        QTest.keyClick(window.ui.expressionInput, Qt.Key.Key_Enter)

        self.assertEqual(window.ui.resultLabel.text(), "Enter an expression.")
        self.assertTrue(window.ui.resultLabel.property("error"))
        window.close()

    def test_keyboard_input_works_when_expression_is_not_focused(self) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        target = window.ui.equalsButton
        QTest.keyClick(target, Qt.Key.Key_2)
        QTest.keyClick(target, Qt.Key.Key_8, Qt.KeyboardModifier.ShiftModifier)
        QTest.keyClick(target, Qt.Key.Key_3)
        QTest.keyClick(target, Qt.Key.Key_6, Qt.KeyboardModifier.ShiftModifier)
        QTest.keyClick(target, Qt.Key.Key_2)

        self.assertEqual(
            window.controller._parser.token_list, ["2", "*", "3", "^", "2"]
        )
        self.assertIs(self.app.focusWidget(), window.ui.expressionInput)

        QTest.keyClick(target, Qt.Key.Key_Space)

        self.assertEqual(window.ui.resultLabel.text(), "18")
        window.close()

    def test_keyboard_arrows_move_the_expression_cursor_from_other_controls(
        self,
    ) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        for token in ("1", "2", "3"):
            window.controller.on_token_button_clicked(token)
        window.ui.expressionInput.setCursorPosition(1)

        QTest.keyClick(window.ui.equalsButton, Qt.Key.Key_Right)

        self.assertEqual(window.ui.expressionInput.cursorPosition(), 2)
        self.assertIs(self.app.focusWidget(), window.ui.expressionInput)
        window.close()

    def test_shifted_operator_characters_are_inserted(self) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        target = window.ui.equalsButton
        QTest.keyClick(target, Qt.Key.Key_1)
        QTest.keyClick(target, Qt.Key.Key_2)
        for key, text in ((Qt.Key.Key_8, "*"), (Qt.Key.Key_6, "^")):
            event = QKeyEvent(
                QEvent.Type.KeyPress,
                key,
                Qt.KeyboardModifier.ShiftModifier,
                text,
            )
            self.app.sendEvent(target, event)

        self.assertEqual(window.controller._parser.token_list, ["12", "*", "^"])
        window.close()

    def test_shifted_parentheses_wrap_a_superscript_exponent_group(self) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        target = window.ui.equalsButton
        sequence = [
            (Qt.Key.Key_5, Qt.KeyboardModifier.NoModifier, "5"),
            (Qt.Key.Key_6, Qt.KeyboardModifier.ShiftModifier, "^"),
            (Qt.Key.Key_9, Qt.KeyboardModifier.ShiftModifier, "("),
            (Qt.Key.Key_5, Qt.KeyboardModifier.NoModifier, "5"),
            (Qt.Key.Key_8, Qt.KeyboardModifier.ShiftModifier, "*"),
            (Qt.Key.Key_2, Qt.KeyboardModifier.NoModifier, "2"),
            (Qt.Key.Key_0, Qt.KeyboardModifier.ShiftModifier, ")"),
        ]
        for key, modifiers, text in sequence:
            event = QKeyEvent(QEvent.Type.KeyPress, key, modifiers, text)
            self.app.sendEvent(target, event)

        self.assertEqual(
            window.controller._parser.token_list,
            ["5", "^", "(", "5", "*", "2", ")"],
        )
        self.assertEqual(
            window.ui.expressionInput.text(), "5(5\N{MULTIPLICATION SIGN}2)"
        )
        for position in range(1, len(window.ui.expressionInput.text())):
            self.assertEqual(
                self._window_format_at(window, position),
                QTextCharFormat.VerticalAlignment.AlignSuperScript,
            )
        window._calculate()
        self.assertEqual(window.ui.resultLabel.text(), "9765625")
        window.close()

    def test_caret_mapping_tracks_each_character_in_parenthesized_exponent(
        self,
    ) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()
        for token in ("5", "^", "(", "5", "*", "2", ")"):
            window.controller.on_token_button_clicked(token)

        rendered, _, display_to_raw, script_ranges = (
            window.controller._expression_rendering()
        )
        self.assertEqual(rendered, "5(5\N{MULTIPLICATION SIGN}2)")
        self.assertEqual(script_ranges, [(1, 6, 1)])
        self.assertEqual(len(display_to_raw), len(rendered) + 1)

        line_edit = window.ui.expressionInput
        for position in range(len(rendered) + 1):
            line_edit.setCursorPosition(position)
            self.assertEqual(
                window.controller._display_to_raw_position(position),
                display_to_raw[position],
            )
            self.assertGreater(line_edit.cursorRect().height(), 0)
        window.close()

    def test_inserting_at_a_superscript_character_boundary_stays_in_place(self) -> None:
        for token in ("5", "^", "(", "5", "*", "2", ")"):
            self.controller.on_token_button_clicked(token)

        rendered, _, _, _ = self.controller._expression_rendering()
        cursor_position = rendered.index("2")
        self.ui.expressionInput.setCursorPosition(cursor_position)
        self.controller.on_token_button_clicked(
            "3", self.ui.expressionInput.cursorPosition()
        )

        self.assertEqual(
            self.controller._parser.token_list, ["5", "^", "(", "5", "*", "32", ")"]
        )
        self.assertEqual(
            self.ui.expressionInput.text(), "5(5\N{MULTIPLICATION SIGN}32)"
        )
        self.assertEqual(self.ui.expressionInput.cursorPosition(), cursor_position + 1)

    def test_backspace_and_select_all_delete_clear_the_expression(self) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        target = window.ui.equalsButton
        for key in (Qt.Key.Key_1, Qt.Key.Key_2, Qt.Key.Key_3):
            QTest.keyClick(target, key)
        QTest.keyClick(target, Qt.Key.Key_Backspace)
        self.assertEqual(window.controller._parser.token_list, ["12"])

        QTest.keyClick(target, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
        QTest.keyClick(target, Qt.Key.Key_Delete)
        self.assertEqual(window.controller._parser.token_list, [])
        self.assertEqual(window.ui.expressionInput.text(), "")
        window.close()

    def test_arrow_navigation_skips_formatting_spaces(self) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        for token in ("1", "+", "2"):
            window.controller.on_token_button_clicked(token)
        line_edit = window.ui.expressionInput
        line_edit.setCursorPosition(5)

        window._move_cursor(-1)
        self.assertEqual(line_edit.cursorPosition(), 4)
        window._move_cursor(-1)
        self.assertEqual(line_edit.cursorPosition(), 2)
        window._move_cursor(1)
        self.assertEqual(line_edit.cursorPosition(), 4)
        window.close()

    def test_qt_rich_text_format_marks_exponent_as_superscript(self) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        for token in ("5", "^", "2"):
            window.controller.on_token_button_clicked(token)
        line_edit = window.ui.expressionInput
        self.assertEqual(line_edit.toPlainText(), "52")
        self.assertEqual(
            self._window_format_at(window, 0),
            QTextCharFormat.VerticalAlignment.AlignNormal,
        )
        self.assertEqual(
            self._window_format_at(window, 1),
            QTextCharFormat.VerticalAlignment.AlignSuperScript,
        )
        window.close()

    def test_superscript_is_visibly_above_base_and_has_a_visible_caret(self) -> None:
        window = CalculatorWindow()
        window.show()
        window.ui_refinements.show_page("calculator")
        self.app.processEvents()

        for token in ("5", "^", "(", "5", "*", "2", ")"):
            window.controller.on_token_button_clicked(token)
        edit = window.ui.expressionInput
        edit.setCursorPosition(len(edit.toPlainText()))
        edit.clearFocus()
        self.app.processEvents()

        image = QImage(edit.size(), QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        edit.render(painter)
        painter.end()

        def glyph_bounds(position: int) -> tuple[int, int]:
            start_cursor = edit.textCursor()
            start_cursor.setPosition(position)
            end_cursor = edit.textCursor()
            end_cursor.setPosition(position + 1)
            x_start = edit.cursorRect(start_cursor).left()
            x_end = edit.cursorRect(end_cursor).left()
            ys = [
                y
                for x in range(x_start, max(x_start + 1, x_end))
                for y in range(image.height())
                if (
                    image.pixelColor(x, y).red() > 150
                    and image.pixelColor(x, y).green() > 150
                    and image.pixelColor(x, y).blue() > 150
                )
            ]
            self.assertTrue(ys, f"No rendered glyph found at position {position}")
            return min(ys), max(ys)

        base_top, base_bottom = glyph_bounds(0)
        exponent_top, exponent_bottom = glyph_bounds(2)
        self.assertGreater(exponent_bottom - exponent_top, 14)
        self.assertLess(exponent_top, base_top)
        self.assertLess(exponent_bottom, base_bottom)
        self.assertTrue(edit._caret.isVisible())
        self.assertFalse(edit.hasFocus())
        window.close()


if __name__ == "__main__":
    unittest.main()
