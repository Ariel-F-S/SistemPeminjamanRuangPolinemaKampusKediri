from PyQt5 import QtWidgets
from PyQt5.QtWidgets import QMessageBox
from ui.lihat_profil_admin import Ui_MainWindow
from model.User import User


class AdminLihatProfilController(QtWidgets.QMainWindow):
    def __init__(self, current_user=None):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.current_user = current_user or {}
        self.user_model = User()

        readonly_style = (
            "background-color: #F2EFE7; border: 1px solid #C8DFDB; "
            "border-radius: 4px; padding-left: 8px; color: #3368A0; font-weight: bold;"
        )
        self.ui.lblNipTitle.setText("ID Pengguna")
        self.ui.txtNip.setReadOnly(True)
        self.ui.txtNip.setStyleSheet(readonly_style)

        self.ui.lblEmailTitle.setText("Status Akun")
        self.ui.txtEmail.setReadOnly(True)
        self.ui.txtEmail.setStyleSheet(readonly_style)

        self.load_data_profil()
        self.setup_signals()

    def load_data_profil(self):
        id_pengguna = self.current_user.get("id_pengguna")
        data = self.user_model.get_profil_by_id(id_pengguna) if id_pengguna else self.current_user

        if data:
            self.current_user.update(data)
            self.ui.txtNama.setText(str(data.get("nama", "")))
            self.ui.txtUsername.setText(str(data.get("username", "")))
            self.ui.txtNip.setText(str(data.get("id_pengguna", "")))
            self.ui.txtEmail.setText(str(data.get("status_aktif", "Aktif")))
            self.ui.txtNoHp.setText(str(data.get("no_telepon", "")))

    def setup_signals(self):
        self.ui.btnSimpanProfil.clicked.connect(self.simpan_profil)
        self.ui.btnUbahPassword.clicked.connect(self.ubah_password)

        # Navigasi Sidebar & Menu Bar Kelola
        self.ui.btnDashboard.clicked.connect(self.ke_dashboard)
        self.ui.actionDashboard.triggered.connect(self.ke_dashboard)

        self.ui.btnKelolaAkun.clicked.connect(self.ke_kelola_akun)
        self.ui.actionKelolaAkun.triggered.connect(self.ke_kelola_akun)

        self.ui.btnMonitoringRuang.clicked.connect(self.ke_monitoring_ruang)
        self.ui.actionMonitoringRuang.triggered.connect(self.ke_monitoring_ruang)

        self.ui.btnMonitoringPengajuan.clicked.connect(self.ke_monitoring_pengajuan)
        self.ui.actionMonitoringPengajuan.triggered.connect(self.ke_monitoring_pengajuan)

        self.ui.btnMonitoringPeminjaman.clicked.connect(self.ke_monitoring_peminjaman)
        self.ui.actionMonitoringPeminjaman.triggered.connect(self.ke_monitoring_peminjaman)

        self.ui.btnLogout.clicked.connect(self.logout)
        self.ui.actionLogout.triggered.connect(self.logout)

    def simpan_profil(self):
        id_pengguna = self.current_user.get("id_pengguna")
        nama = self.ui.txtNama.text().strip()
        no_telepon = self.ui.txtNoHp.text().strip()

        if not nama:
            QMessageBox.warning(self, "Peringatan", "Nama Lengkap wajib diisi!")
            return

        if self.user_model.update_profil(id_pengguna, nama, no_telepon):
            QMessageBox.information(self, "Sukses", "Profil Administrator berhasil diperbarui!")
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
        from controller.dashboard_admin import DashboardAdminController
        self.win = DashboardAdminController(self.current_user)
        self.win.show()
        self.close()

    def ke_kelola_akun(self):
        from controller.admin_kelola_akun import AdminKelolaAkunController
        self.win = AdminKelolaAkunController(self.current_user)
        self.win.show()
        self.close()

    def ke_monitoring_ruang(self):
        from controller.admin_monitoring_ruang import AdminMonitoringRuangController
        self.win = AdminMonitoringRuangController(self.current_user)
        self.win.show()
        self.close()

    def ke_monitoring_pengajuan(self):
        from controller.admin_monitoring_pengajuan import AdminMonitoringPengajuanController
        self.win = AdminMonitoringPengajuanController(self.current_user)
        self.win.show()
        self.close()

    def ke_monitoring_peminjaman(self):
        from controller.admin_monitoring_peminjaman import AdminMonitoringPeminjamanController
        self.win = AdminMonitoringPeminjamanController(self.current_user)
        self.win.show()
        self.close()

    def logout(self):
        from controller.login import LoginController
        self.win = LoginController()
        self.win.show()
        self.close()