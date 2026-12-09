from PyQt5.QtWidgets import QMainWindow, QWidget, QMessageBox, QLineEdit, QAction
from PyQt5.QtCore import QTimer

import ui.lihat_profil_bmn as _ui_form
from model.connectiondb import get_db_connection

_ui_name = next(n for n in dir(_ui_form) if n.startswith("Ui_"))
_UiClass = getattr(_ui_form, _ui_name)
_BaseClass = QMainWindow if _ui_name == "Ui_MainWindow" else QWidget


class BmnLihatProfilController(_BaseClass):
    def __init__(self, user_data):
        super().__init__()
        self.ui = _UiClass()
        self.ui.setupUi(self)

        self.user = user_data or {}
        self.win = None
        self._central = self.centralWidget() or self
        self._sedang_mengatur = False

        # Simpan geometry asli UI Designer
        self._geometry_awal = {w: w.geometry() for w in self._central.findChildren(QWidget)}

        for w in self.findChildren(QLineEdit):
            w.setReadOnly(True)

        self._setup_menubar()
        self.load_profil()

    def _atur_responsif_max(self):
        if self._sedang_mengatur:
            return
        if not self.isMaximized():
            return self._kembalikan_geometry_awal()

        width, height = self._central.width(), self._central.height()
        if width <= 0 or height <= 0:
            return

        self._sedang_mengatur = True
        try:
            margin = 30
            self.ui.lblHeaderTitle.setGeometry(margin, 18, max(350, width - 350), 32)
            self.ui.lblHeaderRole.setGeometry(width - margin - 300, 18, 300, 32)
            self.ui.lineHeader.setGeometry(margin, 58, width - (margin * 2), 2)

            card_w = max(850, min(1000, int(width * 0.62), width - 60))
            card_h = max(500, min(560, int(height * 0.72), height - 100))
            self.ui.cardProfil.setGeometry((width - card_w) // 2, (height - card_h) // 2 + 15, card_w, card_h)
            self.ui.lblCardTitle.setGeometry(28, 24, card_w - 56, 32)

            av_sz, av_x, av_y = 130, 48, (card_h - 130) // 2 - 15
            self.ui.lblAvatar.setGeometry(av_x, av_y, av_sz, av_sz)
            self.ui.lblBadgeRole.setGeometry(av_x, av_y + av_sz + 18, av_sz, 34)

            lbl_x, inp_x, lbl_w = 230, 395, 150
            inp_w = card_w - inp_x - 45
            row_h, row_gap = 40, 14
            form_y = (card_h - (6 * row_h + 5 * row_gap)) // 2 + 10

            labels = (self.ui.lbl1, self.ui.lbl2, self.ui.lbl3, self.ui.lbl4, self.ui.lbl5, self.ui.lbl6)
            inputs = (self.ui.txtNama, self.ui.txtUsername, self.ui.txtNip, self.ui.txtEmail, self.ui.txtNoTelepon, self.ui.txtStatus)

            for i, (lbl, inp) in enumerate(zip(labels, inputs)):
                y = form_y + i * (row_h + row_gap)
                lbl.setGeometry(lbl_x, y, lbl_w, row_h)
                inp.setGeometry(inp_x, y, inp_w, row_h)
        finally:
            self._sedang_mengatur = False

    def _kembalikan_geometry_awal(self):
        if self._sedang_mengatur:
            return
        self._sedang_mengatur = True
        try:
            for widget, geo in self._geometry_awal.items():
                if widget is not None:
                    widget.setGeometry(geo)
        finally:
            self._sedang_mengatur = False

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.isMaximized():
            QTimer.singleShot(0, self._atur_responsif_max)
        else:
            self._kembalikan_geometry_awal()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == event.WindowStateChange:
            if self.isMaximized():
                for delay in (0, 80):
                    QTimer.singleShot(delay, self._atur_responsif_max)
            else:
                self._kembalikan_geometry_awal()

    def _setup_menubar(self):
        actions = list(self.findChildren(QAction))
        if hasattr(self, "menuBar") and self.menuBar():
            actions.extend(self.menuBar().actions())

        routes = [
            (("dashboard",), self.buka_dashboard),
            (("kelola ruang",), self.buka_kelola_ruang),
            (("pengajuan", "ajuan"), self.buka_pengajuan),
            (("riwayat", "peminjaman"), self.buka_riwayat),
            (("profil",), self.load_profil),
            (("logout", "keluar"), self.logout),
        ]
        for act in dict.fromkeys(actions):
            if not isinstance(act, QAction):
                continue
            teks = act.text().lower().replace("&", "").strip()
            for keys, slot in routes:
                if any(k in teks for k in keys):
                    act.triggered.connect(slot)
                    break

    def load_profil(self):
        conn = cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT nama, username, nip, email, no_telepon, status_aktif "
                "FROM pengguna WHERE id_pengguna = %s",
                (self.user.get("id_pengguna"),),
            )
            row = cursor.fetchone()
        except Exception as e:
            return QMessageBox.warning(self, "Gagal Memuat Profil", f"Data profil gagal dimuat:\n{e}")
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

        if not row:
            return

        nama, username, nip, email, no_telepon, status_aktif = row
        fields = [
            (self.ui.txtNama, nama or "-"),
            (self.ui.txtUsername, username or "-"),
            (self.ui.txtNip, nip or "-"),
            (self.ui.txtEmail, email or "-"),
            (self.ui.txtNoTelepon, no_telepon or "-"),
            (self.ui.txtStatus, status_aktif or "Aktif"),
        ]
        for widget, val in fields:
            widget.setText(str(val))

        if hasattr(self.ui, "lblHeaderRole"):
            self.ui.lblHeaderRole.setText(f"BMN: {nama or self.user.get('nama', 'Petugas BMN')}")
        if hasattr(self.ui, "lblBadgeRole"):
            self.ui.lblBadgeRole.setText("Role: BMN")

    def _pindah_halaman(self, controller_cls):
        sebelumnya_max = self.isMaximized()
        geometri_normal = self.normalGeometry()
        self.win = controller_cls(self.user)

        if sebelumnya_max:
            self.win.showMaximized()
            for delay in (0, 80, 180):
                for method in ("_atur_responsif_max", "_sesuaikan_ukuran_window", "_perbarui_layout_tabel"):
                    if hasattr(self.win, method):
                        QTimer.singleShot(delay, getattr(self.win, method))
                        break
        else:
            if geometri_normal.isValid() and not geometri_normal.isEmpty():
                self.win.setGeometry(geometri_normal)
            self.win.show()

        self.win.raise_()
        self.win.activateWindow()
        self.close()

    def buka_dashboard(self):
        from controller.dashboard_bmn import DashboardBMNController
        self._pindah_halaman(DashboardBMNController)

    def buka_kelola_ruang(self):
        from controller.bmn_kelola_ruang import BmnKelolaRuangController
        self._pindah_halaman(BmnKelolaRuangController)

    def buka_pengajuan(self):
        from controller.bmn_kelola_pengajuan import BmnKelolaPengajuanController
        self._pindah_halaman(BmnKelolaPengajuanController)

    def buka_riwayat(self):
        from controller.bmn_riwayat_peminjaman import BmnRiwayatPeminjamanController
        self._pindah_halaman(BmnRiwayatPeminjamanController)

    def logout(self):
        reply = QMessageBox.question(
            self, "Konfirmasi Logout", "Apakah Anda yakin ingin keluar dari sistem?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            from controller.login import LoginController
            self.win = LoginController()
            self.win.show()
            self.close()