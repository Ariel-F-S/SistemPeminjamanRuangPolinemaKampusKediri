from PyQt5.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QHeaderView,
    QAbstractItemView,
    QAction,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QSizePolicy
)
from PyQt5.QtGui import QStandardItemModel, QStandardItem
from PyQt5.QtCore import Qt, QSize

from ui.kelola_akun_admin import Ui_MainWindow
from model.User import User


class AdminKelolaAkunController(QMainWindow):
    def __init__(self, user_data):
        super().__init__()

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user_data
        self.model = User()

        # Mengatur layout agar responsif
        self._setup_responsive_layout()

        # Pengaturan pencarian dan filter
        self.ui.lineEdit.setPlaceholderText(
            "Cari nama / username..."
        )

        self.ui.comboBox.clear()
        self.ui.comboBox.addItems([
            "Semua",
            "Admin",
            "BMN",
            "OKI"
        ])

        # Model tabel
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

        self.ui.tableView.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding
        )

        self.ui.tableView.horizontalHeader().setFixedHeight(36)
        self.ui.tableView.verticalHeader().setDefaultSectionSize(34)

        # Navigasi sidebar
        self.ui.pushButton.clicked.connect(
            self.buka_dashboard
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

        # Pencarian dan CRUD
        self.ui.pushButton_7.clicked.connect(
            self.load_data
        )
        self.ui.lineEdit.returnPressed.connect(
            self.load_data
        )
        self.ui.comboBox.currentTextChanged.connect(
            self.load_data
        )

        self.ui.pushButton_8.clicked.connect(
            self.buka_tambah_akun
        )
        self.ui.pushButton_9.clicked.connect(
            self.buka_ubah_akun
        )
        self.ui.pushButton_10.clicked.connect(
            self.hapus_akun
        )

        self._setup_menubar()
        self.load_data()
        self._apply_button_sizes(self.isMaximized())

    # =====================================================
    # PENYESUAIAN UKURAN TOMBOL (NORMAL & MAXIMIZE)
    # =====================================================
    def _apply_button_sizes(self, is_max: bool):
        daftar_button_sidebar = [
            "pushButton",
            "pushButton_2",
            "pushButton_3",
            "pushButton_4",
            "pushButton_5",
            "pushButton_6"
        ]

        if is_max:
            min_w, max_w, height_btn, font_pt, icon_sz = 195, 230, 46, 11, 20
            crud_w, crud_h = 150, 42
        else:
            min_w, max_w, height_btn, font_pt, icon_sz = 155, 185, 38, 10, 16
            crud_w, crud_h = 130, 36

        for btn_name in daftar_button_sidebar:
            if hasattr(self.ui, btn_name):
                btn = getattr(self.ui, btn_name)
                btn.setMinimumWidth(min_w)
                btn.setMaximumWidth(max_w)
                btn.setMinimumHeight(height_btn)
                btn.setMaximumHeight(height_btn)
                btn.setSizePolicy(
                    QSizePolicy.Fixed,
                    QSizePolicy.Fixed
                )
                btn.setIconSize(QSize(icon_sz, icon_sz))

                font = btn.font()
                font.setPointSize(font_pt)
                btn.setFont(font)

        for btn_name in ("pushButton_9", "pushButton_10"):
            if hasattr(self.ui, btn_name):
                btn = getattr(self.ui, btn_name)
                btn.setMinimumWidth(crud_w)
                btn.setMaximumWidth(crud_w + 35)
                btn.setFixedHeight(crud_h)

                font = btn.font()
                font.setPointSize(font_pt)
                btn.setFont(font)

    # =====================================================
    # MENCARI LABEL BERDASARKAN TEKS
    # =====================================================
    def _cari_label_by_teks(self, kata_kunci):
        for lbl in self.ui.centralwidget.findChildren(QLabel):
            if kata_kunci.lower() in lbl.text().lower():
                return lbl

        return None

    # =====================================================
    # RESPONSIVE LAYOUT
    # =====================================================
    def _setup_responsive_layout(self):
        central = self.ui.centralwidget

        # Jangan membuat layout baru jika sudah ada
        if central.layout() is not None:
            return

        # Mengambil label dari UI Designer
        lbl_judul = self._cari_label_by_teks("POLINEMA")
        lbl_sub_filter = self._cari_label_by_teks(
            "Pencarian"
        )
        lbl_cari_akun = self._cari_label_by_teks(
            "Cari Akun"
        )
        lbl_filter_akun = self._cari_label_by_teks(
            "Filter Akun"
        )
        lbl_daftar_akun = self._cari_label_by_teks(
            "Daftar Akun"
        )

        # Layout utama
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(
            24, 18, 24, 22
        )
        root_layout.setSpacing(16)

        # Judul aplikasi
        if lbl_judul:
            root_layout.addWidget(lbl_judul)

        # Layout body
        body_layout = QHBoxLayout()
        body_layout.setSpacing(24)

        # -------------------------------------------------
        # SIDEBAR
        # -------------------------------------------------
        sidebar_layout = QVBoxLayout()
        sidebar_layout.setSpacing(12)

        daftar_button_sidebar = [
            "pushButton",
            "pushButton_2",
            "pushButton_3",
            "pushButton_4",
            "pushButton_5",
            "pushButton_6"
        ]

        for btn_name in daftar_button_sidebar:
            if hasattr(self.ui, btn_name):
                btn = getattr(self.ui, btn_name)

                btn.setMinimumWidth(155)
                btn.setMaximumWidth(185)
                btn.setFixedHeight(38)

                sidebar_layout.addWidget(btn)

        sidebar_layout.addStretch(1)

        # -------------------------------------------------
        # KONTEN KANAN
        # -------------------------------------------------
        content_layout = QVBoxLayout()
        content_layout.setSpacing(12)

        # Subjudul pencarian dan filter
        if lbl_sub_filter:
            content_layout.addWidget(lbl_sub_filter)

        # -------------------------------------------------
        # BARIS PENCARIAN DAN FILTER
        # -------------------------------------------------
        filter_layout = QHBoxLayout()
        filter_layout.setSpacing(8)

        if lbl_cari_akun:
            filter_layout.addWidget(lbl_cari_akun)

        # Input pencarian
        self.ui.lineEdit.setMinimumWidth(130)
        self.ui.lineEdit.setMaximumWidth(420)
        self.ui.lineEdit.setFixedHeight(30)

        self.ui.lineEdit.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed
        )

        filter_layout.addWidget(
            self.ui.lineEdit,
            stretch=1
        )

        # Label filter diletakkan setelah input pencarian
        if lbl_filter_akun:
            filter_layout.addWidget(lbl_filter_akun)

        # ComboBox filter
        self.ui.comboBox.setMinimumWidth(95)
        self.ui.comboBox.setMaximumWidth(135)
        self.ui.comboBox.setFixedHeight(30)

        filter_layout.addWidget(self.ui.comboBox)

        # Tombol cari
        self.ui.pushButton_7.setMinimumWidth(80)
        self.ui.pushButton_7.setMaximumWidth(105)
        self.ui.pushButton_7.setFixedHeight(30)

        filter_layout.addWidget(self.ui.pushButton_7)

        content_layout.addLayout(filter_layout)

        # -------------------------------------------------
        # HEADER TABEL
        # -------------------------------------------------
        header_table_layout = QHBoxLayout()

        if lbl_daftar_akun:
            header_table_layout.addWidget(
                lbl_daftar_akun
            )

        header_table_layout.addStretch(1)

        self.ui.pushButton_8.setMinimumWidth(150)
        self.ui.pushButton_8.setMaximumWidth(190)
        self.ui.pushButton_8.setFixedHeight(34)

        header_table_layout.addWidget(
            self.ui.pushButton_8
        )

        content_layout.addLayout(header_table_layout)

        # -------------------------------------------------
        # PERBAIKAN CONTAINER TABEL
        # -------------------------------------------------
        self.ui.scrollArea.setWidgetResizable(True)

        self.ui.scrollArea.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding
        )

        self.ui.scrollArea.setMinimumHeight(220)

        scroll_contents = self.ui.scrollArea.widget()

        if scroll_contents is not None:
            table_layout = scroll_contents.layout()

            if table_layout is None:
                table_layout = QVBoxLayout(
                    scroll_contents
                )

                table_layout.setContentsMargins(
                    0, 0, 0, 0
                )
                table_layout.setSpacing(0)

            if table_layout.indexOf(
                self.ui.tableView
            ) == -1:
                table_layout.addWidget(
                    self.ui.tableView
                )

        content_layout.addWidget(
            self.ui.scrollArea,
            stretch=1
        )

        # -------------------------------------------------
        # TOMBOL UBAH DAN HAPUS
        # -------------------------------------------------
        bottom_btn_layout = QHBoxLayout()
        bottom_btn_layout.setSpacing(14)

        bottom_btn_layout.addStretch(1)

        for btn_name in (
            "pushButton_9",
            "pushButton_10"
        ):
            if hasattr(self.ui, btn_name):
                btn = getattr(self.ui, btn_name)

                btn.setMinimumWidth(130)
                btn.setMaximumWidth(165)
                btn.setFixedHeight(36)

                bottom_btn_layout.addWidget(btn)

        bottom_btn_layout.addStretch(1)

        content_layout.addLayout(
            bottom_btn_layout
        )

        # -------------------------------------------------
        # GABUNGKAN SIDEBAR DAN KONTEN
        # -------------------------------------------------
        body_layout.addLayout(sidebar_layout)

        body_layout.addLayout(
            content_layout,
            stretch=1
        )

        root_layout.addLayout(
            body_layout,
            stretch=1
        )

    # =====================================================
    # PENGATURAN LEBAR KOLOM TABEL
    # =====================================================
    def _atur_proporsi_kolom(self):
        header = self.ui.tableView.horizontalHeader()

        header.setStretchLastSection(False)

        # Kolom ID
        header.setSectionResizeMode(
            0,
            QHeaderView.Fixed
        )
        self.ui.tableView.setColumnWidth(0, 60)

        # Kolom yang menyesuaikan ukuran window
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

        # Kolom Role dan Status
        header.setSectionResizeMode(
            4,
            QHeaderView.Fixed
        )
        header.setSectionResizeMode(
            5,
            QHeaderView.Fixed
        )

        self.ui.tableView.setColumnWidth(4, 100)
        self.ui.tableView.setColumnWidth(5, 100)

    # =====================================================
    # EVENT RESIZE WINDOW
    # =====================================================
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_button_sizes(self.isMaximized())

        if hasattr(self, "table_model"):
            self._sesuaikan_tinggi_baris()

    # =====================================================
    # MENYESUAIKAN TINGGI BARIS
    # =====================================================
    def _sesuaikan_tinggi_baris(self):
        self.ui.tableView.resizeRowsToContents()

        for row in range(
            self.table_model.rowCount()
        ):
            if self.ui.tableView.rowHeight(row) < 34:
                self.ui.tableView.setRowHeight(
                    row, 34
                )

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
                    self.buka_dashboard
                )

            elif "kelola akun" in teks:
                act.triggered.connect(
                    self.load_data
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
    # LOAD DATA AKUN
    # =====================================================
    def load_data(self):
        keyword = self.ui.lineEdit.text().strip()

        role_filter = (
            self.ui.comboBox.currentText()
        )

        rows = self.model.select_data_tabel(
            keyword=keyword,
            role_filter=role_filter
        )

        self.table_model.clear()

        self.table_model.setHorizontalHeaderLabels([
            "ID",
            "Username",
            "Nama/OKI",
            "No.Wa",
            "Role",
            "Status"
        ])

        self._atur_proporsi_kolom()

        for row in rows:

            item_id = QStandardItem(
                str(row[0])
            )
            item_id.setData(
                row[0],
                Qt.UserRole
            )
            item_id.setTextAlignment(
                Qt.AlignCenter
            )

            item_username = QStandardItem(
                f"  {row[1]}"
            )

            item_nama = QStandardItem(
                f"  {row[2]}"
            )

            item_no_wa = QStandardItem(
                row[3] or "-"
            )
            item_no_wa.setTextAlignment(
                Qt.AlignCenter
            )

            item_role = QStandardItem(
                row[4]
            )
            item_role.setTextAlignment(
                Qt.AlignCenter
            )

            item_status = QStandardItem(
                row[5]
            )
            item_status.setTextAlignment(
                Qt.AlignCenter
            )

            self.table_model.appendRow([
                item_id,
                item_username,
                item_nama,
                item_no_wa,
                item_role,
                item_status
            ])

        self._sesuaikan_tinggi_baris()

    # =====================================================
    # MENGAMBIL ID AKUN YANG DIPILIH
    # =====================================================
    def _get_selected_id(self):
        indexes = (
            self.ui.tableView
            .selectionModel()
            .selectedRows()
        )

        if not indexes:
            return None

        return self.table_model.item(
            indexes[0].row(),
            0
        ).data(Qt.UserRole)

    # =====================================================
    # TAMBAH AKUN
    # =====================================================
    def buka_tambah_akun(self):
        from controller.dialog_tambah_akun import (
            DialogTambahAkunController
        )

        dialog = DialogTambahAkunController(
            parent=self
        )

        if dialog.exec_():
            self.load_data()

    # =====================================================
    # UBAH AKUN
    # =====================================================
    def buka_ubah_akun(self):
        id_pengguna = self._get_selected_id()

        if not id_pengguna:
            QMessageBox.warning(
                self,
                "Peringatan",
                "Pilih salah satu akun pada tabel terlebih dahulu!"
            )
            return

        from controller.dialog_ubah_akun import (
            DialogUbahAkunController
        )

        dialog = DialogUbahAkunController(
            id_pengguna,
            parent=self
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
                self,
                "Peringatan",
                "Pilih akun yang ingin dihapus terlebih dahulu!"
            )
            return

        if id_pengguna == self.user["id_pengguna"]:
            QMessageBox.warning(
                self,
                "Peringatan",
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

            if self.model.delete_data(
                id_pengguna
            ):
                QMessageBox.information(
                    self,
                    "Sukses",
                    "Data akun berhasil dihapus."
                )

                self.load_data()

            else:
                QMessageBox.critical(
                    self,
                    "Gagal Menghapus",
                    "Akun tidak dapat dihapus karena masih "
                    "memiliki relasi data pengajuan peminjaman!"
                )

    # =====================================================
    # PINDAH HALAMAN
    # =====================================================
    def _pindah_halaman(
        self,
        controller_cls,
        *args
    ):
        is_max = self.isMaximized()

        self.win = controller_cls(*args)

        if is_max:
            self.win.showMaximized()
        else:
            self.win.show()

        self.close()

    # =====================================================
    # NAVIGASI
    # =====================================================
    def buka_dashboard(self):
        from controller.dashboard_admin import (
            DashboardAdminController
        )

        self._pindah_halaman(
            DashboardAdminController,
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