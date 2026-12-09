from PyQt5.QtWidgets import (
    QMainWindow, QMessageBox, QHeaderView,
    QAbstractItemView, QAction, QLabel, QPushButton
)
from PyQt5.QtGui import QStandardItemModel, QStandardItem, QFont
from PyQt5.QtCore import Qt, QSize

from ui.kelola_akun_admin import Ui_MainWindow
from model.User import User

TINGGI_BARIS_NORMAL = 34


class AdminKelolaAkunController(QMainWindow):
    def __init__(self, user_data):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user_data
        self.model = User()

        # Simpan state awal widget dari Qt Designer
        self._state_awal = {}
        self._sidebar_buttons = [
            getattr(self.ui, f"pushButton{s}")
            for s in ("", "_2", "_3", "_4", "_5", "_6")
            if getattr(self.ui, f"pushButton{s}", None)
        ]

        # Cari label berdasarkan teks
        self._lbl_judul = self._cari_label("POLINEMA")
        self._lbl_sub_filter = self._cari_label("Pencarian & Filter Akun")
        self._lbl_cari_akun = self._cari_label("Cari Akun")
        self._lbl_filter_akun = self._cari_label("Filter Akun")
        self._lbl_daftar_akun = (
            self._cari_label("Daftar Akun Terdaftar")
            or self._cari_label("Daftar Akun")
        )

        # Set teks & style default label
        label_configs = [
            (self._lbl_sub_filter, "Pencarian & Filter Akun", "color: #36B5A5;"),
            (self._lbl_cari_akun, "Cari Akun :", "color: white;"),
            (self._lbl_filter_akun, "Filter Akun :", "color: white;"),
            (self._lbl_daftar_akun, None, None),
        ]
        for lbl, teks, style in label_configs:
            if lbl:
                if teks:
                    lbl.setText(teks)
                lbl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                if style:
                    lbl.setStyleSheet(style)

        widget_terpantau = [
            self._lbl_judul, self._lbl_sub_filter, self._lbl_cari_akun,
            self._lbl_filter_akun, self._lbl_daftar_akun,
            getattr(self.ui, "scrollArea", None),
            getattr(self.ui, "tableView", None),
            *self._sidebar_buttons,
            *[getattr(self.ui, n, None) for n in (
                "lineEdit", "comboBox", "pushButton_7",
                "pushButton_8", "pushButton_9", "pushButton_10"
            )]
        ]
        for w in widget_terpantau:
            if w and w not in self._state_awal:
                self._state_awal[w] = (
                    w.geometry(),
                    QFont(w.font()),
                    w.iconSize() if isinstance(w, QPushButton) else None
                )

        # Pencarian & Filter
        self.ui.lineEdit.setPlaceholderText("Cari nama / username...")
        self.ui.comboBox.clear()
        self.ui.comboBox.addItems(["Semua", "Admin", "BMN", "OKI"])

        # Setup Tabel
        self.table_model = QStandardItemModel(self)
        tv = self.ui.tableView
        tv.setModel(self.table_model)
        tv.setSelectionBehavior(QAbstractItemView.SelectRows)
        tv.setSelectionMode(QAbstractItemView.SingleSelection)
        tv.setEditTriggers(QAbstractItemView.NoEditTriggers)
        tv.verticalHeader().setVisible(False)
        tv.verticalHeader().setDefaultSectionSize(TINGGI_BARIS_NORMAL)
        tv.horizontalHeader().setFixedHeight(36)
        tv.setWordWrap(True)
        tv.setAlternatingRowColors(True)
        tv.setShowGrid(True)

        if getattr(self.ui, "scrollArea", None):
            self.ui.scrollArea.setWidgetResizable(False)

        self._setup_table_style()

        # Koneksi Event Tombol & Input
        self.ui.pushButton_3.setEnabled(True)
        self.ui.pushButton_3.raise_()

        koneksi = [
            (self.ui.pushButton.clicked, self.buka_dashboard),
            (self.ui.pushButton_3.clicked, self.buka_monitoring_ruang),
            (self.ui.pushButton_4.clicked, self.buka_monitoring_pengajuan),
            (self.ui.pushButton_5.clicked, self.buka_monitoring_peminjaman),
            (self.ui.pushButton_6.clicked, self.logout),
            (self.ui.pushButton_7.clicked, self.load_data),
            (self.ui.lineEdit.returnPressed, self.load_data),
            (self.ui.comboBox.currentTextChanged, self.load_data),
            (self.ui.pushButton_8.clicked, self.buka_tambah_akun),
            (self.ui.pushButton_9.clicked, self.buka_ubah_akun),
            (self.ui.pushButton_10.clicked, self.hapus_akun),
        ]
        for signal, slot in koneksi:
            signal.connect(slot)

        self._setup_menubar()
        self.load_data()
        self._rapikan_posisi()

    def _setup_table_style(self):
        if getattr(self.ui, "scrollArea", None):
            self.ui.scrollArea.setStyleSheet("""
                QScrollArea { background-color: #FFFFFF; border: 2px solid #C8DFDB; border-radius: 8px; }
                QScrollArea > QWidget > QWidget { background-color: #FFFFFF; }
            """)

        self.ui.tableView.setStyleSheet("""
            QTableView {
                background-color: #FFFFFF; alternate-background-color: #F4F7F6;
                color: #1E293B; border: none; gridline-color: #DCE5E3;
                selection-background-color: #DCEAF5; selection-color: #1E293B; font-size: 10pt;
            }
            QTableView::item { color: #1E293B; padding: 6px; border-bottom: 1px solid #E5ECEA; border-right: 1px solid #E5ECEA; }
            QTableView::item:alternate { background-color: #F4F7F6; color: #1E293B; }
            QTableView::item:selected { background-color: #DCEAF5; color: #1E293B; }
            QHeaderView, QHeaderView::section { background-color: #2B9E90; }
            QHeaderView::section {
                color: #FFFFFF; font-weight: bold; font-size: 10pt;
                padding: 8px 6px; border: none; border-right: 1px solid #24877B;
            }
        """)

    def _cari_label(self, teks):
        central = getattr(self.ui, "centralwidget", None) or self.centralWidget()
        if not central:
            return None
        target = teks.strip().rstrip(":").strip().lower()
        return next(
            (lbl for lbl in central.findChildren(QLabel)
             if lbl.text().strip().rstrip(":").strip().lower() == target),
            None
        )

    def _set_pos(self, widget, x, y, w, h, style=None):
        if widget:
            widget.setGeometry(x, y, w, h)
            if style:
                widget.setStyleSheet(style)
            widget.raise_()

    def _kembalikan_posisi_awal(self):
        for w, (geo, font, icon_sz) in self._state_awal.items():
            w.setGeometry(geo)
            w.setFont(QFont(font))
            if icon_sz:
                w.setIconSize(icon_sz)

        if self._lbl_cari_akun:
            self._lbl_cari_akun.setStyleSheet("color: white;")
        if self._lbl_filter_akun:
            self._lbl_filter_akun.setStyleSheet("color: white;")
        if self._lbl_sub_filter:
            self._lbl_sub_filter.setStyleSheet("color: #36B5A5;")
            self._lbl_sub_filter.raise_()

        scroll = getattr(self.ui, "scrollArea", None)
        table = getattr(self.ui, "tableView", None)

        if scroll and table:
            geo_scroll = self._state_awal.get(scroll, (scroll.geometry(),))[0]
            if self._lbl_daftar_akun:
                geo_lbl = self._state_awal.get(self._lbl_daftar_akun, (self._lbl_daftar_akun.geometry(),))[0]
                batas_atas = geo_lbl.bottom() + 8
                if geo_scroll.top() < batas_atas:
                    geo_scroll = geo_scroll.adjusted(0, batas_atas - geo_scroll.top(), 0, 0)
                    scroll.setGeometry(geo_scroll)

            w, h = max(300, geo_scroll.width() - 4), max(180, geo_scroll.height() - 4)
            contents = getattr(self.ui, "scrollAreaWidgetContents", None)
            if contents:
                contents.setGeometry(0, 0, w, h)
            if table.parentWidget() is not scroll:
                table.setParent(scroll)
            table.setGeometry(0, 0, w, h)
            table.show()

        if self._lbl_daftar_akun:
            self._lbl_daftar_akun.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self._lbl_daftar_akun.raise_()

    def _rapikan_posisi(self):
        central = getattr(self.ui, "centralwidget", None) or self.centralWidget()
        if not self._state_awal or not central:
            return

        is_max = self.isMaximized()
        lebar, tinggi = central.width(), central.height()

        if not is_max and lebar <= 860 and tinggi <= 650:
            self._kembalikan_posisi_awal()
            self._atur_proporsi_kolom()
            self._sesuaikan_tinggi_baris()
            return

        # 1. Judul Atas
        y_judul, h_judul = 14, 32
        if self._lbl_judul:
            geo = self._state_awal.get(self._lbl_judul, (self._lbl_judul.geometry(),))[0]
            x_judul = max(20, geo.x())
            h_judul = max(30, geo.height())
            self._set_pos(self._lbl_judul, x_judul, y_judul, max(400, lebar - x_judul - 24), h_judul)

        # 2. Sidebar
        w_side, h_btn, gap_btn = (200, 42, 14) if is_max else (165, 36, 12)
        font_pt, icon_sz = (11, 18) if is_max else (10, 16)
        x_side, y_side = 20, y_judul + h_judul + 14

        for i, btn in enumerate(self._sidebar_buttons):
            self._set_pos(btn, x_side, y_side + i * (h_btn + gap_btn), w_side, h_btn)
            btn.setIconSize(QSize(icon_sz, icon_sz))
            font = QFont(self._state_awal.get(btn, (None, btn.font()))[1])
            font.setPointSizeF(font_pt)
            btn.setFont(font)

        # 3. Konten Kanan & Baris Filter
        x_konten = x_side + w_side + 28
        w_konten = max(480, lebar - x_konten - 24)
        geo_input = self._state_awal.get(self.ui.lineEdit, (None,))[0]
        geo_tambah = self._state_awal.get(self.ui.pushButton_8, (None,))[0]

        h_sub, h_input = 24, max(30, geo_input.height() if geo_input else 32)
        y_filter = y_side + h_sub + 6

        self._set_pos(self._lbl_sub_filter, x_konten, y_side, w_konten, h_sub, "color: #36B5A5;")

        w_combo = 140 if is_max else 120
        w_cari = 98 if is_max else 88
        gap = 10

        w_lbl_cari = max(90, self._lbl_cari_akun.sizeHint().width() + 12) if self._lbl_cari_akun else 90
        self._set_pos(self._lbl_cari_akun, x_konten, y_filter, w_lbl_cari, h_input, "color: white;")

        x_cari = x_konten + w_konten - w_cari
        x_combo = x_cari - gap - w_combo

        if self._lbl_filter_akun:
            w_lbl_filter = max(95, self._lbl_filter_akun.sizeHint().width() + 12)
            x_lbl_filter = x_combo - gap - w_lbl_filter
            self._set_pos(self._lbl_filter_akun, x_lbl_filter, y_filter, w_lbl_filter, h_input, "color: white;")
        else:
            x_lbl_filter = x_combo - gap

        x_input = x_konten + w_lbl_cari + gap
        self._set_pos(self.ui.lineEdit, x_input, y_filter, max(140, x_lbl_filter - gap - x_input), h_input)
        self._set_pos(self.ui.comboBox, x_combo, y_filter, w_combo, h_input)
        self._set_pos(self.ui.pushButton_7, x_cari, y_filter, w_cari, h_input)

        # Baris Label Daftar Akun & Tombol Tambah
        y_tambah = y_filter + h_input + 18
        h_tambah = max(28, geo_tambah.height() if geo_tambah else 34)
        w_tambah = geo_tambah.width() if geo_tambah else 165
        x_tambah = x_konten + w_konten - w_tambah

        self._set_pos(self.ui.pushButton_8, x_tambah, y_tambah, w_tambah, h_tambah)
        if self._lbl_daftar_akun:
            self._lbl_daftar_akun.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self._set_pos(self._lbl_daftar_akun, x_konten, y_tambah, max(220, x_tambah - x_konten - 16), h_tambah)

        # 4. Tombol Ubah & Hapus
        h_crud, w_crud, gap_crud = (40, 145, 16) if is_max else (36, 130, 16)
        y_crud = tinggi - h_crud - 20
        btn_ubah = getattr(self.ui, "pushButton_9", None)
        btn_hapus = getattr(self.ui, "pushButton_10", None)

        if btn_ubah and btn_hapus:
            x_crud = x_konten + max(0, (w_konten - (w_crud * 2 + gap_crud)) // 2)
            self._set_pos(btn_ubah, x_crud, y_crud, w_crud, h_crud)
            self._set_pos(btn_hapus, x_crud + w_crud + gap_crud, y_crud, w_crud, h_crud)
            y_scroll_bawah = y_crud - 14
        else:
            y_scroll_bawah = tinggi - 20

        # 5. Scroll Area & Tabel
        y_scroll = y_tambah + h_tambah + 12
        h_scroll = max(180, y_scroll_bawah - y_scroll)
        scroll = getattr(self.ui, "scrollArea", None)
        table = getattr(self.ui, "tableView", None)

        if scroll:
            scroll.setGeometry(x_konten, y_scroll, w_konten, h_scroll)
            scroll.lower()
            if table:
                w_in, h_in = max(300, w_konten - 4), max(180, h_scroll - 4)
                contents = getattr(self.ui, "scrollAreaWidgetContents", None)
                if contents:
                    contents.setGeometry(0, 0, w_in, h_in)
                if table.parentWidget() is not scroll:
                    table.setParent(scroll)
                table.setGeometry(0, 0, w_in, h_in)
                table.show()

        if self._lbl_daftar_akun:
            self._lbl_daftar_akun.raise_()

        self._atur_proporsi_kolom()
        self._sesuaikan_tinggi_baris()

    def _atur_proporsi_kolom(self):
        header = self.ui.tableView.horizontalHeader()
        header.setStretchLastSection(False)
        for col, mode, width in [
            (0, QHeaderView.Fixed, 60),
            (1, QHeaderView.Stretch, None),
            (2, QHeaderView.Stretch, None),
            (3, QHeaderView.Stretch, None),
            (4, QHeaderView.Fixed, 100),
            (5, QHeaderView.Fixed, 100),
        ]:
            header.setSectionResizeMode(col, mode)
            if width:
                self.ui.tableView.setColumnWidth(col, width)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._rapikan_posisi()

    def _sesuaikan_tinggi_baris(self):
        self.ui.tableView.resizeRowsToContents()
        for row in range(self.table_model.rowCount()):
            if self.ui.tableView.rowHeight(row) < TINGGI_BARIS_NORMAL:
                self.ui.tableView.setRowHeight(row, TINGGI_BARIS_NORMAL)

    def _setup_menubar(self):
        menu_routes = [
            (("dashboard",), self.buka_dashboard),
            (("kelola akun",), self.load_data),
            (("ruang",), self.buka_monitoring_ruang),
            (("pengajuan", "ajuan"), self.buka_monitoring_pengajuan),
            (("peminjaman", "riwayat"), self.buka_monitoring_peminjaman),
            (("profil",), self.buka_profil),
            (("logout", "keluar"), self.logout),
        ]
        for action in self.findChildren(QAction):
            text = action.text().lower().replace("&", "").strip()
            for keys, slot in menu_routes:
                if any(k in text for k in keys):
                    action.triggered.connect(slot)
                    break

    def load_data(self):
        rows = self.model.select_data_tabel(
            keyword=self.ui.lineEdit.text().strip(),
            role_filter=self.ui.comboBox.currentText()
        )
        self.table_model.clear()
        self.table_model.setHorizontalHeaderLabels(
            ["ID", "Username", "Nama/OKI", "No.Wa", "Role", "Status"]
        )
        self._atur_proporsi_kolom()

        for row in rows:
            items = [
                QStandardItem(str(row[0])),
                QStandardItem(f"  {row[1]}"),
                QStandardItem(f"  {row[2]}"),
                QStandardItem(row[3] or "-"),
                QStandardItem(row[4]),
                QStandardItem(row[5]),
            ]
            items[0].setData(row[0], Qt.UserRole)
            for idx in (0, 3, 4, 5):
                items[idx].setTextAlignment(Qt.AlignCenter)
            self.table_model.appendRow(items)

        self._sesuaikan_tinggi_baris()

    def _get_selected_id(self):
        indexes = self.ui.tableView.selectionModel().selectedRows()
        return self.table_model.item(indexes[0].row(), 0).data(Qt.UserRole) if indexes else None

    def buka_tambah_akun(self):
        from controller.dialog_tambah_akun import DialogTambahAkunController
        if DialogTambahAkunController(parent=self).exec_():
            self.load_data()

    def buka_ubah_akun(self):
        id_pengguna = self._get_selected_id()
        if not id_pengguna:
            return QMessageBox.warning(self, "Peringatan", "Pilih salah satu akun pada tabel terlebih dahulu!")
        from controller.dialog_ubah_akun import DialogUbahAkunController
        if DialogUbahAkunController(id_pengguna, parent=self).exec_():
            self.load_data()

    def hapus_akun(self):
        id_pengguna = self._get_selected_id()
        if not id_pengguna:
            return QMessageBox.warning(self, "Peringatan", "Pilih akun yang ingin dihapus terlebih dahulu!")
        if id_pengguna == self.user["id_pengguna"]:
            return QMessageBox.warning(self, "Peringatan", "Tidak dapat menghapus akun yang sedang digunakan login!")

        reply = QMessageBox.question(
            self, "Konfirmasi Hapus", "Apakah Anda yakin ingin menghapus akun ini?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            if self.model.delete_data(id_pengguna):
                QMessageBox.information(self, "Sukses", "Data akun berhasil dihapus.")
                self.load_data()
            else:
                QMessageBox.critical(
                    self, "Gagal Menghapus",
                    "Akun tidak dapat dihapus karena masih memiliki relasi data pengajuan peminjaman!"
                )

    def _pindah_halaman(self, controller_cls, *args):
        try:
            maximized = self.isMaximized()
            self.win = controller_cls(*args)
            self.win.showMaximized() if maximized else self.win.show()
            self.close()
        except Exception as error:
            QMessageBox.warning(self, "Gagal Membuka Halaman", str(error))

    def buka_dashboard(self):
        from controller.dashboard_admin import DashboardAdminController
        self._pindah_halaman(DashboardAdminController, self.user)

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
        reply = QMessageBox.question(
            self, "Konfirmasi Logout", "Apakah Anda yakin ingin keluar dari sistem?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            from controller.login import LoginController
            self.win = LoginController()
            self.win.show()
            self.close()