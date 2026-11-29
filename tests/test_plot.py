import unittest

import numpy as np
from matplotlib.figure import Figure

from core.plot import GraphPlotter


class GraphPlotterTests(unittest.TestCase):
    def test_plots_a_predefined_function_on_a_text_interval(self) -> None:
        plotter = GraphPlotter()

        figure = plotter.plot("Quadratic", "-2", "2")

        self.assertIsInstance(figure, Figure)
        x_values, y_values = plotter.axes.lines[0].get_data()
        self.assertEqual(len(x_values), GraphPlotter.NUM_POINTS)
        self.assertEqual(plotter.axes.get_xlim(), (-2.0, 2.0))
        np.testing.assert_allclose(y_values, x_values**2)

    def test_log_plot_keeps_only_positive_x_and_shows_negative_y_values(self) -> None:
        plotter = GraphPlotter()

        plotter.plot("Natural logarithm", -2, 2)

        x_values, y_values = plotter.axes.lines[0].get_data()
        self.assertEqual(plotter.axes.get_xlim(), (-2.0, 2.0))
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
