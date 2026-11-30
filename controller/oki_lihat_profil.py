from PyQt5 import QtWidgets
from PyQt5.QtWidgets import QMessageBox
from ui.lihat_profil_oki import Ui_MainWindow
from model.User import User


class OkiLihatProfilController(QtWidgets.QMainWindow):
    def __init__(self, current_user=None):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.current_user = current_user or {}
        self.user_model = User()

        self.ui.lblEmailTitle.setText("Status Akun")
        self.ui.txtEmail.setReadOnly(True)
        self.ui.txtEmail.setStyleSheet(
            "background-color: #F2EFE7; border: 1px solid #C8DFDB; "
            "border-radius: 4px; padding-left: 8px; color: #3368A0; font-weight: bold;"
        )
        self.ui.lblPenanggungJawabTitle.setText("Nama Pengelola")

        self.load_data_profil()
        self.setup_signals()

    def load_data_profil(self):
        id_pengguna = self.current_user.get("id_pengguna")
        data = self.user_model.get_profil_by_id(id_pengguna) if id_pengguna else self.current_user

        if data:
            self.current_user.update(data)
            nama_oki = data.get("nama_organisasi") or data.get("nama") or "HMTI Polinema"
            self.ui.lblOki.setText(f"OKI: {nama_oki}")
            self.ui.txtNamaOki.setText(str(nama_oki))
            self.ui.txtUsername.setText(str(data.get("username", "")))
            self.ui.txtEmail.setText(str(data.get("status_aktif", "Aktif")))
            self.ui.txtNoHp.setText(str(data.get("no_telepon", "")))
            self.ui.txtPenanggungJawab.setText(str(data.get("nama", "")))

    def setup_signals(self):
        self.ui.btnSimpanProfil.clicked.connect(self.simpan_profil)
        self.ui.btnUbahPassword.clicked.connect(self.ubah_password)

        # Navigasi Sidebar & Menu Bar Kelola
        self.ui.btnDashboard.clicked.connect(self.ke_dashboard)
        self.ui.actionDashboard.triggered.connect(self.ke_dashboard)

        self.ui.btnDaftarRuang.clicked.connect(self.ke_daftar_ruang)
        self.ui.actionDaftarRuang.triggered.connect(self.ke_daftar_ruang)

        self.ui.btnAjukanPinjam.clicked.connect(self.ke_ajukan_pinjam)
        self.ui.actionAjukanPinjam.triggered.connect(self.ke_ajukan_pinjam)

        self.ui.btnRiwayat.clicked.connect(self.ke_riwayat)
        self.ui.actionRiwayatSaya.triggered.connect(self.ke_riwayat)

        self.ui.btnJadwal.clicked.connect(self.ke_jadwal)
        self.ui.actionJadwalKampus.triggered.connect(self.ke_jadwal)

        self.ui.btnLogout.clicked.connect(self.logout)
        self.ui.actionLogout.triggered.connect(self.logout)

    def simpan_profil(self):
        id_pengguna = self.current_user.get("id_pengguna")
        nama_oki = self.ui.txtNamaOki.text().strip()
        no_telepon = self.ui.txtNoHp.text().strip()
        nama_pengelola = self.ui.txtPenanggungJawab.text().strip()

        if not nama_pengelola:
            QMessageBox.warning(self, "Peringatan", "Nama Pengelola wajib diisi!")
            return

        if self.user_model.update_profil(id_pengguna, nama_pengelola, no_telepon, nama_oki):
            QMessageBox.information(self, "Sukses", "Data profil OKI berhasil diperbarui!")
            self.load_data_profil()
        else:
            QMessageBox.critical(self, "Error", "Gagal menyimpan perubahan profil.")

    def ubah_password(self):
        id_pengguna = self.current_user.get("id_pengguna")
        pass_lama = self.ui.txtPassLama.text().strip()
        pass_baru = self.ui.txtPassBaru.text().strip()
        konfirmasi = self.ui.txtKonfirmasiPass.text().strip()

        if not pass_lama or not pass_baru or not konfirmasi:
            QMessageBox.warning(self, "Peringatan", "Semua kolom password harus diisi!")
            return

        if pass_baru != konfirmasi:
            QMessageBox.warning(self, "Peringatan", "Konfirmasi password baru tidak cocok!")
            return

        sukses, pesan = self.user_model.ubah_password_profil(id_pengguna, pass_lama, pass_baru)
        if sukses:
            QMessageBox.information(self, "Sukses", pesan)
            self.ui.txtPassLama.clear()
            self.ui.txtPassBaru.clear()
            self.ui.txtKonfirmasiPass.clear()
        else:
            QMessageBox.warning(self, "Gagal", pesan)

    # --- Handler Navigasi sesuai file di folder controller/ ---
    def ke_dashboard(self):
        from controller.dashboard_oki import DashboardOKIController
        self.win = DashboardOKIController(self.current_user)
        self.win.show()
        self.close()

    def ke_daftar_ruang(self):
        from controller.oki_lihat_ruang import OkiLihatRuangController
        self.win = OkiLihatRuangController(self.current_user)
        self.win.show()
        self.close()

    def ke_ajukan_pinjam(self):
        from controller.oki_ajukan_peminjaman import OkiAjukanPeminjamanController
        self.win = OkiAjukanPeminjamanController(self.current_user)
        self.win.show()
        self.close()

    def ke_riwayat(self):
        from controller.oki_riwayat_pengajuan import OkiRiwayatPengajuanController
        self.win = OkiRiwayatPengajuanController(self.current_user)
        self.win.show()
        self.close()

    def ke_jadwal(self):
        from controller.oki_jadwal_disetujui import OkiJadwalDisetujuiController
        self.win = OkiJadwalDisetujuiController(self.current_user)
        self.win.show()
        self.close()

    def logout(self):
        from controller.login import LoginController
        self.win = LoginController()
        self.win.show()
        self.close()