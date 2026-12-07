
from PyQt5.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QAction
)
from PyQt5.QtCore import Qt

from ui.pengajuan_admin import Ui_MainWindow
from model.User import User


class AdminMonitoringPengajuanController(QMainWindow):

    def __init__(self, user_data):
        super().__init__()

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user_data
        self.model = User()

        # Simpan ukuran awal dari UI Designer
        self._ukuran_awal = self.size()

        # Ukuran awal widget dari UI Designer
        self._geometry_awal = {}

        widget_responsif = [
            self.ui.label_3,
            self.ui.pushButton,
            self.ui.pushButton_2,
            self.ui.pushButton_3,
            self.ui.pushButton_4,
            self.ui.pushButton_5,
            self.ui.pushButton_6,
            self.ui.label,
            self.ui.frame,
            self.ui.frame_2,
            self.ui.frame_3,
            self.ui.frame_4,
            self.ui.label_11,
            self.ui.tableWidget
        ]

        for widget in widget_responsif:
            self._geometry_awal[widget] = widget.geometry()

        # Pengaturan tabel
        self._setup_tabel()

        # Hubungkan tombol yang tersedia di UI
        self._hubungkan_tombol()

        # Menu bar
        self._setup_menubar()

        # Muat data awal
        self.load_data()

    # =====================================================
    # RESPONSIF SAAT MAXIMIZE
    # =====================================================

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if not hasattr(self, "_geometry_awal"):
            return

        central = self.ui.centralwidget

        # Ukuran area central widget
        lebar = central.width()
        tinggi = central.height()

        # Jika ukuran masih mendekati ukuran awal,
        # gunakan geometry asli dari UI Designer
        if (
            lebar <= 820
            and tinggi <= 620
            and not self.isMaximized()
        ):
            for widget, geometry in self._geometry_awal.items():
                widget.setGeometry(geometry)

            return

        # -------------------------------------------------
        # SIDEBAR
        # -------------------------------------------------

        margin_kiri = 20
        margin_atas = 10
        lebar_sidebar = 145

        x_sidebar = margin_kiri

        tombol_sidebar = [
            self.ui.pushButton,
            self.ui.pushButton_2,
            self.ui.pushButton_3,
            self.ui.pushButton_4,
            self.ui.pushButton_5,
            self.ui.pushButton_6
        ]

        tinggi_tombol = 34
        jarak_tombol = 10

        for index, tombol in enumerate(tombol_sidebar):
            y = 50 + index * (tinggi_tombol + jarak_tombol)

            tombol.setGeometry(
                x_sidebar,
                y,
                lebar_sidebar,
                tinggi_tombol
            )

        # -------------------------------------------------
        # AREA KONTEN
        # -------------------------------------------------

        x_konten = 180
        margin_kanan = 20

        lebar_konten = max(
            400,
            lebar - x_konten - margin_kanan
        )

        # Judul halaman
        self.ui.label_3.setGeometry(
            x_konten,
            margin_atas,
            lebar_konten,
            28
        )

        # Judul ringkasan
        self.ui.label.setGeometry(
            x_konten,
            50,
            lebar_konten,
            22
        )

        # -------------------------------------------------
        # KARTU RINGKASAN
        # -------------------------------------------------

        jarak_kartu = 12
        lebar_kartu = (lebar_konten - jarak_kartu * 2) // 3

        tinggi_kartu = 48
        y_kartu = 78

        self.ui.frame.setGeometry(
            x_konten,
            y_kartu,
            lebar_kartu,
            tinggi_kartu
        )

        self.ui.frame_2.setGeometry(
            x_konten + lebar_kartu + jarak_kartu,
            y_kartu,
            lebar_kartu,
            tinggi_kartu
        )

        self.ui.frame_3.setGeometry(
            x_konten + (lebar_kartu + jarak_kartu) * 2,
            y_kartu,
            lebar_kartu,
            tinggi_kartu
        )

        # Total peminjaman disetujui
        y_total = y_kartu + tinggi_kartu + 12

        self.ui.frame_4.setGeometry(
            x_konten,
            y_total,
            lebar_konten,
            tinggi_kartu
        )

        # -------------------------------------------------
        # JUDUL TABEL
        # -------------------------------------------------

        y_judul_tabel = y_total + tinggi_kartu + 18

        self.ui.label_11.setGeometry(
            x_konten,
            y_judul_tabel,
            lebar_konten,
            24
        )

        # -------------------------------------------------
        # TABEL
        # -------------------------------------------------

        y_tabel = y_judul_tabel + 28

        tinggi_tabel = max(
            180,
            tinggi - y_tabel - 20
        )

        self.ui.tableWidget.setGeometry(
            x_konten,
            y_tabel,
            lebar_konten,
            tinggi_tabel
        )

    # =====================================================
    # PENGATURAN TABEL
    # =====================================================

    def _setup_tabel(self):
        table = self.ui.tableWidget

        table.setColumnCount(6)

        table.setHorizontalHeaderLabels([
            "ID",
            "OKI",
            "Kegiatan",
            "Ruang",
            "Waktu Pinjam",
            "Status"
        ])

        header = table.horizontalHeader()

        # Kolom mengikuti ukuran tabel
        header.setSectionResizeMode(
            QHeaderView.Stretch
        )

        # Pengaturan proporsi kolom
        self._atur_proporsi_kolom(header)

        # Header
        header.setMinimumSectionSize(65)
        header.setDefaultAlignment(Qt.AlignCenter)

        # Baris
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(38)

        # Interaksi tabel
        table.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )

        table.setSelectionMode(
            QAbstractItemView.SingleSelection
        )

        table.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

        table.setWordWrap(False)
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)

        # Warna mengikuti palet UI
        table.setStyleSheet("""
            QTableWidget {
                background-color: #FFFFFF;
                alternate-background-color: #F7FAF9;
                border: 2px solid #C8DFDB;
                border-radius: 6px;
                color: #333333;
                selection-background-color: #C8DFDB;
                selection-color: #3368A0;
            }

            QTableWidget::item {
                padding: 7px 8px;
                border-bottom: 1px solid #E5ECEA;
            }

            QHeaderView::section {
                background-color: #3368A0;
                color: #FFFFFF;
                font-weight: bold;
                padding: 8px 5px;
                border: none;
                border-right: 1px solid #4779AD;
            }
        """)

        # Detail pengajuan melalui double click
        table.doubleClicked.connect(
            self.buka_detail_pengajuan
        )

    def _atur_proporsi_kolom(self, header):
        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeToContents
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.Stretch
        )

        header.setSectionResizeMode(
            2,
            QHeaderView.Stretch
        )

        header.setSectionResizeMode(
            3,
            QHeaderView.Stretch
        )

        header.setSectionResizeMode(
            4,
            QHeaderView.ResizeToContents
        )

        header.setSectionResizeMode(
            5,
            QHeaderView.ResizeToContents
        )

    # =====================================================
    # HUBUNGKAN TOMBOL
    # =====================================================

    def _hubungkan_tombol(self):
        self.ui.pushButton.clicked.connect(
            self.buka_dashboard
        )

        self.ui.pushButton_2.clicked.connect(
            self.buka_kelola_akun
        )

        self.ui.pushButton_3.clicked.connect(
            self.buka_monitoring_ruang
        )

        self.ui.pushButton_4.clicked.connect(
            self.load_data
        )

        self.ui.pushButton_5.clicked.connect(
            self.buka_monitoring_peminjaman
        )

        self.ui.pushButton_6.clicked.connect(
            self.logout
        )

    # =====================================================
    # MENU BAR
    # =====================================================

    def _setup_menubar(self):
        for act in self.findChildren(QAction):
            teks = act.text().lower().replace(
                "&", ""
            ).strip()

            if "dashboard" in teks:
                act.triggered.connect(
                    self.buka_dashboard
                )

            elif "kelola akun" in teks:
                act.triggered.connect(
                    self.buka_kelola_akun
                )

            elif "ruang" in teks:
                act.triggered.connect(
                    self.buka_monitoring_ruang
                )

            elif "pengajuan" in teks or "ajuan" in teks:
                act.triggered.connect(
                    self.load_data
                )

            elif "peminjaman" in teks or "riwayat" in teks:
                act.triggered.connect(
                    self.buka_monitoring_peminjaman
                )

            elif "profil" in teks:
                act.triggered.connect(
                    self.buka_profil
                )

            elif "logout" in teks or "keluar" in teks:
                act.triggered.connect(
                    self.logout
                )

    # =====================================================
    # MEMUAT DATA
    # =====================================================

    def load_data(self):
        try:
            stat = self.model.get_statistik_dashboard()

            self.ui.label_4.setText(
                str(stat["OKI"])
            )

            self.ui.label_6.setText(
                str(stat["BMN"])
            )

            self.ui.label_8.setText(
                str(stat["Admin"])
            )

            self.ui.label_10.setText(
                str(stat["Disetujui"])
            )

            # XML tidak memiliki comboBox,
            # jadi gunakan status Menunggu
            rows = self.model.select_pengajuan_admin(
                "Menunggu"
            ) or []

            table = self.ui.tableWidget
            table.setUpdatesEnabled(False)
            table.setRowCount(len(rows))

            for idx, row in enumerate(rows):
                if row[5] and row[6]:
                    waktu = (
                        f"{row[5].strftime('%d-%m-%Y %H:%M')} "
                        f"s/d {row[6].strftime('%H:%M')}"
                    )
                else:
                    waktu = "-"

                items = [
                    str(row[0]),
                    str(row[1] or "-"),
                    str(row[2] or "-"),
                    f"{row[3] or '-'} - {row[4] or '-'}",
                    waktu,
                    str(row[7] or "-")
                ]

                for col, val in enumerate(items):
                    item = QTableWidgetItem(val)

                    item.setData(
                        Qt.UserRole,
                        row[0]
                    )

                    if col in (0, 4, 5):
                        item.setTextAlignment(
                            Qt.AlignCenter
                        )

                    table.setItem(
                        idx,
                        col,
                        item
                    )

            table.resizeRowsToContents()
            table.setUpdatesEnabled(True)

        except Exception as error:
            self.ui.tableWidget.setUpdatesEnabled(
                True
            )

            QMessageBox.warning(
                self,
                "Gagal Memuat Data",
                f"Data pengajuan gagal dimuat:\n{error}"
            )

    # =====================================================
    # DETAIL PENGAJUAN
    # =====================================================

    def buka_detail_pengajuan(self):
        row_idx = self.ui.tableWidget.currentRow()

        if row_idx < 0:
            QMessageBox.warning(
                self,
                "Peringatan",
                "Pilih salah satu pengajuan terlebih dahulu!"
            )
            return

        item = self.ui.tableWidget.item(
            row_idx,
            0
        )

        if item is None:
            return

        id_pengajuan = item.data(
            Qt.UserRole
        )

        if id_pengajuan:
            from controller.dialog_detail_pengajuan import (
                DialogDetailPengajuanController
            )

            dialog = DialogDetailPengajuanController(
                id_pengajuan,
                parent=self
            )

            dialog.exec_()

    # =====================================================
    # NAVIGASI
    # =====================================================

    def buka_dashboard(self):
        from controller.dashboard_admin import (
            DashboardAdminController
        )

        self.win = DashboardAdminController(
            self.user
        )

        self.win.show()

        if self.isMaximized():
            self.win.showMaximized()

        self.close()

    def buka_kelola_akun(self):
        from controller.admin_kelola_akun import (
            AdminKelolaAkunController
        )

        self.win = AdminKelolaAkunController(
            self.user
        )

        self.win.show()

        if self.isMaximized():
            self.win.showMaximized()

        self.close()

    def buka_monitoring_ruang(self):
        from controller.admin_monitoring_ruang import (
            AdminMonitoringRuangController
        )

        self.win = AdminMonitoringRuangController(
            self.user
        )

        self.win.show()

        if self.isMaximized():
            self.win.showMaximized()

        self.close()

    def buka_monitoring_peminjaman(self):
        from controller.admin_monitoring_peminjaman import (
            AdminMonitoringPeminjamanController
        )

        self.win = AdminMonitoringPeminjamanController(
            self.user
        )

        self.win.show()

        if self.isMaximized():
            self.win.showMaximized()

        self.close()

    def buka_profil(self):
        from controller.admin_lihat_profil import (
            AdminLihatProfilController
        )

        self.win = AdminLihatProfilController(
            self.user
        )

        self.win.show()

        if self.isMaximized():
            self.win.showMaximized()

        self.close()

    # =====================================================
    # LOGOUT
    # =====================================================

    def logout(self):
        reply = QMessageBox.question(
            self,
            "Konfirmasi Logout",
            "Apakah Anda yakin ingin keluar dari sistem?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            from controller.login import LoginController

            self.win = LoginController()
            self.win.show()

            self.close()
