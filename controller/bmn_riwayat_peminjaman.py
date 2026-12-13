import os
import traceback
from datetime import datetime

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QMessageBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QComboBox, QSpinBox, QPushButton,
    QLabel, QFileDialog, QAction, QApplication, QHBoxLayout, QSizePolicy
)
from PyQt5.QtGui import QTextDocument, QDesktopServices, QPainter, QFont
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtCore import Qt, QUrl, QTimer, QEvent, QPoint, QSize, QSizeF

import ui.riwayat_peminjaman_BMN as _ui_form
from model.connectiondb import get_db_connection

_ui_names = [n for n in dir(_ui_form) if n.startswith("Ui_")]
_ui_name = _ui_names[0] if _ui_names else "Ui_MainWindow"
_UiClass = getattr(_ui_form, _ui_name)
_BaseClass = QMainWindow if _ui_name == "Ui_MainWindow" else QWidget

TINGGI_BARIS_NORMAL = 28
TINGGI_BARIS_MAKS = 48

NAMA_BULAN = (
    "Semua Bulan", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
)

TABLE_STYLE = """
    QTableWidget {
        background-color: #FFFFFF; alternate-background-color: #F4F7F6;
        color: #1E293B; border: 2px solid #C8DFDB; border-radius: 8px;
        gridline-color: #DCE5E3; selection-background-color: #DCEAF5;
        selection-color: #1E293B; font-size: 10pt;
    }
    QTableWidget::item {
        color: #1E293B; padding: 3px 6px;
        border-bottom: 1px solid #E5ECEA; border-right: 1px solid #E5ECEA;
    }
    QTableWidget::item:alternate { background-color: #F4F7F6; color: #1E293B; }
    QTableWidget::item:selected { background-color: #DCEAF5; color: #1E293B; }
    QHeaderView, QHeaderView::section { background-color: #2B9E90; }
    QHeaderView::section {
        color: #FFFFFF; font-weight: bold; font-size: 10pt;
        padding: 5px 6px; border: none; border-right: 1px solid #24877B;
    }
"""

COMBO_STYLE = """
    QComboBox {
        color: #FFFFFF;
        background-color: #263B78;
        border: 1px solid #4964A8;
        border-radius: 4px;
        min-height: 27px;
        padding: 2px 24px 2px 8px;
    }
    QComboBox::drop-down {
        subcontrol-origin: padding;
        subcontrol-position: top right;
        width: 22px;
        border-left: 1px solid #4964A8;
    }
    QComboBox QAbstractItemView {
        background-color: #1B2A59;
        color: #FFFFFF;
        selection-background-color: #2B9E90;
        selection-color: #FFFFFF;
        outline: 0;
    }
"""


class BmnRiwayatPeminjamanController(_BaseClass):
    def __init__(self, user=None):
        super().__init__()
        self.ui = _UiClass()
        self.ui.setupUi(self)

        self.user = user or {}
        self.win = None
        self.login_win = None
        self._sedang_mengatur = False
        self._data_terakhir = []

        self.setWindowTitle("Riwayat Peminjaman - BMN")

        self.tabel = getattr(self.ui, "tableWidget", None)
        if not isinstance(self.tabel, QTableWidget):
            self.tabel = next(iter(self.findChildren(QTableWidget)), None)

        # UI yang dikirim memakai comboBox (Bulan), comboBox_2 (Ruang),
        # dan spinBox (Tahun). Gunakan nama ini secara langsung.
        self.cmb_bulan = getattr(self.ui, "comboBox", None)
        self.cmb_ruang = getattr(self.ui, "comboBox_2", None)
        self.spin_tahun = getattr(self.ui, "spinBox", None)

        if not isinstance(self.cmb_bulan, QComboBox):
            self.cmb_bulan = next(iter(self.findChildren(QComboBox)), None)
        if not isinstance(self.cmb_ruang, QComboBox):
            combos = self.findChildren(QComboBox)
            self.cmb_ruang = combos[1] if len(combos) > 1 else None
        if not isinstance(self.spin_tahun, QSpinBox):
            self.spin_tahun = next(iter(self.findChildren(QSpinBox)), None)

        self._sidebar_buttons = sorted(
            [
                b for b in self.findChildren(QPushButton)
                if b.x() <= 80 and any(
                    k in b.text().lower()
                    for k in ("dashboard", "kelola ruang", "verifikasi", "riwayat", "logout", "keluar")
                )
            ],
            key=lambda b: b.y(),
        )

        self._lbl_bmn = next(
            (getattr(self.ui, n) for n in ("lblBmn", "lblBMN", "lblUser", "lblNamaUser", "lblRole")
             if isinstance(getattr(self.ui, n, None), QLabel)), None
        )
        self.btn_tampilkan = getattr(self.ui, "pushButton_6", None)
        if not isinstance(self.btn_tampilkan, QPushButton):
            self.btn_tampilkan = next(
                (b for b in self.findChildren(QPushButton) if "tampil" in b.text().lower()), None
            )
        self.btn_cetak = getattr(self.ui, "pushButton_7", None)
        if not isinstance(self.btn_cetak, QPushButton):
            self.btn_cetak = next(
                (b for b in self.findChildren(QPushButton) if "cetak" in b.text().lower()), None
            )

        self._geo_tbl_awal = self.tabel.geometry() if self.tabel else None
        self._geo_cetak_awal = self.btn_cetak.geometry() if self.btn_cetak else None
        self._geo_tampil_awal = self.btn_tampilkan.geometry() if self.btn_tampilkan else None

        # Label filter dikenali dari teks, bukan urutan widget.
        self._filter_labels = {}
        for key, object_name in (("bulan", "label_3"), ("tahun", "label_4"), ("ruang", "label_5")):
            lbl = getattr(self.ui, object_name, None)
            if isinstance(lbl, QLabel):
                self._filter_labels[key] = lbl
        for lbl in self.findChildren(QLabel):
            teks = lbl.text().strip().lower().replace(":", "")
            if teks in ("bulan", "tahun", "ruang") and teks not in self._filter_labels:
                self._filter_labels[teks] = lbl
        self._geo_filter_labels = {
            key: lbl.geometry() for key, lbl in self._filter_labels.items()
        }

        # Ambil kontrol berdasarkan objectName persis dari file Qt Designer.
        # Fallback teks tetap disediakan agar kompatibel jika nama UI berubah.
        central = self.centralWidget() or self
        self._filter_container = QWidget(central)
        self._filter_container.setObjectName("filterRiwayatContainer")
        self._filter_container.setStyleSheet("background: transparent; border: none;")
        self._filter_layout = QHBoxLayout(self._filter_container)
        self._filter_layout.setContentsMargins(0, 0, 0, 0)
        self._filter_layout.setSpacing(10)

        # Susunan dibuat dengan layout, bukan menggeser setiap widget memakai
        # koordinat manual. Ini mencegah label dan input saling menimpa.
        urutan_filter = (
            (self._filter_labels.get("bulan"), self.cmb_bulan, 48, 135),
            (self._filter_labels.get("tahun"), self.spin_tahun, 48, 90),
            (self._filter_labels.get("ruang"), self.cmb_ruang, 48, None),
        )
        for label_filter, kontrol, lebar_label, lebar_kontrol in urutan_filter:
            if label_filter is not None and kontrol is not None:
                label_filter.setParent(self._filter_container)
                label_filter.setMinimumWidth(lebar_label)
                label_filter.setMaximumWidth(lebar_label)
                label_filter.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                kontrol.setParent(self._filter_container)
                kontrol.setMinimumHeight(30)
                kontrol.setSizePolicy(
                    QSizePolicy.Expanding if lebar_kontrol is None else QSizePolicy.Fixed,
                    QSizePolicy.Fixed
                )
                if lebar_kontrol is not None:
                    kontrol.setFixedWidth(lebar_kontrol)
                self._filter_layout.addWidget(label_filter)
                self._filter_layout.addWidget(kontrol, 1 if lebar_kontrol is None else 0)

        if self.btn_tampilkan is not None:
            self.btn_tampilkan.setParent(self._filter_container)
            self.btn_tampilkan.setMinimumSize(100, 30)
            self.btn_tampilkan.setMaximumHeight(30)
            self._filter_layout.addSpacing(4)
            self._filter_layout.addWidget(self.btn_tampilkan)

        self._filter_container.setMinimumHeight(34)
        self._filter_container.show()
        self._geo_bulan_awal = self.cmb_bulan.geometry() if self.cmb_bulan else None
        self._geo_tahun_awal = self.spin_tahun.geometry() if self.spin_tahun else None
        self._geo_ruang_awal = self.cmb_ruang.geometry() if self.cmb_ruang else None

        # Rekam seluruh widget di area konten (di atas tabel & di kanan sidebar)
        x_batas_konten = (self._geo_tbl_awal.x() - 15) if self._geo_tbl_awal else 180
        y_batas_tbl = self._geo_tbl_awal.y() if self._geo_tbl_awal else 135
        central = self.centralWidget() or self
        self._header_konten_widgets = []
        for w in central.findChildren(QWidget):
            if w is self.tabel or w is self.btn_tampilkan or w is self._lbl_bmn:
                continue
            if w in self._sidebar_buttons:
                continue
            if w.parentWidget() is not central:
                continue
            geo = w.geometry()
            if geo.x() >= x_batas_konten and 45 <= geo.y() < y_batas_tbl and geo.height() <= 45:
                self._header_konten_widgets.append((w, geo))

        self.font_awal = {b.objectName(): QFont(b.font()) for b in self._sidebar_buttons}
        self.icon_awal = {b.objectName(): b.iconSize() for b in self._sidebar_buttons}

        if self._lbl_bmn:
            nama_bmn = self.user.get("nama") or self.user.get("username") or "BMN"
            self._lbl_bmn.setText(f"BMN: {nama_bmn}")
            self._geo_lbl_bmn_awal = self._lbl_bmn.geometry()
        else:
            self._geo_lbl_bmn_awal = None

        for cmb in (self.cmb_bulan, self.cmb_ruang):
            if cmb:
                cmb.setStyleSheet((cmb.styleSheet() or "") + "\n" + COMBO_STYLE)
                cmb.setEnabled(True)
                cmb.setFocusPolicy(Qt.StrongFocus)
                cmb.setAttribute(Qt.WA_TransparentForMouseEvents, False)

        self._setup_filters()
        self.setup_table()
        self.connect_signals()
        self.load_data()

        for delay in (0, 80, 180):
            QTimer.singleShot(delay, self._terapkan_layout_konsisten)

    def _setup_filters(self):
        if self.cmb_bulan:
            self.cmb_bulan.blockSignals(True)
            self.cmb_bulan.clear()
            for idx, nama in enumerate(NAMA_BULAN):
                self.cmb_bulan.addItem(nama, idx if idx > 0 else None)
            self.cmb_bulan.setCurrentIndex(0)
            self.cmb_bulan.blockSignals(False)

        if self.spin_tahun:
            self.spin_tahun.setEnabled(True)
            self.spin_tahun.setVisible(True)
            self.spin_tahun.blockSignals(True)
            self.spin_tahun.setRange(2020, 2100)
            self.spin_tahun.setValue(datetime.now().year)
            self.spin_tahun.blockSignals(False)

        if self.cmb_ruang:
            self.cmb_ruang.blockSignals(True)
            self.cmb_ruang.clear()
            self.cmb_ruang.addItem("Semua Ruang", None)
            conn = cursor = None
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT id_ruang, kode_ruang, nama_ruang FROM ruang ORDER BY kode_ruang ASC")
                for id_r, kode, nama in cursor.fetchall() or []:
                    self.cmb_ruang.addItem(f"{kode} - {nama}", id_r)
            except Exception:
                traceback.print_exc()
            finally:
                if cursor:
                    cursor.close()
                if conn:
                    conn.close()
            self.cmb_ruang.blockSignals(False)

    def setup_table(self):
        if not self.tabel:
            return

        self.tabel.setColumnCount(7)
        self.tabel.setHorizontalHeaderLabels([
            "ID", "Organisasi", "Kegiatan", "Ruang", "Waktu Pinjam", "Status", "Verifikator"
        ])

        vh = self.tabel.verticalHeader()
        vh.setVisible(False)
        vh.setSectionResizeMode(QHeaderView.Fixed)
        vh.setDefaultSectionSize(TINGGI_BARIS_NORMAL)

        hh = self.tabel.horizontalHeader()
        hh.setStretchLastSection(False)
        hh.setFixedHeight(34)
        hh.setDefaultAlignment(Qt.AlignCenter)
        for col in range(7):
            hh.setSectionResizeMode(col, QHeaderView.Fixed)

        self.tabel.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabel.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabel.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabel.setWordWrap(True)
        self.tabel.setAlternatingRowColors(True)
        self.tabel.setShowGrid(True)
        self.tabel.setSortingEnabled(False)
        self.tabel.setStyleSheet(TABLE_STYLE)
        self.tabel.doubleClicked.connect(self.buka_detail_pengajuan)

        self._atur_kolom_normal()

    def _atur_kolom_normal(self):
        if not self.tabel:
            return
        self.tabel.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        for col, w in enumerate((55, 145, 185, 150, 195, 100, 120)):
            self.tabel.setColumnWidth(col, w)

    def _atur_kolom_maximize(self):
        if not self.tabel or not self.isMaximized():
            return

        self.tabel.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        w_area = self.tabel.viewport().width() or max(0, self.tabel.width() - 4)
        if w_area <= 0:
            return

        proporsi = (0.06, 0.16, 0.23, 0.16, 0.19, 0.09, 0.11)
        minimum = (55, 130, 175, 135, 175, 90, 105)
        lebar_kolom = [max(minimum[i], int(w_area * proporsi[i])) for i in range(7)]

        selisih = w_area - sum(lebar_kolom)
        if selisih < 0:
            kelebihan = abs(selisih)
            for col in (2, 4, 1, 3, 6, 5, 0):
                potong = min(kelebihan, max(0, lebar_kolom[col] - minimum[col]))
                lebar_kolom[col] -= potong
                kelebihan -= potong
                if kelebihan <= 0:
                    break
        elif selisih > 0:
            lebar_kolom[2] += selisih

        for col, w in enumerate(lebar_kolom):
            self.tabel.setColumnWidth(col, max(1, w))

    def _rapikan_lbl_bmn(self, maximized):
        lbl = self._lbl_bmn
        if not lbl or not self._geo_lbl_bmn_awal:
            return
        if not maximized:
            lbl.setGeometry(self._geo_lbl_bmn_awal)
            return lbl.raise_()

        parent_lbl = lbl.parentWidget()
        central = self.centralWidget() or self
        if parent_lbl and central:
            w_lbl = max(lbl.width(), lbl.sizeHint().width(), 150)
            h_lbl = max(self._geo_lbl_bmn_awal.height(), lbl.height(), 24)
            pos = central.mapTo(parent_lbl, QPoint(max(16, central.width() - w_lbl - 24), max(8, self._geo_lbl_bmn_awal.y())))
            lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            lbl.setGeometry(pos.x(), pos.y(), w_lbl, h_lbl)
            lbl.raise_()

    def _rapikan_sidebar(self, is_max):
        if not self._sidebar_buttons:
            return 185
        w_side, h_btn, gap, font_pt, icon_sz = (200, 42, 14, 11.0, 18) if is_max else (165, 36, 12, 10.0, 16)
        y_side = self._sidebar_buttons[0].y()
        for idx, btn in enumerate(self._sidebar_buttons):
            btn.setGeometry(20, y_side + idx * (h_btn + gap), w_side, h_btn)
            btn.setIconSize(QSize(icon_sz, icon_sz))
            font = QFont(self.font_awal.get(btn.objectName(), btn.font()))
            font.setPointSizeF(font_pt)
            btn.setFont(font)
            btn.setEnabled(True)
            btn.show()
            btn.raise_()
        return 20 + w_side

    def _posisikan_widget(self, widget, central, x, y, width, height):
        """Posisikan widget dengan konversi koordinat yang benar antar-parent."""
        if widget is None:
            return

        parent = widget.parentWidget()
        titik_global = central.mapToGlobal(QPoint(int(x), int(y)))

        if parent is not None:
            titik_parent = parent.mapFromGlobal(titik_global)
            widget.setGeometry(
                titik_parent.x(), titik_parent.y(),
                max(1, int(width)), max(1, int(height))
            )
        else:
            widget.setGeometry(
                int(x), int(y), max(1, int(width)), max(1, int(height))
            )

    def _geometri_di_central(self, widget, central):
        if widget is None:
            return None
        parent = widget.parentWidget()
        if parent is not None and parent is not central:
            pos = parent.mapTo(central, widget.pos())
            return (pos.x(), pos.y(), widget.width(), widget.height())
        g = widget.geometry()
        return (g.x(), g.y(), g.width(), g.height())

    def _rapikan_header_dan_filter(self, x_konten, kanan_konten):
        central = self.centralWidget() or self
        x_tbl_awal = self._geo_tbl_awal.x() if self._geo_tbl_awal else 200
        dx = x_konten - x_tbl_awal

        # Geser judul/keterangan lain mengikuti lebar sidebar.
        for w, geo_awal in self._header_konten_widgets:
            if w is self.btn_tampilkan or w is self._filter_container:
                continue
            lebar = (
                max(geo_awal.width(), w.sizeHint().width() + 6)
                if isinstance(w, QLabel) else geo_awal.width()
            )
            self._posisikan_widget(
                w, central, geo_awal.x() + dx, geo_awal.y(),
                lebar, geo_awal.height()
            )
            w.raise_()

        # Seluruh filter berada dalam satu QHBoxLayout sehingga jarak,
        # tinggi, dan urutannya konsisten pada ukuran normal maupun maximize.
        y_tabel = self._geo_tbl_awal.y() if self._geo_tbl_awal else 170
        y_filter = max(112, y_tabel - 44)
        tinggi_filter = 36
        lebar_area = max(400, kanan_konten - x_konten - 16)
        self._filter_container.setGeometry(
            int(x_konten + 8), int(y_filter), int(lebar_area), tinggi_filter
        )
        self._filter_container.show()
        self._filter_container.raise_()

        for kontrol in (self.cmb_bulan, self.cmb_ruang, self.spin_tahun):
            if kontrol is not None:
                kontrol.setEnabled(True)
                kontrol.setAttribute(Qt.WA_TransparentForMouseEvents, False)
                kontrol.show()

        # Pastikan dropdown Bulan dan Ruang berada di lapisan paling atas
        # setelah container filter diposisikan.
        for cmb in (self.cmb_bulan, self.cmb_ruang):
            if cmb is not None:
                cmb.raise_()
        if self.btn_tampilkan is not None:
            self.btn_tampilkan.setEnabled(True)
            self.btn_tampilkan.show()

    def _terapkan_layout_konsisten(self):
        if not self.tabel or self._sedang_mengatur:
            return
        self._sedang_mengatur = True
        try:
            QApplication.processEvents()
            central = self.centralWidget() or self
            cw, ch = central.width(), central.height()
            if cw <= 0 or ch <= 0:
                return

            is_max = self.isMaximized()
            kanan_sidebar = self._rapikan_sidebar(is_max)
            self._rapikan_lbl_bmn(is_max)

            x_konten = kanan_sidebar + 24
            w_konten = max(450, cw - x_konten - 24)
            kanan_konten = x_konten + w_konten

            self._rapikan_header_dan_filter(x_konten, kanan_konten)

            y_tbl = self._geo_tbl_awal.y() if self._geo_tbl_awal else 130
            h_cetak = (self._geo_cetak_awal.height() + 24) if self._geo_cetak_awal else 56
            h_tbl = max(200, ch - y_tbl - h_cetak - 12)

            self.tabel.setGeometry(x_konten, y_tbl, w_konten, h_tbl)
            self.tabel.show()
            self.tabel.raise_()

            if self.btn_cetak and self._geo_cetak_awal:
                w_ctk = self._geo_cetak_awal.width()
                x_ctk = x_konten + max(0, (w_konten - w_ctk) // 2)
                self.btn_cetak.setGeometry(x_ctk, y_tbl + h_tbl + 14, w_ctk, self._geo_cetak_awal.height())
                self.btn_cetak.raise_()

            if is_max:
                self._atur_kolom_maximize()
                QTimer.singleShot(0, self._atur_kolom_maximize)
            else:
                self._atur_kolom_normal()
        finally:
            self._sedang_mengatur = False

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self._sedang_mengatur:
            QTimer.singleShot(0, self._terapkan_layout_konsisten)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange:
            for d in (0, 80):
                QTimer.singleShot(d, self._terapkan_layout_konsisten)

    def _hubungkan_rute_navigasi(self, teks, sinyal):
        teks_bersih = teks.lower().replace("&", "").strip()
        routes = (
            (("dashboard",), self.menu_dashboard),
            (("kelola ruang",), self.menu_kelola_ruang),
            (("verifikasi", "ajuan", "pengajuan"), self.menu_verifikasi),
            (("riwayat",), self.refresh_halaman),
            (("profil",), self.buka_profil),
            (("logout", "keluar"), self.menu_logout),
        )
        for keys, slot in routes:
            if any(k in teks_bersih for k in keys):
                sinyal.connect(slot)
                return

    def connect_signals(self):
        for btn in self._sidebar_buttons:
            self._hubungkan_rute_navigasi(btn.text(), btn.clicked)

        if self.btn_tampilkan:
            self.btn_tampilkan.clicked.connect(self.load_data)
        if self.cmb_bulan:
            self.cmb_bulan.currentIndexChanged.connect(self.load_data)
        if self.cmb_ruang:
            self.cmb_ruang.currentIndexChanged.connect(self.load_data)
        if self.spin_tahun:
            self.spin_tahun.valueChanged.connect(self.load_data)
        if self.btn_cetak:
            self.btn_cetak.clicked.connect(self.cetak_riwayat_pdf)

        actions = list(self.findChildren(QAction))
        if hasattr(self, "menuBar") and self.menuBar():
            actions.extend(self.menuBar().actions())
        for act in dict.fromkeys(actions):
            self._hubungkan_rute_navigasi(act.text(), act.triggered)

    def refresh_halaman(self):
        self._setup_filters()
        self.load_data()

    def load_data(self):
        if not self.tabel:
            return

        bulan = self.cmb_bulan.currentData() if self.cmb_bulan else None
        tahun = self.spin_tahun.value() if self.spin_tahun else None
        id_ruang = self.cmb_ruang.currentData() if self.cmb_ruang else None

        conn = cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            sql = """
                SELECT p.id_pengajuan, COALESCE(u.nama_organisasi, u.nama), p.nama_kegiatan,
                       r.kode_ruang, r.nama_ruang, p.tanggal_mulai, p.tanggal_selesai,
                       p.status_pengajuan, COALESCE(b.nama, '-')
                FROM pengajuan_peminjaman p
                JOIN ruang r ON p.id_ruang = r.id_ruang
                JOIN pengguna u ON p.id_oki = u.id_pengguna
                LEFT JOIN pengguna b ON p.id_bmn = b.id_pengguna
                WHERE p.status_pengajuan IN ('Disetujui', 'Ditolak', 'Selesai')
            """
            params = []
            if bulan:
                sql += " AND MONTH(p.tanggal_mulai) = %s"
                params.append(bulan)
            if tahun:
                sql += " AND YEAR(p.tanggal_mulai) = %s"
                params.append(tahun)
            if id_ruang:
                sql += " AND p.id_ruang = %s"
                params.append(id_ruang)
            sql += " ORDER BY p.id_pengajuan ASC"

            cursor.execute(sql, tuple(params))
            rows = cursor.fetchall() or []
            self._data_terakhir = rows

            self.tabel.setUpdatesEnabled(False)
            self.tabel.setRowCount(len(rows))

            for r_idx, row in enumerate(rows):
                tgl_m = row[5].strftime("%d-%m-%Y %H:%M") if hasattr(row[5], "strftime") else (str(row[5]) if row[5] else "-")
                tgl_s = row[6].strftime("%H:%M") if hasattr(row[6], "strftime") else (str(row[6]) if row[6] else "-")
                vals = [
                    str(row[0]),
                    f"  {row[1] or '-'}",
                    f"  {row[2] or '-'}",
                    f"  {row[3] or '-'} - {row[4] or '-'}",
                    f"{tgl_m} s/d {tgl_s}",
                    str(row[7] or "-"),
                    str(row[8] or "-"),
                ]

                for col, val in enumerate(vals):
                    item = QTableWidgetItem(val)
                    item.setData(Qt.UserRole, row[0])
                    if col in (0, 4, 5, 6):
                        item.setTextAlignment(Qt.AlignCenter)
                    self.tabel.setItem(r_idx, col, item)

            self.tabel.resizeRowsToContents()
            for r in range(self.tabel.rowCount()):
                self.tabel.setRowHeight(r, max(TINGGI_BARIS_NORMAL, min(TINGGI_BARIS_MAKS, self.tabel.rowHeight(r))))

            self.tabel.setUpdatesEnabled(True)
            self.tabel.viewport().update()
            QTimer.singleShot(0, self._atur_kolom_maximize if self.isMaximized() else self._atur_kolom_normal)
        except Exception as e:
            self.tabel.setUpdatesEnabled(True)
            traceback.print_exc()
            QMessageBox.critical(self, "Error Database", f"Gagal memuat riwayat peminjaman:\n{e}")
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def buka_detail_pengajuan(self):
        if not self.tabel or self.tabel.currentRow() < 0:
            return
        item = self.tabel.item(self.tabel.currentRow(), 0)
        if item:
            from controller.dialog_detail_pengajuan import DialogDetailPengajuanController
            DialogDetailPengajuanController(item.data(Qt.UserRole), parent=self).exec_()

    def _buat_printer_pdf(self, save_path):
        printer = QPrinter(QPrinter.ScreenResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setPageSize(QPrinter.A4)
        printer.setOrientation(QPrinter.Landscape)
        printer.setPageMargins(12, 12, 12, 12, QPrinter.Millimeter)
        printer.setOutputFileName(save_path)
        return printer

    def _tulis_pdf(self, doc, save_path):
        printer = self._buat_printer_pdf(save_path)
        doc.setPageSize(QSizeF(printer.pageRect().size()))
        if doc.print_(printer) and os.path.exists(save_path) and os.path.getsize(save_path) > 0:
            return True

        printer_fb = self._buat_printer_pdf(save_path)
        page_rect = printer_fb.pageRect()
        doc.setPageSize(QSizeF(page_rect.size()))
        painter = QPainter()
        if not painter.begin(printer_fb):
            return False
        try:
            h = float(page_rect.height())
            for page_idx in range(max(1, doc.pageCount())):
                if page_idx > 0:
                    printer_fb.newPage()
                painter.save()
                painter.translate(0.0, -page_idx * h)
                doc.drawContents(painter)
                painter.restore()
            return True
        finally:
            painter.end()

    def cetak_riwayat_pdf(self):
        if not self._data_terakhir:
            return QMessageBox.warning(self, "Data Kosong", "Tidak ada data riwayat peminjaman untuk dicetak.")

        downloads_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        if not os.path.isdir(downloads_dir):
            downloads_dir = os.getcwd()

        bulan_str = self.cmb_bulan.currentText() if self.cmb_bulan else "Semua"
        tahun_str = str(self.spin_tahun.value()) if self.spin_tahun else ""
        default_nama = os.path.join(downloads_dir, f"Riwayat_Peminjaman_BMN_{bulan_str}_{tahun_str}.pdf".replace(" ", "_"))

        save_path, _ = QFileDialog.getSaveFileName(self, "Simpan Laporan Riwayat PDF", default_nama, "PDF Files (*.pdf)")
        if not save_path:
            return
        if not save_path.lower().endswith(".pdf"):
            save_path += ".pdf"

        baris_html = "".join(
            f"<tr>"
            f"<td align='center'>{r[0]}</td>"
            f"<td>{r[1] or '-'}</td>"
            f"<td>{r[2] or '-'}</td>"
            f"<td>{r[3] or '-'} - {r[4] or '-'}</td>"
            f"<td align='center'>{r[5].strftime('%d-%m-%Y %H:%M') if hasattr(r[5], 'strftime') else r[5]} s/d {r[6].strftime('%H:%M') if hasattr(r[6], 'strftime') else r[6]}</td>"
            f"<td align='center'><b>{r[7] or '-'}</b></td>"
            f"<td align='center'>{r[8] or '-'}</td>"
            f"</tr>"
            for r in self._data_terakhir
        )

        html = f"""
        <html><body style="font-family: Arial, sans-serif; font-size: 9.5pt; color: #1E293B;">
            <div style="text-align: center; border-bottom: 2px solid #2B9E90; padding-bottom: 8px; margin-bottom: 14px;">
                <div style="font-size: 14pt; font-weight: bold; color: #121358;">POLITEKNIK NEGERI MALANG - PSDKU KEDIRI</div>
                <div style="font-size: 11pt; font-weight: bold; color: #2B9E90;">LAPORAN RIWAYAT PEMINJAMAN RUANG (BMN)</div>
                <div style="font-size: 9pt; color: #475569;">Periode: {bulan_str} {tahun_str} | Ruang: {self.cmb_ruang.currentText() if self.cmb_ruang else 'Semua Ruang'}</div>
            </div>
            <table width="100%" cellpadding="5" cellspacing="0" border="1" style="border-collapse: collapse; border-color: #CBD5E1; font-size: 9pt;">
                <tr style="background-color: #2B9E90; color: #FFFFFF; font-weight: bold;">
                    <th width="5%">ID</th>
                    <th width="16%">Organisasi</th>
                    <th width="23%">Kegiatan</th>
                    <th width="17%">Ruang</th>
                    <th width="19%">Waktu Pinjam</th>
                    <th width="9%">Status</th>
                    <th width="11%">Verifikator</th>
                </tr>
                {baris_html}
            </table>
        </body></html>
        """

        doc = QTextDocument()
        doc.setHtml(html)
        if self._tulis_pdf(doc, save_path) and os.path.exists(save_path) and os.path.getsize(save_path) > 0:
            QMessageBox.information(self, "Berhasil", f"Laporan riwayat berhasil dicetak ke:\n{save_path}")
            QDesktopServices.openUrl(QUrl.fromLocalFile(save_path))
        else:
            QMessageBox.critical(self, "Gagal", "Gagal menyimpan file PDF laporan riwayat.")

    def _pindah_halaman(self, controller_cls):
        try:
            sedang_max = self.isMaximized()
            geo_norm = self.normalGeometry()
            self.win = controller_cls(self.user)

            if sedang_max:
                self.win.showMaximized()
                for delay in (0, 80, 180):
                    for m in ("_atur_responsif_max", "_terapkan_layout_konsisten", "_perbarui_layout_tabel"):
                        if hasattr(self.win, m):
                            QTimer.singleShot(delay, getattr(self.win, m))
                            break
            else:
                if geo_norm.isValid() and not geo_norm.isEmpty():
                    self.win.setGeometry(geo_norm)
                self.win.show()

            self.win.raise_()
            self.win.activateWindow()
            self.close()
        except Exception as e:
            traceback.print_exc()
            QMessageBox.critical(self, "Error Navigasi", f"Gagal membuka halaman:\n{e}")

    def menu_dashboard(self):
        from controller.dashboard_bmn import DashboardBMNController
        self._pindah_halaman(DashboardBMNController)

    def menu_kelola_ruang(self):
        from controller.bmn_kelola_ruang import BmnKelolaRuangController
        self._pindah_halaman(BmnKelolaRuangController)

    def menu_verifikasi(self):
        from controller.bmn_kelola_pengajuan import BmnKelolaPengajuanController
        self._pindah_halaman(BmnKelolaPengajuanController)

    def buka_profil(self):
        from controller.bmn_lihat_profil import BmnLihatProfilController
        self._pindah_halaman(BmnLihatProfilController)

    def menu_logout(self):
        if QMessageBox.question(self, "Konfirmasi Logout", "Apakah Anda yakin ingin keluar dari sistem?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            from controller.login import LoginController
            self.login_win = LoginController()
            self.login_win.show()
            self.close()


RiwayatPeminjamanBMNController = BmnRiwayatPeminjamanController