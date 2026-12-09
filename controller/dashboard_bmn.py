import traceback

from PyQt5.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QAction,
    QLabel,
    QApplication,
)
from PyQt5.QtCore import Qt, QEvent, QTimer, QPoint

from ui.dashboard_bmn import Ui_MainWindow
from model.User import User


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
        self.lebar_kolom_awal = []

        self._simpan_geometry_awal()
        self._tampilkan_identitas_bmn()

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
                self.geometry_awal[name] = (
                    widget.geometry()
                )

        lbl_bmn = self._temukan_label_bmn()
        if isinstance(lbl_bmn, QLabel):
            self.geometry_awal["lbl_header_bmn"] = lbl_bmn.geometry()

    def _inisialisasi_layout(self):
        if self.isMaximized():
            self._atur_responsif_max()
        else:
            self._kembalikan_geometry_awal()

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

        header = tabel.horizontalHeader()

        for kolom in range(6):
            header.setSectionResizeMode(
                kolom,
                QHeaderView.Fixed
            )

        header.setStretchLastSection(False)
        header.setMinimumHeight(35)
        header.setDefaultAlignment(
            Qt.AlignCenter
        )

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
        
        # Ganti true menjadi false
        tabel.setAlternatingRowColors(False) 
        
        tabel.setSortingEnabled(False)

        self._atur_kolom_normal()

        self.lebar_kolom_awal = [
            tabel.columnWidth(i)
            for i in range(6)
        ]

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

        for kolom, lebar in enumerate(
            lebar_normal
        ):
            tabel.setColumnWidth(
                kolom,
                lebar
            )

    def _atur_kolom_maximize(self):
        tabel = self.ui.tableWidget

        if not self.isMaximized():
            return

        lebar_area = tabel.viewport().width()
        if lebar_area <= 0:
            lebar_area = max(0, tabel.width() - 2)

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
            int(lebar_area * p)
            for p in proporsi
        ]

        for i in range(len(lebar_kolom)):
            lebar_kolom[i] = max(
                lebar_kolom[i],
                minimum[i]
            )

        total = sum(lebar_kolom)

        if total > lebar_area:
            fleksibel = [1, 2]

            kelebihan = total - lebar_area

            total_fleksibel = sum(
                lebar_kolom[i]
                for i in fleksibel
            )

            if total_fleksibel > 0:
                for i in fleksibel:
                    pengurangan = int(
                        (kelebihan * lebar_kolom[i])
                        / total_fleksibel
                    )

                    lebar_kolom[i] = max(
                        minimum[i],
                        lebar_kolom[i] - pengurangan
                    )

        for kolom, lebar in enumerate(
            lebar_kolom
        ):
            tabel.setColumnWidth(
                kolom,
                max(1, lebar)
            )

    def _atur_responsif_max(self):
        if not self.isMaximized():
            return

        QApplication.processEvents()

        central = self.ui.centralwidget

        lebar = central.width()
        tinggi = central.height()

        if lebar <= 0 or tinggi <= 0:
            return

        self._rapikan_lbl_bmn(True)

        tabel = self.ui.tableWidget

        margin_kiri = 170
        margin_kanan = 25
        margin_bawah = 30

        posisi_y = tabel.y()

        lebar_tabel = max(
            400,
            lebar - margin_kiri - margin_kanan
        )

        tinggi_tabel = max(
            180,
            tinggi - posisi_y - margin_bawah
        )

        tabel.setGeometry(
            margin_kiri,
            posisi_y,
            lebar_tabel,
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
                widget.setGeometry(
                    geometry
                )

        self._rapikan_lbl_bmn(False)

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
                    row[1],
                    row[2],
                    f"{row[3]} - {row[4]}",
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

                    if column in (0, 5):
                        item.setTextAlignment(
                            Qt.AlignCenter
                        )

                    tabel.setItem(
                        row_index,
                        column,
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