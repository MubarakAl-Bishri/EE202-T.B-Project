class ExpressionParser:
    def __init__(self):
        # Acts as the memory buffer[cite: 1]
        self.tokens = []

    def add_token(self, token: str):
        # Groups and stores the input[cite: 3]
        self.tokens.append(token)

    def get_display_string(self) -> str:
        # Returns the combined text so the GUI can update the screen[cite: 3]
        return "".join(self.tokens)

    def to_sympy_expr(self):
        # Translates the raw text into a format the Calculus engine understands[cite: 1]
        return "".join(self.tokens)


class Calculus:
    def differentiate(self, expr: str) -> str:
        # Computes the derivative and returns the result[cite: 2]
        # (In the real app, this would use the sympy library)
        return f"Calculated derivative of: {expr}"


class GUI:
    def __init__(self):
        # The GUI owns instances of all other classes[cite: 1]
        self.parser = ExpressionParser()
        self.calc_engine = Calculus()

    # --- How the GUI handles a button click ---
    def on_token_button_clicked(self, token: str):
        # 1. Forward the raw click to the parser[cite: 3]
        self.parser.add_token(token)

        # 2. Get the clean string back and update the screen[cite: 3]
        current_screen_text = self.parser.get_display_string()
        print(f"Calculator Screen: {current_screen_text}")

    # --- How the GUI handles executing a calculation ---
    def on_calculus_execute(self):
        # 1. Get the translated mathematical expression from the parser[cite: 2]
        math_expression = self.parser.to_sympy_expr()

        # 2. Hand it to the Calculus class to do the actual work[cite: 2]
        result = self.calc_engine.differentiate(math_expression)

        # 3. Display the final result to the user
        print(f"Result Screen: {result}")


# --- Execution Trace: What happens when the app runs ---

app = GUI()

# User clicks the 'x', '^', and '2' buttons on the screen
app.on_token_button_clicked("x")
app.on_token_button_clicked("^")
app.on_token_button_clicked("2")

# User clicks the "Differentiate" button
app.on_calculus_execute()
