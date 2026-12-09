from PyQt5.QtWidgets import (
    QMainWindow, QMessageBox, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QAction, QVBoxLayout, QHBoxLayout,
    QGridLayout, QSizePolicy
)
from PyQt5.QtCore import Qt, QSize

from ui.dashboard_admin import Ui_MainWindow
from model.User import User

TABLE_STYLE = """
    QTableWidget {
        background-color: #FFFFFF; border: 2px solid #C8DFDB; border-radius: 8px;
        gridline-color: #E5ECEA; selection-background-color: #DCEAF5;
        selection-color: #263F55; font-size: 10pt;
    }
    QHeaderView::section {
        background-color: #3368A0; color: #FFFFFF; font-weight: bold;
        padding: 8px; border: none;
    }
    QTableWidget::item { padding: 6px; }
"""


class DashboardAdminController(QMainWindow):
    def __init__(self, user_data):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user_data
        self.model = User()
        self.win = None

        self._sidebar_buttons = [
            self.ui.pushButton, self.ui.pushButton_2, self.ui.pushButton_3,
            self.ui.pushButton_4, self.ui.pushButton_5, self.ui.pushButton_6
        ]

        self._setup_responsive_layout()
        self._setup_table()

        self.ui.label_2.setText("Akun OKI :")
        self.ui.label_5.setText("Akun BMN :")
        self.ui.label_7.setText("Akun Admin :")
        for lbl in (self.ui.label_4, self.ui.label_6, self.ui.label_8, self.ui.label_10):
            lbl.setAlignment(Qt.AlignCenter)

        # Koneksi Event & Menubar
        self.ui.tableWidget.doubleClicked.connect(self.buka_detail_pengajuan)
        nav_slots = [
            self.load_data, self.buka_kelola_akun, self.buka_monitoring_ruang,
            self.buka_monitoring_pengajuan, self.buka_monitoring_peminjaman, self.logout
        ]
        for btn, slot in zip(self._sidebar_buttons, nav_slots):
            btn.clicked.connect(slot)

        self._setup_menubar()
        self.load_data()
        self._apply_sidebar_button_sizes(self.isMaximized())

    def _apply_sidebar_button_sizes(self, is_max: bool):
        min_w, max_w, h_btn, font_pt, icon_sz = (195, 230, 46, 11, 20) if is_max else (155, 185, 38, 10, 16)
        for btn in self._sidebar_buttons:
            btn.setMinimumWidth(min_w)
            btn.setMaximumWidth(max_w)
            btn.setFixedHeight(h_btn)
            btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            btn.setIconSize(QSize(icon_sz, icon_sz))
            font = btn.font()
            font.setPointSize(font_pt)
            btn.setFont(font)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_sidebar_button_sizes(self.isMaximized())

    @staticmethod
    def _clear_layout_except(layout, keep_widgets):
        while layout.count():
            w = layout.takeAt(0).widget()
            if w is not None and w not in keep_widgets:
                w.setParent(None)

    def _setup_responsive_layout(self):
        central = self.ui.centralwidget
        if central.layout() is not None:
            return

        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(20, 12, 20, 18)
        root_layout.setSpacing(14)
        root_layout.addWidget(self.ui.label_3)

        body_layout = QHBoxLayout()
        body_layout.setSpacing(22)

        # Sidebar
        sidebar_layout = QVBoxLayout()
        sidebar_layout.setSpacing(12)
        for btn in self._sidebar_buttons:
            btn.setMinimumWidth(155)
            btn.setMaximumWidth(185)
            btn.setFixedHeight(38)
            sidebar_layout.addWidget(btn)
        sidebar_layout.addStretch(1)

        # Konten Utama
        content_layout = QVBoxLayout()
        content_layout.setSpacing(12)
        content_layout.addWidget(self.ui.label)

        cards_layout = QGridLayout()
        cards_layout.setHorizontalSpacing(14)
        cards_layout.setVerticalSpacing(12)

        cards = [
            (self.ui.frame, self.ui.label_2, self.ui.label_4),
            (self.ui.frame_2, self.ui.label_5, self.ui.label_6),
            (self.ui.frame_3, self.ui.label_7, self.ui.label_8),
        ]
        for idx, (frame, lbl_judul, lbl_angka) in enumerate(cards):
            frame.setMinimumHeight(46)
            frame.setMaximumHeight(54)
            frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

            f_layout = frame.layout() or QHBoxLayout(frame)
            f_layout.setContentsMargins(14, 6, 14, 6)
            f_layout.setSpacing(8)
            self._clear_layout_except(f_layout, (lbl_judul, lbl_angka))

            lbl_judul.setMinimumWidth(90)
            lbl_judul.setMaximumWidth(120)
            lbl_judul.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            lbl_judul.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)

            lbl_angka.setMinimumWidth(36)
            lbl_angka.setAlignment(Qt.AlignCenter | Qt.AlignVCenter)
            lbl_angka.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

            f_layout.addWidget(lbl_judul, 0)
            f_layout.addWidget(lbl_angka, 1)
            cards_layout.addWidget(frame, 0, idx)
            cards_layout.setColumnStretch(idx, 1)

        content_layout.addLayout(cards_layout)

        # Kartu Total Peminjaman Disetujui
        f4 = self.ui.frame_4
        f4.setMinimumHeight(46)
        f4.setMaximumHeight(54)
        f4.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        f4_layout = f4.layout() or QHBoxLayout(f4)
        f4_layout.setContentsMargins(14, 6, 14, 6)
        f4_layout.setSpacing(10)
        self._clear_layout_except(f4_layout, (self.ui.label_9, self.ui.label_10))

        self.ui.label_9.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.ui.label_9.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self.ui.label_10.setMinimumWidth(36)
        self.ui.label_10.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.ui.label_10.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)

        f4_layout.addStretch(1)
        f4_layout.addWidget(self.ui.label_9, 0)
        f4_layout.addWidget(self.ui.label_10, 0)
        f4_layout.addStretch(1)
        content_layout.addWidget(f4)

        # Judul & Tabel Aktivitas
        content_layout.addWidget(self.ui.label_11)
        self.ui.tableWidget.setMinimumHeight(260)
        self.ui.tableWidget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        content_layout.addWidget(self.ui.tableWidget, stretch=1)

        body_layout.addLayout(sidebar_layout)
        body_layout.addLayout(content_layout, stretch=1)
        root_layout.addLayout(body_layout, stretch=1)

    def _setup_table(self):
        table = self.ui.tableWidget
        table.setColumnCount(6)
        table.setHorizontalHeaderLabels(["ID", "OKI", "Kegiatan", "Ruang", "Waktu Pinjam", "Status"])
        table.setMinimumHeight(260)
        table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        table.setStyleSheet(TABLE_STYLE)

        header = table.horizontalHeader()
        header.setMinimumHeight(38)
        for col in range(6):
            mode = QHeaderView.ResizeToContents if col in (0, 4, 5) else QHeaderView.Stretch
            header.setSectionResizeMode(col, mode)

        vh = table.verticalHeader()
        vh.setVisible(False)
        vh.setDefaultSectionSize(42)
        vh.setMinimumSectionSize(35)

        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setWordWrap(True)
        table.setAlternatingRowColors(True)

    def _setup_menubar(self):
        routes = [
            (("dashboard",), self.load_data),
            (("kelola akun",), self.buka_kelola_akun),
            (("ruang",), self.buka_monitoring_ruang),
            (("pengajuan", "ajuan"), self.buka_monitoring_pengajuan),
            (("peminjaman", "riwayat"), self.buka_monitoring_peminjaman),
            (("profil",), self.buka_profil),
            (("logout", "keluar"), self.logout),
        ]
        for act in self.findChildren(QAction):
            teks = act.text().lower().replace("&", "").strip()
            for keys, slot in routes:
                if any(k in teks for k in keys):
                    act.triggered.connect(slot)
                    break

    def load_data(self):
        try:
            stat = self.model.get_statistik_dashboard()
            self.ui.label_4.setText(str(stat.get("OKI", 0)))
            self.ui.label_6.setText(str(stat.get("BMN", 0)))
            self.ui.label_8.setText(str(stat.get("Admin", 0)))
            self.ui.label_10.setText(str(stat.get("Disetujui", 0)))
            self.ui.label_11.setText("Aktivitas Pengajuan Terbaru")

            rows = self.model.select_pengajuan_admin("Semua")
            table = self.ui.tableWidget
            table.setRowCount(len(rows))

            for idx, row in enumerate(rows):
                waktu = f"{row[5].strftime('%d-%m-%Y %H:%M')} s/d {row[6].strftime('%H:%M')}" if row[5] and row[6] else "-"
                vals = [str(row[0]), str(row[1] or "-"), str(row[2] or "-"), f"{row[3] or '-'} - {row[4] or '-'}", waktu, str(row[7] or "-")]
                for col, val in enumerate(vals):
                    item = QTableWidgetItem(val)
                    item.setData(Qt.UserRole, row[0])
                    if col in (0, 5):
                        item.setTextAlignment(Qt.AlignCenter)
                    table.setItem(idx, col, item)

            table.verticalHeader().setDefaultSectionSize(42)
        except Exception as e:
            QMessageBox.warning(self, "Gagal Memuat Dashboard", f"Data dashboard gagal dimuat:\n{e}")

    def buka_detail_pengajuan(self):
        row_idx = self.ui.tableWidget.currentRow()
        if row_idx < 0:
            return
        item = self.ui.tableWidget.item(row_idx, 0)
        if item:
            from controller.dialog_detail_pengajuan import DialogDetailPengajuanController
            DialogDetailPengajuanController(item.data(Qt.UserRole), parent=self).exec_()
            self.load_data()

    def _pindah_halaman(self, controller_cls, *args):
        is_max = self.isMaximized()
        self.win = controller_cls(*args)
        self.win.showMaximized() if is_max else self.win.show()
        self.close()

    def buka_kelola_akun(self):
        from controller.admin_kelola_akun import AdminKelolaAkunController
        self._pindah_halaman(AdminKelolaAkunController, self.user)

    def buka_monitoring_ruang(self):
        from controller.admin_monitoring_ruang import AdminMonitoringRuangController
        self._pindah_halaman(AdminMonitoringRuangController, self.user)

    def buka_monitoring_pengajuan(self):
        from controller.admin_monitoring_pengajuan import AdminMonitoringPengajuanController
        self._pindah_halaman(AdminMonitoringPengajuanController, self.user)

    def buka_monitoring_peminjaman(self):
        from controller.admin_monitoring_peminjaman import AdminMonitoringPeminjamanController
        self._pindah_halaman(AdminMonitoringPeminjamanController, self.user)

    def buka_profil(self):
        from controller.admin_lihat_profil import AdminLihatProfilController
        self._pindah_halaman(AdminLihatProfilController, self.user)

    def logout(self):
        if QMessageBox.question(self, "Konfirmasi Logout", "Apakah Anda yakin ingin keluar dari sistem?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            from controller.login import LoginController
            self.win = LoginController()
            self.win.show()
            self.close()