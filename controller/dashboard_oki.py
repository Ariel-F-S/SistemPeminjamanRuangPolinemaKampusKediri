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
    QLabel,
    QApplication,
)
from PyQt5.QtCore import Qt, QEvent, QTimer, QPoint

import ui.dashboard_oki as _ui_form
from model.connectiondb import get_db_connection


_ui_name = [
    n for n in dir(_ui_form)
    if n.startswith("Ui_")
][0]

_UiClass = getattr(
    _ui_form,
    _ui_name
)

_BaseClass = (
    QMainWindow
    if _ui_name == "Ui_MainWindow"
    else QWidget
)


class DashboardOKIController(_BaseClass):
    def __init__(self, user_data):
        super().__init__()

        self.ui = _UiClass()
        self.ui.setupUi(self)

        self.user = user_data or {}
        self.win = None
        self._sedang_mengatur = False

        self.setWindowTitle(
            "Dashboard OKI - POLINEMA PSDKU KEDIRI"
        )
        self.setMinimumSize(640, 420)

        nama_oki = (
            self.user.get("nama_organisasi")
            or self.user.get("nama", "OKI")
        )

        self.ui.lblOki.setText(
            f"OKI: {nama_oki}"
        )

        self._geometry_tabel_awal = (
            self.ui.tableWidget.geometry()
        )

        self._geometry_lbl_oki_awal = (
            self.ui.lblOki.geometry()
            if hasattr(self.ui, "lblOki") and self.ui.lblOki is not None
            else None
        )

        parent_tabel = (
            self.ui.tableWidget.parentWidget()
        )

        self._geometry_parent_tabel_awal = (
            parent_tabel.geometry()
            if parent_tabel is not None
            else None
        )

        self._widget_awal = self._rekam_widget_awal()
        self._geometry_garis_awal = self._temukan_garis_horizontal()

        self.setup_table()
        self.connect_signals()
        self._setup_menubar()
        self.load_data()

        QTimer.singleShot(0, self._terapkan_layout_konsisten)
        QTimer.singleShot(80, self._terapkan_layout_konsisten)
        QTimer.singleShot(180, self._terapkan_layout_konsisten)

    def _sembunyikan_nomor_baris(self):
        tabel = getattr(self.ui, "tableWidget", None)
        if tabel is None:
            return
        vh = tabel.verticalHeader()
        vh.setVisible(False)
        vh.hide()
        vh.setFixedWidth(0)
        vh.setMaximumWidth(0)

    def _rekam_widget_awal(self):
        acuan = self.centralWidget() if isinstance(self, QMainWindow) else self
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
            if child is None:
                continue
            if child is self.ui.tableWidget:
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
        central = self.centralWidget() if isinstance(self, QMainWindow) else self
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
        central = self.centralWidget() if isinstance(self, QMainWindow) else self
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
        acuan = self.centralWidget() if isinstance(self, QMainWindow) else self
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

    def _terapkan_layout_konsisten(self):
        self._sembunyikan_nomor_baris()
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

        tabel.setColumnCount(5)

        tabel.setHorizontalHeaderLabels([
            "ID",
            "Nama Kegiatan",
            "Ruang",
            "Waktu Pinjam",
            "Status"
        ])

        header = tabel.horizontalHeader()

        for kolom in range(5):
            header.setSectionResizeMode(
                kolom,
                QHeaderView.Fixed
            )

        header.setMinimumHeight(35)
        header.setDefaultAlignment(
            Qt.AlignCenter
        )

        self._sembunyikan_nomor_baris()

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
        tabel.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )
        tabel.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        tabel.doubleClicked.connect(
            self.buka_detail_pengajuan
        )

        self._atur_kolom_normal()

    def _atur_kolom_normal(self):
        tabel = self.ui.tableWidget

        lebar_normal = [
            60,
            230,
            160,
            220,
            120,
        ]

        for kolom, lebar in enumerate(
            lebar_normal
        ):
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
            0.07,
            0.30,
            0.20,
            0.27,
            0.16,
        ]

        minimum = [
            65,
            220,
            180,
            250,
            140,
        ]

        lebar_kolom = [
            max(minimum[i], int(lebar_area * proporsi[i]))
            for i in range(5)
        ]

        selisih = lebar_area - sum(lebar_kolom)

        if selisih < 0:
            kelebihan = abs(selisih)

            kolom_fleksibel = [1, 2, 3, 4, 0]

            for kolom in kolom_fleksibel:
                bisa_dikurangi = max(
                    0,
                    lebar_kolom[kolom] - minimum[kolom]
                )

                pengurangan = min(
                    kelebihan,
                    bisa_dikurangi
                )

                lebar_kolom[kolom] -= (
                    pengurangan
                )

                kelebihan -= pengurangan

                if kelebihan <= 0:
                    break

            while kelebihan > 0:
                col_terlebar = max(range(5), key=lambda c: lebar_kolom[c])
                if lebar_kolom[col_terlebar] <= 60:
                    break
                potong = min(kelebihan, lebar_kolom[col_terlebar] - 60)
                if potong <= 0:
                    break
                lebar_kolom[col_terlebar] -= potong
                kelebihan -= potong

        elif selisih > 0:
            lebar_kolom[1] += selisih

        for kolom, lebar in enumerate(
            lebar_kolom
        ):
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
            central = self.centralWidget() if isinstance(self, QMainWindow) else self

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

            self._sembunyikan_garis_sidebar()
            self._rapikan_lbl_oki(True)

            parent_width = parent_tabel.width()
            parent_height = parent_tabel.height()

            x = self._geometry_tabel_awal.x()
            y = self._geometry_tabel_awal.y()

            margin_kanan = 16
            margin_bawah = 16

            lebar_tabel = max(
                320,
                parent_width - x - margin_kanan
            )

            tinggi_tabel = max(
                140,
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
            self._sembunyikan_nomor_baris()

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
            self._sembunyikan_nomor_baris()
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

    def connect_signals(self):
        self.ui.btnDashboard.clicked.connect(
            self.load_data
        )

        self.ui.btnDaftarRuang.clicked.connect(
            self.buka_daftar_ruang
        )

        self.ui.btnAjukanPinjam.clicked.connect(
            self.buka_ajukan_pinjam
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
                    self.load_data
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
                    self.buka_jadwal
                )

            elif "profil" in teks:
                act.triggered.connect(
                    self.buka_profil
                )

            elif (
                "logout" in teks
                or "keluar" in teks
            ):
                act.triggered.connect(
                    self.logout
                )

    def format_tanggal(
        self,
        tanggal,
        format_tanggal
    ):
        if tanggal is None:
            return "-"

        if hasattr(
            tanggal,
            "strftime"
        ):
            return tanggal.strftime(
                format_tanggal
            )

        return str(tanggal)

    def load_data(self):
        conn = None
        cursor = None

        try:
            id_oki = self.user.get(
                "id_pengguna"
            )

            if not id_oki:
                QMessageBox.warning(
                    self,
                    "Data Pengguna",
                    "ID pengguna OKI tidak ditemukan."
                )
                return

            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT status_pengajuan, COUNT(*)
                FROM pengajuan_peminjaman
                WHERE id_oki = %s
                GROUP BY status_pengajuan
                """,
                (id_oki,)
            )

            stat = {
                "Menunggu": 0,
                "Disetujui": 0,
                "Ditolak": 0,
                "Selesai": 0
            }

            for row in cursor.fetchall():
                stat[row[0]] = row[1]

            self.ui.lblDiajukan.setText(
                f"Diajukan: {sum(stat.values())}"
            )

            self.ui.lblDisetujui.setText(
                "Disetujui: "
                f"{stat['Disetujui'] + stat['Selesai']}"
            )

            self.ui.lblDitolak.setText(
                f"Ditolak: {stat['Ditolak']}"
            )

            sql = """
                SELECT
                    p.id_pengajuan,
                    p.nama_kegiatan,
                    r.kode_ruang,
                    r.nama_ruang,
                    p.tanggal_mulai,
                    p.tanggal_selesai,
                    p.status_pengajuan
                FROM pengajuan_peminjaman p
                JOIN ruang r
                    ON p.id_ruang = r.id_ruang
                WHERE p.id_oki = %s
                ORDER BY p.id_pengajuan ASC
            """

            cursor.execute(
                sql,
                (id_oki,)
            )

            rows = cursor.fetchall() or []

            tabel = self.ui.tableWidget

            tabel.setUpdatesEnabled(False)
            tabel.setRowCount(0)

            for row in rows:
                tanggal_mulai = (
                    self.format_tanggal(
                        row[4],
                        "%d-%m-%Y %H:%M"
                    )
                )

                tanggal_selesai = (
                    self.format_tanggal(
                        row[5],
                        "%H:%M"
                    )
                )

                waktu = (
                    f"{tanggal_mulai} "
                    f"s/d {tanggal_selesai}"
                )

                values = [
                    str(row[0]),
                    str(row[1] or "-"),
                    f"{row[2]} - {row[3]}",
                    waktu,
                    str(row[6] or "-")
                ]

                row_index = tabel.rowCount()

                tabel.insertRow(
                    row_index
                )

                for kolom, value in enumerate(
                    values
                ):
                    item = QTableWidgetItem(
                        value
                    )

                    item.setData(
                        Qt.UserRole,
                        row[0]
                    )

                    if kolom in (0, 3, 4):
                        item.setTextAlignment(
                            Qt.AlignCenter
                        )

                    tabel.setItem(
                        row_index,
                        kolom,
                        item
                    )

            self._sembunyikan_nomor_baris()
            tabel.resizeRowsToContents()
            self._sembunyikan_nomor_baris()

            tabel.setUpdatesEnabled(True)
            tabel.viewport().update()

            QTimer.singleShot(
                0,
                self._terapkan_layout_konsisten
            )

        except Exception:
            self.ui.tableWidget.setUpdatesEnabled(
                True
            )

            print(
                "Terjadi kesalahan saat "
                "memuat Dashboard OKI:"
            )

            traceback.print_exc()

            QMessageBox.warning(
                self,
                "Gagal Memuat Data",
                "Data dashboard OKI gagal dimuat."
            )

        finally:
            if cursor is not None:
                try:
                    cursor.close()
                except Exception:
                    pass

            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def buka_detail_pengajuan(self):
        row_idx = (
            self.ui.tableWidget.currentRow()
        )

        if row_idx < 0:
            return

        item = self.ui.tableWidget.item(
            row_idx,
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

    def buka_jadwal(self):
        from controller.oki_jadwal_disetujui import (
            OKIJadwalDisetujuiController
        )

        self._pindah_halaman(
            OKIJadwalDisetujuiController(self.user)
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
            "Apakah Anda yakin ingin keluar "
            "dari sistem?",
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


DashboardOkiController = DashboardOKIController
OkiDashboardController = DashboardOKIController