from PyQt5.QtWidgets import (
    QMainWindow,
    QWidget,
    QMessageBox,
    QLineEdit,
    QLabel,
    QFrame,
    QAction
)
from PyQt5.QtCore import Qt, QTimer
import ui.lihat_profil_oki as _ui_form
from model.connectiondb import get_db_connection

_ui_name = [n for n in dir(_ui_form) if n.startswith("Ui_")][0]
_UiClass = getattr(_ui_form, _ui_name)
_BaseClass = QMainWindow if _ui_name == "Ui_MainWindow" else QWidget


class OkiLihatProfilController(_BaseClass):
    def __init__(self, user_data):
        super().__init__()
        self.ui = _UiClass()
        self.ui.setupUi(self)
        self.user = user_data or {}
        self.win = None

        self._central = self.centralWidget()
        if self._central is None:
            self._central = self

        self._geometry_awal = {}
        self._sedang_mengatur = False

        self._simpan_geometry_awal()

        for w in self.findChildren(QLineEdit):
            w.setReadOnly(True)

        self._terapkan_gaya_profil(maximized=False)
        self._setup_menubar()
        self.load_profil()

        QTimer.singleShot(0, self._perbarui_tampilan_responsif)

    def _simpan_geometry_awal(self):
        self._geometry_awal.clear()

        for widget in self._central.findChildren(QWidget):
            self._geometry_awal[widget] = widget.geometry()

    def _cari_widget(self, kandidat_nama, fallback_index=None, widget_type=None):
        for nama in kandidat_nama:
            if hasattr(self.ui, nama):
                obj = getattr(self.ui, nama)
                if widget_type is None or isinstance(obj, widget_type):
                    return obj

        if fallback_index is not None and widget_type is not None:
            daftar = self._central.findChildren(widget_type)
            if 0 <= fallback_index < len(daftar):
                return daftar[fallback_index]

        return None

    def _terapkan_gaya_profil(self, maximized=False):
        card_profil = self._cari_widget(
            ["cardProfil", "frameProfil", "frameCard", "groupBoxProfil"],
            widget_type=QFrame
        )
        if card_profil is not None:
            card_profil.setStyleSheet(
                """
                QFrame {
                    background-color: #FFFFFF;
                    border: 1px solid #D8E1EB;
                    border-radius: 12px;
                }
                """
            )

        lbl_card_title = self._cari_widget(
            ["lblCardTitle", "lblJudulCard", "lblSubJudul"],
            widget_type=QLabel
        )
        if lbl_card_title is not None:
            font_px = 17 if maximized else 13
            lbl_card_title.setStyleSheet(
                f"""
                background-color: transparent;
                border: none;
                color: #111827;
                font-weight: bold;
                font-size: {font_px}px;
                """
            )

        lbl_avatar = self._cari_widget(
            ["lblAvatar", "lblLogo", "lblFoto"],
            widget_type=QLabel
        )
        if lbl_avatar is not None:
            size_px = 150 if maximized else 130
            radius_px = size_px // 2
            font_px = 30 if maximized else 24
            lbl_avatar.setAlignment(Qt.AlignCenter)
            lbl_avatar.setStyleSheet(
                f"""
                background-color: #121358;
                color: #FFFFFF;
                font-size: {font_px}px;
                font-weight: bold;
                border-radius: {radius_px}px;
                border: none;
                """
            )

        lbl_badge = self._cari_widget(
            ["lblBadgeRole", "lblRoleBadge", "lblBadge"],
            widget_type=QLabel
        )
        if lbl_badge is not None:
            radius_px = 18 if maximized else 14
            font_px = 13 if maximized else 12
            lbl_badge.setAlignment(Qt.AlignCenter)
            lbl_badge.setStyleSheet(
                f"""
                background-color: #36ADA3;
                color: #FFFFFF;
                font-weight: bold;
                font-size: {font_px}px;
                border-radius: {radius_px}px;
                border: none;
                """
            )

        label_names = ["lbl1", "lbl2", "lbl3", "lbl4", "lbl5", "lbl6"]
        input_names = [
            "txtNamaOrganisasi",
            "txtUsername",
            "txtPenanggungJawab",
            "txtNimKetua",
            "txtEmail",
            "txtNoTelepon"
        ]

        label_font_px = 15 if maximized else 13
        input_font_px = 15 if maximized else 13
        pad_v = 8 if maximized else 6
        pad_h = 12 if maximized else 10

        for i in range(6):
            lbl = self._cari_widget(
                [label_names[i]],
                fallback_index=i + 4,
                widget_type=QLabel
            )
            if lbl is not None:
                lbl.setStyleSheet(
                    f"""
                    background-color: transparent;
                    border: none;
                    color: #111827;
                    font-weight: bold;
                    font-size: {label_font_px}px;
                    """
                )

            inp = self._cari_widget(
                [input_names[i]],
                fallback_index=i,
                widget_type=QLineEdit
            )
            if inp is not None:
                inp.setStyleSheet(
                    f"""
                    QLineEdit {{
                        background-color: #F4F7FA;
                        color: #111827;
                        border: 1px solid #CBD5E1;
                        border-radius: 7px;
                        padding: {pad_v}px {pad_h}px;
                        font-size: {input_font_px}px;
                        font-weight: 600;
                    }}
                    """
                )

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

            lbl_header_title = self._cari_widget(
                ["lblHeaderTitle", "lblJudulHeader", "lblTitle"],
                widget_type=QLabel
            )
            if lbl_header_title is not None:
                lbl_header_title.setGeometry(
                    margin,
                    14,
                    max(420, width - 420),
                    32
                )
                lbl_header_title.setStyleSheet(
                    """
                    color: #36ADA3;
                    font-weight: bold;
                    font-size: 18px;
                    """
                )

            lbl_header_role = self._cari_widget(
                ["lblHeaderRole", "lblOki", "lblRoleHeader"],
                widget_type=QLabel
            )
            if lbl_header_role is not None:
                lbl_header_role.setGeometry(
                    width - margin - 280,
                    14,
                    280,
                    32
                )
                lbl_header_role.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                lbl_header_role.setStyleSheet(
                    """
                    color: #36ADA3;
                    font-weight: bold;
                    font-size: 16px;
                    """
                )

            line_header = self._cari_widget(
                ["lineHeader", "line", "line_header"]
            )
            if line_header is not None:
                line_header.setGeometry(
                    margin,
                    52,
                    width - (margin * 2),
                    2
                )

            card_width = min(1120, int(width * 0.88))
            card_height = min(620, int(height * 0.82))
            card_x = int((width - card_width) / 2)
            card_y = int((height - card_height) / 2) + 20

            card_profil = self._cari_widget(
                ["cardProfil", "frameProfil", "frameCard", "groupBoxProfil"]
            )
            if card_profil is not None:
                card_profil.setGeometry(
                    card_x,
                    card_y,
                    card_width,
                    card_height
                )

            lbl_card_title = self._cari_widget(
                ["lblCardTitle", "lblJudulCard", "lblSubJudul"],
                widget_type=QLabel
            )
            if lbl_card_title is not None:
                lbl_card_title.setGeometry(
                    32,
                    24,
                    card_width - 64,
                    34
                )

            avatar_size = 150
            avatar_x = 65
            avatar_y = int((card_height - avatar_size) / 2) - 10

            lbl_avatar = self._cari_widget(
                ["lblAvatar", "lblLogo", "lblFoto"],
                widget_type=QLabel
            )
            if lbl_avatar is not None:
                lbl_avatar.setGeometry(
                    avatar_x,
                    avatar_y,
                    avatar_size,
                    avatar_size
                )

            lbl_badge = self._cari_widget(
                ["lblBadgeRole", "lblRoleBadge", "lblBadge"],
                widget_type=QLabel
            )
            if lbl_badge is not None:
                lbl_badge.setGeometry(
                    avatar_x,
                    avatar_y + avatar_size + 20,
                    avatar_size,
                    36
                )

            label_x = 285
            input_x = 475
            label_width = 175
            input_width = max(260, card_width - input_x - 65)

            row_height = 46
            row_gap = 17
            total_height = 6 * row_height + 5 * row_gap
            form_y = int((card_height - total_height) / 2) + 15

            label_names = ["lbl1", "lbl2", "lbl3", "lbl4", "lbl5", "lbl6"]
            input_names = [
                "txtNamaOrganisasi",
                "txtUsername",
                "txtPenanggungJawab",
                "txtNimKetua",
                "txtEmail",
                "txtNoTelepon"
            ]

            for i in range(6):
                y = form_y + i * (row_height + row_gap)

                lbl = self._cari_widget(
                    [label_names[i]],
                    fallback_index=i + 4,
                    widget_type=QLabel
                )
                if lbl is not None:
                    lbl.setGeometry(label_x, y, label_width, row_height)

                inp = self._cari_widget(
                    [input_names[i]],
                    fallback_index=i,
                    widget_type=QLineEdit
                )
                if inp is not None:
                    inp.setGeometry(input_x, y, input_width, row_height)

            self._terapkan_gaya_profil(maximized=True)

        finally:
            self._sedang_mengatur = False

    def _kembalikan_geometry_awal(self):
        if self._sedang_mengatur:
            return

        self._sedang_mengatur = True

        try:
            for widget, geometry in self._geometry_awal.items():
                if widget is not None:
                    widget.setGeometry(geometry)
            self._terapkan_gaya_profil(maximized=False)
        finally:
            self._sedang_mengatur = False

    def _perbarui_tampilan_responsif(self):
        if self.isMaximized():
            self._atur_responsif_max()
        else:
            self._kembalikan_geometry_awal()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self._perbarui_tampilan_responsif)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == event.WindowStateChange:
            QTimer.singleShot(0, self._perbarui_tampilan_responsif)

    def _setup_menubar(self):
        semua_action = list(self.findChildren(QAction))
        if hasattr(self, "menuBar") and self.menuBar():
            semua_action.extend(self.menuBar().actions())

        for act in dict.fromkeys(semua_action):
            teks = act.text().lower().replace("&", "").strip()
            if "dashboard" in teks:
                act.triggered.connect(self.buka_dashboard)
            elif "daftar ruang" in teks:
                act.triggered.connect(self.buka_daftar_ruang)
            elif "ajukan" in teks:
                act.triggered.connect(self.buka_ajukan_pinjam)
            elif "riwayat" in teks:
                act.triggered.connect(self.buka_riwayat)
            elif "jadwal" in teks:
                act.triggered.connect(self.buka_jadwal)
            elif "profil" in teks:
                act.triggered.connect(self.load_profil)
            elif "logout" in teks or "keluar" in teks:
                act.triggered.connect(self.logout)

    def load_profil(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT nama_organisasi, username, nama, nim_ketua, email, no_telepon
            FROM pengguna
            WHERE id_pengguna = %s
            """,
            (self.user.get("id_pengguna"),)
        )
        row = cursor.fetchone()
        conn.close()

        if not row:
            return

        nama_org, username, nama_pj, nim_ketua, email, no_telepon = row
        if hasattr(self.ui, "lblHeaderRole"):
            self.ui.lblHeaderRole.setText(f"OKI: {nama_org or nama_pj or 'OKI'}")
        if hasattr(self.ui, "txtNamaOrganisasi"):
            self.ui.txtNamaOrganisasi.setText(str(nama_org or "-"))
        if hasattr(self.ui, "txtUsername"):
            self.ui.txtUsername.setText(str(username or "-"))
        if hasattr(self.ui, "txtPenanggungJawab"):
            self.ui.txtPenanggungJawab.setText(str(nama_pj or "-"))
        if hasattr(self.ui, "txtNimKetua"):
            self.ui.txtNimKetua.setText(str(nim_ketua or "-"))
        if hasattr(self.ui, "txtEmail"):
            self.ui.txtEmail.setText(str(email or "-"))
        if hasattr(self.ui, "txtNoTelepon"):
            self.ui.txtNoTelepon.setText(str(no_telepon or "-"))

    def _pindah_halaman(self, controller_baru):
        sedang_max = self.isMaximized()
        geometri_normal = self.normalGeometry()

        self.win = controller_baru

        if sedang_max:
            self.win.showMaximized()
            if hasattr(self.win, "_perbarui_layout_tabel"):
                QTimer.singleShot(0, self.win._perbarui_layout_tabel)
                QTimer.singleShot(80, self.win._perbarui_layout_tabel)
                QTimer.singleShot(180, self.win._perbarui_layout_tabel)
            elif hasattr(self.win, "_atur_responsif_max"):
                QTimer.singleShot(0, self.win._atur_responsif_max)
                QTimer.singleShot(80, self.win._atur_responsif_max)
                QTimer.singleShot(180, self.win._atur_responsif_max)
        else:
            if geometri_normal.isValid() and not geometri_normal.isEmpty():
                self.win.setGeometry(geometri_normal)
            self.win.show()

        self.win.raise_()
        self.win.activateWindow()
        self.close()

    def buka_dashboard(self):
        from controller.dashboard_oki import DashboardOKIController
        self._pindah_halaman(DashboardOKIController(self.user))

    def buka_daftar_ruang(self):
        from controller.oki_lihat_ruang import OkiLihatRuangController
        self._pindah_halaman(OkiLihatRuangController(self.user))

    def buka_ajukan_pinjam(self):
        from controller.oki_ajukan_peminjaman import OkiAjukanPeminjamanController
        self._pindah_halaman(OkiAjukanPeminjamanController(self.user))

    def buka_riwayat(self):
        from controller.oki_riwayat_pengajuan import OkiRiwayatPengajuanController
        self._pindah_halaman(OkiRiwayatPengajuanController(self.user))

    def buka_jadwal(self):
        from controller.oki_jadwal_disetujui import OKIJadwalDisetujuiController
        self._pindah_halaman(OKIJadwalDisetujuiController(self.user))

    def logout(self):
        reply = QMessageBox.question(
            self, "Konfirmasi Logout", "Apakah Anda yakin ingin keluar dari sistem?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            from controller.login import LoginController
            self.win = LoginController()
            self.win.show()
            self.close()


OkiProfilController = OkiLihatProfilController