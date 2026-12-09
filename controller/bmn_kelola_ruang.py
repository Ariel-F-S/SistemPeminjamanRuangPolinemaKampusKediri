from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QDialog, QMessageBox, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QLineEdit,
    QComboBox, QSpinBox, QTextEdit, QPushButton, QLabel, QAction, QApplication
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt, QTimer, QEvent, QPoint, QSize

import ui.kelola_data_ruang_BMN as _ui_form
import ui.tambah_ruang_BMN as _ui_tambah_ruang
import ui.ubah_data_ruang_BMN as _ui_ubah_ruang
from model.connectiondb import get_db_connection

_ui_name = next(n for n in dir(_ui_form) if n.startswith("Ui_"))
_UiClass = getattr(_ui_form, _ui_name)
_BaseClass = QMainWindow if _ui_name == "Ui_MainWindow" else QWidget

TINGGI_BARIS_NORMAL = 36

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


def _ambil_daftar_gedung():
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT nama_gedung FROM lokasi_gedung "
            "WHERE nama_gedung IS NOT NULL AND TRIM(nama_gedung) != '' "
            "ORDER BY id_gedung ASC"
        )
        rows = cursor.fetchall() or []
        return [
            (r["nama_gedung"] if isinstance(r, dict) else r[0]).strip()
            for r in rows if (r["nama_gedung"] if isinstance(r, dict) else r[0])
        ]
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


class _BaseDialogRuangBMN(QDialog):
    def __init__(self, ui_module, parent=None):
        super().__init__(parent)
        ui_cls = getattr(ui_module, next(n for n in dir(ui_module) if n.startswith("Ui_")))
        self.ui = ui_cls()
        self.ui.setupUi(self)

        self.inputs = self.findChildren(QLineEdit)
        self.spins = self.findChildren(QSpinBox)
        self.texts = self.findChildren(QTextEdit)
        self.cmb_gedung = getattr(self.ui, "comboBox", None)
        self.cmb_status = getattr(self.ui, "comboBox_2", None)

        if isinstance(self.cmb_gedung, QComboBox):
            self.cmb_gedung.clear()
            try:
                gedung_db = _ambil_daftar_gedung()
                self.cmb_gedung.addItems(gedung_db or ["-- Data Gedung Kosong --"])
            except Exception as e:
                QMessageBox.warning(self, "Error Database", f"Gagal memuat data lokasi_gedung:\n{e}")

        if isinstance(self.cmb_status, QComboBox):
            self.cmb_status.clear()
            self.cmb_status.addItems(["Tersedia", "Perbaikan", "Tidak Tersedia"])

        for btn in self.findChildren(QPushButton):
            teks = btn.text().lower()
            if any(k in teks for k in ("simpan", "tambah", "ubah", "update", "save", "ok")):
                btn.clicked.connect(self.simpan)
            elif any(k in teks for k in ("batal", "tutup", "cancel")):
                btn.clicked.connect(self.reject)

    def _ambil_form_data(self):
        kode = self.inputs[0].text().strip() if len(self.inputs) > 0 else ""
        nama = self.inputs[1].text().strip() if len(self.inputs) > 1 else ""
        gedung = (
            self.cmb_gedung.currentText().strip() if isinstance(self.cmb_gedung, QComboBox)
            else (self.inputs[2].text().strip() if len(self.inputs) > 2 else "")
        )
        kapasitas = (
            self.spins[0].value() if self.spins
            else (int(self.inputs[2].text().strip() or 30) if len(self.inputs) > 2 and self.inputs[2].text().strip().isdigit() else 30)
        )
        fasilitas = (
            self.texts[0].toPlainText().strip() if self.texts
            else (self.inputs[-1].text().strip() if len(self.inputs) > 2 else "-")
        )
        status = self.cmb_status.currentText() if isinstance(self.cmb_status, QComboBox) else "Tersedia"

        if not kode or not nama or not gedung or gedung == "-- Data Gedung Kosong --":
            QMessageBox.warning(self, "Validasi", "Kode ruang, nama ruang, dan lokasi gedung wajib diisi!")
            return None
        return kode, nama, gedung, kapasitas, fasilitas or "-", status


class _DialogTambahRuangBMN(_BaseDialogRuangBMN):
    def __init__(self, parent=None):
        super().__init__(_ui_tambah_ruang, parent)

    def simpan(self):
        data = self._ambil_form_data()
        if not data:
            return
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO ruang (kode_ruang, nama_ruang, lokasi_gedung, kapasitas, fasilitas, status_ruang) "
                "VALUES (%s, %s, %s, %s, %s, %s)", data
            )
            conn.commit()
            conn.close()
            QMessageBox.information(self, "Berhasil", "Data ruang baru berhasil ditambahkan.")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Error Database", f"Gagal menambah ruang:\n{e}")


class _DialogUbahRuangBMN(_BaseDialogRuangBMN):
    def __init__(self, id_ruang, parent=None):
        self.id_ruang = id_ruang
        super().__init__(_ui_ubah_ruang, parent)
        self._load_detail()

    def _load_detail(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT kode_ruang, nama_ruang, lokasi_gedung, kapasitas, fasilitas, status_ruang "
            "FROM ruang WHERE id_ruang = %s", (self.id_ruang,)
        )
        row = cursor.fetchone()
        conn.close()
        if not row:
            return

        if len(self.inputs) > 0:
            self.inputs[0].setText(row[0] or "")
        if len(self.inputs) > 1:
            self.inputs[1].setText(row[1] or "")

        if isinstance(self.cmb_gedung, QComboBox):
            idx = self.cmb_gedung.findText(row[2] or "")
            if idx >= 0:
                self.cmb_gedung.setCurrentIndex(idx)
            elif row[2]:
                self.cmb_gedung.addItem(row[2])
                self.cmb_gedung.setCurrentText(row[2])
        elif len(self.inputs) > 2:
            self.inputs[2].setText(row[2] or "")

        if self.spins:
            self.spins[0].setValue(int(row[3] or 30))
        elif len(self.inputs) > 2:
            self.inputs[2].setText(str(row[3] or 30))

        if self.texts:
            self.texts[0].setPlainText(row[4] or "")
        elif len(self.inputs) > 3:
            self.inputs[3].setText(row[4] or "")

        if isinstance(self.cmb_status, QComboBox):
            idx_s = self.cmb_status.findText(row[5] or "Tersedia")
            if idx_s >= 0:
                self.cmb_status.setCurrentIndex(idx_s)

    def simpan(self):
        data = self._ambil_form_data()
        if not data:
            return
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE ruang SET kode_ruang=%s, nama_ruang=%s, lokasi_gedung=%s, "
                "kapasitas=%s, fasilitas=%s, status_ruang=%s WHERE id_ruang=%s",
                (*data, self.id_ruang)
            )
            conn.commit()
            conn.close()
            QMessageBox.information(self, "Berhasil", "Data ruang berhasil diperbarui.")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Error Database", f"Gagal mengubah data ruang:\n{e}")


class BmnKelolaRuangController(_BaseClass):
    def __init__(self, user_data):
        super().__init__()
        self.ui = _UiClass()
        self.ui.setupUi(self)

        self.user = user_data or {}
        self.win = None
        self._geo_awal = {}
        self._font_nav_awal = {}

        self.tabel = self.findChild(QTableWidget, "tableWidget") or next(iter(self.findChildren(QTableWidget)), None)
        if self.tabel:
            self._geo_awal[self.tabel] = self.tabel.geometry()

        # Deteksi tombol navigasi
        nav_btns = [getattr(self.ui, f"pushButton{s}", None) for s in ("", "_2", "_3", "_4", "_5", "_6")]
        self._sidebar_buttons = [b for b in nav_btns if isinstance(b, QPushButton)]
        if not self._sidebar_buttons:
            nav_keys = ("dashboard", "kelola ruang", "verifikasi", "ajuan", "pengajuan", "riwayat", "logout")
            self._sidebar_buttons = [b for b in self.findChildren(QPushButton) if any(k in b.text().lower() for k in nav_keys)]

        for b in self._sidebar_buttons:
            self._geo_awal[b] = b.geometry()
            self._font_nav_awal[b] = QFont(b.font())

        # Deteksi tombol aksi & cari
        self._btn_cari = self._tombol_tambah = self._tombol_ubah = self._tombol_hapus = None
        for b in self.findChildren(QPushButton):
            t = b.text().lower().strip()
            if "cari" in t and not self._btn_cari:
                self._btn_cari = b
            elif "tambah ruang baru" in t and not self._tombol_tambah:
                self._tombol_tambah = b
            elif ("ubah ruang" in t or "edit ruang" in t) and not self._tombol_ubah:
                self._tombol_ubah = b
            elif "hapus ruang" in t and not self._tombol_hapus:
                self._tombol_hapus = b
            self._geo_awal[b] = b.geometry()

        # Label BMN
        self._lbl_bmn = next(
            (getattr(self.ui, n) for n in ("lblBmn", "lblBMN", "lblUser", "label_user", "label_bmn", "lblOki")
             if isinstance(getattr(self.ui, n, None), QLabel)), None
        )
        if self._lbl_bmn:
            self._lbl_bmn.setText(f"BMN: {self.user.get('nama', 'Petugas BMN')}")
            self._geo_awal[self._lbl_bmn] = self._lbl_bmn.geometry()

        # Filter & Label Konten
        self.inp_cari = next(iter(self.findChildren(QLineEdit)), None)
        if self.inp_cari:
            self.inp_cari.setPlaceholderText("Cari kode / nama ruang / fasilitas...")
            self.inp_cari.returnPressed.connect(self.load_data)

        self.cmb_gedung = getattr(self.ui, "comboBox", None)
        if isinstance(self.cmb_gedung, QComboBox):
            self._load_filter_gedung()
            self.cmb_gedung.currentIndexChanged.connect(self.load_data)

        self._lbl_cari_ruang = self._lbl_gedung = None
        self._label_konten = []
        for lbl in self.findChildren(QLabel):
            t = lbl.text().lower().replace(":", "").strip()
            if "cari ruang" in t and not self._lbl_cari_ruang:
                self._lbl_cari_ruang = lbl
            elif t == "gedung" and not self._lbl_gedung:
                self._lbl_gedung = lbl
            if lbl is not self._lbl_bmn and lbl.geometry().y() >= 55:
                self._label_konten.append(lbl)
            self._geo_awal[lbl] = lbl.geometry()

        for w in (self.inp_cari, self.cmb_gedung):
            if w is not None:
                self._geo_awal[w] = w.geometry()

        # Setup Tabel
        if self.tabel:
            self.tabel.setStyleSheet(TABLE_STYLE)
            self.tabel.setColumnCount(7)
            self.tabel.setHorizontalHeaderLabels(["ID", "Kode Ruang", "Nama Ruang", "Gedung", "Kapasitas", "Fasilitas", "Status"])

            header = self.tabel.horizontalHeader()
            for col in range(7):
                header.setSectionResizeMode(col, QHeaderView.Fixed)
            header.setStretchLastSection(False)
            header.setMinimumHeight(34)
            header.setDefaultAlignment(Qt.AlignCenter)

            vh = self.tabel.verticalHeader()
            vh.setVisible(False)
            vh.setSectionResizeMode(QHeaderView.Fixed)
            vh.setDefaultSectionSize(TINGGI_BARIS_NORMAL)
            vh.setMinimumSectionSize(TINGGI_BARIS_NORMAL)
            vh.setMaximumSectionSize(TINGGI_BARIS_NORMAL)

            self.tabel.setWordWrap(False)
            self.tabel.setAlternatingRowColors(True)
            self.tabel.setShowGrid(True)
            self.tabel.setSelectionBehavior(QAbstractItemView.SelectRows)
            self.tabel.setSelectionMode(QAbstractItemView.SingleSelection)
            self.tabel.setEditTriggers(QAbstractItemView.NoEditTriggers)
            self._atur_kolom_normal()
            self.tabel.doubleClicked.connect(self.ubah_ruang)

        # Koneksi Tombol & Menubar
        btn_routes = [
            (("dashboard",), self.buka_dashboard),
            (("kelola ruang",), self.load_data),
            (("verifikasi", "ajuan", "pengajuan"), self.buka_kelola_pengajuan),
            (("riwayat",), self.buka_riwayat_bmn),
            (("profil",), self.buka_profil),
            (("logout", "keluar"), self.logout),
            (("cari",), self.load_data),
            (("tambah",), self.tambah_ruang),
            (("ubah", "edit"), self.ubah_ruang),
            (("hapus",), self.hapus_ruang),
        ]
        for btn in self.findChildren(QPushButton):
            t = btn.text().lower()
            for keys, slot in btn_routes:
                if any(k in t for k in keys):
                    btn.clicked.connect(slot)

        for act in self.findChildren(QAction):
            t = act.text().lower().replace("&", "").strip()
            for keys, slot in btn_routes[:6]:
                if any(k in t for k in keys):
                    act.triggered.connect(slot)
                    break

        kanan_nav = self._rapikan_navigasi_sidebar(False)
        y_filter = self._rapikan_label_konten(False, kanan_nav)
        self._rapikan_baris_filter(False, kanan_nav, y_filter)
        self.load_data()

        for delay in (0, 80, 180):
            QTimer.singleShot(delay, self._sesuaikan_tabel_maximize)

    def _set_pos(self, widget, x, y, w, h, align=None):
        if widget is not None:
            if align is not None:
                widget.setAlignment(align)
            widget.setGeometry(x, y, w, h)
            widget.raise_()

    def _rapikan_navigasi_sidebar(self, maximized):
        if not self._sidebar_buttons:
            return 160
        w_side, h_btn, gap, font_pt, icon_sz = (200, 42, 14, 11.0, 18) if maximized else (155, 36, 12, 9.5, 15)
        geo0 = self._geo_awal.get(self._sidebar_buttons[0], self._sidebar_buttons[0].geometry())
        x_side, y_side = max(16, min(geo0.x(), 20)), geo0.y()

        for idx, btn in enumerate(self._sidebar_buttons):
            self._set_pos(btn, x_side, y_side + idx * (h_btn + gap), w_side, h_btn)
            btn.setIconSize(QSize(icon_sz, icon_sz))
            font = QFont(self._font_nav_awal.get(btn, btn.font()))
            font.setPointSizeF(font_pt)
            btn.setFont(font)
        return x_side + w_side

    def _rapikan_label_konten(self, maximized, kanan_sidebar):
        x_konten = kanan_sidebar + (20 if maximized else 16)
        y_bawah_max = None
        for lbl in self._label_konten:
            if lbl in (self._lbl_cari_ruang, self._lbl_gedung):
                continue
            g = self._geo_awal.get(lbl, lbl.geometry())
            h = max(g.height(), 20)
            self._set_pos(lbl, x_konten, g.y(), max(g.width(), lbl.sizeHint().width(), 220), h)
            y_bawah_max = max(y_bawah_max or 0, g.y() + h)
        return (y_bawah_max + 8) if y_bawah_max is not None else None

    def _rapikan_baris_filter(self, maximized, kanan_sidebar=None, y_min=None):
        ref_geo = next((self._geo_awal[w] for w in (self._lbl_cari_ruang, self.inp_cari, self._lbl_gedung, self.cmb_gedung, self._btn_cari) if w in self._geo_awal), None)
        if ref_geo is None:
            return

        central = self.centralWidget() if isinstance(self, QMainWindow) else self
        w_central = central.width() if central else self.width()
        h_ctrl = 36 if maximized else 30
        y_baris = max(ref_geo.y(), y_min) if y_min is not None else ref_geo.y()
        x_cur = (kanan_sidebar + (20 if maximized else 16)) if kanan_sidebar is not None else max(180, ref_geo.x())
        batas_kanan = max(x_cur + 420, w_central - (20 if maximized else 16))

        w_lbl_c, g_li, g_ig, w_lbl_g, g_lc, w_btn, g_cb = (98, 10, 22, 66, 8, 104, 14) if maximized else (82, 6, 12, 52, 6, 66, 8)
        if maximized:
            w_inp, w_cmb = 280, 175
        else:
            sisa = max(230, batas_kanan - x_cur - w_lbl_c - g_li - (g_ig + w_lbl_g + g_lc + g_cb + w_btn))
            w_inp = max(145, int(sisa * 0.58))
            w_cmb = max(105, sisa - w_inp)

        for widget, lebar, gap, align in [
            (self._lbl_cari_ruang, w_lbl_c, g_li, Qt.AlignLeft | Qt.AlignVCenter),
            (self.inp_cari, w_inp, g_ig, None),
            (self._lbl_gedung, w_lbl_g, g_lc, Qt.AlignLeft | Qt.AlignVCenter),
            (self.cmb_gedung, w_cmb, g_cb, None),
            (self._btn_cari, w_btn, 0, None),
        ]:
            if widget is not None:
                self._set_pos(widget, x_cur, y_baris, lebar, h_ctrl, align)
                x_cur += lebar + gap

    def _atur_kolom_normal(self):
        if self.tabel:
            for col, w in enumerate((42, 82, 155, 95, 78, 220, 96)):
                self.tabel.setColumnWidth(col, w)

    def _atur_kolom_maximize(self):
        if not self.tabel or not self.isMaximized():
            return
        w_area = self.tabel.viewport().width() or max(0, self.tabel.width() - 2)
        if w_area <= 0:
            return

        proporsi = (0.05, 0.10, 0.21, 0.12, 0.09, 0.31, 0.12)
        minimum = (45, 85, 160, 100, 80, 220, 100)
        lebar_kolom = [max(minimum[i], int(w_area * proporsi[i])) for i in range(7)]
        selisih = w_area - sum(lebar_kolom)

        if selisih < 0:
            kelebihan = abs(selisih)
            for col in (5, 2, 3, 6, 1, 4, 0):
                potong = min(kelebihan, max(0, lebar_kolom[col] - minimum[col]))
                lebar_kolom[col] -= potong
                kelebihan -= potong
                if kelebihan <= 0:
                    break
        elif selisih > 0:
            lebar_kolom[5] += selisih

        for col, w in enumerate(lebar_kolom):
            self.tabel.setColumnWidth(col, max(1, w))

    def _rapikan_lbl_bmn(self, maximized):
        lbl = self._lbl_bmn
        if not lbl or lbl not in self._geo_awal:
            return
        g_awal = self._geo_awal[lbl]
        if not maximized:
            return self._set_pos(lbl, g_awal.x(), g_awal.y(), g_awal.width(), g_awal.height())

        parent_lbl = lbl.parentWidget()
        central = self.centralWidget() if isinstance(self, QMainWindow) else self
        if parent_lbl and central:
            w_lbl = max(lbl.width(), lbl.sizeHint().width(), 150)
            h_lbl = max(g_awal.height(), lbl.height(), 24)
            pos = central.mapTo(parent_lbl, QPoint(max(16, central.width() - w_lbl - 24), max(8, g_awal.y())))
            self._set_pos(lbl, pos.x(), pos.y(), w_lbl, h_lbl, Qt.AlignRight | Qt.AlignVCenter)

    def _load_filter_gedung(self):
        if not isinstance(self.cmb_gedung, QComboBox):
            return
        prev = self.cmb_gedung.currentData()
        self.cmb_gedung.blockSignals(True)
        self.cmb_gedung.clear()
        self.cmb_gedung.addItem("Semua Gedung", None)
        try:
            for g in _ambil_daftar_gedung():
                self.cmb_gedung.addItem(g, g)
        except Exception as e:
            QMessageBox.warning(self, "Error Database", f"Gagal memuat filter lokasi_gedung:\n{e}")
        if prev and (idx := self.cmb_gedung.findData(prev)) >= 0:
            self.cmb_gedung.setCurrentIndex(idx)
        self.cmb_gedung.blockSignals(False)

    def load_data(self):
        keyword = self.inp_cari.text().strip() if self.inp_cari else ""
        gedung = self.cmb_gedung.currentData() if isinstance(self.cmb_gedung, QComboBox) else None

        conn = get_db_connection()
        cursor = conn.cursor()
        sql = "SELECT id_ruang, kode_ruang, nama_ruang, lokasi_gedung, kapasitas, fasilitas, status_ruang FROM ruang WHERE 1=1"
        params = []
        if gedung:
            sql += " AND lokasi_gedung = %s"
            params.append(gedung)
        if keyword:
            sql += " AND (kode_ruang LIKE %s OR nama_ruang LIKE %s OR lokasi_gedung LIKE %s OR fasilitas LIKE %s OR status_ruang LIKE %s)"
            params.extend([f"%{keyword}%"] * 5)
        sql += " ORDER BY id_ruang ASC"

        cursor.execute(sql, tuple(params))
        rows = cursor.fetchall() or []
        conn.close()

        if not self.tabel:
            return

        self.tabel.setUpdatesEnabled(False)
        self.tabel.setRowCount(len(rows))
        for idx, row in enumerate(rows):
            vals = [str(row[0]), row[1], row[2], row[3], f"{row[4]} Org", row[5] or "-", row[6]]
            for col, val in enumerate(vals):
                item = QTableWidgetItem(str(val))
                item.setData(Qt.UserRole, row[0])
                if col in (0, 1, 3, 4, 6):
                    item.setTextAlignment(Qt.AlignCenter)
                self.tabel.setItem(idx, col, item)
            self.tabel.setRowHeight(idx, TINGGI_BARIS_NORMAL)

        self.tabel.setUpdatesEnabled(True)
        self.tabel.viewport().update()
        if self.isMaximized():
            QTimer.singleShot(0, self._atur_kolom_maximize)
        else:
            self._atur_kolom_normal()

    def tambah_ruang(self):
        if _DialogTambahRuangBMN(parent=self).exec_() == QDialog.Accepted:
            self._load_filter_gedung()
            self.load_data()

    def ubah_ruang(self):
        if not self.tabel or self.tabel.currentRow() < 0:
            return QMessageBox.warning(self, "Pilih Ruang", "Pilih baris ruang yang ingin diubah terlebih dahulu!")
        id_ruang = self.tabel.item(self.tabel.currentRow(), 0).data(Qt.UserRole)
        if _DialogUbahRuangBMN(id_ruang, parent=self).exec_() == QDialog.Accepted:
            self._load_filter_gedung()
            self.load_data()

    def hapus_ruang(self):
        if not self.tabel or self.tabel.currentRow() < 0:
            return QMessageBox.warning(self, "Pilih Ruang", "Pilih baris ruang yang ingin dihapus terlebih dahulu!")

        row_idx = self.tabel.currentRow()
        id_ruang = self.tabel.item(row_idx, 0).data(Qt.UserRole)
        nama_ruang = f"{self.tabel.item(row_idx, 1).text()} - {self.tabel.item(row_idx, 2).text()}"

        if QMessageBox.question(self, "Konfirmasi Hapus", f"Hapus ruangan {nama_ruang}?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM ruang WHERE id_ruang = %s", (id_ruang,))
            conn.commit()
            conn.close()
            QMessageBox.information(self, "Berhasil", "Ruangan berhasil dihapus.")
            self._load_filter_gedung()
            self.load_data()
        except Exception as e:
            if "1451" in str(e):
                nonaktif = QMessageBox.question(
                    self, "Ruang Memiliki Riwayat",
                    f"Ruangan {nama_ruang} tidak bisa dihapus permanen karena sudah memiliki riwayat peminjaman.\n\n"
                    "Ubah status ruangan menjadi 'Tidak Tersedia' agar tidak bisa dipinjam lagi?",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
                )
                if nonaktif == QMessageBox.Yes:
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute("UPDATE ruang SET status_ruang = 'Tidak Tersedia' WHERE id_ruang = %s", (id_ruang,))
                    conn.commit()
                    conn.close()
                    QMessageBox.information(self, "Berhasil", "Status ruangan diubah menjadi 'Tidak Tersedia'.")
                    self.load_data()
            else:
                QMessageBox.warning(self, "Gagal Hapus", f"Gagal menghapus ruangan:\n{e}")

    def _pindah_halaman(self, controller_cls):
        try:
            sedang_max = self.isMaximized()
            geo_norm = self.normalGeometry()
            self.win = controller_cls(self.user)

            if sedang_max:
                self.win.showMaximized()
                for delay in (0, 80, 180):
                    for m in ("_atur_responsif_max", "_sesuaikan_tabel_maximize", "_perbarui_layout_tabel"):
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
            QMessageBox.warning(self, "Gagal Membuka Halaman", str(e))

    def buka_dashboard(self):
        from controller.dashboard_bmn import DashboardBMNController
        self._pindah_halaman(DashboardBMNController)

    def buka_kelola_pengajuan(self):
        from controller.bmn_kelola_pengajuan import BmnKelolaPengajuanController
        self._pindah_halaman(BmnKelolaPengajuanController)

    def buka_riwayat_bmn(self):
        from controller.bmn_riwayat_peminjaman import RiwayatPeminjamanBMNController
        self._pindah_halaman(RiwayatPeminjamanBMNController)

    def buka_profil(self):
        from controller.bmn_lihat_profil import BmnLihatProfilController
        self._pindah_halaman(BmnLihatProfilController)

    def logout(self):
        if QMessageBox.question(self, "Konfirmasi Logout", "Apakah Anda yakin ingin keluar dari sistem?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            from controller.login import LoginController
            self.win = LoginController()
            self.win.show()
            self.close()

    def _atur_responsif_max(self):
        self._sesuaikan_tabel_maximize()

    def _sesuaikan_tabel_maximize(self):
        tabel = self.tabel
        central = self.centralWidget() if isinstance(self, QMainWindow) else self
        if not tabel or not central:
            return

        is_max = self.isMaximized()
        if is_max:
            QApplication.processEvents()
            if central.layout() is None and self.screen():
                avail = self.screen().availableGeometry()
                tw, th = max(self.width(), avail.width()), max(self.height(), avail.height())
                if tw > central.width() and th > central.height():
                    central.resize(tw, th)

        kanan_nav = self._rapikan_navigasi_sidebar(is_max)
        self._rapikan_lbl_bmn(is_max)
        y_filter = self._rapikan_label_konten(is_max, kanan_nav)
        self._rapikan_baris_filter(is_max, kanan_nav, y_filter)

        if not is_max:
            pos_x = kanan_nav + 16
            w_norm = max(300, central.width() - pos_x - 16)
            y_tambah = (y_filter + 38) if y_filter is not None else 148

            if self._tombol_tambah:
                gt = self._geo_awal.get(self._tombol_tambah, self._tombol_tambah.geometry())
                wt = min(gt.width(), max(150, w_norm))
                self._set_pos(self._tombol_tambah, pos_x + max(0, w_norm - wt), y_tambah, wt, gt.height() or 30)

            if self.tabel in self._geo_awal:
                gtbl = self._geo_awal[self.tabel]
                y_tbl = y_tambah + ((self._tombol_tambah.height() + 8) if self._tombol_tambah else 0)
                h_tbl = max(140, min(gtbl.height(), central.height() - y_tbl - 58))
                self._set_pos(tabel, pos_x, y_tbl, w_norm, h_tbl)

                y_aksi = y_tbl + h_tbl + 10
                if self._tombol_ubah and self._tombol_hapus:
                    gu = self._geo_awal.get(self._tombol_ubah, self._tombol_ubah.geometry())
                    gh = self._geo_awal.get(self._tombol_hapus, self._tombol_hapus.geometry())
                    wu, hu = gu.width() or 115, gu.height() or 30
                    wh, hh = gh.width() or 115, gh.height() or 30
                    xu = pos_x + max(0, (w_norm - (wu + wh + 24)) // 2)
                    self._set_pos(self._tombol_ubah, xu, y_aksi, wu, hu)
                    self._set_pos(self._tombol_hapus, xu + wu + 24, y_aksi, wh, hh)

            for r in range(tabel.rowCount()):
                tabel.setRowHeight(r, TINGGI_BARIS_NORMAL)
            return self._atur_kolom_normal()

        pos_x = kanan_nav + 20
        pos_y = max(190, (y_filter + 44) if y_filter is not None else 190)
        w_tbl = max(300, central.width() - pos_x - 20)
        h_tbl = max(180, central.height() - pos_y - 95)
        tabel.setGeometry(pos_x, pos_y, w_tbl, h_tbl)

        for r in range(tabel.rowCount()):
            tabel.setRowHeight(r, TINGGI_BARIS_NORMAL)

        if self._tombol_tambah:
            self._tombol_tambah.move(pos_x + w_tbl - self._tombol_tambah.width(), 140)
        if self._tombol_ubah and self._tombol_hapus:
            wu, wh = self._tombol_ubah.width(), self._tombol_hapus.width()
            xu = pos_x + (w_tbl - (wu + wh + 30)) // 2
            self._tombol_ubah.move(xu, pos_y + h_tbl + 15)
            self._tombol_hapus.move(xu + wu + 30, pos_y + h_tbl + 15)

        QTimer.singleShot(0, self._atur_kolom_maximize)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._sesuaikan_tabel_maximize()
        if self.isMaximized():
            QTimer.singleShot(50, self._sesuaikan_tabel_maximize)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange:
            self._sesuaikan_tabel_maximize()
            if self.isMaximized():
                for d in (0, 100):
                    QTimer.singleShot(d, self._sesuaikan_tabel_maximize)