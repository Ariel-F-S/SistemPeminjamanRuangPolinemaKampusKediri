import traceback

from PyQt5.QtWidgets import (
    QMainWindow,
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

        self._geometry_tabel_awal = (
            self.ui.tableWidget.geometry()
        )

        self._geometry_lbl_oki_awal = (
            self.ui.lblOki.geometry()
            if hasattr(self.ui, "lblOki") and self.ui.lblOki is not None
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

        nama_oki = (
            self.user.get("nama_organisasi")
            or self.user.get("nama")
            or "OKI"
        )

        self.ui.lblOki.setText(
            f"OKI: {nama_oki}"
        )

        self.setup_table()
        self.load_dropdown_gedung()
        self.connect_signals()
        self.load_data_ruang()

        QTimer.singleShot(0, self._inisialisasi_layout)
        QTimer.singleShot(80, self._inisialisasi_layout)
        QTimer.singleShot(180, self._inisialisasi_layout)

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

    def _inisialisasi_layout(self):
        if self.isMaximized():
            self._atur_responsif_max()
        else:
            self._kembalikan_geometry_normal()

    def setup_table(self):
        tabel = self.ui.tableWidget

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
        if not self.isMaximized():
            return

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

        parent_width = parent_tabel.width()
        parent_height = parent_tabel.height()

        x = self._geometry_tabel_awal.x()
        y = self._geometry_tabel_awal.y()

        margin_kanan = max(
            24,
            self._margin_kanan_awal
        )

        margin_bawah = max(
            28,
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

        self._atur_kolom_maximize()

        QTimer.singleShot(
            0,
            self._atur_kolom_maximize
        )

    def _kembalikan_geometry_normal(self):
        if self.isMaximized():
            return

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

        self.ui.tableWidget.setGeometry(
            self._geometry_tabel_awal
        )

        self._atur_kolom_normal()

    def resizeEvent(self, event):
        super().resizeEvent(event)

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

        if self.isMaximized():
            QTimer.singleShot(
                0,
                self._atur_kolom_maximize
            )
        else:
            self._atur_kolom_normal()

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

        self.win.raise_()
        self.win.activateWindow()
        self.close()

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
            from controller.oki_ajukan_peminjaman import (
                OkiAjukanPeminjamanController
            )

            self._pindah_halaman(
                OkiAjukanPeminjamanController(
                    self.user,
                    id_ruang_terpilih=info.get("id_ruang"),
                    kode_ruang_terpilih=info.get("kode_ruang")
                )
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
            from controller.oki_ajukan_peminjaman import (
                OkiAjukanPeminjamanController
            )

            self._pindah_halaman(
                OkiAjukanPeminjamanController(self.user)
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