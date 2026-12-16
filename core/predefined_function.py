"""Predefined graph presets and safe custom-function evaluation."""

from typing import ClassVar

import numpy as np

from core.function_catalog import PREDEFINED_FUNCTIONS


class PredefinedFunction:
    """Evaluate a graph preset or a safe custom expression."""

    FUNCTIONS: ClassVar[dict[str, tuple[str, str]]] = PREDEFINED_FUNCTIONS
    EXP_MAX_X = 700

    def __init__(self, name: str) -> None:
        try:
            self.equation, self.expression = self.FUNCTIONS[name]
        except KeyError as error:
            raise ValueError(f"Unknown function: '{name}'.") from error
        self.name = name

    def evaluate(self, x_values: np.ndarray) -> np.ndarray:
        """Return the y-values for a NumPy array of x-values."""
        from core.error_handler import ErrorHandler

        return ErrorHandler.evaluate_numpy(self.expression, x_values)

    @classmethod
    def evaluate_custom(cls, expression: str, x_values: np.ndarray) -> np.ndarray:
        """Evaluate a safe custom expression over NumPy x-values."""
        from core.error_handler import ErrorHandler

        return ErrorHandler.evaluate_numpy(expression, x_values)

    def check_domain(self, start: float, end: float) -> None:
        """Raise ``ValueError`` if the interval is outside the preset's domain."""
        if self.name == "Natural logarithm" and end <= 0:
            raise ValueError(
                "ln(x) is only defined for x > 0. "
                "Choose an interval that includes positive x values."
            )

        if self.name == "Exponential" and end > self.EXP_MAX_X:
            raise ValueError(
                f"eˣ is too large to plot for x > {self.EXP_MAX_X}. "
                "Please choose a smaller end value."
            )

    @classmethod
    def available_functions(cls) -> list[str]:
        """Return the graph-preset labels for the GUI."""
        return list(cls.FUNCTIONS)

    def __str__(self) -> str:
        return f"{self.name}: {self.equation}"
