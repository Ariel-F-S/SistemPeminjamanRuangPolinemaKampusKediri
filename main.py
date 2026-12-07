import sys
import os
from PyQt5.QtWidgets import QApplication
from controller.login import LoginController


def _handle_uncaught_exception(exc_type, exc_value, exc_traceback):
    sys.__excepthook__(exc_type, exc_value, exc_traceback)


def main():
    sys.excepthook = _handle_uncaught_exception
    os.makedirs("uploads", exist_ok=True)
    app = QApplication(sys.argv)
    window = LoginController()
    setattr(app, "_main_window", window)
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()