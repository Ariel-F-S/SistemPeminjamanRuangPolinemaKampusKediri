import inspect
import traceback

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QFrame, QMessageBox, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QAction, QSizePolicy, QLabel, QApplication
)
from PyQt5.QtCore import Qt, QEvent, QTimer, QPoint

from ui.daftar_ruang import Ui_MainWindow
from model.connectiondb import get_db_connection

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


class OkiLihatRuangController(QMainWindow):
    def __init__(self, user_data):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user_data or {}
        self.data_ruang = []
        self.win = None
        self._sedang_mengatur = False
        self.setMinimumSize(640, 420)

        # Rekam geometry awal UI Designer
        self._geo_tbl_awal = self.ui.tableWidget.geometry()
        self._geo_lbl_oki_awal = self.ui.lblOki.geometry() if getattr(self.ui, "lblOki", None) else None
        self._geo_lbl_fas_awal = self.ui.lblFasilitas.geometry() if getattr(self.ui, "lblFasilitas", None) else None
        self._geo_edit_fas_awal = self.ui.editFasilitas.geometry() if getattr(self.ui, "editFasilitas", None) else None
        self._geo_btn_ajukan_awal = self.ui.btnAjukan.geometry() if getattr(self.ui, "btnAjukan", None) else None

        # Rekam geometry awal kontrol filter atas
        self._geo_edit_cari_awal = self.ui.editCariRuang.geometry() if getattr(self.ui, "editCariRuang", None) else None
        self._geo_combo_gedung_awal = self.ui.comboGedung.geometry() if getattr(self.ui, "comboGedung", None) else None
        self._geo_spin_kap_awal = self.ui.spinKapasitas.geometry() if getattr(self.ui, "spinKapasitas", None) else None
        self._geo_btn_cari_awal = self.ui.btnCari.geometry() if getattr(self.ui, "btnCari", None) else None
        self._lbl_kap_awal = self._temukan_label_kapasitas()

        parent_tbl = self.ui.tableWidget.parentWidget()
        self._geo_parent_tbl_awal = parent_tbl.geometry() if parent_tbl else None
        self._margin_kanan_awal = max(24, parent_tbl.width() - self._geo_tbl_awal.right()) if parent_tbl else 24

        bawah_kontrol = self._geo_tbl_awal.bottom()
        if self._geo_btn_ajukan_awal:
            bawah_kontrol = max(bawah_kontrol, self._geo_btn_ajukan_awal.bottom())
        elif self._geo_edit_fas_awal:
            bawah_kontrol = max(bawah_kontrol, self._geo_edit_fas_awal.bottom())
        self._margin_bawah_awal = max(24, parent_tbl.height() - bawah_kontrol) if parent_tbl else 24

        acuan = self.centralWidget()
        self._widget_awal = [
            (w, w.parentWidget(), w.geometry(), not w.isHidden())
            for w in (acuan.findChildren(QWidget) if acuan else [])
        ]
        self._geo_garis_awal = self._temukan_garis_horizontal()
        self._sembunyikan_garis_sidebar()

        nama_oki = self.user.get("nama_organisasi") or self.user.get("nama") or "OKI"
        self.ui.lblOki.setText(f"OKI: {nama_oki}")

        if getattr(self.ui, "btnAjukan", None):
            self.ui.btnAjukan.setVisible(True)
            self.ui.btnAjukan.setEnabled(True)
            self.ui.btnAjukan.raise_()

        self.setup_table()
        self.load_dropdown_gedung()
        self.connect_signals()
        self.load_data_ruang()

        for delay in (0, 80, 180):
            QTimer.singleShot(delay, self._terapkan_layout_konsisten)

    def _temukan_label_kapasitas(self):
        acuan = self.centralWidget() or self
        for lbl in acuan.findChildren(QLabel):
            if "kapasitas" in (lbl.text() or "").lower():
                return (lbl, lbl.geometry())
        return None

    def _rapikan_filter_atas(self, maximized, x_tabel=None, lebar_tabel=None):
        edit_cari = getattr(self.ui, "editCariRuang", None)
        combo_gdg = getattr(self.ui, "comboGedung", None)
        spin_kap = getattr(self.ui, "spinKapasitas", None)
        btn_cari = getattr(self.ui, "btnCari", None)

        if not maximized:
            for w, geo in (
                (edit_cari, self._geo_edit_cari_awal),
                (combo_gdg, self._geo_combo_gedung_awal),
                (spin_kap, self._geo_spin_kap_awal),
                (btn_cari, self._geo_btn_cari_awal),
            ):
                if w and geo:
                    w.setGeometry(geo)
                    w.raise_()
            if self._lbl_kap_awal:
                lbl_k, geo_k = self._lbl_kap_awal
                lbl_k.setGeometry(geo_k)
                lbl_k.raise_()
            return

        if not (edit_cari and combo_gdg and spin_kap and btn_cari and self._geo_edit_cari_awal and self._geo_btn_cari_awal):
            return

        kanan_tabel = x_tabel + lebar_tabel
        w_kanan = max(175, self._geo_btn_cari_awal.width(), self._geo_spin_kap_awal.width() if self._geo_spin_kap_awal else 175)
        x_kanan = kanan_tabel - w_kanan

        # Posisikan spinKapasitas & btnCari rata kanan sejajar tepi tabel
        if self._geo_spin_kap_awal:
            spin_kap.setGeometry(x_kanan, self._geo_spin_kap_awal.y(), w_kanan, self._geo_spin_kap_awal.height())
            spin_kap.raise_()
        btn_cari.setGeometry(x_kanan, self._geo_btn_cari_awal.y(), w_kanan, self._geo_btn_cari_awal.height())
        btn_cari.raise_()

        # Posisikan label "Min. Kapasitas :" tepat di kiri spinKapasitas
        batas_kanan_input = x_kanan - 24
        if self._lbl_kap_awal:
            lbl_k, geo_k = self._lbl_kap_awal
            w_lbl_k = max(geo_k.width(), lbl_k.sizeHint().width() + 6)
            x_lbl_k = x_kanan - w_lbl_k - 12
            lbl_k.setGeometry(x_lbl_k, geo_k.y(), w_lbl_k, geo_k.height())
            lbl_k.raise_()
            batas_kanan_input = x_lbl_k - 24

        # Lebarkan editCariRuang & comboGedung mengisi ruang kiri hingga batas label kapasitas
        x_input = self._geo_edit_cari_awal.x()
        w_input = max(240, batas_kanan_input - x_input)
        edit_cari.setGeometry(x_input, self._geo_edit_cari_awal.y(), w_input, self._geo_edit_cari_awal.height())
        edit_cari.raise_()

        if self._geo_combo_gedung_awal:
            combo_gdg.setGeometry(x_input, self._geo_combo_gedung_awal.y(), w_input, self._geo_combo_gedung_awal.height())
            combo_gdg.raise_()

    def _pulihkan_widget_normal(self):
        for child, parent_asli, geo_asli, terlihat_awal in self._widget_awal:
            if not child or child is self.ui.tableWidget:
                continue
            if parent_asli and child.parentWidget() is not parent_asli:
                child.setParent(parent_asli)
            child.setGeometry(geo_asli)
            if terlihat_awal:
                child.show()

        self._sembunyikan_garis_sidebar()

        for child, _, _, terlihat_awal in self._widget_awal:
            if child and child is not self.ui.tableWidget and child not in self._geo_garis_awal:
                if terlihat_awal and not child.isHidden():
                    child.raise_()

    def _sembunyikan_garis_sidebar(self):
        central = self.centralWidget()
        parent_tbl = self.ui.tableWidget.parentWidget()
        lebar_central = central.width() if central else self.width()

        for nama in ("garisSidebar", "garis_sidebar", "lineSidebar", "frameSidebar", "garisNav"):
            obj = getattr(self.ui, nama, None)
            if isinstance(obj, QFrame) and obj is not self.ui.tableWidget:
                obj.hide()

        for container in dict.fromkeys(c for c in (parent_tbl, central) if c is not None):
            for child in container.findChildren(QFrame):
                if child is self.ui.tableWidget:
                    continue
                geo = child.geometry()
                is_vline = child.frameShape() == QFrame.VLine or (0 < geo.width() <= 6 and geo.height() >= 120)
                if is_vline and 140 <= geo.x() <= 280 and geo.x() < (lebar_central - 100):
                    child.hide()

    def _temukan_garis_horizontal(self):
        hasil = {}
        central = self.centralWidget()
        parent_tbl = self.ui.tableWidget.parentWidget()
        batas_kiri = self._geo_tbl_awal.x() - 20

        for container in dict.fromkeys(c for c in (parent_tbl, central) if c is not None):
            for child in container.findChildren(QFrame):
                if child is self.ui.tableWidget:
                    continue
                geo = child.geometry()
                is_hline = child.frameShape() == QFrame.HLine or (
                    child.objectName().lower().startswith("line") and 0 < geo.height() <= 6 and geo.width() >= 150
                )
                if is_hline and geo.x() >= batas_kiri:
                    hasil[child] = geo
        return hasil

    def _rapikan_garis_horizontal(self, maximized, x_target=None, lebar_target=None):
        if not self._geo_garis_awal:
            return
        if not maximized:
            for garis, geo_awal in self._geo_garis_awal.items():
                if garis:
                    garis.setGeometry(geo_awal)
                    garis.show()
                    garis.raise_()
            return

        geo_tbl = self.ui.tableWidget.geometry()
        x_target = x_target if x_target is not None else geo_tbl.x()
        lebar_target = lebar_target if lebar_target is not None else geo_tbl.width()
        parent_tbl = self.ui.tableWidget.parentWidget()

        for garis, geo_awal in self._geo_garis_awal.items():
            if not garis:
                continue
            p_garis = garis.parentWidget()
            if p_garis is parent_tbl:
                gx = x_target
            elif p_garis and parent_tbl:
                gx = parent_tbl.mapTo(p_garis, QPoint(x_target, geo_awal.y())).x()
            else:
                gx = geo_awal.x()

            garis.setGeometry(gx, geo_awal.y(), max(200, lebar_target), max(2, geo_awal.height()))
            garis.show()
            garis.raise_()

    def _rapikan_lbl_oki(self, maximized):
        lbl = getattr(self.ui, "lblOki", None)
        if not isinstance(lbl, QLabel) or not self._geo_lbl_oki_awal:
            return
        if not maximized:
            lbl.setGeometry(self._geo_lbl_oki_awal)
            lbl.show()
            return lbl.raise_()

        parent_lbl = lbl.parentWidget()
        acuan = self.centralWidget() or self
        if parent_lbl and acuan:
            w_lbl = max(lbl.width(), lbl.sizeHint().width(), 150)
            h_lbl = max(self._geo_lbl_oki_awal.height(), lbl.height(), 24)
            pos = acuan.mapTo(parent_lbl, QPoint(max(16, acuan.width() - w_lbl - 24), max(8, self._geo_lbl_oki_awal.y())))
            lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            lbl.setGeometry(pos.x(), pos.y(), w_lbl, h_lbl)
            lbl.show()
            lbl.raise_()

    def _rapikan_kontrol_bawah(self, maximized, x_tabel, lebar_tabel, bawah_tabel):
        lbl_fas = getattr(self.ui, "lblFasilitas", None)
        edit_fas = getattr(self.ui, "editFasilitas", None)
        btn_ajukan = getattr(self.ui, "btnAjukan", None)

        if not maximized:
            for w, geo in ((lbl_fas, self._geo_lbl_fas_awal), (edit_fas, self._geo_edit_fas_awal), (btn_ajukan, self._geo_btn_ajukan_awal)):
                if w and geo:
                    w.setGeometry(geo)
                    w.setVisible(True)
                    w.raise_()
            if btn_ajukan:
                btn_ajukan.setEnabled(True)
            return

        fas_h = self._geo_edit_fas_awal.height() if self._geo_edit_fas_awal else 28
        btn_w = self._geo_btn_ajukan_awal.width() if self._geo_btn_ajukan_awal else 280
        btn_h = self._geo_btn_ajukan_awal.height() if self._geo_btn_ajukan_awal else 40
        fas_y = bawah_tabel + 10
        btn_y = fas_y + fas_h + 10

        if lbl_fas:
            lbl_fas.setGeometry(x_tabel, fas_y, self._geo_lbl_fas_awal.width() if self._geo_lbl_fas_awal else 75, fas_h)
            lbl_fas.setVisible(True)
            lbl_fas.raise_()

        if edit_fas:
            edit_x = x_tabel + (self._geo_lbl_fas_awal.width() + 8 if self._geo_lbl_fas_awal else 83)
            edit_fas.setGeometry(edit_x, fas_y, max(200, lebar_tabel - (edit_x - x_tabel)), fas_h)
            edit_fas.setVisible(True)
            edit_fas.raise_()

        if btn_ajukan:
            w_btn = min(max(240, btn_w), lebar_tabel)
            btn_ajukan.setGeometry(max(x_tabel, x_tabel + lebar_tabel - w_btn), btn_y, w_btn, btn_h)
            btn_ajukan.setVisible(True)
            btn_ajukan.setEnabled(True)
            btn_ajukan.raise_()

    def _terapkan_layout_konsisten(self):
        self._atur_responsif_max() if self.isMaximized() else self._kembalikan_geometry_normal()

    def _inisialisasi_layout(self):
        self._terapkan_layout_konsisten()

    def setup_table(self):
        tabel = self.ui.tableWidget
        tabel.setStyleSheet(TABLE_STYLE)
        tabel.setColumnCount(6)
        tabel.setHorizontalHeaderLabels(["Kode Ruang", "Nama Ruang", "Gedung", "Kapasitas", "Fasilitas", "Status"])

        header = tabel.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Fixed)
        header.setStretchLastSection(False)
        header.setMinimumHeight(35)
        header.setDefaultAlignment(Qt.AlignCenter)

        tabel.verticalHeader().setVisible(False)
        tabel.verticalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        tabel.setSelectionBehavior(QAbstractItemView.SelectRows)
        tabel.setSelectionMode(QAbstractItemView.SingleSelection)
        tabel.setEditTriggers(QAbstractItemView.NoEditTriggers)
        tabel.setWordWrap(True)
        tabel.setAlternatingRowColors(False)
        tabel.setSortingEnabled(False)
        tabel.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        tabel.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        tabel.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._atur_kolom_normal()

    def _atur_kolom_normal(self):
        for col, w in enumerate((120, 170, 130, 100, 220, 120)):
            self.ui.tableWidget.setColumnWidth(col, w)

    def _atur_kolom_maximize(self):
        if not self.isMaximized():
            return
        tabel = self.ui.tableWidget
        w_area = tabel.viewport().width() or max(0, tabel.width() - 2)
        if w_area <= 0:
            return

        proporsi = (0.13, 0.19, 0.15, 0.11, 0.28, 0.14)
        minimum = (105, 145, 115, 95, 190, 105)
        lebar_kolom = [max(minimum[i], int(w_area * proporsi[i])) for i in range(6)]
        selisih = w_area - sum(lebar_kolom)

        if selisih < 0:
            kelebihan = abs(selisih)
            for col in (4, 1, 2, 0, 5, 3):
                potong = min(kelebihan, max(0, lebar_kolom[col] - minimum[col]))
                lebar_kolom[col] -= potong
                kelebihan -= potong
                if kelebihan <= 0:
                    break
            while kelebihan > 0:
                col_max = max(range(6), key=lambda c: lebar_kolom[c])
                if lebar_kolom[col_max] <= 60:
                    break
                potong = min(kelebihan, lebar_kolom[col_max] - 60)
                lebar_kolom[col_max] -= potong
                kelebihan -= potong
        elif selisih > 0:
            lebar_kolom[4] += selisih

        for col, w in enumerate(lebar_kolom):
            tabel.setColumnWidth(col, max(1, w))

    def _atur_responsif_max(self):
        if not self.isMaximized() or self._sedang_mengatur:
            return
        self._sedang_mengatur = True
        try:
            QApplication.processEvents()
            tabel = self.ui.tableWidget
            parent_tbl = tabel.parentWidget()
            central = self.centralWidget()
            if not parent_tbl:
                return

            if central and parent_tbl is not central and self._geo_parent_tbl_awal:
                cw, ch = central.width(), central.height()
                px, py = self._geo_parent_tbl_awal.x(), self._geo_parent_tbl_awal.y()
                if cw > px and ch > py:
                    parent_tbl.setGeometry(px, py, max(450, cw - px), max(300, ch - py))

            self._rapikan_lbl_oki(True)
            self._sembunyikan_garis_sidebar()

            x, y = self._geo_tbl_awal.x(), self._geo_tbl_awal.y()
            fas_h = self._geo_edit_fas_awal.height() if self._geo_edit_fas_awal else 28
            btn_h = self._geo_btn_ajukan_awal.height() if self._geo_btn_ajukan_awal else 40
            margin_bawah = max(24, self._margin_bawah_awal, 36 + fas_h + btn_h)

            w_tbl = max(400, parent_tbl.width() - x - max(24, self._margin_kanan_awal))
            h_tbl = max(180, parent_tbl.height() - y - margin_bawah)

            tabel.setGeometry(x, y, w_tbl, h_tbl)
            tabel.show()
            tabel.raise_()

            self._rapikan_filter_atas(True, x_tabel=x, lebar_tabel=w_tbl)
            self._rapikan_kontrol_bawah(True, x, w_tbl, y + h_tbl)
            self._rapikan_garis_horizontal(True, x_target=x, lebar_target=w_tbl)
            self._atur_kolom_maximize()
            QTimer.singleShot(0, self._atur_kolom_maximize)
        finally:
            self._sedang_mengatur = False

    def _kembalikan_geometry_normal(self):
        if self.isMaximized() or self._sedang_mengatur:
            return
        self._sedang_mengatur = True
        try:
            self._pulihkan_widget_normal()
            self._rapikan_filter_atas(False)
            self.ui.tableWidget.setGeometry(self._geo_tbl_awal)
            self.ui.tableWidget.show()
            self.ui.tableWidget.raise_()
            self._atur_kolom_normal()
        finally:
            self._sedang_mengatur = False

    def showEvent(self, event):
        super().showEvent(event)
        if not self._sedang_mengatur:
            QTimer.singleShot(0, self._terapkan_layout_konsisten)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self._sedang_mengatur:
            self._terapkan_layout_konsisten()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange:
            for d in (0, 80):
                QTimer.singleShot(d, self._terapkan_layout_konsisten)

    def load_dropdown_gedung(self):
        pilihan_lama = self.ui.comboGedung.currentText().strip()
        self.ui.comboGedung.blockSignals(True)
        self.ui.comboGedung.clear()
        self.ui.comboGedung.addItem("Semua")

        conn = cursor = None
        try:
            conn = get_db_connection()
            if not conn:
                raise Exception("Koneksi database gagal.")
            cursor = conn.cursor()
            cursor.execute(
                "SELECT DISTINCT lokasi_gedung FROM ruang "
                "WHERE lokasi_gedung IS NOT NULL AND TRIM(lokasi_gedung) != '' "
                "ORDER BY lokasi_gedung ASC"
            )
            for row in cursor.fetchall() or []:
                gedung = row.get("lokasi_gedung") if isinstance(row, dict) else row[0]
                if gedung:
                    self.ui.comboGedung.addItem(str(gedung).strip())

            if pilihan_lama:
                idx = self.ui.comboGedung.findText(pilihan_lama, Qt.MatchFixedString)
                if idx >= 0:
                    self.ui.comboGedung.setCurrentIndex(idx)
        except Exception as e:
            traceback.print_exc()
            print(f"Gagal memuat dropdown gedung: {e}")
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
            self.ui.comboGedung.blockSignals(False)

    def refresh_halaman(self):
        self.load_dropdown_gedung()
        self.load_data_ruang()

    def connect_signals(self):
        koneksi = [
            (self.ui.btnDashboard.clicked, self.buka_dashboard),
            (self.ui.btnDaftarRuang.clicked, self.refresh_halaman),
            (self.ui.btnAjukanPinjam.clicked, self.buka_ajukan_kosong),
            (self.ui.btnRiwayat.clicked, self.buka_riwayat),
            (self.ui.btnJadwal.clicked, self.buka_jadwal),
            (self.ui.btnLogout.clicked, self.logout),
            (self.ui.btnCari.clicked, self.load_data_ruang),
            (self.ui.editCariRuang.textChanged, self.load_data_ruang),
            (self.ui.comboGedung.currentIndexChanged, self.load_data_ruang),
            (self.ui.spinKapasitas.valueChanged, self.load_data_ruang),
            (self.ui.tableWidget.itemSelectionChanged, self.tampilkan_fasilitas),
            (self.ui.btnAjukan.clicked, self.ajukan_ruang_terpilih),
        ]
        for signal, slot in koneksi:
            signal.connect(slot)

        menu_map = (
            (self.ui.actionDashboard, self.buka_dashboard),
            (self.ui.actionDaftarRuang, self.refresh_halaman),
            (self.ui.actionAjukanPinjam, self.buka_ajukan_kosong),
            (self.ui.actionRiwayatSaya, self.buka_riwayat),
            (self.ui.actionJadwalKampus, self.buka_jadwal),
            (self.ui.actionLihatProfil, self.buka_profil),
            (self.ui.actionLogout, self.logout),
        )
        for act, slot in menu_map:
            if isinstance(act, QAction):
                act.triggered.connect(slot)

    def load_data_ruang(self):
        keyword = self.ui.editCariRuang.text().strip().lower()
        gedung_filter = self.ui.comboGedung.currentText().strip()
        min_kap = self.ui.spinKapasitas.value()

        conn = cursor = None
        rows = []
        try:
            conn = get_db_connection()
            if not conn:
                raise Exception("Koneksi database gagal.")
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id_ruang, kode_ruang, nama_ruang, lokasi_gedung, kapasitas, fasilitas, status_ruang "
                "FROM ruang ORDER BY kode_ruang ASC"
            )
            rows = cursor.fetchall() or []
        except Exception as e:
            traceback.print_exc()
            QMessageBox.critical(self, "Database Error", f"Gagal mengambil data ruang.\n\n{e}")
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

        tabel = self.ui.tableWidget
        tabel.setUpdatesEnabled(False)
        tabel.setRowCount(0)
        self.ui.editFasilitas.clear()
        self.data_ruang = []

        for id_r, kode, nama, gedung, kap, fas, status in rows:
            kode, nama, gedung = str(kode or "-"), str(nama or "-"), str(gedung or "-")
            fas, status, kap = str(fas or "-"), str(status or "Tersedia"), int(kap or 0)

            if keyword and keyword not in kode.lower() and keyword not in nama.lower():
                continue
            if gedung_filter and gedung_filter.lower() not in ("semua", "semua gedung") and gedung.lower() != gedung_filter.lower():
                continue
            if min_kap > 0 and kap < min_kap:
                continue

            data = {
                "id_ruang": id_r, "kode_ruang": kode, "nama_ruang": nama,
                "lokasi_gedung": gedung, "kapasitas": kap, "fasilitas": fas, "status_ruang": status,
            }
            self.data_ruang.append(data)

            r_idx = tabel.rowCount()
            tabel.insertRow(r_idx)
            for col, val in enumerate((kode, nama, gedung, f"{kap} Org", fas, status)):
                item = QTableWidgetItem(str(val))
                item.setData(Qt.UserRole, data)
                if col in (0, 3, 5):
                    item.setTextAlignment(Qt.AlignCenter)
                tabel.setItem(r_idx, col, item)

        tabel.setUpdatesEnabled(True)
        tabel.viewport().update()
        QTimer.singleShot(0, self._terapkan_layout_konsisten)

    def tampilkan_fasilitas(self):
        row = self.ui.tableWidget.currentRow()
        if row < 0:
            return self.ui.editFasilitas.clear()
        item = self.ui.tableWidget.item(row, 0)
        data = item.data(Qt.UserRole) if item else None
        if isinstance(data, dict):
            self.ui.editFasilitas.setText(data.get("fasilitas", "-"))

    def _pindah_halaman(self, controller_baru):
        sedang_max = self.isMaximized()
        geo_norm = self.normalGeometry()
        self.win = controller_baru

        if sedang_max:
            self.win.showMaximized()
            for delay in (0, 80, 180):
                for m in ("_atur_responsif_max", "_perbarui_layout_tabel"):
                    if hasattr(self.win, m):
                        QTimer.singleShot(delay, getattr(self.win, m))
                        break
        else:
            if geo_norm.isValid() and not geo_norm.isEmpty():
                self.win.setGeometry(geo_norm)
            self.win.show()
            for m in ("_terapkan_layout_konsisten", "_kembalikan_geometry_normal", "_perbarui_layout_tabel"):
                if hasattr(self.win, m):
                    QTimer.singleShot(0, getattr(self.win, m))
                    break

        self.win.raise_()
        self.win.activateWindow()
        self.close()

    def _buat_controller_ajukan(self, info=None):
        from controller.oki_ajukan_peminjaman import OkiAjukanPeminjamanController
        if not info:
            return OkiAjukanPeminjamanController(self.user)

        id_ruang, kode_ruang = info.get("id_ruang"), info.get("kode_ruang")
        params = inspect.signature(OkiAjukanPeminjamanController.__init__).parameters
        kwargs = {}
        for key, val in (("id_ruang", id_ruang), ("kode_ruang", kode_ruang)):
            if f"{key}_terpilih" in params:
                kwargs[f"{key}_terpilih"] = val
            elif key in params:
                kwargs[key] = val

        try:
            ctrl = OkiAjukanPeminjamanController(self.user, **kwargs)
        except TypeError:
            ctrl = OkiAjukanPeminjamanController(self.user)

        ctrl.id_ruang_terpilih = id_ruang
        ctrl.kode_ruang_terpilih = kode_ruang
        ctrl.ruang_terpilih = info

        for m_name in ("pilih_ruang_terpilih", "set_ruang_terpilih", "_pilih_ruang_awal"):
            fn = getattr(ctrl, m_name, None)
            if callable(fn):
                try:
                    fn(id_ruang, kode_ruang)
                except TypeError:
                    try:
                        fn(id_ruang)
                    except Exception:
                        pass
                break
        return ctrl

    def ajukan_ruang_terpilih(self):
        row = self.ui.tableWidget.currentRow()
        if row < 0:
            return QMessageBox.warning(self, "Peringatan", "Pilih salah satu ruang di tabel terlebih dahulu!")

        item = self.ui.tableWidget.item(row, 0)
        info = item.data(Qt.UserRole) if item else None
        if not isinstance(info, dict):
            return QMessageBox.warning(self, "Peringatan", "Data ruang tidak ditemukan.")
        if str(info.get("status_ruang", "")).strip().lower() != "tersedia":
            return QMessageBox.warning(self, "Peringatan", "Ruang yang dipilih sedang tidak tersedia.")

        try:
            self._pindah_halaman(self._buat_controller_ajukan(info))
        except Exception as e:
            traceback.print_exc()
            QMessageBox.critical(self, "Error", f"Gagal membuka halaman pengajuan.\n\n{e}")

    def _buka_halaman_aman(self, loader_fn, nama_halaman):
        try:
            self._pindah_halaman(loader_fn())
        except Exception as e:
            traceback.print_exc()
            QMessageBox.critical(self, "Error", f"Gagal membuka {nama_halaman}.\n\n{e}")

    def buka_ajukan_kosong(self):
        self._buka_halaman_aman(lambda: self._buat_controller_ajukan(None), "halaman pengajuan")

    def buka_dashboard(self):
        from controller.dashboard_oki import OkiDashboardController
        self._buka_halaman_aman(lambda: OkiDashboardController(self.user), "dashboard")

    def buka_riwayat(self):
        from controller.oki_riwayat_pengajuan import OkiRiwayatController
        self._buka_halaman_aman(lambda: OkiRiwayatController(self.user), "riwayat")

    def buka_jadwal(self):
        from controller.oki_jadwal_disetujui import OkiJadwalController
        self._buka_halaman_aman(lambda: OkiJadwalController(self.user), "jadwal")

    def buka_profil(self):
        from controller.oki_lihat_profil import OkiProfilController
        self._buka_halaman_aman(lambda: OkiProfilController(self.user), "profil")

    def logout(self):
        if QMessageBox.question(self, "Logout", "Apakah kamu yakin ingin logout?", QMessageBox.Yes | QMessageBox.No) != QMessageBox.Yes:
            return
        try:
            from controller.login import LoginController
            self.win = LoginController()
            self.win.show()
            self.close()
        except Exception as e:
            traceback.print_exc()
            QMessageBox.critical(self, "Error", f"Gagal logout.\n\n{e}")