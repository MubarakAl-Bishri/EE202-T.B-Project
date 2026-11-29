"""Solve a pair of linear equations in two unknowns."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class LinearEquation:
    """Represent an equation in the form ``a*x + b*y = c``."""

    a: float
    b: float
    c: float

    def __post_init__(self) -> None:
        if not all(math.isfinite(value) for value in (self.a, self.b, self.c)):
            raise ValueError("Equation coefficients must be finite numbers.")


class SystemSolver:
    """Solve two ``LinearEquation`` instances using Cramer's rule."""

    def __init__(
        self,
        eq1: LinearEquation,
        eq2: LinearEquation,
        tolerance: float = 1e-12,
    ) -> None:
        if not math.isfinite(tolerance) or tolerance <= 0:
            raise ValueError("Tolerance must be a positive finite number.")

        self.eq1 = eq1
        self.eq2 = eq2
        self.tolerance = tolerance

    def solve(self) -> tuple[float, float]:
        """Return the unique ``(x, y)`` solution or raise ``ValueError``."""
        first_product = self.eq1.a * self.eq2.b
        second_product = self.eq2.a * self.eq1.b
        determinant = first_product - second_product

        if not math.isfinite(determinant):
            raise ValueError("Equation coefficients are too large to solve reliably.")

        scale = max(abs(first_product), abs(second_product))
        if scale == 0 or abs(determinant) <= self.tolerance * scale:
            raise ValueError("No unique solution (the lines are parallel or the same).")

        x = (self.eq1.c * self.eq2.b - self.eq2.c * self.eq1.b) / determinant
        y = (self.eq1.a * self.eq2.c - self.eq2.a * self.eq1.c) / determinant
        if not math.isfinite(x) or not math.isfinite(y):
            raise ValueError("The solution is outside the supported numeric range.")

        return x, y
