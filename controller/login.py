
from PyQt5.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QLineEdit,
    QWidget
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont

from ui.login import Ui_MainWindow
from model.User import User


class LoginController(QMainWindow):
    # Ukuran dasar sesuai desain login.ui
    BASE_WIDTH = 800
    BASE_HEIGHT = 550

    def __init__(self):
        super().__init__()

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.model = User()

        # Placeholder
        self.ui.lineEdit.setPlaceholderText(
            "Masukkan username..."
        )
        self.ui.lineEdit_2.setPlaceholderText(
            "Masukkan password..."
        )

        # Event login
        self.ui.checkBox.toggled.connect(
            self.toggle_password
        )
        self.ui.pushButton.clicked.connect(
            self.proses_login
        )
        self.ui.lineEdit_2.returnPressed.connect(
            self.proses_login
        )

        # Simpan geometry dan font asli dari login.ui
        self.geometry_awal = {}
        self.font_awal = {}

        self.simpan_geometry_awal()

        # Buka langsung dalam kondisi maximize
        QTimer.singleShot(0, self.showMaximized)

    # =====================================================
    # SIMPAN UKURAN ASLI WIDGET DARI QT DESIGNER
    # =====================================================
    def simpan_geometry_awal(self):
        central = self.ui.centralwidget

        widgets = central.findChildren(
            QWidget,
            options=Qt.FindDirectChildrenOnly
        )

        for widget in widgets:
            self.geometry_awal[widget] = widget.geometry()

            font = QFont(widget.font())
            self.font_awal[widget] = font

    # =====================================================
    # RESPONSIF SAAT WINDOW DI-RESIZE / MAXIMIZE
    # =====================================================
    def resizeEvent(self, event):
        super().resizeEvent(event)

        if not hasattr(self, "geometry_awal"):
            return

        central = self.ui.centralwidget

        lebar = central.width()
        tinggi = central.height()

        if lebar <= 0 or tinggi <= 0:
            return

        # Skala proporsional agar widget tidak gepeng
        scale = min(
            lebar / self.BASE_WIDTH,
            tinggi / self.BASE_HEIGHT
        )

        # Pusatkan area desain di dalam window
        area_width = self.BASE_WIDTH * scale
        area_height = self.BASE_HEIGHT * scale

        offset_x = (lebar - area_width) / 2
        offset_y = (tinggi - area_height) / 2

        for widget, geometry in self.geometry_awal.items():
            x = geometry.x()
            y = geometry.y()
            w = geometry.width()
            h = geometry.height()

            widget.setGeometry(
                round(offset_x + x * scale),
                round(offset_y + y * scale),
                round(w * scale),
                round(h * scale)
            )

            # Skala font mengikuti ukuran widget
            font = QFont(self.font_awal[widget])

            if font.pointSizeF() > 0:
                font.setPointSizeF(
                    self.font_awal[widget].pointSizeF()
                    * scale
                )
            elif font.pixelSize() > 0:
                font.setPixelSize(
                    max(
                        1,
                        round(
                            self.font_awal[widget].pixelSize()
                            * scale
                        )
                    )
                )

            widget.setFont(font)

    # =====================================================
    # TAMPILKAN / SEMBUNYIKAN PASSWORD
    # =====================================================
    def toggle_password(self, checked):
        if checked:
            self.ui.lineEdit_2.setEchoMode(
                QLineEdit.Normal
            )
        else:
            self.ui.lineEdit_2.setEchoMode(
                QLineEdit.Password
            )

    # =====================================================
    # PROSES LOGIN
    # =====================================================
    def proses_login(self):
        username = self.ui.lineEdit.text().strip()
        password = self.ui.lineEdit_2.text().strip()

        if not username or not password:
            QMessageBox.warning(
                self,
                "Peringatan",
                "Username dan password tidak boleh kosong!"
            )
            return

        user = self.model.login(username, password)

        if not user:
            QMessageBox.critical(
                self,
                "Login Gagal",
                "Username atau password salah, "
                "atau akun tidak aktif!"
            )
            return

        role = user["role"]

        if role == "Admin":
            from controller.dashboard_admin import (
                DashboardAdminController
            )
            self.next_win = DashboardAdminController(user)

        elif role == "BMN":
            from controller.dashboard_bmn import (
                DashboardBMNController
            )
            self.next_win = DashboardBMNController(user)

        elif role == "OKI":
            from controller.dashboard_oki import (
                DashboardOKIController
            )
            self.next_win = DashboardOKIController(user)

        else:
            QMessageBox.warning(
                self,
                "Error",
                f"Role '{role}' tidak dikenali."
            )
            return

        self.next_win.showMaximized()
        self.close()
