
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

        # =====================================================
        # SIMPAN GEOMETRY AWAL QT DESIGNER
        # =====================================================
        self._geometry_awal = {}
        self._font_awal = {}
        self._icon_awal = {}

        self._sidebar_buttons = [
            getattr(self.ui, name)
            for name in (
                "pushButton", "pushButton_2", "pushButton_3",
                "pushButton_4", "pushButton_5", "pushButton_6"
            )
            if getattr(self.ui, name, None) is not None
        ]

        self._crud_buttons = [
            getattr(self.ui, name)
            for name in ("pushButton_8", "pushButton_9", "pushButton_10")
            if getattr(self.ui, name, None) is not None
        ]

        self._filter_widgets = [
            widget for widget in (
                getattr(self.ui, "lineEdit", None),
                getattr(self.ui, "comboBox", None),
                getattr(self.ui, "pushButton_7", None)
            )
            if widget is not None
        ]

        # Cari label dari teks yang sudah ada di Qt Designer
        self._lbl_judul = self._cari_label_by_teks("POLINEMA")
        self._lbl_sub_filter = self._cari_label_by_teks("Pencarian")
        self._lbl_cari_akun = self._cari_label_by_teks("Cari Akun")
        self._lbl_filter_akun = (
            self._cari_label_by_teks("Filter Akun")
            or self._cari_label_by_teks("Filter")
        )
        self._lbl_daftar_akun = self._cari_label_by_teks("Daftar Akun")

        if self._lbl_filter_akun is not None:
            self._lbl_filter_akun.setText("Filter Akun :")
            self._lbl_filter_akun.setStyleSheet("color: white;")

        # Simpan widget yang perlu dikembalikan ke posisi awal
        widget_terpantau = [
            self._lbl_judul,
            self._lbl_sub_filter,
            self._lbl_cari_akun,
            self._lbl_filter_akun,
            self._lbl_daftar_akun,
            getattr(self.ui, "scrollArea", None),
            getattr(self.ui, "tableView", None),
            *self._sidebar_buttons,
            *self._crud_buttons,
            *self._filter_widgets
        ]

        for widget in widget_terpantau:
            if widget is None or widget in self._geometry_awal:
                continue

            self._geometry_awal[widget] = widget.geometry()
            self._font_awal[widget] = QFont(widget.font())

            if isinstance(widget, QPushButton):
                self._icon_awal[widget] = widget.iconSize()

        # =====================================================
        # PENCARIAN DAN FILTER
        # =====================================================
        self.ui.lineEdit.setPlaceholderText(
            "Cari nama / username..."
        )

        self.ui.comboBox.clear()
        self.ui.comboBox.addItems([
            "Semua", "Admin", "BMN", "OKI"
        ])

        # =====================================================
        # MODEL TABEL
        # =====================================================
        self.table_model = QStandardItemModel(self)
        self.ui.tableView.setModel(self.table_model)

        self.ui.tableView.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )
        self.ui.tableView.setSelectionMode(
            QAbstractItemView.SingleSelection
        )
        self.ui.tableView.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

        self.ui.tableView.verticalHeader().setVisible(False)
        self.ui.tableView.setWordWrap(True)
        self.ui.tableView.setAlternatingRowColors(True)
        self.ui.tableView.setShowGrid(True)

        self.ui.tableView.horizontalHeader().setFixedHeight(36)
        self.ui.tableView.verticalHeader().setDefaultSectionSize(
            TINGGI_BARIS_NORMAL
        )

        if getattr(self.ui, "scrollArea", None) is not None:
            self.ui.scrollArea.setWidgetResizable(False)

        self._setup_table_style()

        # =====================================================
        # NAVIGASI SIDEBAR
        # =====================================================
        self.ui.pushButton.clicked.connect(self.buka_dashboard)

        self.ui.pushButton_3.setEnabled(True)
        self.ui.pushButton_3.raise_()
        self.ui.pushButton_3.clicked.connect(
            self.buka_monitoring_ruang
        )

        self.ui.pushButton_4.clicked.connect(
            self.buka_monitoring_pengajuan
        )
        self.ui.pushButton_5.clicked.connect(
            self.buka_monitoring_peminjaman
        )
        self.ui.pushButton_6.clicked.connect(self.logout)

        # =====================================================
        # FILTER DAN CRUD
        # =====================================================
        self.ui.pushButton_7.clicked.connect(self.load_data)
        self.ui.lineEdit.returnPressed.connect(self.load_data)
        self.ui.comboBox.currentTextChanged.connect(self.load_data)

        self.ui.pushButton_8.clicked.connect(self.buka_tambah_akun)
        self.ui.pushButton_9.clicked.connect(self.buka_ubah_akun)
        self.ui.pushButton_10.clicked.connect(self.hapus_akun)

        self._setup_menubar()
        self.load_data()
        self._rapikan_posisi()

    # =====================================================
    # STYLE TABEL
    # =====================================================
    def _setup_table_style(self):
        if getattr(self.ui, "scrollArea", None) is not None:
            self.ui.scrollArea.setStyleSheet("""
                QScrollArea {
                    background-color: #FFFFFF;
                    border: 2px solid #C8DFDB;
                    border-radius: 8px;
                }
                QScrollArea > QWidget > QWidget {
                    background-color: #FFFFFF;
                }
            """)

        self.ui.tableView.setStyleSheet("""
            QTableView {
                background-color: #FFFFFF;
                alternate-background-color: #F4F7F6;
                color: #1E293B;
                border: none;
                gridline-color: #DCE5E3;
                selection-background-color: #DCEAF5;
                selection-color: #1E293B;
                font-size: 10pt;
            }
            QTableView::item {
                color: #1E293B;
                padding: 6px;
                border-bottom: 1px solid #E5ECEA;
                border-right: 1px solid #E5ECEA;
            }
            QTableView::item:alternate {
                background-color: #F4F7F6;
                color: #1E293B;
            }
            QTableView::item:selected {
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

    # =====================================================
    # CARI LABEL BERDASARKAN TEKS
    # =====================================================
    def _cari_label_by_teks(self, kata_kunci):
        central = (
            getattr(self.ui, "centralwidget", None)
            or self.centralWidget()
        )

        if central is None:
            return None

        for label in central.findChildren(QLabel):
            if kata_kunci.lower() in label.text().lower():
                return label

        return None

    # =====================================================
    # KEMBALIKAN POSISI AWAL QT DESIGNER
    # =====================================================
    def _kembalikan_posisi_awal(self):
        for widget, geometry in self._geometry_awal.items():
            widget.setGeometry(geometry)

        for widget, font in self._font_awal.items():
            widget.setFont(QFont(font))

        for widget, icon_size in self._icon_awal.items():
            widget.setIconSize(icon_size)

        # Warna Filter Akun tetap putih
        if self._lbl_filter_akun is not None:
            self._lbl_filter_akun.setStyleSheet("color: white;")

        if self._lbl_sub_filter is not None:
            self._lbl_sub_filter.raise_()

        scroll = getattr(self.ui, "scrollArea", None)
        table = getattr(self.ui, "tableView", None)

        if scroll is not None and table is not None:
            geo_scroll = self._geometry_awal.get(
                scroll, scroll.geometry()
            )

            width = max(300, geo_scroll.width() - 4)
            height = max(180, geo_scroll.height() - 4)

            contents = getattr(
                self.ui, "scrollAreaWidgetContents", None
            )

            if contents is not None:
                contents.setGeometry(0, 0, width, height)

            if table.parentWidget() is not scroll:
                table.setParent(scroll)

            table.setGeometry(0, 0, width, height)
            table.show()

    # =====================================================
    # ATUR POSISI RESPONSIVE
    # =====================================================
    def _rapikan_posisi(self):
        if not self._geometry_awal:
            return

        central = (
            getattr(self.ui, "centralwidget", None)
            or self.centralWidget()
        )

        if central is None:
            return

        is_max = self.isMaximized()
        lebar = central.width()
        tinggi = central.height()

        # Mode normal mengembalikan susunan Qt Designer
        if not is_max and lebar <= 860 and tinggi <= 650:
            self._kembalikan_posisi_awal()
            self._atur_proporsi_kolom()
            self._sesuaikan_tinggi_baris()
            return

        # =====================================================
        # 1. JUDUL ATAS
        # =====================================================
        if self._lbl_judul is not None:
            geo = self._geometry_awal.get(
                self._lbl_judul,
                self._lbl_judul.geometry()
            )

            x = max(20, geo.x())
            y = max(12, geo.y())

            self._lbl_judul.setGeometry(
                x, y, max(400, lebar - x - 24),
                max(30, geo.height())
            )
            self._lbl_judul.raise_()

        # =====================================================
        # 2. SIDEBAR
        # =====================================================
        lebar_sidebar = 200 if is_max else 160
        tinggi_btn = 42 if is_max else 36
        jarak_btn = 14 if is_max else 12
        font_pt = 11 if is_max else 10
        icon_size = 18 if is_max else 16

        geo_btn = (
            self._geometry_awal.get(
                self._sidebar_buttons[0],
                self._sidebar_buttons[0].geometry()
            )
            if self._sidebar_buttons else None
        )

        x_sidebar = max(20, geo_btn.x()) if geo_btn else 20
        y_sidebar = max(56, geo_btn.y()) if geo_btn else 56

        for index, button in enumerate(self._sidebar_buttons):
            y = y_sidebar + index * (tinggi_btn + jarak_btn)

            button.setGeometry(
                x_sidebar, y, lebar_sidebar, tinggi_btn
            )

            button.setIconSize(QSize(icon_size, icon_size))

            font = QFont(
                self._font_awal.get(button, button.font())
            )
            font.setPointSizeF(font_pt)
            button.setFont(font)
            button.raise_()

        # =====================================================
        # 3. AREA KONTEN KANAN
        # =====================================================
        x_konten = x_sidebar + lebar_sidebar + 24
        lebar_konten = max(
            480, lebar - x_konten - 24
        )

        geo_sub = self._geometry_awal.get(
            self._lbl_sub_filter
        )
        geo_cari = self._geometry_awal.get(
            self._lbl_cari_akun
        )
        geo_input = self._geometry_awal.get(
            self.ui.lineEdit
        )
        geo_tambah = self._geometry_awal.get(
            self.ui.pushButton_8
        )
        geo_daftar = self._geometry_awal.get(
            self._lbl_daftar_akun
        )

        # -----------------------------------------------------
        # JUDUL: PENCARIAN & FILTER AKUN
        # Hanya satu kali pengaturan geometry
        # -----------------------------------------------------
        if self._lbl_sub_filter is not None:
            tinggi_judul = (
                max(24, geo_sub.height())
                if geo_sub is not None else 24
            )

            self._lbl_sub_filter.setGeometry(
                x_konten, 12, lebar_konten, tinggi_judul
            )
            self._lbl_sub_filter.setStyleSheet(
                "color: #36B5A5;"
            )
            self._lbl_sub_filter.raise_()

        # -----------------------------------------------------
        # BARIS FILTER
        # -----------------------------------------------------
        y_filter = (
            geo_input.y()
            if geo_input is not None
            else (geo_cari.y() if geo_cari else 36)
        )

        tinggi_input = max(
            28,
            geo_input.height() if geo_input else 30
        )

        w_label_cari = 82
        w_label_filter = 92
        w_combo = 135 if is_max else 120
        w_button_cari = 96 if is_max else 88
        gap = 8

        # Label Cari Akun
        if self._lbl_cari_akun is not None:
            w_label_cari = max(
                72,
                self._lbl_cari_akun.sizeHint().width() + 6
            )

            self._lbl_cari_akun.setGeometry(
                x_konten, y_filter,
                w_label_cari, tinggi_input
            )
            self._lbl_cari_akun.raise_()

        # Tombol Cari di ujung kanan
        x_button_cari = (
            x_konten + lebar_konten - w_button_cari
        )

        # ComboBox sebelum tombol Cari
        x_combo = x_button_cari - gap - w_combo

        # Label Filter Akun sebelum ComboBox
        if self._lbl_filter_akun is not None:
            w_label_filter = max(
                80,
                self._lbl_filter_akun.sizeHint().width() + 6
            )

            x_label_filter = (
                x_combo - gap - w_label_filter
            )

            self._lbl_filter_akun.setGeometry(
                x_label_filter, y_filter,
                w_label_filter, tinggi_input
            )

            # Warna tulisan sesuai Qt Designer
            self._lbl_filter_akun.setStyleSheet(
                "color: white;"
            )
            self._lbl_filter_akun.raise_()
        else:
            x_label_filter = x_combo - gap

        # Input pencarian mengisi ruang yang tersedia
        x_input = x_konten + w_label_cari + gap
        width_input = max(
            140,
            x_label_filter - gap - x_input
        )

        self.ui.lineEdit.setGeometry(
            x_input, y_filter,
            width_input, tinggi_input
        )
        self.ui.lineEdit.raise_()

        self.ui.comboBox.setGeometry(
            x_combo, y_filter,
            w_combo, tinggi_input
        )
        self.ui.comboBox.raise_()

        self.ui.pushButton_7.setGeometry(
            x_button_cari, y_filter,
            w_button_cari, tinggi_input
        )
        self.ui.pushButton_7.raise_()

        # -----------------------------------------------------
        # DAFTAR AKUN DAN TAMBAH AKUN
        # -----------------------------------------------------
        y_tambah = (
            geo_tambah.y()
            if geo_tambah is not None
            else y_filter + tinggi_input + 14
        )

        tinggi_tambah = (
            geo_tambah.height()
            if geo_tambah is not None else 34
        )

        width_tambah = (
            geo_tambah.width()
            if geo_tambah is not None else 160
        )

        x_tambah = (
            x_konten + lebar_konten - width_tambah
        )

        self.ui.pushButton_8.setGeometry(
            x_tambah, y_tambah,
            width_tambah, tinggi_tambah
        )
        self.ui.pushButton_8.raise_()

        if self._lbl_daftar_akun is not None:
            self._lbl_daftar_akun.setGeometry(
                x_konten, y_tambah,
                max(180, x_tambah - x_konten - 16),
                tinggi_tambah
            )
            self._lbl_daftar_akun.raise_()

        # =====================================================
        # 4. TOMBOL UBAH DAN HAPUS
        # =====================================================
        tinggi_crud = 40 if is_max else 36
        width_crud = 145 if is_max else 130
        jarak_crud = 16
        y_crud = tinggi - tinggi_crud - 20

        btn_ubah = getattr(self.ui, "pushButton_9", None)
        btn_hapus = getattr(self.ui, "pushButton_10", None)

        if btn_ubah is not None and btn_hapus is not None:
            total_width = width_crud * 2 + jarak_crud

            x_crud = x_konten + max(
                0, (lebar_konten - total_width) // 2
            )

            btn_ubah.setGeometry(
                x_crud, y_crud,
                width_crud, tinggi_crud
            )

            btn_hapus.setGeometry(
                x_crud + width_crud + jarak_crud,
                y_crud, width_crud, tinggi_crud
            )

            btn_ubah.raise_()
            btn_hapus.raise_()
            y_scroll_bawah = y_crud - 14
        else:
            y_scroll_bawah = tinggi - 20

        # =====================================================
        # 5. SCROLL AREA DAN TABEL
        # =====================================================
        y_scroll = y_tambah + tinggi_tambah + 10
        tinggi_scroll = max(
            180, y_scroll_bawah - y_scroll
        )

        scroll = getattr(self.ui, "scrollArea", None)
        table = getattr(self.ui, "tableView", None)

        if scroll is not None:
            scroll.setGeometry(
                x_konten, y_scroll,
                lebar_konten, tinggi_scroll
            )
            scroll.raise_()

            if table is not None:
                width_inside = max(300, lebar_konten - 4)
                height_inside = max(180, tinggi_scroll - 4)

                contents = getattr(
                    self.ui, "scrollAreaWidgetContents", None
                )

                if contents is not None:
                    contents.setGeometry(
                        0, 0, width_inside, height_inside
                    )

                if table.parentWidget() is not scroll:
                    table.setParent(scroll)

                table.setGeometry(
                    0, 0, width_inside, height_inside
                )
                table.show()

        self._atur_proporsi_kolom()
        self._sesuaikan_tinggi_baris()

    # =====================================================
    # LEBAR KOLOM TABEL
    # =====================================================
    def _atur_proporsi_kolom(self):
        header = self.ui.tableView.horizontalHeader()
        header.setStretchLastSection(False)

        header.setSectionResizeMode(0, QHeaderView.Fixed)
        self.ui.tableView.setColumnWidth(0, 60)

        for column in (1, 2, 3):
            header.setSectionResizeMode(
                column, QHeaderView.Stretch
            )

        for column in (4, 5):
            header.setSectionResizeMode(
                column, QHeaderView.Fixed
            )

        self.ui.tableView.setColumnWidth(4, 100)
        self.ui.tableView.setColumnWidth(5, 100)

    # =====================================================
    # EVENT RESIZE
    # =====================================================
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._rapikan_posisi()

    # =====================================================
    # TINGGI BARIS TABEL
    # =====================================================
    def _sesuaikan_tinggi_baris(self):
        self.ui.tableView.resizeRowsToContents()

        for row in range(self.table_model.rowCount()):
            if self.ui.tableView.rowHeight(row) < TINGGI_BARIS_NORMAL:
                self.ui.tableView.setRowHeight(
                    row, TINGGI_BARIS_NORMAL
                )

    # =====================================================
    # MENU BAR
    # =====================================================
    def _setup_menubar(self):
        for action in self.findChildren(QAction):
            text = action.text().lower().replace("&", "").strip()

            if "dashboard" in text:
                action.triggered.connect(self.buka_dashboard)
            elif "kelola akun" in text:
                action.triggered.connect(self.load_data)
            elif "ruang" in text:
                action.triggered.connect(self.buka_monitoring_ruang)
            elif "pengajuan" in text or "ajuan" in text:
                action.triggered.connect(
                    self.buka_monitoring_pengajuan
                )
            elif "peminjaman" in text or "riwayat" in text:
                action.triggered.connect(
                    self.buka_monitoring_peminjaman
                )
            elif "profil" in text:
                action.triggered.connect(self.buka_profil)
            elif "logout" in text or "keluar" in text:
                action.triggered.connect(self.logout)

    # =====================================================
    # LOAD DATA AKUN
    # =====================================================
    def load_data(self):
        keyword = self.ui.lineEdit.text().strip()
        role_filter = self.ui.comboBox.currentText()

        rows = self.model.select_data_tabel(
            keyword=keyword,
            role_filter=role_filter
        )

        self.table_model.clear()
        self.table_model.setHorizontalHeaderLabels([
            "ID", "Username", "Nama/OKI",
            "No.Wa", "Role", "Status"
        ])

        self._atur_proporsi_kolom()

        for row in rows:
            item_id = QStandardItem(str(row[0]))
            item_id.setData(row[0], Qt.UserRole)
            item_id.setTextAlignment(Qt.AlignCenter)

            item_username = QStandardItem(f"  {row[1]}")
            item_nama = QStandardItem(f"  {row[2]}")

            item_wa = QStandardItem(row[3] or "-")
            item_wa.setTextAlignment(Qt.AlignCenter)

            item_role = QStandardItem(row[4])
            item_role.setTextAlignment(Qt.AlignCenter)

            item_status = QStandardItem(row[5])
            item_status.setTextAlignment(Qt.AlignCenter)

            self.table_model.appendRow([
                item_id, item_username, item_nama,
                item_wa, item_role, item_status
            ])

        self._sesuaikan_tinggi_baris()

    # =====================================================
    # ID AKUN TERPILIH
    # =====================================================
    def _get_selected_id(self):
        indexes = (
            self.ui.tableView.selectionModel().selectedRows()
        )

        if not indexes:
            return None

        return self.table_model.item(
            indexes[0].row(), 0
        ).data(Qt.UserRole)

    # =====================================================
    # TAMBAH AKUN
    # =====================================================
    def buka_tambah_akun(self):
        from controller.dialog_tambah_akun import (
            DialogTambahAkunController
        )

        dialog = DialogTambahAkunController(parent=self)

        if dialog.exec_():
            self.load_data()

    # =====================================================
    # UBAH AKUN
    # =====================================================
    def buka_ubah_akun(self):
        id_pengguna = self._get_selected_id()

        if not id_pengguna:
            QMessageBox.warning(
                self, "Peringatan",
                "Pilih salah satu akun pada tabel terlebih dahulu!"
            )
            return

        from controller.dialog_ubah_akun import (
            DialogUbahAkunController
        )

        dialog = DialogUbahAkunController(
            id_pengguna, parent=self
        )

        if dialog.exec_():
            self.load_data()

    # =====================================================
    # HAPUS AKUN
    # =====================================================
    def hapus_akun(self):
        id_pengguna = self._get_selected_id()

        if not id_pengguna:
            QMessageBox.warning(
                self, "Peringatan",
                "Pilih akun yang ingin dihapus terlebih dahulu!"
            )
            return

        if id_pengguna == self.user["id_pengguna"]:
            QMessageBox.warning(
                self, "Peringatan",
                "Tidak dapat menghapus akun yang sedang digunakan login!"
            )
            return

        reply = QMessageBox.question(
            self,
            "Konfirmasi Hapus",
            "Apakah Anda yakin ingin menghapus akun ini?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            if self.model.delete_data(id_pengguna):
                QMessageBox.information(
                    self, "Sukses",
                    "Data akun berhasil dihapus."
                )
                self.load_data()
            else:
                QMessageBox.critical(
                    self, "Gagal Menghapus",
                    "Akun tidak dapat dihapus karena masih "
                    "memiliki relasi data pengajuan peminjaman!"
                )

    # =====================================================
    # PINDAH HALAMAN
    # =====================================================
    def _pindah_halaman(self, controller_cls, *args):
        try:
            maximized = self.isMaximized()
            self.win = controller_cls(*args)

            if maximized:
                self.win.showMaximized()
            else:
                self.win.show()

            self.close()

        except Exception as error:
            QMessageBox.warning(
                self, "Gagal Membuka Halaman", str(error)
            )

    # =====================================================
    # NAVIGASI HALAMAN
    # =====================================================
    def buka_dashboard(self):
        from controller.dashboard_admin import (
            DashboardAdminController
        )
        self._pindah_halaman(
            DashboardAdminController, self.user
        )

    def buka_monitoring_ruang(self):
        from controller.admin_monitoring_ruang import (
            AdminMonitoringRuangController
        )
        self._pindah_halaman(
            AdminMonitoringRuangController, self.user
        )

    def buka_monitoring_pengajuan(self):
        from controller.admin_monitoring_pengajuan import (
            AdminMonitoringPengajuanController
        )
        self._pindah_halaman(
            AdminMonitoringPengajuanController, self.user
        )

    def buka_monitoring_peminjaman(self):
        from controller.admin_monitoring_peminjaman import (
            AdminMonitoringPeminjamanController
        )
        self._pindah_halaman(
            AdminMonitoringPeminjamanController, self.user
        )

    def buka_profil(self):
        from controller.admin_lihat_profil import (
            AdminLihatProfilController
        )
        self._pindah_halaman(
            AdminLihatProfilController, self.user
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
