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
    QAbstractSpinBox,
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
    QPainter,
    QPen,
)

from PyQt5.QtPrintSupport import QPrinter

from PyQt5.QtCore import (
    Qt,
    QUrl,
    QDate,
    QTimer,
    QPoint,
    QPointF,
    QSize,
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
_COMBO_STYLE = """
QComboBox {
    background-color: #28466F;
    color: #FFFFFF;
    border: 1px solid #5478A4;
    border-radius: 5px;
    padding-left: 8px;
    padding-right: 22px;
    font-size: 9.5pt;
    font-weight: 600;
}

QComboBox:hover {
    background-color: #305382;
    border: 1px solid #759CC9;
}

QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 22px;
    background-color: #203A5E;
    border-left: 1px solid #5478A4;
    border-top-right-radius: 5px;
    border-bottom-right-radius: 5px;
}

QComboBox::down-arrow {
    width: 0px;
    height: 0px;
}

QComboBox QAbstractItemView {
    background-color: #28466F;
    color: #FFFFFF;
    selection-background-color: #3C669E;
    selection-color: #FFFFFF;
    border: 1px solid #5478A4;
}
"""

_SPIN_STYLE = """
QSpinBox {
    background-color: #28466F;
    color: #FFFFFF;
    border: 1px solid #5478A4;
    border-radius: 5px;
    padding-left: 6px;
    padding-right: 6px;
    font-size: 9.5pt;
    font-weight: 600;
}

QSpinBox:hover {
    background-color: #305382;
    border: 1px solid #759CC9;
}
"""


class _ComboPanahOverlay(QWidget):
    """Menggambar ikon panah (v / ^) kecil yang bersih di sisi kanan QComboBox."""

    def __init__(self, parent_combo, arah="down", warna="#FFFFFF"):
        super().__init__(parent_combo)
        self._arah = arah
        self._warna = QColor(warna)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h / 2.0

        pen = QPen(self._warna, 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        painter.setPen(pen)

        if self._arah == "up":
            painter.drawLine(QPointF(cx - 4.0, cy + 1.8), QPointF(cx, cy - 2.2))
            painter.drawLine(QPointF(cx, cy - 2.2), QPointF(cx + 4.0, cy + 1.8))
        else:
            painter.drawLine(QPointF(cx - 4.0, cy - 1.8), QPointF(cx, cy + 2.2))
            painter.drawLine(QPointF(cx, cy + 2.2), QPointF(cx + 4.0, cy - 1.8))

        painter.end()


def _pasang_panah_combo(combo, arah="down"):
    if not isinstance(combo, QComboBox):
        return None

    overlay = getattr(combo, "_panah_overlay", None)
    if not isinstance(overlay, _ComboPanahOverlay):
        overlay = _ComboPanahOverlay(combo, arah=arah, warna="#FFFFFF")
        combo._panah_overlay = overlay
    else:
        overlay._arah = arah

    lebar_btn = 22
    tinggi = max(16, combo.height() - 2)
    x_pos = max(0, combo.width() - lebar_btn - 1)
    y_pos = max(1, (combo.height() - tinggi) // 2)
    overlay.setGeometry(x_pos, y_pos, lebar_btn, tinggi)
    overlay.raise_()
    overlay.show()
    overlay.update()
    return overlay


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
        self._font_nav_awal = {}
        self._geometry_lbl_bmn_awal = None
        self._column_width_awal = []
        self._sidebar_buttons = []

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

        self._sidebar_buttons = [
            b for b in (
                self.btn_dashboard,
                self.btn_kelola_ruang,
                self.btn_verifikasi,
                self.btn_riwayat,
                self.btn_logout,
            )
            if isinstance(b, QPushButton)
        ]

        # =================================================
        # LABEL USER BMN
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
        # FILTER TAHUN (MODEL KETIK TANPA TOMBOL SPIN)
        # =================================================
        self.spin_tahun.setStyleSheet(
            _SPIN_STYLE
        )
        self.spin_tahun.setButtonSymbols(
            QAbstractSpinBox.NoButtons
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
        self._kembalikan_geometry_awal()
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
    # STYLE & SETUP TABEL
    # =====================================================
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

    def _setup_tabel(self):

        self._setup_table_style()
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

        self.tabel.setShowGrid(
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
        self._font_nav_awal.clear()

        for widget in self.central.findChildren(
            QWidget
        ):

            self._geometry_awal[widget] = (
                widget.geometry()
            )

        for btn_nav in self._sidebar_buttons:
            self._font_nav_awal[btn_nav] = QFont(btn_nav.font())

        if isinstance(self._lbl_bmn, QLabel):
            self._geometry_lbl_bmn_awal = self._lbl_bmn.geometry()

        self._column_width_awal = [
            self.tabel.columnWidth(i)
            for i in range(
                self.tabel.columnCount()
            )
        ]

    # =====================================================
    # NAVIGASI SIDEBAR & BARIS FILTER
    # =====================================================
    def _rapikan_navigasi_sidebar(self, maximized):
        if not self._sidebar_buttons:
            return 160

        lebar_sidebar = 200 if maximized else 165
        tinggi_btn = 42 if maximized else 36
        jarak_btn = 14 if maximized else 12
        font_pt = 11.0 if maximized else 10.0
        icon_size = 18 if maximized else 16

        pertama = self._sidebar_buttons[0]
        geo_awal = self._geometry_awal.get(pertama, pertama.geometry())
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

    def _rapikan_label_dan_filter(self, maximized, kanan_sidebar, lebar_area):
        x_konten = kanan_sidebar + 20
        margin_kanan = 25

        for nama_lbl in ("label_2", "label_6", "label_7"):
            lbl_judul = getattr(self.ui, nama_lbl, None)
            if isinstance(lbl_judul, QLabel) and lbl_judul in self._geometry_awal:
                geo = self._geometry_awal[lbl_judul]
                if geo.x() < x_konten:
                    lbl_judul.setGeometry(
                        x_konten,
                        geo.y(),
                        max(geo.width(), 220),
                        geo.height(),
                    )
                    lbl_judul.raise_()

        tinggi_filter = 32 if maximized else 30
        posisi_y_filter = 116
        x_cursor = x_konten

        lbl_bulan = getattr(self.ui, "label_3", None)
        if isinstance(lbl_bulan, QLabel):
            lbl_bulan.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            lbl_bulan.setGeometry(x_cursor, posisi_y_filter, 52, tinggi_filter)
            lbl_bulan.raise_()
            x_cursor += 56

        lebar_bulan = 176 if maximized else 152
        self.cmb_bulan.setGeometry(x_cursor, posisi_y_filter, lebar_bulan, tinggi_filter)
        self.cmb_bulan.raise_()
        _pasang_panah_combo(self.cmb_bulan, arah="down")
        x_cursor += lebar_bulan + 16

        lbl_tahun = getattr(self.ui, "label_4", None)
        if isinstance(lbl_tahun, QLabel):
            lbl_tahun.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            lbl_tahun.setGeometry(x_cursor, posisi_y_filter, 54, tinggi_filter)
            lbl_tahun.raise_()
            x_cursor += 58

        lebar_tahun = 76 if maximized else 68
        self.spin_tahun.setGeometry(x_cursor, posisi_y_filter, lebar_tahun, tinggi_filter)
        self.spin_tahun.raise_()
        x_cursor += lebar_tahun + 16

        lbl_ruang = getattr(self.ui, "label_5", None)
        if isinstance(lbl_ruang, QLabel):
            lbl_ruang.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            lbl_ruang.setGeometry(x_cursor, posisi_y_filter, 54, tinggi_filter)
            lbl_ruang.raise_()
            x_cursor += 58

        lebar_tombol_filter = 104 if maximized else 92
        x_tombol_filter = max(
            x_cursor + 130,
            lebar_area - lebar_tombol_filter - margin_kanan,
        )

        lebar_combo_ruang = max(130, x_tombol_filter - x_cursor - 14)
        self.cmb_ruang.setGeometry(x_cursor, posisi_y_filter, lebar_combo_ruang, tinggi_filter)
        self.cmb_ruang.raise_()
        _pasang_panah_combo(self.cmb_ruang, arah="down")

        self.btn_tampilkan.setGeometry(
            x_tombol_filter,
            posisi_y_filter,
            lebar_tombol_filter,
            tinggi_filter,
        )
        self.btn_tampilkan.raise_()

        return x_konten, max(350, lebar_area - x_konten - margin_kanan)

    # =====================================================
    # RESPONSIVE MAXIMIZED
    # =====================================================
    def _atur_responsif_max(self):

        if self._sedang_mengatur:
            return

        if not self.isMaximized():
            self._kembalikan_geometry_awal()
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
            kanan_nav = self._rapikan_navigasi_sidebar(True)
            self._rapikan_lbl_bmn(True)
            x_konten, table_width = self._rapikan_label_dan_filter(True, kanan_nav, width)

            geometry_awal = (
                self._geometry_awal.get(
                    self.tabel
                )
            )

            if geometry_awal is None:
                return

            table_x = x_konten
            table_y = max(160, geometry_awal.y())

            margin_bawah = 25
            tinggi_tombol_cetak = 34
            jarak_tabel_cetak = 18

            table_height = max(
                180,
                height
                - table_y
                - margin_bawah
                - tinggi_tombol_cetak
                - jarak_tabel_cetak,
            )

            self.tabel.setGeometry(
                table_x,
                table_y,
                table_width,
                table_height
            )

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

            cetak_width = 291
            cetak_height = tinggi_tombol_cetak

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
    # KEMBALIKAN GEOMETRY ASLI & RAPIKAN NAVIGASI NORMAL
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

            kanan_nav = self._rapikan_navigasi_sidebar(False)
            self._rapikan_lbl_bmn(False)
            lebar_area = self.central.width() if self.central else self.width()
            x_konten, table_width = self._rapikan_label_dan_filter(
                False,
                kanan_nav,
                max(lebar_area, kanan_nav + 840),
            )

            geo_tbl = self._geometry_awal.get(self.tabel)
            if geo_tbl is not None:
                self.tabel.setGeometry(
                    x_konten,
                    geo_tbl.y(),
                    table_width,
                    geo_tbl.height(),
                )

            geo_cetak = self._geometry_awal.get(self.btn_cetak)
            if geo_cetak is not None and geo_tbl is not None:
                cetak_w = max(geo_cetak.width(), 220)
                cetak_x = x_konten + max(0, (table_width - cetak_w) // 2)
                self.btn_cetak.setGeometry(
                    cetak_x,
                    geo_cetak.y(),
                    cetak_w,
                    geo_cetak.height(),
                )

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

        self.tabel.setUpdatesEnabled(False)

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

        self.tabel.setUpdatesEnabled(True)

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