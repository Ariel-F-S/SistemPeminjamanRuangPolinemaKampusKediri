import os
from datetime import datetime

from PyQt5.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QFileDialog,
    QLabel,
    QAction,
    QWidget,
    QFrame,
    QPushButton,
    QLineEdit,
    QTextEdit,
    QPlainTextEdit,
    QSizePolicy
)

from PyQt5.QtGui import (
    QStandardItemModel,
    QStandardItem,
    QDesktopServices,
    QPainter,
    QFont,
    QColor,
    QPen
)

from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtCore import Qt, QUrl, QRect, QTimer, QSize

from ui.data_peminjaman_admin import Ui_MainWindow
from model.User import User
from model.connectiondb import get_db_connection

TINGGI_BARIS_NORMAL = 36

TABLE_STYLE_GAMBAR_1 = """
    QTableWidget, QTableView {
        background-color: #FFFFFF;
        alternate-background-color: #F4F7F6;
        color: #1E293B;
        border: 2px solid #C8DFDB;
        border-radius: 8px;
        gridline-color: #E5ECEA;
        selection-background-color: #DCEAF5;
        selection-color: #1E293B;
        font-size: 10pt;
    }

    QTableWidget::item, QTableView::item {
        color: #1E293B;
        padding: 6px;
        border-bottom: 1px solid #E5ECEA;
        border-right: 1px solid #E5ECEA;
    }

    QTableWidget::item:alternate, QTableView::item:alternate {
        background-color: #F4F7F6;
        color: #1E293B;
    }

    QTableWidget::item:selected, QTableView::item:selected {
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
"""


class AdminMonitoringPeminjamanController(QMainWindow):

    def __init__(self, user_data):
        super().__init__()

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user_data
        self.model = User()
        self.win = None

        self.setWindowTitle(
            "POLINEMA PSDKU KEDIRI - Data Peminjaman"
        )

        self._central = self.centralWidget()

        if self._central is None:
            self._central = self

        self._geometry_awal = {}
        self._font_awal = {}
        self._style_awal = {}
        self._minmax_awal = {}
        self._icon_awal = {}

        self._sedang_mengatur = False
        self._mode_max_sebelumnya = False

        self._simpan_tampilan_awal()

        if hasattr(self.ui, "label_11"):
            self.ui.label_11.setText(
                "Data Peminjaman Ruang (Disetujui & Selesai)"
            )

        self.lbl_judul_kartu = sorted(
            [
                lbl
                for lbl in self.findChildren(QLabel)
                if "akun oki" in lbl.text().lower()
            ],
            key=lambda w: w.geometry().x()
        )

        if len(self.lbl_judul_kartu) >= 3:
            self.lbl_judul_kartu[0].setText("Akun OKI :")
            self.lbl_judul_kartu[1].setText("Total Ruang :")
            self.lbl_judul_kartu[2].setText("Menunggu :")

        self.label_angka = sorted(
            [
                lbl
                for lbl in self.findChildren(QLabel)
                if lbl.text().strip().lower() == "textlabel"
            ],
            key=lambda w: (
                round(w.geometry().y() / 15),
                w.geometry().x()
            )
        )

        # =================================================
        # TABLE WIDGET
        # =================================================
        if hasattr(self.ui, "tableWidget"):

            self.ui.tableWidget.setColumnCount(6)

            self.ui.tableWidget.setHorizontalHeaderLabels([
                "ID",
                "OKI",
                "Kegiatan",
                "Ruang",
                "Waktu Pinjam",
                "Status"
            ])

            self._atur_proporsi_kolom(
                self.ui.tableWidget.horizontalHeader()
            )

            v_header = self.ui.tableWidget.verticalHeader()
            v_header.setVisible(False)
            v_header.setDefaultSectionSize(TINGGI_BARIS_NORMAL)

            self.ui.tableWidget.setWordWrap(False)
            self.ui.tableWidget.setAlternatingRowColors(True)
            self.ui.tableWidget.setStyleSheet(TABLE_STYLE_GAMBAR_1)

            self.ui.tableWidget.setSelectionBehavior(
                QAbstractItemView.SelectRows
            )

            self.ui.tableWidget.setSelectionMode(
                QAbstractItemView.SingleSelection
            )

            self.ui.tableWidget.setEditTriggers(
                QAbstractItemView.NoEditTriggers
            )

            self.ui.tableWidget.setSizePolicy(
                QSizePolicy.Expanding,
                QSizePolicy.Expanding
            )

            self.ui.tableWidget.doubleClicked.connect(
                self.buka_detail_pengajuan
            )

        # =================================================
        # TABLE VIEW
        # =================================================
        elif hasattr(self.ui, "tableView"):

            self.table_model = QStandardItemModel()

            self.ui.tableView.setModel(
                self.table_model
            )

            v_header = self.ui.tableView.verticalHeader()
            v_header.setVisible(False)
            v_header.setDefaultSectionSize(TINGGI_BARIS_NORMAL)

            self.ui.tableView.setWordWrap(False)
            self.ui.tableView.setAlternatingRowColors(True)
            self.ui.tableView.setStyleSheet(TABLE_STYLE_GAMBAR_1)

            self.ui.tableView.setSelectionBehavior(
                QAbstractItemView.SelectRows
            )

            self.ui.tableView.setSelectionMode(
                QAbstractItemView.SingleSelection
            )

            self.ui.tableView.setEditTriggers(
                QAbstractItemView.NoEditTriggers
            )

            self.ui.tableView.setSizePolicy(
                QSizePolicy.Expanding,
                QSizePolicy.Expanding
            )

            self.ui.tableView.doubleClicked.connect(
                self.buka_detail_pengajuan
            )

        # =================================================
        # BUTTON CETAK PDF
        # =================================================
        if hasattr(self.ui, "pushButton_7"):
            self.ui.pushButton_7.clicked.connect(
                self.cetak_riwayat_pdf
            )

        # =================================================
        # BUTTON NAVIGASI
        # =================================================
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
            self.buka_monitoring_pengajuan
        )

        self.ui.pushButton_5.clicked.connect(
            self.load_data
        )

        self.ui.pushButton_6.clicked.connect(
            self.logout
        )

        self._setup_menubar()

        self.load_data()

    # =====================================================
    # SIMPAN GEOMETRY, FONT, STYLE ASLI
    # =====================================================
    def _simpan_tampilan_awal(self):

        self._geometry_awal.clear()
        self._font_awal.clear()
        self._style_awal.clear()
        self._minmax_awal.clear()
        self._icon_awal.clear()

        for widget in self._central.findChildren(QWidget):

            self._geometry_awal[widget] = (
                widget.geometry()
            )

            self._font_awal[widget] = (
                widget.font()
            )

            self._style_awal[widget] = (
                widget.styleSheet()
            )

            self._minmax_awal[widget] = (
                widget.minimumSize(),
                widget.maximumSize()
            )

            if isinstance(widget, QPushButton):
                self._icon_awal[widget] = widget.iconSize()

    # =====================================================
    # MENCARI TABEL AKTIF
    # =====================================================
    def _ambil_tabel(self):

        if hasattr(self.ui, "tableWidget"):
            return self.ui.tableWidget

        if hasattr(self.ui, "tableView"):
            return self.ui.tableView

        return None

    def _rapikan_tombol_sidebar_max(self):
        sidebar_names = [
            "pushButton",
            "pushButton_2",
            "pushButton_3",
            "pushButton_4",
            "pushButton_5",
            "pushButton_6"
        ]
        buttons = [
            getattr(self.ui, name)
            for name in sidebar_names
            if hasattr(self.ui, name) and getattr(self.ui, name) is not None
        ]
        if not buttons:
            return 160

        geo_pertama = self._geometry_awal.get(buttons[0], buttons[0].geometry())
        base_x = geo_pertama.x()
        base_y = geo_pertama.y()

        btn_w = min(max(geo_pertama.width() + 28, 185), 210)
        btn_h = max(geo_pertama.height() + 8, 42)
        gap_y = 12

        for idx, btn in enumerate(buttons):
            y_pos = base_y + idx * (btn_h + gap_y)
            btn.setGeometry(base_x, y_pos, btn_w, btn_h)
            btn.setIconSize(QSize(18, 18))

            font = QFont(self._font_awal.get(btn, btn.font()))
            font.setPointSizeF(10.5)
            btn.setFont(font)

        return base_x + btn_w

    def _rapikan_kartu_ringkasan_max(self, konten_x, konten_lebar):
        frames = [
            getattr(self.ui, name, None)
            for name in ("frame", "frame_2", "frame_3")
            if getattr(self.ui, name, None) is not None
        ]
        frame_4 = getattr(self.ui, "frame_4", None)

        if len(frames) == 3:
            gap = 16
            lebar_kartu = max(
                180,
                (konten_lebar - (gap * 2)) // 3
            )
            sisa = konten_lebar - ((lebar_kartu * 3) + (gap * 2))

            for idx, frm in enumerate(frames):
                geo_frm = self._geometry_awal.get(frm, frm.geometry())
                x_frm = konten_x + idx * (lebar_kartu + gap)
                w_frm = lebar_kartu + (sisa if idx == 2 else 0)
                frm.setGeometry(x_frm, geo_frm.y(), w_frm, geo_frm.height())

                anak_lbl = [
                    w for w in frm.findChildren(QLabel)
                    if w.parentWidget() is frm
                ]
                anak_lbl.sort(key=lambda w: self._geometry_awal.get(w, w.geometry()).x())

                if len(anak_lbl) >= 2:
                    lbl_kiri, lbl_kanan = anak_lbl[0], anak_lbl[-1]
                    h_lbl = max(20, geo_frm.height() - 8)

                    w_kiri = 125
                    x_kiri = 16
                    w_kanan = 60
                    x_kanan = x_kiri + w_kiri + 12
                    if x_kanan + w_kanan > w_frm - 12:
                        x_kanan = max(x_kiri + w_kiri + 4, w_frm - w_kanan - 12)

                    lbl_kiri.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                    lbl_kiri.setGeometry(x_kiri, 4, w_kiri, h_lbl)

                    lbl_kanan.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                    lbl_kanan.setGeometry(x_kanan, 4, w_kanan, h_lbl)

        if frame_4 is not None:
            geo_f4 = self._geometry_awal.get(frame_4, frame_4.geometry())
            frame_4.setGeometry(konten_x, geo_f4.y(), konten_lebar, geo_f4.height())

            anak_f4 = [
                w for w in frame_4.findChildren(QLabel)
                if w.parentWidget() is frame_4
            ]
            anak_f4.sort(key=lambda w: self._geometry_awal.get(w, w.geometry()).x())

            if len(anak_f4) >= 2:
                lbl_t4, lbl_n4 = anak_f4[0], anak_f4[-1]
                h_lbl4 = max(20, geo_f4.height() - 8)

                w_t4 = 240
                w_n4 = 60
                total_isi = w_t4 + 10 + w_n4
                x_t4 = max(16, (frame_4.width() - total_isi) // 2)
                x_n4 = x_t4 + w_t4 + 10

                lbl_t4.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                lbl_t4.setGeometry(x_t4, 4, w_t4, h_lbl4)

                lbl_n4.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                lbl_n4.setGeometry(x_n4, 4, w_n4, h_lbl4)

    # =====================================================
    # RESPONSIVE MAXIMIZE
    # =====================================================
    def _atur_responsif_max(self):

        if self._sedang_mengatur:
            return

        if not self.isMaximized():
            return

        width = self._central.width()
        height = self._central.height()

        if width <= 0 or height <= 0:
            return

        self._sedang_mengatur = True

        try:

            tabel = self._ambil_tabel()

            if tabel is None:
                return

            kanan_sidebar = self._rapikan_tombol_sidebar_max()

            geo_tabel = self._geometry_awal.get(
                tabel,
                tabel.geometry()
            )

            margin_kanan = 24
            margin_bawah = 22

            tabel_x = max(
                kanan_sidebar + 24,
                geo_tabel.x()
            )
            tabel_y = geo_tabel.y()

            tabel_width = max(
                300,
                width - tabel_x - margin_kanan
            )

            tabel_height = max(
                180,
                height - tabel_y - margin_bawah
            )

            for lbl_name in ("label", "label_11"):
                if hasattr(self.ui, lbl_name):
                    lbl = getattr(self.ui, lbl_name)
                    geo_l = self._geometry_awal.get(lbl, lbl.geometry())
                    lbl.setGeometry(
                        tabel_x,
                        geo_l.y(),
                        max(geo_l.width(), tabel_width),
                        geo_l.height()
                    )

            self._rapikan_kartu_ringkasan_max(tabel_x, tabel_width)

            tabel.setGeometry(
                tabel_x,
                tabel_y,
                tabel_width,
                tabel_height
            )
            tabel.setStyleSheet(TABLE_STYLE_GAMBAR_1)

            header = tabel.horizontalHeader()

            self._atur_proporsi_kolom(
                header
            )

            header.setMinimumSectionSize(
                55
            )

            header.setDefaultAlignment(
                Qt.AlignCenter
            )

            tabel.verticalHeader().setDefaultSectionSize(
                TINGGI_BARIS_NORMAL
            )
            model_tabel = tabel.model()
            if model_tabel is not None:
                for r in range(model_tabel.rowCount()):
                    tabel.setRowHeight(r, TINGGI_BARIS_NORMAL)

            sidebar_set = {
                getattr(self.ui, name, None)
                for name in (
                    "pushButton",
                    "pushButton_2",
                    "pushButton_3",
                    "pushButton_4",
                    "pushButton_5",
                    "pushButton_6"
                )
            }

            for widget, font_awal in self._font_awal.items():

                if widget is None or widget in sidebar_set:
                    continue

                font = QFont(font_awal)
                ukuran = font_awal.pointSizeF()
                if ukuran <= 0:
                    ukuran = 10

                if widget is tabel:
                    font.setPointSizeF(min(ukuran + 0.5, 11.5))
                elif isinstance(widget, QLabel):
                    if widget.parentWidget() in (
                        getattr(self.ui, "frame", None),
                        getattr(self.ui, "frame_2", None),
                        getattr(self.ui, "frame_3", None),
                        getattr(self.ui, "frame_4", None),
                    ):
                        font.setPointSizeF(min(ukuran, 11))
                    else:
                        font.setPointSizeF(min(ukuran + 1, 14))
                elif isinstance(widget, QPushButton):
                    font.setPointSizeF(min(ukuran + 0.5, 11.5))

                widget.setFont(font)

            if hasattr(self.ui, "pushButton_7"):

                tombol = self.ui.pushButton_7

                geo = self._geometry_awal.get(
                    tombol,
                    tombol.geometry()
                )

                tombol_width = max(geo.width() + 20, 140)
                tombol_height = max(geo.height() + 6, 38)

                tombol_x = max(
                    tabel_x,
                    width - tombol_width - 25
                )

                tombol_y = max(
                    geo.y(),
                    height - tombol_height - 20
                )

                tombol.setGeometry(
                    tombol_x,
                    tombol_y,
                    tombol_width,
                    tombol_height
                )

                tabel.setGeometry(
                    tabel_x,
                    tabel_y,
                    tabel_width,
                    max(
                        180,
                        tombol_y - tabel_y - 18
                    )
                )

        finally:
            self._sedang_mengatur = False

    # =====================================================
    # RESTORE TAMPILAN DESIGNER
    # =====================================================
    def _kembalikan_tampilan_awal(self):

        if self._sedang_mengatur:
            return

        self._sedang_mengatur = True

        try:

            tabel = self._ambil_tabel()

            for widget, geometry in self._geometry_awal.items():

                if widget is not None:
                    widget.setGeometry(
                        geometry
                    )

            for widget, font in self._font_awal.items():

                if widget is not None:
                    widget.setFont(
                        font
                    )

            for widget, style in self._style_awal.items():

                if widget is not None and widget is not tabel:
                    widget.setStyleSheet(
                        style
                    )

            for widget, ukuran in self._minmax_awal.items():

                if widget is not None:

                    minimum, maximum = ukuran

                    widget.setMinimumSize(
                        minimum
                    )

                    widget.setMaximumSize(
                        maximum
                    )

            for widget, icon_sz in self._icon_awal.items():
                if widget is not None:
                    widget.setIconSize(icon_sz)

            if tabel is not None:

                tabel.setStyleSheet(TABLE_STYLE_GAMBAR_1)

                self._atur_proporsi_kolom(
                    tabel.horizontalHeader()
                )

                tabel.verticalHeader().setDefaultSectionSize(
                    TINGGI_BARIS_NORMAL
                )
                model_tabel = tabel.model()
                if model_tabel is not None:
                    for r in range(model_tabel.rowCount()):
                        tabel.setRowHeight(r, TINGGI_BARIS_NORMAL)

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

            self._kembalikan_tampilan_awal()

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

            else:

                self._kembalikan_tampilan_awal()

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
                    self.buka_kelola_akun
                )

            elif "ruang" in teks:

                act.triggered.connect(
                    self.buka_monitoring_ruang
                )

            elif "pengajuan" in teks or "ajuan" in teks:

                act.triggered.connect(
                    self.buka_monitoring_pengajuan
                )

            elif "peminjaman" in teks or "riwayat" in teks:

                act.triggered.connect(
                    self.load_data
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
    # PROPORSI KOLOM
    # =====================================================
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
    # UPDATE STATISTIK
    # =====================================================
    def _update_statistik_kartu(self):

        conn = None
        cursor = None

        try:

            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute(
                "SELECT COUNT(*) FROM pengguna WHERE role = 'oki'"
            )

            jml_oki = cursor.fetchone()[0]

            cursor.execute(
                "SELECT COUNT(*) FROM ruang"
            )

            jml_ruang = cursor.fetchone()[0]

            cursor.execute(
                """
                SELECT COUNT(*)
                FROM pengajuan_peminjaman
                WHERE status_pengajuan = 'Menunggu'
                """
            )

            jml_menunggu = cursor.fetchone()[0]

            cursor.execute(
                """
                SELECT COUNT(*)
                FROM pengajuan_peminjaman
                WHERE status_pengajuan IN ('Disetujui', 'Selesai')
                """
            )

            jml_disetujui = cursor.fetchone()[0]

        finally:

            if cursor:
                cursor.close()

            if conn:
                conn.close()

        if len(self.label_angka) >= 4:

            self.label_angka[0].setText(
                str(jml_oki)
            )

            self.label_angka[1].setText(
                str(jml_ruang)
            )

            self.label_angka[2].setText(
                str(jml_menunggu)
            )

            self.label_angka[3].setText(
                str(jml_disetujui)
            )

    # =====================================================
    # AMBIL DATA PEMINJAMAN
    # =====================================================
    def _ambil_data_peminjaman(self):

        data = (
            self.model.select_pengajuan_admin("Disetujui")
            or []
        ) + (
            self.model.select_pengajuan_admin("Selesai")
            or []
        )

        return sorted(
            data,
            key=lambda r: r[0]
        )

    # =====================================================
    # LOAD DATA
    # =====================================================
    def load_data(self):

        self._update_statistik_kartu()

        rows = self._ambil_data_peminjaman()

        headers = [
            "ID",
            "Organisasi (OKI)",
            "Nama Kegiatan",
            "Ruang",
            "Waktu Pinjam",
            "Status"
        ]

        if hasattr(self.ui, "tableWidget"):

            table = self.ui.tableWidget

            table.setRowCount(
                len(rows)
            )

            for idx, row in enumerate(rows):

                waktu = (
                    f"{row[5].strftime('%d-%m-%Y %H:%M')} "
                    f"s/d {row[6].strftime('%H:%M')}"
                )

                items = [
                    str(row[0]),
                    row[1],
                    row[2],
                    f"{row[3]} - {row[4]}",
                    waktu,
                    row[7]
                ]

                for col, val in enumerate(items):

                    item = QTableWidgetItem(
                        str(val or "-")
                    )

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

                table.setRowHeight(idx, TINGGI_BARIS_NORMAL)

        elif hasattr(self.ui, "tableView"):

            self.table_model.clear()

            self.table_model.setHorizontalHeaderLabels(
                headers
            )

            self._atur_proporsi_kolom(
                self.ui.tableView.horizontalHeader()
            )

            for row in rows:

                waktu = (
                    f"{row[5].strftime('%d-%m-%Y %H:%M')} "
                    f"s/d {row[6].strftime('%H:%M')}"
                )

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

                item_waktu = QStandardItem(
                    waktu
                )

                item_waktu.setTextAlignment(
                    Qt.AlignCenter
                )

                item_status = QStandardItem(
                    str(row[7] or "-")
                )

                item_status.setTextAlignment(
                    Qt.AlignCenter
                )

                self.table_model.appendRow([
                    item_id,
                    QStandardItem(str(row[1] or "-")),
                    QStandardItem(str(row[2] or "-")),
                    QStandardItem(
                        f"{row[3]} - {row[4]}"
                    ),
                    item_waktu,
                    item_status
                ])

            for r in range(self.table_model.rowCount()):
                self.ui.tableView.setRowHeight(r, TINGGI_BARIS_NORMAL)

    # =====================================================
    # CETAK PDF
    # =====================================================
    def cetak_riwayat_pdf(self):

        rows = self._ambil_data_peminjaman()

        if not rows:

            QMessageBox.warning(
                self,
                "Data Kosong",
                "Belum ada data peminjaman untuk dicetak."
            )

            return

        default_name = (
            "Riwayat_Peminjaman_Ruang_"
            f"{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
        )

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Simpan Laporan Riwayat Peminjaman",
            default_name,
            "PDF Files (*.pdf)"
        )

        if not file_path:
            return

        printer = QPrinter(
            QPrinter.HighResolution
        )

        printer.setOutputFormat(
            QPrinter.PdfFormat
        )

        printer.setOutputFileName(
            file_path
        )

        printer.setOrientation(
            QPrinter.Landscape
        )

        painter = QPainter()

        if not painter.begin(printer):

            QMessageBox.critical(
                self,
                "Error",
                "Gagal membuat file PDF."
            )

            return

        page_rect = printer.pageRect()

        margin = int(
            page_rect.width() * 0.04
        )

        usable_w = (
            page_rect.width()
- (2 * margin)
        )

        y = margin

        painter.setPen(
            QColor("#3368A0")
        )

        painter.setFont(
            QFont("Arial", 14, QFont.Bold)
        )

        painter.drawText(
            QRect(
                margin,
                y,
                usable_w,
                320
            ),
            Qt.AlignCenter,
            "POLITEKNIK NEGERI MALANG - PSDKU KEDIRI"
        )

        y += 300

        painter.setPen(
            QColor("#1E293B")
        )

        painter.setFont(
            QFont("Arial", 11, QFont.Bold)
        )

        painter.drawText(
            QRect(
                margin,
                y,
                usable_w,
                280
            ),
            Qt.AlignCenter,
            "LAPORAN RIWAYAT PEMINJAMAN RUANG KAMPUS"
        )

        y += 280

        nama_admin = (
            self.user.get(
                "nama",
                "Administrator Kampus (Admin)"
            )
            if isinstance(self.user, dict)
            else "Administrator Kampus (Admin)"
        )

        tgl_cetak = datetime.now().strftime(
            "%d-%m-%Y %H:%M"
        )

        painter.setPen(
            QColor("#475569")
        )

        painter.setFont(
            QFont("Arial", 8)
        )

        painter.drawText(
            QRect(
                margin,
                y,
                usable_w,
                240
            ),
            Qt.AlignCenter,
            (
                f"Dicetak oleh: {nama_admin} (Admin) "
                f"| Tanggal Cetak: {tgl_cetak}"
            )
        )

        y += 260

        painter.setPen(
            QPen(
                QColor("#3368A0"),
                25
            )
        )

        painter.drawLine(
            margin,
            y,
            margin + usable_w,
            y
        )

        y += 180

        rasio = [
            0.06,
            0.20,
            0.24,
            0.20,
            0.18,
            0.12
        ]

        col_widths = [
            int(usable_w * r)
            for r in rasio
        ]

        headers = [
            "No",
            "Organisasi (OKI)",
            "Nama Kegiatan",
            "Ruang",
            "Waktu Pinjam",
            "Status"
        ]

        def gambar_header(pos_y):

            row_h = 420
            x = margin

            painter.setFont(
                QFont("Arial", 9, QFont.Bold)
            )

            for i, h_text in enumerate(headers):

                rect = QRect(
                    x,
                    pos_y,
                    col_widths[i],
                    row_h
                )

                painter.fillRect(
                    rect,
                    QColor("#3368A0")
                )

                painter.setPen(
                    QPen(
                        QColor("#94A3B8"),
                        10
                    )
                )

                painter.drawRect(
                    rect
                )

                painter.setPen(
                    QColor("#FFFFFF")
                )

                painter.drawText(
                    rect,
                    Qt.AlignCenter | Qt.TextWordWrap,
                    h_text
                )

                x += col_widths[i]

            return pos_y + row_h

        y = gambar_header(y)

        painter.setFont(
            QFont("Arial", 8)
        )

        for no, row in enumerate(rows, start=1):

            waktu = (
                f"{row[5].strftime('%d-%m-%Y %H:%M')}\n"
                f"s/d {row[6].strftime('%H:%M')}"
            )

            isi_kolom = [
                str(no),
                str(row[1] or "-"),
                str(row[2] or "-"),
                f"{row[3]} - {row[4]}",
                waktu,
                str(row[7] or "-")
            ]

            row_h = 520

            if y + row_h > page_rect.height() - margin:

                printer.newPage()

                y = gambar_header(
                    margin
                )

                painter.setFont(
                    QFont("Arial", 8)
                )

            x = margin

            bg_color = (
                QColor("#F4F7FA")
                if no % 2 == 0
                else QColor("#FFFFFF")
            )

            for i, val in enumerate(isi_kolom):

                rect = QRect(
                    x,
                    y,
                    col_widths[i],
                    row_h
                )

                painter.fillRect(
                    rect,
                    bg_color
                )

                painter.setPen(
                    QPen(
                        QColor("#CBD5E1"),
                        10
                    )
                )

                painter.drawRect(
                    rect
                )

                painter.setPen(
                    QColor("#1E293B")
                )

                text_rect = rect.adjusted(
                    60,
                    30,
                    -60,
                    -30
                )

                align = (
                    Qt.AlignCenter
                    if i in (0, 4, 5)
                    else Qt.AlignLeft | Qt.AlignVCenter
                )

                painter.drawText(
                    text_rect,
                    align | Qt.TextWordWrap,
                    val
                )

                x += col_widths[i]

            y += row_h

        painter.end()

        QMessageBox.information(
            self,
            "Berhasil",
            (
                "Laporan riwayat peminjaman berhasil "
                f"disimpan di:\n{file_path}"
            )
        )

        QDesktopServices.openUrl(
            QUrl.fromLocalFile(
                os.path.abspath(file_path)
            )
        )

    # =====================================================
    # DETAIL PENGAJUAN
    # =====================================================
    def buka_detail_pengajuan(self):

        id_pengajuan = None

        if hasattr(self.ui, "tableWidget"):

            row_idx = (
                self.ui.tableWidget.currentRow()
            )

            if row_idx < 0:
                return

            item = self.ui.tableWidget.item(
                row_idx,
                0
            )

            if item:
                id_pengajuan = item.data(
                    Qt.UserRole
                )

        elif hasattr(self.ui, "tableView"):

            indexes = (
                self.ui.tableView
                .selectionModel()
                .selectedRows()
            )

            if not indexes:
                return

            id_pengajuan = (
                self.table_model
                .item(indexes[0].row(), 0)
                .data(Qt.UserRole)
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
    def _pindah_halaman(self, controller):

        sebelumnya_max = self.isMaximized()

        self.win = controller
        self.win.show()

        if sebelumnya_max:
            self.win.showMaximized()

        self.close()

    def buka_dashboard(self):

        from controller.dashboard_admin import (
            DashboardAdminController
        )

        self._pindah_halaman(
            DashboardAdminController(self.user)
        )

    def buka_kelola_akun(self):

        from controller.admin_kelola_akun import (
            AdminKelolaAkunController
        )

        self._pindah_halaman(
            AdminKelolaAkunController(self.user)
        )

    def buka_monitoring_ruang(self):

        from controller.admin_monitoring_ruang import (
            AdminMonitoringRuangController
        )

        self._pindah_halaman(
            AdminMonitoringRuangController(self.user)
        )

    def buka_monitoring_pengajuan(self):

        from controller.admin_monitoring_pengajuan import (
            AdminMonitoringPengajuanController
        )

        self._pindah_halaman(
            AdminMonitoringPengajuanController(self.user)
        )

    def buka_profil(self):

        from controller.admin_lihat_profil import (
            AdminLihatProfilController
        )

        self._pindah_halaman(
            AdminLihatProfilController(self.user)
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

            from controller.login import (
                LoginController
            )

            self.win = LoginController()

            self.win.show()

            self.close()