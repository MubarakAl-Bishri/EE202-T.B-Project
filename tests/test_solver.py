"""Tests for SystemSolver and LinearEquation.

Run from the project folder with:  python -m unittest tests.test_solver -v
"""

import unittest

from core.solver import LinearEquation, SystemSolver


class TestSolver(unittest.TestCase):
    # ---------- Systems with one answer ----------

    def test_project_example(self):
        # 2x + 3y = 12 and x - y = 1  ->  x = 3, y = 2
        solver = SystemSolver()
        solver.set_coefficients(["2", "3", "12", "1", "-1", "1"])
        x, y = solver.solve()
        self.assertAlmostEqual(x, 3)
        self.assertAlmostEqual(y, 2)

    def test_decimals(self):
        # 0.5x + 0.5y = 1.5 and x - y = -1  ->  x = 1, y = 2
        solver = SystemSolver()
        solver.set_coefficients(["0.5", "0.5", "1.5", "1", "-1", "-1"])
        x, y = solver.solve()
        self.assertAlmostEqual(x, 1)
        self.assertAlmostEqual(y, 2)

    def test_answer_is_zero(self):
        # x + y = 0 and x - y = 0  ->  x = 0, y = 0
        solver = SystemSolver()
        solver.set_coefficients(["1", "1", "0", "1", "-1", "0"])
        x, y = solver.solve()
        self.assertEqual(x, 0)
        self.assertEqual(y, 0)

    def test_determinant(self):
        # D = 2*(-1) - 1*3 = -5
        solver = SystemSolver()
        solver.set_coefficients(["2", "3", "12", "1", "-1", "1"])
        self.assertAlmostEqual(solver.determinant(), -5)
        self.assertEqual(solver.get_system_type(), "unique")

    # ---------- Systems with no unique answer ----------

    def test_same_line(self):
        # x + y = 2 and 2x + 2y = 4 are the same line
        solver = SystemSolver()
        solver.set_coefficients(["1", "1", "2", "2", "2", "4"])
        self.assertEqual(solver.get_system_type(), "infinite")
        with self.assertRaises(ValueError):
            solver.solve()

    def test_parallel_lines(self):
        # x + y = 2 and x + y = 5 never meet
        solver = SystemSolver()
        solver.set_coefficients(["1", "1", "2", "1", "1", "5"])
        self.assertEqual(solver.get_system_type(), "none")
        with self.assertRaises(ValueError):
            solver.solve()

    def test_zero_equals_number(self):
        # 0x + 0y = 3 can never be true
        solver = SystemSolver()
        solver.set_coefficients(["0", "0", "0", "0", "0", "3"])
        self.assertEqual(solver.get_system_type(), "none")

    def test_all_zeros(self):
        # 0x + 0y = 0 is true for every x and y
        solver = SystemSolver()
        solver.set_coefficients(["0", "0", "0", "0", "0", "0"])
        self.assertEqual(solver.get_system_type(), "infinite")

    # ---------- Bad input ----------

    def test_empty_field(self):
        solver = SystemSolver()
        with self.assertRaises(ValueError):
            solver.set_coefficients(["2", "", "12", "1", "-1", "1"])

    def test_not_a_number(self):
        solver = SystemSolver()
        with self.assertRaises(ValueError):
            solver.set_coefficients(["2", "abc", "12", "1", "-1", "1"])

    def test_nan_and_inf(self):
        solver = SystemSolver()
        with self.assertRaises(ValueError):
            solver.set_coefficients(["nan", "3", "12", "1", "-1", "1"])
        with self.assertRaises(ValueError):
            solver.set_coefficients(["inf", "3", "12", "1", "-1", "1"])

    def test_missing_values(self):
        solver = SystemSolver()
        with self.assertRaises(ValueError):
            solver.set_coefficients(["2", "3", "12"])

    def test_solve_before_entering_values(self):
        solver = SystemSolver()
        with self.assertRaises(ValueError):
            solver.solve()

    # ---------- LinearEquation ----------

    def test_linear_equation(self):
        eq = LinearEquation(2, -1, 5)
        self.assertEqual(eq.get_coefficients(), [2, -1, 5])
        self.assertEqual(eq.to_string(), "2x - 1y = 5")


if __name__ == "__main__":
    unittest.main()
