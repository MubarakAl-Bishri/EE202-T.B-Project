"""Generate Matplotlib figures for predefined mathematical functions."""

import numpy as np
from matplotlib.figure import Figure

from core.predefined_function import PredefinedFunction


class GraphPlotter:
    """Plot a predefined or custom function on a finite interval."""

    NUM_POINTS = 500

    def __init__(self) -> None:
        self.figure = Figure(figsize=(8, 5), facecolor="#080f1c")
        self.axes = self.figure.add_subplot(111)

    @staticmethod
    def validate_interval(start: float | str, end: float | str) -> tuple[float, float]:
        """Convert interval bounds to finite numbers and require start < end."""
        try:
            start_value = float(start)
            end_value = float(end)
        except (TypeError, ValueError) as error:
            raise ValueError("Start and end must be numbers.") from error

        if not (np.isfinite(start_value) and np.isfinite(end_value)):
            raise ValueError("Start and end must be finite numbers.")
        if start_value >= end_value:
            raise ValueError("Start must be less than end.")

        return start_value, end_value

    def plot(
        self,
        function_name: str,
        start: float | str,
        end: float | str,
        *,
        custom_expression: str = "",
        line_style: str = "-",
        marker: str = "None",
        color: str = "#3b82f6",
    ) -> Figure:
        """Plot a predefined or custom function and return the shared figure."""
        start_value, end_value = self.validate_interval(start, end)
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
            x_values = np.linspace(start_value, end_value, self.NUM_POINTS)
            if custom_expression.strip():
                title = f"f(x) = {custom_expression}"
                y_values = PredefinedFunction.evaluate_custom(
                    custom_expression, x_values
                )
                y_values = np.broadcast_to(y_values, x_values.shape)
                y_values = np.where(np.isfinite(y_values), y_values, np.nan)
            else:
                function = PredefinedFunction(function_name)
                function.check_domain(start_value, end_value)
                title = f"{function.name}: {function.equation}"
                y_values = function.evaluate(x_values)

        if not np.all(np.isfinite(x_values)):
            raise ValueError("The selected interval produces values too large to plot.")
        if not np.any(np.isfinite(y_values)):
            if custom_expression.strip():
                raise ValueError("The function has no real values on this interval.")
            raise ValueError("The selected interval produces values too large to plot.")
        if not custom_expression.strip() and np.any(np.isinf(y_values)):
            raise ValueError("The selected interval produces values too large to plot.")

        self.axes.clear()
        self.figure.set_facecolor("#080f1c")
        self.axes.set_facecolor("#080e19")
        self.axes.plot(
            x_values,
            y_values,
            color=color,
            linewidth=2,
            linestyle=line_style,
            marker=marker,
        )
        self.axes.axhline(0, color="#718096", linewidth=0.8)
        self.axes.axvline(0, color="#718096", linewidth=0.8)
        self.axes.set_title(
            f"{title}   on [{start_value:g}, {end_value:g}]",
            color="#e6edf7",
        )
        self.axes.set_xlabel("x", color="#a5b4cc")
        self.axes.set_ylabel("f(x)", color="#a5b4cc")
        self.axes.tick_params(colors="#a5b4cc")
        self.axes.grid(True, color="#263449", alpha=0.8)
        for spine in self.axes.spines.values():
            spine.set_color("#30445f")
        self.axes.margins(x=0.02, y=0.15)
        interval_padding = end_value * 0.02 - start_value * 0.02
        axis_start = start_value - interval_padding
        axis_end = end_value + interval_padding
        if np.isfinite(axis_start) and np.isfinite(axis_end) and axis_start < axis_end:
            self.axes.set_xlim(axis_start, axis_end)
        else:
            self.axes.set_xlim(start_value, end_value)
        self.figure.tight_layout()
        return self.figure

    def save(self, path: str) -> None:
        """Save the current graph using Matplotlib's image export."""
        self.figure.savefig(path, facecolor=self.figure.get_facecolor())
