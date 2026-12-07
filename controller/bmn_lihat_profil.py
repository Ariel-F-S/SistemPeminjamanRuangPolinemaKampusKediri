
from PyQt5.QtWidgets import (
    QMainWindow,
    QWidget,
    QMessageBox,
    QLineEdit,
    QAction
)
from PyQt5.QtCore import Qt, QTimer

import ui.lihat_profil_bmn as _ui_form
from model.connectiondb import get_db_connection


# =========================================================
# MENENTUKAN CLASS UI
# =========================================================
_ui_name = [
    n for n in dir(_ui_form)
    if n.startswith("Ui_")
][0]

_UiClass = getattr(_ui_form, _ui_name)

_BaseClass = (
    QMainWindow
    if _ui_name == "Ui_MainWindow"
    else QWidget
)


class BmnLihatProfilController(_BaseClass):

    def __init__(self, user_data):
        super().__init__()

        self.ui = _UiClass()
        self.ui.setupUi(self)

        self.user = user_data
        self.win = None

        # =================================================
        # CENTRAL WIDGET
        # =================================================
        self._central = self.centralWidget()

        if self._central is None:
            self._central = self

        # =================================================
        # SIMPAN GEOMETRY DAN STYLE ASLI UI DESIGNER
        # =================================================
        self._geometry_awal = {}
        self._style_awal = {}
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

    # =====================================================
    # SIMPAN GEOMETRY ASLI UI DESIGNER
    # =====================================================
    def _simpan_geometry_awal(self):

        self._geometry_awal.clear()
        self._style_awal.clear()

        for widget in self._central.findChildren(QWidget):

            self._geometry_awal[widget] = widget.geometry()
            self._style_awal[widget] = widget.styleSheet()

    # =====================================================
    # RESPONSIVE MAXIMIZED
    # CARD PROFIL KOMPAK SEPERTI ADMIN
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

            # =================================================
            # HEADER
            # =================================================
            margin = 30

            self.ui.lblHeaderTitle.setGeometry(
                margin,
                18,
                max(350, width - 400),
                32
            )

            self.ui.lblHeaderRole.setGeometry(
                width - margin - 280,
                18,
                280,
                32
            )

            self.ui.lineHeader.setGeometry(
                margin,
                58,
                width - (margin * 2),
                2
            )

            # =================================================
            # CARD PROFIL
            # UKURAN DIBUAT KOMPAK DAN CENTER
            # =================================================
            card_width = min(
                1000,
                int(width * 0.62)
            )

            card_height = min(
                560,
                int(height * 0.72)
            )

            # Batas ukuran agar tetap nyaman di layar kecil
            card_width = max(
                850,
                min(card_width, width - 60)
            )

            card_height = max(
                500,
                min(card_height, height - 100)
            )

            card_x = int(
                (width - card_width) / 2
            )

            card_y = int(
                (height - card_height) / 2
            ) + 15

            self.ui.cardProfil.setGeometry(
                card_x,
                card_y,
                card_width,
                card_height
            )

            # =================================================
            # JUDUL CARD
            # =================================================
            self.ui.lblCardTitle.setGeometry(
                28,
                24,
                card_width - 56,
                32
            )

            # =================================================
            # AVATAR BMN
            # =================================================
            avatar_size = 130

            avatar_x = 48

            avatar_y = int(
                (card_height - avatar_size) / 2
            ) - 15

            self.ui.lblAvatar.setGeometry(
                avatar_x,
                avatar_y,
                avatar_size,
                avatar_size
            )

            # =================================================
            # BADGE ROLE
            # =================================================
            self.ui.lblBadgeRole.setGeometry(
                avatar_x,
                avatar_y + avatar_size + 18,
                avatar_size,
                34
            )

            # =================================================
            # FORM PROFIL
            # =================================================
            label_x = 230
            input_x = 395

            label_width = 150

            input_width = card_width - input_x - 45

            row_height = 40
            row_gap = 14

            total_height = (
                6 * row_height
                + 5 * row_gap
            )

            form_y = int(
                (card_height - total_height) / 2
            ) + 10

            labels = [
                self.ui.lbl1,
                self.ui.lbl2,
                self.ui.lbl3,
                self.ui.lbl4,
                self.ui.lbl5,
                self.ui.lbl6
            ]

            inputs = [
                self.ui.txtNama,
                self.ui.txtUsername,
                self.ui.txtNip,
                self.ui.txtEmail,
                self.ui.txtNoTelepon,
                self.ui.txtStatus
            ]

            for i in range(6):

                y = form_y + i * (
                    row_height + row_gap
                )

                labels[i].setGeometry(
                    label_x,
                    y,
                    label_width,
                    row_height
                )

                inputs[i].setGeometry(
                    input_x,
                    y,
                    input_width,
                    row_height
                )

            # =================================================
            # FONT HEADER
            # =================================================
            self.ui.lblHeaderTitle.setStyleSheet(
                """
                color: #3368A0;
                font-weight: bold;
                font-size: 18px;
                """
            )

            self.ui.lblHeaderRole.setStyleSheet(
                """
                color: #3368A0;
                font-weight: bold;
                font-size: 15px;
                """
            )

            # =================================================
            # FONT JUDUL CARD
            # =================================================
            self.ui.lblCardTitle.setStyleSheet(
                """
                color: #3368A0;
                font-weight: bold;
                font-size: 16px;
                """
            )

            # =================================================
            # FONT LABEL
            # =================================================
            for label in labels:

                label.setStyleSheet(
                    """
                    color: #3368A0;
                    font-weight: bold;
                    font-size: 13px;
                    """
                )

            # =================================================
            # FONT INPUT
            # =================================================
            for line_edit in inputs:

                line_edit.setStyleSheet(
                    """
                    QLineEdit {
                        background-color: #F2EFE7;
                        color: #3368A0;
                        border: 1px solid #66A3BF;
                        border-radius: 7px;
                        padding: 6px 10px;
                        font-size: 13px;
                        font-weight: 600;
                    }
                    """
                )

        finally:
            self._sedang_mengatur = False

    # =====================================================
    # KEMBALIKAN GEOMETRY DAN STYLE ASLI
    # =====================================================
    def _kembalikan_geometry_awal(self):

        if self._sedang_mengatur:
            return

        self._sedang_mengatur = True

        try:

            for widget, geometry in self._geometry_awal.items():

                if widget is not None:
                    widget.setGeometry(geometry)

            for widget, style in self._style_awal.items():

                if widget is not None:
                    widget.setStyleSheet(style)

        finally:
            self._sedang_mengatur = False

    # =====================================================
    # RESIZE EVENT
    # =====================================================
    def resizeEvent(self, event):

        super().resizeEvent(event)

        if self.isMaximized():

            QTimer.singleShot(
                0,
                self._atur_responsif_max
            )

        else:
            self._kembalikan_geometry_awal()

    # =====================================================
    # WINDOW STATE EVENT
    # =====================================================
    def changeEvent(self, event):

        super().changeEvent(event)

        if event.type() == event.WindowStateChange:

            if self.isMaximized():

                QTimer.singleShot(
                    0,
                    self._atur_responsif_max
                )

            else:
                self._kembalikan_geometry_awal()

    # =====================================================
    # MENU BAR
    # =====================================================
    def _setup_menubar(self):

        semua_action = list(
            self.findChildren(QAction)
        )

        if hasattr(self, "menuBar") and self.menuBar():

            semua_action.extend(
                self.menuBar().actions()
            )

        for act in dict.fromkeys(semua_action):

            teks = (
                act.text()
                .lower()
                .replace("&", "")
                .strip()
            )

            if "dashboard" in teks:

                act.triggered.connect(
                    self.buka_dashboard
                )

            elif "kelola ruang" in teks:

                act.triggered.connect(
                    self.buka_kelola_ruang
                )

            elif "pengajuan" in teks or "ajuan" in teks:

                act.triggered.connect(
                    self.buka_pengajuan
                )

            elif "riwayat" in teks or "peminjaman" in teks:

                act.triggered.connect(
                    self.buka_riwayat
                )

            elif "profil" in teks:

                act.triggered.connect(
                    self.load_profil
                )

            elif "logout" in teks or "keluar" in teks:

                act.triggered.connect(
                    self.logout
                )

    # =====================================================
    # LOAD PROFIL BMN
    # =====================================================
    def load_profil(self):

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
                (self.user["id_pengguna"],)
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

        (
            nama,
            username,
            nip,
            email,
            no_telepon,
            status_aktif
        ) = row

        self.ui.txtNama.setText(
            str(nama or "-")
        )

        self.ui.txtUsername.setText(
            str(username or "-")
        )

        self.ui.txtNip.setText(
            str(nip or "-")
        )

        self.ui.txtEmail.setText(
            str(email or "-")
        )

        self.ui.txtNoTelepon.setText(
            str(no_telepon or "-")
        )

        self.ui.txtStatus.setText(
            str(status_aktif or "Aktif")
        )

        # =================================================
        # HEADER ROLE
        # =================================================
        if hasattr(self.ui, "lblHeaderRole"):

            self.ui.lblHeaderRole.setText(
                f"BMN: {nama or self.user.get('nama', 'Petugas BMN')}"
            )

        # =================================================
        # BADGE ROLE
        # =================================================
        if hasattr(self.ui, "lblBadgeRole"):

            self.ui.lblBadgeRole.setText("Role: BMN")

    # =====================================================
    # PINDAH HALAMAN
    # =====================================================
    def _pindah_halaman(self, controller):

        sebelumnya_max = self.isMaximized()

        self.win = controller
        self.win.show()

        if sebelumnya_max:
            self.win.showMaximized()

        self.close()

    # =====================================================
    # DASHBOARD BMN
    # =====================================================
    def buka_dashboard(self):

        from controller.dashboard_bmn import (
            DashboardBMNController
        )

        self._pindah_halaman(
            DashboardBMNController(self.user)
        )

    # =====================================================
    # KELOLA RUANG
    # =====================================================
    def buka_kelola_ruang(self):

        from controller.bmn_kelola_ruang import (
            BmnKelolaRuangController
        )

        self._pindah_halaman(
            BmnKelolaRuangController(self.user)
        )

    # =====================================================
    # PENGAJUAN
    # =====================================================
    def buka_pengajuan(self):

        from controller.bmn_kelola_pengajuan import (
            BmnKelolaPengajuanController
        )

        self._pindah_halaman(
            BmnKelolaPengajuanController(self.user)
        )

    # =====================================================
    # RIWAYAT
    # =====================================================
    def buka_riwayat(self):

        from controller.bmn_riwayat_peminjaman import (
            BmnRiwayatPeminjamanController
        )

        self._pindah_halaman(
            BmnRiwayatPeminjamanController(self.user)
        )

    # =====================================================
    # LOGOUT
    # =====================================================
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
