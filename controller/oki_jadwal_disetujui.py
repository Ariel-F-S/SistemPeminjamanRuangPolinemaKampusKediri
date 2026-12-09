from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QFrame, QMessageBox, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView,
    QComboBox, QDateEdit, QPushButton, QLabel, QAction,
    QApplication
)
from PyQt5.QtCore import Qt, QDate, QTimer, QEvent, QPoint

from model.connectiondb import get_db_connection
import ui.jadwal_kampus as _ui_form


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


class OKIJadwalDisetujuiController(_BaseClass):

    def __init__(self, user_data):
        super().__init__()

        self.ui = _UiClass()
        self.ui.setupUi(self)
        self.user = user_data or {}
        self.win = None
        self._sedang_mengatur = False

        self.pakai_filter_tanggal = False

        self._geometry_tabel_normal = None
        self._margin_tabel = None
        self._geometry_parent_tabel_awal = None

        nama_oki = (
            self.user.get("nama_organisasi")
            or self.user.get("nama", "OKI")
        )

        lbl_oki = getattr(self.ui, "lblOki", None)
        self._geometry_lbl_oki_awal = (
            lbl_oki.geometry()
            if isinstance(lbl_oki, QLabel)
            else None
        )

        if isinstance(lbl_oki, QLabel):
            lbl_oki.setText(f"OKI: {nama_oki}")

        self._geometry_garis_header_awal = (
            self.ui.garisHeader.geometry()
            if hasattr(self.ui, "garisHeader") and self.ui.garisHeader is not None
            else None
        )

        self._geometry_garis_filter_awal = (
            self.ui.garisFilter.geometry()
            if hasattr(self.ui, "garisFilter") and self.ui.garisFilter is not None
            else None
        )

        daftar_cmb = self.findChildren(QComboBox)

        self.cmb_ruang = (
            daftar_cmb[0]
            if daftar_cmb
            else None
        )

        if self.cmb_ruang:
            self._load_filter_ruang()

        daftar_dt = self.findChildren(QDateEdit)

        self.dt_filter = (
            daftar_dt[0]
            if daftar_dt
            else None
        )

        if self.dt_filter:
            self.dt_filter.setDate(
                QDate.currentDate()
            )

            self.dt_filter.dateChanged.connect(
                self._aktifkan_filter_tanggal
            )

        for btn in self.findChildren(QPushButton):
            if "cari" in btn.text().lower():
                btn.clicked.connect(
                    self.cari_jadwal
                )
                break

        daftar_tbl = self.findChildren(QTableWidget)

        self.tabel = (
            daftar_tbl[0]
            if daftar_tbl
            else None
        )

        if self.tabel:
            self.tabel.setStyleSheet("""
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

            self.tabel.setColumnCount(6)

            self.tabel.setHorizontalHeaderLabels([
                "Tanggal",
                "Waktu",
                "Ruang",
                "Organisasi (OKI)",
                "Nama Kegiatan",
                "Status"
            ])

            header = self.tabel.horizontalHeader()

            header.setSectionResizeMode(
                QHeaderView.Fixed
            )

            header.setStretchLastSection(False)

            self.tabel.verticalHeader().setVisible(
                False
            )

            self.tabel.setWordWrap(True)
            self.tabel.setAlternatingRowColors(False)
            self.tabel.setSortingEnabled(False)

            self.tabel.setSelectionBehavior(
                QAbstractItemView.SelectRows
            )

            self.tabel.setSelectionMode(
                QAbstractItemView.SingleSelection
            )

            self.tabel.setEditTriggers(
                QAbstractItemView.NoEditTriggers
            )

            self.tabel.setHorizontalScrollBarPolicy(
                Qt.ScrollBarAsNeeded
            )

            self._geometry_tabel_normal = (
                self.tabel.geometry()
            )

            parent_widget = self.tabel.parentWidget()
            self._geometry_parent_tabel_awal = (
                parent_widget.geometry()
                if parent_widget
                else None
            )

            if parent_widget:
                self._margin_tabel = (
                    self.tabel.x(),
                    self.tabel.y(),
                    16,
                    16
                )

            self._atur_lebar_kolom_normal()

        self._sembunyikan_garis_sidebar()

        for nama, fungsi in [
            ("btnDashboard", self.buka_dashboard),
            ("btnDaftarRuang", self.buka_daftar_ruang),
            ("btnAjukanPinjam", self.buka_ajukan_pinjam),
            ("btnRiwayat", self.buka_riwayat),
            ("btnJadwal", self.reset_dan_muat_semua),
            ("btnLogout", self.logout),
        ]:
            btn = getattr(self.ui, nama, None)

            if isinstance(btn, QPushButton):
                btn.clicked.connect(fungsi)

        self._setup_menubar()

        self.load_data()

        QTimer.singleShot(0, self._perbarui_layout_tabel)
        QTimer.singleShot(80, self._perbarui_layout_tabel)
        QTimer.singleShot(180, self._perbarui_layout_tabel)

    def _sembunyikan_garis_sidebar(self):
        batas_x = (
            self._geometry_tabel_normal.x()
            if self._geometry_tabel_normal is not None
            else 500
        )

        for nama in (
            "garisSidebar",
            "garis_sidebar",
            "lineSidebar",
            "line_sidebar",
            "frameSidebar",
            "garisNav",
            "line",
            "line_2",
            "line_3",
        ):
            obj = getattr(self.ui, nama, None)
            if isinstance(obj, QWidget) and obj is not self.tabel:
                geo = obj.geometry()
                if 0 < geo.width() <= 16 and geo.height() >= 30 and geo.x() < batas_x:
                    obj.hide()

        for child in self.findChildren(QWidget):
            if child is self.tabel:
                continue
            if not isinstance(child, QFrame) and "line" not in child.objectName().lower():
                continue
            geo = child.geometry()
            is_vline = (
                (isinstance(child, QFrame) and child.frameShape() == QFrame.VLine)
                or (0 < geo.width() <= 16 and geo.height() >= 30 and geo.height() > geo.width() * 3)
            )
            if is_vline and geo.x() < batas_x:
                child.hide()

    def _rapikan_garis(self, maximized):
        kanan_tabel = (
            self.tabel.x() + self.tabel.width()
            if self.tabel is not None
            else None
        )

        for garis, geo_awal in (
            (getattr(self.ui, "garisHeader", None), self._geometry_garis_header_awal),
            (getattr(self.ui, "garisFilter", None), self._geometry_garis_filter_awal),
        ):
            if garis is None or geo_awal is None:
                continue

            if not maximized:
                garis.setGeometry(geo_awal)
            elif kanan_tabel is not None and kanan_tabel > geo_awal.x():
                garis.setGeometry(
                    geo_awal.x(),
                    geo_awal.y(),
                    max(geo_awal.width(), kanan_tabel - geo_awal.x()),
                    geo_awal.height()
                )
            garis.raise_()

    def _rapikan_lbl_oki(self, maximized):
        lbl = getattr(self.ui, "lblOki", None)
        if not isinstance(lbl, QLabel) or self._geometry_lbl_oki_awal is None:
            return

        if not maximized:
            lbl.setGeometry(self._geometry_lbl_oki_awal)
            lbl.raise_()
            return

        parent_lbl = lbl.parentWidget()
        central = self.centralWidget() if isinstance(self, QMainWindow) else self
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

    def _atur_lebar_kolom_normal(self):
        if not self.tabel:
            return

        header = self.tabel.horizontalHeader()

        header.setSectionResizeMode(
            QHeaderView.Fixed
        )

        header.setStretchLastSection(False)

        lebar = [
            115,
            155,
            190,
            220,
            270,
            120
        ]

        for col, width in enumerate(lebar):
            self.tabel.setColumnWidth(
                col,
                width
            )

    def _atur_lebar_kolom_maximize(self):
        if not self.tabel or not self.isMaximized():
            return

        header = self.tabel.horizontalHeader()

        header.setSectionResizeMode(
            QHeaderView.Fixed
        )

        header.setStretchLastSection(False)

        self.tabel.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        parent_widget = self.tabel.parentWidget()
        if parent_widget and parent_widget.layout() is None and self._margin_tabel:
            kiri, atas, kanan, bawah = self._margin_tabel
            area = parent_widget.contentsRect()
            lebar_maks = max(300, area.width() - kiri - kanan)
            if self.tabel.width() > lebar_maks:
                self.tabel.setGeometry(
                    kiri,
                    atas,
                    lebar_maks,
                    self.tabel.height()
                )

        viewport_width = self.tabel.viewport().width()
        if viewport_width <= 0:
            viewport_width = max(0, self.tabel.width() - 2)

        if viewport_width <= 0:
            return

        proporsi = [
            0.11,
            0.14,
            0.19,
            0.20,
            0.24,
            0.12
        ]

        lebar = [
            max(80, int(viewport_width * p))
            for p in proporsi
        ]

        selisih = viewport_width - sum(lebar)

        if selisih < 0:
            kelebihan = abs(selisih)
            urutan_kurang = [4, 3, 2, 1, 0, 5]
            batas_minimum = [90, 110, 130, 140, 140, 85]

            for col in urutan_kurang:
                if kelebihan <= 0:
                    break

                bisa_kurang = max(0, lebar[col] - batas_minimum[col])
                potong = min(kelebihan, bisa_kurang)
                lebar[col] -= potong
                kelebihan -= potong

            while kelebihan > 0:
                col_terlebar = max(range(len(lebar)), key=lambda c: lebar[c])
                if lebar[col_terlebar] <= 40:
                    break
                potong = min(kelebihan, lebar[col_terlebar] - 40)
                if potong <= 0:
                    break
                lebar[col_terlebar] -= potong
                kelebihan -= potong

        elif selisih > 0:
            lebar[4] += selisih

        for col, width in enumerate(lebar):
            self.tabel.setColumnWidth(
                col,
                max(1, width)
            )

    def _perbarui_layout_tabel(self):
        if not self.tabel or self._sedang_mengatur:
            return

        self._sedang_mengatur = True

        try:
            parent_widget = self.tabel.parentWidget()
            central = self.centralWidget() if isinstance(self, QMainWindow) else None

            if self.isMaximized():
                QApplication.processEvents()

                if (
                    central is not None
                    and central.layout() is None
                ):
                    avail = self.screen().availableGeometry() if self.screen() else None
                    target_w = max(self.width(), avail.width() if avail else 0)
                    target_h = max(self.height(), avail.height() if avail else 0)
                    if target_w > central.width() and target_h > central.height():
                        central.resize(target_w, target_h)

                if (
                    parent_widget
                    and parent_widget.layout() is None
                    and central is not None
                    and parent_widget is not central
                    and self._geometry_parent_tabel_awal
                ):
                    cw = central.width()
                    ch = central.height()
                    px = self._geometry_parent_tabel_awal.x()
                    py = self._geometry_parent_tabel_awal.y()
                    if cw > px and ch > py:
                        parent_widget.setGeometry(
                            px,
                            py,
                            max(450, cw - px),
                            max(300, ch - py)
                        )

                self._rapikan_lbl_oki(True)

                if (
                    parent_widget
                    and parent_widget.layout() is None
                    and self._margin_tabel
                ):
                    kiri, atas, kanan, bawah = (
                        self._margin_tabel
                    )

                    area = parent_widget.contentsRect()

                    lebar = max(
                        300,
                        area.width() - kiri - kanan
                    )

                    tinggi = max(
                        200,
                        area.height() - atas - bawah
                    )

                    self.tabel.setGeometry(
                        kiri,
                        atas,
                        lebar,
                        tinggi
                    )

                self._rapikan_garis(True)
                self._sembunyikan_garis_sidebar()

                self.tabel.setHorizontalScrollBarPolicy(
                    Qt.ScrollBarAlwaysOff
                )

                self._atur_lebar_kolom_maximize()

                QTimer.singleShot(
                    0,
                    self._atur_lebar_kolom_maximize
                )

            else:
                if (
                    parent_widget
                    and parent_widget.layout() is None
                    and central is not None
                    and parent_widget is not central
                    and self._geometry_parent_tabel_awal
                ):
                    parent_widget.setGeometry(
                        self._geometry_parent_tabel_awal
                    )

                self._rapikan_lbl_oki(False)

                if (
                    parent_widget
                    and parent_widget.layout() is None
                    and self._geometry_tabel_normal
                ):
                    self.tabel.setGeometry(
                        self._geometry_tabel_normal
                    )

                self._rapikan_garis(False)
                self._sembunyikan_garis_sidebar()

                self.tabel.setHorizontalScrollBarPolicy(
                    Qt.ScrollBarAsNeeded
                )

                self._atur_lebar_kolom_normal()
        finally:
            self._sedang_mengatur = False

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if self._sedang_mengatur:
            return

        QTimer.singleShot(
            0,
            self._perbarui_layout_tabel
        )

    def changeEvent(self, event):
        super().changeEvent(event)

        if event.type() == QEvent.WindowStateChange:
            QTimer.singleShot(
                0,
                self._perbarui_layout_tabel
            )
            QTimer.singleShot(
                80,
                self._perbarui_layout_tabel
            )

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

            elif "daftar ruang" in teks:
                act.triggered.connect(
                    self.buka_daftar_ruang
                )

            elif "ajukan" in teks:
                act.triggered.connect(
                    self.buka_ajukan_pinjam
                )

            elif "riwayat" in teks:
                act.triggered.connect(
                    self.buka_riwayat
                )

            elif "jadwal" in teks:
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

    def _load_filter_ruang(self):
        self.cmb_ruang.clear()

        self.cmb_ruang.addItem(
            "Semua Ruang",
            None
        )

        conn = None
        cursor = None

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT
                    id_ruang,
                    kode_ruang,
                    nama_ruang
                FROM ruang
                ORDER BY kode_ruang ASC
            """)

            rows = cursor.fetchall() or []

            for r in rows:
                self.cmb_ruang.addItem(
                    f"{r[1]} - {r[2]}",
                    r[0]
                )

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
        id_ruang = (
            self.cmb_ruang.currentData()
            if self.cmb_ruang
            else None
        )

        tgl_pilih = (
            self.dt_filter.date().toPyDate()
            if (
                self.dt_filter
                and self.pakai_filter_tanggal
            )
            else None
        )

        conn = None
        cursor = None

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            sql = """
                SELECT
                    p.tanggal_mulai,
                    p.tanggal_selesai,
                    r.kode_ruang,
                    r.nama_ruang,
                    COALESCE(u.nama_organisasi, u.nama),
                    p.nama_kegiatan,
                    p.status_pengajuan
                FROM pengajuan_peminjaman p
                JOIN ruang r
                    ON p.id_ruang = r.id_ruang
                JOIN pengguna u
                    ON p.id_oki = u.id_pengguna
                WHERE p.status_pengajuan
                    IN ('Disetujui', 'Selesai')
            """

            params = []

            if id_ruang:
                sql += """
                    AND p.id_ruang = %s
                """

                params.append(id_ruang)

            if tgl_pilih:
                sql += """
                    AND DATE(p.tanggal_mulai) = %s
                """

                params.append(tgl_pilih)

            sql += """
                ORDER BY p.tanggal_mulai ASC
            """

            cursor.execute(
                sql,
                tuple(params)
            )

            rows = cursor.fetchall() or []

        except Exception as e:
            QMessageBox.critical(
                self,
                "Gagal Memuat Jadwal",
                f"Data jadwal gagal dimuat.\n\n{e}"
            )
            return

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

                if row[0] and row[1]:
                    tgl_str = row[0].strftime(
                        "%d-%m-%Y"
                    )

                    jam_str = (
                        f"{row[0].strftime('%H:%M')} "
                        f"- {row[1].strftime('%H:%M')}"
                    )
                else:
                    tgl_str = "-"
                    jam_str = "-"

                ruang_str = (
                    f"{row[2] or '-'} - "
                    f"{row[3] or '-'}"
                )

                items = [
                    tgl_str,
                    jam_str,
                    ruang_str,
                    str(row[4] or "-"),
                    str(row[5] or "-"),
                    str(row[6] or "-")
                ]

                for col, val in enumerate(items):
                    item = QTableWidgetItem(val)

                    if col in (0, 1, 5):
                        item.setTextAlignment(
                            Qt.AlignCenter
                        )

                    self.tabel.setItem(
                        idx,
                        col,
                        item
                    )

            self.tabel.resizeRowsToContents()

        finally:
            self.tabel.setUpdatesEnabled(True)
            self.tabel.viewport().update()

        QTimer.singleShot(
            0,
            self._perbarui_layout_tabel
        )

    def _pindah_halaman(self, controller_baru):
        sedang_max = self.isMaximized()
        geometri_normal = self.normalGeometry()

        self.win = controller_baru

        if sedang_max:
            self.win.showMaximized()
            if hasattr(self.win, "_perbarui_layout_tabel"):
                QTimer.singleShot(0, self.win._perbarui_layout_tabel)
                QTimer.singleShot(80, self.win._perbarui_layout_tabel)
                QTimer.singleShot(180, self.win._perbarui_layout_tabel)
            elif hasattr(self.win, "_atur_responsif_max"):
                QTimer.singleShot(0, self.win._atur_responsif_max)
                QTimer.singleShot(80, self.win._atur_responsif_max)
                QTimer.singleShot(180, self.win._atur_responsif_max)
        else:
            if geometri_normal.isValid() and not geometri_normal.isEmpty():
                self.win.setGeometry(geometri_normal)
            self.win.show()

        self.win.raise_()
        self.win.activateWindow()
        self.close()

    def buka_dashboard(self):
        from controller.dashboard_oki import (
            DashboardOKIController
        )

        self._pindah_halaman(
            DashboardOKIController(self.user)
        )

    def buka_daftar_ruang(self):
        from controller.oki_lihat_ruang import (
            OkiLihatRuangController
        )

        self._pindah_halaman(
            OkiLihatRuangController(self.user)
        )

    def buka_ajukan_pinjam(self):
        from controller.oki_ajukan_peminjaman import (
            OkiAjukanPeminjamanController
        )

        self._pindah_halaman(
            OkiAjukanPeminjamanController(self.user)
        )

    def buka_riwayat(self):
        from controller.oki_riwayat_pengajuan import (
            OkiRiwayatPengajuanController
        )

        self._pindah_halaman(
            OkiRiwayatPengajuanController(self.user)
        )

    def buka_profil(self):
        from controller.oki_lihat_profil import (
            OkiLihatProfilController
        )

        self._pindah_halaman(
            OkiLihatProfilController(self.user)
        )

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


OkiJadwalDisetujuiController = (
    OKIJadwalDisetujuiController
)

OkiJadwalController = (
    OKIJadwalDisetujuiController
)