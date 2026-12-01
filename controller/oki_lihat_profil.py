from PyQt5.QtWidgets import QMainWindow, QWidget, QMessageBox, QLineEdit, QAction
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
            (self.user["id_pengguna"],)
        )
        row = cursor.fetchone()
        conn.close()

        if not row:
            return

        nama_org, username, nama_pj, nim_ketua, email, no_telepon = row
        self.ui.lblHeaderRole.setText(f"OKI: {nama_org or nama_pj or 'OKI'}")
        self.ui.txtNamaOrganisasi.setText(str(nama_org or "-"))
        self.ui.txtUsername.setText(str(username or "-"))
        self.ui.txtPenanggungJawab.setText(str(nama_pj or "-"))
        self.ui.txtNimKetua.setText(str(nim_ketua or "-"))
        self.ui.txtEmail.setText(str(email or "-"))
        self.ui.txtNoTelepon.setText(str(no_telepon or "-"))

    def buka_dashboard(self):
        from controller.dashboard_oki import DashboardOKIController
        self.win = DashboardOKIController(self.user)
        self.win.show()
        self.close()

    def buka_daftar_ruang(self):
        from controller.oki_lihat_ruang import OkiLihatRuangController
        self.win = OkiLihatRuangController(self.user)
        self.win.show()
        self.close()

    def buka_ajukan_pinjam(self):
        from controller.oki_ajukan_peminjaman import OkiAjukanPeminjamanController
        self.win = OkiAjukanPeminjamanController(self.user)
        self.win.show()
        self.close()

    def buka_riwayat(self):
        from controller.oki_riwayat_pengajuan import OkiRiwayatPengajuanController
        self.win = OkiRiwayatPengajuanController(self.user)
        self.win.show()
        self.close()

    def buka_jadwal(self):
        from controller.oki_jadwal_disetujui import OKIJadwalDisetujuiController
        self.win = OKIJadwalDisetujuiController(self.user)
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


OkiProfilController = OkiLihatProfilController