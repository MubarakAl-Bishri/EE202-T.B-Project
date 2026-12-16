import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from matplotlib.figure import Figure

from core.plot import GraphPlotter
from core.predefined_function import PredefinedFunction


class GraphPlotterTests(unittest.TestCase):
    def test_keeps_all_required_predefined_functions_and_graph_labels(self) -> None:
        expected = {
            "Linear",
            "Quadratic",
            "Cubic",
            "Sine",
            "Cosine",
            "Exponential",
            "Natural logarithm",
        }
        self.assertEqual(set(PredefinedFunction.available_functions()), expected)

        plotter = GraphPlotter()
        for name in expected:
            with self.subTest(function=name):
                start, end = (0.1, 2) if name == "Natural logarithm" else (-2, 2)
                plotter.plot(name, start, end)
                self.assertEqual(plotter.axes.get_xlabel(), "x")
                self.assertEqual(plotter.axes.get_ylabel(), "f(x)")
                self.assertTrue(
                    any(line.get_visible() for line in plotter.axes.get_xgridlines())
                )
                self.assertIn(f"[{start:g}, {end:g}]", plotter.axes.get_title())

    def test_saves_current_figure_as_an_image(self) -> None:
        plotter = GraphPlotter()
        plotter.plot("Sine", -2, 2)

        with tempfile.TemporaryDirectory() as directory:
            image_path = Path(directory) / "plot.png"
            plotter.save(str(image_path))
            self.assertTrue(image_path.is_file())
            self.assertGreater(image_path.stat().st_size, 0)

    def test_plots_a_safe_custom_function_with_selected_style(self) -> None:
        plotter = GraphPlotter()

        plotter.plot(
            "Sine",
            -2,
            2,
            custom_expression="x^2",
            line_style="--",
            marker="o",
            color="#ef4444",
        )

        line = plotter.axes.lines[0]
        x_values, y_values = line.get_data()
        np.testing.assert_allclose(y_values, x_values**2)
        self.assertEqual(line.get_linestyle(), "--")
        self.assertEqual(line.get_marker(), "o")
        self.assertEqual(line.get_color(), "#ef4444")
        self.assertIn("x^2", plotter.axes.get_title())

    def test_custom_function_masks_invalid_domain_and_rejects_python_code(self) -> None:
        plotter = GraphPlotter()
        plotter.plot("Sine", -2, 2, custom_expression="ln(x)")
        y_values = plotter.axes.lines[0].get_ydata()
        self.assertTrue(
            np.isnan(y_values[plotter.axes.lines[0].get_xdata() <= 0]).all()
        )
        self.assertTrue(np.any(np.isfinite(y_values)))

        with self.assertRaisesRegex(ValueError, "valid mathematical expression"):
            plotter.plot(
                "Sine", -2, 2, custom_expression="__import__('os').system('x')"
            )

        with self.assertRaisesRegex(ValueError, "no real values"):
            plotter.plot("Sine", 1, 2, custom_expression="sqrt(-x)")

    def test_custom_constant_function_is_broadcast_over_the_interval(self) -> None:
        plotter = GraphPlotter()

        plotter.plot("Sine", -1, 1, custom_expression="3")

        x_values, y_values = plotter.axes.lines[0].get_data()
        np.testing.assert_array_equal(y_values, np.full(len(x_values), 3.0))

    def test_custom_graph_uses_the_shared_math_function_names(self) -> None:
        plotter = GraphPlotter()
        plotter.plot("Sine", -2, 2, custom_expression="exp(x) + abs(x)")

        x_values, y_values = plotter.axes.lines[0].get_data()
        np.testing.assert_allclose(y_values, np.exp(x_values) + np.abs(x_values))

    def test_custom_graph_accepts_catalog_function_aliases(self) -> None:
        plotter = GraphPlotter()
        plotter.plot("Sine", 1, 2, custom_expression="e^x(x) + √x(x) + log10(x)")

        x_values, y_values = plotter.axes.lines[0].get_data()
        expected = np.exp(x_values) + np.sqrt(x_values) + np.log10(x_values)
        np.testing.assert_allclose(y_values, expected)

    def test_custom_graph_accepts_implicit_products_and_pi(self) -> None:
        plotter = GraphPlotter()
        plotter.plot("Sine", -1, 1, custom_expression="2pi + 3x")

        x_values, y_values = plotter.axes.lines[0].get_data()
        np.testing.assert_allclose(y_values, 2 * np.pi + 3 * x_values)

    def test_custom_graph_accepts_implicit_product_before_function_call(self) -> None:
        plotter = GraphPlotter()
        plotter.plot("Sine", -2, 2, custom_expression="sin(xcos(x))")

        x_values, y_values = plotter.axes.lines[0].get_data()
        np.testing.assert_allclose(y_values, np.sin(x_values * np.cos(x_values)))

    def test_plots_a_predefined_function_on_a_text_interval(self) -> None:
        plotter = GraphPlotter()

        figure = plotter.plot("Quadratic", "-2", "2")

        self.assertIsInstance(figure, Figure)
        x_values, y_values = plotter.axes.lines[0].get_data()
        self.assertGreater(len(x_values), 500)
        self.assertEqual(len(x_values), plotter.point_count)
        np.testing.assert_allclose(plotter.axes.get_xlim(), (-2.08, 2.08))
        self.assertEqual(plotter.axes.margins(), (0.02, 0.15))
        y_min, y_max = plotter.axes.get_ylim()
        self.assertLess(y_min, np.min(y_values))
        self.assertGreater(y_max, np.max(y_values))
        np.testing.assert_allclose(y_values, x_values**2)

    def test_view_changes_resample_the_entire_visible_interval(self) -> None:
        plotter = GraphPlotter()
        plotter.plot("Sine", -10, 10)

        plotter.axes.set_xlim(-0.25, 0.25)

        x_values, y_values = plotter.axes.lines[0].get_data()
        self.assertEqual(x_values[0], -0.25)
        self.assertEqual(x_values[-1], 0.25)
        self.assertEqual(len(x_values), plotter.point_count)
        np.testing.assert_allclose(y_values, np.sin(x_values))
        self.assertIn("[-0.25, 0.25]", plotter.axes.get_title())

    def test_resample_ignores_evaluation_errors_in_view_callbacks(self) -> None:
        plotter = GraphPlotter()
        plotter.plot("Sine", -10, 10)

        with patch(
            "core.plot.ErrorHandler.evaluate_compiled",
            side_effect=ValueError("unsupported view"),
        ):
            plotter.resample_current_view()

        _x_values, y_values = plotter.axes.lines[0].get_data()
        self.assertTrue(np.isnan(y_values).all())

    def test_reset_view_restores_default_scale_centered_on_origin(self) -> None:
        plotter = GraphPlotter()
        plotter.plot("Quadratic", 0, 10)
        plotter.axes.set_xlim(2, 8)
        plotter.axes.set_ylim(20, 80)

        plotter.reset_view()

        x_limits = plotter.axes.get_xlim()
        y_limits = plotter.axes.get_ylim()
        self.assertAlmostEqual(sum(x_limits), 0)
        self.assertAlmostEqual(sum(y_limits), 0)
        self.assertEqual(x_limits, (-10, 10))
        self.assertEqual(len(plotter.axes.lines[0].get_xdata()), plotter.point_count)

    def test_log_plot_keeps_only_positive_x_and_shows_negative_y_values(self) -> None:
        plotter = GraphPlotter()

        plotter.plot("Natural logarithm", -2, 2)

        x_values, y_values = plotter.axes.lines[0].get_data()
        np.testing.assert_allclose(plotter.axes.get_xlim(), (-2.08, 2.08))
        self.assertTrue(np.isnan(y_values[x_values <= 0]).all())
        self.assertTrue(np.any(y_values[(x_values > 0) & (x_values < 1)] < 0))

    def test_log_interval_without_positive_x_keeps_previous_plot(self) -> None:
        plotter = GraphPlotter()
        plotter.plot("Sine", -2, 2)
        previous_x_values = plotter.axes.lines[0].get_xdata().copy()

        with self.assertRaisesRegex(ValueError, "includes positive x values"):
            plotter.plot("Natural logarithm", -2, -1)

        np.testing.assert_array_equal(
            plotter.axes.lines[0].get_xdata(), previous_x_values
        )

    def test_requires_finite_increasing_bounds(self) -> None:
        for start, end in (("bad", 1), (float("inf"), 2), (3, 3), (4, 2)):
            with (
                self.subTest(start=start, end=end),
                self.assertRaises(ValueError),
            ):
                GraphPlotter.validate_interval(start, end)


if __name__ == "__main__":
    unittest.main()
