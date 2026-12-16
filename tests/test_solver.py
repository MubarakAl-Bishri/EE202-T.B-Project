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

    def test_rejects_invalid_tolerance_and_solves_scaled_coefficients(self) -> None:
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
        x, y = solver.solve()
        self.assertEqual((x, y), (1e-308, 0.0))

    def test_solves_nonlinear_systems_with_multiple_solutions(self) -> None:
        solutions = SystemSolver.solve_equations(["x^2 + y^2 = 25", "y = 3"])

        self.assertEqual(
            {tuple(sorted(solution.items())) for solution in solutions},
            {
                (("x", -4), ("y", 3)),
                (("x", 4), ("y", 3)),
            },
        )

    def test_solves_n_equations_and_unknowns_with_scientific_notation(self) -> None:
        solutions = SystemSolver.solve_equations(
            [
                "1e3*x + y + z = 1004",
                "x + y - z = -1",
                "x - y = 0",
            ]
        )

        self.assertEqual(solutions, [{"x": 1, "y": 1, "z": 3}])

    def test_accepts_implicit_multiplication_and_pi_constant(self) -> None:
        solutions = SystemSolver.solve_equations(["2x + pi*y = 2 + 2pi", "x + y = 3"])

        self.assertEqual(solutions, [{"x": 1, "y": 2}])

    def test_validates_equation_count_and_no_solution(self) -> None:
        with self.assertRaisesRegex(ValueError, "match the number"):
            SystemSolver.solve_equations(["x + y = 1"])
        with self.assertRaisesRegex(ValueError, "no solutions"):
            SystemSolver.solve_equations(["x + y = 1", "x + y = 2"])

    def test_rejects_an_excessively_large_symbolic_system(self) -> None:
        equations = [
            f"x{i} = {i}" for i in range(SystemSolver.MAX_SYMBOLIC_EQUATIONS + 1)
        ]
        with self.assertRaisesRegex(ValueError, "at most"):
            SystemSolver.solve_equations(equations)


if __name__ == "__main__":
    unittest.main()
