from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QFrame, QMessageBox, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView,
    QComboBox, QDateEdit, QPushButton, QLabel, QAction, QApplication
)
from PyQt5.QtCore import Qt, QDate, QTimer, QEvent, QPoint

from model.connectiondb import get_db_connection
import ui.jadwal_kampus as _ui_form

_ui_name = next(n for n in dir(_ui_form) if n.startswith("Ui_"))
_UiClass = getattr(_ui_form, _ui_name)
_BaseClass = QMainWindow if _ui_name == "Ui_MainWindow" else QWidget

TABLE_STYLE = """
    QTableWidget {
        background-color: #FFFFFF; alternate-background-color: #F4F7FA;
        color: #111827; gridline-color: #D8E1EB; border: 2px solid #2F578A;
        border-radius: 6px; selection-background-color: #CBE7E3; selection-color: #111827;
    }
    QTableWidget::item { color: #111827; padding: 4px; }
    QHeaderView::section {
        background-color: #36ADA3; color: #FFFFFF;
        font-weight: bold; padding: 4px; border: none;
    }
"""


class OKIJadwalDisetujuiController(_BaseClass):
    def __init__(self, user_data):
        super().__init__()
        self.ui = _UiClass()
        self.ui.setupUi(self)

        self.user = user_data or {}
        self.win = None
        self._sedang_mengatur = False
        self.pakai_filter_tanggal = False

        self._geo_tbl_normal = None
        self._margin_tbl = None
        self._geo_parent_tbl_awal = None

        nama_oki = self.user.get("nama_organisasi") or self.user.get("nama", "OKI")
        lbl_oki = getattr(self.ui, "lblOki", None)
        self._geo_lbl_oki_awal = lbl_oki.geometry() if isinstance(lbl_oki, QLabel) else None
        if isinstance(lbl_oki, QLabel):
            lbl_oki.setText(f"OKI: {nama_oki}")

        self._geo_garis_header = self.ui.garisHeader.geometry() if getattr(self.ui, "garisHeader", None) else None
        self._geo_garis_filter = self.ui.garisFilter.geometry() if getattr(self.ui, "garisFilter", None) else None

        self.cmb_ruang = next(iter(self.findChildren(QComboBox)), None)
        if self.cmb_ruang:
            self._load_filter_ruang()

        self.dt_filter = next(iter(self.findChildren(QDateEdit)), None)
        if self.dt_filter:
            self.dt_filter.setDate(QDate.currentDate())
            self.dt_filter.dateChanged.connect(self._aktifkan_filter_tanggal)

        for btn in self.findChildren(QPushButton):
            if "cari" in btn.text().lower():
                btn.clicked.connect(self.cari_jadwal)
                break

        self.tabel = next(iter(self.findChildren(QTableWidget)), None)
        if self.tabel:
            self.tabel.setStyleSheet(TABLE_STYLE)
            self.tabel.setColumnCount(6)
            self.tabel.setHorizontalHeaderLabels(["Tanggal", "Waktu", "Ruang", "Organisasi (OKI)", "Nama Kegiatan", "Status"])

            header = self.tabel.horizontalHeader()
            header.setSectionResizeMode(QHeaderView.Fixed)
            header.setStretchLastSection(False)

            self.tabel.verticalHeader().setVisible(False)
            self.tabel.setWordWrap(True)
            self.tabel.setAlternatingRowColors(False)
            self.tabel.setSortingEnabled(False)
            self.tabel.setSelectionBehavior(QAbstractItemView.SelectRows)
            self.tabel.setSelectionMode(QAbstractItemView.SingleSelection)
            self.tabel.setEditTriggers(QAbstractItemView.NoEditTriggers)
            self.tabel.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)

            self._geo_tbl_normal = self.tabel.geometry()
            parent_w = self.tabel.parentWidget()
            self._geo_parent_tbl_awal = parent_w.geometry() if parent_w else None
            if parent_w:
                self._margin_tbl = (self.tabel.x(), self.tabel.y(), 16, 16)

            self._atur_lebar_kolom_normal()

        self._sembunyikan_garis_sidebar()

        nav_map = [
            ("btnDashboard", self.buka_dashboard),
            ("btnDaftarRuang", self.buka_daftar_ruang),
            ("btnAjukanPinjam", self.buka_ajukan_pinjam),
            ("btnRiwayat", self.buka_riwayat),
            ("btnJadwal", self.reset_dan_muat_semua),
            ("btnLogout", self.logout),
        ]
        for nama, slot in nav_map:
            btn = getattr(self.ui, nama, None)
            if isinstance(btn, QPushButton):
                btn.clicked.connect(slot)

        self._setup_menubar()
        self.load_data()

        for delay in (0, 80, 180):
            QTimer.singleShot(delay, self._perbarui_layout_tabel)

    def _sembunyikan_garis_sidebar(self):
        batas_x = self._geo_tbl_normal.x() if self._geo_tbl_normal else 500
        kandidat_nama = ("garisSidebar", "garis_sidebar", "lineSidebar", "line_sidebar", "frameSidebar", "garisNav", "line", "line_2", "line_3")
        for nama in kandidat_nama:
            obj = getattr(self.ui, nama, None)
            if isinstance(obj, QWidget) and obj is not self.tabel:
                geo = obj.geometry()
                if 0 < geo.width() <= 16 and geo.height() >= 30 and geo.x() < batas_x:
                    obj.hide()

        for child in self.findChildren(QWidget):
            if child is self.tabel or (not isinstance(child, QFrame) and "line" not in child.objectName().lower()):
                continue
            geo = child.geometry()
            is_vline = (isinstance(child, QFrame) and child.frameShape() == QFrame.VLine) or (0 < geo.width() <= 16 and geo.height() >= 30 and geo.height() > geo.width() * 3)
            if is_vline and geo.x() < batas_x:
                child.hide()

    def _rapikan_garis(self, maximized):
        kanan_tbl = (self.tabel.x() + self.tabel.width()) if self.tabel else None
        for garis, geo_awal in ((getattr(self.ui, "garisHeader", None), self._geo_garis_header), (getattr(self.ui, "garisFilter", None), self._geo_garis_filter)):
            if not garis or not geo_awal:
                continue
            if not maximized:
                garis.setGeometry(geo_awal)
            elif kanan_tbl and kanan_tbl > geo_awal.x():
                garis.setGeometry(geo_awal.x(), geo_awal.y(), max(geo_awal.width(), kanan_tbl - geo_awal.x()), geo_awal.height())
            garis.raise_()

    def _rapikan_lbl_oki(self, maximized):
        lbl = getattr(self.ui, "lblOki", None)
        if not isinstance(lbl, QLabel) or not self._geo_lbl_oki_awal:
            return
        if not maximized:
            lbl.setGeometry(self._geo_lbl_oki_awal)
            return lbl.raise_()

        parent_lbl = lbl.parentWidget()
        central = self.centralWidget() if isinstance(self, QMainWindow) else self
        if parent_lbl and central:
            w_lbl = max(lbl.width(), lbl.sizeHint().width(), 150)
            h_lbl = max(self._geo_lbl_oki_awal.height(), lbl.height(), 24)
            pos = central.mapTo(parent_lbl, QPoint(max(16, central.width() - w_lbl - 24), max(8, self._geo_lbl_oki_awal.y())))
            lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            lbl.setGeometry(pos.x(), pos.y(), w_lbl, h_lbl)
            lbl.raise_()

    def _atur_lebar_kolom_normal(self):
        if not self.tabel:
            return
        header = self.tabel.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Fixed)
        header.setStretchLastSection(False)
        for col, w in enumerate((115, 155, 190, 220, 270, 120)):
            self.tabel.setColumnWidth(col, w)

    def _atur_lebar_kolom_maximize(self):
        if not self.tabel or not self.isMaximized():
            return
        header = self.tabel.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Fixed)
        header.setStretchLastSection(False)
        self.tabel.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        parent_w = self.tabel.parentWidget()
        if parent_w and parent_w.layout() is None and self._margin_tbl:
            kiri, atas, kanan, _ = self._margin_tbl
            w_maks = max(300, parent_w.contentsRect().width() - kiri - kanan)
            if self.tabel.width() > w_maks:
                self.tabel.setGeometry(kiri, atas, w_maks, self.tabel.height())

        w_area = self.tabel.viewport().width() or max(0, self.tabel.width() - 2)
        if w_area <= 0:
            return

        proporsi = (0.11, 0.14, 0.19, 0.20, 0.24, 0.12)
        lebar = [max(80, int(w_area * p)) for p in proporsi]
        selisih = w_area - sum(lebar)

        if selisih < 0:
            kelebihan = abs(selisih)
            batas_min = (90, 110, 130, 140, 140, 85)
            for col in (4, 3, 2, 1, 0, 5):
                potong = min(kelebihan, max(0, lebar[col] - batas_min[col]))
                lebar[col] -= potong
                kelebihan -= potong
                if kelebihan <= 0:
                    break
            while kelebihan > 0:
                col_max = max(range(len(lebar)), key=lambda c: lebar[c])
                if lebar[col_max] <= 40:
                    break
                potong = min(kelebihan, lebar[col_max] - 40)
                lebar[col_max] -= potong
                kelebihan -= potong
        elif selisih > 0:
            lebar[4] += selisih

        for col, w in enumerate(lebar):
            self.tabel.setColumnWidth(col, max(1, w))

    def _perbarui_layout_tabel(self):
        if not self.tabel or self._sedang_mengatur:
            return
        self._sedang_mengatur = True
        try:
            parent_w = self.tabel.parentWidget()
            central = self.centralWidget() if isinstance(self, QMainWindow) else None

            if self.isMaximized():
                QApplication.processEvents()
                if central and central.layout() is None:
                    avail = self.screen().availableGeometry() if self.screen() else None
                    tw, th = max(self.width(), avail.width() if avail else 0), max(self.height(), avail.height() if avail else 0)
                    if tw > central.width() and th > central.height():
                        central.resize(tw, th)

                if parent_w and parent_w.layout() is None and central and parent_w is not central and self._geo_parent_tbl_awal:
                    cw, ch = central.width(), central.height()
                    px, py = self._geo_parent_tbl_awal.x(), self._geo_parent_tbl_awal.y()
                    if cw > px and ch > py:
                        parent_w.setGeometry(px, py, max(450, cw - px), max(300, ch - py))

                self._rapikan_lbl_oki(True)
                if parent_w and parent_w.layout() is None and self._margin_tbl:
                    kiri, atas, kanan, bawah = self._margin_tbl
                    area = parent_w.contentsRect()
                    self.tabel.setGeometry(kiri, atas, max(300, area.width() - kiri - kanan), max(200, area.height() - atas - bawah))

                self._rapikan_garis(True)
                self._sembunyikan_garis_sidebar()
                self.tabel.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
                self._atur_lebar_kolom_maximize()
                QTimer.singleShot(0, self._atur_lebar_kolom_maximize)
            else:
                if parent_w and parent_w.layout() is None and central and parent_w is not central and self._geo_parent_tbl_awal:
                    parent_w.setGeometry(self._geo_parent_tbl_awal)

                self._rapikan_lbl_oki(False)
                if parent_w and parent_w.layout() is None and self._geo_tbl_normal:
                    self.tabel.setGeometry(self._geo_tbl_normal)

                self._rapikan_garis(False)
                self._sembunyikan_garis_sidebar()
                self.tabel.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
                self._atur_lebar_kolom_normal()
        finally:
            self._sedang_mengatur = False

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self._sedang_mengatur:
            QTimer.singleShot(0, self._perbarui_layout_tabel)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange:
            for d in (0, 80):
                QTimer.singleShot(d, self._perbarui_layout_tabel)

    def _setup_menubar(self):
        routes = [
            (("dashboard",), self.buka_dashboard),
            (("daftar ruang",), self.buka_daftar_ruang),
            (("ajukan",), self.buka_ajukan_pinjam),
            (("riwayat",), self.buka_riwayat),
            (("jadwal",), self.reset_dan_muat_semua),
            (("profil",), self.buka_profil),
            (("logout", "keluar"), self.logout),
        ]
        for act in self.findChildren(QAction):
            teks = act.text().lower().replace("&", "").strip()
            for keys, slot in routes:
                if any(k in teks for k in keys):
                    act.triggered.connect(slot)
                    break

    def _load_filter_ruang(self):
        self.cmb_ruang.clear()
        self.cmb_ruang.addItem("Semua Ruang", None)
        conn = cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id_ruang, kode_ruang, nama_ruang FROM ruang ORDER BY kode_ruang ASC")
            for id_r, kode, nama in cursor.fetchall() or []:
                self.cmb_ruang.addItem(f"{kode} - {nama}", id_r)
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def _aktifkan_filter_tanggal(self):
        self.pakai_filter_tanggal = True

    def cari_jadwal(self):
        self.pakai_filter_tanggal = True
        self.load_data()

    def reset_dan_muat_semua(self):
        self.pakai_filter_tanggal = False
        if self.cmb_ruang:
            self.cmb_ruang.setCurrentIndex(0)
        self.load_data()

    def load_data(self):
        id_ruang = self.cmb_ruang.currentData() if self.cmb_ruang else None
        tgl_pilih = self.dt_filter.date().toPyDate() if (self.dt_filter and self.pakai_filter_tanggal) else None

        conn = cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            sql = """
                SELECT p.tanggal_mulai, p.tanggal_selesai, r.kode_ruang, r.nama_ruang,
                       COALESCE(u.nama_organisasi, u.nama), p.nama_kegiatan, p.status_pengajuan
                FROM pengajuan_peminjaman p
                JOIN ruang r ON p.id_ruang = r.id_ruang
                JOIN pengguna u ON p.id_oki = u.id_pengguna
                WHERE p.status_pengajuan IN ('Disetujui', 'Selesai')
            """
            params = []
            if id_ruang:
                sql += " AND p.id_ruang = %s"
                params.append(id_ruang)
            if tgl_pilih:
                sql += " AND DATE(p.tanggal_mulai) = %s"
                params.append(tgl_pilih)
            sql += " ORDER BY p.tanggal_mulai ASC"

            cursor.execute(sql, tuple(params))
            rows = cursor.fetchall() or []
        except Exception as e:
            return QMessageBox.critical(self, "Gagal Memuat Jadwal", f"Data jadwal gagal dimuat.\n\n{e}")
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

        if not self.tabel:
            return

        self.tabel.setUpdatesEnabled(False)
        try:
            self.tabel.setRowCount(len(rows))
            for idx, row in enumerate(rows):
                tgl_str = row[0].strftime("%d-%m-%Y") if (row[0] and row[1]) else "-"
                jam_str = f"{row[0].strftime('%H:%M')} - {row[1].strftime('%H:%M')}" if (row[0] and row[1]) else "-"
                vals = [tgl_str, jam_str, f"{row[2] or '-'} - {row[3] or '-'}", str(row[4] or "-"), str(row[5] or "-"), str(row[6] or "-")]

                for col, val in enumerate(vals):
                    item = QTableWidgetItem(val)
                    if col in (0, 1, 5):
                        item.setTextAlignment(Qt.AlignCenter)
                    self.tabel.setItem(idx, col, item)
            self.tabel.resizeRowsToContents()
        finally:
            self.tabel.setUpdatesEnabled(True)
            self.tabel.viewport().update()

        QTimer.singleShot(0, self._perbarui_layout_tabel)

    def _pindah_halaman(self, controller_cls):
        sedang_max = self.isMaximized()
        geo_norm = self.normalGeometry()
        self.win = controller_cls(self.user)

        if sedang_max:
            self.win.showMaximized()
            for delay in (0, 80, 180):
                for m in ("_perbarui_layout_tabel", "_atur_responsif_max"):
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

    def buka_dashboard(self):
        from controller.dashboard_oki import DashboardOKIController
        self._pindah_halaman(DashboardOKIController)

    def buka_daftar_ruang(self):
        from controller.oki_lihat_ruang import OkiLihatRuangController
        self._pindah_halaman(OkiLihatRuangController)

    def buka_ajukan_pinjam(self):
        from controller.oki_ajukan_peminjaman import OkiAjukanPeminjamanController
        self._pindah_halaman(OkiAjukanPeminjamanController)

    def buka_riwayat(self):
        from controller.oki_riwayat_pengajuan import OkiRiwayatPengajuanController
        self._pindah_halaman(OkiRiwayatPengajuanController)

    def buka_profil(self):
        from controller.oki_lihat_profil import OkiLihatProfilController
        self._pindah_halaman(OkiLihatProfilController)

    def logout(self):
        if QMessageBox.question(self, "Konfirmasi Logout", "Apakah Anda yakin ingin keluar dari sistem?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            from controller.login import LoginController
            self.win = LoginController()
            self.win.show()
            self.close()


OkiJadwalDisetujuiController = OKIJadwalDisetujuiController
OkiJadwalController = OKIJadwalDisetujuiController