import os
import traceback
from datetime import datetime

from PyQt5.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QFileDialog,
    QTableWidgetItem,
    QAction,
    QHeaderView,
    QAbstractItemView,
    QSizePolicy,
    QLabel,
    QApplication,
)
from PyQt5.QtCore import (
    Qt,
    QDate,
    QTime,
    QEvent,
    QTimer,
    QPoint,
)

from ui.ajukan_pinjam import Ui_MainWindow
from model.User import User
from model.connectiondb import get_db_connection


class OkiAjukanPeminjamanController(QMainWindow):
    def __init__(
        self,
        user_data,
        id_ruang_terpilih=None,
        kode_ruang_terpilih=None
    ):
        super().__init__()

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user_data or {}
        self.win = None
        self._sedang_mengatur = False

        self.id_ruang_terpilih = id_ruang_terpilih
        self.kode_ruang_terpilih = kode_ruang_terpilih

        self.model = User()

        self.nama_file = None
        self.blob_surat = None

        self.setWindowTitle("Ajukan Peminjaman - OKI")

        nama_oki = (
            self.user.get("nama_organisasi")
            or self.user.get("nama")
            or "OKI"
        )

        self.ui.lblOki.setText(f"OKI: {nama_oki}")

        self.ui.dateTglPinjam.setDate(QDate.currentDate())
        self.ui.timeJamMulai.setTime(QTime(8, 0))
        self.ui.timeJamSelesai.setTime(QTime(10, 0))

        self._geometry_tabel_awal = (
            self.ui.tableWidget.geometry()
        )

        self._geometry_label_awal = (
            self.ui.lblRuangTglIsi.geometry()
        )

        self._geometry_status_awal = (
            self.ui.lblStatusHasil.geometry()
        )

        self._geometry_lbl_oki_awal = (
            self.ui.lblOki.geometry()
            if hasattr(self.ui, "lblOki") and self.ui.lblOki is not None
            else None
        )

        self._geometry_garis_sidebar_awal = (
            self.ui.garisSidebar.geometry()
            if hasattr(self.ui, "garisSidebar") and self.ui.garisSidebar is not None
            else None
        )

        self._geometry_garis_header_awal = (
            self.ui.garisHeader.geometry()
            if hasattr(self.ui, "garisHeader") and self.ui.garisHeader is not None
            else None
        )

        self._geometry_garis_tengah_awal = (
            self.ui.garisTengah.geometry()
            if hasattr(self.ui, "garisTengah") and self.ui.garisTengah is not None
            else None
        )

        self._lbl_catatan_jadwal = self._temukan_label_catatan_jadwal()
        self._geometry_catatan_awal = (
            self._lbl_catatan_jadwal.geometry()
            if self._lbl_catatan_jadwal is not None
            else None
        )

        parent_tabel = self.ui.tableWidget.parentWidget()
        self._geometry_parent_tabel_awal = (
            parent_tabel.geometry()
            if parent_tabel is not None
            else None
        )

        self._margin_kanan_awal = max(
            24,
            parent_tabel.width()
            - self._geometry_tabel_awal.right()
        ) if parent_tabel is not None else 24

        self._margin_bawah_awal = max(
            28,
            parent_tabel.height()
            - self._geometry_tabel_awal.bottom()
        ) if parent_tabel is not None else 28

        self._rapikan_label_ruang_tgl()
        self._rapikan_status_hasil(maximized=False)

        self.setup_table()
        self.connect_signals()
        self.load_daftar_ruang()

        QTimer.singleShot(0, self._inisialisasi_layout)
        QTimer.singleShot(80, self._inisialisasi_layout)
        QTimer.singleShot(180, self._inisialisasi_layout)

    def _rapikan_label_ruang_tgl(self):
        if hasattr(self.ui, "lblRuangTgl") and self.ui.lblRuangTgl is not None:
            teks = self.ui.lblRuangTgl.text() or ""
            if "&&" in teks:
                self.ui.lblRuangTgl.setText(teks.replace("&&", "&"))

    def _rapikan_status_hasil(self, maximized=False):
        lbl_status = getattr(self.ui, "lblStatusHasil", None)
        if not isinstance(lbl_status, QLabel) or self._geometry_status_awal is None:
            return

        geo_awal = self._geometry_status_awal
        batas_kanan_form = (
            self._geometry_garis_tengah_awal.x() - 12
            if self._geometry_garis_tengah_awal is not None
            else geo_awal.x() + 340
        )
        lebar_tersedia = max(240, batas_kanan_form - geo_awal.x())
        tinggi_baru = max(36, geo_awal.height() + (8 if maximized else 6))

        lbl_status.setWordWrap(True)
        lbl_status.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        lbl_status.setGeometry(
            geo_awal.x(),
            geo_awal.y() - 4,
            lebar_tersedia,
            tinggi_baru
        )
        lbl_status.raise_()

    def _rapikan_garis_sidebar(self, maximized):
        garis_s = getattr(self.ui, "garisSidebar", None)
        if garis_s is None or self._geometry_garis_sidebar_awal is None:
            return

        geo_s = self._geometry_garis_sidebar_awal
        if not maximized:
            garis_s.setGeometry(geo_s)
        else:
            central = self.centralWidget() or self
            parent_s = garis_s.parentWidget()
            tinggi_central = central.height() if central is not None else 0
            tinggi_parent = parent_s.height() if parent_s is not None else 0
            tinggi_target = max(
                geo_s.height(),
                tinggi_central - geo_s.y(),
                tinggi_parent - geo_s.y()
            )
            garis_s.setGeometry(
                geo_s.x(),
                geo_s.y(),
                geo_s.width(),
                max(200, tinggi_target)
            )
        garis_s.raise_()

    def _rapikan_garis_header_dan_tengah(self, maximized, x_tabel=None, lebar_tabel=None, tinggi_tabel=None):
        if hasattr(self.ui, "garisHeader") and self._geometry_garis_header_awal is not None:
            geo_h = self._geometry_garis_header_awal
            if not maximized:
                self.ui.garisHeader.setGeometry(geo_h)
            else:
                if x_tabel is None or lebar_tabel is None:
                    geo_tbl = self.ui.tableWidget.geometry()
                    x_tabel = geo_tbl.x()
                    lebar_tabel = geo_tbl.width()
                kanan_target = x_tabel + lebar_tabel
                lebar_baru = max(geo_h.width(), kanan_target - geo_h.x())
                self.ui.garisHeader.setGeometry(
                    geo_h.x(),
                    geo_h.y(),
                    lebar_baru,
                    geo_h.height()
                )
            self.ui.garisHeader.raise_()

        if hasattr(self.ui, "garisTengah") and self._geometry_garis_tengah_awal is not None:
            geo_t = self._geometry_garis_tengah_awal
            if not maximized:
                self.ui.garisTengah.setGeometry(geo_t)
            else:
                central = self.centralWidget() or self
                parent_t = self.ui.garisTengah.parentWidget()
                parent_tabel = self.ui.tableWidget.parentWidget()

                bawah_target = 0
                if self._lbl_catatan_jadwal is not None:
                    bawah_catatan = self._lbl_catatan_jadwal.y() + self._lbl_catatan_jadwal.height() + 12
                    if parent_tabel is not None and parent_t is not None and parent_tabel is not parent_t:
                        bawah_catatan = parent_t.mapFrom(parent_tabel, QPoint(0, bawah_catatan)).y()
                    bawah_target = max(bawah_target, bawah_catatan)

                if parent_t is not None:
                    bawah_target = max(bawah_target, parent_t.height() - 12)
                if central is not None:
                    bawah_central = central.height() - 12
                    if parent_t is not None and parent_t is not central:
                        bawah_central = parent_t.mapFrom(central, QPoint(0, bawah_central)).y()
                    bawah_target = max(bawah_target, bawah_central)

                tinggi_maks = max(geo_t.height(), bawah_target - geo_t.y())
                self.ui.garisTengah.setGeometry(
                    geo_t.x(),
                    geo_t.y(),
                    geo_t.width(),
                    tinggi_maks
                )
            self.ui.garisTengah.raise_()

    def _rapikan_lbl_oki(self, maximized):
        lbl = getattr(self.ui, "lblOki", None)
        if not isinstance(lbl, QLabel) or self._geometry_lbl_oki_awal is None:
            return

        if not maximized:
            lbl.setGeometry(self._geometry_lbl_oki_awal)
            lbl.raise_()
            return

        parent_lbl = lbl.parentWidget()
        central = self.centralWidget() or self
        if parent_lbl is None or central is None:
            return

        lebar_lbl = max(lbl.width(), lbl.sizeHint().width(), 150)
        tinggi_lbl = max(self._geometry_lbl_oki_awal.height(), lbl.height(), 24)

        top_right_in_central = QPoint(
            max(16, central.width() - lebar_lbl - 24),
            max(8, self._geometry_lbl_oki_awal.y())
        )
        pos_in_parent = central.mapTo(parent_lbl, top_right_in_central)

        lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lbl.setGeometry(pos_in_parent.x(), pos_in_parent.y(), lebar_lbl, tinggi_lbl)
        lbl.raise_()

    def _temukan_label_catatan_jadwal(self):
        for nama_attr in (
            "lblCatatan",
            "lblCatatanJadwal",
            "lblInfoJadwal",
            "lblKeteranganJadwal",
        ):
            if hasattr(self.ui, nama_attr):
                return getattr(self.ui, nama_attr)

        for lbl in self.findChildren(QLabel):
            teks = (lbl.text() or "").lower()
            if (
                "tidak bertabrakan" in teks
                or "jadwal di atas" in teks
            ):
                return lbl

        return None

    def _rapikan_catatan_jadwal(self):
        lbl = self._lbl_catatan_jadwal
        tabel = self.ui.tableWidget

        if lbl is None or tabel is None:
            return

        parent_tabel = tabel.parentWidget()
        if parent_tabel is not None and lbl.parentWidget() is not parent_tabel:
            lbl.setParent(parent_tabel)

        tinggi_lbl = (
            self._geometry_catatan_awal.height()
            if self._geometry_catatan_awal is not None
            else max(24, lbl.height())
        )

        x_pos = tabel.x()
        y_pos = tabel.y() + tabel.height() + 8
        lebar_pos = max(200, tabel.width())

        lbl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        lbl.setWordWrap(True)
        lbl.setGeometry(x_pos, y_pos, lebar_pos, tinggi_lbl)
        lbl.raise_()
        lbl.show()

    def _inisialisasi_layout(self):
        if self.isMaximized():
            self._atur_responsif_max()
        else:
            self._kembalikan_geometry_normal()

    def setup_table(self):
        tabel = self.ui.tableWidget

        tabel.setStyleSheet("""
            QTableWidget {
                background-color: #FFFFFF;
                alternate-background-color: #F4F7FA;
                color: #111827;
                gridline-color: #D8E1EB;
                border: 2px solid #2F578A;
                border-radius: 6px;
                selection-background-color: #CBE7E3;
                selection-color: #111827;
            }
            QTableWidget::item {
                color: #111827;
                padding: 4px;
            }
            QHeaderView::section {
                background-color: #36ADA3;
                color: #FFFFFF;
                font-weight: bold;
                padding: 4px;
                border: none;
            }
        """)

        tabel.setColumnCount(4)

        tabel.setHorizontalHeaderLabels([
            "Kegiatan",
            "Mulai",
            "Selesai",
            "Status"
        ])

        header = tabel.horizontalHeader()

        header.setSectionResizeMode(
            QHeaderView.Fixed
        )
        header.setStretchLastSection(False)

        header.setMinimumHeight(35)
        header.setDefaultAlignment(Qt.AlignCenter)

        tabel.verticalHeader().setVisible(False)

        tabel.verticalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents
        )

        tabel.setWordWrap(True)

        tabel.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )

        tabel.setSelectionMode(
            QAbstractItemView.SingleSelection
        )

        tabel.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

        tabel.setAlternatingRowColors(False)
        tabel.setSortingEnabled(False)

        tabel.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding
        )

        self._atur_kolom_normal()

    def _atur_kolom_normal(self):
        tabel = self.ui.tableWidget

        lebar_normal = [
            260,
            100,
            100,
            130,
        ]

        for kolom, lebar in enumerate(lebar_normal):
            tabel.setColumnWidth(kolom, lebar)

    def _atur_kolom_maximize(self):
        if not self.isMaximized():
            return

        tabel = self.ui.tableWidget

        lebar_area = tabel.viewport().width()
        if lebar_area <= 0:
            lebar_area = max(0, tabel.width() - 2)

        if lebar_area <= 0:
            return

        minimum = [
            280,
            110,
            110,
            135,
        ]

        proporsi = [
            0.54,
            0.15,
            0.15,
            0.16,
        ]

        lebar_kolom = [
            max(
                minimum[i],
                int(lebar_area * proporsi[i])
            )
            for i in range(4)
        ]

        selisih = lebar_area - sum(lebar_kolom)

        if selisih < 0:
            kelebihan = abs(selisih)
            for kolom in (0, 3, 2, 1):
                bisa_kurang = max(0, lebar_kolom[kolom] - minimum[kolom])
                potong = min(kelebihan, bisa_kurang)
                lebar_kolom[kolom] -= potong
                kelebihan -= potong
                if kelebihan <= 0:
                    break

            while kelebihan > 0:
                col_terlebar = max(range(4), key=lambda c: lebar_kolom[c])
                if lebar_kolom[col_terlebar] <= 60:
                    break
                potong = min(kelebihan, lebar_kolom[col_terlebar] - 60)
                if potong <= 0:
                    break
                lebar_kolom[col_terlebar] -= potong
                kelebihan -= potong

        elif selisih > 0:
            lebar_kolom[0] += selisih

        for kolom, lebar in enumerate(lebar_kolom):
            tabel.setColumnWidth(
                kolom,
                max(1, lebar)
            )

    def _atur_responsif_max(self):
        if not self.isMaximized() or self._sedang_mengatur:
            return

        self._sedang_mengatur = True

        try:
            QApplication.processEvents()

            tabel = self.ui.tableWidget
            parent_tabel = tabel.parentWidget()
            central = self.centralWidget() or self

            if parent_tabel is None:
                return

            if central is not None and central.layout() is None:
                avail = self.screen().availableGeometry() if self.screen() else None
                target_w = max(self.width(), avail.width() if avail else 0)
                target_h = max(self.height(), avail.height() if avail else 0)
                if target_w > central.width() and target_h > central.height():
                    central.resize(target_w, target_h)

            if (
                parent_tabel is not central
                and self._geometry_parent_tabel_awal is not None
            ):
                cw = central.width()
                ch = central.height()
                px = self._geometry_parent_tabel_awal.x()
                py = self._geometry_parent_tabel_awal.y()
                if cw > px and ch > py:
                    parent_tabel.setGeometry(
                        px,
                        py,
                        max(450, cw - px),
                        max(300, ch - py)
                    )

            self._rapikan_lbl_oki(True)
            self._rapikan_garis_sidebar(True)
            self._rapikan_status_hasil(maximized=True)

            parent_width = parent_tabel.width()
            parent_height = parent_tabel.height()

            x = self._geometry_tabel_awal.x()
            y = self._geometry_tabel_awal.y()

            margin_kanan = max(
                24,
                self._margin_kanan_awal
            )

            catatan_tinggi = (
                self._lbl_catatan_jadwal.height() + 14
                if self._lbl_catatan_jadwal is not None
                else 0
            )

            margin_bawah = max(
                28 + catatan_tinggi,
                self._margin_bawah_awal
            )

            lebar_tabel = max(
                400,
                parent_width - x - margin_kanan
            )

            tinggi_tabel = max(
                180,
                parent_height - y - margin_bawah
            )

            tabel.setGeometry(
                x,
                y,
                lebar_tabel,
                tinggi_tabel
            )

            self._rapikan_catatan_jadwal()

            self._rapikan_garis_header_dan_tengah(
                True,
                x_tabel=x,
                lebar_tabel=lebar_tabel,
                tinggi_tabel=tinggi_tabel
            )

            self._atur_kolom_maximize()

            QTimer.singleShot(
                0,
                self._atur_kolom_maximize
            )
        finally:
            self._sedang_mengatur = False

    def _kembalikan_geometry_normal(self):
        if self.isMaximized() or self._sedang_mengatur:
            return

        self._sedang_mengatur = True

        try:
            parent_tabel = self.ui.tableWidget.parentWidget()
            central = self.centralWidget() or self

            if (
                parent_tabel is not None
                and parent_tabel is not central
                and self._geometry_parent_tabel_awal is not None
            ):
                parent_tabel.setGeometry(
                    self._geometry_parent_tabel_awal
                )

            self._rapikan_lbl_oki(False)
            self._rapikan_garis_sidebar(False)
            self._rapikan_status_hasil(maximized=False)

            self.ui.tableWidget.setGeometry(
                self._geometry_tabel_awal
            )

            self._rapikan_catatan_jadwal()

            self._rapikan_garis_header_dan_tengah(False)

            self._atur_kolom_normal()
        finally:
            self._sedang_mengatur = False

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if self._sedang_mengatur:
            return

        if self.isMaximized():
            self._atur_responsif_max()
        else:
            self._kembalikan_geometry_normal()

    def changeEvent(self, event):
        super().changeEvent(event)

        if event.type() == QEvent.WindowStateChange:
            if self.isMaximized():
                QTimer.singleShot(0, self._atur_responsif_max)
                QTimer.singleShot(80, self._atur_responsif_max)
            else:
                self._kembalikan_geometry_normal()

    def connect_signals(self):
        self.ui.btnDashboard.clicked.connect(
            self.buka_dashboard
        )

        self.ui.btnDaftarRuang.clicked.connect(
            self.buka_daftar_ruang
        )

        self.ui.btnAjukanPinjam.clicked.connect(
            self.reset_form
        )

        self.ui.btnRiwayat.clicked.connect(
            self.buka_riwayat
        )

        self.ui.btnJadwal.clicked.connect(
            self.buka_jadwal
        )

        self.ui.btnLogout.clicked.connect(
            self.logout
        )

        self.ui.btnCekKetersediaan.clicked.connect(
            self.cek_ketersediaan
        )

        self.ui.btnPilihSurat.clicked.connect(
            self.pilih_surat
        )

        self.ui.btnReset.clicked.connect(
            self.reset_form
        )

        self.ui.btnKirim.clicked.connect(
            self.simpan_pengajuan
        )

        self.ui.comboRuang.currentIndexChanged.connect(
            self.update_info_jadwal
        )

        self.ui.dateTglPinjam.dateChanged.connect(
            self.update_info_jadwal
        )

        self.connect_menu()

    def connect_menu(self):
        semua_action = list(
            self.findChildren(QAction)
        )

        if self.menuBar():
            semua_action.extend(
                self.menuBar().actions()
            )

        for act in dict.fromkeys(semua_action):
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

            elif "daftar ruang" in teks:
                act.triggered.connect(
                    self.buka_daftar_ruang
                )

            elif "ajukan" in teks:
                act.triggered.connect(
                    self.reset_form
                )

            elif "riwayat" in teks:
                act.triggered.connect(
                    self.buka_riwayat
                )

            elif "jadwal" in teks:
                act.triggered.connect(
                    self.buka_jadwal
                )

            elif "profil" in teks:
                act.triggered.connect(
                    self.buka_profil
                )

            elif "logout" in teks or "keluar" in teks:
                act.triggered.connect(
                    self.logout
                )

    def load_daftar_ruang(self):
        conn = None
        cursor = None

        try:
            conn = get_db_connection()

            if conn is None:
                raise Exception(
                    "Koneksi database gagal."
                )

            cursor = conn.cursor()

            cursor.execute("""
                SELECT
                    id_ruang,
                    kode_ruang,
                    nama_ruang,
                    lokasi_gedung,
                    kapasitas,
                    fasilitas,
                    status_ruang
                FROM ruang
                ORDER BY kode_ruang ASC
            """)

            rows = cursor.fetchall() or []

            self.ui.comboRuang.clear()

            for row in rows:
                (
                    id_ruang,
                    kode_ruang,
                    nama_ruang,
                    lokasi_gedung,
                    kapasitas,
                    fasilitas,
                    status_ruang
                ) = row

                status = str(
                    status_ruang or ""
                ).strip().lower()

                if status != "tersedia":
                    continue

                kode = str(kode_ruang or "-")
                nama = str(nama_ruang or "-")
                gedung = str(lokasi_gedung or "-")

                teks = (
                    f"{kode} - {nama} "
                    f"({gedung}, {kapasitas} Org)"
                )

                self.ui.comboRuang.addItem(
                    teks,
                    id_ruang
                )

            self.pilih_ruang(
                self.id_ruang_terpilih,
                self.kode_ruang_terpilih
            )

            self.update_info_jadwal()

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Database Error",
                f"Gagal mengambil daftar ruang.\n\n{e}"
            )

        finally:
            if cursor:
                cursor.close()

            if conn:
                conn.close()

    def pilih_ruang(
        self,
        id_ruang=None,
        kode_ruang=None
    ):
        if self.ui.comboRuang.count() == 0:
            return

        for index in range(
            self.ui.comboRuang.count()
        ):
            data_id = self.ui.comboRuang.itemData(index)
            teks = self.ui.comboRuang.itemText(index)

            if (
                id_ruang is not None
                and str(data_id) == str(id_ruang)
            ):
                self.ui.comboRuang.setCurrentIndex(index)
                return

            if kode_ruang:
                kode_item = teks.split(" - ", 1)[0].strip()

                if kode_item.lower() == str(
                    kode_ruang
                ).strip().lower():
                    self.ui.comboRuang.setCurrentIndex(index)
                    return

    def get_selected_room_id(self):
        return self.ui.comboRuang.currentData()

    def get_selected_room_code(self):
        index = self.ui.comboRuang.currentIndex()

        if index < 0:
            return None

        teks = self.ui.comboRuang.itemText(index)

        return teks.split(" - ", 1)[0].strip()

    def get_selected_date(self):
        return self.ui.dateTglPinjam.date().toPyDate()

    def get_selected_datetime(self):
        tanggal = self.ui.dateTglPinjam.date()
        jam_mulai = self.ui.timeJamMulai.time()
        jam_selesai = self.ui.timeJamSelesai.time()

        dt_mulai = tanggal.toPyDate()

        mulai = datetime.combine(
            dt_mulai,
            jam_mulai.toPyTime()
        )

        selesai = datetime.combine(
            dt_mulai,
            jam_selesai.toPyTime()
        )

        return mulai, selesai

    def cek_ketersediaan(self):
        id_ruang = self.get_selected_room_id()

        if id_ruang is None:
            QMessageBox.warning(
                self,
                "Peringatan",
                "Pilih ruang terlebih dahulu."
            )
            return False

        mulai, selesai = self.get_selected_datetime()

        if selesai <= mulai:
            QMessageBox.warning(
                self,
                "Peringatan",
                "Jam selesai harus lebih besar "
                "dari jam mulai."
            )
            return False

        conn = None
        cursor = None

        try:
            conn = get_db_connection()

            if conn is None:
                raise Exception(
                    "Koneksi database gagal."
                )

            cursor = conn.cursor()

            cursor.execute("""
                SELECT COUNT(*)
                FROM pengajuan_peminjaman
                WHERE id_ruang = %s
                  AND status_pengajuan IN (
                      'Menunggu',
                      'Disetujui'
                  )
                  AND (
                      %s < tanggal_selesai
                      AND %s > tanggal_mulai
                  )
            """, (
                id_ruang,
                mulai,
                selesai
            ))

            jumlah = cursor.fetchone()[0]

            self._rapikan_status_hasil(maximized=self.isMaximized())

            if jumlah > 0:
                self.ui.lblStatusHasil.setText(
                    "Ruangan tidak tersedia "
                    "pada waktu tersebut."
                )

                self.ui.lblStatusHasil.setStyleSheet(
                    "color: #FF5A5F; font-weight: bold;"
                )

                self.load_jadwal_terpakai()
                return False

            self.ui.lblStatusHasil.setText(
                "Ruangan tersedia "
                "pada waktu tersebut."
            )

            self.ui.lblStatusHasil.setStyleSheet(
                "color: #36ADA3; font-weight: bold;"
            )

            self.load_jadwal_terpakai()
            return True

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal mengecek ketersediaan.\n\n{e}"
            )

            return False

        finally:
            if cursor:
                cursor.close()

            if conn:
                conn.close()

    def update_info_jadwal(self):
        if self.ui.comboRuang.currentIndex() < 0:
            self.ui.tableWidget.setRowCount(0)
            return

        self.load_jadwal_terpakai()

    def load_jadwal_terpakai(self):
        id_ruang = self.get_selected_room_id()

        if id_ruang is None:
            self.ui.tableWidget.setRowCount(0)
            return

        tanggal = (
            self.ui.dateTglPinjam.date()
            .toPyDate()
        )

        conn = None
        cursor = None

        try:
            conn = get_db_connection()

            if conn is None:
                raise Exception(
                    "Koneksi database gagal."
                )

            cursor = conn.cursor()

            cursor.execute("""
                SELECT
                    p.nama_kegiatan,
                    p.tanggal_mulai,
                    p.tanggal_selesai,
                    p.status_pengajuan
                FROM pengajuan_peminjaman p
                WHERE p.id_ruang = %s
                  AND DATE(p.tanggal_mulai) = DATE(%s)
                  AND p.status_pengajuan IN (
                      'Menunggu',
                      'Disetujui'
                  )
                ORDER BY p.tanggal_mulai ASC
            """, (
                id_ruang,
                tanggal
            ))

            rows = cursor.fetchall() or []

            tabel = self.ui.tableWidget

            tabel.setUpdatesEnabled(False)
            tabel.setRowCount(0)

            for row in rows:
                nama_kegiatan = row[0]
                mulai = row[1]
                selesai = row[2]
                status = row[3]

                row_index = tabel.rowCount()
                tabel.insertRow(row_index)

                values = [
                    str(nama_kegiatan or "-"),
                    mulai.strftime("%H:%M") if mulai else "-",
                    selesai.strftime("%H:%M") if selesai else "-",
                    str(status or "-"),
                ]

                for col, value in enumerate(values):
                    item = QTableWidgetItem(value)

                    if col in (1, 2, 3):
                        item.setTextAlignment(Qt.AlignCenter)

                    tabel.setItem(
                        row_index,
                        col,
                        item
                    )

            tabel.resizeRowsToContents()

            tabel.setUpdatesEnabled(True)
            tabel.viewport().update()

            if self.isMaximized():
                QTimer.singleShot(
                    0,
                    self._atur_kolom_maximize
                )
            else:
                self._atur_kolom_normal()

            kode = self.get_selected_room_code()

            if kode:
                self.ui.lblRuangTglIsi.setText(
                    f"{kode} - "
                    f"{tanggal.strftime('%d-%m-%Y')}"
                )

        except Exception:
            self.ui.tableWidget.setUpdatesEnabled(True)
            traceback.print_exc()

        finally:
            if cursor:
                cursor.close()

            if conn:
                conn.close()

    def pilih_surat(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Pilih Surat Pengajuan",
            "",
            "PDF Files (*.pdf)"
        )

        if not file_path:
            return

        try:
            with open(file_path, "rb") as file:
                self.blob_surat = file.read()

            self.nama_file = os.path.basename(file_path)

            self.ui.editSurat.setText(
                self.nama_file
            )

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal membaca file.\n\n{e}"
            )

    def simpan_pengajuan(self):
        nama_kegiatan = (
            self.ui.editNamaKegiatan.text().strip()
        )

        id_ruang = self.get_selected_room_id()

        if not nama_kegiatan:
            QMessageBox.warning(
                self,
                "Peringatan",
                "Nama kegiatan wajib diisi."
            )
            return

        if id_ruang is None:
            QMessageBox.warning(
                self,
                "Peringatan",
                "Pilih ruang terlebih dahulu."
            )
            return

        mulai, selesai = self.get_selected_datetime()

        if selesai <= mulai:
            QMessageBox.warning(
                self,
                "Peringatan",
                "Jam selesai harus lebih besar "
                "dari jam mulai."
            )
            return

        if self.blob_surat is None:
            QMessageBox.warning(
                self,
                "Peringatan",
                "Surat pengajuan wajib dilampirkan."
            )
            return

        if not self.cek_ketersediaan():
            return

        try:
            self.model.insert_pengajuan_oki(
                id_oki=self.user["id_pengguna"],
                id_ruang=id_ruang,
                nama_kegiatan=nama_kegiatan,
                tanggal_mulai=mulai,
                tanggal_selesai=selesai,
                keperluan=nama_kegiatan,
                nama_file=self.nama_file,
                blob_surat=self.blob_surat
            )

            QMessageBox.information(
                self,
                "Berhasil",
                "Pengajuan peminjaman "
                "berhasil dikirim."
            )

            self.reset_form()

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal menyimpan pengajuan.\n\n{e}"
            )

    def reset_form(self):
        self.ui.editNamaKegiatan.clear()

        self.nama_file = None
        self.blob_surat = None

        self.ui.editSurat.clear()
        self.ui.lblStatusHasil.clear()

        self.ui.tableWidget.setRowCount(0)

        self.ui.dateTglPinjam.setDate(
            QDate.currentDate()
        )

        self.ui.timeJamMulai.setTime(QTime(8, 0))
        self.ui.timeJamSelesai.setTime(QTime(10, 0))

        self.load_jadwal_terpakai()

    def _pindah_halaman(self, controller_baru):
        sedang_max = self.isMaximized()
        geometri_normal = self.normalGeometry()

        self.win = controller_baru

        if sedang_max:
            self.win.showMaximized()
            if hasattr(self.win, "_atur_responsif_max"):
                QTimer.singleShot(0, self.win._atur_responsif_max)
                QTimer.singleShot(80, self.win._atur_responsif_max)
                QTimer.singleShot(180, self.win._atur_responsif_max)
            elif hasattr(self.win, "_perbarui_layout_tabel"):
                QTimer.singleShot(0, self.win._perbarui_layout_tabel)
                QTimer.singleShot(80, self.win._perbarui_layout_tabel)
                QTimer.singleShot(180, self.win._perbarui_layout_tabel)
        else:
            if geometri_normal.isValid() and not geometri_normal.isEmpty():
                self.win.setGeometry(geometri_normal)
            self.win.show()

        self.win.raise_()
        self.win.activateWindow()
        self.close()

    def buka_dashboard(self):
        try:
            from controller.dashboard_oki import (
                DashboardOKIController
            )

            self._pindah_halaman(
                DashboardOKIController(self.user)
            )

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal membuka dashboard.\n\n{e}"
            )

    def buka_daftar_ruang(self):
        try:
            from controller.oki_lihat_ruang import (
                OkiLihatRuangController
            )

            self._pindah_halaman(
                OkiLihatRuangController(self.user)
            )

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal membuka daftar ruang.\n\n{e}"
            )

    def buka_riwayat(self):
        try:
            from controller.oki_riwayat_pengajuan import (
                OkiRiwayatPengajuanController
            )

            self._pindah_halaman(
                OkiRiwayatPengajuanController(self.user)
            )

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal membuka riwayat.\n\n{e}"
            )

    def buka_jadwal(self):
        try:
            from controller.oki_jadwal_disetujui import (
                OKIJadwalDisetujuiController
            )

            self._pindah_halaman(
                OKIJadwalDisetujuiController(self.user)
            )

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal membuka jadwal.\n\n{e}"
            )

    def buka_profil(self):
        try:
            from controller.oki_lihat_profil import (
                OkiLihatProfilController
            )

            self._pindah_halaman(
                OkiLihatProfilController(self.user)
            )

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal membuka profil.\n\n{e}"
            )

    def logout(self):
        reply = QMessageBox.question(
            self,
            "Konfirmasi Logout",
            "Apakah Anda yakin ingin keluar "
            "dari sistem?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            from controller.login import LoginController

            self.win = LoginController()
            self.win.show()
            self.close()