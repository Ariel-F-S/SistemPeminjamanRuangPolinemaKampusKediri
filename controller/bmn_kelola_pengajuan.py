from PyQt5.QtWidgets import (
    QMainWindow,
    QWidget,
    QMessageBox,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QPushButton,
    QLabel,
    QApplication,
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt, QTimer, QEvent, QPoint, QSize

import ui.verifikasi_ajuan_BMN as _ui_form
from model.connectiondb import get_db_connection


# ==================================================
# DETEKSI UI CLASS
# ==================================================

_ui_name = [
    n for n in dir(_ui_form)
    if n.startswith("Ui_")
][0]

_UiClass = getattr(
    _ui_form,
    _ui_name
)

_BaseClass = (
    QMainWindow
    if _ui_name == "Ui_MainWindow"
    else QWidget
)


class BmnKelolaPengajuanController(_BaseClass):

    def __init__(self, user_data=None):
        super().__init__()

        self.ui = _UiClass()
        self.ui.setupUi(self)

        self.user = user_data or {}
        self.win = None

        # Simpan ukuran asli dari Qt Designer
        self._ukuran_awal = {}
        self._font_nav_awal = {}
        self._lbl_bmn = None
        self._geometry_lbl_bmn_awal = None
        self._sidebar_buttons = []
        self._simpan_geometry_awal()

        # Hindari penyesuaian berulang
        self._sedang_menyesuaikan = False

        # TABEL

        self.tabel = self.ui.tableWidget

        self._setup_table_style()

        self.tabel.setColumnCount(7)

        self.tabel.setHorizontalHeaderLabels([
            "ID",
            "Organisasi (OKI)",
            "Nama Kegiatan",
            "Ruang",
            "Waktu Pinjam",
            "Surat",
            "Status",
        ])

        self.tabel.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )

        self.tabel.setSelectionMode(
            QAbstractItemView.SingleSelection
        )

        self.tabel.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

        self.tabel.setAlternatingRowColors(True)
        self.tabel.setShowGrid(True)
        self.tabel.verticalHeader().setVisible(False)
        self.tabel.setWordWrap(True)

        header = self.tabel.horizontalHeader()

        header.setSectionResizeMode(
            QHeaderView.Stretch
        )

        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeToContents
        )

        header.setSectionResizeMode(
            5,
            QHeaderView.ResizeToContents
        )

        header.setSectionResizeMode(
            6,
            QHeaderView.ResizeToContents
        )

        # FILTER

        self.cmb_oki = self.ui.comboBox
        self.inp_cari = self.ui.lineEdit

        self.cmb_oki.currentIndexChanged.connect(
            self.load_data
        )

        self.inp_cari.returnPressed.connect(
            self.load_data
        )

        self.ui.pushButton_6.clicked.connect(
            self.load_data
        )

        # DETAIL PENGAJUAN

        self.ui.pushButton_7.clicked.connect(
            self.buka_dialog_verifikasi
        )

        self.tabel.doubleClicked.connect(
            self.buka_dialog_verifikasi
        )

        # NAVIGASI

        self.ui.pushButton.clicked.connect(
            self.buka_dashboard
        )

        self.ui.pushButton_2.clicked.connect(
            self.buka_kelola_ruang
        )

        self.ui.pushButton_3.clicked.connect(
            self.load_data
        )

        self.ui.pushButton_4.clicked.connect(
            self.buka_riwayat_bmn
        )

        self.ui.pushButton_5.clicked.connect(
            self.logout
        )

        if hasattr(self.ui, "actionLihat_Profil"):
            self.ui.actionLihat_Profil.triggered.connect(
                self.buka_profil
            )

        # LOAD AWAL

        self._load_filter_oki()
        self.load_data()

        QTimer.singleShot(0, self._sesuaikan_ukuran_window)
        QTimer.singleShot(80, self._sesuaikan_ukuran_window)
        QTimer.singleShot(180, self._sesuaikan_ukuran_window)

    def _setup_table_style(self):
        if not self.tabel:
            return

        self.tabel.setStyleSheet("""
            QTableWidget {
                background-color: #FFFFFF;
                alternate-background-color: #F4F7F6;
                color: #1E293B;
                border: 2px solid #C8DFDB;
                border-radius: 8px;
                gridline-color: #DCE5E3;
                selection-background-color: #DCEAF5;
                selection-color: #1E293B;
                font-size: 10pt;
            }
            QTableWidget::item {
                color: #1E293B;
                padding: 3px 6px;
                border-bottom: 1px solid #E5ECEA;
                border-right: 1px solid #E5ECEA;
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
                padding: 5px 6px;
                border: none;
                border-right: 1px solid #24877B;
            }
        """)

    def _temukan_label_bmn(self):
        for nama_lbl in (
            "lblBmn",
            "lblBMN",
            "lblUser",
            "label_user",
            "label_bmn",
            "lblOki",
        ):
            lbl = getattr(self.ui, nama_lbl, None)
            if isinstance(lbl, QLabel):
                return lbl
        return None

    def _rapikan_lbl_bmn(self, maximized):
        lbl = self._lbl_bmn or self._temukan_label_bmn()
        if not isinstance(lbl, QLabel) or self._geometry_lbl_bmn_awal is None:
            return

        if not maximized:
            lbl.setGeometry(self._geometry_lbl_bmn_awal)
            lbl.raise_()
            return

        parent_lbl = lbl.parentWidget()
        central = self.centralWidget() if isinstance(self, QMainWindow) else self.ui.centralwidget
        if parent_lbl is None or central is None:
            return

        lebar_lbl = max(lbl.width(), lbl.sizeHint().width(), 150)
        tinggi_lbl = max(self._geometry_lbl_bmn_awal.height(), lbl.height(), 24)

        top_right_in_central = QPoint(
            max(16, central.width() - lebar_lbl - 24),
            max(8, self._geometry_lbl_bmn_awal.y()),
        )
        pos_in_parent = central.mapTo(parent_lbl, top_right_in_central)

        lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lbl.setGeometry(pos_in_parent.x(), pos_in_parent.y(), lebar_lbl, tinggi_lbl)
        lbl.raise_()

    # SIMPAN GEOMETRY ASLI

    def _simpan_geometry_awal(self):

        widget_list = [
            self.ui.label,
            self.ui.pushButton,
            self.ui.pushButton_2,
            self.ui.pushButton_3,
            self.ui.pushButton_4,
            self.ui.pushButton_5,
            self.ui.label_2,
            self.ui.label_3,
            self.ui.comboBox,
            self.ui.label_4,
            self.ui.lineEdit,
            self.ui.pushButton_6,
            self.ui.label_5,
            self.ui.tableWidget,
            self.ui.pushButton_7,
        ]

        for widget in widget_list:
            if widget is not None:
                self._ukuran_awal[widget] = (
                    widget.geometry()
                )

        self._sidebar_buttons = [
            b for b in (
                self.ui.pushButton,
                self.ui.pushButton_2,
                self.ui.pushButton_3,
                self.ui.pushButton_4,
                self.ui.pushButton_5,
            )
            if isinstance(b, QPushButton)
        ]

        for btn_nav in self._sidebar_buttons:
            self._font_nav_awal[btn_nav] = QFont(btn_nav.font())

        self._lbl_bmn = self._temukan_label_bmn()
        if isinstance(self._lbl_bmn, QLabel):
            nama_bmn = self.user.get("nama", "Petugas BMN")
            self._lbl_bmn.setText(f"BMN: {nama_bmn}")
            self._geometry_lbl_bmn_awal = self._lbl_bmn.geometry()

    def _rapikan_navigasi_sidebar(self, maximized):
        if not self._sidebar_buttons:
            return 160

        lebar_sidebar = 200 if maximized else 165
        tinggi_btn = 42 if maximized else 36
        jarak_btn = 14 if maximized else 12
        font_pt = 11.0 if maximized else 10.0
        icon_size = 18 if maximized else 16

        pertama = self._sidebar_buttons[0]
        geo_awal = self._ukuran_awal.get(pertama, pertama.geometry())
        x_sidebar = max(20, geo_awal.x())
        y_sidebar = geo_awal.y()

        for index, button in enumerate(self._sidebar_buttons):
            y = y_sidebar + index * (tinggi_btn + jarak_btn)
            button.setGeometry(x_sidebar, y, lebar_sidebar, tinggi_btn)
            button.setIconSize(QSize(icon_size, icon_size))

            font = QFont(self._font_nav_awal.get(button, button.font()))
            font.setPointSizeF(font_pt)
            button.setFont(font)
            button.raise_()

        return x_sidebar + lebar_sidebar

    # SHOW EVENT

    def showEvent(self, event):

        super().showEvent(event)

        if self.isMaximized():
            self._sesuaikan_ukuran_window()
        QTimer.singleShot(
            150,
            self._sesuaikan_ukuran_window
        )

    # RESIZE EVENT

    def resizeEvent(self, event):

        super().resizeEvent(event)

        if self.isMaximized():
            self._sesuaikan_ukuran_window()
        QTimer.singleShot(
            50,
            self._sesuaikan_ukuran_window
        )

    # WINDOW STATE EVENT

    def changeEvent(self, event):

        super().changeEvent(event)

        if event.type() == QEvent.WindowStateChange:

            if self.isMaximized():
                self._sesuaikan_ukuran_window()
            QTimer.singleShot(
                150,
                self._sesuaikan_ukuran_window
            )

    # RESPONSIVE WINDOW

    def _atur_responsif_max(self):
        self._sesuaikan_ukuran_window()

    def _sesuaikan_ukuran_window(self):

        if self._sedang_menyesuaikan:
            return

        self._sedang_menyesuaikan = True

        try:

            central = self.ui.centralwidget

            # MODE NORMAL

            if not self.isMaximized():

                for widget, geometry in (
                    self._ukuran_awal.items()
                ):
                    if widget is not None:
                        widget.setGeometry(geometry)

                kanan_nav = self._rapikan_navigasi_sidebar(False)
                self._rapikan_lbl_bmn(False)

                x_konten_norm = max(
                    self._ukuran_awal[self.ui.tableWidget].x(),
                    kanan_nav + 20,
                ) if self.ui.tableWidget in self._ukuran_awal else kanan_nav + 20

                if self.ui.label_2 is not None and self.ui.label_2 in self._ukuran_awal:
                    g2 = self._ukuran_awal[self.ui.label_2]
                    self.ui.label_2.setGeometry(x_konten_norm, g2.y(), max(g2.width(), 240), g2.height())
                    self.ui.label_2.raise_()

                if self.ui.label_5 is not None and self.ui.label_5 in self._ukuran_awal:
                    g5 = self._ukuran_awal[self.ui.label_5]
                    self.ui.label_5.setGeometry(x_konten_norm, g5.y(), max(g5.width(), 220), g5.height())
                    self.ui.label_5.raise_()

                if self.ui.tableWidget is not None and self.ui.tableWidget in self._ukuran_awal:
                    gt = self._ukuran_awal[self.ui.tableWidget]
                    geser_x = max(0, x_konten_norm - gt.x())
                    self.ui.tableWidget.setGeometry(
                        x_konten_norm,
                        gt.y(),
                        max(300, gt.width() - geser_x),
                        gt.height(),
                    )
                    if self.ui.pushButton_7 is not None and self.ui.pushButton_7 in self._ukuran_awal:
                        gb = self._ukuran_awal[self.ui.pushButton_7]
                        self.ui.pushButton_7.setGeometry(
                            x_konten_norm,
                            gb.y(),
                            max(300, gt.width() - geser_x),
                            gb.height(),
                        )

                self.tabel.resizeRowsToContents()
                return

            QApplication.processEvents()

            if central is not None and central.layout() is None and self.screen():
                avail = self.screen().availableGeometry()
                target_w = max(self.width(), avail.width())
                target_h = max(self.height(), avail.height())
                if target_w > central.width() and target_h > central.height():
                    central.resize(target_w, target_h)

            lebar = central.width()
            tinggi = central.height()

            kanan_nav = self._rapikan_navigasi_sidebar(True)
            self._rapikan_lbl_bmn(True)

            # AREA KONTEN

            x_konten = kanan_nav + 20
            margin_kanan = 30

            lebar_konten = max(
                400,
                lebar - x_konten - margin_kanan
            )

            # JUDUL & BARIS FILTER

            if self.ui.label_2 is not None and self.ui.label_2 in self._ukuran_awal:
                g2 = self._ukuran_awal[self.ui.label_2]
                self.ui.label_2.setGeometry(x_konten, g2.y(), max(g2.width(), 280), g2.height())
                self.ui.label_2.raise_()

            y_filter = 92
            tinggi_kontrol = 30
            x_cursor = x_konten

            if self.ui.label_3 is not None:
                self.ui.label_3.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                self.ui.label_3.setGeometry(x_cursor, y_filter, 48, tinggi_kontrol)
                self.ui.label_3.raise_()
                x_cursor += 54

            if self.ui.comboBox is not None:
                self.ui.comboBox.setGeometry(x_cursor, y_filter, 175, tinggi_kontrol)
                self.ui.comboBox.raise_()
                x_cursor += 191

            if self.ui.label_4 is not None:
                self.ui.label_4.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                self.ui.label_4.setGeometry(x_cursor, y_filter, 52, tinggi_kontrol)
                self.ui.label_4.raise_()
                x_cursor += 58

            lebar_btn_cari = 92
            jarak_btn_cari = 12
            x_tombol_cari = max(x_cursor + 120, lebar - margin_kanan - lebar_btn_cari)
            lebar_input = max(160, x_tombol_cari - x_cursor - jarak_btn_cari)

            self.ui.lineEdit.setGeometry(
                x_cursor,
                y_filter,
                lebar_input,
                tinggi_kontrol
            )
            self.ui.lineEdit.raise_()

            self.ui.pushButton_6.setGeometry(
                x_tombol_cari,
                y_filter,
                lebar_btn_cari,
                tinggi_kontrol
            )
            self.ui.pushButton_6.raise_()

            if self.ui.label_5 is not None and self.ui.label_5 in self._ukuran_awal:
                g5 = self._ukuran_awal[self.ui.label_5]
                self.ui.label_5.setGeometry(x_konten, 136, max(g5.width(), 240), max(g5.height(), 22))
                self.ui.label_5.raise_()

            # TABEL

            y_tabel = 166

            tinggi_tombol = 38
            jarak_tombol = 15
            margin_bawah = 35

            tinggi_tabel = max(
                250,
                tinggi
                - y_tabel
                - tinggi_tombol
                - jarak_tombol
                - margin_bawah
            )

            self.ui.tableWidget.setGeometry(
                x_konten,
                y_tabel,
                lebar_konten,
                tinggi_tabel
            )

            # TOMBOL DETAIL

            posisi_tombol = (
                y_tabel
                + tinggi_tabel
                + jarak_tombol
            )

            self.ui.pushButton_7.setGeometry(
                x_konten,
                posisi_tombol,
                lebar_konten,
                tinggi_tombol
            )

            self.tabel.resizeRowsToContents()

        finally:

            self._sedang_menyesuaikan = False

    # FILTER OKI

    def _load_filter_oki(self):

        self.cmb_oki.blockSignals(True)

        self.cmb_oki.clear()

        self.cmb_oki.addItem(
            "Semua OKI",
            None
        )

        conn = None
        cursor = None

        try:

            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT DISTINCT
                    u.id_pengguna,
                    COALESCE(
                        u.nama_organisasi,
                        u.nama
                    ) AS nama_oki
                FROM pengguna u
                JOIN pengajuan_peminjaman p
                    ON p.id_oki = u.id_pengguna
                ORDER BY nama_oki ASC
            """)

            rows = cursor.fetchall() or []

            for id_oki, nama_oki in rows:

                self.cmb_oki.addItem(
                    str(nama_oki),
                    id_oki
                )

        except Exception as e:

            QMessageBox.warning(
                self,
                "Gagal Memuat Filter",
                str(e)
            )

        finally:

            if cursor:
                cursor.close()

            if conn:
                conn.close()

            self.cmb_oki.blockSignals(False)

    # LOAD DATA

    def load_data(self):

        id_oki = self.cmb_oki.currentData()

        keyword = (
            self.inp_cari.text().strip()
        )

        conn = None
        cursor = None

        try:

            conn = get_db_connection()
            cursor = conn.cursor()

            sql = """
                SELECT
                    p.id_pengajuan,
                    COALESCE(
                        u.nama_organisasi,
                        u.nama
                    ),
                    p.nama_kegiatan,
                    r.kode_ruang,
                    r.nama_ruang,
                    p.tanggal_mulai,
                    p.tanggal_selesai,
                    CASE
                        WHEN
                            (
                                p.file_surat_pengajuan
                                IS NOT NULL
                                AND p.file_surat_pengajuan != ''
                            )
                            OR
                            p.data_surat_pengajuan
                            IS NOT NULL
                        THEN 'Terlampir'
                        ELSE '-'
                    END,
                    p.status_pengajuan
                FROM pengajuan_peminjaman p
                JOIN ruang r
                    ON p.id_ruang = r.id_ruang
                JOIN pengguna u
                    ON p.id_oki = u.id_pengguna
                WHERE 1=1
            """

            params = []

            if id_oki:

                sql += """
                    AND p.id_oki = %s
                """

                params.append(id_oki)

            if keyword:

                sql += """
                    AND (
                        p.nama_kegiatan LIKE %s
                        OR u.nama_organisasi LIKE %s
                        OR r.kode_ruang LIKE %s
                        OR r.nama_ruang LIKE %s
                        OR p.status_pengajuan LIKE %s
                    )
                """

                search = f"%{keyword}%"

                params.extend([
                    search,
                    search,
                    search,
                    search,
                    search,
                ])

            sql += """
                ORDER BY p.id_pengajuan ASC
            """

            cursor.execute(
                sql,
                tuple(params)
            )

            rows = cursor.fetchall() or []

        except Exception as e:

            QMessageBox.warning(
                self,
                "Gagal Memuat Data",
                str(e)
            )

            return

        finally:

            if cursor:
                cursor.close()

            if conn:
                conn.close()

        self.tabel.setUpdatesEnabled(False)

        self.tabel.setRowCount(
            len(rows)
        )

        for row_index, row in enumerate(rows):

            mulai = row[5]
            selesai = row[6]

            if mulai and selesai:

                waktu = (
                    f"{mulai.strftime('%d-%m-%Y')}\n"
                    f"{mulai.strftime('%H:%M')} - "
                    f"{selesai.strftime('%H:%M')}"
                )

            else:

                waktu = "-"

            data = [
                str(row[0]),
                str(row[1] or "-"),
                str(row[2] or "-"),
                f"{row[3] or '-'} - {row[4] or '-'}",
                waktu,
                str(row[7] or "-"),
                str(row[8] or "-"),
            ]

            for col, value in enumerate(data):

                item = QTableWidgetItem(value)

                item.setData(
                    Qt.UserRole,
                    row[0]
                )

                if col in (0, 4, 5, 6):

                    item.setTextAlignment(
                        Qt.AlignCenter
                    )

                self.tabel.setItem(
                    row_index,
                    col,
                    item
                )

        self.tabel.resizeRowsToContents()

        self.tabel.setUpdatesEnabled(True)

    # DETAIL VERIFIKASI

    def buka_dialog_verifikasi(self):

        row = self.tabel.currentRow()

        if row < 0:

            QMessageBox.warning(
                self,
                "Pilih Pengajuan",
                "Pilih baris pengajuan terlebih dahulu."
            )

            return

        item = self.tabel.item(row, 0)

        if not item:
            return

        id_pengajuan = item.data(
            Qt.UserRole
        )

        try:

            from controller.dialog_verifikasi_pengajuan import (
                DialogVerifikasiPengajuanController
            )

            dialog = (
                DialogVerifikasiPengajuanController(
                    id_pengajuan,
                    self.user,
                    parent=self
                )
            )

            dialog.exec_()

            self._load_filter_oki()
            self.load_data()

        except Exception as e:

            QMessageBox.warning(
                self,
                "Gagal Membuka Detail",
                str(e)
            )

    # NAVIGASI HALAMAN

    def _pindah_halaman(self, controller_baru):
        sedang_max = self.isMaximized()
        geometri_normal = self.normalGeometry()

        self.win = controller_baru

        if sedang_max:
            self.win.showMaximized()
            for delay in (0, 80, 180):
                if hasattr(self.win, "_atur_responsif_max"):
                    QTimer.singleShot(delay, self.win._atur_responsif_max)
                elif hasattr(self.win, "_sesuaikan_ukuran_window"):
                    QTimer.singleShot(delay, self.win._sesuaikan_ukuran_window)
                elif hasattr(self.win, "_perbarui_layout_tabel"):
                    QTimer.singleShot(delay, self.win._perbarui_layout_tabel)
        else:
            if geometri_normal.isValid() and not geometri_normal.isEmpty():
                self.win.setGeometry(geometri_normal)
            self.win.show()

        self.win.raise_()
        self.win.activateWindow()
        self.close()

    def _buka_halaman(self, controller_class):

        try:

            self._pindah_halaman(
                controller_class(
                    self.user
                )
            )

        except Exception as e:

            QMessageBox.warning(
                self,
                "Gagal Membuka Halaman",
                str(e)
            )

    # DASHBOARD

    def buka_dashboard(self):

        from controller.dashboard_bmn import (
            DashboardBMNController
        )

        self._buka_halaman(
            DashboardBMNController
        )

    # KELOLA RUANG

    def buka_kelola_ruang(self):

        from controller.bmn_kelola_ruang import (
            BmnKelolaRuangController
        )

        self._buka_halaman(
            BmnKelolaRuangController
        )

    # RIWAYAT

    def buka_riwayat_bmn(self):

        from controller.bmn_riwayat_peminjaman import (
            RiwayatPeminjamanBMNController
        )

        self._buka_halaman(
            RiwayatPeminjamanBMNController
        )

    # PROFIL

    def buka_profil(self):

        from controller.bmn_lihat_profil import (
            BmnLihatProfilController
        )

        self._buka_halaman(
            BmnLihatProfilController
        )

    # LOGOUT

    def logout(self):

        jawaban = QMessageBox.question(
            self,
            "Konfirmasi Logout",
            "Apakah Anda yakin ingin keluar dari sistem?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if jawaban == QMessageBox.Yes:

            from controller.login import (
                LoginController
            )

            self.win = LoginController()
            self.win.show()

            self.close()