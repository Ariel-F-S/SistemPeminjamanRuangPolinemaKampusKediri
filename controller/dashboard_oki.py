import traceback
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QFrame, QMessageBox, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QAction, QLabel, QApplication
)
from PyQt5.QtCore import Qt, QEvent, QTimer, QPoint

import ui.dashboard_oki as _ui_form
from model.connectiondb import get_db_connection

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


class DashboardOKIController(_BaseClass):
    def __init__(self, user_data):
        super().__init__()
        self.ui = _UiClass()
        self.ui.setupUi(self)

        self.user = user_data or {}
        self.win = None
        self._sedang_mengatur = False

        self.setWindowTitle("Dashboard OKI - POLINEMA PSDKU KEDIRI")
        self.setMinimumSize(640, 420)

        nama_oki = self.user.get("nama_organisasi") or self.user.get("nama", "OKI")
        self.ui.lblOki.setText(f"OKI: {nama_oki}")

        # Rekam state awal UI Designer
        self._geometry_tabel_awal = self.ui.tableWidget.geometry()
        self._geometry_lbl_oki_awal = self.ui.lblOki.geometry() if getattr(self.ui, "lblOki", None) else None
        parent_tbl = self.ui.tableWidget.parentWidget()
        self._geometry_parent_tabel_awal = parent_tbl.geometry() if parent_tbl else None

        acuan = self.centralWidget() if isinstance(self, QMainWindow) else self
        self._widget_awal = [
            (w, w.parentWidget(), w.geometry(), not w.isHidden())
            for w in (acuan.findChildren(QWidget) if acuan else [])
        ]
        self._geometry_garis_awal = self._temukan_garis_horizontal()
        self._kartu_ringkasan_awal = self._temukan_kartu_ringkasan()

        self.setup_table()
        self.connect_signals()
        self._setup_menubar()
        self.load_data()

        for delay in (0, 80, 180):
            QTimer.singleShot(delay, self._terapkan_layout_konsisten)

    def _temukan_kartu_ringkasan(self):
        labels = [
            getattr(self.ui, nama, None)
            for nama in ("lblDiajukan", "lblDisetujui", "lblDitolak")
        ]
        labels = [lbl for lbl in labels if isinstance(lbl, QLabel)]
        if len(labels) < 3:
            return []

        parent_tbl = self.ui.tableWidget.parentWidget()
        kartu = []
        for lbl in labels:
            target = lbl
            parent = lbl.parentWidget()
            # Cek apakah label dibungkus QFrame/QWidget kartu tersendiri
            if (
                parent is not None
                and parent is not parent_tbl
                and parent is not self.centralWidget()
                and parent is not self
                and 120 <= parent.width() <= 400
                and 35 <= parent.height() <= 140
            ):
                target = parent
            kartu.append((target, target.geometry(), lbl, lbl.geometry()))

        kartu.sort(key=lambda item: item[1].x())
        return kartu

    def _rapikan_kartu_ringkasan(self, maximized, x_target=None, lebar_target=None):
        if not self._kartu_ringkasan_awal:
            return

        if not maximized:
            for target, geo_target, lbl, geo_lbl in self._kartu_ringkasan_awal:
                target.setGeometry(geo_target)
                if lbl is not target:
                    lbl.setGeometry(geo_lbl)
                lbl.setAlignment(Qt.AlignCenter)
                target.show()
                target.raise_()
            return

        geo_tbl = self.ui.tableWidget.geometry()
        x_awal = x_target if x_target is not None else geo_tbl.x()
        total_lebar = lebar_target if lebar_target is not None else geo_tbl.width()
        jumlah = len(self._kartu_ringkasan_awal)
        gap = 18

        lebar_kartu = max(140, (total_lebar - gap * (jumlah - 1)) // jumlah)
        sisa_px = max(0, total_lebar - (lebar_kartu * jumlah + gap * (jumlah - 1)))

        curr_x = x_awal
        for idx, (target, geo_target, lbl, _) in enumerate(self._kartu_ringkasan_awal):
            w_item = lebar_kartu + (1 if idx < sisa_px else 0)
            target.setGeometry(curr_x, geo_target.y(), w_item, geo_target.height())
            if lbl is not target:
                lbl.setGeometry(0, 0, w_item, geo_target.height())
            lbl.setAlignment(Qt.AlignCenter)
            target.show()
            target.raise_()
            curr_x += w_item + gap

    def _sembunyikan_nomor_baris(self):
        tabel = getattr(self.ui, "tableWidget", None)
        if tabel:
            vh = tabel.verticalHeader()
            vh.setVisible(False)
            vh.hide()
            vh.setFixedWidth(0)
            vh.setMaximumWidth(0)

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
            if child and child is not self.ui.tableWidget and child not in self._geometry_garis_awal:
                if terlihat_awal and not child.isHidden():
                    child.raise_()

    def _sembunyikan_garis_sidebar(self):
        central = self.centralWidget() if isinstance(self, QMainWindow) else self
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
        central = self.centralWidget() if isinstance(self, QMainWindow) else self
        parent_tbl = self.ui.tableWidget.parentWidget()
        batas_kiri = self._geometry_tabel_awal.x() - 20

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
        if not self._geometry_garis_awal:
            return
        if not maximized:
            for garis, geo_awal in self._geometry_garis_awal.items():
                if garis:
                    garis.setGeometry(geo_awal)
                    garis.show()
                    garis.raise_()
            return

        geo_tbl = self.ui.tableWidget.geometry()
        x_target = x_target if x_target is not None else geo_tbl.x()
        lebar_target = lebar_target if lebar_target is not None else geo_tbl.width()
        parent_tbl = self.ui.tableWidget.parentWidget()

        for garis, geo_awal in self._geometry_garis_awal.items():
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
        if not isinstance(lbl, QLabel) or self._geometry_lbl_oki_awal is None:
            return
        if not maximized:
            lbl.setGeometry(self._geometry_lbl_oki_awal)
            lbl.show()
            lbl.raise_()
            return

        parent_lbl = lbl.parentWidget()
        acuan = self.centralWidget() if isinstance(self, QMainWindow) else self
        if parent_lbl and acuan:
            w_lbl = max(lbl.width(), lbl.sizeHint().width(), 150)
            h_lbl = max(self._geometry_lbl_oki_awal.height(), lbl.height(), 24)
            pos = acuan.mapTo(parent_lbl, QPoint(max(16, acuan.width() - w_lbl - 24), max(8, self._geometry_lbl_oki_awal.y())))
            lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            lbl.setGeometry(pos.x(), pos.y(), w_lbl, h_lbl)
            lbl.show()
            lbl.raise_()

    def _terapkan_layout_konsisten(self):
        self._sembunyikan_nomor_baris()
        self._atur_responsif_max() if self.isMaximized() else self._kembalikan_geometry_normal()

    def _inisialisasi_layout(self):
        self._terapkan_layout_konsisten()

    def setup_table(self):
        tabel = self.ui.tableWidget
        tabel.setStyleSheet(TABLE_STYLE)
        tabel.setColumnCount(5)
        tabel.setHorizontalHeaderLabels(["ID", "Nama Kegiatan", "Ruang", "Waktu Pinjam", "Status"])

        header = tabel.horizontalHeader()
        for col in range(5):
            header.setSectionResizeMode(col, QHeaderView.Fixed)
        header.setMinimumHeight(35)
        header.setDefaultAlignment(Qt.AlignCenter)

        self._sembunyikan_nomor_baris()
        tabel.verticalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        tabel.setWordWrap(True)
        tabel.setSelectionBehavior(QAbstractItemView.SelectRows)
        tabel.setSelectionMode(QAbstractItemView.SingleSelection)
        tabel.setEditTriggers(QAbstractItemView.NoEditTriggers)
        tabel.setAlternatingRowColors(False)
        tabel.setSortingEnabled(False)
        tabel.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        tabel.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        tabel.doubleClicked.connect(self.buka_detail_pengajuan)
        self._atur_kolom_normal()

    def _atur_kolom_normal(self):
        for col, w in enumerate((60, 230, 160, 220, 120)):
            self.ui.tableWidget.setColumnWidth(col, w)

    def _atur_kolom_maximize(self):
        if not self.isMaximized():
            return
        tabel = self.ui.tableWidget
        w_area = tabel.viewport().width() or max(0, tabel.width() - 2)
        if w_area <= 0:
            return

        proporsi = (0.07, 0.30, 0.20, 0.27, 0.16)
        minimum = (65, 220, 180, 250, 140)
        lebar_kolom = [max(minimum[i], int(w_area * proporsi[i])) for i in range(5)]
        selisih = w_area - sum(lebar_kolom)

        if selisih < 0:
            kelebihan = abs(selisih)
            for col in (1, 2, 3, 4, 0):
                potong = min(kelebihan, max(0, lebar_kolom[col] - minimum[col]))
                lebar_kolom[col] -= potong
                kelebihan -= potong
                if kelebihan <= 0:
                    break
            while kelebihan > 0:
                col_max = max(range(5), key=lambda c: lebar_kolom[c])
                if lebar_kolom[col_max] <= 60:
                    break
                potong = min(kelebihan, lebar_kolom[col_max] - 60)
                lebar_kolom[col_max] -= potong
                kelebihan -= potong
        elif selisih > 0:
            lebar_kolom[1] += selisih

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
            central = self.centralWidget() if isinstance(self, QMainWindow) else self
            if not parent_tbl:
                return

            if central and parent_tbl is not central and self._geometry_parent_tabel_awal:
                cw, ch = central.width(), central.height()
                px, py = self._geometry_parent_tabel_awal.x(), self._geometry_parent_tabel_awal.y()
                if cw > px and ch > py:
                    parent_tbl.setGeometry(px, py, max(450, cw - px), max(300, ch - py))

            self._sembunyikan_garis_sidebar()
            self._rapikan_lbl_oki(True)

            x, y = self._geometry_tabel_awal.x(), self._geometry_tabel_awal.y()
            w_tbl = max(320, parent_tbl.width() - x - 16)
            h_tbl = max(140, parent_tbl.height() - y - 16)
            tabel.setGeometry(x, y, w_tbl, h_tbl)
            tabel.show()
            tabel.raise_()
            self._sembunyikan_nomor_baris()

            self._rapikan_kartu_ringkasan(True, x_target=x, lebar_target=w_tbl)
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
            self.ui.tableWidget.setGeometry(self._geometry_tabel_awal)
            self.ui.tableWidget.show()
            self.ui.tableWidget.raise_()
            self._rapikan_kartu_ringkasan(False)
            self._sembunyikan_nomor_baris()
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

    def connect_signals(self):
        koneksi = [
            (self.ui.btnDashboard.clicked, self.load_data),
            (self.ui.btnDaftarRuang.clicked, self.buka_daftar_ruang),
            (self.ui.btnAjukanPinjam.clicked, self.buka_ajukan_pinjam),
            (self.ui.btnRiwayat.clicked, self.buka_riwayat),
            (self.ui.btnJadwal.clicked, self.buka_jadwal),
            (self.ui.btnLogout.clicked, self.logout),
        ]
        for signal, slot in koneksi:
            signal.connect(slot)

    def _setup_menubar(self):
        routes = [
            (("dashboard",), self.load_data),
            (("daftar ruang",), self.buka_daftar_ruang),
            (("ajukan",), self.buka_ajukan_pinjam),
            (("riwayat",), self.buka_riwayat),
            (("jadwal",), self.buka_jadwal),
            (("profil",), self.buka_profil),
            (("logout", "keluar"), self.logout),
        ]
        for act in self.findChildren(QAction):
            teks = act.text().lower().replace("&", "").strip()
            for keys, slot in routes:
                if any(k in teks for k in keys):
                    act.triggered.connect(slot)
                    break

    def load_data(self):
        id_oki = self.user.get("id_pengguna")
        if not id_oki:
            return QMessageBox.warning(self, "Data Pengguna", "ID pengguna OKI tidak ditemukan.")

        conn = cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT status_pengajuan, COUNT(*) FROM pengajuan_peminjaman WHERE id_oki = %s GROUP BY status_pengajuan",
                (id_oki,)
            )
            stat = {"Menunggu": 0, "Disetujui": 0, "Ditolak": 0, "Selesai": 0}
            for status, jml in cursor.fetchall():
                stat[status] = jml

            self.ui.lblDiajukan.setText(f"Diajukan: {sum(stat.values())}")
            self.ui.lblDisetujui.setText(f"Disetujui: {stat['Disetujui'] + stat['Selesai']}")
            self.ui.lblDitolak.setText(f"Ditolak: {stat['Ditolak']}")

            cursor.execute("""
                SELECT p.id_pengajuan, p.nama_kegiatan, r.kode_ruang, r.nama_ruang,
                       p.tanggal_mulai, p.tanggal_selesai, p.status_pengajuan
                FROM pengajuan_peminjaman p
                JOIN ruang r ON p.id_ruang = r.id_ruang
                WHERE p.id_oki = %s ORDER BY p.id_pengajuan ASC
            """, (id_oki,))
            rows = cursor.fetchall() or []

            tabel = self.ui.tableWidget
            tabel.setUpdatesEnabled(False)
            tabel.setRowCount(len(rows))

            for r_idx, row in enumerate(rows):
                tgl_m = row[4].strftime("%d-%m-%Y %H:%M") if hasattr(row[4], "strftime") else (str(row[4]) if row[4] else "-")
                tgl_s = row[5].strftime("%H:%M") if hasattr(row[5], "strftime") else (str(row[5]) if row[5] else "-")
                vals = [str(row[0]), str(row[1] or "-"), f"{row[2]} - {row[3]}", f"{tgl_m} s/d {tgl_s}", str(row[6] or "-")]

                for col, val in enumerate(vals):
                    item = QTableWidgetItem(val)
                    item.setData(Qt.UserRole, row[0])
                    if col in (0, 3, 4):
                        item.setTextAlignment(Qt.AlignCenter)
                    tabel.setItem(r_idx, col, item)

            self._sembunyikan_nomor_baris()
            tabel.resizeRowsToContents()
            self._sembunyikan_nomor_baris()
            tabel.setUpdatesEnabled(True)
            tabel.viewport().update()
            QTimer.singleShot(0, self._terapkan_layout_konsisten)
        except Exception:
            self.ui.tableWidget.setUpdatesEnabled(True)
            print("Terjadi kesalahan saat memuat Dashboard OKI:")
            traceback.print_exc()
            QMessageBox.warning(self, "Gagal Memuat Data", "Data dashboard OKI gagal dimuat.")
        finally:
            if cursor:
                try:
                    cursor.close()
                except Exception:
                    pass
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass

    def buka_detail_pengajuan(self):
        row_idx = self.ui.tableWidget.currentRow()
        if row_idx < 0:
            return
        item = self.ui.tableWidget.item(row_idx, 0)
        if item:
            from controller.dialog_detail_pengajuan import DialogDetailPengajuanController
            DialogDetailPengajuanController(item.data(Qt.UserRole), parent=self).exec_()

    def _pindah_halaman(self, controller_cls):
        sedang_max = self.isMaximized()
        geo_norm = self.normalGeometry()
        self.win = controller_cls(self.user)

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

    def buka_daftar_ruang(self):
        from controller.oki_lihat_ruang import OkiLihatRuangController
        self._pindah_halaman(OkiLihatRuangController)

    def buka_ajukan_pinjam(self):
        from controller.oki_ajukan_peminjaman import OkiAjukanPeminjamanController
        self._pindah_halaman(OkiAjukanPeminjamanController)

    def buka_riwayat(self):
        from controller.oki_riwayat_pengajuan import OkiRiwayatPengajuanController
        self._pindah_halaman(OkiRiwayatPengajuanController)

    def buka_jadwal(self):
        from controller.oki_jadwal_disetujui import OKIJadwalDisetujuiController
        self._pindah_halaman(OKIJadwalDisetujuiController)

    def buka_profil(self):
        from controller.oki_lihat_profil import OkiLihatProfilController
        self._pindah_halaman(OkiLihatProfilController)

    def logout(self):
        if QMessageBox.question(self, "Konfirmasi Logout", "Apakah Anda yakin ingin keluar dari sistem?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            from controller.login import LoginController
            self.win = LoginController()
            self.win.show()
            self.close()


DashboardOkiController = DashboardOKIController
OkiDashboardController = DashboardOKIController