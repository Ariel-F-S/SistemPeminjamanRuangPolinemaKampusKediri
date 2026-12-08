from PyQt5.QtWidgets import (
    QMainWindow,
    QWidget,
    QMessageBox,
    QLineEdit,
    QPushButton,
    QAction
)
from PyQt5.QtCore import QTimer, QSize

try:
    import ui.lihat_profil_admin as _ui_form
except ImportError:
    import ui.lihat_profil_bmn as _ui_form

from model.connectiondb import get_db_connection


# =========================================================
# MENENTUKAN CLASS UI
# =========================================================
_ui_candidates = [
    n for n in dir(_ui_form)
    if n.startswith("Ui_")
]

if not _ui_candidates:
    raise ImportError(
        f"Tidak ditemukan class Ui_* pada modul {_ui_form.__name__}"
    )

_ui_name = _ui_candidates[0]
_UiClass = getattr(_ui_form, _ui_name)

_BaseClass = (
    QMainWindow
    if _ui_name == "Ui_MainWindow"
    else QWidget
)


class AdminLihatProfilController(_BaseClass):

    def __init__(self, user_data=None):
        super().__init__()

        self.ui = _UiClass()
        self.ui.setupUi(self)

        self.user = user_data if isinstance(user_data, dict) else {}
        self.win = None

        # =================================================
        # CENTRAL WIDGET
        # =================================================
        self._central = self.centralWidget()
        if self._central is None:
            self._central = self

        # =================================================
        # SIMPAN GEOMETRY ASLI UI DESIGNER
        # =================================================
        self._geometry_awal = {}
        self._sedang_mengatur = False

        self._simpan_geometry_awal()

        # =================================================
        # READ ONLY
        # =================================================
        for widget in self.findChildren(QLineEdit):
            widget.setReadOnly(True)

        # =================================================
        # MENU
        # =================================================
        self._setup_menubar()

        # =================================================
        # LOAD PROFIL
        # =================================================
        self.load_profil()
        self._sesuaikan_ukuran_tombol(self.isMaximized())

    # =====================================================
    # PENYESUAIAN UKURAN TOMBOL (JIKA ADA DI UI)
    # =====================================================
    def _sesuaikan_ukuran_tombol(self, is_max: bool):
        buttons = self._central.findChildren(QPushButton)
        if not buttons:
            return

        if is_max:
            min_h, font_pt, icon_sz, pad_x = 44, 11, 20, 18
        else:
            min_h, font_pt, icon_sz, pad_x = 36, 10, 16, 12

        for btn in buttons:
            current_w = max(btn.width(), btn.minimumWidth())
            target_w = int(current_w * 1.25) if is_max else current_w

            btn.setMinimumSize(target_w, min_h)
            btn.setMaximumHeight(max(min_h, btn.maximumHeight()))
            btn.setIconSize(QSize(icon_sz, icon_sz))

            font = btn.font()
            font.setPointSize(font_pt)
            btn.setFont(font)

            existing_qss = btn.styleSheet() or ""
            btn.setStyleSheet(
                f"{existing_qss}\nQPushButton {{ padding: 4px {pad_x}px; }}"
            )

    # =====================================================
    # SIMPAN GEOMETRY ASLI UI DESIGNER
    # =====================================================
    def _simpan_geometry_awal(self):
        self._geometry_awal.clear()

        for widget in self._central.findChildren(QWidget):
            self._geometry_awal[widget] = widget.geometry()

    # =====================================================
    # RESPONSIVE MAXIMIZED
    # CARD PROFIL
    # =====================================================
    def _atur_responsif_max(self):
        if self._sedang_mengatur:
            return

        if not self.isMaximized():
            return

        width = self._central.width()
        height = self._central.height()

        if width <= 0 or height <= 0:
            return

        self._sedang_mengatur = True

        try:
            margin = 35

            if hasattr(self.ui, "lblHeaderTitle"):
                self.ui.lblHeaderTitle.setGeometry(
                    margin,
                    14,
                    max(350, width - 400),
                    32
                )
                self.ui.lblHeaderTitle.setStyleSheet(
                    """
                    color: #3368A0;
                    font-weight: bold;
                    font-size: 18px;
                    """
                )

            if hasattr(self.ui, "lblHeaderRole"):
                self.ui.lblHeaderRole.setGeometry(
                    width - margin - 280,
                    14,
                    280,
                    32
                )
                self.ui.lblHeaderRole.setStyleSheet(
                    """
                    color: #3368A0;
                    font-weight: bold;
                    font-size: 16px;
                    """
                )

            if hasattr(self.ui, "lineHeader"):
                self.ui.lineHeader.setGeometry(
                    margin,
                    52,
                    width - (margin * 2),
                    2
                )

            card_width = min(1120, int(width * 0.88))
            card_height = min(620, int(height * 0.82))
            card_x = int((width - card_width) / 2)
            card_y = int((height - card_height) / 2) + 20

            if hasattr(self.ui, "cardProfil"):
                self.ui.cardProfil.setGeometry(
                    card_x,
                    card_y,
                    card_width,
                    card_height
                )

            if hasattr(self.ui, "lblCardTitle"):
                self.ui.lblCardTitle.setGeometry(
                    32,
                    24,
                    card_width - 64,
                    34
                )
                self.ui.lblCardTitle.setStyleSheet(
                    """
                    color: #3368A0;
                    font-weight: bold;
                    font-size: 17px;
                    """
                )

            avatar_size = 150
            avatar_x = 55
            avatar_y = int((card_height - avatar_size) / 2) - 10

            if hasattr(self.ui, "lblAvatar"):
                self.ui.lblAvatar.setGeometry(
                    avatar_x,
                    avatar_y,
                    avatar_size,
                    avatar_size
                )

            if hasattr(self.ui, "lblBadgeRole"):
                self.ui.lblBadgeRole.setGeometry(
                    avatar_x,
                    avatar_y + avatar_size + 20,
                    avatar_size,
                    36
                )

            label_x = 270
            input_x = 460
            label_width = 170
            input_width = max(250, card_width - input_x - 55)

            row_height = 46
            row_gap = 17
            total_height = 6 * row_height + 5 * row_gap
            form_y = int((card_height - total_height) / 2) + 15

            label_names = ["lbl1", "lbl2", "lbl3", "lbl4", "lbl5", "lbl6"]
            input_names = [
                "txtNama",
                "txtUsername",
                "txtNip",
                "txtEmail",
                "txtNoTelepon",
                "txtStatus"
            ]

            for i in range(6):
                y = form_y + i * (row_height + row_gap)

                lbl_name = label_names[i]
                if hasattr(self.ui, lbl_name):
                    lbl = getattr(self.ui, lbl_name)
                    lbl.setGeometry(label_x, y, label_width, row_height)
                    lbl.setStyleSheet(
                        """
                        color: #3368A0;
                        font-weight: bold;
                        font-size: 16px;
                        """
                    )

                inp_name = input_names[i]
                if hasattr(self.ui, inp_name):
                    inp = getattr(self.ui, inp_name)
                    inp.setGeometry(input_x, y, input_width, row_height)
                    inp.setStyleSheet(
                        """
                        QLineEdit {
                            background-color: #F2EFE7;
                            color: #3368A0;
                            border: 1px solid #66A3BF;
                            border-radius: 7px;
                            padding: 8px 12px;
                            font-size: 16px;
                            font-weight: 600;
                        }
                        """
                    )

            self._sesuaikan_ukuran_tombol(True)

        finally:
            self._sedang_mengatur = False

    # =====================================================
    # KEMBALIKAN GEOMETRY ASLI
    # =====================================================
    def _kembalikan_geometry_awal(self):
        if self._sedang_mengatur:
            return

        self._sedang_mengatur = True

        try:
            for widget, geometry in self._geometry_awal.items():
                if widget is not None:
                    widget.setGeometry(geometry)

            self._sesuaikan_ukuran_tombol(False)
        finally:
            self._sedang_mengatur = False

    # =====================================================
    # RESIZE EVENT
    # =====================================================
    def resizeEvent(self, event):
        super().resizeEvent(event)

        if self.isMaximized():
            QTimer.singleShot(0, self._atur_responsif_max)
        else:
            self._kembalikan_geometry_awal()

    # =====================================================
    # WINDOW STATE EVENT
    # =====================================================
    def changeEvent(self, event):
        super().changeEvent(event)

        if event.type() == event.WindowStateChange:
            if self.isMaximized():
                QTimer.singleShot(0, self._atur_responsif_max)
            else:
                self._kembalikan_geometry_awal()

    # =====================================================
    # MENU BAR
    # =====================================================
    def _setup_menubar(self):
        semua_action = list(self.findChildren(QAction))

        if hasattr(self, "menuBar") and self.menuBar():
            semua_action.extend(self.menuBar().actions())

        for act in dict.fromkeys(semua_action):
            teks = (
                act.text()
                .lower()
                .replace("&", "")
                .strip()
            )

            if "dashboard" in teks:
                act.triggered.connect(self.buka_dashboard)
            elif "kelola akun" in teks or "akun" in teks:
                act.triggered.connect(self.buka_kelola_akun)
            elif "kelola ruang" in teks or "ruang" in teks:
                act.triggered.connect(self.buka_kelola_ruang)
            elif "pengajuan" in teks or "ajuan" in teks:
                act.triggered.connect(self.buka_pengajuan)
            elif "riwayat" in teks or "peminjaman" in teks:
                act.triggered.connect(self.buka_riwayat)
            elif "profil" in teks:
                act.triggered.connect(self.load_profil)
            elif "logout" in teks or "keluar" in teks:
                act.triggered.connect(self.logout)

    # =====================================================
    # LOAD PROFIL ADMIN
    # =====================================================
    def load_profil(self):
        id_pengguna = self.user.get("id_pengguna")
        if not id_pengguna:
            return

        conn = None
        cursor = None

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT
                    nama,
                    username,
                    nip,
                    email,
                    no_telepon,
                    status_aktif
                FROM pengguna
                WHERE id_pengguna = %s
                """,
                (id_pengguna,)
            )

            row = cursor.fetchone()

        except Exception as e:
            QMessageBox.warning(
                self,
                "Gagal Memuat Profil",
                f"Data profil gagal dimuat:\n{e}"
            )
            return

        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

        if not row:
            return

        nama, username, nip, email, no_telepon, status_aktif = row

        field_map = {
            "txtNama": str(nama or "-"),
            "txtUsername": str(username or "-"),
            "txtNip": str(nip or "-"),
            "txtEmail": str(email or "-"),
            "txtNoTelepon": str(no_telepon or "-"),
            "txtStatus": str(status_aktif or "Aktif"),
        }

        for widget_name, value in field_map.items():
            if hasattr(self.ui, widget_name):
                getattr(self.ui, widget_name).setText(value)

        if hasattr(self.ui, "lblHeaderRole"):
            nama_user = str(nama or self.user.get("nama", "Admin"))
            self.ui.lblHeaderRole.setText(f"Admin: {nama_user}")

        if hasattr(self.ui, "lblBadgeRole"):
            self.ui.lblBadgeRole.setText("Admin")

    # =====================================================
    # PINDAH HALAMAN
    # =====================================================
    def _pindah_halaman(self, controller_cls, *args):
        sebelumnya_max = self.isMaximized()

        self.win = controller_cls(*args)

        if sebelumnya_max:
            self.win.showMaximized()
        else:
            self.win.show()

        self.close()

    # =====================================================
    # NAVIGASI ADMIN
    # =====================================================
    def buka_dashboard(self):
        from controller.dashboard_admin import DashboardAdminController
        self._pindah_halaman(DashboardAdminController, self.user)

    def buka_kelola_akun(self):
        from controller.admin_kelola_akun import AdminKelolaAkunController
        self._pindah_halaman(AdminKelolaAkunController, self.user)

    def buka_kelola_ruang(self):
        from controller.admin_monitoring_ruang import AdminMonitoringRuangController
        self._pindah_halaman(AdminMonitoringRuangController, self.user)

    def buka_pengajuan(self):
        from controller.admin_monitoring_pengajuan import AdminMonitoringPengajuanController
        self._pindah_halaman(AdminMonitoringPengajuanController, self.user)

    def buka_riwayat(self):
        from controller.admin_monitoring_peminjaman import AdminMonitoringPeminjamanController
        self._pindah_halaman(AdminMonitoringPeminjamanController, self.user)

    # LOGOUT
    def logout(self):
        reply = QMessageBox.question(
            self,
            "Konfirmasi Logout",
            "Apakah Anda yakin ingin keluar dari sistem?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            from controller.login import LoginController
            self.win = LoginController()
            self.win.show()
            self.close()