from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QDialog, QMessageBox, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QLineEdit,
    QComboBox, QSpinBox, QTextEdit, QPushButton, QLabel, QAction,
    QApplication
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt, QTimer, QEvent, QPoint, QSize

import ui.kelola_data_ruang_BMN as _ui_form
import ui.tambah_ruang_BMN as _ui_tambah_ruang
import ui.ubah_data_ruang_BMN as _ui_ubah_ruang

from model.connectiondb import get_db_connection


_ui_name = [n for n in dir(_ui_form) if n.startswith("Ui_")][0]
_UiClass = getattr(_ui_form, _ui_name)
_BaseClass = QMainWindow if _ui_name == "Ui_MainWindow" else QWidget

TINGGI_BARIS_NORMAL = 36


def _ambil_daftar_gedung():
    """Mengambil seluruh nama_gedung dari tabel lokasi_gedung."""
    conn = None
    cursor = None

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
            for r in rows
            if (r["nama_gedung"] if isinstance(r, dict) else r[0])
        ]

    finally:
        if cursor is not None:
            cursor.close()

        if conn is not None:
            conn.close()


class _DialogTambahRuangBMN(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)

        ui_cls = getattr(
            _ui_tambah_ruang,
            [n for n in dir(_ui_tambah_ruang) if n.startswith("Ui_")][0]
        )

        self.ui = ui_cls()
        self.ui.setupUi(self)

        self.inputs = self.findChildren(QLineEdit)
        self.spins = self.findChildren(QSpinBox)
        self.texts = self.findChildren(QTextEdit)

        self.cmb_gedung = getattr(self.ui, "comboBox", None)

        if isinstance(self.cmb_gedung, QComboBox):
            self.cmb_gedung.clear()

            try:
                gedung_db = _ambil_daftar_gedung()

                self.cmb_gedung.addItems(
                    gedung_db if gedung_db else ["-- Data Gedung Kosong --"]
                )

            except Exception as e:
                QMessageBox.warning(
                    self,
                    "Error Database",
                    f"Gagal memuat data lokasi_gedung:\n{e}"
                )

        self.cmb_status = getattr(self.ui, "comboBox_2", None)

        if isinstance(self.cmb_status, QComboBox):
            self.cmb_status.clear()
            self.cmb_status.addItems(
                ["Tersedia", "Perbaikan", "Tidak Tersedia"]
            )

        for btn in self.findChildren(QPushButton):
            teks = btn.text().lower()

            if any(k in teks for k in ("simpan", "tambah", "save", "ok")):
                btn.clicked.connect(self.simpan)

            elif any(k in teks for k in ("batal", "tutup", "cancel")):
                btn.clicked.connect(self.reject)

    def simpan(self):
        kode = self.inputs[0].text().strip() if len(self.inputs) > 0 else ""
        nama = self.inputs[1].text().strip() if len(self.inputs) > 1 else ""

        gedung = (
            self.cmb_gedung.currentText().strip()
            if isinstance(self.cmb_gedung, QComboBox)
            else self.inputs[2].text().strip()
            if len(self.inputs) > 2
            else ""
        )

        kapasitas = (
            self.spins[0].value()
            if self.spins
            else int(self.inputs[2].text().strip() or 30)
            if len(self.inputs) > 2
            and self.inputs[2].text().strip().isdigit()
            else 30
        )

        fasilitas = (
            self.texts[0].toPlainText().strip()
            if self.texts
            else self.inputs[-1].text().strip()
            if len(self.inputs) > 2
            else "-"
        )

        status = (
            self.cmb_status.currentText()
            if isinstance(self.cmb_status, QComboBox)
            else "Tersedia"
        )

        if (
            not kode
            or not nama
            or not gedung
            or gedung == "-- Data Gedung Kosong --"
        ):
            QMessageBox.warning(
                self,
                "Validasi",
                "Kode ruang, nama ruang, dan lokasi gedung wajib diisi!"
            )
            return

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                INSERT INTO ruang
                (
                    kode_ruang,
                    nama_ruang,
                    lokasi_gedung,
                    kapasitas,
                    fasilitas,
                    status_ruang
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    kode,
                    nama,
                    gedung,
                    kapasitas,
                    fasilitas or "-",
                    status
                )
            )

            conn.commit()
            conn.close()

            QMessageBox.information(
                self,
                "Berhasil",
                "Data ruang baru berhasil ditambahkan."
            )

            self.accept()

        except Exception as e:
            QMessageBox.critical(
                self,
                "Error Database",
                f"Gagal menambah ruang:\n{e}"
            )


class _DialogUbahRuangBMN(QDialog):
    def __init__(self, id_ruang, parent=None):
        super().__init__(parent)

        self.id_ruang = id_ruang

        ui_cls = getattr(
            _ui_ubah_ruang,
            [n for n in dir(_ui_ubah_ruang) if n.startswith("Ui_")][0]
        )

        self.ui = ui_cls()
        self.ui.setupUi(self)

        self.inputs = self.findChildren(QLineEdit)
        self.spins = self.findChildren(QSpinBox)
        self.texts = self.findChildren(QTextEdit)

        self.cmb_gedung = getattr(self.ui, "comboBox", None)

        if isinstance(self.cmb_gedung, QComboBox):
            self.cmb_gedung.clear()

            try:
                gedung_db = _ambil_daftar_gedung()

                self.cmb_gedung.addItems(
                    gedung_db if gedung_db else ["-- Data Gedung Kosong --"]
                )

            except Exception as e:
                QMessageBox.warning(
                    self,
                    "Error Database",
                    f"Gagal memuat data lokasi_gedung:\n{e}"
                )

        self.cmb_status = getattr(self.ui, "comboBox_2", None)

        if isinstance(self.cmb_status, QComboBox):
            self.cmb_status.clear()
            self.cmb_status.addItems(
                ["Tersedia", "Perbaikan", "Tidak Tersedia"]
            )

        for btn in self.findChildren(QPushButton):
            teks = btn.text().lower()

            if any(k in teks for k in ("simpan", "ubah", "update", "save", "ok")):
                btn.clicked.connect(self.simpan)

            elif any(k in teks for k in ("batal", "tutup", "cancel")):
                btn.clicked.connect(self.reject)

        self._load_detail()

    def _load_detail(self):
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT
                kode_ruang,
                nama_ruang,
                lokasi_gedung,
                kapasitas,
                fasilitas,
                status_ruang
            FROM ruang
            WHERE id_ruang = %s
            """,
            (self.id_ruang,)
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
            idx_g = self.cmb_gedung.findText(row[2] or "")

            if idx_g >= 0:
                self.cmb_gedung.setCurrentIndex(idx_g)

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
        kode = self.inputs[0].text().strip() if len(self.inputs) > 0 else ""
        nama = self.inputs[1].text().strip() if len(self.inputs) > 1 else ""

        gedung = (
            self.cmb_gedung.currentText().strip()
            if isinstance(self.cmb_gedung, QComboBox)
            else self.inputs[2].text().strip()
            if len(self.inputs) > 2
            else ""
        )

        kapasitas = (
            self.spins[0].value()
            if self.spins
            else int(self.inputs[2].text().strip() or 30)
            if len(self.inputs) > 2
            and self.inputs[2].text().strip().isdigit()
            else 30
        )

        fasilitas = (
            self.texts[0].toPlainText().strip()
            if self.texts
            else self.inputs[-1].text().strip()
            if len(self.inputs) > 2
            else "-"
        )

        status = (
            self.cmb_status.currentText()
            if isinstance(self.cmb_status, QComboBox)
            else "Tersedia"
        )

        if (
            not kode
            or not nama
            or not gedung
            or gedung == "-- Data Gedung Kosong --"
        ):
            QMessageBox.warning(
                self,
                "Validasi",
                "Kode ruang, nama ruang, dan lokasi gedung wajib diisi!"
            )
            return

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                UPDATE ruang
                SET
                    kode_ruang = %s,
                    nama_ruang = %s,
                    lokasi_gedung = %s,
                    kapasitas = %s,
                    fasilitas = %s,
                    status_ruang = %s
                WHERE id_ruang = %s
                """,
                (
                    kode,
                    nama,
                    gedung,
                    kapasitas,
                    fasilitas or "-",
                    status,
                    self.id_ruang
                )
            )

            conn.commit()
            conn.close()

            QMessageBox.information(
                self,
                "Berhasil",
                "Data ruang berhasil diperbarui."
            )

            self.accept()

        except Exception as e:
            QMessageBox.critical(
                self,
                "Error Database",
                f"Gagal mengubah data ruang:\n{e}"
            )


class BmnKelolaRuangController(_BaseClass):
    def __init__(self, user_data):
        super().__init__()

        self.ui = _UiClass()
        self.ui.setupUi(self)

        self.user = user_data or {}
        self.win = None

        self._geometry_tabel_awal = None
        self._geometry_tombol_awal = {}
        self._geometry_filter_awal = {}
        self._geometry_nav_awal = {}
        self._font_nav_awal = {}
        self._geometry_label_konten_awal = {}
        self._lbl_bmn = None
        self._geometry_lbl_bmn_awal = None
        self._btn_cari = None
        self._tombol_tambah = None
        self._tombol_ubah = None
        self._tombol_hapus = None
        self._sidebar_buttons = []
        self._label_konten = []

        tabel_awal = self.findChild(QTableWidget, "tableWidget")

        if tabel_awal is not None:
            self._geometry_tabel_awal = tabel_awal.geometry()

        kandidat_nav = []
        for nama_btn in (
            "pushButton",
            "pushButton_2",
            "pushButton_3",
            "pushButton_4",
            "pushButton_5",
            "pushButton_6",
        ):
            obj_btn = getattr(self.ui, nama_btn, None)
            if isinstance(obj_btn, QPushButton) and obj_btn not in kandidat_nav:
                kandidat_nav.append(obj_btn)

        if not kandidat_nav:
            for tombol in self.findChildren(QPushButton):
                teks_nav = tombol.text().lower().strip()
                if any(
                    k in teks_nav
                    for k in ("dashboard", "kelola ruang", "verifikasi", "ajuan", "pengajuan", "riwayat", "logout")
                ):
                    kandidat_nav.append(tombol)

        self._sidebar_buttons = kandidat_nav
        for btn_nav in self._sidebar_buttons:
            self._geometry_nav_awal[btn_nav] = btn_nav.geometry()
            self._font_nav_awal[btn_nav] = QFont(btn_nav.font())

        for tombol in self.findChildren(QPushButton):
            teks = tombol.text().lower().strip()

            if "cari" in teks and self._btn_cari is None:
                self._btn_cari = tombol

            if "tambah ruang baru" in teks and self._tombol_tambah is None:
                self._tombol_tambah = tombol
                self._geometry_tombol_awal[tombol] = tombol.geometry()

            elif ("ubah ruang" in teks or "edit ruang" in teks) and self._tombol_ubah is None:
                self._tombol_ubah = tombol
                self._geometry_tombol_awal[tombol] = tombol.geometry()

            elif "hapus ruang" in teks and self._tombol_hapus is None:
                self._tombol_hapus = tombol
                self._geometry_tombol_awal[tombol] = tombol.geometry()

        nama_bmn = self.user.get("nama", "Petugas BMN")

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
                lbl.setText(f"BMN: {nama_bmn}")
                self._lbl_bmn = lbl
                self._geometry_lbl_bmn_awal = lbl.geometry()
                break

        daftar_inp = self.findChildren(QLineEdit)

        self.inp_cari = daftar_inp[0] if daftar_inp else None

        if self.inp_cari:
            self.inp_cari.setPlaceholderText(
                "Cari kode / nama ruang / fasilitas..."
            )

            self.inp_cari.returnPressed.connect(self.load_data)

        self.cmb_gedung = getattr(self.ui, "comboBox", None)

        if isinstance(self.cmb_gedung, QComboBox):
            self._load_filter_gedung()
            self.cmb_gedung.currentIndexChanged.connect(self.load_data)

        self._lbl_cari_ruang = None
        self._lbl_gedung = None

        for lbl in self.findChildren(QLabel):
            teks_lbl = lbl.text().lower().replace(":", "").strip()
            if "cari ruang" in teks_lbl and self._lbl_cari_ruang is None:
                self._lbl_cari_ruang = lbl
            elif teks_lbl == "gedung" and self._lbl_gedung is None:
                self._lbl_gedung = lbl

            if lbl is not self._lbl_bmn and lbl.geometry().y() >= 55:
                self._label_konten.append(lbl)
                self._geometry_label_konten_awal[lbl] = lbl.geometry()

        for widget_filter in (
            self._lbl_cari_ruang,
            self.inp_cari,
            self._lbl_gedung,
            self.cmb_gedung,
            self._btn_cari,
        ):
            if widget_filter is not None:
                self._geometry_filter_awal[widget_filter] = widget_filter.geometry()

        daftar_tbl = self.findChildren(QTableWidget)

        self.tabel = daftar_tbl[0] if daftar_tbl else None

        if self.tabel:
            self._setup_table_style()
            self.tabel.setColumnCount(7)

            self.tabel.setHorizontalHeaderLabels([
                "ID",
                "Kode Ruang",
                "Nama Ruang",
                "Gedung",
                "Kapasitas",
                "Fasilitas",
                "Status"
            ])

            header = self.tabel.horizontalHeader()
            for kolom in range(7):
                header.setSectionResizeMode(
                    kolom, QHeaderView.Fixed
                )
            header.setStretchLastSection(False)
            header.setMinimumHeight(34)
            header.setDefaultAlignment(Qt.AlignCenter)

            v_header = self.tabel.verticalHeader()
            v_header.setVisible(False)
            v_header.setSectionResizeMode(QHeaderView.Fixed)
            v_header.setDefaultSectionSize(TINGGI_BARIS_NORMAL)
            v_header.setMinimumSectionSize(TINGGI_BARIS_NORMAL)
            v_header.setMaximumSectionSize(TINGGI_BARIS_NORMAL)

            self.tabel.setWordWrap(False)
            self.tabel.setAlternatingRowColors(True)
            self.tabel.setShowGrid(True)

            self.tabel.setSelectionBehavior(
                QAbstractItemView.SelectRows
            )

            self.tabel.setSelectionMode(
                QAbstractItemView.SingleSelection
            )

            self.tabel.setEditTriggers(
                QAbstractItemView.NoEditTriggers
            )

            self._atur_kolom_normal()

            self.tabel.doubleClicked.connect(self.ubah_ruang)

        for btn in self.findChildren(QPushButton):
            teks = btn.text().lower()

            if "dashboard" in teks:
                btn.clicked.connect(self.buka_dashboard)

            elif "kelola ruang" in teks:
                btn.clicked.connect(self.load_data)

            elif (
                "verifikasi" in teks
                or "ajuan" in teks
                or "pengajuan" in teks
            ):
                btn.clicked.connect(self.buka_kelola_pengajuan)

            elif "riwayat" in teks:
                btn.clicked.connect(self.buka_riwayat_bmn)

            elif "profil" in teks:
                btn.clicked.connect(self.buka_profil)

            elif "logout" in teks:
                btn.clicked.connect(self.logout)

            elif "cari" in teks:
                btn.clicked.connect(self.load_data)

            elif "tambah" in teks:
                btn.clicked.connect(self.tambah_ruang)

            elif "ubah" in teks or "edit" in teks:
                btn.clicked.connect(self.ubah_ruang)

            elif "hapus" in teks:
                btn.clicked.connect(self.hapus_ruang)

        self._setup_menubar()
        kanan_nav = self._rapikan_navigasi_sidebar(False)
        y_filter = self._rapikan_label_konten(False, kanan_nav)
        self._rapikan_baris_filter(False, kanan_nav, y_filter)
        self.load_data()

        QTimer.singleShot(0, self._sesuaikan_tabel_maximize)
        QTimer.singleShot(80, self._sesuaikan_tabel_maximize)
        QTimer.singleShot(180, self._sesuaikan_tabel_maximize)

    def _rapikan_navigasi_sidebar(self, maximized):
        if not self._sidebar_buttons:
            return 160

        lebar_sidebar = 200 if maximized else 155
        tinggi_btn = 42 if maximized else 36
        jarak_btn = 14 if maximized else 12
        font_pt = 11.0 if maximized else 9.5
        icon_size = 18 if maximized else 15

        pertama = self._sidebar_buttons[0]
        geo_awal = self._geometry_nav_awal.get(pertama, pertama.geometry())
        x_sidebar = max(16, min(geo_awal.x(), 20))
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

    def _rapikan_label_konten(self, maximized, kanan_sidebar):
        x_konten = kanan_sidebar + (20 if maximized else 16)
        y_judul_terendah = None

        for lbl in self._label_konten:
            if lbl in (self._lbl_cari_ruang, self._lbl_gedung):
                continue
            geo_awal = self._geometry_label_konten_awal.get(lbl, lbl.geometry())
            lebar_lbl = max(geo_awal.width(), lbl.sizeHint().width(), 220)
            tinggi_lbl = max(geo_awal.height(), 20)
            lbl.setGeometry(x_konten, geo_awal.y(), lebar_lbl, tinggi_lbl)
            lbl.raise_()

            bawah = geo_awal.y() + tinggi_lbl
            if y_judul_terendah is None or bawah > y_judul_terendah:
                y_judul_terendah = bawah

        return (y_judul_terendah + 8) if y_judul_terendah is not None else None

    def _rapikan_baris_filter(self, maximized, kanan_sidebar=None, y_minimum=None):
        ref_geo = None
        for w in (
            self._lbl_cari_ruang,
            self.inp_cari,
            self._lbl_gedung,
            self.cmb_gedung,
            self._btn_cari,
        ):
            if w is not None and w in self._geometry_filter_awal:
                ref_geo = self._geometry_filter_awal[w]
                break

        if ref_geo is None:
            return

        central = self.centralWidget() if isinstance(self, QMainWindow) else self
        lebar_central = central.width() if central is not None else self.width()

        tinggi_kontrol = 36 if maximized else 30
        y_baris = max(ref_geo.y(), y_minimum) if y_minimum is not None else ref_geo.y()
        x_cursor = (kanan_sidebar + (20 if maximized else 16)) if kanan_sidebar is not None else max(180, ref_geo.x())
        batas_kanan = max(x_cursor + 420, lebar_central - (20 if maximized else 16))

        lebar_lbl_cari = 98 if maximized else 82
        gap_lbl_inp = 10 if maximized else 6
        gap_inp_gedung = 22 if maximized else 12
        lebar_lbl_gedung = 66 if maximized else 52
        gap_lbl_cmb = 8 if maximized else 6
        lebar_btn_cari = 104 if maximized else 66
        gap_cmb_btn = 14 if maximized else 8

        lebar_tetap_kanan = (
            gap_inp_gedung
            + lebar_lbl_gedung
            + gap_lbl_cmb
            + gap_cmb_btn
            + lebar_btn_cari
        )

        if maximized:
            lebar_inp = 280
            lebar_cmb = 175
        else:
            sisa_dinamis = max(230, batas_kanan - x_cursor - lebar_lbl_cari - gap_lbl_inp - lebar_tetap_kanan)
            lebar_inp = max(145, int(sisa_dinamis * 0.58))
            lebar_cmb = max(105, sisa_dinamis - lebar_inp)

        if self._lbl_cari_ruang is not None:
            self._lbl_cari_ruang.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self._lbl_cari_ruang.setGeometry(x_cursor, y_baris, lebar_lbl_cari, tinggi_kontrol)
            self._lbl_cari_ruang.raise_()
            x_cursor += lebar_lbl_cari + gap_lbl_inp

        if self.inp_cari is not None:
            self.inp_cari.setGeometry(x_cursor, y_baris, lebar_inp, tinggi_kontrol)
            self.inp_cari.raise_()
            x_cursor += lebar_inp + gap_inp_gedung

        if self._lbl_gedung is not None:
            self._lbl_gedung.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self._lbl_gedung.setGeometry(x_cursor, y_baris, lebar_lbl_gedung, tinggi_kontrol)
            self._lbl_gedung.raise_()
            x_cursor += lebar_lbl_gedung + gap_lbl_cmb

        if self.cmb_gedung is not None:
            self.cmb_gedung.setGeometry(x_cursor, y_baris, lebar_cmb, tinggi_kontrol)
            self.cmb_gedung.raise_()
            x_cursor += lebar_cmb + gap_cmb_btn

        if self._btn_cari is not None:
            self._btn_cari.setGeometry(x_cursor, y_baris, lebar_btn_cari, tinggi_kontrol)
            self._btn_cari.raise_()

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

    def _atur_kolom_normal(self):
        if not self.tabel:
            return

        lebar_normal = [
            42,   # ID
            82,   # Kode Ruang
            155,  # Nama Ruang
            95,   # Gedung
            78,   # Kapasitas
            220,  # Fasilitas
            96,   # Status
        ]

        for kolom, lebar in enumerate(lebar_normal):
            self.tabel.setColumnWidth(kolom, lebar)

    def _atur_kolom_maximize(self):
        if not self.tabel or not self.isMaximized():
            return

        lebar_area = self.tabel.viewport().width()
        if lebar_area <= 0:
            lebar_area = max(0, self.tabel.width() - 2)
        if lebar_area <= 0:
            return

        proporsi = [0.05, 0.10, 0.21, 0.12, 0.09, 0.31, 0.12]
        minimum = [45, 85, 160, 100, 80, 220, 100]

        lebar_kolom = [
            max(minimum[i], int(lebar_area * proporsi[i]))
            for i in range(7)
        ]
        selisih = lebar_area - sum(lebar_kolom)

        if selisih < 0:
            kelebihan = abs(selisih)
            for kolom in (5, 2, 3, 6, 1, 4, 0):
                bisa_kurang = max(0, lebar_kolom[kolom] - minimum[kolom])
                potong = min(kelebihan, bisa_kurang)
                lebar_kolom[kolom] -= potong
                kelebihan -= potong
                if kelebihan <= 0:
                    break
        elif selisih > 0:
            lebar_kolom[5] += selisih

        for kolom, lebar in enumerate(lebar_kolom):
            self.tabel.setColumnWidth(kolom, max(1, lebar))

    def _rapikan_lbl_bmn(self, maximized):
        lbl = self._lbl_bmn
        if not isinstance(lbl, QLabel) or self._geometry_lbl_bmn_awal is None:
            return

        if not maximized:
            lbl.setGeometry(self._geometry_lbl_bmn_awal)
            lbl.raise_()
            return

        parent_lbl = lbl.parentWidget()
        central = self.centralWidget() if isinstance(self, QMainWindow) else self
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

    def _setup_menubar(self):
        for act in self.findChildren(QAction):
            teks = act.text().lower().replace("&", "").strip()

            if "dashboard" in teks:
                act.triggered.connect(self.buka_dashboard)

            elif "kelola ruang" in teks:
                act.triggered.connect(self.load_data)

            elif (
                "verifikasi" in teks
                or "ajuan" in teks
                or "pengajuan" in teks
            ):
                act.triggered.connect(self.buka_kelola_pengajuan)

            elif "riwayat" in teks:
                act.triggered.connect(self.buka_riwayat_bmn)

            elif "profil" in teks:
                act.triggered.connect(self.buka_profil)

            elif "logout" in teks or "keluar" in teks:
                act.triggered.connect(self.logout)

    def _load_filter_gedung(self):
        if not isinstance(self.cmb_gedung, QComboBox):
            return

        pilihan_sebelumnya = self.cmb_gedung.currentData()

        self.cmb_gedung.blockSignals(True)
        self.cmb_gedung.clear()
        self.cmb_gedung.addItem("Semua Gedung", None)

        try:
            for gedung in _ambil_daftar_gedung():
                self.cmb_gedung.addItem(gedung, gedung)

        except Exception as e:
            QMessageBox.warning(
                self,
                "Error Database",
                f"Gagal memuat filter lokasi_gedung:\n{e}"
            )

        if pilihan_sebelumnya:
            idx = self.cmb_gedung.findData(pilihan_sebelumnya)

            if idx >= 0:
                self.cmb_gedung.setCurrentIndex(idx)

        self.cmb_gedung.blockSignals(False)

    def load_data(self):
        keyword = (
            self.inp_cari.text().strip()
            if self.inp_cari else ""
        )

        gedung = (
            self.cmb_gedung.currentData()
            if isinstance(self.cmb_gedung, QComboBox)
            else None
        )

        conn = get_db_connection()
        cursor = conn.cursor()

        sql = """
            SELECT
                id_ruang,
                kode_ruang,
                nama_ruang,
                lokasi_gedung,
                kapasitas,
                fasilitas,
                status_ruang
            FROM ruang
            WHERE 1=1
        """

        params = []

        if gedung:
            sql += " AND lokasi_gedung = %s"
            params.append(gedung)

        if keyword:
            sql += """
                AND (
                    kode_ruang LIKE %s
                    OR nama_ruang LIKE %s
                    OR lokasi_gedung LIKE %s
                    OR fasilitas LIKE %s
                    OR status_ruang LIKE %s
                )
            """

            kw = f"%{keyword}%"
            params.extend([kw, kw, kw, kw, kw])

        sql += " ORDER BY id_ruang ASC"

        cursor.execute(sql, tuple(params))
        rows = cursor.fetchall() or []

        conn.close()

        if not self.tabel:
            return

        self.tabel.setUpdatesEnabled(False)
        self.tabel.setRowCount(len(rows))

        for idx, row in enumerate(rows):
            items = [
                str(row[0]),
                row[1],
                row[2],
                row[3],
                f"{row[4]} Org",
                row[5] or "-",
                row[6]
            ]

            for col, val in enumerate(items):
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
        dialog = _DialogTambahRuangBMN(parent=self)

        if dialog.exec_() == QDialog.Accepted:
            self._load_filter_gedung()
            self.load_data()

    def ubah_ruang(self):
        if not self.tabel or self.tabel.currentRow() < 0:
            QMessageBox.warning(
                self,
                "Pilih Ruang",
                "Pilih baris ruang yang ingin diubah terlebih dahulu!"
            )
            return

        id_ruang = self.tabel.item(
            self.tabel.currentRow(), 0
        ).data(Qt.UserRole)

        dialog = _DialogUbahRuangBMN(
            id_ruang,
            parent=self
        )

        if dialog.exec_() == QDialog.Accepted:
            self._load_filter_gedung()
            self.load_data()

    def hapus_ruang(self):
        if not self.tabel or self.tabel.currentRow() < 0:
            QMessageBox.warning(
                self,
                "Pilih Ruang",
                "Pilih baris ruang yang ingin dihapus terlebih dahulu!"
            )
            return

        row_idx = self.tabel.currentRow()

        id_ruang = self.tabel.item(
            row_idx, 0
        ).data(Qt.UserRole)

        nama_ruang = (
            f"{self.tabel.item(row_idx, 1).text()} - "
            f"{self.tabel.item(row_idx, 2).text()}"
        )

        reply = QMessageBox.question(
            self,
            "Konfirmasi Hapus",
            f"Hapus ruangan {nama_ruang}?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            try:
                conn = get_db_connection()
                cursor = conn.cursor()

                cursor.execute(
                    "DELETE FROM ruang WHERE id_ruang = %s",
                    (id_ruang,)
                )

                conn.commit()
                conn.close()

                QMessageBox.information(
                    self,
                    "Berhasil",
                    "Ruangan berhasil dihapus."
                )

                self._load_filter_gedung()
                self.load_data()

            except Exception as e:
                if "1451" in str(e):
                    nonaktif = QMessageBox.question(
                        self,
                        "Ruang Memiliki Riwayat",
                        f"Ruangan {nama_ruang} tidak bisa dihapus permanen "
                        "karena sudah memiliki riwayat peminjaman.\n\n"
                        "Ubah status ruangan menjadi 'Tidak Tersedia' "
                        "agar tidak bisa dipinjam lagi?",
                        QMessageBox.Yes | QMessageBox.No,
                        QMessageBox.Yes
                    )

                    if nonaktif == QMessageBox.Yes:
                        conn = get_db_connection()
                        cursor = conn.cursor()

                        cursor.execute(
                            """
                            UPDATE ruang
                            SET status_ruang = 'Tidak Tersedia'
                            WHERE id_ruang = %s
                            """,
                            (id_ruang,)
                        )

                        conn.commit()
                        conn.close()

                        QMessageBox.information(
                            self,
                            "Berhasil",
                            "Status ruangan diubah menjadi 'Tidak Tersedia'."
                        )

                        self.load_data()

                else:
                    QMessageBox.warning(
                        self,
                        "Gagal Hapus",
                        f"Gagal menghapus ruangan:\n{e}"
                    )

    def _pindah_halaman(self, controller_baru):
        sedang_max = self.isMaximized()
        geometri_normal = self.normalGeometry()

        self.win = controller_baru

        if sedang_max:
            self.win.showMaximized()
            for delay in (0, 80, 180):
                if hasattr(self.win, "_atur_responsif_max"):
                    QTimer.singleShot(delay, self.win._atur_responsif_max)
                elif hasattr(self.win, "_sesuaikan_tabel_maximize"):
                    QTimer.singleShot(delay, self.win._sesuaikan_tabel_maximize)
                elif hasattr(self.win, "_perbarui_layout_tabel"):
                    QTimer.singleShot(delay, self.win._perbarui_layout_tabel)
        else:
            if geometri_normal.isValid() and not geometri_normal.isEmpty():
                self.win.setGeometry(geometri_normal)
            self.win.show()

        self.win.raise_()
        self.win.activateWindow()
        self.close()

    def buka_dashboard(self):
        from controller.dashboard_bmn import DashboardBMNController

        self._pindah_halaman(DashboardBMNController(self.user))

    def buka_kelola_pengajuan(self):
        from controller.bmn_kelola_pengajuan import BmnKelolaPengajuanController

        self._pindah_halaman(BmnKelolaPengajuanController(self.user))

    def buka_riwayat_bmn(self):
        from controller.bmn_riwayat_peminjaman import RiwayatPeminjamanBMNController

        self._pindah_halaman(RiwayatPeminjamanBMNController(self.user))

    def buka_profil(self):
        from controller.bmn_lihat_profil import BmnLihatProfilController

        self._pindah_halaman(BmnLihatProfilController(self.user))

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

    # ==========================================================
    # RESPONSIVE MAXIMIZE / NORMAL
    # ==========================================================

    def _atur_responsif_max(self):
        self._sesuaikan_tabel_maximize()

    def _sesuaikan_tabel_maximize(self):
        """
        Mengatur navigasi, label konten, filter, tabel, dan tombol saat maximize.
        Saat normal (minimize/restore), geometry kembali rapi di dalam jendela normal.
        """

        tabel = getattr(self, "tabel", None)
        central = self.centralWidget() if isinstance(self, QMainWindow) else self

        if tabel is None or central is None:
            return

        if not self.isMaximized():
            kanan_nav = self._rapikan_navigasi_sidebar(False)
            self._rapikan_lbl_bmn(False)
            y_filter = self._rapikan_label_konten(False, kanan_nav)
            self._rapikan_baris_filter(False, kanan_nav, y_filter)

            posisi_x_norm = kanan_nav + 16
            lebar_norm = max(300, central.width() - posisi_x_norm - 16)

            y_tambah_norm = (y_filter + 38) if y_filter is not None else 148
            if self._tombol_tambah is not None:
                geo_tambah = self._geometry_tombol_awal.get(
                    self._tombol_tambah, self._tombol_tambah.geometry()
                )
                w_tambah = min(geo_tambah.width(), max(150, lebar_norm))
                h_tambah = geo_tambah.height() or 30
                x_tambah = posisi_x_norm + max(0, lebar_norm - w_tambah)
                self._tombol_tambah.setGeometry(x_tambah, y_tambah_norm, w_tambah, h_tambah)
                self._tombol_tambah.raise_()

            if self._geometry_tabel_awal is not None:
                geo_tbl = self._geometry_tabel_awal
                y_tbl_norm = y_tambah_norm + ((self._tombol_tambah.height() + 8) if self._tombol_tambah is not None else 0)
                tinggi_norm = max(140, min(geo_tbl.height(), central.height() - y_tbl_norm - 58))
                tabel.setGeometry(posisi_x_norm, y_tbl_norm, lebar_norm, tinggi_norm)
                tabel.raise_()

                y_aksi_norm = y_tbl_norm + tinggi_norm + 10
                if self._tombol_ubah is not None and self._tombol_hapus is not None:
                    geo_u = self._geometry_tombol_awal.get(self._tombol_ubah, self._tombol_ubah.geometry())
                    geo_h = self._geometry_tombol_awal.get(self._tombol_hapus, self._tombol_hapus.geometry())
                    w_u = geo_u.width() or 115
                    h_u = geo_u.height() or 30
                    w_h = geo_h.width() or 115
                    h_h = geo_h.height() or 30
                    jarak = 24
                    total_w = w_u + w_h + jarak
                    x_u = posisi_x_norm + max(0, (lebar_norm - total_w) // 2)
                    self._tombol_ubah.setGeometry(x_u, y_aksi_norm, w_u, h_u)
                    self._tombol_hapus.setGeometry(x_u + w_u + jarak, y_aksi_norm, w_h, h_h)
                    self._tombol_ubah.raise_()
                    self._tombol_hapus.raise_()

            for r in range(tabel.rowCount()):
                tabel.setRowHeight(r, TINGGI_BARIS_NORMAL)

            self._atur_kolom_normal()
            return

        QApplication.processEvents()

        if central.layout() is None and self.screen():
            avail = self.screen().availableGeometry()
            target_w = max(self.width(), avail.width())
            target_h = max(self.height(), avail.height())
            if target_w > central.width() and target_h > central.height():
                central.resize(target_w, target_h)

        kanan_nav = self._rapikan_navigasi_sidebar(True)
        self._rapikan_lbl_bmn(True)
        y_filter = self._rapikan_label_konten(True, kanan_nav)
        self._rapikan_baris_filter(True, kanan_nav, y_filter)

        posisi_x = kanan_nav + 20
        posisi_y = max(190, (y_filter + 44) if y_filter is not None else 190)

        margin_kanan = 20
        margin_bawah = 95

        lebar_tabel = max(300, central.width() - posisi_x - margin_kanan)
        tinggi_tabel = max(180, central.height() - posisi_y - margin_bawah)

        tabel.setGeometry(
            posisi_x,
            posisi_y,
            lebar_tabel,
            tinggi_tabel
        )

        for r in range(tabel.rowCount()):
            tabel.setRowHeight(r, TINGGI_BARIS_NORMAL)

        tombol_ubah = self._tombol_ubah
        tombol_hapus = self._tombol_hapus
        tombol_tambah = self._tombol_tambah

        if tombol_ubah is None or tombol_hapus is None or tombol_tambah is None:
            for tombol in self.findChildren(QPushButton):
                teks = tombol.text().lower()
                if ("ubah ruang" in teks or "edit ruang" in teks) and tombol_ubah is None:
                    tombol_ubah = tombol
                elif "hapus ruang" in teks and tombol_hapus is None:
                    tombol_hapus = tombol
                elif "tambah ruang baru" in teks and tombol_tambah is None:
                    tombol_tambah = tombol

        if tombol_tambah is not None:
            tombol_tambah.move(
                posisi_x + lebar_tabel - tombol_tambah.width(),
                140
            )

        posisi_tombol_y = (
            posisi_y
            + tinggi_tabel
            + 15
        )

        if tombol_ubah is not None and tombol_hapus is not None:
            lebar_ubah = tombol_ubah.width()
            lebar_hapus = tombol_hapus.width()
            jarak = 30

            total_lebar = (
                lebar_ubah
                + lebar_hapus
                + jarak
            )

            posisi_tombol_x = (
                posisi_x
                + (lebar_tabel - total_lebar) // 2
            )

            tombol_ubah.move(
                posisi_tombol_x,
                posisi_tombol_y
            )

            tombol_hapus.move(
                posisi_tombol_x
                + lebar_ubah
                + jarak,
                posisi_tombol_y
            )

        QTimer.singleShot(0, self._atur_kolom_maximize)

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if self.isMaximized():
            self._sesuaikan_tabel_maximize()
            QTimer.singleShot(
                50,
                self._sesuaikan_tabel_maximize
            )
        else:
            self._sesuaikan_tabel_maximize()

    def changeEvent(self, event):
        super().changeEvent(event)

        if event.type() == QEvent.WindowStateChange:
            if self.isMaximized():
                self._sesuaikan_tabel_maximize()
                QTimer.singleShot(
                    0,
                    self._sesuaikan_tabel_maximize
                )
                QTimer.singleShot(
                    100,
                    self._sesuaikan_tabel_maximize
                )
            else:
                self._sesuaikan_tabel_maximize()