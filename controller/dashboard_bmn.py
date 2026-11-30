import traceback

from PyQt5.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QAction
)
from PyQt5.QtCore import Qt

from ui.dashboard_bmn import Ui_MainWindow
from model.User import User


class DashboardBMNController(QMainWindow):
    def __init__(self, user=None):
        super().__init__()

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user or {}
        self.model = User()

        self.setWindowTitle("Dashboard BMN - POLINEMA PSDKU KEDIRI")

        self.setup_table()
        self.connect_signals()
        self.load_data()

    def setup_table(self):
        self.ui.tableWidget.setColumnCount(6)

        self.ui.tableWidget.setHorizontalHeaderLabels([
            "ID",
            "Organisasi",
            "Kegiatan",
            "Ruang",
            "Waktu Pinjam",
            "Status"
        ])

        self.ui.tableWidget.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )

        self.ui.tableWidget.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )

        self.ui.tableWidget.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

    def connect_signals(self):
        self.ui.pushButton.clicked.connect(self.load_data)
        self.ui.pushButton_2.clicked.connect(self.menu_kelola_ruang)
        self.ui.pushButton_3.clicked.connect(self.menu_verifikasi)
        self.ui.pushButton_4.clicked.connect(self.menu_riwayat)
        self.ui.pushButton_5.clicked.connect(self.menu_logout)

        semua_action = list(self.findChildren(QAction))
        if hasattr(self, "menuBar") and self.menuBar():
            semua_action.extend(self.menuBar().actions())

        for act in dict.fromkeys(semua_action):
            teks = act.text().lower().replace("&", "").strip()
            if "dashboard" in teks:
                act.triggered.connect(self.load_data)
            elif "kelola ruang" in teks:
                act.triggered.connect(self.menu_kelola_ruang)
            elif "verifikasi" in teks or "ajuan" in teks or "pengajuan" in teks:
                act.triggered.connect(self.menu_verifikasi)
            elif "riwayat" in teks:
                act.triggered.connect(self.menu_riwayat)
            elif "profil" in teks:
                act.triggered.connect(self.buka_profil)
            elif "logout" in teks or "keluar" in teks:
                act.triggered.connect(self.menu_logout)

    def format_tanggal(self, tanggal, format_tanggal):
        if tanggal is None:
            return "-"

        if hasattr(tanggal, "strftime"):
            return tanggal.strftime(format_tanggal)

        return str(tanggal)

    def load_data(self):
        try:
            menunggu, tersedia, terpakai = self.model.get_statistik_bmn()

            self.ui.label_4.setText(str(menunggu))
            self.ui.label_6.setText(str(tersedia))
            self.ui.label_8.setText(str(terpakai))

            rows = self.model.select_pengajuan_admin("Menunggu") or []

            self.ui.tableWidget.setRowCount(0)
            self.ui.tableWidget.setRowCount(len(rows))

            for i, row in enumerate(rows):
                tanggal_mulai = self.format_tanggal(
                    row[5], "%d-%m-%Y %H:%M"
                )

                tanggal_selesai = self.format_tanggal(
                    row[6], "%H:%M"
                )

                waktu = f"{tanggal_mulai} s/d {tanggal_selesai}"

                values = [
                    row[0],
                    row[1],
                    row[2],
                    f"{row[3]} - {row[4]}",
                    waktu,
                    row[7]
                ]

                for j, value in enumerate(values):
                    item = QTableWidgetItem(str(value))
                    item.setData(Qt.UserRole, row[0])
                    self.ui.tableWidget.setItem(i, j, item)

            self.ui.tableWidget.resizeRowsToContents()

        except Exception:
            print("Terjadi kesalahan saat memuat Dashboard BMN:")
            traceback.print_exc()

    def menu_kelola_ruang(self):
        from controller.bmn_kelola_ruang import BmnKelolaRuangController

        self.win = BmnKelolaRuangController(self.user)
        self.win.show()
        self.close()

    def menu_verifikasi(self):
        from controller.bmn_kelola_pengajuan import BmnKelolaPengajuanController

        self.win = BmnKelolaPengajuanController(self.user)
        self.win.show()
        self.close()

    def menu_riwayat(self):
        from controller.bmn_riwayat_peminjaman import BmnRiwayatPeminjamanController

        self.win = BmnRiwayatPeminjamanController(self.user)
        self.win.show()
        self.close()

    def buka_profil(self):
        from controller.bmn_lihat_profil import BmnLihatProfilController

        self.win = BmnLihatProfilController(self.user)
        self.win.show()
        self.close()

    def menu_logout(self):
        reply = QMessageBox.question(
            self,
            "Konfirmasi Logout",
            "Apakah Anda yakin ingin keluar dari sistem?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            from controller.login import LoginController

            self.login_win = LoginController()
            self.login_win.show()
            self.close()