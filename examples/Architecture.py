from enum import Enum

# engine = mathEngine()

# Normal way:

# def setAngleMode(mode:str):
# if mode.lower() in ["deg", "degree", "d" ,1, "1"]:
#     engine.angleMode = "deg"
# elif mode.lower() in ["rad", "radian", "r"]:
#     engine.angleMode = "rad"
# engine.setAngleMode("deg") or engine.setAngleMode("degree") engine.setAngleMode("d") or engine.setAngleMode(1)


# in boolean:
# def setAngleMode(mode: bool):
#     if mode:
#         engine.angleMode = "deg"
#     else:
#         engine.angleMode = "rad"

# str type take infinite shapes, so we can pass in invalid states.
# but using a boolean would just mean it is "either or case" True or False.
# just image if we can apply the easy condition of boolean but with strings? that is ENUM!


# -------

# Enum way:
# def setAngleMode(mode: AngleMode):
#     if mode == AngleMode.DEGREE:
#         engine.angleMode = "deg"
#     elif mode == AngleMode.RADIAN:
#         engine.angleMode = "rad"

# engine.setAngleMode(AngleMode.DEGREE)  # or AngleMode.RADIAN


# real example:


# --- 1. ENUMS (Locking in valid states) ---
class AngleMode(Enum):
    DEGREE = "DEG"
    RADIAN = "RAD"


class CalculusOperation(Enum):
    DERIVATIVE = 1
    INDEFINITE_INTEGRAL = 2
    DEFINITE_INTEGRAL = 3


class PredefinedFunction(Enum):
    LINEAR = "x"
    SINE = "sin(x)"
    # ... other functions


class ErrorType(Enum):
    DIV_BY_ZERO = 1
    SYNTAX_ERROR = 2
    EMPTY_INPUT = 3
    VALID = 4  # Added to indicate a pass


# --- 2. THE MEMORY & TRANSLATOR ---
class ExpressionParser:
    def __init__(self):
        self.tokens = []

    def add_token(self, token: str):
        self.tokens.append(token)

    def get_display_string(self) -> str:
        return "".join(self.tokens)

    def get_token_list(self) -> list:
        return self.tokens


# --- 3. THE SECURITY GUARD ---
class ErrorHandler:
    def __init__(self):
        self.error_history = []

    def ErrorCheck(self, tokens: list) -> ErrorType:
        # Checks if input is complete, brackets are closed, etc.[cite: 1]
        if not tokens:
            return ErrorType.EMPTY_INPUT

        expression = "".join(tokens)
        if "/0" in expression:
            return ErrorType.DIV_BY_ZERO

        if expression.count("(") != expression.count(")"):
            return ErrorType.SYNTAX_ERROR

        return ErrorType.VALID

    def ErrorMessage(self, error: ErrorType) -> str:
        # Translates the error Enum into a clean warning message[cite: 4]
        messages = {
            ErrorType.DIV_BY_ZERO: "Math Error: Cannot divide by zero.",
            ErrorType.SYNTAX_ERROR: "Syntax Error: Unclosed brackets.",
            ErrorType.EMPTY_INPUT: "Error: No input provided.",
        }
        msg = messages.get(error, "Unknown Error")
        self.error_history.append(msg)
        return msg


# --- 4. THE COMPUTATION ENGINES ---
class MathEngine:
    def __init__(self):
        self.angleMode = AngleMode.DEGREE.value

    def execute_math(self, tokens: list) -> str:
        # Applies PEMDAS and arithmetic logic to the tokens[cite: 1]
        return f"Evaluated result of {''.join(tokens)}"

    def setAngleMode(self, mode: AngleMode) -> None:
        if mode == AngleMode.DEGREE:
            self.angleMode = AngleMode.DEGREE.value
        elif mode == AngleMode.RADIAN:
            self.angleMode = AngleMode.RADIAN.value
        else:
            print(
                "Invalid angle mode. Please use AngleMode.DEGREE or AngleMode.RADIAN."
            )


class Calculus:
    def differentiate(self, expr: str) -> str:
        return f"Derivative of {expr}"


class Plotter:
    def plot_function(self, func: PredefinedFunction, start: float, end: float):
        # Generates coordinates and draws the curve[cite: 2]
        print(f"Plotting {func.value} from {start} to {end}")


class SystemSolver:
    # Notice this takes raw numbers, entirely bypassing the ExpressionParser[cite: 2]
    def solve_linear_system(self, a1, b1, c1, a2, b2, c2):
        print("Solving equations...")


# --- 5. THE CENTRAL COORDINATOR ---
class GUI:
    def __init__(self):
        self.parser = ExpressionParser()
        self.error_handler = ErrorHandler()
        self.math_engine = MathEngine()
        self.calc_engine = Calculus()
        self.plotter = Plotter()
        self.solver = SystemSolver()

    def on_token_button_clicked(self, token: str):
        self.parser.add_token(token)
        print(f"Screen: {self.parser.get_display_string()}")

    def on_calculate_clicked(self):
        # 1. GUI gets the list from ExpressionParser[cite: 3]
        tokens = self.parser.get_token_list()

        # 2. GUI hands it to ErrorHandler to verify[cite: 3]
        status = self.error_handler.ErrorCheck(tokens)

        # 3. Check the result
        if status != ErrorType.VALID:
            # If bad, get the readable warning and show it[cite: 4]
            warning = self.error_handler.ErrorMessage(status)
            self.show_error_dialog(warning)
        else:
            # 4. If approved, pass to MathEngine[cite: 3]
            result = self.math_engine.execute_math(tokens)
            print(f"Result: {result}")

    def show_error_dialog(self, message: str):
        print(f"POPUP WARNING: {message}")


engine = MathEngine()
# print(engine.angleMode)
engine.setAngleMode(AngleMode.DEGREE)
print(engine.angleMode)
engine.setAngleMode(AngleMode.RADIAN)
print(engine.angleMode)


# # --- EXECUTION TRACE ---
# app = GUI()

# # Scenario A: User types 5 / 0
# app.on_token_button_clicked("5")
# app.on_token_button_clicked("/")
# app.on_token_button_clicked("0")

# # Pressing "="
# print("\n--- Pressing '=' ---")
# app.on_calculate_clicked()
# # Output: POPUP WARNING: Math Error: Cannot divide by zero.
