"""Solve linear coefficient pairs and symbolic equation systems."""

import math
from dataclasses import dataclass

import sympy

from core.error_handler import ErrorHandler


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
    """Solve legacy linear pairs and general symbolic equation systems."""

    MAX_SYMBOLIC_EQUATIONS = 20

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
        first_scale = max(abs(self.eq1.a), abs(self.eq1.b))
        second_scale = max(abs(self.eq2.a), abs(self.eq2.b))
        if first_scale == 0 or second_scale == 0:
            first_normalized = (
                self.eq1.a,
                self.eq1.b,
                self.eq1.c,
            )
            second_normalized = (
                self.eq2.a,
                self.eq2.b,
                self.eq2.c,
            )
        else:
            first_normalized = (
                self.eq1.a / first_scale,
                self.eq1.b / first_scale,
                self.eq1.c / first_scale,
            )
            second_normalized = (
                self.eq2.a / second_scale,
                self.eq2.b / second_scale,
                self.eq2.c / second_scale,
            )

        if not all(
            math.isfinite(value) for value in (*first_normalized, *second_normalized)
        ):
            raise ValueError("Equation coefficients are too large to solve reliably.")

        first_a, first_b, first_c = first_normalized
        second_a, second_b, second_c = second_normalized
        determinant = first_a * second_b - second_a * first_b

        if not math.isfinite(determinant):
            raise ValueError("Equation coefficients are too large to solve reliably.")

        if abs(determinant) <= self.tolerance:
            det_x = first_c * second_b - second_c * first_b
            det_y = first_a * second_c - second_a * first_c
            if not (math.isfinite(det_x) and math.isfinite(det_y)):
                raise ValueError(
                    "Equation coefficients are too large to solve reliably."
                )
            if abs(det_x) <= self.tolerance and abs(det_y) <= self.tolerance:
                raise ValueError(
                    "Infinitely many solutions (coincident/dependent lines)."
                )
            raise ValueError("No solution (parallel/inconsistent lines).")

        x = (first_c * second_b - second_c * first_b) / determinant
        y = (first_a * second_c - second_a * first_c) / determinant
        if not math.isfinite(x) or not math.isfinite(y):
            raise ValueError("The solution is outside the supported numeric range.")

        return x, y

    @staticmethod
    def solve_equations(equations: list[str]) -> list[dict[str, sympy.Expr]]:
        """Solve an equally sized system of symbolic equations and variables."""
        if not equations or any(not equation.strip() for equation in equations):
            raise ValueError("Enter every equation in the system.")
        if len(equations) > SystemSolver.MAX_SYMBOLIC_EQUATIONS:
            raise ValueError(
                "A system can contain at most "
                f"{SystemSolver.MAX_SYMBOLIC_EQUATIONS} equations."
            )

        expressions: list[sympy.Expr] = []
        variables: set[sympy.Symbol] = set()
        for equation in equations:
            if equation.count("=") != 1:
                raise ValueError("Write each equation using one equals sign.")

            left_text, right_text = equation.split("=", maxsplit=1)
            if not left_text.strip() or not right_text.strip():
                raise ValueError("Enter an expression on both sides of each equation.")

            left = ErrorHandler.parse_symbolic(left_text, allow_symbols=True)
            right = ErrorHandler.parse_symbolic(right_text, allow_symbols=True)
            expression = left - right
            expressions.append(expression)
            variables.update(expression.free_symbols)

        ordered_variables = sorted(variables, key=str)
        if len(ordered_variables) != len(expressions):
            raise ValueError(
                "The number of equations must match the number of unknown variables."
            )

        try:
            solutions = sympy.solve(
                expressions, ordered_variables, dict=True, simplify=True
            )
        except (NotImplementedError, RecursionError, TypeError, ValueError) as error:
            raise ValueError(
                "The symbolic solver cannot determine this system's solutions."
            ) from error

        if not solutions:
            raise ValueError("The system has no solutions.")
        if any(
            not all(variable in solution for variable in ordered_variables)
            for solution in solutions
        ):
            raise ValueError("The system has infinitely many or dependent solutions.")

        return [
            {
                str(variable): sympy.simplify(solution[variable])
                for variable in ordered_variables
            }
            for solution in solutions
        ]
