import unittest

from core.solver import LinearEquation, SystemSolver


class SystemSolverTests(unittest.TestCase):
    def test_solves_a_unique_system(self) -> None:
        solver = SystemSolver(
            LinearEquation(2, 1, 7),
            LinearEquation(1, -1, 2),
        )

        self.assertEqual(solver.solve(), (3.0, 1.0))

    def test_rejects_parallel_or_coincident_lines(self) -> None:
        solver = SystemSolver(
            LinearEquation(2, 4, 6),
            LinearEquation(1, 2, 3),
        )

        with self.assertRaisesRegex(ValueError, "No unique solution"):
            solver.solve()

    def test_rejects_non_finite_coefficients(self) -> None:
        with self.assertRaisesRegex(ValueError, "finite numbers"):
            LinearEquation(float("nan"), 1, 2)


if __name__ == "__main__":
    unittest.main()
