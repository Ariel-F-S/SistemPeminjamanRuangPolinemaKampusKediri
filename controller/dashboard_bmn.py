import traceback
from PyQt5.QtWidgets import (
    QMainWindow, QMessageBox, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QAction, QLabel, QPushButton,
    QHBoxLayout, QSizePolicy, QApplication
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt, QEvent, QTimer, QPoint, QSize

from ui.dashboard_bmn import Ui_MainWindow
from model.User import User

TINGGI_BARIS_NORMAL = 28
TINGGI_BARIS_MAKS = 48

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


class DashboardBMNController(QMainWindow):
    def __init__(self, user=None):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user or {}
        self.model = User()
        self.win = None
        self.login_win = None
        self.setWindowTitle("Dashboard BMN - POLINEMA PSDKU KEDIRI")

        self._sidebar_buttons = [
            getattr(self.ui, f"pushButton{s}")
            for s in ("", "_2", "_3", "_4", "_5")
            if getattr(self.ui, f"pushButton{s}", None) is not None
        ]
        self._lbl_bmn = next(
            (getattr(self.ui, n) for n in ("lblBmn", "lblBMN", "lblUser", "lblNamaUser", "lblRole", "lblOki")
             if isinstance(getattr(self.ui, n, None), QLabel)), None
        )

        # Simpan state awal
        widget_names = (
            "label", "label_2", "label_3", "label_4", "label_5",
            "label_6", "label_7", "label_8", "label_9",
            "frame", "frame_2", "frame_3", "tableWidget",
            "pushButton", "pushButton_2", "pushButton_3", "pushButton_4", "pushButton_5",
        )
        self.geometry_awal = {}
        self.font_awal = {}
        self.icon_awal = {}
        for name in widget_names:
            w = getattr(self.ui, name, None)
            if w is not None:
                self.geometry_awal[name] = w.geometry()
                self.font_awal[name] = QFont(w.font())
                if isinstance(w, QPushButton):
                    self.icon_awal[name] = w.iconSize()

        if self._lbl_bmn:
            nama_bmn = self.user.get("nama") or self.user.get("username") or "BMN"
            self._lbl_bmn.setText(f"BMN: {nama_bmn}")
            self.geometry_awal["lbl_header_bmn"] = self._lbl_bmn.geometry()

        self._setup_ringkasan_layout()
        self.setup_table()
        self.connect_signals()
        self.load_data()

        for delay in (0, 80, 180):
            QTimer.singleShot(delay, self._inisialisasi_layout)

    def _rapikan_lbl_bmn(self, maximized):
        lbl = self._lbl_bmn
        if not lbl or "lbl_header_bmn" not in self.geometry_awal:
            return
        geom_awal = self.geometry_awal["lbl_header_bmn"]
        if not maximized:
            lbl.setGeometry(geom_awal)
            lbl.raise_()
            return

        parent_lbl = lbl.parentWidget()
        central = self.centralWidget() or self
        if parent_lbl and central:
            w_lbl = max(lbl.width(), lbl.sizeHint().width(), 150)
            h_lbl = max(geom_awal.height(), lbl.height(), 24)
            pos = central.mapTo(parent_lbl, QPoint(max(16, central.width() - w_lbl - 24), max(8, geom_awal.y())))
            lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            lbl.setGeometry(pos.x(), pos.y(), w_lbl, h_lbl)
            lbl.raise_()

    def _setup_ringkasan_layout(self):
        cards = [
            (self.ui.frame, self.ui.label_3, self.ui.label_4, "Menunggu :"),
            (self.ui.frame_2, self.ui.label_5, self.ui.label_6, "Ruang Siap :"),
            (self.ui.frame_3, self.ui.label_7, self.ui.label_8, "Terpakai Hari Ini :"),
        ]
        for frame, lbl_judul, lbl_angka, judul in cards:
            lbl_judul.setText(judul)
            lbl_angka.setAlignment(Qt.AlignCenter)
            if frame is None:
                continue

            frame.setMinimumHeight(46)
            frame.setMaximumHeight(54)
            frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

            f_layout = frame.layout() or QHBoxLayout(frame)
            f_layout.setContentsMargins(14, 6, 14, 6)
            f_layout.setSpacing(8)

            lbl_judul.setMinimumWidth(95)
            lbl_judul.setMaximumWidth(140)
            lbl_judul.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            lbl_judul.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)

            lbl_angka.setMinimumWidth(36)
            lbl_angka.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

            while f_layout.count():
                w = f_layout.takeAt(0).widget()
                if w is not None and w not in (lbl_judul, lbl_angka):
                    w.setParent(None)

            f_layout.addWidget(lbl_judul, 0)
            f_layout.addWidget(lbl_angka, 1)

    def _rapikan_navigasi_sidebar(self, is_max):
        if not self._sidebar_buttons:
            return 185

        w_side, h_btn, gap, font_pt, icon_sz = (200, 42, 14, 11.0, 18) if is_max else (165, 36, 12, 10.0, 16)
        geo0 = self.geometry_awal.get("pushButton")
        y_side = geo0.y() if geo0 else 70

        for idx, btn in enumerate(self._sidebar_buttons):
            btn.setGeometry(20, y_side + idx * (h_btn + gap), w_side, h_btn)
            btn.setIconSize(QSize(icon_sz, icon_sz))
            font = QFont(self.font_awal.get(btn.objectName(), btn.font()))
            font.setPointSizeF(font_pt)
            btn.setFont(font)
            btn.raise_()

        return 20 + w_side

    def _rapikan_ringkasan_bmn(self, x_konten, lebar_konten, is_max):
        lbl_judul = getattr(self.ui, "label_2", None)
        geo_judul = self.geometry_awal.get("label_2")
        y_judul = geo_judul.y() if geo_judul else 70

        if isinstance(lbl_judul, QLabel):
            lbl_judul.setGeometry(x_konten, y_judul, lebar_konten, max(20, geo_judul.height() if geo_judul else 20))
            lbl_judul.raise_()

        h_card, y_card, gap = (50 if is_max else 46), y_judul + 24, 14
        frames = [f for f in (self.ui.frame, self.ui.frame_2, self.ui.frame_3) if f is not None]
        if not frames:
            return y_card + h_card

        w_card = max(150, (lebar_konten - gap * (len(frames) - 1)) // len(frames))
        for idx, frame in enumerate(frames):
            frame.setGeometry(x_konten + idx * (w_card + gap), y_card, w_card, h_card)
            frame.raise_()

        lbl_antrean = getattr(self.ui, "label_9", None)
        geo_antrean = self.geometry_awal.get("label_9")
        y_antrean = y_card + h_card + 18
        if isinstance(lbl_antrean, QLabel):
            lbl_antrean.setGeometry(x_konten, y_antrean, lebar_konten, max(20, geo_antrean.height() if geo_antrean else 20))
            lbl_antrean.raise_()

        return y_antrean + 26

    def _inisialisasi_layout(self):
        self._atur_responsif_max() if self.isMaximized() else self._kembalikan_geometry_awal()

    def setup_table(self):
        tabel = self.ui.tableWidget
        tabel.setColumnCount(6)
        tabel.setHorizontalHeaderLabels(["ID", "Organisasi", "Kegiatan", "Ruang", "Waktu Pinjam", "Status"])

        vh = tabel.verticalHeader()
        vh.setVisible(False)
        vh.setSectionResizeMode(QHeaderView.Fixed)
        vh.setDefaultSectionSize(TINGGI_BARIS_NORMAL)

        hh = tabel.horizontalHeader()
        hh.setStretchLastSection(True)
        hh.setFixedHeight(32)
        hh.setDefaultAlignment(Qt.AlignCenter)
        for col in range(6):
            hh.setSectionResizeMode(col, QHeaderView.Interactive)

        tabel.setSelectionBehavior(QAbstractItemView.SelectRows)
        tabel.setSelectionMode(QAbstractItemView.SingleSelection)
        tabel.setEditTriggers(QAbstractItemView.NoEditTriggers)
        tabel.setWordWrap(True)
        tabel.setAlternatingRowColors(True)
        tabel.setShowGrid(True)
        tabel.setSortingEnabled(False)
        tabel.setStyleSheet(TABLE_STYLE)

        self._atur_kolom_normal()
        self.lebar_kolom_awal = [tabel.columnWidth(i) for i in range(6)]

    def _atur_kolom_normal(self):
        for col, w in enumerate((60, 150, 180, 140, 190, 100)):
            self.ui.tableWidget.setColumnWidth(col, w)

    def _atur_kolom_maximize(self):
        if not self.isMaximized():
            return
        tabel = self.ui.tableWidget
        w_area = tabel.viewport().width() or max(0, tabel.width() - 4)
        if w_area <= 0:
            return

        proporsi = (0.07, 0.18, 0.24, 0.17, 0.23, 0.11)
        minimum = (60, 150, 180, 160, 230, 125)
        lebar_kolom = [max(minimum[i], int(w_area * proporsi[i])) for i in range(6)]

        selisih = w_area - sum(lebar_kolom)
        if selisih < 0:
            kelebihan = abs(selisih)
            for col in (2, 1, 4, 3, 5, 0):
                potong = min(kelebihan, max(0, lebar_kolom[col] - minimum[col]))
                lebar_kolom[col] -= potong
                kelebihan -= potong
                if kelebihan <= 0:
                    break
        elif selisih > 0:
            lebar_kolom[2] += selisih

        for col, w in enumerate(lebar_kolom):
            tabel.setColumnWidth(col, max(1, w))

    def _atur_responsif_max(self):
        if not self.isMaximized():
            return
        QApplication.processEvents()
        central = self.ui.centralwidget
        lebar, tinggi = central.width(), central.height()
        if lebar <= 0 or tinggi <= 0:
            return

        kanan_sidebar = self._rapikan_navigasi_sidebar(True)
        self._rapikan_lbl_bmn(True)

        x_konten = kanan_sidebar + 24
        w_konten = max(400, lebar - x_konten - 25)
        y_tabel = self._rapikan_ringkasan_bmn(x_konten, w_konten, True)

        self.ui.tableWidget.setGeometry(x_konten, y_tabel, w_konten, max(180, tinggi - y_tabel - 30))
        QTimer.singleShot(0, self._atur_kolom_maximize)

    def _kembalikan_geometry_awal(self):
        if self.isMaximized():
            return
        for name, geo in self.geometry_awal.items():
            if name == "lbl_header_bmn":
                continue
            w = getattr(self.ui, name, None)
            if w is not None:
                w.setGeometry(geo)
                if name in self.font_awal:
                    w.setFont(QFont(self.font_awal[name]))
                if isinstance(w, QPushButton) and name in self.icon_awal:
                    w.setIconSize(self.icon_awal[name])

        kanan_sidebar = self._rapikan_navigasi_sidebar(False)
        self._rapikan_lbl_bmn(False)

        central = self.ui.centralwidget
        x_konten = kanan_sidebar + 24
        w_konten = max(420, (central.width() - x_konten - 25) if central else 590)
        y_tabel = self._rapikan_ringkasan_bmn(x_konten, w_konten, False)
        tabel = self.ui.tableWidget
        h_tabel = max(160, (central.height() - y_tabel - 25) if central else tabel.height())
        tabel.setGeometry(x_konten, y_tabel, w_konten, h_tabel)
        self._atur_kolom_normal()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._atur_responsif_max() if self.isMaximized() else self._kembalikan_geometry_awal()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange:
            if self.isMaximized():
                for d in (0, 80):
                    QTimer.singleShot(d, self._atur_responsif_max)
            else:
                self._kembalikan_geometry_awal()

    def connect_signals(self):
        nav_slots = [self.load_data, self.menu_kelola_ruang, self.menu_verifikasi, self.menu_riwayat, self.menu_logout]
        for btn, slot in zip(self._sidebar_buttons, nav_slots):
            btn.clicked.connect(slot)

        actions = list(self.findChildren(QAction))
        if self.menuBar():
            actions.extend(self.menuBar().actions())

        routes = [
            (("dashboard",), self.load_data),
            (("kelola ruang",), self.menu_kelola_ruang),
            (("verifikasi", "ajuan", "pengajuan"), self.menu_verifikasi),
            (("riwayat",), self.menu_riwayat),
            (("profil",), self.buka_profil),
            (("logout", "keluar"), self.menu_logout),
        ]
        for act in dict.fromkeys(actions):
            teks = act.text().lower().replace("&", "").strip()
            for keys, slot in routes:
                if any(k in teks for k in keys):
                    act.triggered.connect(slot)
                    break

    def load_data(self):
        tabel = self.ui.tableWidget
        try:
            menunggu, tersedia, terpakai = self.model.get_statistik_bmn()
            self.ui.label_4.setText(str(menunggu))
            self.ui.label_6.setText(str(tersedia))
            self.ui.label_8.setText(str(terpakai))

            rows = self.model.select_pengajuan_admin("Menunggu") or []
            tabel.setUpdatesEnabled(False)
            tabel.setRowCount(len(rows))

            for r_idx, row in enumerate(rows):
                tgl_m = row[5].strftime("%d-%m-%Y %H:%M") if hasattr(row[5], "strftime") else (str(row[5]) if row[5] else "-")
                tgl_s = row[6].strftime("%H:%M") if hasattr(row[6], "strftime") else (str(row[6]) if row[6] else "-")
                vals = [row[0], f"  {row[1]}", f"  {row[2]}", f"  {row[3]} - {row[4]}", f"{tgl_m} s/d {tgl_s}", row[7]]

                for col, val in enumerate(vals):
                    item = QTableWidgetItem(str(val))
                    item.setData(Qt.UserRole, row[0])
                    if col in (0, 4, 5):
                        item.setTextAlignment(Qt.AlignCenter)
                    tabel.setItem(r_idx, col, item)

            tabel.resizeRowsToContents()
            for r in range(tabel.rowCount()):
                tabel.setRowHeight(r, max(TINGGI_BARIS_NORMAL, min(TINGGI_BARIS_MAKS, tabel.rowHeight(r))))

            tabel.setUpdatesEnabled(True)
            tabel.viewport().update()
            QTimer.singleShot(0, self._atur_kolom_maximize) if self.isMaximized() else self._atur_kolom_normal()
        except Exception:
            tabel.setUpdatesEnabled(True)
            print("Terjadi kesalahan saat memuat Dashboard BMN:")
            traceback.print_exc()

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

        self.win.raise_()
        self.win.activateWindow()
        self.close()

    def menu_kelola_ruang(self):
        from controller.bmn_kelola_ruang import BmnKelolaRuangController
        self._pindah_halaman(BmnKelolaRuangController)

    def menu_verifikasi(self):
        from controller.bmn_kelola_pengajuan import BmnKelolaPengajuanController
        self._pindah_halaman(BmnKelolaPengajuanController)

    def menu_riwayat(self):
        from controller.bmn_riwayat_peminjaman import BmnRiwayatPeminjamanController
        self._pindah_halaman(BmnRiwayatPeminjamanController)

    def buka_profil(self):
        from controller.bmn_lihat_profil import BmnLihatProfilController
        self._pindah_halaman(BmnLihatProfilController)

    def menu_logout(self):
        if QMessageBox.question(self, "Konfirmasi Logout", "Apakah Anda yakin ingin keluar dari sistem?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            from controller.login import LoginController
            self.login_win = LoginController()
            self.login_win.show()
            self.close()