import os
import traceback
from datetime import datetime

from PyQt5.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QFileDialog,
    QTableWidgetItem,
    QAction
)
from PyQt5.QtCore import QDate, QTime

from ui.ajukan_pinjam import Ui_MainWindow
from model.User import User
from model.connectiondb import get_db_connection


class OkiAjukanPeminjamanController(QMainWindow):
    def __init__(
        self,
        user_data,
        id_ruang_terpilih=None,
        kode_ruang_terpilih=None
    ):
        super().__init__()

        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user_data or {}

        self.id_ruang_terpilih = id_ruang_terpilih
        self.kode_ruang_terpilih = kode_ruang_terpilih

        self.model = User()

        self.nama_file = None
        self.blob_surat = None

        nama_oki = (
            self.user.get("nama_organisasi")
            or self.user.get("nama")
            or "OKI"
        )

        self.ui.lblOki.setText(
            f"OKI: {nama_oki}"
        )

        self.ui.dateTglPinjam.setDate(
            QDate.currentDate()
        )

        self.ui.timeJamMulai.setTime(
            QTime(8, 0)
        )

        self.ui.timeJamSelesai.setTime(
            QTime(10, 0)
        )

        self.setup_table()
        self.connect_signals()
        self.load_daftar_ruang()

    def setup_table(self):
        self.ui.tableWidget.setColumnCount(4)

        self.ui.tableWidget.setHorizontalHeaderLabels([
            "Kegiatan",
            "Mulai",
            "Selesai",
            "Status"
        ])

        self.ui.tableWidget.setEditTriggers(
            self.ui.tableWidget.NoEditTriggers
        )

    def connect_signals(self):
        self.ui.btnDashboard.clicked.connect(
            self.buka_dashboard
        )

        self.ui.btnDaftarRuang.clicked.connect(
            self.buka_daftar_ruang
        )

        self.ui.btnAjukanPinjam.clicked.connect(
            self.reset_form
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

        self.ui.btnCekKetersediaan.clicked.connect(
            self.cek_ketersediaan
        )

        self.ui.btnPilihSurat.clicked.connect(
            self.pilih_surat
        )

        self.ui.btnReset.clicked.connect(
            self.reset_form
        )

        self.ui.btnKirim.clicked.connect(
            self.simpan_pengajuan
        )

        self.ui.comboRuang.currentIndexChanged.connect(
            self.update_info_jadwal
        )

        self.ui.dateTglPinjam.dateChanged.connect(
            self.update_info_jadwal
        )

        self.connect_menu()

    def connect_menu(self):
        semua_action = list(self.findChildren(QAction))
        if hasattr(self, "menuBar") and self.menuBar():
            semua_action.extend(self.menuBar().actions())

        for act in dict.fromkeys(semua_action):
            teks = act.text().lower().replace("&", "").strip()
            if "dashboard" in teks:
                act.triggered.connect(self.buka_dashboard)
            elif "daftar ruang" in teks:
                act.triggered.connect(self.buka_daftar_ruang)
            elif "ajukan" in teks:
                act.triggered.connect(self.reset_form)
            elif "riwayat" in teks:
                act.triggered.connect(self.buka_riwayat)
            elif "jadwal" in teks:
                act.triggered.connect(self.buka_jadwal)
            elif "profil" in teks:
                act.triggered.connect(self.buka_profil)
            elif "logout" in teks or "keluar" in teks:
                act.triggered.connect(self.logout)

    def load_daftar_ruang(self):
        conn = None
        cursor = None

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

            self.ui.comboRuang.clear()

            for row in rows:
                (
                    id_ruang,
                    kode_ruang,
                    nama_ruang,
                    lokasi_gedung,
                    kapasitas,
                    fasilitas,
                    status_ruang
                ) = row

                status = str(
                    status_ruang or ""
                ).strip().lower()

                if status != "tersedia":
                    continue

                kode = str(
                    kode_ruang or "-"
                )

                nama = str(
                    nama_ruang or "-"
                )

                gedung = str(
                    lokasi_gedung or "-"
                )

                teks = (
                    f"{kode} - {nama} "
                    f"({gedung}, {kapasitas} Org)"
                )

                self.ui.comboRuang.addItem(
                    teks,
                    id_ruang
                )

            self.pilih_ruang(
                self.id_ruang_terpilih,
                self.kode_ruang_terpilih
            )

            self.update_info_jadwal()

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Database Error",
                f"Gagal mengambil daftar ruang.\n\n{e}"
            )

        finally:
            if cursor:
                cursor.close()

            if conn:
                conn.close()

    def pilih_ruang(
        self,
        id_ruang=None,
        kode_ruang=None
    ):
        if self.ui.comboRuang.count() == 0:
            return

        for index in range(
            self.ui.comboRuang.count()
        ):
            data_id = self.ui.comboRuang.itemData(
                index
            )

            teks = self.ui.comboRuang.itemText(
                index
            )

            if (
                id_ruang is not None
                and str(data_id) == str(id_ruang)
            ):
                self.ui.comboRuang.setCurrentIndex(
                    index
                )
                return

            if kode_ruang:
                kode_item = teks.split(
                    " - ",
                    1
                )[0].strip()

                if kode_item.lower() == str(
                    kode_ruang
                ).strip().lower():
                    self.ui.comboRuang.setCurrentIndex(
                        index
                    )
                    return

    def get_selected_room_id(self):
        return self.ui.comboRuang.currentData()

    def get_selected_room_code(self):
        index = self.ui.comboRuang.currentIndex()

        if index < 0:
            return None

        teks = self.ui.comboRuang.itemText(index)

        return teks.split(
            " - ",
            1
        )[0].strip()

    def get_selected_date(self):
        return self.ui.dateTglPinjam.date().toPyDate()

    def get_selected_datetime(self):
        tanggal = self.ui.dateTglPinjam.date()
        jam_mulai = self.ui.timeJamMulai.time()
        jam_selesai = self.ui.timeJamSelesai.time()

        dt_mulai = tanggal.toPyDate()

        mulai = datetime.combine(
            dt_mulai,
            jam_mulai.toPyTime()
        )

        selesai = datetime.combine(
            dt_mulai,
            jam_selesai.toPyTime()
        )

        return mulai, selesai

    def cek_ketersediaan(self):
        id_ruang = self.get_selected_room_id()

        if id_ruang is None:
            QMessageBox.warning(
                self,
                "Peringatan",
                "Pilih ruang terlebih dahulu."
            )
            return False

        mulai, selesai = self.get_selected_datetime()

        if selesai <= mulai:
            QMessageBox.warning(
                self,
                "Peringatan",
                "Jam selesai harus lebih besar dari jam mulai."
            )
            return False

        conn = None
        cursor = None

        try:
            conn = get_db_connection()

            if conn is None:
                raise Exception("Koneksi database gagal.")

            cursor = conn.cursor()

            cursor.execute("""
                SELECT COUNT(*)
                FROM pengajuan_peminjaman
                WHERE id_ruang = %s
                  AND status_pengajuan IN (
                      'Menunggu',
                      'Disetujui'
                  )
                  AND (
                      %s < tanggal_selesai
                      AND %s > tanggal_mulai
                  )
            """, (
                id_ruang,
                mulai,
                selesai
            ))

            jumlah = cursor.fetchone()[0]

            if jumlah > 0:
                self.ui.lblStatusHasil.setText(
                    "Ruangan tidak tersedia pada waktu tersebut."
                )

                self.ui.lblStatusHasil.setStyleSheet(
                    "color: red; font-weight: bold;"
                )

                self.load_jadwal_terpakai()

                return False

            self.ui.lblStatusHasil.setText(
                "Ruangan tersedia pada waktu tersebut."
            )

            self.ui.lblStatusHasil.setStyleSheet(
                "color: green; font-weight: bold;"
            )

            self.load_jadwal_terpakai()

            return True

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal mengecek ketersediaan.\n\n{e}"
            )

            return False

        finally:
            if cursor:
                cursor.close()

            if conn:
                conn.close()

    def update_info_jadwal(self):
        if self.ui.comboRuang.currentIndex() < 0:
            return

        self.load_jadwal_terpakai()

    def load_jadwal_terpakai(self):
        id_ruang = self.get_selected_room_id()

        if id_ruang is None:
            self.ui.tableWidget.setRowCount(0)
            return

        tanggal = self.ui.dateTglPinjam.date().toPyDate()

        conn = None
        cursor = None

        try:
            conn = get_db_connection()

            if conn is None:
                raise Exception("Koneksi database gagal.")

            cursor = conn.cursor()

            cursor.execute("""
                SELECT
                    p.nama_kegiatan,
                    p.tanggal_mulai,
                    p.tanggal_selesai,
                    p.status_pengajuan
                FROM pengajuan_peminjaman p
                WHERE p.id_ruang = %s
                  AND DATE(p.tanggal_mulai) = DATE(%s)
                  AND p.status_pengajuan IN (
                      'Menunggu',
                      'Disetujui'
                  )
                ORDER BY p.tanggal_mulai ASC
            """, (
                id_ruang,
                tanggal
            ))

            rows = cursor.fetchall() or []

            self.ui.tableWidget.setRowCount(0)

            for row in rows:
                nama_kegiatan = row[0]
                mulai = row[1]
                selesai = row[2]
                status = row[3]

                row_index = (
                    self.ui.tableWidget.rowCount()
                )

                self.ui.tableWidget.insertRow(
                    row_index
                )

                values = [
                    str(nama_kegiatan or "-"),
                    mulai.strftime("%H:%M")
                    if mulai else "-",
                    selesai.strftime("%H:%M")
                    if selesai else "-",
                    str(status or "-")
                ]

                for col, value in enumerate(values):
                    self.ui.tableWidget.setItem(
                        row_index,
                        col,
                        QTableWidgetItem(value)
                    )

            kode = self.get_selected_room_code()

            if kode:
                self.ui.lblRuangTglIsi.setText(
                    f"{kode} - "
                    f"{tanggal.strftime('%d-%m-%Y')}"
                )

        except Exception as e:
            traceback.print_exc()

        finally:
            if cursor:
                cursor.close()

            if conn:
                conn.close()

    def pilih_surat(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Pilih Surat Pengajuan",
            "",
            "PDF Files (*.pdf)"
        )

        if not file_path:
            return

        try:
            with open(
                file_path,
                "rb"
            ) as file:
                self.blob_surat = file.read()

            self.nama_file = os.path.basename(
                file_path
            )

            self.ui.editSurat.setText(
                self.nama_file
            )

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal membaca file.\n\n{e}"
            )

    def simpan_pengajuan(self):
        nama_kegiatan = self.ui.editNamaKegiatan.text().strip()
        id_ruang = self.get_selected_room_id()

        if not nama_kegiatan:
            QMessageBox.warning(
                self,
                "Peringatan",
                "Nama kegiatan wajib diisi."
            )
            return

        if id_ruang is None:
            QMessageBox.warning(
                self,
                "Peringatan",
                "Pilih ruang terlebih dahulu."
            )
            return

        mulai, selesai = self.get_selected_datetime()

        if selesai <= mulai:
            QMessageBox.warning(
                self,
                "Peringatan",
                "Jam selesai harus lebih besar dari jam mulai."
            )
            return

        if self.blob_surat is None:
            QMessageBox.warning(
                self,
                "Peringatan",
                "Surat pengajuan wajib dilampirkan."
            )
            return

        if not self.cek_ketersediaan():
            return

        try:
            self.model.insert_pengajuan_oki(
                id_oki=self.user["id_pengguna"],
                id_ruang=id_ruang,
                nama_kegiatan=nama_kegiatan,
                tanggal_mulai=mulai,
                tanggal_selesai=selesai,
                keperluan=nama_kegiatan,
                nama_file=self.nama_file,
                blob_surat=self.blob_surat
            )

            QMessageBox.information(
                self,
                "Berhasil",
                "Pengajuan peminjaman berhasil dikirim."
            )

            self.reset_form()

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal menyimpan pengajuan.\n\n{e}"
            )

    def reset_form(self):
        self.ui.editNamaKegiatan.clear()

        self.nama_file = None
        self.blob_surat = None

        self.ui.editSurat.clear()

        self.ui.lblStatusHasil.clear()

        self.ui.tableWidget.setRowCount(0)

        self.ui.dateTglPinjam.setDate(
            QDate.currentDate()
        )

        self.ui.timeJamMulai.setTime(
            QTime(8, 0)
        )

        self.ui.timeJamSelesai.setTime(
            QTime(10, 0)
        )

        self.load_jadwal_terpakai()

    def buka_dashboard(self):
        try:
            from controller.dashboard_oki import DashboardOKIController

            self.win = DashboardOKIController(
                self.user
            )

            self.win.show()
            self.close()

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal membuka dashboard.\n\n{e}"
            )

    def buka_daftar_ruang(self):
        try:
            from controller.oki_lihat_ruang import (
                OkiLihatRuangController
            )

            self.win = OkiLihatRuangController(
                self.user
            )

            self.win.show()
            self.close()

        except Exception as e:
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error",
                f"Gagal membuka daftar ruang.\n\n{e}"
            )

    def buka_riwayat(self):
        try:
            from controller.oki_riwayat_pengajuan import (
                OkiRiwayatPengajuanController
            )

            self.win = OkiRiwayatPengajuanController(
                self.user
            )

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
            from controller.oki_jadwal_disetujui import (
                OKIJadwalDisetujuiController
            )

            self.win = OKIJadwalDisetujuiController(
                self.user
            )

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
            from controller.oki_lihat_profil import (
                OkiLihatProfilController
            )

            self.win = OkiLihatProfilController(
                self.user
            )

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