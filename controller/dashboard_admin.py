from PyQt5.QtWidgets import QMainWindow, QMessageBox, QTableWidgetItem, QHeaderView, QAbstractItemView, QAction
from PyQt5.QtCore import Qt
from ui.dashboard_admin import Ui_MainWindow
from model.User import User


class DashboardAdminController(QMainWindow):
    def __init__(self, user_data):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.user = user_data
        self.model = User()

        self.ui.label_2.setText("Akun OKI :")
        self.ui.label_5.setText("Akun BMN :")
        self.ui.label_7.setText("Akun Admin :")
        self.ui.label_7.setStyleSheet(self.ui.label_7.styleSheet() + "\npadding-left: 8px;")

        self.ui.tableWidget.setColumnCount(6)
        self.ui.tableWidget.setHorizontalHeaderLabels([
            "ID", "OKI", "Kegiatan", "Ruang", "Waktu Pinjam", "Status"
        ])

        header = self.ui.tableWidget.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)

        self.ui.tableWidget.verticalHeader().setVisible(False)
        self.ui.tableWidget.setWordWrap(True)
        self.ui.tableWidget.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.ui.tableWidget.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.ui.tableWidget.doubleClicked.connect(self.buka_detail_pengajuan)

        self.ui.pushButton.clicked.connect(self.load_data)
        self.ui.pushButton_2.clicked.connect(self.buka_kelola_akun)
        self.ui.pushButton_3.clicked.connect(self.buka_monitoring_ruang)
        self.ui.pushButton_4.clicked.connect(self.buka_monitoring_pengajuan)
        self.ui.pushButton_5.clicked.connect(self.buka_monitoring_peminjaman)
        self.ui.pushButton_6.clicked.connect(self.logout)

        self._setup_menubar()
        self.load_data()

    def _setup_menubar(self):
        for act in self.findChildren(QAction):
            teks = act.text().lower().replace("&", "").strip()
            if "dashboard" in teks:
                act.triggered.connect(self.load_data)
            elif "kelola akun" in teks:
                act.triggered.connect(self.buka_kelola_akun)
            elif "ruang" in teks:
                act.triggered.connect(self.buka_monitoring_ruang)
            elif "pengajuan" in teks or "ajuan" in teks:
                act.triggered.connect(self.buka_monitoring_pengajuan)
            elif "peminjaman" in teks or "riwayat" in teks:
                act.triggered.connect(self.buka_monitoring_peminjaman)
            elif "profil" in teks:
                act.triggered.connect(self.buka_profil)
            elif "logout" in teks or "keluar" in teks:
                act.triggered.connect(self.logout)

    def load_data(self):
        stat = self.model.get_statistik_dashboard()
        self.ui.label_4.setText(str(stat["OKI"]))
        self.ui.label_6.setText(str(stat["BMN"]))
        self.ui.label_8.setText(str(stat["Admin"]))
        self.ui.label_10.setText(str(stat["Disetujui"]))
        self.ui.label_11.setText("Aktivitas Pengajuan Terbaru")

        rows = self.model.select_pengajuan_admin("Semua")
        self.ui.tableWidget.setRowCount(len(rows))
        for idx, row in enumerate(rows):
            waktu = f"{row[5].strftime('%d-%m-%Y %H:%M')} s/d {row[6].strftime('%H:%M')}"
            items = [str(row[0]), row[1], row[2], f"{row[3]} - {row[4]}", waktu, row[7]]
            for col, val in enumerate(items):
                item = QTableWidgetItem(val)
                item.setData(Qt.UserRole, row[0])
                if col in (0, 5):
                    item.setTextAlignment(Qt.AlignCenter)
                self.ui.tableWidget.setItem(idx, col, item)

        self.ui.tableWidget.resizeRowsToContents()

    def buka_detail_pengajuan(self):
        row_idx = self.ui.tableWidget.currentRow()
        if row_idx < 0:
            return
        id_pengajuan = self.ui.tableWidget.item(row_idx, 0).data(Qt.UserRole)
        from controller.dialog_detail_pengajuan import DialogDetailPengajuanController
        dialog = DialogDetailPengajuanController(id_pengajuan, parent=self)
        dialog.exec_()

    def buka_kelola_akun(self):
        from controller.admin_kelola_akun import AdminKelolaAkunController
        self.win = AdminKelolaAkunController(self.user)
        self.win.show()
        self.close()

    def buka_monitoring_ruang(self):
        from controller.admin_monitoring_ruang import AdminMonitoringRuangController
        self.win = AdminMonitoringRuangController(self.user)
        self.win.show()
        self.close()

    def buka_monitoring_pengajuan(self):
        from controller.admin_monitoring_pengajuan import AdminMonitoringPengajuanController
        self.win = AdminMonitoringPengajuanController(self.user)
        self.win.show()
        self.close()

    def buka_monitoring_peminjaman(self):
        from controller.admin_monitoring_peminjaman import AdminMonitoringPeminjamanController
        self.win = AdminMonitoringPeminjamanController(self.user)
        self.win.show()
        self.close()

    def buka_profil(self):
        from controller.admin_lihat_profil import AdminLihatProfilController
        self.win = AdminLihatProfilController(self.user)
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