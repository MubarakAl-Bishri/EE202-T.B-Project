from enum import Enum


# ==========================================
# Enums
# ==========================================
class ErrorType(Enum):
    DIV_ZERO = "Division by Zero"
    SYNTAX_ERROR = "Syntax Error"
    EMPTY_INPUT = "Empty Input"


# ==========================================
# ExpressionParser
# ==========================================
class ExpressionParser:
    def __init__(self):
        self.tokens = []
        self.current_number = ""

    def add_token(self, token: str) -> None:
        """Groups consecutive digits into multi-digit numbers."""
        if (
            token in {"+", "-"}
            and not self.current_number
            and (not self.tokens or self.tokens[-1] in {"+", "-", "*", "/"})
        ):
            self.current_number = token
            return

        if token.isdigit() or token == ".":
            self.current_number += token
        else:
            if self.current_number:
                self.tokens.append(self.current_number)
                self.current_number = ""
            if token.strip():
                self.tokens.append(token)

    def get_token_list(self) -> list[str]:
        """Returns the final list of tokens."""
        if self.current_number:
            self.tokens.append(self.current_number)
            self.current_number = ""
        return self.tokens.copy()

    def clear(self) -> None:
        self.tokens.clear()
        self.current_number = ""


# ==========================================
# ErrorHandler
# ==========================================
class ErrorHandler:
    def validate_syntax(self, tokens: list[str]) -> tuple[bool, str]:
        """Detects dangling operators or empty inputs before evaluation."""
        if not tokens:
            return False, "Expression is empty."

        operators = {"+", "-", "*", "/"}
        expects_number = True
        for token in tokens:
            if expects_number:
                if token in operators:
                    return False, "Expression starts with an invalid operator."
                try:
                    float(token)
                except ValueError:
                    return False, "Syntax Error: Invalid number format."
                expects_number = False
            elif token in operators:
                expects_number = True
            else:
                return False, "Syntax Error: Expected an operator."

        if expects_number:
            return False, "Expression ends with a dangling operator."

        return True, ""

    def translate_exception(self, e: Exception) -> tuple[ErrorType, str]:
        """Maps Python exceptions to ErrorType enums and safe messages."""
        if isinstance(e, ZeroDivisionError):
            return ErrorType.DIV_ZERO, "Math Error: Cannot divide by zero."
        if isinstance(e, ValueError):
            return ErrorType.SYNTAX_ERROR, "Syntax Error: Invalid number format."
        return ErrorType.SYNTAX_ERROR, f"Unknown Error: {e!s}"


# ==========================================
# MathEngine
# ==========================================
class MathEngine:
    def executeArithmetic(self, op: str, a: float, b: float) -> float:
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if op == "/":
            if b == 0:
                raise ZeroDivisionError("Division by zero")
            return a / b
        raise ValueError(f"Unsupported operator: {op}")

    def applyPEMDAS(self, tokens: list[str]) -> float:
        """Enforces correct order of operations (Multiplication/Division first)."""
        is_valid, error_message = ErrorHandler().validate_syntax(tokens)
        if not is_valid:
            raise ValueError(error_message)

        terms = [float(tokens[0])]
        additive_operators: list[str] = []
        for index in range(1, len(tokens), 2):
            operator = tokens[index]
            operand = float(tokens[index + 1])
            if operator in {"*", "/"}:
                terms[-1] = self.executeArithmetic(operator, terms[-1], operand)
            else:
                additive_operators.append(operator)
                terms.append(operand)

        result = terms[0]
        for operator, operand in zip(additive_operators, terms[1:], strict=False):
            result = self.executeArithmetic(operator, result, operand)

        return result

    def evaluate(self, tokenList: list[str]) -> float:
        """Coordinates evaluation."""
        return self.applyPEMDAS(tokenList)


# ==========================================
# CLI / Mock GUI Coordinator
# ==========================================
class CLI_Main:
    def __init__(self):
        self.parser = ExpressionParser()
        self.engine = MathEngine()
        self.error_handler = ErrorHandler()

    def show_error_dialog(self, message: str) -> None:
        """Simulates GUI pop-up dialog."""
        print(f"\n[GUI ALERT] {message}\n")

    def run(self) -> None:
        print("--- CLI Calculator (Simulating GUI Workflow) ---")
        print("Type a math expression (e.g., '10+5*2' or '8/0'). Type 'exit' to quit.")

        while True:
            self.parser.clear()
            user_input = input("\nEnter expression: ").replace(" ", "")

            if user_input.lower() == "exit":
                break

            # 1. GUI passes input to ExpressionParser (simulating button clicks)
            for char in user_input:
                self.parser.add_token(char)

            tokens = self.parser.get_token_list()
            print(f"[Parser] Generated Token List: {tokens}")

            # 2. GUI routes to ErrorHandler for syntax validation
            is_valid, error_msg = self.error_handler.validate_syntax(tokens)
            if not is_valid:
                self.show_error_dialog(error_msg)
                continue

            # 3. GUI routes to MathEngine for calculation
            try:
                result = self.engine.evaluate(tokens)
                print(f"[GUI Display] Result: {result}")
            except Exception as e:
                # 4. Engine raises exception, ErrorHandler translates, GUI displays
                _, safe_msg = self.error_handler.translate_exception(e)
                self.show_error_dialog(safe_msg)


if __name__ == "__main__":
    app = CLI_Main()
    app.run()


###

# """
# =========================================================
# DEMO: HOW A CALCULATOR'S MATHEMATICAL ENGINE WORKS
# =========================================================

# This file demonstrates the internal workflow of a
# mathematical expression engine.

# Example input:
#     10 + 5 * (2 - 1)

# Processing pipeline:

#     User Input
#         |
#         v
#     Tokenizer
#         |
#         v
#     Expression Parser
#         |
#         v
#     Abstract Syntax Tree (AST)
#         |
#         v
#     Math Engine
#         |
#         v
#     Result

#     Error Handler manages errors raised by the components.

# IMPORTANT:
# This is a learning demonstration. Everything is kept in
# one file to make the relationship between components
# easy to understand.

# Supported operations:
#     +  Addition
#     -  Subtraction
#     *  Multiplication
#     /  Division
#     () Parentheses
#     Unary + and -
#     Decimal numbers
# """


# from enum import Enum
# from dataclasses import dataclass


# # =========================================================
# # 1. ERROR DEFINITIONS
# # =========================================================

# """
# Why do we define our own errors?

# Python already has built-in exceptions such as ValueError
# and ZeroDivisionError.

# However, our calculator needs to distinguish between
# different types of errors in a consistent way.

# For example:
#     - An invalid character is a tokenizer error.
#     - An invalid expression is a parser error.
#     - Division by zero is an evaluation error.

# We define calculator-specific exceptions so that the
# application can recognize and handle them properly.
# """


# class ErrorType(Enum):

#     EMPTY_INPUT = "Empty Input"
#     INVALID_CHARACTER = "Invalid Character"
#     INVALID_NUMBER = "Invalid Number"
#     SYNTAX_ERROR = "Syntax Error"
#     DIVISION_BY_ZERO = "Division By Zero"


# class CalculatorError(Exception):
#     """
#     Base class for all expected calculator errors.

#     Every specific calculator error inherits from this
#     class.

#     This allows the application to catch all expected
#     calculator errors using:

#         except CalculatorError:
#     """

#     def __init__(self, message: str, error_type: ErrorType):

#         super().__init__(message)

#         self.error_type = error_type
#         self.message = message


# class EmptyInputError(CalculatorError):

#     def __init__(self):

#         super().__init__(
#             "Please enter a mathematical expression.",
#             ErrorType.EMPTY_INPUT
#         )


# class InvalidCharacterError(CalculatorError):

#     def __init__(self, character: str, position: int):

#         super().__init__(
#             f"Invalid character '{character}' at position {position}.",
#             ErrorType.INVALID_CHARACTER
#         )


# class InvalidNumberError(CalculatorError):

#     def __init__(self, position: int):

#         super().__init__(
#             f"Invalid number at position {position}.",
#             ErrorType.INVALID_NUMBER
#         )


# class SyntaxError(CalculatorError):

#     def __init__(self, message: str):

#         super().__init__(
#             message,
#             ErrorType.SYNTAX_ERROR
#         )


# class DivisionByZeroError(CalculatorError):

#     def __init__(self):

#         super().__init__(
#             "Cannot divide by zero.",
#             ErrorType.DIVISION_BY_ZERO
#         )


# # =========================================================
# # 2. TOKEN DEFINITIONS
# # =========================================================

# """
# Before explaining the Tokenizer, we need to understand
# what a token is.

# A token is a meaningful individual element extracted
# from the user's mathematical expression.

# For example:

#     10 + 5 * 2

# Contains:

#     NUMBER(10)
#     OPERATOR(+)
#     NUMBER(5)
#     OPERATOR(*)
#     NUMBER(2)

# Instead of passing individual characters throughout
# the program, we pass structured Token objects.

# TokenType identifies the category of a token.

# Token stores:
#     - type: What kind of token is it?
#     - value: What does the token contain?
#     - position: Where did it appear in the input?

# Position is useful when reporting errors.
# """


# class TokenType(Enum):

#     NUMBER = "NUMBER"
#     OPERATOR = "OPERATOR"

#     LEFT_PARENTHESIS = "LEFT_PARENTHESIS"
#     RIGHT_PARENTHESIS = "RIGHT_PARENTHESIS"

#     EOF = "EOF"


# @dataclass(frozen=True)
# class Token:

#     type: TokenType
#     value: str
#     position: int


# # =========================================================
# # 3. TOKENIZER
# # =========================================================

# """
# RESPONSIBILITY:
# Convert the original expression string into a list of
# meaningful tokens.

# The Tokenizer does NOT:
#     - Calculate anything.
#     - Apply PEMDAS.
#     - Determine whether the entire expression is valid.
#     - Build the expression tree.

# It only recognizes individual elements.

# For example:

# Input:
#     12.5 + 3 * (4 - 1)

# Output:
#     [
#         NUMBER(12.5),
#         OPERATOR(+),
#         NUMBER(3),
#         OPERATOR(*),
#         LEFT_PARENTHESIS,
#         NUMBER(4),
#         OPERATOR(-),
#         NUMBER(1),
#         RIGHT_PARENTHESIS,
#         EOF
#     ]

# HOW IT WORKS:

# We use an index to move through the input string.

# At every iteration, we inspect the current character.

# Depending on what we find, we:
#     1. Ignore whitespace.
#     2. Read a complete number.
#     3. Recognize an operator.
#     4. Recognize a parenthesis.
#     5. Raise an error for an unknown character.

# The index advances as characters are consumed.
# """


# class Tokenizer:

#     def tokenize(self, expression: str) -> list[Token]:

#         tokens = []

#         # Current position in the original expression.
#         index = 0

#         while index < len(expression):

#             char = expression[index]

#             # ---------------------------------------------
#             # CASE 1: WHITESPACE
#             # ---------------------------------------------

#             # Spaces have no mathematical meaning here.
#             # We simply skip them.

#             if char.isspace():

#                 index += 1
#                 continue

#             # ---------------------------------------------
#             # CASE 2: NUMBERS
#             # ---------------------------------------------

#             # A number can contain:
#             #   - Digits: 0, 1, 2, 3...
#             #   - One decimal point.
#             #
#             # We collect consecutive numeric characters
#             # into one complete number token.

#             if char.isdigit() or char == ".":

#                 start_position = index
#                 number = ""

#                 while index < len(expression):

#                     current_char = expression[index]

#                     if current_char.isdigit() or current_char == ".":

#                         number += current_char
#                         index += 1

#                     else:

#                         break

#                 # A valid decimal number can contain
#                 # zero or one decimal points, but not more.

#                 if number.count(".") > 1:

#                     raise InvalidNumberError(start_position)

#                 # A standalone decimal point is not a number.

#                 if not any(c.isdigit() for c in number):

#                     raise InvalidNumberError(start_position)

#                 tokens.append(
#                     Token(
#                         TokenType.NUMBER,
#                         number,
#                         start_position
#                     )
#                 )

#                 continue

#             # ---------------------------------------------
#             # CASE 3: ARITHMETIC OPERATORS
#             # ---------------------------------------------

#             if char in "+-*/":

#                 tokens.append(
#                     Token(
#                         TokenType.OPERATOR,
#                         char,
#                         index
#                     )
#                 )

#                 index += 1
#                 continue

#             # ---------------------------------------------
#             # CASE 4: PARENTHESES
#             # ---------------------------------------------

#             if char == "(":

#                 tokens.append(
#                     Token(
#                         TokenType.LEFT_PARENTHESIS,
#                         char,
#                         index
#                     )
#                 )

#                 index += 1
#                 continue

#             if char == ")":

#                 tokens.append(
#                     Token(
#                         TokenType.RIGHT_PARENTHESIS,
#                         char,
#                         index
#                     )
#                 )

#                 index += 1
#                 continue

#             # ---------------------------------------------
#             # CASE 5: UNKNOWN CHARACTER
#             # ---------------------------------------------

#             # If the character doesn't belong to any of
#             # the supported categories, it is invalid.

#             raise InvalidCharacterError(char, index)

#         # ---------------------------------------------
#         # END OF INPUT
#         # ---------------------------------------------

#         if not tokens:

#             raise EmptyInputError()

#         # EOF means End Of File (or End Of Expression).
#         #
#         # It is a special token that tells the parser
#         # that there are no more tokens to consume.
#         #
#         # This makes it easier to detect incomplete
#         # expressions and unexpected remaining tokens.

#         tokens.append(
#             Token(
#                 TokenType.EOF,
#                 "",
#                 len(expression)
#             )
#         )

#         return tokens


# # =========================================================
# # 4. ABSTRACT SYNTAX TREE (AST) NODES
# # =========================================================

# """
# WHAT IS AN AST?

# AST stands for Abstract Syntax Tree.

# It is a tree representation of a mathematical expression.

# Why do we need it?

# A flat token list tells us which elements appeared,
# but it doesn't directly represent their mathematical
# relationships.

# Consider:

#     10 + 5 * 2

# The correct mathematical structure is:

#            +
#           / \
#         10   *
#             / \
#            5   2

# The multiplication belongs to the right side of
# the addition.

# The tree represents this relationship explicitly.

# We use three node types:

# 1. NumberNode:
#    Represents a numeric value.

# 2. UnaryNode:
#    Represents an operation with one operand.
#    Example: -5

# 3. BinaryNode:
#    Represents an operation with two operands.
#    Example: 5 + 3

# The Parser creates these nodes.
# The MathEngine evaluates them.
# """


# @dataclass
# class NumberNode:

#     value: float


# @dataclass
# class UnaryNode:

#     operator: str
#     operand: object


# @dataclass
# class BinaryNode:

#     left: object
#     operator: str
#     right: object


# # =========================================================
# # 5. EXPRESSION PARSER
# # =========================================================

# """
# RESPONSIBILITY:

# The Parser receives tokens and determines their
# mathematical structure.

# It checks whether the expression follows the grammar
# of our supported mathematical language.

# It also constructs the AST.

# IMPORTANT:

# The Parser does NOT perform mathematical calculations.

# It only determines how the expression should be
# interpreted.

# ---------------------------------------------------------

# HOW DOES IT ENFORCE PEMDAS?

# We divide parsing into four levels:

# 1. Expression:
#    Addition and subtraction.

# 2. Term:
#    Multiplication and division.

# 3. Unary:
#    Positive and negative signs.

# 4. Primary:
#    Numbers and parenthesized expressions.

# Each level calls the next level.

# This hierarchy enforces operator precedence.

# For example:

#     10 + 5 * 2

# parse_expression() first calls parse_term().

# parse_term() consumes:

#     5 * 2

# as one mathematical unit.

# Then parse_expression() combines that unit with 10.

# Therefore, multiplication is grouped before addition.

# ---------------------------------------------------------

# GRAMMAR:

# Expression = Term (("+" | "-") Term)*

# Term = Unary (("*" | "/") Unary)*

# Unary = ("+" | "-") Unary | Primary

# Primary = NUMBER | "(" Expression ")"

# The * means that the preceding pattern can repeat
# zero or more times.
# """


# class ExpressionParser:

#     def __init__(self, tokens: list[Token]):

#         self.tokens = tokens

#         # Points to the token currently being examined.
#         self.position = 0

#     # -----------------------------------------------------
#     # TOKEN NAVIGATION
#     # -----------------------------------------------------

#     def current(self) -> Token:

#         # Return the current token without consuming it.

#         return self.tokens[self.position]

#     def advance(self) -> Token:

#         # Consume the current token and move forward.
#         #
#         # The returned token is the one we just consumed.

#         token = self.current()

#         self.position += 1

#         return token

#     def expect(self, expected_type: TokenType) -> Token:

#         # Check whether the current token has the
#         # expected type.
#         #
#         # If it does, consume and return it.
#         #
#         # Otherwise, raise a syntax error.

#         token = self.current()

#         if token.type != expected_type:

#             raise SyntaxError(
#                 f"Expected {expected_type.value} "
#                 f"at position {token.position}."
#             )

#         return self.advance()

#     # -----------------------------------------------------
#     # MAIN PARSING METHOD
#     # -----------------------------------------------------

#     def parse(self):

#         # Start parsing the complete expression.
#         #
#         # The first method is parse_expression because
#         # addition and subtraction are the lowest
#         # precedence operations in our grammar.

#         root = self.parse_expression()

#         # After parsing, the parser must have consumed
#         # the entire expression.
#         #
#         # If something remains, the expression contains
#         # an unexpected token.

#         if self.current().type != TokenType.EOF:

#             token = self.current()

#             raise SyntaxError(
#                 f"Unexpected token '{token.value}' "
#                 f"at position {token.position}."
#             )

#         # The root is the topmost node of the AST.

#         return root

#     # -----------------------------------------------------
#     # LEVEL 1: ADDITION AND SUBTRACTION
#     # -----------------------------------------------------

#     def parse_expression(self):

#         # First, parse the left-hand term.

#         node = self.parse_term()

#         # Continue while we encounter + or -.

#         while (
#             self.current().type == TokenType.OPERATOR
#             and self.current().value in {"+", "-"}
#         ):

#             operator = self.advance().value

#             # Parse the right-hand term.

#             right = self.parse_term()

#             # Combine the left and right nodes into
#             # a new binary expression node.
#             #
#             # The new node becomes the current root.

#             node = BinaryNode(
#                 left=node,
#                 operator=operator,
#                 right=right
#             )

#         return node

#     # -----------------------------------------------------
#     # LEVEL 2: MULTIPLICATION AND DIVISION
#     # -----------------------------------------------------

#     def parse_term(self):

#         # First, parse the left-hand unary expression.

#         node = self.parse_unary()

#         # Continue while we encounter * or /.

#         while (
#             self.current().type == TokenType.OPERATOR
#             and self.current().value in {"*", "/"}
#         ):

#             operator = self.advance().value

#             # Parse the right-hand unary expression.

#             right = self.parse_unary()

#             # Build a binary node.

#             node = BinaryNode(
#                 left=node,
#                 operator=operator,
#                 right=right
#             )

#         return node

#     # -----------------------------------------------------
#     # LEVEL 3: UNARY OPERATORS
#     # -----------------------------------------------------

#     def parse_unary(self):

#         # Unary operators operate on one expression.
#         #
#         # Examples:
#         #   -5
#         #   +5
#         #   5 * -2
#         #   --5
#         #
#         # Unlike binary operators, they don't need
#         # a left-hand operand.

#         if (
#             self.current().type == TokenType.OPERATOR
#             and self.current().value in {"+", "-"}
#         ):

#             operator = self.advance().value

#             # Recursively parse the operand.
#             #
#             # Recursion allows multiple unary operators,
#             # such as --5.

#             operand = self.parse_unary()

#             return UnaryNode(
#                 operator=operator,
#                 operand=operand
#             )

#         return self.parse_primary()

#     # -----------------------------------------------------
#     # LEVEL 4: NUMBERS AND PARENTHESES
#     # -----------------------------------------------------

#     def parse_primary(self):

#         token = self.current()

#         # CASE 1: NUMBER

#         if token.type == TokenType.NUMBER:

#             self.advance()

#             return NumberNode(float(token.value))

#         # CASE 2: PARENTHESES

#         if token.type == TokenType.LEFT_PARENTHESIS:

#             # Consume '('.

#             self.advance()

#             # Parse the expression inside the parentheses.
#             #
#             # Notice that we call parse_expression again.
#             #
#             # This is what allows nested parentheses.

#             node = self.parse_expression()

#             # The closing ')' must exist.

#             self.expect(TokenType.RIGHT_PARENTHESIS)

#             return node

#         # CASE 3: UNEXPECTED TOKEN

#         raise SyntaxError(
#             f"Expected a number or '(' "
#             f"at position {token.position}."
#         )


# # =========================================================
# # 6. MATH ENGINE
# # =========================================================

# """
# RESPONSIBILITY:

# The MathEngine receives the AST and calculates its value.

# It does NOT:
#     - Read user input.
#     - Tokenize expressions.
#     - Check the original expression's grammar.
#     - Display error messages.

# It only evaluates the mathematical structure.

# ---------------------------------------------------------

# HOW DOES IT WORK?

# The MathEngine uses recursion.

# It starts from the root of the AST.

# For a NumberNode:
#     Return its numeric value.

# For a UnaryNode:
#     Evaluate its operand, then apply its sign.

# For a BinaryNode:
#     Evaluate the left child.
#     Evaluate the right child.
#     Apply the corresponding operator.

# This is called recursive tree traversal.

# Because children are evaluated before their parent,
# the mathematical order is already represented by the AST.
# """


# class MathEngine:

#     def evaluate(self, node) -> float:

#         # ---------------------------------------------
#         # CASE 1: NUMBER NODE
#         # ---------------------------------------------

#         # This is the base case of recursion.
#         #
#         # A number node contains an actual numeric value.
#         # Nothing else needs to be evaluated.

#         if isinstance(node, NumberNode):

#             return node.value

#         # ---------------------------------------------
#         # CASE 2: UNARY NODE
#         # ---------------------------------------------

#         if isinstance(node, UnaryNode):

#             # Evaluate the operand first.

#             operand = self.evaluate(node.operand)

#             if node.operator == "-":

#                 return -operand

#             if node.operator == "+":

#                 return operand

#         # ---------------------------------------------
#         # CASE 3: BINARY NODE
#         # ---------------------------------------------

#         if isinstance(node, BinaryNode):

#             # Recursively evaluate both sides.

#             left = self.evaluate(node.left)

#             right = self.evaluate(node.right)

#             # Apply the operation after both operands
#             # have been evaluated.

#             if node.operator == "+":

#                 return left + right

#             if node.operator == "-":

#                 return left - right

#             if node.operator == "*":

#                 return left * right

#             if node.operator == "/":

#                 # Check division by zero before dividing.

#                 if right == 0:

#                     raise DivisionByZeroError()

#                 return left / right

#         # If we reach this point, we received an AST
#         # node that the engine doesn't know how to evaluate.

#         raise TypeError("Unsupported expression node.")


# # =========================================================
# # 7. ERROR HANDLER
# # =========================================================

# """
# RESPONSIBILITY:

# The ErrorHandler provides a centralized place for
# converting calculator errors into messages suitable
# for the GUI.

# Notice that the errors themselves are raised by the
# components that discover them.

# For example:

#     Tokenizer -> InvalidCharacterError
#     Parser    -> SyntaxError
#     MathEngine -> DivisionByZeroError

# The ErrorHandler doesn't need to inspect tokens or
# understand the mathematical expression.

# It receives an already classified error and returns
# the appropriate user-facing message.

# In a larger GUI project, this class could also provide
# logging or additional error presentation information.
# """


# class ErrorHandler:

#     def get_error_message(self, error: CalculatorError) -> str:

#         return error.message


# # =========================================================
# # 8. APPLICATION COORDINATOR
# # =========================================================

# """
# RESPONSIBILITY:

# This class coordinates the components.

# It represents the layer between the GUI and the
# mathematical core.

# The GUI should not need to know how the Tokenizer,
# Parser, or MathEngine works.

# It simply sends an expression to calculate().

# The coordinator handles the processing pipeline:

#     Expression
#         |
#         v
#     Tokenizer
#         |
#         v
#     Parser
#         |
#         v
#     MathEngine
#         |
#         v
#     Result

# If an expected calculator error occurs, it propagates
# to the caller, where the GUI can handle it.

# This separation means the same mathematical core
# can be used by a CLI, desktop GUI, or automated tests.
# """


# class Calculator:

#     def __init__(self):

#         # Create the components once and reuse them.

#         self.tokenizer = Tokenizer()

#         self.engine = MathEngine()

#     def calculate(self, expression: str) -> float:

#         # STEP 1: TOKENIZATION
#         #
#         # Convert the original string into tokens.

#         tokens = self.tokenizer.tokenize(expression)

#         # STEP 2: PARSING
#         #
#         # Give the tokens to the parser.
#         #
#         # The parser builds and returns the AST.

#         parser = ExpressionParser(tokens)

#         syntax_tree = parser.parse()

#         # STEP 3: EVALUATION
#         #
#         # Give the AST to the MathEngine.
#         #
#         # The engine traverses the tree and calculates
#         # the final result.

#         result = self.engine.evaluate(syntax_tree)

#         return result


# # =========================================================
# # 9. CLI / GUI WORKFLOW SIMULATION
# # =========================================================

# """
# This class simulates how the GUI communicates with
# the mathematical core.

# In the actual project, this class would be replaced
# by GUI event handling.

# For example, when the user presses the Calculate button:

#     1. GUI reads the input field.
#     2. GUI sends the expression to Calculator.
#     3. Calculator processes the expression.
#     4. GUI displays the returned result.

# The GUI does not manually tokenize or evaluate anything.
# """


# class CLI_Main:

#     def __init__(self):

#         self.calculator = Calculator()

#         self.error_handler = ErrorHandler()

#     def show_result(self, result: float):

#         print(f"[DISPLAY] Result: {result}")

#     def show_error(self, message: str):

#         print(f"[ERROR] {message}")

#     def run(self):

#         print("=" * 50)
#         print("         CALCULATOR ENGINE DEMO")
#         print("=" * 50)

#         print("Enter an expression or type 'exit' to quit.")

#         while True:

#             expression = input("\nExpression: ")

#             if expression.strip().lower() == "exit":

#                 print("Exiting calculator.")

#                 break

#             try:

#                 # Send the expression to the mathematical core.

#                 result = self.calculator.calculate(expression)

#                 # Display the returned result.

#                 self.show_result(result)

#             except CalculatorError as error:

#                 # The core reports a classified error.
#                 #
#                 # The ErrorHandler converts it into a message.

#                 message = self.error_handler.get_error_message(error)

#                 self.show_error(message)

#             except Exception as error:

#                 # This catches unexpected programming errors.
#                 #
#                 # We intentionally don't expose internal
#                 # exception details to the user.

#                 print(
#                     "[INTERNAL ERROR] "
#                     "An unexpected error occurred."
#                 )

#                 # In a real application, log the exception
#                 # for developers instead of silently ignoring it.


# # =========================================================
# # 10. PROGRAM ENTRY POINT
# # =========================================================

# """
# Python starts executing the application from here.

# The condition ensures that the CLI runs only when
# this file is executed directly.

# It won't automatically run when another Python file
# imports its classes.
# """


# if __name__ == "__main__":

#     app = CLI_Main()

#     app.run()
