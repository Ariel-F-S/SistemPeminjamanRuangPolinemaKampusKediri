import inspect
import traceback

from PyQt5.QtWidgets import (
    QMainWindow,
    QWidget,
    QFrame,
    QMessageBox,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QAction,
    QSizePolicy,
    QLabel,
    QApplication,
)
from PyQt5.QtCore import (
    Qt,
    QEvent,
    QTimer,
    QPoint,
)

from ui.daftar_ruang import Ui_MainWindow
from model.connectiondb import get_db_connection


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

        self._geometry_tabel_awal = (
            self.ui.tableWidget.geometry()
        )

        self._geometry_lbl_oki_awal = (
            self.ui.lblOki.geometry()
            if hasattr(self.ui, "lblOki") and self.ui.lblOki is not None
            else None
        )

        self._geometry_lbl_fasilitas_awal = (
            self.ui.lblFasilitas.geometry()
            if hasattr(self.ui, "lblFasilitas") and self.ui.lblFasilitas is not None
            else None
        )

        self._geometry_edit_fasilitas_awal = (
            self.ui.editFasilitas.geometry()
            if hasattr(self.ui, "editFasilitas") and self.ui.editFasilitas is not None
            else None
        )

        self._geometry_btn_ajukan_awal = (
            self.ui.btnAjukan.geometry()
            if hasattr(self.ui, "btnAjukan") and self.ui.btnAjukan is not None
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

        bawah_kontrol = self._geometry_tabel_awal.bottom()
        if self._geometry_btn_ajukan_awal is not None:
            bawah_kontrol = max(bawah_kontrol, self._geometry_btn_ajukan_awal.bottom())
        elif self._geometry_edit_fasilitas_awal is not None:
            bawah_kontrol = max(bawah_kontrol, self._geometry_edit_fasilitas_awal.bottom())

        self._margin_bawah_awal = max(
            24,
            parent_tabel.height() - bawah_kontrol
        ) if parent_tabel is not None else 24

        self._widget_awal = self._rekam_widget_awal()
        self._geometry_garis_awal = self._temukan_garis_horizontal()
        self._sembunyikan_garis_sidebar()

        nama_oki = (
            self.user.get("nama_organisasi")
            or self.user.get("nama")
            or "OKI"
        )

        self.ui.lblOki.setText(
            f"OKI: {nama_oki}"
        )

        if hasattr(self.ui, "btnAjukan") and self.ui.btnAjukan is not None:
            self.ui.btnAjukan.setVisible(True)
            self.ui.btnAjukan.setEnabled(True)
            self.ui.btnAjukan.raise_()

        self.setup_table()
        self.load_dropdown_gedung()
        self.connect_signals()
        self.load_data_ruang()

        QTimer.singleShot(0, self._terapkan_layout_konsisten)
        QTimer.singleShot(80, self._terapkan_layout_konsisten)
        QTimer.singleShot(180, self._terapkan_layout_konsisten)

    def _rekam_widget_awal(self):
        acuan = self.centralWidget()
        data_widget = []
        if acuan is None:
            return data_widget

        for child in acuan.findChildren(QWidget):
            data_widget.append((
                child,
                child.parentWidget(),
                child.geometry(),
                not child.isHidden()
            ))
        return data_widget

    def _pulihkan_widget_normal(self):
        for child, parent_asli, geo_asli, terlihat_awal in self._widget_awal:
            if child is None or child is self.ui.tableWidget:
                continue
            if parent_asli is not None and child.parentWidget() is not parent_asli:
                child.setParent(parent_asli)
            child.setGeometry(geo_asli)
            if terlihat_awal:
                child.show()

        self._sembunyikan_garis_sidebar()

        for child, _, _, terlihat_awal in self._widget_awal:
            if child is None or child is self.ui.tableWidget:
                continue
            if child in self._geometry_garis_awal:
                continue
            if terlihat_awal and not child.isHidden():
                child.raise_()

    def _sembunyikan_garis_sidebar(self):
        central = self.centralWidget()
        parent_tabel = self.ui.tableWidget.parentWidget()
        lebar_central = central.width() if central is not None else self.width()

        containers = []
        for c in (parent_tabel, central):
            if c is not None and c not in containers:
                containers.append(c)

        for nama in ("garisSidebar", "garis_sidebar", "lineSidebar", "frameSidebar", "garisNav"):
            obj = getattr(self.ui, nama, None)
            if isinstance(obj, QFrame) and obj is not self.ui.tableWidget:
                obj.hide()

        for container in containers:
            for child in container.findChildren(QFrame):
                if child is self.ui.tableWidget:
                    continue
                geo = child.geometry()
                is_vline = (
                    child.frameShape() == QFrame.VLine
                    or (0 < geo.width() <= 6 and geo.height() >= 120)
                )
                if is_vline and 140 <= geo.x() <= 280 and geo.x() < (lebar_central - 100):
                    child.hide()

    def _temukan_garis_horizontal(self):
        hasil = {}
        central = self.centralWidget()
        parent_tabel = self.ui.tableWidget.parentWidget()
        batas_kiri_konten = self._geometry_tabel_awal.x() - 20

        containers = []
        for c in (parent_tabel, central):
            if c is not None and c not in containers:
                containers.append(c)

        for container in containers:
            for child in container.findChildren(QFrame):
                if child is self.ui.tableWidget:
                    continue
                geo = child.geometry()
                is_hline = child.frameShape() == QFrame.HLine
                is_thin_line = (
                    child.objectName().lower().startswith("line")
                    and 0 < geo.height() <= 6
                    and geo.width() >= 150
                )
                if (is_hline or is_thin_line) and geo.x() >= batas_kiri_konten:
                    hasil[child] = geo

        return hasil

    def _rapikan_garis_horizontal(self, maximized, x_target=None, lebar_target=None):
        if not self._geometry_garis_awal:
            return

        if not maximized:
            for garis, geo_awal in self._geometry_garis_awal.items():
                if garis is not None:
                    garis.setGeometry(geo_awal)
                    garis.show()
                    garis.raise_()
            return

        if x_target is None or lebar_target is None:
            geo_tbl = self.ui.tableWidget.geometry()
            x_target = geo_tbl.x()
            lebar_target = geo_tbl.width()

        parent_tabel = self.ui.tableWidget.parentWidget()

        for garis, geo_awal in self._geometry_garis_awal.items():
            if garis is None:
                continue

            parent_garis = garis.parentWidget()
            if parent_garis is parent_tabel:
                gx = x_target
            elif parent_garis is not None and parent_tabel is not None:
                gx = parent_tabel.mapTo(parent_garis, QPoint(x_target, geo_awal.y())).x()
            else:
                gx = geo_awal.x()

            garis.setGeometry(
                gx,
                geo_awal.y(),
                max(200, lebar_target),
                max(2, geo_awal.height())
            )
            garis.show()
            garis.raise_()

    def _rapikan_lbl_oki(self, maximized):
        lbl = getattr(self.ui, "lblOki", None)
        if not isinstance(lbl, QLabel) or self._geometry_lbl_oki_awal is None:
            return

        if not maximized:
            lbl.setGeometry(self._geometry_lbl_oki_awal)
            lbl.show()
            lbl.raise_()
            return

        parent_lbl = lbl.parentWidget()
        acuan = self.centralWidget() or self
        if parent_lbl is None or acuan is None:
            return

        lebar_lbl = max(lbl.width(), lbl.sizeHint().width(), 150)
        tinggi_lbl = max(self._geometry_lbl_oki_awal.height(), lbl.height(), 24)

        top_right_in_acuan = QPoint(
            max(16, acuan.width() - lebar_lbl - 24),
            max(8, self._geometry_lbl_oki_awal.y())
        )
        pos_in_parent = acuan.mapTo(parent_lbl, top_right_in_acuan)

        lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lbl.setGeometry(pos_in_parent.x(), pos_in_parent.y(), lebar_lbl, tinggi_lbl)
        lbl.show()
        lbl.raise_()

    def _rapikan_kontrol_bawah(self, maximized, x_tabel, lebar_tabel, bawah_tabel):
        lbl_fas = getattr(self.ui, "lblFasilitas", None)
        edit_fas = getattr(self.ui, "editFasilitas", None)
        btn_ajukan = getattr(self.ui, "btnAjukan", None)

        if not maximized:
            if lbl_fas is not None and self._geometry_lbl_fasilitas_awal is not None:
                lbl_fas.setGeometry(self._geometry_lbl_fasilitas_awal)
                lbl_fas.setVisible(True)
                lbl_fas.raise_()

            if edit_fas is not None and self._geometry_edit_fasilitas_awal is not None:
                edit_fas.setGeometry(self._geometry_edit_fasilitas_awal)
                edit_fas.setVisible(True)
                edit_fas.raise_()

            if btn_ajukan is not None and self._geometry_btn_ajukan_awal is not None:
                btn_ajukan.setGeometry(self._geometry_btn_ajukan_awal)
                btn_ajukan.setVisible(True)
                btn_ajukan.setEnabled(True)
                btn_ajukan.raise_()
            return

        fas_h = (
            self._geometry_edit_fasilitas_awal.height()
            if self._geometry_edit_fasilitas_awal is not None
            else 28
        )
        btn_w = (
            self._geometry_btn_ajukan_awal.width()
            if self._geometry_btn_ajukan_awal is not None
            else 280
        )
        btn_h = (
            self._geometry_btn_ajukan_awal.height()
            if self._geometry_btn_ajukan_awal is not None
            else 40
        )

        fas_y = bawah_tabel + 10
        btn_y = fas_y + fas_h + 10

        if lbl_fas is not None:
            lbl_w = (
                self._geometry_lbl_fasilitas_awal.width()
                if self._geometry_lbl_fasilitas_awal is not None
                else 75
            )
            lbl_fas.setGeometry(x_tabel, fas_y, lbl_w, fas_h)
            lbl_fas.setVisible(True)
            lbl_fas.raise_()

        if edit_fas is not None:
            edit_x = x_tabel + (
                self._geometry_lbl_fasilitas_awal.width() + 8
                if self._geometry_lbl_fasilitas_awal is not None
                else 83
            )
            edit_w = max(200, lebar_tabel - (edit_x - x_tabel))
            edit_fas.setGeometry(edit_x, fas_y, edit_w, fas_h)
            edit_fas.setVisible(True)
            edit_fas.raise_()

        if btn_ajukan is not None:
            lebar_tombol = min(max(240, btn_w), lebar_tabel)
            btn_x = max(x_tabel, x_tabel + lebar_tabel - lebar_tombol)
            btn_ajukan.setGeometry(btn_x, btn_y, lebar_tombol, btn_h)
            btn_ajukan.setVisible(True)
            btn_ajukan.setEnabled(True)
            btn_ajukan.raise_()

    def _terapkan_layout_konsisten(self):
        if self.isMaximized():
            self._atur_responsif_max()
        else:
            self._kembalikan_geometry_normal()

    def _inisialisasi_layout(self):
        self._terapkan_layout_konsisten()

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

        tabel.setColumnCount(6)

        tabel.setHorizontalHeaderLabels([
            "Kode Ruang",
            "Nama Ruang",
            "Gedung",
            "Kapasitas",
            "Fasilitas",
            "Status"
        ])

        header = tabel.horizontalHeader()

        header.setSectionResizeMode(
            QHeaderView.Fixed
        )
        header.setStretchLastSection(False)

        header.setMinimumHeight(35)
        header.setDefaultAlignment(
            Qt.AlignCenter
        )

        tabel.verticalHeader().setVisible(False)

        tabel.verticalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents
        )

        tabel.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )

        tabel.setSelectionMode(
            QAbstractItemView.SingleSelection
        )

        tabel.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

        tabel.setWordWrap(True)
        tabel.setAlternatingRowColors(False)
        tabel.setSortingEnabled(False)
        tabel.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )
        tabel.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        tabel.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding
        )

        self._atur_kolom_normal()

    def _atur_kolom_normal(self):
        tabel = self.ui.tableWidget

        lebar_normal = [
            120,
            170,
            130,
            100,
            220,
            120,
        ]

        for kolom, lebar in enumerate(lebar_normal):
            tabel.setColumnWidth(
                kolom,
                lebar
            )

    def _atur_kolom_maximize(self):
        if not self.isMaximized():
            return

        tabel = self.ui.tableWidget

        lebar_area = tabel.viewport().width()
        if lebar_area <= 0:
            lebar_area = max(0, tabel.width() - 2)

        if lebar_area <= 0:
            return

        proporsi = [
            0.13,
            0.19,
            0.15,
            0.11,
            0.28,
            0.14,
        ]

        minimum = [
            105,
            145,
            115,
            95,
            190,
            105,
        ]

        lebar_kolom = [
            max(
                minimum[i],
                int(lebar_area * proporsi[i])
            )
            for i in range(6)
        ]

        selisih = lebar_area - sum(lebar_kolom)

        if selisih < 0:
            kelebihan = abs(selisih)
            indeks_pengurangan = [
                4,
                1,
                2,
                0,
                5,
                3,
            ]

            for indeks in indeks_pengurangan:
                ruang_pengurangan = max(
                    0,
                    lebar_kolom[indeks]
                    - minimum[indeks]
                )

                pengurangan = min(
                    kelebihan,
                    ruang_pengurangan
                )

                lebar_kolom[indeks] -= pengurangan
                kelebihan -= pengurangan

                if kelebihan <= 0:
                    break

            while kelebihan > 0:
                col_terlebar = max(range(6), key=lambda c: lebar_kolom[c])
                if lebar_kolom[col_terlebar] <= 60:
                    break
                potong = min(kelebihan, lebar_kolom[col_terlebar] - 60)
                if potong <= 0:
                    break
                lebar_kolom[col_terlebar] -= potong
                kelebihan -= potong

        elif selisih > 0:
            lebar_kolom[4] += selisih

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
            central = self.centralWidget()

            if parent_tabel is None:
                return

            if (
                central is not None
                and parent_tabel is not central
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
            self._sembunyikan_garis_sidebar()

            parent_width = parent_tabel.width()
            parent_height = parent_tabel.height()

            x = self._geometry_tabel_awal.x()
            y = self._geometry_tabel_awal.y()

            margin_kanan = max(
                24,
                self._margin_kanan_awal
            )

            fas_h = (
                self._geometry_edit_fasilitas_awal.height()
                if self._geometry_edit_fasilitas_awal is not None
                else 28
            )
            btn_h = (
                self._geometry_btn_ajukan_awal.height()
                if self._geometry_btn_ajukan_awal is not None
                else 40
            )
            tinggi_area_bawah = 10 + fas_h + 10 + btn_h + 16
            margin_bawah = max(
                24,
                self._margin_bawah_awal,
                tinggi_area_bawah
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
            tabel.show()
            tabel.raise_()

            self._rapikan_kontrol_bawah(
                True,
                x_tabel=x,
                lebar_tabel=lebar_tabel,
                bawah_tabel=y + tinggi_tabel
            )

            self._rapikan_garis_horizontal(
                True,
                x_target=x,
                lebar_target=lebar_tabel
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
            self._pulihkan_widget_normal()
            self.ui.tableWidget.setGeometry(
                self._geometry_tabel_awal
            )
            self.ui.tableWidget.show()
            self.ui.tableWidget.raise_()
            self._atur_kolom_normal()
        finally:
            self._sedang_mengatur = False

    def showEvent(self, event):
        super().showEvent(event)
        if self._sedang_mengatur:
            return
        QTimer.singleShot(0, self._terapkan_layout_konsisten)

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if self._sedang_mengatur:
            return

        self._terapkan_layout_konsisten()

    def changeEvent(self, event):
        super().changeEvent(event)

        if event.type() == QEvent.WindowStateChange:
            QTimer.singleShot(0, self._terapkan_layout_konsisten)
            QTimer.singleShot(80, self._terapkan_layout_konsisten)

    def load_dropdown_gedung(self):
        pilihan_sebelumnya = (
            self.ui.comboGedung.currentText().strip()
        )

        self.ui.comboGedung.blockSignals(True)
        self.ui.comboGedung.clear()
        self.ui.comboGedung.addItem("Semua")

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
                SELECT DISTINCT lokasi_gedung
                FROM ruang
                WHERE lokasi_gedung IS NOT NULL
                  AND TRIM(lokasi_gedung) != ''
                ORDER BY lokasi_gedung ASC
            """)

            rows = cursor.fetchall() or []

            for row in rows:
                if isinstance(row, dict):
                    gedung = row.get("lokasi_gedung")
                else:
                    gedung = row[0]

                if gedung:
                    self.ui.comboGedung.addItem(
                        str(gedung).strip()
                    )

            if pilihan_sebelumnya:
                idx = self.ui.comboGedung.findText(
                    pilihan_sebelumnya,
                    Qt.MatchFixedString
                )

                if idx >= 0:
                    self.ui.comboGedung.setCurrentIndex(idx)

        except Exception as e:
            traceback.print_exc()

            print(
                f"Gagal memuat dropdown gedung: {e}"
            )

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
        self.ui.btnDashboard.clicked.connect(
            self.buka_dashboard
        )

        self.ui.btnDaftarRuang.clicked.connect(
            self.refresh_halaman
        )

        self.ui.btnAjukanPinjam.clicked.connect(
            self.buka_ajukan_kosong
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

        self.ui.btnCari.clicked.connect(
            self.load_data_ruang
        )

        self.ui.editCariRuang.textChanged.connect(
            self.load_data_ruang
        )

        self.ui.comboGedung.currentIndexChanged.connect(
            self.load_data_ruang
        )

        self.ui.spinKapasitas.valueChanged.connect(
            self.load_data_ruang
        )

        self.ui.tableWidget.itemSelectionChanged.connect(
            self.tampilkan_fasilitas
        )

        self.ui.btnAjukan.clicked.connect(
            self.ajukan_ruang_terpilih
        )

        self.connect_menu()

    def connect_menu(self):
        actions = [
            self.ui.actionDashboard,
            self.ui.actionDaftarRuang,
            self.ui.actionAjukanPinjam,
            self.ui.actionRiwayatSaya,
            self.ui.actionJadwalKampus,
            self.ui.actionLihatProfil,
            self.ui.actionLogout,
        ]

        for action in actions:
            if not isinstance(action, QAction):
                continue

            text = action.text().lower()

            if "dashboard" in text:
                action.triggered.connect(
                    self.buka_dashboard
                )

            elif "daftar" in text and "ruang" in text:
                action.triggered.connect(
                    self.refresh_halaman
                )

            elif "ajukan" in text:
                action.triggered.connect(
                    self.buka_ajukan_kosong
                )

            elif "riwayat" in text:
                action.triggered.connect(
                    self.buka_riwayat
                )

            elif "jadwal" in text:
                action.triggered.connect(
                    self.buka_jadwal
                )

            elif "profil" in text:
                action.triggered.connect(
                    self.buka_profil
                )

            elif "logout" in text:
                action.triggered.connect(
                    self.logout
                )

    def load_data_ruang(self):
        keyword = (
            self.ui.editCariRuang.text()
            .strip()
            .lower()
        )

        gedung_filter = (
            self.ui.comboGedung.currentText()
            .strip()
        )

        min_kap = self.ui.spinKapasitas.value()

        conn = None
        cursor = None
        rows = []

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

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Database Error",
                f"Gagal mengambil data ruang.\n\n{e}"
            )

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

        for row in rows:
            (
                id_ruang,
                kode,
                nama,
                gedung,
                kapasitas,
                fasilitas,
                status
            ) = row

            kode = str(kode or "-")
            nama = str(nama or "-")
            gedung = str(gedung or "-")
            fasilitas = str(fasilitas or "-")
            status = str(status or "Tersedia")
            kapasitas = int(kapasitas or 0)

            if keyword:
                if (
                    keyword not in kode.lower()
                    and keyword not in nama.lower()
                ):
                    continue

            if gedung_filter:
                if gedung_filter.lower() not in (
                    "semua",
                    "semua gedung"
                ):
                    if gedung.lower() != gedung_filter.lower():
                        continue

            if min_kap > 0 and kapasitas < min_kap:
                continue

            data = {
                "id_ruang": id_ruang,
                "kode_ruang": kode,
                "nama_ruang": nama,
                "lokasi_gedung": gedung,
                "kapasitas": kapasitas,
                "fasilitas": fasilitas,
                "status_ruang": status,
            }

            self.data_ruang.append(data)

            row_index = tabel.rowCount()
            tabel.insertRow(row_index)

            values = [
                kode,
                nama,
                gedung,
                f"{kapasitas} Org",
                fasilitas,
                status,
            ]

            for col_index, value in enumerate(values):
                item = QTableWidgetItem(str(value))

                item.setData(
                    Qt.UserRole,
                    data
                )

                if col_index in (0, 3, 5):
                    item.setTextAlignment(
                        Qt.AlignCenter
                    )

                tabel.setItem(
                    row_index,
                    col_index,
                    item
                )

        tabel.setUpdatesEnabled(True)
        tabel.viewport().update()

        QTimer.singleShot(
            0,
            self._terapkan_layout_konsisten
        )

    def tampilkan_fasilitas(self):
        row = self.ui.tableWidget.currentRow()

        if row < 0:
            self.ui.editFasilitas.clear()
            return

        item = self.ui.tableWidget.item(row, 0)

        if not item:
            return

        data = item.data(Qt.UserRole)

        if not isinstance(data, dict):
            return

        self.ui.editFasilitas.setText(
            data.get("fasilitas", "-")
        )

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
            if hasattr(self.win, "_terapkan_layout_konsisten"):
                QTimer.singleShot(0, self.win._terapkan_layout_konsisten)
            elif hasattr(self.win, "_kembalikan_geometry_normal"):
                QTimer.singleShot(0, self.win._kembalikan_geometry_normal)
            elif hasattr(self.win, "_perbarui_layout_tabel"):
                QTimer.singleShot(0, self.win._perbarui_layout_tabel)

        self.win.raise_()
        self.win.activateWindow()
        self.close()

    def _buat_controller_ajukan(self, info=None):
        from controller.oki_ajukan_peminjaman import (
            OkiAjukanPeminjamanController
        )

        if not info:
            return OkiAjukanPeminjamanController(self.user)

        id_ruang = info.get("id_ruang")
        kode_ruang = info.get("kode_ruang")
        params = inspect.signature(OkiAjukanPeminjamanController.__init__).parameters
        kwargs = {}

        if "id_ruang_terpilih" in params:
            kwargs["id_ruang_terpilih"] = id_ruang
        elif "id_ruang" in params:
            kwargs["id_ruang"] = id_ruang

        if "kode_ruang_terpilih" in params:
            kwargs["kode_ruang_terpilih"] = kode_ruang
        elif "kode_ruang" in params:
            kwargs["kode_ruang"] = kode_ruang

        try:
            ctrl = OkiAjukanPeminjamanController(self.user, **kwargs)
        except TypeError:
            ctrl = OkiAjukanPeminjamanController(self.user)

        ctrl.id_ruang_terpilih = id_ruang
        ctrl.kode_ruang_terpilih = kode_ruang
        ctrl.ruang_terpilih = info

        for method_name in (
            "pilih_ruang_terpilih",
            "set_ruang_terpilih",
            "_pilih_ruang_awal",
        ):
            fn = getattr(ctrl, method_name, None)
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
            QMessageBox.warning(
                self,
                "Peringatan",
                "Pilih salah satu ruang di tabel terlebih dahulu!"
            )
            return

        item = self.ui.tableWidget.item(row, 0)

        if not item:
            return

        info = item.data(Qt.UserRole)

        if not isinstance(info, dict):
            QMessageBox.warning(
                self,
                "Peringatan",
                "Data ruang tidak ditemukan."
            )
            return

        status = str(
            info.get("status_ruang", "")
        ).strip().lower()

        if status != "tersedia":
            QMessageBox.warning(
                self,
                "Peringatan",
                "Ruang yang dipilih sedang tidak tersedia."
            )
            return

        try:
            self._pindah_halaman(
                self._buat_controller_ajukan(info)
            )

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal membuka halaman pengajuan.\n\n{e}"
            )

    def buka_ajukan_kosong(self):
        try:
            self._pindah_halaman(
                self._buat_controller_ajukan(None)
            )

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal membuka halaman pengajuan.\n\n{e}"
            )

    def buka_dashboard(self):
        try:
            from controller.dashboard_oki import (
                OkiDashboardController
            )

            self._pindah_halaman(
                OkiDashboardController(self.user)
            )

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal membuka dashboard.\n\n{e}"
            )

    def buka_riwayat(self):
        try:
            from controller.oki_riwayat_pengajuan import (
                OkiRiwayatController
            )

            self._pindah_halaman(
                OkiRiwayatController(self.user)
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
                OkiJadwalController
            )

            self._pindah_halaman(
                OkiJadwalController(self.user)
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
                OkiProfilController
            )

            self._pindah_halaman(
                OkiProfilController(self.user)
            )

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal membuka profil.\n\n{e}"
            )

    def logout(self):
        jawaban = QMessageBox.question(
            self,
            "Logout",
            "Apakah kamu yakin ingin logout?",
            QMessageBox.Yes | QMessageBox.No
        )

        if jawaban != QMessageBox.Yes:
            return

        try:
            from controller.login import LoginController

            self.win = LoginController()
            self.win.show()
            self.close()

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal logout.\n\n{e}"
            )