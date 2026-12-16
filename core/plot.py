"""Generate Matplotlib figures for predefined mathematical functions."""

from collections.abc import Callable

import numpy as np
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

from core.error_handler import ErrorHandler
from core.predefined_function import PredefinedFunction


class GraphPlotter:
    """Plot and resample a predefined or custom function in the current view."""

    SAMPLES_PER_PIXEL = 3
    MIN_POINTS = 256
    MAX_POINTS = 50_000

    def __init__(self) -> None:
        self.figure = Figure(figsize=(8, 5), facecolor="#080f1c")
        self.axes = self.figure.add_subplot(111)
        self._evaluator: Callable[[np.ndarray], object] | None = None
        self._plot_title = ""
        self._line: Line2D | None = None
        self._xlim_callback_id: int | None = None
        self._default_xlim: tuple[float, float] | None = None
        self._default_ylim: tuple[float, float] | None = None

    @property
    def point_count(self) -> int:
        """Return a sample count matched to the current axes pixel width."""
        width = self.axes.bbox.width
        if width <= 0:
            width = self.figure.get_figwidth() * self.figure.dpi
        return min(
            self.MAX_POINTS,
            max(self.MIN_POINTS, int(width * self.SAMPLES_PER_PIXEL)),
        )

    @staticmethod
    def validate_interval(start: float | str, end: float | str) -> tuple[float, float]:
        """Convert interval bounds to finite numbers and require start < end."""
        return ErrorHandler.validate_interval(start, end)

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
        x_values = np.linspace(start_value, end_value, self.point_count)
        if custom_expression.strip():
            expression = custom_expression
            title = f"f(x) = {expression}"
        else:
            function = PredefinedFunction(function_name)
            function.check_domain(start_value, end_value)
            title = f"{function.name}: {function.equation}"
            expression = function.expression

        evaluator = ErrorHandler.compile_numpy(expression)
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
            y_values = ErrorHandler.evaluate_compiled(evaluator, x_values)
            if custom_expression.strip():
                y_values = np.broadcast_to(y_values, x_values.shape)
                y_values = np.where(np.isfinite(y_values), y_values, np.nan)

        if not np.all(np.isfinite(x_values)):
            raise ValueError("The selected interval produces values too large to plot.")
        if not np.any(np.isfinite(y_values)):
            if custom_expression.strip():
                raise ValueError("The function has no real values on this interval.")
            raise ValueError("The selected interval produces values too large to plot.")
        if not custom_expression.strip() and np.any(np.isinf(y_values)):
            raise ValueError("The selected interval produces values too large to plot.")

        x_extent = max(abs(start_value), abs(end_value))
        finite_y_values = y_values[np.isfinite(y_values)]
        y_extent = max(
            abs(float(np.min(finite_y_values))),
            abs(float(np.max(finite_y_values))),
        )
        if y_extent == 0:
            y_extent = 1.0
        else:
            padded_y_extent = y_extent * 1.1
            if np.isfinite(padded_y_extent):
                y_extent = padded_y_extent

        if self._xlim_callback_id is not None:
            self.axes.callbacks.disconnect(self._xlim_callback_id)
        self.axes.clear()
        self.figure.set_facecolor("#080f1c")
        self.axes.set_facecolor("#080e19")
        (self._line,) = self.axes.plot(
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
        self._evaluator = evaluator
        self._plot_title = title
        self._default_xlim = (-x_extent, x_extent)
        self._default_ylim = (-y_extent, y_extent)
        self._xlim_callback_id = self.axes.callbacks.connect(
            "xlim_changed", self._on_xlim_changed
        )
        self.resample_current_view(update_title=False)
        return self.figure

    def reset_view(self) -> None:
        """Restore the saved default scale with the origin at the view center."""
        if self._default_xlim is None or self._default_ylim is None:
            return
        self.axes.set_xlim(*self._default_xlim)
        self.axes.set_ylim(*self._default_ylim)

    def _on_xlim_changed(self, _axes: object) -> None:
        self.resample_current_view()

    def resample_current_view(self, *, update_title: bool = True) -> None:
        """Update line samples to cover the full visible x-range."""
        if self._line is None or self._evaluator is None:
            return

        start, end = self.axes.get_xlim()
        if not (np.isfinite(start) and np.isfinite(end)) or start == end:
            return

        x_values = np.linspace(start, end, self.point_count)
        try:
            with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
                y_values = ErrorHandler.evaluate_compiled(self._evaluator, x_values)
        except (ArithmeticError, TypeError, ValueError):
            y_values = np.full(x_values.shape, np.nan)
        else:
            y_values = np.broadcast_to(y_values, x_values.shape)
            y_values = np.where(np.isfinite(y_values), y_values, np.nan)
        self._line.set_data(x_values, y_values)
        if update_title:
            self.axes.set_title(
                f"{self._plot_title}   on [{start:g}, {end:g}]",
                color="#e6edf7",
            )

    def save(self, path: str) -> None:
        """Save the current graph using Matplotlib's image export."""
        self.figure.savefig(path, facecolor=self.figure.get_facecolor())
