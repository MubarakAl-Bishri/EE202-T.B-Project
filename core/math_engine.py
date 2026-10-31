from core.enums import AngleMode


class MathEngine:
    def __init__(self) -> None:
        self._angle_mode: AngleMode = AngleMode.DEGREE
        self._memoryVal: float = 0.0
        self._currentResult: float = 0.0

    def evaluate(self, tokenList: list[str]) -> float: ...

    def applyPEMDAS(self, tokens: list[str]) -> float: ...

    def setAngleMode(self, mode: AngleMode) -> None: ...

    def executeTrig(self, func: str, val: float) -> float: ...

    def executeArithmetic(self, op: str, a: float, b: float) -> float: ...

    def sum(self, x: float, y: float) -> float: ...
