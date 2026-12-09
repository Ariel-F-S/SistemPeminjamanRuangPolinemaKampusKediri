from PyQt5.QtWidgets import QMainWindow, QMessageBox, QLineEdit, QWidget
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont

from ui.login import Ui_MainWindow
from model.User import User


class LoginController(QMainWindow):
    BASE_WIDTH = 800
    BASE_HEIGHT = 600

    def __init__(self):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.model = User()
        self.next_win = None

        self.ui.lineEdit.setPlaceholderText("Masukkan username...")
        self.ui.lineEdit_2.setPlaceholderText("Masukkan password...")

        self.ui.checkBox.toggled.connect(self.toggle_password)
        self.ui.pushButton.clicked.connect(self.proses_login)
        self.ui.lineEdit_2.returnPressed.connect(self.proses_login)

        widgets = self.ui.centralwidget.findChildren(QWidget, options=Qt.FindDirectChildrenOnly)
        self.geometry_awal = {w: w.geometry() for w in widgets}
        self.font_awal = {w: QFont(w.font()) for w in widgets}

        QTimer.singleShot(0, self.showMaximized)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not hasattr(self, "geometry_awal"):
            return

        lebar, tinggi = self.ui.centralwidget.width(), self.ui.centralwidget.height()
        if lebar <= 0 or tinggi <= 0:
            return

        scale = min(lebar / self.BASE_WIDTH, tinggi / self.BASE_HEIGHT)
        offset_x = (lebar - self.BASE_WIDTH * scale) / 2
        offset_y = (tinggi - self.BASE_HEIGHT * scale) / 2

        for widget, geo in self.geometry_awal.items():
            widget.setGeometry(
                round(offset_x + geo.x() * scale),
                round(offset_y + geo.y() * scale),
                round(geo.width() * scale),
                round(geo.height() * scale)
            )

            base_font = self.font_awal[widget]
            font = QFont(base_font)
            if base_font.pointSizeF() > 0:
                font.setPointSizeF(max(1.0, base_font.pointSizeF() * scale))
            elif base_font.pixelSize() > 0:
                font.setPixelSize(max(1, round(base_font.pixelSize() * scale)))
            widget.setFont(font)

    def toggle_password(self, checked):
        self.ui.lineEdit_2.setEchoMode(QLineEdit.Normal if checked else QLineEdit.Password)

    def proses_login(self):
        username = self.ui.lineEdit.text().strip()
        password = self.ui.lineEdit_2.text().strip()

        if not username or not password:
            return QMessageBox.warning(self, "Peringatan", "Username dan password tidak boleh kosong!")

        user = self.model.login(username, password)
        if not user:
            return QMessageBox.critical(self, "Login Gagal", "Username atau password salah, atau akun tidak aktif!")

        role = str(user.get("role", "")).strip()
        if role == "Admin":
            from controller.dashboard_admin import DashboardAdminController
            self.next_win = DashboardAdminController(user)
        elif role == "BMN":
            from controller.dashboard_bmn import DashboardBMNController
            self.next_win = DashboardBMNController(user)
        elif role == "OKI":
            from controller.dashboard_oki import DashboardOKIController
            self.next_win = DashboardOKIController(user)
        else:
            return QMessageBox.warning(self, "Error", f"Role '{role}' tidak dikenali.")

        self.next_win.showMaximized()
        self.close()