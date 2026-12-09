from PyQt5.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QHeaderView,
    QAbstractItemView,
    QLabel,
    QPushButton,
    QApplication,
)
from PyQt5.QtGui import QStandardItemModel, QStandardItem, QFont
from PyQt5.QtCore import Qt, QEvent, QPoint, QSize

from ui.data_ruang_admin import Ui_MainWindow
from model.User import User
from model.connectiondb import get_db_connection

TINGGI_BARIS_NORMAL = 36


class AdminMonitoringRuangController(QMainWindow):
    def __init__(self, user_data):
        super().__init__()

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user_data or {}
        self.model = User()
        self.halaman = None
        self.login_window = None

        self._geometry_scroll_awal = (
            self.ui.scrollArea.geometry()
            if hasattr(self.ui, "scrollArea") and self.ui.scrollArea is not None
            else None
        )
        self._geometry_table_awal = (
            self.ui.tableView.geometry()
            if hasattr(self.ui, "tableView") and self.ui.tableView is not None
            else None
        )

        self._sidebar_buttons = [
            getattr(self.ui, name)
            for name in (
                "pushButton",
                "pushButton_2",
                "pushButton_3",
                "pushButton_4",
                "pushButton_5",
                "pushButton_6",
            )
            if hasattr(self.ui, name) and getattr(self.ui, name) is not None
        ]
        self._geometry_sidebar_awal = {
            btn: btn.geometry() for btn in self._sidebar_buttons
        }
        self._font_sidebar_awal = {
            btn: QFont(btn.font()) for btn in self._sidebar_buttons
        }
        self._icon_sidebar_awal = {
            btn: btn.iconSize() for btn in self._sidebar_buttons
        }

        self._filter_widgets = [
            w
            for w in (
                getattr(self.ui, "lineEdit", None),
                getattr(self.ui, "comboBox", None),
                getattr(self.ui, "pushButton_7", None),
            )
            if w is not None
        ]
        self._geometry_filter_awal = {
            w: w.geometry() for w in self._filter_widgets
        }

        # HARUS DIINISIALISASI DULU SEBELUM _temukan_label_konten()
        self._lbl_admin = self._temukan_label_admin()
        self._geometry_lbl_admin_awal = (
            self._lbl_admin.geometry()
            if isinstance(self._lbl_admin, QLabel)
            else None
        )
        if isinstance(self._lbl_admin, QLabel):
            nama_admin = self.user.get("nama", "Admin")
            self._lbl_admin.setText(f"Admin: {nama_admin}")

        self._labels_konten = self._temukan_label_konten()
        self._geometry_label_konten_awal = {
            lbl: lbl.geometry() for lbl in self._labels_konten
        }

        if hasattr(self.ui, "lineEdit") and self.ui.lineEdit is not None:
            self.ui.lineEdit.setPlaceholderText("Kode / nama ruang...")

        self._load_filter_gedung()

        self.table_model = QStandardItemModel(self)
        self.ui.tableView.setModel(self.table_model)
        self.ui.tableView.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.ui.tableView.setSelectionMode(QAbstractItemView.SingleSelection)
        self.ui.tableView.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.ui.tableView.setAlternatingRowColors(True)
        self.ui.tableView.setWordWrap(False)

        v_header = self.ui.tableView.verticalHeader()
        v_header.setVisible(False)
        v_header.setDefaultSectionSize(TINGGI_BARIS_NORMAL)

        h_header = self.ui.tableView.horizontalHeader()
        h_header.setStretchLastSection(True)
        h_header.setMinimumHeight(34)

        self._setup_table_style()

        if hasattr(self.ui, "scrollArea") and self.ui.scrollArea is not None:
            self.ui.scrollArea.setWidgetResizable(False)

        self.ui.pushButton.clicked.connect(self.buka_dashboard)
        self.ui.pushButton_2.clicked.connect(self.buka_kelola_akun)
        self.ui.pushButton_3.clicked.connect(self.refresh_semua)
        self.ui.pushButton_4.clicked.connect(self.buka_monitoring_pengajuan)
        self.ui.pushButton_5.clicked.connect(self.buka_monitoring_peminjaman)
        self.ui.pushButton_6.clicked.connect(self.logout)

        self.ui.pushButton_7.clicked.connect(self.load_data)
        self.ui.lineEdit.returnPressed.connect(self.load_data)
        self.ui.comboBox.currentTextChanged.connect(self.load_data)

        self._setup_menubar()
        self.load_data()
        self._atur_area_tabel()

    def _setup_table_style(self):
        if hasattr(self.ui, "scrollArea") and self.ui.scrollArea is not None:
            self.ui.scrollArea.setStyleSheet("""
                QScrollArea {
                    background-color: #FFFFFF;
                    border: 2px solid #C8DFDB;
                    border-radius: 8px;
                }
                QScrollArea > QWidget > QWidget {
                    background-color: #FFFFFF;
                }
            """)

        self.ui.tableView.setStyleSheet("""
            QTableView {
                background-color: #FFFFFF;
                alternate-background-color: #F4F7F6;
                color: #1E293B;
                border: none;
                gridline-color: #DCE5E3;
                selection-background-color: #DCEAF5;
                selection-color: #1E293B;
                font-size: 10pt;
            }

            QTableView::item {
                color: #1E293B;
                padding: 6px;
                border-bottom: 1px solid #E5ECEA;
                border-right: 1px solid #E5ECEA;
            }

            QTableView::item:alternate {
                background-color: #F4F7F6;
                color: #1E293B;
            }

            QTableView::item:selected {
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
                padding: 8px 6px;
                border: none;
                border-right: 1px solid #24877B;
            }
        """)

    def _temukan_label_admin(self):
        for nama_lbl in ("lblAdmin", "lblUser", "label_user", "label_admin", "lblRole"):
            lbl = getattr(self.ui, nama_lbl, None)
            if isinstance(lbl, QLabel):
                return lbl
        return None

    def _temukan_label_konten(self):
        central = getattr(self.ui, "centralwidget", None) or self.centralWidget()
        if central is None:
            return []

        lbl_admin = getattr(self, "_lbl_admin", None)
        sidebar_set = set(self._sidebar_buttons)
        hasil = []
        for lbl in central.findChildren(QLabel):
            if lbl is lbl_admin or lbl in sidebar_set:
                continue
            teks = lbl.text().strip().lower()
            if not teks:
                continue
            if "polinema" in teks and lbl.geometry().y() < 45:
                continue
            hasil.append(lbl)
        return hasil

    def _rapikan_tombol_sidebar(self, maximized):
        if not self._sidebar_buttons:
            return 150

        if not maximized:
            max_kanan = 150
            for btn in self._sidebar_buttons:
                geo = self._geometry_sidebar_awal.get(btn)
                if geo is not None:
                    btn.setGeometry(geo)
                    max_kanan = max(max_kanan, geo.x() + geo.width())
                if btn in self._font_sidebar_awal:
                    btn.setFont(QFont(self._font_sidebar_awal[btn]))
                if isinstance(btn, QPushButton) and btn in self._icon_sidebar_awal:
                    btn.setIconSize(self._icon_sidebar_awal[btn])
            return max_kanan

        geo_pertama = self._geometry_sidebar_awal.get(
            self._sidebar_buttons[0],
            self._sidebar_buttons[0].geometry(),
        )
        x_btn = geo_pertama.x()
        y_awal = geo_pertama.y()

        btn_w = min(max(geo_pertama.width() + 28, 185), 210)
        btn_h = max(geo_pertama.height() + 8, 42)
        gap_y = 12

        for idx, btn in enumerate(self._sidebar_buttons):
            y_btn = y_awal + idx * (btn_h + gap_y)
            btn.setGeometry(x_btn, y_btn, btn_w, btn_h)
            if isinstance(btn, QPushButton):
                btn.setIconSize(QSize(18, 18))

            font = QFont(self._font_sidebar_awal.get(btn, btn.font()))
            font.setPointSizeF(10.5)
            btn.setFont(font)

        return x_btn + btn_w

    def _rapikan_lbl_admin(self, maximized):
        lbl = getattr(self, "_lbl_admin", None)
        if not isinstance(lbl, QLabel) or self._geometry_lbl_admin_awal is None:
            return

        if not maximized:
            lbl.setGeometry(self._geometry_lbl_admin_awal)
            lbl.raise_()
            return

        parent_lbl = lbl.parentWidget()
        central = getattr(self.ui, "centralwidget", None) or self.centralWidget()
        if parent_lbl is None or central is None:
            return

        lebar_lbl = max(lbl.width(), lbl.sizeHint().width(), 150)
        tinggi_lbl = max(self._geometry_lbl_admin_awal.height(), lbl.height(), 24)

        top_right_in_central = QPoint(
            max(16, central.width() - lebar_lbl - 24),
            max(8, self._geometry_lbl_admin_awal.y()),
        )
        pos_in_parent = central.mapTo(parent_lbl, top_right_in_central)

        lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lbl.setGeometry(pos_in_parent.x(), pos_in_parent.y(), lebar_lbl, tinggi_lbl)
        lbl.raise_()

    def _rapikan_elemen_konten(self, maximized, x_konten, lebar_konten):
        if not maximized:
            for lbl, geo in self._geometry_label_konten_awal.items():
                lbl.setGeometry(geo)
                lbl.raise_()
            for w, geo in self._geometry_filter_awal.items():
                w.setGeometry(geo)
                w.raise_()
            return

        x_awal_patokan = None
        for geo in list(self._geometry_label_konten_awal.values()) + list(self._geometry_filter_awal.values()):
            if x_awal_patokan is None or geo.x() < x_awal_patokan:
                x_awal_patokan = geo.x()

        if x_awal_patokan is None:
            x_awal_patokan = 180

        delta_x = x_konten - x_awal_patokan

        for lbl, geo in self._geometry_label_konten_awal.items():
            baru_x = geo.x() + delta_x
            baru_w = geo.width()
            if baru_x + baru_w > x_konten + lebar_konten:
                baru_w = max(120, (x_konten + lebar_konten) - baru_x)
            lbl.setGeometry(baru_x, geo.y(), baru_w, geo.height())
            lbl.raise_()

        for w, geo in self._geometry_filter_awal.items():
            baru_x = geo.x() + delta_x
            baru_w = geo.width()
            if w is getattr(self.ui, "lineEdit", None):
                baru_w = max(baru_w, min(320, int(lebar_konten * 0.28)))
            elif w is getattr(self.ui, "pushButton_7", None):
                baru_x = min(baru_x, x_konten + lebar_konten - baru_w)
            w.setGeometry(baru_x, geo.y(), baru_w, geo.height())
            w.raise_()

    def _sinkronkan_ukuran_tabel_dalam_scroll(self, lebar_scroll, tinggi_scroll):
        scroll = getattr(self.ui, "scrollArea", None)
        tv = getattr(self.ui, "tableView", None)
        if scroll is None or tv is None:
            return

        w_dalam = max(300, lebar_scroll - 4)
        h_dalam = max(180, tinggi_scroll - 4)

        if hasattr(self.ui, "scrollAreaWidgetContents") and self.ui.scrollAreaWidgetContents is not None:
            self.ui.scrollAreaWidgetContents.setGeometry(0, 0, w_dalam, h_dalam)
            self.ui.scrollAreaWidgetContents.resize(w_dalam, h_dalam)

        if tv.parentWidget() is not scroll:
            tv.setParent(scroll)
        tv.setGeometry(0, 0, w_dalam, h_dalam)
        tv.resize(w_dalam, h_dalam)
        tv.show()

    def _atur_kolom_sesuai_lebar(self, lebar_target):
        tv = getattr(self.ui, "tableView", None)
        if tv is None:
            return

        h_header = tv.horizontalHeader()
        h_header.setStretchLastSection(True)

        viewport_w = tv.viewport().width() if tv.viewport() is not None else 0
        lebar_area = max(300, viewport_w if viewport_w > 40 else (lebar_target - 4))

        # Kolom: 0=Kode Ruang, 1=Nama Ruang, 2=Gedung, 3=Kapasitas, 4=Fasilitas, 5=Status (dimaksimalkan)
        proporsi = [0.11, 0.20, 0.13, 0.09, 0.25, 0.22]
        minimum = [75, 130, 85, 70, 140, 110]

        lebar_kolom = [
            max(minimum[i], int(lebar_area * proporsi[i]))
            for i in range(6)
        ]

        # Jika total melebihi lebar_area, potong kolom non-status dulu
        selisih = lebar_area - sum(lebar_kolom)
        if selisih < 0:
            kelebihan = abs(selisih)
            for kolom in (4, 1, 2, 0, 3, 5):
                bisa_kurang = max(0, lebar_kolom[kolom] - minimum[kolom])
                potong = min(kelebihan, bisa_kurang)
                lebar_kolom[kolom] -= potong
                kelebihan -= potong
                if kelebihan <= 0:
                    break
        elif selisih > 0:
            # Maksimalkan sisa lebar ke kolom Status (index 5)
            lebar_kolom[5] += selisih

        for kolom, lebar in enumerate(lebar_kolom):
            h_header.resizeSection(kolom, max(1, lebar))

    def _terapkan_tinggi_baris_normal(self):
        for index in range(self.table_model.rowCount()):
            self.ui.tableView.setRowHeight(index, TINGGI_BARIS_NORMAL)

    def _atur_responsif_max(self):
        self._atur_area_tabel()

    def _atur_area_tabel(self):
        scroll = getattr(self.ui, "scrollArea", None)
        central = getattr(self.ui, "centralwidget", None) or self.centralWidget()
        if scroll is None or central is None:
            return

        if not self.isMaximized():
            self._rapikan_tombol_sidebar(False)
            self._rapikan_lbl_admin(False)
            if self._geometry_scroll_awal is not None:
                self._rapikan_elemen_konten(
                    False,
                    self._geometry_scroll_awal.x(),
                    self._geometry_scroll_awal.width(),
                )
                scroll.setGeometry(self._geometry_scroll_awal)
                self._sinkronkan_ukuran_tabel_dalam_scroll(
                    self._geometry_scroll_awal.width(),
                    self._geometry_scroll_awal.height(),
                )
                self._atur_kolom_sesuai_lebar(self._geometry_scroll_awal.width())
            elif self._geometry_table_awal is not None:
                self._atur_kolom_sesuai_lebar(self._geometry_table_awal.width())
            self._terapkan_tinggi_baris_normal()
            return

        lebar = central.width()
        tinggi = central.height()

        kanan_sidebar = self._rapikan_tombol_sidebar(True)
        self._rapikan_lbl_admin(True)

        x = kanan_sidebar + 24
        y = (
            self._geometry_scroll_awal.y()
            if self._geometry_scroll_awal is not None
            else 160
        )
        margin_kanan = 28
        margin_bawah = 28

        lebar_area = max(400, lebar - x - margin_kanan)
        tinggi_area = max(250, tinggi - y - margin_bawah)

        self._rapikan_elemen_konten(True, x, lebar_area)

        scroll.setGeometry(x, y, lebar_area, tinggi_area)
        self._sinkronkan_ukuran_tabel_dalam_scroll(lebar_area, tinggi_area)
        self._atur_kolom_sesuai_lebar(lebar_area)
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

        conn = None
        cursor = None

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT nama_gedung
                FROM lokasi_gedung
                ORDER BY nama_gedung ASC
                """
            )
            data_gedung = cursor.fetchall() or []
            for row in data_gedung:
                if row and row[0]:
                    self.ui.comboBox.addItem(str(row[0]))

        except Exception as e:
            QMessageBox.warning(
                self,
                "Gagal Memuat Gedung",
                f"Data gedung gagal dimuat:\n{e}"
            )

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
        gedung = self.ui.comboBox.currentText()
        if gedung == "Semua":
            gedung = ""

        try:
            data_ruang = self.model.select_data_ruang(
                keyword=keyword,
                gedung=gedung
            ) or []

            self.table_model.clear()
            self.table_model.setHorizontalHeaderLabels([
                "Kode Ruang",
                "Nama Ruang",
                "Gedung",
                "Kapasitas",
                "Fasilitas",
                "Status",
            ])

            for row in data_ruang:
                if not row:
                    continue
                item_kode = QStandardItem(str(row[0] or ""))
                item_nama = QStandardItem(str(row[1] or ""))
                item_gedung = QStandardItem(str(row[2] or ""))
                item_kapasitas = QStandardItem(
                    f"{row[3]} Org" if row[3] is not None else "-"
                )
                item_fasilitas = QStandardItem(str(row[4] or "-"))
                item_status = QStandardItem(str(row[5] or ""))

                daftar_item = [
                    item_kode,
                    item_nama,
                    item_gedung,
                    item_kapasitas,
                    item_fasilitas,
                    item_status,
                ]
                for item in daftar_item:
                    item.setTextAlignment(Qt.AlignCenter)

                self.table_model.appendRow(daftar_item)

            self._terapkan_tinggi_baris_normal()

            scroll = getattr(self.ui, "scrollArea", None)
            if self.isMaximized() and scroll is not None:
                self._atur_kolom_sesuai_lebar(scroll.width())
            elif scroll is not None and self._geometry_scroll_awal is not None:
                self._atur_kolom_sesuai_lebar(self._geometry_scroll_awal.width())

        except Exception as e:
            QMessageBox.warning(
                self,
                "Gagal Memuat Data",
                f"Data ruang gagal dimuat:\n{e}"
            )

    def _setup_menubar(self):
        if hasattr(self.ui, "actionLihat_Profil") and self.ui.actionLihat_Profil is not None:
            self.ui.actionLihat_Profil.triggered.connect(self.buka_profil)

    def _buka_halaman(self, controller_class):
        try:
            sedang_max = self.isMaximized()
            geometri_normal = self.normalGeometry()

            window_baru = controller_class(self.user)
            self.halaman = window_baru

            app = QApplication.instance()
            if app is not None:
                setattr(app, "_aktif_window", window_baru)

            if sedang_max:
                window_baru.showMaximized()
                if hasattr(window_baru, "_atur_responsif_max"):
                    window_baru._atur_responsif_max()
                elif hasattr(window_baru, "_atur_area_tabel"):
                    window_baru._atur_area_tabel()
                elif hasattr(window_baru, "_sesuaikan_tabel_maximize"):
                    window_baru._sesuaikan_tabel_maximize()
            else:
                if geometri_normal.isValid() and not geometri_normal.isEmpty():
                    window_baru.setGeometry(geometri_normal)
                window_baru.show()

            window_baru.raise_()
            window_baru.activateWindow()
            self.close()

        except Exception as e:
            QMessageBox.warning(
                self,
                "Gagal Membuka Halaman",
                str(e)
            )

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
            self,
            "Konfirmasi Logout",
            "Apakah kamu yakin ingin logout?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if konfirmasi == QMessageBox.Yes:
            from controller.login import LoginController
            self.login_window = LoginController()
            app = QApplication.instance()
            if app is not None:
                setattr(app, "_aktif_window", self.login_window)
            self.login_window.show()
            self.close()