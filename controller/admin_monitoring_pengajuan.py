from PyQt5.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QAction,
    QLabel,
    QPushButton,
)
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QFont

from ui.pengajuan_admin import Ui_MainWindow
from model.User import User

TINGGI_BARIS_NORMAL = 36

KARTU_RINGKASAN_STYLE = """
    QFrame {
        background-color: #2C598A;
        border: 1px solid #4A7AB0;
        border-radius: 8px;
    }
    QLabel {
        background-color: transparent;
        border: none;
        color: #FFFFFF;
        font-weight: bold;
    }
"""


class AdminMonitoringPengajuanController(QMainWindow):

    def __init__(self, user_data):
        super().__init__()

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user_data
        self.model = User()

        # Simpan ukuran dan geometry awal dari UI Designer
        self._ukuran_awal = self.size()
        self._geometry_awal = {}
        self._geometry_anak_awal = {}
        self._font_awal = {}
        self._style_awal = {}
        self._icon_awal = {}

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
            self.ui.tableWidget,
        ]

        for widget in widget_responsif:
            self._geometry_awal[widget] = widget.geometry()
            self._font_awal[widget] = widget.font()
            self._style_awal[widget] = widget.styleSheet()
            if isinstance(widget, QPushButton):
                self._icon_awal[widget] = widget.iconSize()
            for child in widget.findChildren(QLabel):
                self._geometry_anak_awal[child] = child.geometry()
                self._font_awal[child] = child.font()
                self._style_awal[child] = child.styleSheet()

        # Lepas layout bawaan di frame jika ada agar setGeometry label anak bekerja presisi
        for frm in (self.ui.frame, self.ui.frame_2, self.ui.frame_3, self.ui.frame_4):
            if frm.layout() is not None:
                frm.layout().setEnabled(False)

        # Atur label kartu ringkasan
        self.ui.label_2.setText("Akun OKI :")
        self.ui.label_5.setText("Akun BMN :")
        self.ui.label_7.setText("Akun Admin :")

        # Terapkan gaya warna kartu ringkasan seperti foto ke-2
        self._setup_kartu_ringkasan_style()

        # Pengaturan tabel
        self._setup_tabel()

        # Hubungkan tombol yang tersedia di UI
        self._hubungkan_tombol()

        # Menu bar
        self._setup_menubar()

        # Muat data awal
        self.load_data()

    def _setup_kartu_ringkasan_style(self):
        for frm in (self.ui.frame, self.ui.frame_2, self.ui.frame_3, self.ui.frame_4):
            frm.setStyleSheet(KARTU_RINGKASAN_STYLE)
            for lbl in frm.findChildren(QLabel):
                lbl.setStyleSheet(
                    "background-color: transparent; border: none; color: #FFFFFF; font-weight: bold;"
                )

    def _rapikan_isi_kartu_max(self, lebar_kartu, tinggi_kartu):
        pasangan_kartu = [
            (self.ui.frame, self.ui.label_2, self.ui.label_4),
            (self.ui.frame_2, self.ui.label_5, self.ui.label_6),
            (self.ui.frame_3, self.ui.label_7, self.ui.label_8),
        ]

        h_lbl = max(20, tinggi_kartu - 10)
        for frm, lbl_judul, lbl_angka in pasangan_kartu:
            w_frm = frm.width()
            w_judul = 115
            x_judul = 16
            w_angka = 50
            sisa_tengah = max(0, w_frm - (x_judul + w_judul))
            x_angka = x_judul + w_judul + max(8, (sisa_tengah - w_angka) // 2)

            lbl_judul.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            lbl_judul.setGeometry(x_judul, 5, w_judul, h_lbl)

            lbl_angka.setAlignment(Qt.AlignCenter | Qt.AlignVCenter)
            lbl_angka.setGeometry(x_angka, 5, w_angka, h_lbl)

        # Kartu total peminjaman disetujui
        lebar_f4 = self.ui.frame_4.width()
        w_t4 = 240
        w_n4 = 55
        total_isi = w_t4 + 8 + w_n4
        x_t4 = max(14, (lebar_f4 - total_isi) // 2)
        x_n4 = x_t4 + w_t4 + 8

        self.ui.label_9.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.ui.label_9.setGeometry(x_t4, 5, w_t4, h_lbl)

        self.ui.label_10.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.ui.label_10.setGeometry(x_n4, 5, w_n4, h_lbl)

    def _kembalikan_geometry_awal(self):
        for widget, geometry in self._geometry_awal.items():
            widget.setGeometry(geometry)
        for child, geometry in self._geometry_anak_awal.items():
            child.setGeometry(geometry)
        for widget, font in self._font_awal.items():
            widget.setFont(font)
        for widget, icon_sz in self._icon_awal.items():
            widget.setIconSize(icon_sz)
        self._setup_kartu_ringkasan_style()
        self._terapkan_tinggi_baris_normal()

    # RESPONSIF SAAT MAXIMIZE

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if not hasattr(self, "_geometry_awal"):
            return

        central = self.ui.centralwidget
        lebar = central.width()
        tinggi = central.height()

        if (
            lebar <= 820
            and tinggi <= 620
            and not self.isMaximized()
        ):
            self._kembalikan_geometry_awal()
            return

        # -------------------------------------------------
        # JUDUL UTAMA (TETAP DI POSISI SEPERTI GAMBAR 2)
        # -------------------------------------------------
        margin_kiri = 20
        is_max = self.isMaximized()

        geo_judul_awal = self._geometry_awal.get(
            self.ui.label_3,
            self.ui.label_3.geometry(),
        )
        x_judul = max(margin_kiri, geo_judul_awal.x())
        y_judul = max(14, geo_judul_awal.y())
        tinggi_judul = max(34, geo_judul_awal.height())

        self.ui.label_3.setGeometry(
            x_judul,
            y_judul,
            max(400, lebar - x_judul - 24),
            tinggi_judul,
        )
        self.ui.label_3.raise_()

        # -------------------------------------------------
        # SIDEBAR
        # -------------------------------------------------
        lebar_sidebar = 205 if is_max else 160
        tinggi_tombol = 44 if is_max else 36
        jarak_tombol = 14 if is_max else 12
        font_pt = 11 if is_max else 10
        icon_sz = 20 if is_max else 16

        y_mulai_sidebar = max(y_judul + tinggi_judul + 14, 58)

        tombol_sidebar = [
            self.ui.pushButton,
            self.ui.pushButton_2,
            self.ui.pushButton_3,
            self.ui.pushButton_4,
            self.ui.pushButton_5,
            self.ui.pushButton_6,
        ]

        for index, tombol in enumerate(tombol_sidebar):
            y = y_mulai_sidebar + index * (tinggi_tombol + jarak_tombol)
            tombol.setGeometry(
                margin_kiri,
                y,
                lebar_sidebar,
                tinggi_tombol,
            )
            tombol.setIconSize(QSize(icon_sz, icon_sz))

            font = QFont(self._font_awal.get(tombol, tombol.font()))
            font.setPointSizeF(font_pt)
            tombol.setFont(font)

        # -------------------------------------------------
        # AREA KONTEN
        # -------------------------------------------------
        x_konten = margin_kiri + lebar_sidebar + 24
        margin_kanan = 24

        lebar_konten = max(
            420,
            lebar - x_konten - margin_kanan,
        )

        # Judul ringkasan
        y_ringkasan = y_mulai_sidebar
        self.ui.label.setGeometry(
            x_konten,
            y_ringkasan,
            lebar_konten,
            24,
        )

        # -------------------------------------------------
        # KARTU RINGKASAN
        # -------------------------------------------------
        jarak_kartu = 14
        lebar_kartu = (lebar_konten - jarak_kartu * 2) // 3
        sisa_kartu = lebar_konten - (lebar_kartu * 3 + jarak_kartu * 2)

        tinggi_kartu = 52 if is_max else 48
        y_kartu = y_ringkasan + 30

        self.ui.frame.setGeometry(
            x_konten,
            y_kartu,
            lebar_kartu,
            tinggi_kartu,
        )

        self.ui.frame_2.setGeometry(
            x_konten + lebar_kartu + jarak_kartu,
            y_kartu,
            lebar_kartu,
            tinggi_kartu,
        )

        self.ui.frame_3.setGeometry(
            x_konten + (lebar_kartu + jarak_kartu) * 2,
            y_kartu,
            lebar_kartu + sisa_kartu,
            tinggi_kartu,
        )

        # Total peminjaman disetujui
        y_total = y_kartu + tinggi_kartu + 12

        self.ui.frame_4.setGeometry(
            x_konten,
            y_total,
            lebar_konten,
            tinggi_kartu,
        )

        self._setup_kartu_ringkasan_style()
        self._rapikan_isi_kartu_max(lebar_kartu, tinggi_kartu)

        # -------------------------------------------------
        # JUDUL TABEL
        # -------------------------------------------------
        y_judul_tabel = y_total + tinggi_kartu + 18

        self.ui.label_11.setGeometry(
            x_konten,
            y_judul_tabel,
            lebar_konten,
            24,
        )

        # -------------------------------------------------
        # TABEL
        # -------------------------------------------------
        y_tabel = y_judul_tabel + 28

        tinggi_tabel = max(
            180,
            tinggi - y_tabel - 20,
        )

        self.ui.tableWidget.setGeometry(
            x_konten,
            y_tabel,
            lebar_konten,
            tinggi_tabel,
        )

        self._terapkan_tinggi_baris_normal()

    def _terapkan_tinggi_baris_normal(self):
        table = self.ui.tableWidget
        table.verticalHeader().setDefaultSectionSize(TINGGI_BARIS_NORMAL)
        for row_idx in range(table.rowCount()):
            table.setRowHeight(row_idx, TINGGI_BARIS_NORMAL)

    # PENGATURAN TABEL

    def _setup_tabel(self):
        table = self.ui.tableWidget

        table.setColumnCount(6)

        table.setHorizontalHeaderLabels([
            "ID",
            "OKI",
            "Kegiatan",
            "Ruang",
            "Waktu Pinjam",
            "Status",
        ])

        header = table.horizontalHeader()
        header.setStretchLastSection(False)
        self._atur_proporsi_kolom(header)

        header.setMinimumHeight(40)
        header.setMinimumSectionSize(60)
        header.setDefaultAlignment(Qt.AlignCenter)

        v_header = table.verticalHeader()
        v_header.setVisible(False)
        v_header.setDefaultSectionSize(TINGGI_BARIS_NORMAL)
        v_header.setMinimumSectionSize(TINGGI_BARIS_NORMAL)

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
        table.setShowGrid(True)
        table.setGridStyle(Qt.SolidLine)

        table.setStyleSheet("""
            QTableWidget {
                background-color: #FFFFFF;
                alternate-background-color: #F4F7F6;
                border: 2px solid #C8DFDB;
                border-radius: 8px;
                gridline-color: #E5ECEA;
                color: #1E293B;
                selection-background-color: #DCEAF5;
                selection-color: #1E293B;
                font-size: 10pt;
            }

            QTableWidget::item {
                color: #1E293B;
                padding: 6px;
                border-right: 1px solid #E5ECEA;
                border-bottom: 1px solid #E5ECEA;
            }

            QTableWidget::item:alternate {
                background-color: #F4F7F6;
                color: #1E293B;
            }

            QTableWidget::item:selected {
                background-color: #DCEAF5;
                color: #1E293B;
            }

            QHeaderView {
                background-color: #2B9E90;
            }

            QHeaderView::section {
                background-color: #2B9E90;
                color: #FFFFFF;
                font-weight: bold;
                font-size: 10pt;
                padding: 8px 6px;
                border: none;
                border-right: 1px solid #24877B;
            }
        """)

        table.doubleClicked.connect(
            self.buka_detail_pengajuan
        )

    def _atur_proporsi_kolom(self, header):
        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeToContents,
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.Stretch,
        )

        header.setSectionResizeMode(
            2,
            QHeaderView.Stretch,
        )

        header.setSectionResizeMode(
            3,
            QHeaderView.Stretch,
        )

        header.setSectionResizeMode(
            4,
            QHeaderView.ResizeToContents,
        )

        header.setSectionResizeMode(
            5,
            QHeaderView.ResizeToContents,
        )

    # HUBUNGKAN TOMBOL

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

    # MENU BAR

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

    # MEMUAT DATA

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
                    str(row[7] or "-"),
                ]

                for col, val in enumerate(items):
                    item = QTableWidgetItem(val)

                    item.setData(
                        Qt.UserRole,
                        row[0],
                    )

                    if col in (0, 4, 5):
                        item.setTextAlignment(
                            Qt.AlignCenter
                        )
                    else:
                        item.setTextAlignment(
                            Qt.AlignLeft | Qt.AlignVCenter
                        )

                    table.setItem(
                        idx,
                        col,
                        item,
                    )

            self._terapkan_tinggi_baris_normal()
            table.setUpdatesEnabled(True)

        except Exception as error:
            self.ui.tableWidget.setUpdatesEnabled(
                True
            )

            QMessageBox.warning(
                self,
                "Gagal Memuat Data",
                f"Data pengajuan gagal dimuat:\n{error}",
            )

    # DETAIL PENGAJUAN

    def buka_detail_pengajuan(self):
        row_idx = self.ui.tableWidget.currentRow()

        if row_idx < 0:
            QMessageBox.warning(
                self,
                "Peringatan",
                "Pilih salah satu pengajuan terlebih dahulu!",
            )
            return

        item = self.ui.tableWidget.item(
            row_idx,
            0,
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
                parent=self,
            )

            dialog.exec_()
            self.load_data()

    # NAVIGASI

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

    # LOGOUT

    def logout(self):
        reply = QMessageBox.question(
            self,
            "Konfirmasi Logout",
            "Apakah Anda yakin ingin keluar dari sistem?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if reply == QMessageBox.Yes:
            from controller.login import LoginController

            self.win = LoginController()
            self.win.show()

            self.close()