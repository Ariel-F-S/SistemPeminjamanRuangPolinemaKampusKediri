import traceback

from PyQt5.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QAction
)
from PyQt5.QtCore import Qt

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

        nama_oki = (
            self.user.get("nama_organisasi")
            or self.user.get("nama")
            or "OKI"
        )

        self.ui.lblOki.setText(f"OKI: {nama_oki}")

        self.setup_table()
        self.load_dropdown_gedung()
        self.connect_signals()
        self.load_data_ruang()

    def setup_table(self):
        self.ui.tableWidget.setColumnCount(6)

        self.ui.tableWidget.setHorizontalHeaderLabels([
            "Kode Ruang",
            "Nama Ruang",
            "Gedung",
            "Kapasitas",
            "Fasilitas",
            "Status"
        ])

        self.ui.tableWidget.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )

        self.ui.tableWidget.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )

        self.ui.tableWidget.setSelectionMode(
            QAbstractItemView.SingleSelection
        )

        self.ui.tableWidget.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

    def load_dropdown_gedung(self):
        pilihan_sebelumnya = self.ui.comboGedung.currentText().strip()

        self.ui.comboGedung.blockSignals(True)
        self.ui.comboGedung.clear()
        self.ui.comboGedung.addItem("Semua")

        conn = None
        cursor = None

        try:
            conn = get_db_connection()

            if conn is None:
                raise Exception("Koneksi database gagal.")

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
                gedung = row[0] if not isinstance(row, dict) else row.get("lokasi_gedung")
                if gedung:
                    self.ui.comboGedung.addItem(str(gedung).strip())

            # Pertahankan pilihan sebelumnya jika masih ada di daftar
            if pilihan_sebelumnya:
                idx = self.ui.comboGedung.findText(
                    pilihan_sebelumnya,
                    Qt.MatchFixedString
                )
                if idx >= 0:
                    self.ui.comboGedung.setCurrentIndex(idx)

        except Exception as e:
            traceback.print_exc()
            print(f"Gagal memuat dropdown gedung: {e}")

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
        self.ui.btnDashboard.clicked.connect(self.buka_dashboard)
        self.ui.btnDaftarRuang.clicked.connect(self.refresh_halaman)
        self.ui.btnAjukanPinjam.clicked.connect(self.buka_ajukan_kosong)
        self.ui.btnRiwayat.clicked.connect(self.buka_riwayat)
        self.ui.btnJadwal.clicked.connect(self.buka_jadwal)
        self.ui.btnLogout.clicked.connect(self.logout)

        self.ui.btnCari.clicked.connect(self.load_data_ruang)
        self.ui.editCariRuang.textChanged.connect(self.load_data_ruang)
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
            self.ui.actionLogout
        ]

        for action in actions:
            if not isinstance(action, QAction):
                continue

            text = action.text().lower()

            if "dashboard" in text:
                action.triggered.connect(self.buka_dashboard)

            elif "daftar" in text and "ruang" in text:
                action.triggered.connect(self.refresh_halaman)

            elif "ajukan" in text:
                action.triggered.connect(self.buka_ajukan_kosong)

            elif "riwayat" in text:
                action.triggered.connect(self.buka_riwayat)

            elif "jadwal" in text:
                action.triggered.connect(self.buka_jadwal)

            elif "profil" in text:
                action.triggered.connect(self.buka_profil)

            elif "logout" in text:
                action.triggered.connect(self.logout)

    def load_data_ruang(self):
        keyword = self.ui.editCariRuang.text().strip().lower()
        gedung_filter = self.ui.comboGedung.currentText().strip()
        min_kap = self.ui.spinKapasitas.value()

        conn = None
        cursor = None
        rows = []

        try:
            conn = get_db_connection()

            if conn is None:
                raise Exception("Koneksi database gagal.")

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

        self.ui.tableWidget.setRowCount(0)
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
                "status_ruang": status
            }

            self.data_ruang.append(data)

            row_index = self.ui.tableWidget.rowCount()
            self.ui.tableWidget.insertRow(row_index)

            values = [
                kode,
                nama,
                gedung,
                f"{kapasitas} Org",
                fasilitas,
                status
            ]

            for col_index, value in enumerate(values):
                item = QTableWidgetItem(str(value))

                item.setData(
                    Qt.UserRole,
                    data
                )

                self.ui.tableWidget.setItem(
                    row_index,
                    col_index,
                    item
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

            self.win = OkiAjukanPeminjamanController(
                self.user,
                id_ruang_terpilih=info.get("id_ruang"),
                kode_ruang_terpilih=info.get("kode_ruang")
            )

            self.win.show()
            self.close()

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

            self.win = OkiAjukanPeminjamanController(
                self.user
            )

            self.win.show()
            self.close()

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal membuka halaman pengajuan.\n\n{e}"
            )

    def buka_dashboard(self):
        try:
            from controller.dashboard_oki import OkiDashboardController

            self.win = OkiDashboardController(self.user)
            self.win.show()
            self.close()

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal membuka dashboard.\n\n{e}"
            )

    def buka_riwayat(self):
        try:
            from controller.oki_riwayat_pengajuan import OkiRiwayatController

            self.win = OkiRiwayatController(self.user)
            self.win.show()
            self.close()

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal membuka riwayat.\n\n{e}"
            )

    def buka_jadwal(self):
        try:
            from controller.oki_jadwal_disetujui import OkiJadwalController

            self.win = OkiJadwalController(self.user)
            self.win.show()
            self.close()

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal membuka jadwal.\n\n{e}"
            )

    def buka_profil(self):
        try:
            from controller.oki_lihat_profil import OkiProfilController

            self.win = OkiProfilController(self.user)
            self.win.show()
            self.close()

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