from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QMessageBox,
    QLineEdit, QPushButton, QAction
)
from PyQt5.QtCore import QTimer, QSize

try:
    import ui.lihat_profil_admin as _ui_form
except ImportError:
    import ui.lihat_profil_bmn as _ui_form

from model.connectiondb import get_db_connection

_ui_name = next((n for n in dir(_ui_form) if n.startswith("Ui_")), None)
if not _ui_name:
    raise ImportError(f"Tidak ditemukan class Ui_* pada modul {_ui_form.__name__}")

_UiClass = getattr(_ui_form, _ui_name)
_BaseClass = QMainWindow if _ui_name == "Ui_MainWindow" else QWidget


class AdminLihatProfilController(_BaseClass):
    def __init__(self, user_data=None):
        super().__init__()
        self.ui = _UiClass()
        self.ui.setupUi(self)

        self.user = user_data if isinstance(user_data, dict) else {}
        self.win = None
        self._central = self.centralWidget() or self
        self._sedang_mengatur = False

        # Simpan geometry & style asli UI Designer
        self._state_awal = {
            w: (w.geometry(), w.styleSheet() or "")
            for w in self._central.findChildren(QWidget)
        }

        for w in self.findChildren(QLineEdit):
            w.setReadOnly(True)

        self._setup_menubar()
        self.load_profil()
        self._sesuaikan_ukuran_tombol(self.isMaximized())

    def _set_pos(self, attr_name, x, y, w, h):
        widget = getattr(self.ui, attr_name, None)
        if widget:
            widget.setGeometry(x, y, w, h)

    def _sesuaikan_ukuran_tombol(self, is_max: bool):
        buttons = self._central.findChildren(QPushButton)
        if not buttons:
            return

        min_h, font_pt, icon_sz, pad_x = (44, 11, 20, 18) if is_max else (36, 10, 16, 12)
        for btn in buttons:
            geo, base_qss = self._state_awal.get(btn, (None, ""))
            base_w = geo.width() if geo else max(btn.width(), btn.minimumWidth())

            btn.setMinimumSize(int(base_w * 1.25) if is_max else base_w, min_h)
            btn.setMaximumHeight(max(min_h, btn.maximumHeight()))
            btn.setIconSize(QSize(icon_sz, icon_sz))

            font = btn.font()
            font.setPointSize(font_pt)
            btn.setFont(font)
            btn.setStyleSheet(base_qss or f"padding: 4px {pad_x}px;")

    def _atur_responsif_max(self):
        if self._sedang_mengatur or not self.isMaximized():
            return

        width, height = self._central.width(), self._central.height()
        if width <= 0 or height <= 0:
            return

        self._sedang_mengatur = True
        try:
            margin = 35
            self._set_pos("lblHeaderTitle", margin, 14, max(350, width - 400), 32)
            self._set_pos("lblHeaderRole", width - margin - 280, 14, 280, 32)
            self._set_pos("lineHeader", margin, 52, width - (margin * 2), 2)

            card_w = min(1120, int(width * 0.88))
            card_h = min(620, int(height * 0.82))
            self._set_pos("cardProfil", (width - card_w) // 2, (height - card_h) // 2 + 20, card_w, card_h)
            self._set_pos("lblCardTitle", 32, 24, card_w - 64, 34)

            av_sz, av_x, av_y = 150, 55, (card_h - 150) // 2 - 10
            self._set_pos("lblAvatar", av_x, av_y, av_sz, av_sz)
            self._set_pos("lblBadgeRole", av_x, av_y + av_sz + 20, av_sz, 36)

            lbl_x, inp_x, lbl_w = 270, 460, 170
            inp_w = max(250, card_w - inp_x - 55)
            row_h, row_gap = 46, 17
            form_y = (card_h - (6 * row_h + 5 * row_gap)) // 2 + 15

            inputs = ("txtNama", "txtUsername", "txtNip", "txtEmail", "txtNoTelepon", "txtStatus")
            for i, inp_name in enumerate(inputs):
                y = form_y + i * (row_h + row_gap)
                self._set_pos(f"lbl{i + 1}", lbl_x, y, lbl_w, row_h)
                self._set_pos(inp_name, inp_x, y, inp_w, row_h)

            self._sesuaikan_ukuran_tombol(True)
        finally:
            self._sedang_mengatur = False

    def _kembalikan_geometry_awal(self):
        if self._sedang_mengatur:
            return
        self._sedang_mengatur = True
        try:
            for widget, (geo, _) in self._state_awal.items():
                if widget:
                    widget.setGeometry(geo)
            self._sesuaikan_ukuran_tombol(False)
        finally:
            self._sedang_mengatur = False

    def _cek_tampilan(self):
        if self.isMaximized():
            QTimer.singleShot(0, self._atur_responsif_max)
        else:
            self._kembalikan_geometry_awal()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._cek_tampilan()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == event.WindowStateChange:
            self._cek_tampilan()

    def _setup_menubar(self):
        actions = list(self.findChildren(QAction))
        if hasattr(self, "menuBar") and self.menuBar():
            actions.extend(self.menuBar().actions())

        routes = [
            (("dashboard",), self.buka_dashboard),
            (("kelola akun", "akun"), self.buka_kelola_akun),
            (("kelola ruang", "ruang"), self.buka_kelola_ruang),
            (("pengajuan", "ajuan"), self.buka_pengajuan),
            (("riwayat", "peminjaman"), self.buka_riwayat),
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
        id_pengguna = self.user.get("id_pengguna")
        if not id_pengguna:
            return

        conn = cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT nama, username, nip, email, no_telepon, status_aktif "
                "FROM pengguna WHERE id_pengguna = %s",
                (id_pengguna,)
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
        fields = {
            "txtNama": nama or "-",
            "txtUsername": username or "-",
            "txtNip": nip or "-",
            "txtEmail": email or "-",
            "txtNoTelepon": no_telepon or "-",
            "txtStatus": status_aktif or "Aktif",
        }
        for name, val in fields.items():
            if hasattr(self.ui, name):
                getattr(self.ui, name).setText(str(val))

        if hasattr(self.ui, "lblHeaderRole"):
            self.ui.lblHeaderRole.setText(f"Admin: {nama or self.user.get('nama', 'Admin')}")
        if hasattr(self.ui, "lblBadgeRole"):
            self.ui.lblBadgeRole.setText("Admin")

    def _pindah_halaman(self, controller_cls, *args):
        is_max = self.isMaximized()
        self.win = controller_cls(*args)
        self.win.showMaximized() if is_max else self.win.show()
        self.close()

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