from PyQt5.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QAction,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QSizePolicy
)
from PyQt5.QtCore import Qt, QSize

from ui.dashboard_admin import Ui_MainWindow
from model.User import User


class DashboardAdminController(QMainWindow):
    def __init__(self, user_data):
        super().__init__()

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user_data
        self.model = User()

        # Susunan dashboard mengikuti file UI Designer
        self._setup_responsive_layout()

        # Pengaturan tabel
        self._setup_table()

        # Label kartu ringkasan
        self.ui.label_2.setText("Akun OKI :")
        self.ui.label_5.setText("Akun BMN :")
        self.ui.label_7.setText("Akun Admin :")

        # Angka ringkasan
        self.ui.label_4.setAlignment(Qt.AlignCenter)
        self.ui.label_6.setAlignment(Qt.AlignCenter)
        self.ui.label_8.setAlignment(Qt.AlignCenter)
        self.ui.label_10.setAlignment(Qt.AlignCenter)

        # Klik dua kali tabel untuk detail pengajuan
        self.ui.tableWidget.doubleClicked.connect(
            self.buka_detail_pengajuan
        )

        # Tombol sidebar
        self.ui.pushButton.clicked.connect(
            self.load_data
        )

        self.ui.pushButton_2.clicked.connect(
            self.buka_kelola_akun
        )

        self.ui.pushButton_3.clicked.connect(
            self.buka_monitoring_ruang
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

        self._setup_menubar()
        self.load_data()
        self._apply_sidebar_button_sizes(self.isMaximized())

    # =====================================================
    # PENYESUAIAN UKURAN TOMBOL SIDEBAR (NORMAL & MAXIMIZE)
    # =====================================================
    def _apply_sidebar_button_sizes(self, is_max: bool):
        sidebar_buttons = [
            self.ui.pushButton,
            self.ui.pushButton_2,
            self.ui.pushButton_3,
            self.ui.pushButton_4,
            self.ui.pushButton_5,
            self.ui.pushButton_6
        ]

        if is_max:
            min_w, max_w, height_btn, font_pt, icon_sz = 195, 230, 46, 11, 20
        else:
            min_w, max_w, height_btn, font_pt, icon_sz = 155, 185, 38, 10, 16

        for button in sidebar_buttons:
            button.setMinimumWidth(min_w)
            button.setMaximumWidth(max_w)
            button.setMinimumHeight(height_btn)
            button.setMaximumHeight(height_btn)
            button.setSizePolicy(
                QSizePolicy.Fixed,
                QSizePolicy.Fixed
            )
            button.setIconSize(QSize(icon_sz, icon_sz))

            font = button.font()
            font.setPointSize(font_pt)
            button.setFont(font)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_sidebar_button_sizes(self.isMaximized())

    # =====================================================
    # RESPONSIVE LAYOUT DASHBOARD
    # =====================================================
    def _setup_responsive_layout(self):
        central = self.ui.centralwidget

        # Hindari layout bertumpuk
        if central.layout() is not None:
            return

        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(
            20, 12, 20, 18
        )
        root_layout.setSpacing(14)

        # HEADER
        root_layout.addWidget(self.ui.label_3)

        # BODY: SIDEBAR + KONTEN
        body_layout = QHBoxLayout()
        body_layout.setSpacing(22)

        # ================= SIDEBAR =================
        sidebar_layout = QVBoxLayout()
        sidebar_layout.setSpacing(12)

        sidebar_buttons = [
            self.ui.pushButton,
            self.ui.pushButton_2,
            self.ui.pushButton_3,
            self.ui.pushButton_4,
            self.ui.pushButton_5,
            self.ui.pushButton_6
        ]

        for button in sidebar_buttons:
            button.setMinimumWidth(155)
            button.setMaximumWidth(185)
            button.setFixedHeight(38)
            sidebar_layout.addWidget(button)

        sidebar_layout.addStretch(1)

        # ================= KONTEN UTAMA =================
        content_layout = QVBoxLayout()
        content_layout.setSpacing(12)

        content_layout.addWidget(self.ui.label)

        # KARTU RINGKASAN
        cards_layout = QGridLayout()
        cards_layout.setHorizontalSpacing(14)
        cards_layout.setVerticalSpacing(12)

        frames = [
            self.ui.frame,
            self.ui.frame_2,
            self.ui.frame_3
        ]

        label_pairs = [
            (self.ui.label_2, self.ui.label_4),
            (self.ui.label_5, self.ui.label_6),
            (self.ui.label_7, self.ui.label_8)
        ]

        for index, frame in enumerate(frames):
            frame.setMinimumHeight(46)
            frame.setMaximumHeight(54)
            frame.setSizePolicy(
                QSizePolicy.Expanding,
                QSizePolicy.Fixed
            )

            frame_layout = frame.layout()

            if frame_layout is None:
                frame_layout = QHBoxLayout(frame)
                frame_layout.setContentsMargins(
                    14, 6, 14, 6
                )
                frame_layout.setSpacing(8)
            else:
                frame_layout.setContentsMargins(
                    14, 6, 14, 6
                )
                frame_layout.setSpacing(8)

            label_judul, label_angka = label_pairs[index]

            label_judul.setMinimumWidth(90)
            label_judul.setMaximumWidth(120)
            label_judul.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            label_judul.setSizePolicy(
                QSizePolicy.Preferred,
                QSizePolicy.Preferred
            )

            label_angka.setMinimumWidth(36)
            label_angka.setAlignment(Qt.AlignCenter | Qt.AlignVCenter)
            label_angka.setSizePolicy(
                QSizePolicy.Expanding,
                QSizePolicy.Preferred
            )

            # Bersihkan widget lama jika layout sudah ada sebelumnya
            while frame_layout.count():
                item = frame_layout.takeAt(0)
                w = item.widget()
                if w is not None and w not in (label_judul, label_angka):
                    w.setParent(None)

            frame_layout.addWidget(label_judul, 0)
            frame_layout.addWidget(label_angka, 1)

            cards_layout.addWidget(
                frame,
                0,
                index
            )

        # Semua kartu memiliki lebar seimbang
        for column in range(3):
            cards_layout.setColumnStretch(
                column,
                1
            )

        content_layout.addLayout(cards_layout)

        # KARTU TOTAL PEMINJAMAN DISETUJUI
        self.ui.frame_4.setMinimumHeight(46)
        self.ui.frame_4.setMaximumHeight(54)

        self.ui.frame_4.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed
        )

        frame4_layout = self.ui.frame_4.layout()

        if frame4_layout is None:
            frame4_layout = QHBoxLayout(
                self.ui.frame_4
            )

        frame4_layout.setContentsMargins(
            14, 6, 14, 6
        )
        frame4_layout.setSpacing(10)

        while frame4_layout.count():
            item = frame4_layout.takeAt(0)
            w = item.widget()
            if w is not None and w not in (self.ui.label_9, self.ui.label_10):
                w.setParent(None)

        self.ui.label_9.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.ui.label_9.setSizePolicy(
            QSizePolicy.Preferred,
            QSizePolicy.Preferred
        )

        self.ui.label_10.setMinimumWidth(36)
        self.ui.label_10.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.ui.label_10.setSizePolicy(
            QSizePolicy.Preferred,
            QSizePolicy.Preferred
        )

        frame4_layout.addStretch(1)
        frame4_layout.addWidget(self.ui.label_9, 0)
        frame4_layout.addWidget(self.ui.label_10, 0)
        frame4_layout.addStretch(1)

        content_layout.addWidget(
            self.ui.frame_4
        )

        # JUDUL AKTIVITAS
        content_layout.addWidget(
            self.ui.label_11
        )

        # TABEL
        # Tabel akan mengisi sisa ruang konten
        self.ui.tableWidget.setMinimumHeight(260)

        self.ui.tableWidget.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding
        )

        content_layout.addWidget(
            self.ui.tableWidget,
            stretch=1
        )

        # GABUNGKAN SIDEBAR DAN KONTEN
        body_layout.addLayout(
            sidebar_layout
        )

        body_layout.addLayout(
            content_layout,
            stretch=1
        )

        root_layout.addLayout(
            body_layout,
            stretch=1
        )

    # =====================================================
    # PENGATURAN TABEL
    # =====================================================
    def _setup_table(self):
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

        # Ukuran tabel mengikuti ruang konten
        table.setMinimumHeight(260)

        table.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding
        )

        # Pengaturan header kolom
        header = table.horizontalHeader()

        header.setMinimumHeight(38)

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

        # Pengaturan baris
        table.verticalHeader().setVisible(False)

        table.verticalHeader().setDefaultSectionSize(
            42
        )

        table.verticalHeader().setMinimumSectionSize(
            35
        )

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

        table.setWordWrap(True)
        table.setAlternatingRowColors(True)

        # Tampilan tabel
        table.setStyleSheet("""
            QTableWidget {
                background-color: #FFFFFF;
                border: 2px solid #C8DFDB;
                border-radius: 8px;
                gridline-color: #E5ECEA;
                selection-background-color: #DCEAF5;
                selection-color: #263F55;
                font-size: 10pt;
            }

            QHeaderView::section {
                background-color: #3368A0;
                color: #FFFFFF;
                font-weight: bold;
                padding: 8px;
                border: none;
            }

            QTableWidget::item {
                padding: 6px;
            }
        """)

    # =====================================================
    # MENU BAR
    # =====================================================
    def _setup_menubar(self):
        for act in self.findChildren(QAction):
            teks = (
                act.text()
                .lower()
                .replace("&", "")
                .strip()
            )

            if "dashboard" in teks:
                act.triggered.connect(
                    self.load_data
                )

            elif "kelola akun" in teks:
                act.triggered.connect(
                    self.buka_kelola_akun
                )

            elif "ruang" in teks:
                act.triggered.connect(
                    self.buka_monitoring_ruang
                )

            elif (
                "pengajuan" in teks
                or "ajuan" in teks
            ):
                act.triggered.connect(
                    self.buka_monitoring_pengajuan
                )

            elif (
                "peminjaman" in teks
                or "riwayat" in teks
            ):
                act.triggered.connect(
                    self.buka_monitoring_peminjaman
                )

            elif "profil" in teks:
                act.triggered.connect(
                    self.buka_profil
                )

            elif (
                "logout" in teks
                or "keluar" in teks
            ):
                act.triggered.connect(
                    self.logout
                )

    # =====================================================
    # LOAD DATA DASHBOARD
    # =====================================================
    def load_data(self):
        try:
            stat = self.model.get_statistik_dashboard()

            self.ui.label_4.setText(
                str(stat.get("OKI", 0))
            )

            self.ui.label_6.setText(
                str(stat.get("BMN", 0))
            )

            self.ui.label_8.setText(
                str(stat.get("Admin", 0))
            )

            self.ui.label_10.setText(
                str(stat.get("Disetujui", 0))
            )

            self.ui.label_11.setText(
                "Aktivitas Pengajuan Terbaru"
            )

            rows = self.model.select_pengajuan_admin(
                "Semua"
            )

            table = self.ui.tableWidget

            table.setRowCount(
                len(rows)
            )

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

                    # Kolom ID dan status rata tengah
                    if col in (0, 5):
                        item.setTextAlignment(
                            Qt.AlignCenter
                        )

                    table.setItem(
                        idx,
                        col,
                        item
                    )

            # Jangan resize semua baris berdasarkan isi,
            # agar tinggi baris tetap konsisten dan rapi.
            table.verticalHeader().setDefaultSectionSize(
                42
            )

        except Exception as e:
            QMessageBox.warning(
                self,
                "Gagal Memuat Dashboard",
                f"Data dashboard gagal dimuat:\n{e}"
            )

    # =====================================================
    # DETAIL PENGAJUAN
    # =====================================================
    def buka_detail_pengajuan(self):
        row_idx = self.ui.tableWidget.currentRow()

        if row_idx < 0:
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

        from controller.dialog_detail_pengajuan import (
            DialogDetailPengajuanController
        )

        dialog = DialogDetailPengajuanController(
            id_pengajuan,
            parent=self
        )

        dialog.exec_()

        self.load_data()

    # =====================================================
    # PINDAH HALAMAN
    # =====================================================
    def _pindah_halaman(
        self,
        controller_cls,
        *args
    ):
        kondisi_maximize = self.isMaximized()

        self.win = controller_cls(*args)

        if kondisi_maximize:
            self.win.showMaximized()
        else:
            self.win.show()

        self.close()

    # =====================================================
    # NAVIGASI
    # =====================================================
    def buka_kelola_akun(self):
        from controller.admin_kelola_akun import (
            AdminKelolaAkunController
        )

        self._pindah_halaman(
            AdminKelolaAkunController,
            self.user
        )

    def buka_monitoring_ruang(self):
        from controller.admin_monitoring_ruang import (
            AdminMonitoringRuangController
        )

        self._pindah_halaman(
            AdminMonitoringRuangController,
            self.user
        )

    def buka_monitoring_pengajuan(self):
        from controller.admin_monitoring_pengajuan import (
            AdminMonitoringPengajuanController
        )

        self._pindah_halaman(
            AdminMonitoringPengajuanController,
            self.user
        )

    def buka_monitoring_peminjaman(self):
        from controller.admin_monitoring_peminjaman import (
            AdminMonitoringPeminjamanController
        )

        self._pindah_halaman(
            AdminMonitoringPeminjamanController,
            self.user
        )

    def buka_profil(self):
        from controller.admin_lihat_profil import (
            AdminLihatProfilController
        )

        self._pindah_halaman(
            AdminLihatProfilController,
            self.user
        )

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