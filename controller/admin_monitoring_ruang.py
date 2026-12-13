from PyQt5.QtWidgets import (
    QMainWindow, QMessageBox, QAbstractItemView,
    QLabel, QPushButton, QApplication
)
from PyQt5.QtGui import QStandardItemModel, QStandardItem, QFont
from PyQt5.QtCore import Qt, QEvent, QPoint, QSize

from ui.data_ruang_admin import Ui_MainWindow
from model.User import User
from model.connectiondb import get_db_connection

TINGGI_BARIS_NORMAL = 36

TABLE_STYLE = """
    QTableView {
        background-color: #FFFFFF; alternate-background-color: #F4F7F6;
        color: #1E293B; border: none; gridline-color: #DCE5E3;
        selection-background-color: #DCEAF5; selection-color: #1E293B; font-size: 10pt;
    }
    QTableView::item {
        color: #1E293B; padding: 6px;
        border-bottom: 1px solid #E5ECEA; border-right: 1px solid #E5ECEA;
    }
    QTableView::item:alternate { background-color: #F4F7F6; color: #1E293B; }
    QTableView::item:selected { background-color: #DCEAF5; color: #1E293B; }
    QHeaderView, QHeaderView::section { background-color: #2B9E90; }
    QHeaderView::section {
        color: #FFFFFF; font-weight: bold; font-size: 10pt;
        padding: 8px 6px; border: none; border-right: 1px solid #24877B;
    }
"""


class AdminMonitoringRuangController(QMainWindow):
    def __init__(self, user_data):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user_data or {}
        self.model = User()
        self.halaman = None
        self.login_window = None

        self._central = getattr(self.ui, "centralwidget", None) or self.centralWidget()
        self._sidebar_buttons = [
            getattr(self.ui, f"pushButton{s}")
            for s in ("", "_2", "_3", "_4", "_5", "_6")
            if getattr(self.ui, f"pushButton{s}", None)
        ]
        self._filter_widgets = [
            w for w in (
                getattr(self.ui, "lineEdit", None),
                getattr(self.ui, "comboBox", None),
                getattr(self.ui, "pushButton_7", None),
            ) if w is not None
        ]

        # Simpan state awal widget
        self._state_awal = {
            w: (w.geometry(), QFont(w.font()), w.iconSize() if isinstance(w, QPushButton) else None)
            for w in (self._central.findChildren(QLabel) + self._central.findChildren(QPushButton) + [
                getattr(self.ui, "scrollArea", None), getattr(self.ui, "tableView", None), *self._filter_widgets
            ]) if w is not None
        }

        # Label Admin
        self._lbl_admin = next(
            (getattr(self.ui, n) for n in ("lblAdmin", "lblUser", "label_user", "label_admin", "lblRole")
             if isinstance(getattr(self.ui, n, None), QLabel)), None
        )
        if self._lbl_admin:
            self._lbl_admin.setText(f"Admin: {self.user.get('nama', 'Admin')}")

        # Label Konten
        sidebar_set = set(self._sidebar_buttons)
        self._labels_konten = [
            lbl for lbl in (self._central.findChildren(QLabel) if self._central else [])
            if lbl is not self._lbl_admin and lbl not in sidebar_set
            and lbl.text().strip()
            and not ("polinema" in lbl.text().lower() and lbl.geometry().y() < 45)
        ]

        if hasattr(self.ui, "lineEdit"):
            self.ui.lineEdit.setPlaceholderText("Kode / nama ruang...")

        self._load_filter_gedung()

        # Setup Tabel
        self.table_model = QStandardItemModel(self)
        tv = self.ui.tableView
        tv.setModel(self.table_model)
        tv.setSelectionBehavior(QAbstractItemView.SelectRows)
        tv.setSelectionMode(QAbstractItemView.SingleSelection)
        tv.setEditTriggers(QAbstractItemView.NoEditTriggers)
        tv.setAlternatingRowColors(True)
        tv.setWordWrap(False)
        tv.verticalHeader().setVisible(False)
        tv.verticalHeader().setDefaultSectionSize(TINGGI_BARIS_NORMAL)
        tv.horizontalHeader().setStretchLastSection(True)
        tv.horizontalHeader().setMinimumHeight(34)

        self._setup_table_style()
        if getattr(self.ui, "scrollArea", None):
            self.ui.scrollArea.setWidgetResizable(False)

        # Koneksi Event
        koneksi = [
            (self.ui.pushButton.clicked, self.buka_dashboard),
            (self.ui.pushButton_2.clicked, self.buka_kelola_akun),
            (self.ui.pushButton_3.clicked, self.refresh_semua),
            (self.ui.pushButton_4.clicked, self.buka_monitoring_pengajuan),
            (self.ui.pushButton_5.clicked, self.buka_monitoring_peminjaman),
            (self.ui.pushButton_6.clicked, self.logout),
            (self.ui.pushButton_7.clicked, self.load_data),
            (self.ui.lineEdit.returnPressed, self.load_data),
            (self.ui.comboBox.currentTextChanged, self.load_data),
        ]
        for signal, slot in koneksi:
            signal.connect(slot)

        if getattr(self.ui, "actionLihat_Profil", None):
            self.ui.actionLihat_Profil.triggered.connect(self.buka_profil)

        self.load_data()
        self._atur_area_tabel()

    def _setup_table_style(self):
        if getattr(self.ui, "scrollArea", None):
            self.ui.scrollArea.setStyleSheet("""
                QScrollArea { background-color: #FFFFFF; border: 2px solid #C8DFDB; border-radius: 8px; }
                QScrollArea > QWidget > QWidget { background-color: #FFFFFF; }
            """)
        self.ui.tableView.setStyleSheet(TABLE_STYLE)

    def _geo_awal(self, widget):
        return self._state_awal[widget][0] if widget in self._state_awal else widget.geometry()

    def _rapikan_tombol_sidebar(self, maximized):
        if not self._sidebar_buttons:
            return 150

        if not maximized:
            max_kanan = 150
            for btn in self._sidebar_buttons:
                if btn in self._state_awal:
                    geo, font, icon_sz = self._state_awal[btn]
                    btn.setGeometry(geo)
                    btn.setFont(QFont(font))
                    if icon_sz:
                        btn.setIconSize(icon_sz)
                    max_kanan = max(max_kanan, geo.x() + geo.width())
            return max_kanan

        geo0 = self._geo_awal(self._sidebar_buttons[0])
        btn_w = min(max(geo0.width() + 28, 185), 210)
        btn_h = max(geo0.height() + 8, 42)

        for idx, btn in enumerate(self._sidebar_buttons):
            btn.setGeometry(geo0.x(), geo0.y() + idx * (btn_h + 12), btn_w, btn_h)
            btn.setIconSize(QSize(18, 18))
            font = QFont(self._state_awal[btn][1] if btn in self._state_awal else btn.font())
            font.setPointSizeF(10.5)
            btn.setFont(font)

        return geo0.x() + btn_w

    def _rapikan_lbl_admin(self, maximized):
        lbl = self._lbl_admin
        if not lbl or lbl not in self._state_awal:
            return
        geo_awal = self._geo_awal(lbl)

        if not maximized:
            lbl.setGeometry(geo_awal)
            lbl.raise_()
            return

        parent_lbl = lbl.parentWidget()
        if parent_lbl and self._central:
            w_lbl = max(lbl.width(), lbl.sizeHint().width(), 150)
            h_lbl = max(geo_awal.height(), lbl.height(), 24)
            pos = self._central.mapTo(parent_lbl, QPoint(max(16, self._central.width() - w_lbl - 24), max(8, geo_awal.y())))
            lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            lbl.setGeometry(pos.x(), pos.y(), w_lbl, h_lbl)
            lbl.raise_()

    def _rapikan_elemen_konten(self, maximized, x_konten, lebar_konten):
        if not maximized:
            for w in (*self._labels_konten, *self._filter_widgets):
                w.setGeometry(self._geo_awal(w))
                w.raise_()
            return

        semua_geo = [self._geo_awal(w) for w in (*self._labels_konten, *self._filter_widgets)]
        x_patokan = min((g.x() for g in semua_geo), default=180)
        delta_x = x_konten - x_patokan
        batas_kanan = x_konten + lebar_konten

        line_edit = getattr(self.ui, "lineEdit", None)
        combo_box = getattr(self.ui, "comboBox", None)
        btn_cari = getattr(self.ui, "pushButton_7", None)

        y_baris_filter = self._geo_awal(line_edit).y() if line_edit else 0
        lbl_cari = None
        lbl_filter_gedung = None

        for lbl in self._labels_konten:
            g = self._geo_awal(lbl)
            sebaris_filter = line_edit and abs(g.y() - y_baris_filter) <= 12
            if sebaris_filter:
                if "filter" in lbl.text().lower() or "gedung" in lbl.text().lower():
                    lbl_filter_gedung = lbl
                else:
                    lbl_cari = lbl
            else:
                nx = g.x() + delta_x
                nw = max(120, batas_kanan - nx) if nx + g.width() > batas_kanan else g.width()
                lbl.setGeometry(nx, g.y(), nw, g.height())
                lbl.raise_()

        if line_edit and combo_box and btn_cari:
            g_le = self._geo_awal(line_edit)
            g_cb = self._geo_awal(combo_box)
            g_btn = self._geo_awal(btn_cari)

            gap = 14
            cur_x = x_konten

            # 1. Label "Cari Ruang :"
            if lbl_cari:
                g_lc = self._geo_awal(lbl_cari)
                w_lc = max(g_lc.width(), lbl_cari.sizeHint().width() + 4)
                lbl_cari.setGeometry(cur_x, g_lc.y(), w_lc, g_lc.height())
                lbl_cari.raise_()
                cur_x += w_lc + 10

            # Hitung ruang sisa agar lineEdit & comboBox melebar proporsional sampai ujung kanan
            w_btn = max(g_btn.width(), 105)
            w_lfg = 0
            if lbl_filter_gedung:
                g_lfg = self._geo_awal(lbl_filter_gedung)
                w_lfg = max(g_lfg.width(), lbl_filter_gedung.sizeHint().width() + 4)

            sisa_lebar = batas_kanan - cur_x - w_btn - (w_lfg + 10 + gap if lbl_filter_gedung else gap) - gap
            w_le = max(g_le.width(), int(sisa_lebar * 0.62))
            w_cb = max(g_cb.width(), sisa_lebar - w_le)

            # 2. Input "Cari Ruang"
            line_edit.setGeometry(cur_x, g_le.y(), w_le, g_le.height())
            line_edit.raise_()
            cur_x += w_le + gap + 6

            # 3. Label "Filter Gedung :"
            if lbl_filter_gedung:
                g_lfg = self._geo_awal(lbl_filter_gedung)
                lbl_filter_gedung.setGeometry(cur_x, g_lfg.y(), w_lfg, g_lfg.height())
                lbl_filter_gedung.raise_()
                cur_x += w_lfg + 10

            # 4. ComboBox Gedung
            combo_box.setGeometry(cur_x, g_cb.y(), w_cb, g_cb.height())
            combo_box.raise_()
            cur_x += w_cb + gap

            # 5. Tombol "Cari" sejajar lurus dengan ujung kanan tabel
            btn_cari.setGeometry(batas_kanan - w_btn, g_btn.y(), w_btn, g_btn.height())
            btn_cari.raise_()

    def _sinkronkan_ukuran_tabel_dalam_scroll(self, lebar_scroll, tinggi_scroll):
        scroll, tv = getattr(self.ui, "scrollArea", None), getattr(self.ui, "tableView", None)
        if not scroll or not tv:
            return

        w_in, h_in = max(300, lebar_scroll - 4), max(180, tinggi_scroll - 4)
        contents = getattr(self.ui, "scrollAreaWidgetContents", None)
        if contents:
            contents.setGeometry(0, 0, w_in, h_in)
            contents.resize(w_in, h_in)

        if tv.parentWidget() is not scroll:
            tv.setParent(scroll)
        tv.setGeometry(0, 0, w_in, h_in)
        tv.resize(w_in, h_in)
        tv.show()

    def _atur_kolom_sesuai_lebar(self, lebar_target):
        tv = getattr(self.ui, "tableView", None)
        if not tv:
            return

        h_header = tv.horizontalHeader()
        h_header.setStretchLastSection(True)
        vp_w = tv.viewport().width() if tv.viewport() else 0
        lebar_area = max(300, vp_w if vp_w > 40 else (lebar_target - 4))

        proporsi = [0.11, 0.20, 0.13, 0.09, 0.25, 0.22]
        minimum = [75, 130, 85, 70, 140, 110]
        lebar_kolom = [max(minimum[i], int(lebar_area * proporsi[i])) for i in range(6)]

        selisih = lebar_area - sum(lebar_kolom)
        if selisih < 0:
            kelebihan = abs(selisih)
            for col in (4, 1, 2, 0, 3, 5):
                potong = min(kelebihan, max(0, lebar_kolom[col] - minimum[col]))
                lebar_kolom[col] -= potong
                kelebihan -= potong
                if kelebihan <= 0:
                    break
        elif selisih > 0:
            lebar_kolom[5] += selisih

        for col, w in enumerate(lebar_kolom):
            h_header.resizeSection(col, max(1, w))

    def _terapkan_tinggi_baris_normal(self):
        for i in range(self.table_model.rowCount()):
            self.ui.tableView.setRowHeight(i, TINGGI_BARIS_NORMAL)

    def _atur_responsif_max(self):
        self._atur_area_tabel()

    def _atur_area_tabel(self):
        scroll = getattr(self.ui, "scrollArea", None)
        if not scroll or not self._central:
            return

        is_max = self.isMaximized()
        kanan_sidebar = self._rapikan_tombol_sidebar(is_max)
        self._rapikan_lbl_admin(is_max)

        if not is_max:
            geo_s = self._geo_awal(scroll)
            self._rapikan_elemen_konten(False, geo_s.x(), geo_s.width())
            scroll.setGeometry(geo_s)
            self._sinkronkan_ukuran_tabel_dalam_scroll(geo_s.width(), geo_s.height())
            self._atur_kolom_sesuai_lebar(geo_s.width())
        else:
            x = kanan_sidebar + 24
            y = self._geo_awal(scroll).y()
            w_area = max(400, self._central.width() - x - 28)
            h_area = max(250, self._central.height() - y - 28)
            self._rapikan_elemen_konten(True, x, w_area)
            scroll.setGeometry(x, y, w_area, h_area)
            self._sinkronkan_ukuran_tabel_dalam_scroll(w_area, h_area)
            self._atur_kolom_sesuai_lebar(w_area)

        self._terapkan_tinggi_baris_normal()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._atur_area_tabel()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange:
            self._atur_area_tabel()

    def _load_filter_gedung(self):
        self.ui.comboBox.blockSignals(True)
        self.ui.comboBox.clear()
        self.ui.comboBox.addItem("Semua")

        conn = cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT nama_gedung FROM lokasi_gedung ORDER BY nama_gedung ASC")
            for row in cursor.fetchall() or []:
                if row and row[0]:
                    self.ui.comboBox.addItem(str(row[0]))
        except Exception as e:
            QMessageBox.warning(self, "Gagal Memuat Gedung", f"Data gedung gagal dimuat:\n{e}")
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
            self.ui.comboBox.blockSignals(False)

    def refresh_semua(self):
        self.ui.lineEdit.clear()
        self._load_filter_gedung()
        self.load_data()

    def load_data(self):
        keyword = self.ui.lineEdit.text().strip()
        gedung = "" if self.ui.comboBox.currentText() == "Semua" else self.ui.comboBox.currentText()

        try:
            data_ruang = self.model.select_data_ruang(keyword=keyword, gedung=gedung) or []
            self.table_model.clear()
            self.table_model.setHorizontalHeaderLabels([
                "Kode Ruang", "Nama Ruang", "Gedung", "Kapasitas", "Fasilitas", "Status"
            ])

            for row in data_ruang:
                if not row:
                    continue
                vals = [
                    str(row[0] or ""), str(row[1] or ""), str(row[2] or ""),
                    f"{row[3]} Org" if row[3] is not None else "-",
                    str(row[4] or "-"), str(row[5] or "")
                ]
                items = [QStandardItem(v) for v in vals]
                for item in items:
                    item.setTextAlignment(Qt.AlignCenter)
                self.table_model.appendRow(items)

            self._terapkan_tinggi_baris_normal()
            scroll = getattr(self.ui, "scrollArea", None)
            if scroll:
                self._atur_kolom_sesuai_lebar(scroll.width() if self.isMaximized() else self._geo_awal(scroll).width())
        except Exception as e:
            QMessageBox.warning(self, "Gagal Memuat Data", f"Data ruang gagal dimuat:\n{e}")

    def _buka_halaman(self, controller_class):
        try:
            sedang_max = self.isMaximized()
            geometri_normal = self.normalGeometry()

            window_baru = controller_class(self.user)
            self.halaman = window_baru

            app = QApplication.instance()
            if app:
                setattr(app, "_aktif_window", window_baru)

            if sedang_max:
                window_baru.showMaximized()
                for method in ("_atur_responsif_max", "_atur_area_tabel", "_sesuaikan_tabel_maximize"):
                    if hasattr(window_baru, method):
                        getattr(window_baru, method)()
                        break
            else:
                if geometri_normal.isValid() and not geometri_normal.isEmpty():
                    window_baru.setGeometry(geometri_normal)
                window_baru.show()

            window_baru.raise_()
            window_baru.activateWindow()
            self.close()
        except Exception as e:
            QMessageBox.warning(self, "Gagal Membuka Halaman", str(e))

    def buka_dashboard(self):
        from controller.dashboard_admin import DashboardAdminController
        self._buka_halaman(DashboardAdminController)

    def buka_kelola_akun(self):
        from controller.admin_kelola_akun import AdminKelolaAkunController
        self._buka_halaman(AdminKelolaAkunController)

    def buka_monitoring_pengajuan(self):
        from controller.admin_monitoring_pengajuan import AdminMonitoringPengajuanController
        self._buka_halaman(AdminMonitoringPengajuanController)

    def buka_monitoring_peminjaman(self):
        from controller.admin_monitoring_peminjaman import AdminMonitoringPeminjamanController
        self._buka_halaman(AdminMonitoringPeminjamanController)

    def buka_profil(self):
        from controller.admin_lihat_profil import AdminLihatProfilController
        self._buka_halaman(AdminLihatProfilController)

    def logout(self):
        konfirmasi = QMessageBox.question(
            self, "Konfirmasi Logout", "Apakah kamu yakin ingin logout?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if konfirmasi == QMessageBox.Yes:
            from controller.login import LoginController
            self.login_window = LoginController()
            app = QApplication.instance()
            if app:
                setattr(app, "_aktif_window", self.login_window)
            self.login_window.show()
            self.close()