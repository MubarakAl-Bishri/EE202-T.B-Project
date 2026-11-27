"""Solve a system of two linear equations in two unknowns (x and y).

a1*x + b1*y = c1
a2*x + b2*y = c2
"""

import math


class LinearEquation:
    """One equation of the form a*x + b*y = c."""

    def __init__(self, a: float, b: float, c: float) -> None:
        self.a = a  # coefficient of x
        self.b = b  # coefficient of y
        self.c = c  # constant on the right side

    def get_coefficients(self) -> list[float]:
        """Return [a, b, c]."""
        return [self.a, self.b, self.c]

    def to_string(self) -> str:
        """Return the equation as text, e.g. '2x + 3y = 12'."""
        sign = "-" if self.b < 0 else "+"
        return f"{self.a:g}x {sign} {abs(self.b):g}y = {self.c:g}"


class SystemSolver:
    """Holds two LinearEquation objects and solves them with Cramer's rule."""

    def __init__(self, tolerance: float = 1e-9) -> None:
        self.eq1: LinearEquation | None = None
        self.eq2: LinearEquation | None = None
        # Numbers smaller than this are treated as zero (floats are not exact).
        self.tolerance = tolerance

    def set_coefficients(self, inputs: list[str]) -> None:
        """Read six text values in the order a1, b1, c1, a2, b2, c2.

        Raises ValueError if a value is missing, empty, or not a number.
        """
        if len(inputs) != 6:
            raise ValueError("Enter all six values: a1, b1, c1, a2, b2, c2.")

        # Turn every text box value into a float (this also validates it).
        a1, b1, c1, a2, b2, c2 = [self.parse_value(text) for text in inputs]

        self.eq1 = LinearEquation(a1, b1, c1)
        self.eq2 = LinearEquation(a2, b2, c2)

    def parse_value(self, text: str) -> float:
        """Convert one text box value to a float, or raise ValueError."""
        if text is None or str(text).strip() == "":
            raise ValueError("Empty input: please fill in every field.")

        try:
            value = float(str(text).strip())
        except ValueError:
            raise ValueError(f"Invalid number: '{text}' is not numeric.") from None

        # float() also accepts 'nan' and 'inf', which are not real numbers.
        if not math.isfinite(value):
            raise ValueError(f"Invalid number: '{text}' is not numeric.")

        return value

    def determinant(self) -> float:
        """Main determinant D = a1*b2 - a2*b1."""
        self._check_ready()
        return self.eq1.a * self.eq2.b - self.eq2.a * self.eq1.b

    def has_unique_solution(self) -> bool:
        """A unique solution exists only when D is not zero."""
        return abs(self.determinant()) > self.tolerance

    def solve(self) -> tuple[float, float]:
        """Return (x, y). Raises ValueError if there is no unique solution."""
        if not self.has_unique_solution():
            if self.get_system_type() == "infinite":
                raise ValueError(
                    "No unique solution: the equations are dependent "
                    "(infinitely many solutions)."
                )
            raise ValueError(
                "No unique solution: the equations are inconsistent (no solution)."
            )

        a1, b1, c1 = self.eq1.get_coefficients()
        a2, b2, c2 = self.eq2.get_coefficients()

        d = self.determinant()
        dx = c1 * b2 - c2 * b1  # replace the x column with the constants
        dy = a1 * c2 - a2 * c1  # replace the y column with the constants

        x = dx / d
        y = dy / d
        # "+ 0.0" turns -0.0 into 0.0 so the GUI never shows "-0".
        return x + 0.0, y + 0.0

    def get_system_type(self) -> str:
        """Return 'unique', 'infinite' (dependent) or 'none' (inconsistent)."""
        if self.has_unique_solution():
            return "unique"

        a1, b1, c1 = self.eq1.get_coefficients()
        a2, b2, c2 = self.eq2.get_coefficients()
        tol = self.tolerance

        # An equation like 0x + 0y = 5 can never be true.
        for a, b, c in ((a1, b1, c1), (a2, b2, c2)):
            if abs(a) <= tol and abs(b) <= tol and abs(c) > tol:
                return "none"

        # D = 0: if Dx and Dy are also 0 the lines are the same line.
        dx = c1 * b2 - c2 * b1
        dy = a1 * c2 - a2 * c1
        if abs(dx) <= tol and abs(dy) <= tol:
            return "infinite"
        return "none"  # parallel lines that never meet

    def _check_ready(self) -> None:
        """Make sure set_coefficients() was called first."""
        if self.eq1 is None or self.eq2 is None:
            raise ValueError("Enter the coefficients before solving.")
