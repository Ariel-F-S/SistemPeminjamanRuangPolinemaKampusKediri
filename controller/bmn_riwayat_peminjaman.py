import os
from datetime import datetime

from PyQt5.QtWidgets import (
    QMainWindow,
    QWidget,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QComboBox,
    QSpinBox,
    QPushButton,
    QLabel,
    QFileDialog,
    QAction,
    QApplication,
)

from PyQt5.QtGui import (
    QTextDocument,
    QDesktopServices,
    QFont,
    QColor,
)

from PyQt5.QtPrintSupport import QPrinter

from PyQt5.QtCore import (
    Qt,
    QUrl,
    QDate,
    QTimer,
    QPoint,
)

import ui.riwayat_peminjaman_BMN as _ui_form
from model.connectiondb import get_db_connection


# MENENTUKAN CLASS UI
_ui_name = [
    n for n in dir(_ui_form)
    if n.startswith("Ui_")
][0]

_UiClass = getattr(_ui_form, _ui_name)

_BaseClass = (
    QMainWindow
    if _ui_name == "Ui_MainWindow"
    else QWidget
)


# STYLE FILTER
# Warna tetap mengikuti file UI Designer
_COMBO_STYLE = """
QComboBox {
    background-color: #FFFFFF;
    color: #1E293B;
    border: 1px solid #66A3BF;
    border-radius: 4px;
    padding-left: 5px;
    padding-right: 20px;
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 20px;
    border-left: 1px solid #66A3BF;
}

QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #1E293B;
    selection-background-color: #3368A0;
    selection-color: #FFFFFF;
    border: 1px solid #66A3BF;
}
"""

_SPIN_STYLE = """
QSpinBox {
    background-color: #FFFFFF;
    color: #1E293B;
    border: 1px solid #66A3BF;
    border-radius: 4px;
    padding-left: 5px;
}
"""


class BmnRiwayatPeminjamanController(_BaseClass):

    def __init__(self, user_data):
        super().__init__()

        self.ui = _UiClass()
        self.ui.setupUi(self)

        self.user = user_data or {}
        self.win = None

        self.data_terakhir = []
        self.pakai_filter = False

        self._sedang_mengatur = False
        self._geometry_awal = {}
        self._geometry_lbl_bmn_awal = None
        self._column_width_awal = []

        # =================================================
        # WIDGET SESUAI FILE UI DESIGNER
        # =================================================
        self.central = (
            self.ui.centralwidget
            if hasattr(self.ui, "centralwidget")
            else self
        )

        self.cmb_bulan = self.ui.comboBox
        self.spin_tahun = self.ui.spinBox
        self.cmb_ruang = self.ui.comboBox_2

        self.btn_dashboard = self.ui.pushButton
        self.btn_kelola_ruang = self.ui.pushButton_2
        self.btn_verifikasi = self.ui.pushButton_3
        self.btn_riwayat = self.ui.pushButton_4
        self.btn_logout = self.ui.pushButton_5

        self.btn_tampilkan = self.ui.pushButton_6
        self.tabel = self.ui.tableWidget
        self.btn_cetak = self.ui.pushButton_7

        # =================================================
        # LABEL USER BMN
        # Tidak menambahkan label baru
        # =================================================
        nama_bmn = self.user.get(
            "nama",
            "Petugas BMN"
        )

        self._lbl_bmn = self._temukan_label_bmn()
        if isinstance(self._lbl_bmn, QLabel):
            self._lbl_bmn.setText(
                f"BMN: {nama_bmn}"
            )
            self._geometry_lbl_bmn_awal = self._lbl_bmn.geometry()

        # =================================================
        # FILTER BULAN
        # =================================================
        self._setup_filter_bulan()

        # =================================================
        # FILTER TAHUN
        # =================================================
        self.spin_tahun.setStyleSheet(
            _SPIN_STYLE
        )

        self.spin_tahun.setMinimum(2000)
        self.spin_tahun.setMaximum(9999)
        self.spin_tahun.setValue(
            QDate.currentDate().year()
        )

        self.spin_tahun.setAlignment(
            Qt.AlignCenter
        )

        # =================================================
        # FILTER RUANG
        # =================================================
        self.cmb_ruang.setStyleSheet(
            _COMBO_STYLE
        )

        self._load_filter_ruang()

        # =================================================
        # TABEL
        # =================================================
        self._setup_tabel()

        # =================================================
        # SIMPAN GEOMETRY ASLI UI DESIGNER
        # =================================================
        self._simpan_geometry_awal()

        # =================================================
        # BUTTON
        # Menggunakan nama widget dari file UI
        # =================================================
        self.btn_dashboard.clicked.connect(
            self.buka_dashboard
        )

        self.btn_kelola_ruang.clicked.connect(
            self.buka_kelola_ruang
        )

        self.btn_verifikasi.clicked.connect(
            self.buka_kelola_pengajuan
        )

        self.btn_riwayat.clicked.connect(
            self.reset_dan_muat_semua
        )

        self.btn_logout.clicked.connect(
            self.logout
        )

        self.btn_tampilkan.clicked.connect(
            self.terapkan_filter
        )

        self.btn_cetak.clicked.connect(
            self.cetak_laporan_pdf
        )

        # =================================================
        # MENU BAR
        # =================================================
        self._setup_menubar()

        # =================================================
        # LOAD DATA AWAL
        # =================================================
        self.load_data()

        QTimer.singleShot(0, self._perbarui_layout_tabel)
        QTimer.singleShot(80, self._perbarui_layout_tabel)
        QTimer.singleShot(180, self._perbarui_layout_tabel)

    # =====================================================
    # LABEL BMN POJOK KANAN ATAS
    # =====================================================
    def _temukan_label_bmn(self):
        for nama_label in (
            "lblBmn",
            "lblBMN",
            "lblUser",
            "label_user",
            "label_bmn",
            "lblOki",
        ):
            label = getattr(
                self.ui,
                nama_label,
                None
            )
            if isinstance(label, QLabel):
                return label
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
        central = self.centralWidget() if isinstance(self, QMainWindow) else self.central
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
        lbl.setGeometry(
            pos_in_parent.x(),
            pos_in_parent.y(),
            lebar_lbl,
            tinggi_lbl,
        )
        lbl.raise_()

    # =====================================================
    # SETUP FILTER BULAN
    # =====================================================
    def _setup_filter_bulan(self):

        self.cmb_bulan.setStyleSheet(
            _COMBO_STYLE
        )

        self.cmb_bulan.blockSignals(True)
        self.cmb_bulan.clear()

        daftar_bulan = [
            ("Semua Bulan", None),
            ("Januari", 1),
            ("Februari", 2),
            ("Maret", 3),
            ("April", 4),
            ("Mei", 5),
            ("Juni", 6),
            ("Juli", 7),
            ("Agustus", 8),
            ("September", 9),
            ("Oktober", 10),
            ("November", 11),
            ("Desember", 12),
        ]

        for nama, angka in daftar_bulan:
            self.cmb_bulan.addItem(
                nama,
                angka
            )

        self.cmb_bulan.setCurrentIndex(0)
        self.cmb_bulan.blockSignals(False)

    # =====================================================
    # SETUP TABEL
    # =====================================================
    def _setup_tabel(self):

        self.tabel.setColumnCount(7)

        self.tabel.setHorizontalHeaderLabels([
            "ID",
            "Organisasi",
            "Nama Kegiatan",
            "Ruang",
            "Waktu Pinjam",
            "Status",
            "Catatan BMN",
        ])

        header = self.tabel.horizontalHeader()

        header.setSectionResizeMode(
            QHeaderView.Interactive
        )

        header.setStretchLastSection(False)

        # Lebar awal mengikuti kebutuhan isi tabel
        lebar_awal = [
            38,
            115,
            145,
            130,
            110,
            78,
            135,
        ]

        for index, lebar in enumerate(
            lebar_awal
        ):
            self.tabel.setColumnWidth(
                index,
                lebar
            )

        self.tabel.verticalHeader().setVisible(
            False
        )

        self.tabel.verticalHeader().setDefaultSectionSize(
            48
        )

        self.tabel.setWordWrap(True)

        self.tabel.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )

        self.tabel.setSelectionMode(
            QAbstractItemView.SingleSelection
        )

        self.tabel.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

        self.tabel.setAlternatingRowColors(
            True
        )

        self.tabel.doubleClicked.connect(
            self.buka_detail
        )

    # =====================================================
    # SIMPAN GEOMETRY AWAL
    # =====================================================
    def _simpan_geometry_awal(self):

        self._geometry_awal.clear()

        for widget in self.central.findChildren(
            QWidget
        ):

            self._geometry_awal[widget] = (
                widget.geometry()
            )

        if isinstance(self._lbl_bmn, QLabel):
            self._geometry_lbl_bmn_awal = self._lbl_bmn.geometry()

        self._column_width_awal = [
            self.tabel.columnWidth(i)
            for i in range(
                self.tabel.columnCount()
            )
        ]

    # =====================================================
    # RESPONSIVE MAXIMIZED
    # Hanya aktif saat window maximize
    # =====================================================
    def _atur_responsif_max(self):

        if self._sedang_mengatur:
            return

        if not self.isMaximized():
            return

        if not self.tabel:
            return

        QApplication.processEvents()

        central = self.centralWidget() if isinstance(self, QMainWindow) else self.central
        if central is not None and central.layout() is None and self.screen():
            avail = self.screen().availableGeometry()
            target_w = max(self.width(), avail.width())
            target_h = max(self.height(), avail.height())
            if target_w > central.width() and target_h > central.height():
                central.resize(target_w, target_h)

        width = self.central.width()
        height = self.central.height()

        if width <= 0 or height <= 0:
            return

        self._sedang_mengatur = True

        try:
            self._rapikan_lbl_bmn(True)

            # =================================================
            # FILTER
            # =================================================
            tinggi_filter = 30
            posisi_y_filter = 116

            # Label bulan
            self.ui.label_3.setGeometry(
                170,
                posisi_y_filter,
                45,
                tinggi_filter
            )

            # Combo bulan
            self.cmb_bulan.setGeometry(
                215,
                posisi_y_filter,
                130,
                tinggi_filter
            )

            # Label tahun
            self.ui.label_4.setGeometry(
                355,
                posisi_y_filter,
                45,
                tinggi_filter
            )

            # Spin tahun
            self.spin_tahun.setGeometry(
                400,
                posisi_y_filter,
                85,
                tinggi_filter
            )

            # Label ruang
            self.ui.label_5.setGeometry(
                500,
                posisi_y_filter,
                45,
                tinggi_filter
            )

            # Tombol tampilkan
            lebar_tombol_filter = 95

            x_tombol_filter = (
                width
                - lebar_tombol_filter
                - 25
            )

            self.btn_tampilkan.setGeometry(
                x_tombol_filter,
                posisi_y_filter,
                lebar_tombol_filter,
                tinggi_filter
            )

            # Combo ruang mengambil sisa area
            x_combo_ruang = 550

            lebar_combo_ruang = (
                x_tombol_filter
                - x_combo_ruang
                - 15
            )

            self.cmb_ruang.setGeometry(
                x_combo_ruang,
                posisi_y_filter,
                max(
                    100,
                    lebar_combo_ruang
                ),
                tinggi_filter
            )

            # =================================================
            # TABEL
            # =================================================
            geometry_awal = (
                self._geometry_awal.get(
                    self.tabel
                )
            )

            if geometry_awal is None:
                return

            table_x = geometry_awal.x()
            table_y = geometry_awal.y()

            margin_kanan = 25
            margin_bawah = 25

            # Sisakan area untuk tombol cetak
            tinggi_tombol_cetak = 30
            jarak_tabel_cetak = 20

            table_width = max(
                350,
                width
                - table_x
                - margin_kanan
            )

            table_height = (
                height
                - table_y
                - margin_bawah
                - tinggi_tombol_cetak
                - jarak_tabel_cetak
            )

            table_height = max(
                180,
                table_height
            )

            self.tabel.setGeometry(
                table_x,
                table_y,
                table_width,
                table_height
            )

            # =================================================
            # LEBAR KOLOM RESPONSIVE
            # =================================================
            if self._column_width_awal:

                total_awal = sum(
                    self._column_width_awal
                )

                available_width = max(
                    350,
                    table_width - 5
                )

                if total_awal > 0:

                    for index, lebar_awal in enumerate(
                        self._column_width_awal
                    ):

                        proporsi = (
                            lebar_awal
                            / total_awal
                        )

                        lebar_baru = int(
                            available_width
                            * proporsi
                        )

                        self.tabel.setColumnWidth(
                            index,
                            max(
                                45,
                                lebar_baru
                            )
                        )

            self.tabel.horizontalHeader().setSectionResizeMode(
                QHeaderView.Interactive
            )

            # =================================================
            # TOMBOL CETAK
            # =================================================
            cetak_width = 291
            cetak_height = 30

            cetak_x = (
                table_x
                + (table_width - cetak_width) // 2
            )

            cetak_y = (
                table_y
                + table_height
                + jarak_tabel_cetak
            )

            self.btn_cetak.setGeometry(
                cetak_x,
                cetak_y,
                cetak_width,
                cetak_height
            )

            self.tabel.resizeRowsToContents()

        finally:
            self._sedang_mengatur = False

    def _perbarui_layout_tabel(self):
        if self.isMaximized():
            self._atur_responsif_max()
        else:
            self._kembalikan_geometry_awal()

    # =====================================================
    # KEMBALIKAN GEOMETRY ASLI
    # =====================================================
    def _kembalikan_geometry_awal(self):

        if self._sedang_mengatur:
            return

        self._sedang_mengatur = True

        try:

            for widget, geometry in (
                self._geometry_awal.items()
            ):

                if widget is not None:
                    widget.setGeometry(
                        geometry
                    )

            self._rapikan_lbl_bmn(False)

            # Kembalikan lebar kolom asli
            for index, lebar in enumerate(
                self._column_width_awal
            ):

                self.tabel.setColumnWidth(
                    index,
                    lebar
                )

        finally:
            self._sedang_mengatur = False

    # =====================================================
    # RESIZE EVENT
    # =====================================================
    def resizeEvent(self, event):

        super().resizeEvent(event)

        if self.isMaximized():

            QTimer.singleShot(
                0,
                self._atur_responsif_max
            )

        else:

            self._kembalikan_geometry_awal()

    # =====================================================
    # WINDOW STATE EVENT
    # =====================================================
    def changeEvent(self, event):

        super().changeEvent(event)

        if event.type() == event.WindowStateChange:

            if self.isMaximized():

                QTimer.singleShot(
                    0,
                    self._atur_responsif_max
                )
                QTimer.singleShot(
                    80,
                    self._atur_responsif_max
                )

            else:

                self._kembalikan_geometry_awal()

    # =====================================================
    # MENU BAR
    # =====================================================
    def _setup_menubar(self):

        semua_action = list(
            self.findChildren(QAction)
        )

        if hasattr(self, "menuBar") and self.menuBar():
            semua_action.extend(
                self.menuBar().actions()
            )

        for act in dict.fromkeys(semua_action):
            if not isinstance(act, QAction):
                continue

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
            elif "kelola ruang" in teks or "ruang" in teks:
                act.triggered.connect(
                    self.buka_kelola_ruang
                )
            elif "verifikasi" in teks or "pengajuan" in teks or "ajuan" in teks:
                act.triggered.connect(
                    self.buka_kelola_pengajuan
                )
            elif "riwayat" in teks:
                act.triggered.connect(
                    self.reset_dan_muat_semua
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
    # LOAD FILTER RUANG
    # =====================================================
    def _load_filter_ruang(self):

        self.cmb_ruang.blockSignals(True)

        conn = None
        cursor = None

        try:

            self.cmb_ruang.clear()

            self.cmb_ruang.addItem(
                "Semua Ruang",
                None
            )

            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT
                    id_ruang,
                    kode_ruang,
                    nama_ruang
                FROM ruang
                ORDER BY kode_ruang ASC
                """
            )

            rows = cursor.fetchall() or []

            for row in rows:

                self.cmb_ruang.addItem(
                    f"{row[1]} - {row[2]}",
                    row[0]
                )

        except Exception as e:

            QMessageBox.warning(
                self,
                "Gagal Memuat Ruang",
                f"Daftar ruang gagal dimuat:\n{e}"
            )

        finally:

            if cursor:
                cursor.close()

            if conn:
                conn.close()

            self.cmb_ruang.blockSignals(
                False
            )

    # =====================================================
    # TERAPKAN FILTER
    # =====================================================
    def terapkan_filter(self):

        self.pakai_filter = True

        self.load_data()

    # =====================================================
    # RESET FILTER
    # =====================================================
    def reset_dan_muat_semua(self):

        self.pakai_filter = False

        self.cmb_bulan.setCurrentIndex(0)
        self.cmb_ruang.setCurrentIndex(0)

        self.spin_tahun.setValue(
            QDate.currentDate().year()
        )

        self.load_data()

    # =====================================================
    # LOAD DATA
    # =====================================================
    def load_data(self):

        bulan = (
            self.cmb_bulan.currentData()
            if self.pakai_filter
            else None
        )

        tahun = (
            self.spin_tahun.value()
            if self.pakai_filter
            else None
        )

        id_ruang = (
            self.cmb_ruang.currentData()
            if self.pakai_filter
            else None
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
                    p.status_pengajuan,
                    COALESCE(
                        p.catatan_verifikasi,
                        '-'
                    )
                FROM pengajuan_peminjaman p
                JOIN ruang r
                    ON p.id_ruang = r.id_ruang
                JOIN pengguna u
                    ON p.id_oki = u.id_pengguna
                WHERE 1=1
            """

            params = []

            if bulan is not None:

                sql += """
                    AND MONTH(
                        p.tanggal_mulai
                    ) = %s
                """

                params.append(bulan)

            if tahun is not None:

                sql += """
                    AND YEAR(
                        p.tanggal_mulai
                    ) = %s
                """

                params.append(tahun)

            if id_ruang is not None:

                sql += """
                    AND p.id_ruang = %s
                """

                params.append(id_ruang)

            sql += """
                ORDER BY
                    p.id_pengajuan ASC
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
                f"Data riwayat gagal dimuat:\n{e}"
            )

            return

        finally:

            if cursor:
                cursor.close()

            if conn:
                conn.close()

        self.data_terakhir = rows

        self.tabel.setRowCount(
            len(rows)
        )

        for index, row in enumerate(rows):

            if row[5] and row[6]:

                waktu = (
                    f"{row[5].strftime('%d-%m-%Y')}\n"
                    f"{row[5].strftime('%H:%M')} - "
                    f"{row[6].strftime('%H:%M')}"
                )

            else:

                waktu = "-"

            kode_ruang = row[3] or "-"
            nama_ruang = row[4] or "-"

            isi = [
                str(row[0] or "-"),
                str(row[1] or "-"),
                str(row[2] or "-"),
                f"{kode_ruang} - {nama_ruang}",
                waktu,
                str(row[7] or "-"),
                str(row[8] or "-"),
            ]

            for kolom, nilai in enumerate(isi):

                item = QTableWidgetItem(
                    nilai
                )

                item.setData(
                    Qt.UserRole,
                    row[0]
                )

                if kolom in (0, 4, 5):
                    item.setTextAlignment(
                        Qt.AlignCenter
                    )

                self.tabel.setItem(
                    index,
                    kolom,
                    item
                )

        self.tabel.resizeRowsToContents()

        for row_index in range(
            self.tabel.rowCount()
        ):

            if self.tabel.rowHeight(
                row_index
            ) < 48:

                self.tabel.setRowHeight(
                    row_index,
                    48
                )

    # =====================================================
    # DETAIL PENGAJUAN
    # =====================================================
    def buka_detail(self):

        if self.tabel.currentRow() < 0:
            return

        item = self.tabel.item(
            self.tabel.currentRow(),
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

    # =====================================================
    # CETAK LAPORAN PDF
    # =====================================================
    def cetak_laporan_pdf(self):

        if not self.data_terakhir:

            QMessageBox.warning(
                self,
                "Data Kosong",
                "Tidak ada data riwayat peminjaman untuk dicetak."
            )

            return

        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Simpan Laporan Riwayat BMN",
            "Laporan_Peminjaman_Ruang_BMN.pdf",
            "PDF Files (*.pdf)"
        )

        if not save_path:
            return

        printer = QPrinter(
            QPrinter.HighResolution
        )

        printer.setOutputFormat(
            QPrinter.PdfFormat
        )

        printer.setOutputFileName(
            save_path
        )

        printer.setOrientation(
            QPrinter.Landscape
        )

        document = QTextDocument()

        html = """
        <html>
        <head>
        <style>
            body {
                font-family: Arial;
                color: #1E293B;
            }

            h2 {
                color: #3368A0;
                text-align: center;
                margin-bottom: 5px;
            }

            h3 {
                text-align: center;
                margin-top: 5px;
            }

            table {
                width: 100%;
                border-collapse: collapse;
                font-size: 9pt;
            }

            th {
                background-color: #3368A0;
                color: white;
                padding: 7px;
                border: 1px solid #CBD5E1;
            }

            td {
                padding: 6px;
                border: 1px solid #CBD5E1;
            }

            tr:nth-child(even) {
                background-color: #F4F7FA;
            }
        </style>
        </head>
        <body>
            <h2>POLINEMA PSDKU KEDIRI</h2>
            <h3>LAPORAN RIWAYAT PEMINJAMAN RUANG (BMN)</h3>
            <br>

            <table>
                <tr>
                    <th>No</th>
                    <th>Organisasi</th>
                    <th>Kegiatan</th>
                    <th>Ruang</th>
                    <th>Waktu</th>
                    <th>Status</th>
                    <th>Catatan BMN</th>
                </tr>
        """

        for index, row in enumerate(
            self.data_terakhir,
            start=1
        ):

            if row[5] and row[6]:

                waktu = (
                    f"{row[5].strftime('%d-%m-%Y %H:%M')} "
                    f"s/d {row[6].strftime('%H:%M')}"
                )

            else:

                waktu = "-"

            kode_ruang = row[3] or "-"
            nama_ruang = row[4] or "-"

            isi = [
                str(index),
                str(row[1] or "-"),
                str(row[2] or "-"),
                f"{kode_ruang} - {nama_ruang}",
                waktu,
                str(row[7] or "-"),
                str(row[8] or "-"),
            ]

            html += "<tr>"

            for nilai in isi:

                html += (
                    "<td>"
                    + str(nilai)
                    + "</td>"
                )

            html += "</tr>"

        html += """
            </table>
        </body>
        </html>
        """

        document.setHtml(html)
        document.print_(printer)

        QMessageBox.information(
            self,
            "Berhasil",
            f"Laporan berhasil dicetak ke:\n{save_path}"
        )

        QDesktopServices.openUrl(
            QUrl.fromLocalFile(
                os.path.abspath(save_path)
            )
        )

    # =====================================================
    # PINDAH HALAMAN (PERTAHANKAN MAXIMIZED)
    # =====================================================
    def _pindah_halaman(self, controller_baru):
        sedang_max = self.isMaximized()
        geometri_normal = self.normalGeometry()

        self.win = controller_baru

        if sedang_max:
            self.win.showMaximized()
            for delay in (0, 80, 180):
                if hasattr(self.win, "_atur_responsif_max"):
                    QTimer.singleShot(delay, self.win._atur_responsif_max)
                elif hasattr(self.win, "_perbarui_layout_tabel"):
                    QTimer.singleShot(delay, self.win._perbarui_layout_tabel)
        else:
            if geometri_normal.isValid() and not geometri_normal.isEmpty():
                self.win.setGeometry(geometri_normal)
            self.win.show()

        self.win.raise_()
        self.win.activateWindow()
        self.close()

    # =====================================================
    # DASHBOARD BMN
    # =====================================================
    def buka_dashboard(self):

        from controller.dashboard_bmn import (
            DashboardBMNController
        )

        self._pindah_halaman(
            DashboardBMNController(
                self.user
            )
        )

    # =====================================================
    # KELOLA RUANG BMN
    # =====================================================
    def buka_kelola_ruang(self):

        from controller.bmn_kelola_ruang import (
            BmnKelolaRuangController
        )

        self._pindah_halaman(
            BmnKelolaRuangController(
                self.user
            )
        )

    # =====================================================
    # KELOLA PENGAJUAN BMN
    # =====================================================
    def buka_kelola_pengajuan(self):

        from controller.bmn_kelola_pengajuan import (
            BmnKelolaPengajuanController
        )

        self._pindah_halaman(
            BmnKelolaPengajuanController(
                self.user
            )
        )

    # =====================================================
    # PROFIL BMN
    # =====================================================
    def buka_profil(self):

        from controller.bmn_lihat_profil import (
            BmnLihatProfilController
        )

        self._pindah_halaman(
            BmnLihatProfilController(
                self.user
            )
        )

    # =====================================================
    # LOGOUT
    # =====================================================
    def logout(self):

        reply = QMessageBox.question(
            self,
            "Konfirmasi Logout",
            "Apakah Anda yakin ingin keluar dari sistem?",
            QMessageBox.Yes
            | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:

            from controller.login import (
                LoginController
            )

            self.win = LoginController()
            self.win.show()

            self.close()


# ALIAS CLASS
RiwayatPeminjamanBMNController = (
    BmnRiwayatPeminjamanController
)