"""Solve a system of two linear equations in two unknowns (x and y).

a1*x + b1*y = c1
a2*x + b2*y = c2
"""

import math


class LinearEquation:
    """One equation of the form a*x + b*y = c."""

    def __init__(self, a, b, c):
        self.a = a  # coefficient of x
        self.b = b  # coefficient of y
        self.c = c  # constant on the right side

    def get_coefficients(self):
        """Return [a, b, c]."""
        return [self.a, self.b, self.c]

    def to_string(self):
        """Return the equation as text, e.g. '2x + 3y = 12'."""
        if self.b < 0:
            return f"{self.a}x - {abs(self.b)}y = {self.c}"
        return f"{self.a}x + {self.b}y = {self.c}"


class SystemSolver:
    """Holds two LinearEquation objects and solves them with Cramer's rule."""

    def __init__(self, tolerance=1e-9):
        self.eq1 = None  # first equation (set later)
        self.eq2 = None  # second equation (set later)
        # Numbers smaller than this count as zero, because computers store
        # decimals slightly wrong (0.1 + 0.2 gives 0.30000000000000004).
        self.tolerance = tolerance

    def set_coefficients(self, inputs):
        """Read six text values in the order a1, b1, c1, a2, b2, c2."""
        if len(inputs) != 6:
            raise ValueError("Enter all six values: a1, b1, c1, a2, b2, c2.")

        # Convert each text value to a number (this also checks it is valid).
        a1 = self.parse_value(inputs[0])
        b1 = self.parse_value(inputs[1])
        c1 = self.parse_value(inputs[2])
        a2 = self.parse_value(inputs[3])
        b2 = self.parse_value(inputs[4])
        c2 = self.parse_value(inputs[5])

        self.eq1 = LinearEquation(a1, b1, c1)
        self.eq2 = LinearEquation(a2, b2, c2)

    def parse_value(self, text):
        """Convert one text value to a float, or raise ValueError."""
        if text.strip() == "":
            raise ValueError("Empty input: please fill in every field.")

        try:
            value = float(text)
        except ValueError:
            value = None  # float() failed, e.g. the text was "abc"

        # Reject "abc", and also "nan" and "inf" (float() accepts those).
        if value is None or math.isnan(value) or math.isinf(value):
            raise ValueError(f"Invalid number: '{text}' is not numeric.")

        return value

    def determinant(self):
        """Main determinant: D = a1*b2 - a2*b1."""
        if self.eq1 is None or self.eq2 is None:
            raise ValueError("Enter the coefficients before solving.")
        return self.eq1.a * self.eq2.b - self.eq2.a * self.eq1.b

    def determinant_x(self):
        """Dx: replace the x column with the constants -> c1*b2 - c2*b1."""
        return self.eq1.c * self.eq2.b - self.eq2.c * self.eq1.b

    def determinant_y(self):
        """Dy: replace the y column with the constants -> a1*c2 - a2*c1."""
        return self.eq1.a * self.eq2.c - self.eq2.a * self.eq1.c

    def has_unique_solution(self):
        """A unique solution exists only when D is not zero."""
        return abs(self.determinant()) > self.tolerance

    def solve(self):
        """Return (x, y). Raises ValueError if there is no unique solution."""
        system_type = self.get_system_type()
        if system_type == "infinite":
            raise ValueError("No unique solution: infinitely many solutions.")
        if system_type == "none":
            raise ValueError("No unique solution: the system has no solution.")

        x = self.determinant_x() / self.determinant()
        y = self.determinant_y() / self.determinant()

        # Python can produce -0.0; show it as a normal 0.0 instead.
        if x == 0:
            x = 0.0
        if y == 0:
            y = 0.0

        return x, y

    def get_system_type(self):
        """Return 'unique', 'infinite' or 'none'."""
        if self.has_unique_solution():
            return "unique"

        a1, b1, c1 = self.eq1.get_coefficients()
        a2, b2, c2 = self.eq2.get_coefficients()
        tol = self.tolerance

        # An equation like 0x + 0y = 5 can never be true.
        if abs(a1) <= tol and abs(b1) <= tol and abs(c1) > tol:
            return "none"
        if abs(a2) <= tol and abs(b2) <= tol and abs(c2) > tol:
            return "none"

        # D is 0. If Dx and Dy are also 0, both equations are the same line.
        if abs(self.determinant_x()) <= tol and abs(self.determinant_y()) <= tol:
            return "infinite"

        return "none"  # parallel lines that never meet
