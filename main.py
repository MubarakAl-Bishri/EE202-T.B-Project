"""Launch the scientific calculator."""

import sys

from gui.calculator_controller import CalculatorController

if __name__ == "__main__":
    sys.exit(CalculatorController().run())
