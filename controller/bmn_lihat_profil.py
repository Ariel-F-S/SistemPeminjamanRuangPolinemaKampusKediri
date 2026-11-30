from PyQt5.QtWidgets import QMainWindow, QWidget, QMessageBox, QLineEdit, QAction
import ui.lihat_profil_bmn as _ui_form
from model.connectiondb import get_db_connection

_ui_name = [n for n in dir(_ui_form) if n.startswith("Ui_")][0]
_UiClass = getattr(_ui_form, _ui_name)
_BaseClass = QMainWindow if _ui_name == "Ui_MainWindow" else QWidget


class BmnLihatProfilController(_BaseClass):
    def __init__(self, user_data):
        super().__init__()
        self.ui = _UiClass()
        self.ui.setupUi(self)
        self.user = user_data

        for w in self.findChildren(QLineEdit):
            w.setReadOnly(True)

        self._setup_menubar()
        self.load_profil()

    def _setup_menubar(self):
        semua_action = list(self.findChildren(QAction))
        if hasattr(self, "menuBar") and self.menuBar():
            semua_action.extend(self.menuBar().actions())

        for act in dict.fromkeys(semua_action):
            teks = act.text().lower().replace("&", "").strip()
            if "dashboard" in teks:
                act.triggered.connect(self.buka_dashboard)
            elif "kelola ruang" in teks:
                act.triggered.connect(self.buka_kelola_ruang)
            elif "verifikasi" in teks or "ajuan" in teks or "pengajuan" in teks:
                act.triggered.connect(self.buka_kelola_pengajuan)
            elif "riwayat" in teks:
                act.triggered.connect(self.buka_riwayat)
            elif "profil" in teks:
                act.triggered.connect(self.load_profil)
            elif "logout" in teks or "keluar" in teks:
                act.triggered.connect(self.logout)

    def load_profil(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT nama, username, nip, email, no_telepon, status_aktif
            FROM pengguna
            WHERE id_pengguna = %s
            """,
            (self.user["id_pengguna"],)
        )
        row = cursor.fetchone()
        conn.close()

        if not row:
            return

        nama, username, nip, email, no_telepon, status_aktif = row
        self.ui.lblHeaderRole.setText(f"BMN: {nama or 'Petugas BMN'}")
        self.ui.txtNama.setText(str(nama or "-"))
        self.ui.txtUsername.setText(str(username or "-"))
        self.ui.txtNip.setText(str(nip or "-"))
        self.ui.txtEmail.setText(str(email or "-"))
        self.ui.txtNoTelepon.setText(str(no_telepon or "-"))
        self.ui.txtStatus.setText(str(status_aktif or "Aktif"))

    def buka_dashboard(self):
        from controller.dashboard_bmn import DashboardBMNController
        self.win = DashboardBMNController(self.user)
        self.win.show()
        self.close()

    def buka_kelola_ruang(self):
        from controller.bmn_kelola_ruang import BmnKelolaRuangController
        self.win = BmnKelolaRuangController(self.user)
        self.win.show()
        self.close()

    def buka_kelola_pengajuan(self):
        from controller.bmn_kelola_pengajuan import BmnKelolaPengajuanController
        self.win = BmnKelolaPengajuanController(self.user)
        self.win.show()
        self.close()

    def buka_riwayat(self):
        from controller.bmn_riwayat_peminjaman import BmnRiwayatPeminjamanController
        self.win = BmnRiwayatPeminjamanController(self.user)
        self.win.show()
        self.close()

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