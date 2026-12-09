from PyQt5.QtWidgets import QMainWindow, QWidget, QMessageBox, QLineEdit, QLabel, QFrame, QAction
from PyQt5.QtCore import Qt, QTimer, QEvent

import ui.lihat_profil_oki as _ui_form
from model.connectiondb import get_db_connection

_ui_name = next(n for n in dir(_ui_form) if n.startswith("Ui_"))
_UiClass = getattr(_ui_form, _ui_name)
_BaseClass = QMainWindow if _ui_name == "Ui_MainWindow" else QWidget


class OkiLihatProfilController(_BaseClass):
    def __init__(self, user_data):
        super().__init__()
        self.ui = _UiClass()
        self.ui.setupUi(self)

        self.user = user_data or {}
        self.win = None
        self._central = self.centralWidget() or self
        self._sedang_mengatur = False
        self._geometry_awal = {w: w.geometry() for w in self._central.findChildren(QWidget)}

        for w in self.findChildren(QLineEdit):
            w.setReadOnly(True)

        self._terapkan_gaya_profil(maximized=False)
        self._setup_menubar()
        self.load_profil()

        QTimer.singleShot(0, self._perbarui_tampilan_responsif)

    def _cari_widget(self, kandidat_nama, fallback_index=None, widget_type=None):
        for nama in kandidat_nama:
            obj = getattr(self.ui, nama, None)
            if obj is not None and (widget_type is None or isinstance(obj, widget_type)):
                return obj
        if fallback_index is not None and widget_type is not None:
            daftar = self._central.findChildren(widget_type)
            if 0 <= fallback_index < len(daftar):
                return daftar[fallback_index]
        return None

    def _terapkan_gaya_profil(self, maximized=False):
        if card := self._cari_widget(("cardProfil", "frameProfil", "frameCard", "groupBoxProfil"), widget_type=QFrame):
            card.setStyleSheet("QFrame { background-color: #FFFFFF; border: 1px solid #D8E1EB; border-radius: 12px; }")

        if lbl_title := self._cari_widget(("lblCardTitle", "lblJudulCard", "lblSubJudul"), widget_type=QLabel):
            lbl_title.setStyleSheet(f"background: transparent; border: none; color: #111827; font-weight: bold; font-size: {17 if maximized else 13}px;")

        if lbl_avatar := self._cari_widget(("lblAvatar", "lblLogo", "lblFoto"), widget_type=QLabel):
            sz = 150 if maximized else 130
            lbl_avatar.setAlignment(Qt.AlignCenter)
            lbl_avatar.setStyleSheet(f"background-color: #121358; color: #FFFFFF; font-size: {30 if maximized else 24}px; font-weight: bold; border-radius: {sz // 2}px; border: none;")

        if lbl_badge := self._cari_widget(("lblBadgeRole", "lblRoleBadge", "lblBadge"), widget_type=QLabel):
            lbl_badge.setAlignment(Qt.AlignCenter)
            lbl_badge.setStyleSheet(f"background-color: #36ADA3; color: #FFFFFF; font-weight: bold; font-size: {13 if maximized else 12}px; border-radius: {18 if maximized else 14}px; border: none;")

        input_names = ("txtNamaOrganisasi", "txtUsername", "txtPenanggungJawab", "txtNimKetua", "txtEmail", "txtNoTelepon")
        f_px, pad_v, pad_h = (15, 8, 12) if maximized else (13, 6, 10)

        for i in range(6):
            if lbl := self._cari_widget((f"lbl{i + 1}",), fallback_index=i + 4, widget_type=QLabel):
                lbl.setStyleSheet(f"background: transparent; border: none; color: #111827; font-weight: bold; font-size: {f_px}px;")
            if inp := self._cari_widget((input_names[i],), fallback_index=i, widget_type=QLineEdit):
                inp.setStyleSheet(f"QLineEdit {{ background-color: #F4F7FA; color: #111827; border: 1px solid #CBD5E1; border-radius: 7px; padding: {pad_v}px {pad_h}px; font-size: {f_px}px; font-weight: 600; }}")

    def _atur_responsif_max(self):
        if self._sedang_mengatur or not self.isMaximized():
            return
        w, h = self._central.width(), self._central.height()
        if w <= 0 or h <= 0:
            return

        self._sedang_mengatur = True
        try:
            margin = 35
            if lbl_hdr := self._cari_widget(("lblHeaderTitle", "lblJudulHeader", "lblTitle"), widget_type=QLabel):
                lbl_hdr.setGeometry(margin, 14, max(420, w - 420), 32)
                lbl_hdr.setStyleSheet("color: #36ADA3; font-weight: bold; font-size: 18px;")

            if lbl_role := self._cari_widget(("lblHeaderRole", "lblOki", "lblRoleHeader"), widget_type=QLabel):
                lbl_role.setGeometry(w - margin - 280, 14, 280, 32)
                lbl_role.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                lbl_role.setStyleSheet("color: #36ADA3; font-weight: bold; font-size: 16px;")

            if line_hdr := self._cari_widget(("lineHeader", "line", "line_header")):
                line_hdr.setGeometry(margin, 52, w - (margin * 2), 2)

            cw, ch = min(1120, int(w * 0.88)), min(620, int(h * 0.82))
            cx, cy = int((w - cw) / 2), int((h - ch) / 2) + 20

            if card := self._cari_widget(("cardProfil", "frameProfil", "frameCard", "groupBoxProfil")):
                card.setGeometry(cx, cy, cw, ch)
            if lbl_title := self._cari_widget(("lblCardTitle", "lblJudulCard", "lblSubJudul"), widget_type=QLabel):
                lbl_title.setGeometry(32, 24, cw - 64, 34)

            av_sz, av_x, av_y = 150, 65, int((ch - 150) / 2) - 10
            if lbl_avatar := self._cari_widget(("lblAvatar", "lblLogo", "lblFoto"), widget_type=QLabel):
                lbl_avatar.setGeometry(av_x, av_y, av_sz, av_sz)
            if lbl_badge := self._cari_widget(("lblBadgeRole", "lblRoleBadge", "lblBadge"), widget_type=QLabel):
                lbl_badge.setGeometry(av_x, av_y + av_sz + 20, av_sz, 36)

            lbl_x, inp_x, lbl_w, inp_w = 285, 475, 175, max(260, cw - 475 - 65)
            row_h, gap = 46, 17
            form_y = int((ch - (6 * row_h + 5 * gap)) / 2) + 15
            input_names = ("txtNamaOrganisasi", "txtUsername", "txtPenanggungJawab", "txtNimKetua", "txtEmail", "txtNoTelepon")

            for i in range(6):
                y = form_y + i * (row_h + gap)
                if lbl := self._cari_widget((f"lbl{i + 1}",), fallback_index=i + 4, widget_type=QLabel):
                    lbl.setGeometry(lbl_x, y, lbl_w, row_h)
                if inp := self._cari_widget((input_names[i],), fallback_index=i, widget_type=QLineEdit):
                    inp.setGeometry(inp_x, y, inp_w, row_h)

            self._terapkan_gaya_profil(maximized=True)
        finally:
            self._sedang_mengatur = False

    def _kembalikan_geometry_awal(self):
        if self._sedang_mengatur:
            return
        self._sedang_mengatur = True
        try:
            for widget, geo in self._geometry_awal.items():
                if widget:
                    widget.setGeometry(geo)
            self._terapkan_gaya_profil(maximized=False)
        finally:
            self._sedang_mengatur = False

    def _perbarui_tampilan_responsif(self):
        self._atur_responsif_max() if self.isMaximized() else self._kembalikan_geometry_awal()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self._perbarui_tampilan_responsif)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange:
            QTimer.singleShot(0, self._perbarui_tampilan_responsif)

    def _setup_menubar(self):
        actions = list(self.findChildren(QAction))
        if hasattr(self, "menuBar") and self.menuBar():
            actions.extend(self.menuBar().actions())

        routes = [
            (("dashboard",), self.buka_dashboard),
            (("daftar ruang",), self.buka_daftar_ruang),
            (("ajukan",), self.buka_ajukan_pinjam),
            (("riwayat",), self.buka_riwayat),
            (("jadwal",), self.buka_jadwal),
            (("profil",), self.load_profil),
            (("logout", "keluar"), self.logout),
        ]
        for act in dict.fromkeys(actions):
            teks = act.text().lower().replace("&", "").strip()
            for keys, slot in routes:
                if any(k in teks for k in keys):
                    act.triggered.connect(slot)
                    break

    def load_profil(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT nama_organisasi, username, nama, nim_ketua, email, no_telepon FROM pengguna WHERE id_pengguna = %s",
            (self.user.get("id_pengguna"),)
        )
        row = cursor.fetchone()
        conn.close()
        if not row:
            return

        nama_org, username, nama_pj, nim_ketua, email, no_telepon = row
        if hasattr(self.ui, "lblHeaderRole"):
            self.ui.lblHeaderRole.setText(f"OKI: {nama_org or nama_pj or 'OKI'}")

        fields = (
            ("txtNamaOrganisasi", nama_org),
            ("txtUsername", username),
            ("txtPenanggungJawab", nama_pj),
            ("txtNimKetua", nim_ketua),
            ("txtEmail", email),
            ("txtNoTelepon", no_telepon),
        )
        for attr, val in fields:
            if hasattr(self.ui, attr):
                getattr(self.ui, attr).setText(str(val or "-"))

    def _pindah_halaman(self, controller_cls):
        sedang_max = self.isMaximized()
        geo_norm = self.normalGeometry()
        self.win = controller_cls(self.user)

        if sedang_max:
            self.win.showMaximized()
            for delay in (0, 80, 180):
                for m in ("_perbarui_layout_tabel", "_atur_responsif_max"):
                    if hasattr(self.win, m):
                        QTimer.singleShot(delay, getattr(self.win, m))
                        break
        else:
            if geo_norm.isValid() and not geo_norm.isEmpty():
                self.win.setGeometry(geo_norm)
            self.win.show()

        self.win.raise_()
        self.win.activateWindow()
        self.close()

    def buka_dashboard(self):
        from controller.dashboard_oki import DashboardOKIController
        self._pindah_halaman(DashboardOKIController)

    def buka_daftar_ruang(self):
        from controller.oki_lihat_ruang import OkiLihatRuangController
        self._pindah_halaman(OkiLihatRuangController)

    def buka_ajukan_pinjam(self):
        from controller.oki_ajukan_peminjaman import OkiAjukanPeminjamanController
        self._pindah_halaman(OkiAjukanPeminjamanController)

    def buka_riwayat(self):
        from controller.oki_riwayat_pengajuan import OkiRiwayatPengajuanController
        self._pindah_halaman(OkiRiwayatPengajuanController)

    def buka_jadwal(self):
        from controller.oki_jadwal_disetujui import OKIJadwalDisetujuiController
        self._pindah_halaman(OKIJadwalDisetujuiController)

    def logout(self):
        if QMessageBox.question(self, "Konfirmasi Logout", "Apakah Anda yakin ingin keluar dari sistem?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            from controller.login import LoginController
            self.win = LoginController()
            self.win.show()
            self.close()


OkiProfilController = OkiLihatProfilController