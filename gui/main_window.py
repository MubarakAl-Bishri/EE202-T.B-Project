from core.enums import AngleMode, CalculusOperation


class GUI:
    def __init__(self) -> None:
        # Checkpoint 3+ classes are typed as strings here to avoid import errors
        # self._parser: ExpressionParser
        # self._math_engine: MathEngine
        # self._calc_engine: 'Calculus'
        # self._solver: 'SystemSolver'
        # self._plotter: 'GraphPlotter'
        # self._error_handler: ErrorHandler
        pass

    def init_ui(self) -> None:
        pass

    def on_token_button_clicked(self, token: str) -> None:
        pass

    def on_delete_clicked(self) -> None:
        pass

    def on_clear_clicked(self) -> None:
        pass

    def on_angle_mode_toggled(self, mode: AngleMode) -> None:
        pass

    def on_calculate_clicked(self) -> None:
        pass

    def on_calculus_execute(self, op_type: CalculusOperation) -> None:
        pass

    def on_solve_clicked(self) -> None:
        pass

    def on_plot_clicked(self) -> None:
        pass

    def show_error_dialog(self, message: str) -> None:
        pass
