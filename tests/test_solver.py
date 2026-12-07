import unittest

from core.solver import LinearEquation, SystemSolver


class SystemSolverTests(unittest.TestCase):
    def test_solves_a_unique_system(self) -> None:
        solver = SystemSolver(
            LinearEquation(2, 1, 7),
            LinearEquation(1, -1, 2),
        )

        self.assertEqual(solver.solve(), (3.0, 1.0))

    def test_rejects_parallel_lines_as_no_solution(self) -> None:
        solver = SystemSolver(
            LinearEquation(2, 4, 6),
            LinearEquation(1, 2, 5),
        )

        with self.assertRaisesRegex(
            ValueError,
            "No solution \\(parallel/inconsistent lines\\)",
        ):
            solver.solve()

    def test_rejects_coincident_lines_as_infinitely_many_solutions(self) -> None:
        solver = SystemSolver(
            LinearEquation(2, 4, 6),
            LinearEquation(1, 2, 3),
        )

        with self.assertRaisesRegex(
            ValueError,
            "Infinitely many solutions \\(coincident/dependent lines\\)",
        ):
            solver.solve()

    def test_rejects_non_finite_coefficients(self) -> None:
        with self.assertRaisesRegex(ValueError, "finite numbers"):
            LinearEquation(float("nan"), 1, 2)

    def test_rejects_invalid_tolerance_and_overflowing_systems(self) -> None:
        equations = (LinearEquation(1, 0, 1), LinearEquation(0, 1, 1))
        for tolerance in (0, float("inf")):
            with (
                self.subTest(tolerance=tolerance),
                self.assertRaisesRegex(ValueError, "Tolerance"),
            ):
                SystemSolver(*equations, tolerance=tolerance)

        solver = SystemSolver(
            LinearEquation(1e308, 1e308, 1),
            LinearEquation(1e308, -1e308, 1),
        )
        with self.assertRaisesRegex(ValueError, "too large"):
            solver.solve()


if __name__ == "__main__":
    unittest.main()
