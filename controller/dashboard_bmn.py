import traceback

from PyQt5.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QAction,
    QLabel,
    QPushButton,
    QHBoxLayout,
    QGridLayout,
    QSizePolicy,
    QApplication,
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt, QEvent, QTimer, QPoint, QSize

from ui.dashboard_bmn import Ui_MainWindow
from model.User import User


TINGGI_BARIS_NORMAL = 28
TINGGI_BARIS_MAKS = 48


class DashboardBMNController(QMainWindow):
    def __init__(self, user=None):
        super().__init__()

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user or {}
        self.model = User()
        self.win = None
        self.login_win = None

        self.setWindowTitle(
            "Dashboard BMN - POLINEMA PSDKU KEDIRI"
        )

        self.geometry_awal = {}
        self.font_awal = {}
        self.icon_awal = {}
        self.lebar_kolom_awal = []

        self._sidebar_buttons = [
            getattr(self.ui, name)
            for name in (
                "pushButton",
                "pushButton_2",
                "pushButton_3",
                "pushButton_4",
                "pushButton_5",
            )
            if getattr(self.ui, name, None) is not None
        ]

        self._simpan_geometry_awal()
        self._tampilkan_identitas_bmn()
        self._setup_ringkasan_layout()

        self.setup_table()
        self.connect_signals()
        self.load_data()

        QTimer.singleShot(0, self._inisialisasi_layout)
        QTimer.singleShot(80, self._inisialisasi_layout)
        QTimer.singleShot(180, self._inisialisasi_layout)

    def _temukan_label_bmn(self):
        for nama in (
            "lblBmn",
            "lblBMN",
            "lblUser",
            "lblNamaUser",
            "lblRole",
            "lblOki",
        ):
            obj = getattr(self.ui, nama, None)
            if isinstance(obj, QLabel):
                return obj
        return None

    def _tampilkan_identitas_bmn(self):
        lbl = self._temukan_label_bmn()
        if isinstance(lbl, QLabel):
            nama_bmn = (
                self.user.get("nama")
                or self.user.get("username")
                or "BMN"
            )
            lbl.setText(f"BMN: {nama_bmn}")

    def _rapikan_lbl_bmn(self, maximized):
        lbl = self._temukan_label_bmn()
        if not isinstance(lbl, QLabel):
            return

        if "lbl_header_bmn" not in self.geometry_awal:
            self.geometry_awal["lbl_header_bmn"] = lbl.geometry()

        geom_awal = self.geometry_awal["lbl_header_bmn"]

        if not maximized:
            lbl.setGeometry(geom_awal)
            lbl.raise_()
            return

        parent_lbl = lbl.parentWidget()
        central = self.centralWidget() or self
        if parent_lbl is None or central is None:
            return

        lebar_lbl = max(lbl.width(), lbl.sizeHint().width(), 150)
        tinggi_lbl = max(geom_awal.height(), lbl.height(), 24)

        top_right_in_central = QPoint(
            max(16, central.width() - lebar_lbl - 24),
            max(8, geom_awal.y()),
        )
        pos_in_parent = central.mapTo(parent_lbl, top_right_in_central)

        lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lbl.setGeometry(
            pos_in_parent.x(),
            pos_in_parent.y(),
            lebar_lbl,
            tinggi_lbl,
        )
        lbl.raise_()

    def _simpan_geometry_awal(self):
        widget_names = [
            "label",
            "label_2",
            "label_3",
            "label_4",
            "label_5",
            "label_6",
            "label_7",
            "label_8",
            "label_9",
            "frame",
            "frame_2",
            "frame_3",
            "tableWidget",
            "pushButton",
            "pushButton_2",
            "pushButton_3",
            "pushButton_4",
            "pushButton_5",
        ]

        for name in widget_names:
            widget = getattr(
                self.ui,
                name,
                None
            )

            if widget is not None:
                self.geometry_awal[name] = widget.geometry()
                self.font_awal[name] = QFont(widget.font())
                if isinstance(widget, QPushButton):
                    self.icon_awal[name] = widget.iconSize()

        lbl_bmn = self._temukan_label_bmn()
        if isinstance(lbl_bmn, QLabel):
            self.geometry_awal["lbl_header_bmn"] = lbl_bmn.geometry()

    def _setup_ringkasan_layout(self):
        self.ui.label_3.setText("Menunggu :")
        self.ui.label_5.setText("Ruang Siap :")
        self.ui.label_7.setText("Terpakai Hari Ini :")

        self.ui.label_4.setAlignment(Qt.AlignCenter | Qt.AlignVCenter)
        self.ui.label_6.setAlignment(Qt.AlignCenter | Qt.AlignVCenter)
        self.ui.label_8.setAlignment(Qt.AlignCenter | Qt.AlignVCenter)

        frames = [
            self.ui.frame,
            self.ui.frame_2,
            self.ui.frame_3,
        ]

        label_pairs = [
            (self.ui.label_3, self.ui.label_4),
            (self.ui.label_5, self.ui.label_6),
            (self.ui.label_7, self.ui.label_8),
        ]

        for idx, frame in enumerate(frames):
            if frame is None:
                continue

            frame.setMinimumHeight(46)
            frame.setMaximumHeight(54)
            frame.setSizePolicy(
                QSizePolicy.Expanding,
                QSizePolicy.Fixed,
            )

            frame_layout = frame.layout()
            if frame_layout is None:
                frame_layout = QHBoxLayout(frame)

            frame_layout.setContentsMargins(14, 6, 14, 6)
            frame_layout.setSpacing(8)

            label_judul, label_angka = label_pairs[idx]

            label_judul.setMinimumWidth(95)
            label_judul.setMaximumWidth(140)
            label_judul.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            label_judul.setSizePolicy(
                QSizePolicy.Preferred,
                QSizePolicy.Preferred,
            )

            label_angka.setMinimumWidth(36)
            label_angka.setAlignment(Qt.AlignCenter | Qt.AlignVCenter)
            label_angka.setSizePolicy(
                QSizePolicy.Expanding,
                QSizePolicy.Preferred,
            )

            while frame_layout.count():
                item = frame_layout.takeAt(0)
                w = item.widget()
                if w is not None and w not in (label_judul, label_angka):
                    w.setParent(None)

            frame_layout.addWidget(label_judul, 0)
            frame_layout.addWidget(label_angka, 1)

    def _rapikan_navigasi_sidebar(self, is_max):
        if not self._sidebar_buttons:
            return 185

        lebar_sidebar = 200 if is_max else 165
        tinggi_btn = 42 if is_max else 36
        jarak_btn = 14 if is_max else 12
        font_pt = 11.0 if is_max else 10.0
        icon_size = 18 if is_max else 16

        x_sidebar = 20
        geo_pertama = self.geometry_awal.get("pushButton")
        y_sidebar = geo_pertama.y() if geo_pertama is not None else 70

        for index, button in enumerate(self._sidebar_buttons):
            y = y_sidebar + index * (tinggi_btn + jarak_btn)
            button.setGeometry(x_sidebar, y, lebar_sidebar, tinggi_btn)
            button.setIconSize(QSize(icon_size, icon_size))

            font = QFont(
                self.font_awal.get(button.objectName(), button.font())
            )
            font.setPointSizeF(font_pt)
            button.setFont(font)
            button.raise_()

        return x_sidebar + lebar_sidebar

    def _rapikan_ringkasan_bmn(self, x_konten, lebar_konten, is_max):
        lbl_judul_ringkasan = getattr(self.ui, "label_2", None)
        geo_judul = self.geometry_awal.get("label_2")
        y_judul = geo_judul.y() if geo_judul is not None else 70

        if isinstance(lbl_judul_ringkasan, QLabel):
            lbl_judul_ringkasan.setGeometry(
                x_konten,
                y_judul,
                lebar_konten,
                max(20, geo_judul.height() if geo_judul is not None else 20),
            )
            lbl_judul_ringkasan.raise_()

        tinggi_card = 50 if is_max else 46
        y_card = y_judul + 24
        gap_card = 14

        cards_layout = QGridLayout()
        cards_layout.setContentsMargins(0, 0, 0, 0)
        cards_layout.setHorizontalSpacing(gap_card)
        cards_layout.setVerticalSpacing(12)

        frames = [
            getattr(self.ui, "frame", None),
            getattr(self.ui, "frame_2", None),
            getattr(self.ui, "frame_3", None),
        ]

        tersedia = [f for f in frames if f is not None]
        if not tersedia:
            return y_card + tinggi_card

        jumlah_card = len(tersedia)
        lebar_card = max(
            150,
            (lebar_konten - gap_card * (jumlah_card - 1)) // jumlah_card,
        )

        for idx, frame in enumerate(tersedia):
            x_card = x_konten + idx * (lebar_card + gap_card)
            frame.setGeometry(x_card, y_card, lebar_card, tinggi_card)
            frame.raise_()

        lbl_antrean = getattr(self.ui, "label_9", None)
        geo_antrean = self.geometry_awal.get("label_9")
        y_antrean = y_card + tinggi_card + 18

        if isinstance(lbl_antrean, QLabel):
            lbl_antrean.setGeometry(
                x_konten,
                y_antrean,
                lebar_konten,
                max(20, geo_antrean.height() if geo_antrean is not None else 20),
            )
            lbl_antrean.raise_()

        return y_antrean + 26

    def _inisialisasi_layout(self):
        if self.isMaximized():
            self._atur_responsif_max()
        else:
            self._kembalikan_geometry_awal()

    def _setup_table_style(self):
        self.ui.tableWidget.setStyleSheet("""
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

    def setup_table(self):
        tabel = self.ui.tableWidget

        tabel.setColumnCount(6)

        tabel.setHorizontalHeaderLabels([
            "ID",
            "Organisasi",
            "Kegiatan",
            "Ruang",
            "Waktu Pinjam",
            "Status"
        ])

        v_header = tabel.verticalHeader()
        v_header.setVisible(False)
        v_header.setSectionResizeMode(QHeaderView.Fixed)
        v_header.setDefaultSectionSize(TINGGI_BARIS_NORMAL)

        h_header = tabel.horizontalHeader()
        h_header.setStretchLastSection(True)
        h_header.setFixedHeight(32)
        h_header.setDefaultAlignment(Qt.AlignCenter)

        for kolom in range(6):
            h_header.setSectionResizeMode(
                kolom,
                QHeaderView.Interactive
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
        tabel.setAlternatingRowColors(True)
        tabel.setShowGrid(True)
        tabel.setSortingEnabled(False)

        self._setup_table_style()
        self._atur_kolom_normal()

        self.lebar_kolom_awal = [
            tabel.columnWidth(i)
            for i in range(6)
        ]

    def _sesuaikan_tinggi_baris(self):
        tabel = self.ui.tableWidget
        tabel.resizeRowsToContents()

        for row in range(tabel.rowCount()):
            tinggi = tabel.rowHeight(row)
            if tinggi < TINGGI_BARIS_NORMAL:
                tinggi = TINGGI_BARIS_NORMAL
            elif tinggi > TINGGI_BARIS_MAKS:
                tinggi = TINGGI_BARIS_MAKS
            tabel.setRowHeight(row, tinggi)

    def _atur_kolom_normal(self):
        tabel = self.ui.tableWidget

        lebar_normal = [
            60,   # ID
            150,  # Organisasi
            180,  # Kegiatan
            140,  # Ruang
            190,  # Waktu Pinjam
            100,  # Status
        ]

        for kolom, lebar in enumerate(lebar_normal):
            tabel.setColumnWidth(kolom, lebar)

    def _atur_kolom_maximize(self):
        tabel = self.ui.tableWidget

        if not self.isMaximized():
            return

        lebar_area = tabel.viewport().width()
        if lebar_area <= 0:
            lebar_area = max(0, tabel.width() - 4)

        if lebar_area <= 0:
            return

        proporsi = [
            0.07,
            0.18,
            0.24,
            0.17,
            0.23,
            0.11,
        ]

        minimum = [
            60,   # ID
            150,  # Organisasi
            180,  # Kegiatan
            160,  # Ruang
            230,  # Waktu Pinjam
            125,  # Status
        ]

        lebar_kolom = [
            max(minimum[i], int(lebar_area * proporsi[i]))
            for i in range(6)
        ]

        selisih = lebar_area - sum(lebar_kolom)
        if selisih < 0:
            kelebihan = abs(selisih)
            for kolom in (2, 1, 4, 3, 5, 0):
                bisa_kurang = max(0, lebar_kolom[kolom] - minimum[kolom])
                potong = min(kelebihan, bisa_kurang)
                lebar_kolom[kolom] -= potong
                kelebihan -= potong
                if kelebihan <= 0:
                    break
        elif selisih > 0:
            lebar_kolom[2] += selisih

        for kolom, lebar in enumerate(lebar_kolom):
            tabel.setColumnWidth(kolom, max(1, lebar))

    def _atur_responsif_max(self):
        if not self.isMaximized():
            return

        QApplication.processEvents()

        central = self.ui.centralwidget

        lebar = central.width()
        tinggi = central.height()

        if lebar <= 0 or tinggi <= 0:
            return

        kanan_sidebar = self._rapikan_navigasi_sidebar(True)
        self._rapikan_lbl_bmn(True)

        x_konten = kanan_sidebar + 24
        margin_kanan = 25
        margin_bawah = 30
        lebar_konten = max(400, lebar - x_konten - margin_kanan)

        y_tabel = self._rapikan_ringkasan_bmn(x_konten, lebar_konten, True)

        tabel = self.ui.tableWidget
        tinggi_tabel = max(
            180,
            tinggi - y_tabel - margin_bawah
        )

        tabel.setGeometry(
            x_konten,
            y_tabel,
            lebar_konten,
            tinggi_tabel
        )

        QTimer.singleShot(
            0,
            self._atur_kolom_maximize
        )

    def _kembalikan_geometry_awal(self):
        if self.isMaximized():
            return

        for name, geometry in (
            self.geometry_awal.items()
        ):
            if name == "lbl_header_bmn":
                continue

            widget = getattr(
                self.ui,
                name,
                None
            )

            if widget is not None:
                widget.setGeometry(geometry)
                if name in self.font_awal:
                    widget.setFont(QFont(self.font_awal[name]))
                if isinstance(widget, QPushButton) and name in self.icon_awal:
                    widget.setIconSize(self.icon_awal[name])

        kanan_sidebar = self._rapikan_navigasi_sidebar(False)
        self._rapikan_lbl_bmn(False)

        central = self.ui.centralwidget
        x_konten = kanan_sidebar + 24
        lebar_konten = max(
            420,
            (central.width() - x_konten - 25)
            if central is not None
            else 590
        )

        y_tabel = self._rapikan_ringkasan_bmn(x_konten, lebar_konten, False)
        tabel = self.ui.tableWidget
        tinggi_tabel = max(
            160,
            (central.height() - y_tabel - 25)
            if central is not None
            else tabel.height()
        )
        tabel.setGeometry(x_konten, y_tabel, lebar_konten, tinggi_tabel)

        self._atur_kolom_normal()

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if self.isMaximized():
            self._atur_responsif_max()
        else:
            self._kembalikan_geometry_awal()

    def changeEvent(self, event):
        super().changeEvent(event)

        if event.type() == QEvent.WindowStateChange:
            if self.isMaximized():
                QTimer.singleShot(
                    0,
                    self._atur_responsif_max
                )
                QTimer.singleShot(
                    80,
                    self._atur_responsif_max
                )
            else:
                self._kembalikan_geometry_awal()

    def connect_signals(self):
        self.ui.pushButton.clicked.connect(
            self.load_data
        )

        self.ui.pushButton_2.clicked.connect(
            self.menu_kelola_ruang
        )

        self.ui.pushButton_3.clicked.connect(
            self.menu_verifikasi
        )

        self.ui.pushButton_4.clicked.connect(
            self.menu_riwayat
        )

        self.ui.pushButton_5.clicked.connect(
            self.menu_logout
        )

        semua_action = list(
            self.findChildren(QAction)
        )

        if self.menuBar():
            semua_action.extend(
                self.menuBar().actions()
            )

        for act in dict.fromkeys(
            semua_action
        ):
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

            elif "kelola ruang" in teks:
                act.triggered.connect(
                    self.menu_kelola_ruang
                )

            elif (
                "verifikasi" in teks
                or "ajuan" in teks
                or "pengajuan" in teks
            ):
                act.triggered.connect(
                    self.menu_verifikasi
                )

            elif "riwayat" in teks:
                act.triggered.connect(
                    self.menu_riwayat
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
                    self.menu_logout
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
        tabel = self.ui.tableWidget

        try:
            menunggu, tersedia, terpakai = (
                self.model.get_statistik_bmn()
            )

            self.ui.label_4.setText(
                str(menunggu)
            )

            self.ui.label_6.setText(
                str(tersedia)
            )

            self.ui.label_8.setText(
                str(terpakai)
            )

            rows = (
                self.model.select_pengajuan_admin(
                    "Menunggu"
                )
                or []
            )

            tabel.setUpdatesEnabled(False)
            tabel.setRowCount(0)

            for row in rows:
                tanggal_mulai = (
                    self.format_tanggal(
                        row[5],
                        "%d-%m-%Y %H:%M"
                    )
                )

                tanggal_selesai = (
                    self.format_tanggal(
                        row[6],
                        "%H:%M"
                    )
                )

                waktu = (
                    f"{tanggal_mulai} "
                    f"s/d {tanggal_selesai}"
                )

                values = [
                    row[0],
                    f"  {row[1]}",
                    f"  {row[2]}",
                    f"  {row[3]} - {row[4]}",
                    waktu,
                    row[7]
                ]

                row_index = tabel.rowCount()

                tabel.insertRow(
                    row_index
                )

                for column, value in enumerate(
                    values
                ):
                    item = QTableWidgetItem(
                        str(value)
                    )

                    item.setData(
                        Qt.UserRole,
                        row[0]
                    )

                    if column in (0, 4, 5):
                        item.setTextAlignment(
                            Qt.AlignCenter
                        )

                    tabel.setItem(
                        row_index,
                        column,
                        item
                    )

            self._sesuaikan_tinggi_baris()

            tabel.setUpdatesEnabled(True)
            tabel.viewport().update()

            if self.isMaximized():
                QTimer.singleShot(
                    0,
                    self._atur_kolom_maximize
                )
            else:
                self._atur_kolom_normal()

        except Exception:
            tabel.setUpdatesEnabled(True)

            print(
                "Terjadi kesalahan saat "
                "memuat Dashboard BMN:"
            )

            traceback.print_exc()

    def _pindah_halaman(self, controller_baru):
        sedang_max = self.isMaximized()
        geometri_normal = self.normalGeometry()

        self.win = controller_baru

        if sedang_max:
            self.win.showMaximized()
            for delay in (0, 80, 180):
                if hasattr(self.win, "_atur_responsif_max"):
                    QTimer.singleShot(delay, self.win._atur_responsif_max)
                elif hasattr(self.win, "_perbarui_layout_tabel"):
                    QTimer.singleShot(delay, self.win._perbarui_layout_tabel)
        else:
            if geometri_normal.isValid() and not geometri_normal.isEmpty():
                self.win.setGeometry(geometri_normal)
            self.win.show()

        self.win.raise_()
        self.win.activateWindow()
        self.close()

    def menu_kelola_ruang(self):
        from controller.bmn_kelola_ruang import (
            BmnKelolaRuangController
        )

        self._pindah_halaman(
            BmnKelolaRuangController(
                self.user
            )
        )

    def menu_verifikasi(self):
        from controller.bmn_kelola_pengajuan import (
            BmnKelolaPengajuanController
        )

        self._pindah_halaman(
            BmnKelolaPengajuanController(
                self.user
            )
        )

    def menu_riwayat(self):
        from controller.bmn_riwayat_peminjaman import (
            BmnRiwayatPeminjamanController
        )

        self._pindah_halaman(
            BmnRiwayatPeminjamanController(
                self.user
            )
        )

    def buka_profil(self):
        from controller.bmn_lihat_profil import (
            BmnLihatProfilController
        )

        self._pindah_halaman(
            BmnLihatProfilController(
                self.user
            )
        )

    def menu_logout(self):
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

            self.login_win = LoginController()
            self.login_win.show()
            self.close()