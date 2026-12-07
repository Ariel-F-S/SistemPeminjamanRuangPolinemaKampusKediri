
from PyQt5.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QHeaderView,
    QAbstractItemView,
    QVBoxLayout,
)
from PyQt5.QtGui import QStandardItemModel, QStandardItem
from PyQt5.QtCore import Qt

from ui.data_ruang_admin import Ui_MainWindow
from model.User import User
from model.connectiondb import get_db_connection


class AdminMonitoringRuangController(QMainWindow):
    def __init__(self, user_data):
        super().__init__()

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user_data
        self.model = User()

        # =================================================
        # PENCARIAN
        # =================================================

        self.ui.lineEdit.setPlaceholderText(
            "Kode / nama ruang..."
        )

        # =================================================
        # FILTER GEDUNG
        # =================================================

        self._load_filter_gedung()

        # =================================================
        # MODEL TABEL
        # =================================================

        self.table_model = QStandardItemModel()

        self.ui.tableView.setModel(
            self.table_model
        )

        self.ui.tableView.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )

        self.ui.tableView.setSelectionMode(
            QAbstractItemView.SingleSelection
        )

        self.ui.tableView.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

        self.ui.tableView.verticalHeader().setVisible(
            False
        )

        self.ui.tableView.setWordWrap(True)

        # Kolom tabel menyesuaikan lebar area tabel
        self.ui.tableView.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )

        # =================================================
        # SCROLL AREA DAN TABEL
        # =================================================

        self.ui.scrollArea.setWidgetResizable(True)

        # Gunakan layout untuk mengatur tableView
        # agar tidak dipaksa dengan ukuran manual
        layout_tabel = QVBoxLayout(
            self.ui.scrollAreaWidgetContents
        )

        layout_tabel.setContentsMargins(
            0, 0, 0, 0
        )

        layout_tabel.setSpacing(0)

        layout_tabel.addWidget(
            self.ui.tableView
        )

        # =================================================
        # NAVIGASI
        # =================================================

        self.ui.pushButton.clicked.connect(
            self.buka_dashboard
        )

        self.ui.pushButton_2.clicked.connect(
            self.buka_kelola_akun
        )

        self.ui.pushButton_3.clicked.connect(
            self.refresh_semua
        )

        self.ui.pushButton_4.clicked.connect(
            self.buka_monitoring_pengajuan
        )

        self.ui.pushButton_5.clicked.connect(
            self.buka_monitoring_peminjaman
        )

        self.ui.pushButton_6.clicked.connect(
            self.logout
        )

        # =================================================
        # PENCARIAN DAN FILTER
        # =================================================

        self.ui.pushButton_7.clicked.connect(
            self.load_data
        )

        self.ui.lineEdit.returnPressed.connect(
            self.load_data
        )

        self.ui.comboBox.currentTextChanged.connect(
            self.load_data
        )

        # =================================================
        # MENU BAR
        # =================================================

        self._setup_menubar()

        # =================================================
        # RESPONSIVE AWAL
        # =================================================

        self._atur_area_tabel()

        # =================================================
        # LOAD DATA
        # =================================================

        self.load_data()

    # =====================================================
    # RESPONSIVE AREA TABEL SAJA
    # =====================================================

    def _atur_area_tabel(self):
        lebar = self.ui.centralwidget.width()
        tinggi = self.ui.centralwidget.height()

        # Posisi tetap mengikuti desain UI
        x = 170
        y = 160

        # Jarak kanan dan bawah dijaga
        margin_kanan = 40
        margin_bawah = 99

        lebar_area = lebar - x - margin_kanan
        tinggi_area = tinggi - y - margin_bawah

        # Batas minimum supaya tidak terlalu kecil
        lebar_area = max(400, lebar_area)
        tinggi_area = max(250, tinggi_area)

        self.ui.scrollArea.setGeometry(
            x,
            y,
            lebar_area,
            tinggi_area
        )

    def resizeEvent(self, event):
        super().resizeEvent(event)

        # Hanya area tabel yang menyesuaikan ukuran window
        self._atur_area_tabel()

    # =====================================================
    # LOAD FILTER GEDUNG
    # =====================================================

    def _load_filter_gedung(self):
        self.ui.comboBox.blockSignals(True)

        self.ui.comboBox.clear()
        self.ui.comboBox.addItem("Semua")

        conn = None
        cursor = None

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT nama_gedung
                FROM lokasi_gedung
                ORDER BY nama_gedung ASC
                """
            )

            data_gedung = cursor.fetchall()

            for row in data_gedung:
                if row[0]:
                    self.ui.comboBox.addItem(
                        str(row[0])
                    )

        except Exception as e:
            QMessageBox.warning(
                self,
                "Gagal Memuat Gedung",
                f"Data gedung gagal dimuat:\n{e}"
            )

        finally:
            if cursor:
                cursor.close()

            if conn:
                conn.close()

            self.ui.comboBox.blockSignals(False)

    # =====================================================
    # REFRESH SEMUA
    # =====================================================

    def refresh_semua(self):
        self.ui.lineEdit.clear()

        self._load_filter_gedung()

        self.load_data()

    # =====================================================
    # LOAD DATA RUANG
    # =====================================================

    def load_data(self):
        keyword = self.ui.lineEdit.text().strip()

        gedung = self.ui.comboBox.currentText()

        if gedung == "Semua":
            gedung = ""

        try:
            data_ruang = self.model.select_data_ruang(
                keyword=keyword,
                gedung=gedung
            )

            self.table_model.clear()

            self.table_model.setHorizontalHeaderLabels(
                [
                    "Kode Ruang",
                    "Nama Ruang",
                    "Gedung",
                    "Kapasitas",
                    "Fasilitas",
                    "Status",
                ]
            )

            for row in data_ruang:
                item_kode = QStandardItem(
                    str(row[0] or "")
                )

                item_nama = QStandardItem(
                    str(row[1] or "")
                )

                item_gedung = QStandardItem(
                    str(row[2] or "")
                )

                item_kapasitas = QStandardItem(
                    f"{row[3]} Org"
                    if row[3] is not None
                    else "-"
                )

                item_fasilitas = QStandardItem(
                    str(row[4] or "-")
                )

                item_status = QStandardItem(
                    str(row[5] or "")
                )

                daftar_item = [
                    item_kode,
                    item_nama,
                    item_gedung,
                    item_kapasitas,
                    item_fasilitas,
                    item_status,
                ]

                for item in daftar_item:
                    item.setTextAlignment(
                        Qt.AlignCenter
                    )

                self.table_model.appendRow(
                    daftar_item
                )

            self.ui.tableView.resizeRowsToContents()

            # Tinggi baris minimal agar tabel rapi
            for index in range(
                self.table_model.rowCount()
            ):
                tinggi_baris = (
                    self.ui.tableView.rowHeight(index)
                )

                self.ui.tableView.setRowHeight(
                    index,
                    max(40, tinggi_baris)
                )

        except Exception as e:
            QMessageBox.warning(
                self,
                "Gagal Memuat Data",
                f"Data ruang gagal dimuat:\n{e}"
            )

    # =====================================================
    # MENU BAR
    # =====================================================

    def _setup_menubar(self):
        self.ui.actionLihat_Profil.triggered.connect(
            self.buka_profil
        )

    # =====================================================
    # BUKA HALAMAN
    # =====================================================

    def _buka_halaman(self, controller_class):
        try:
            self.halaman = controller_class(
                self.user
            )

            if self.isMaximized():
                self.halaman.showMaximized()
            else:
                self.halaman.show()

            self.close()

        except Exception as e:
            QMessageBox.warning(
                self,
                "Gagal Membuka Halaman",
                str(e)
            )

    # =====================================================
    # DASHBOARD
    # =====================================================

    def buka_dashboard(self):
        from controller.dashboard_admin import (
            DashboardAdminController
        )

        self._buka_halaman(
            DashboardAdminController
        )

    # =====================================================
    # KELOLA AKUN
    # =====================================================

    def buka_kelola_akun(self):
        from controller.admin_kelola_akun import (
            AdminKelolaAkunController
        )

        self._buka_halaman(
            AdminKelolaAkunController
        )

    # =====================================================
    # MONITORING PENGAJUAN
    # =====================================================

    def buka_monitoring_pengajuan(self):
        from controller.admin_monitoring_pengajuan import (
            AdminMonitoringPengajuanController
        )

        self._buka_halaman(
            AdminMonitoringPengajuanController
        )

    # =====================================================
    # MONITORING PEMINJAMAN
    # =====================================================

    def buka_monitoring_peminjaman(self):
        from controller.admin_monitoring_peminjaman import (
            AdminMonitoringPeminjamanController
        )

        self._buka_halaman(
            AdminMonitoringPeminjamanController
        )

    # =====================================================
    # PROFIL
    # =====================================================

    def buka_profil(self):
        from controller.admin_lihat_profil import (
            AdminLihatProfilController
        )

        self._buka_halaman(
            AdminLihatProfilController
        )

    # =====================================================
    # LOGOUT
    # =====================================================

    def logout(self):
        konfirmasi = QMessageBox.question(
            self,
            "Konfirmasi Logout",
            "Apakah kamu yakin ingin logout?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if konfirmasi == QMessageBox.Yes:
            from controller.login import LoginController

            self.login_window = LoginController()
            self.login_window.show()

            self.close()
