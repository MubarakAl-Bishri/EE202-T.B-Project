"""The predefined functions supported by the graphing workspace."""

from collections.abc import Callable
from typing import ClassVar

import numpy as np


class PredefinedFunction:
    """Evaluate one supported function and enforce its plotting domain."""

    FUNCTIONS: ClassVar[dict[str, tuple[str, Callable[[np.ndarray], np.ndarray]]]] = {
        "Linear": ("f(x) = x", lambda x: x),
        "Quadratic": ("f(x) = x²", lambda x: x**2),
        "Cubic": ("f(x) = x³", lambda x: x**3),
        "Sine": ("f(x) = sin(x)", np.sin),
        "Cosine": ("f(x) = cos(x)", np.cos),
        "Exponential": ("f(x) = eˣ", np.exp),
        "Natural logarithm": ("f(x) = ln(x)", np.log),
    }

    EXP_MAX_X = 700

    def __init__(self, name: str) -> None:
        if name not in self.FUNCTIONS:
            raise ValueError(f"Unknown function: '{name}'.")

        self.name = name
        self.equation, self.formula = self.FUNCTIONS[name]

    def evaluate(self, x_values: np.ndarray) -> np.ndarray:
        """Return the y-values for a NumPy array of x-values."""
        return self.formula(x_values)

    def check_domain(self, start: float, end: float) -> None:
        """Raise ``ValueError`` if the interval is outside the function domain."""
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
        """Return the function names for the GUI selection list."""
        return list(cls.FUNCTIONS)

    def __str__(self) -> str:
        return f"{self.name}: {self.equation}"
