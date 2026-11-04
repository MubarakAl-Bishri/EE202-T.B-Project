import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PyQt6.QtWidgets import QAbstractButton, QApplication, QMainWindow  # noqa: E402

from gui import Ui_ScientificCalculatorWindow, install_ui_refinements  # noqa: E402


class ManualTestWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.ui = Ui_ScientificCalculatorWindow()
        self.ui.setupUi(self)
        self.ui_refinements = install_ui_refinements(self, self.ui)

        stylesheet_path = PROJECT_ROOT / "qtDesigner" / "style.qss"
        self.setStyleSheet(stylesheet_path.read_text(encoding="utf-8"))
        self._log_button_clicks()

    def _log_button_clicks(self):
        for button in self.findChildren(QAbstractButton):
            button.clicked.connect(
                lambda checked=False, clicked_button=button: print(
                    f"Button clicked: {clicked_button.objectName()!r} "
                    f"({clicked_button.text()!r})",
                    flush=True,
                )
            )


def main():
    app = QApplication(sys.argv)
    window = ManualTestWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
