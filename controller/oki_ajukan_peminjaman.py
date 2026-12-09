import os
import traceback
from datetime import datetime

from PyQt5.QtWidgets import (
    QMainWindow,
    QMessageBox,
    QFileDialog,
    QTableWidgetItem,
    QAction,
    QHeaderView,
    QAbstractItemView,
    QApplication,
)
from PyQt5.QtCore import (
    Qt,
    QDate,
    QTime,
    QEvent,
    QTimer,
)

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
        self.win = None
        self._sedang_mengatur = False

        self.id_ruang_terpilih = id_ruang_terpilih
        self.kode_ruang_terpilih = kode_ruang_terpilih

        self.model = User()

        self.nama_file = None
        self.blob_surat = None

        self.setWindowTitle("Ajukan Peminjaman - OKI")
        self.setMinimumSize(1000, 642)

        nama_oki = (
            self.user.get("nama_organisasi")
            or self.user.get("nama")
            or "OKI"
        )

        self.ui.lblOki.setText(f"OKI: {nama_oki}")

        self.ui.dateTglPinjam.setDate(QDate.currentDate())
        self.ui.timeJamMulai.setTime(QTime(8, 0))
        self.ui.timeJamSelesai.setTime(QTime(10, 0))

        self._geometry_tabel_awal = self.ui.tableWidget.geometry()
        self._geometry_lbl_oki_awal = self.ui.lblOki.geometry()
        self._geometry_garis_header_awal = self.ui.garisHeader.geometry()
        self._geometry_garis_tengah_awal = self.ui.garisTengah.geometry()
        self._geometry_catatan_awal = self.ui.lblCatatan.geometry()
        self._geometry_status_awal = self.ui.lblStatusHasil.geometry()

        if "&&" in (self.ui.lblRuangTgl.text() or ""):
            self.ui.lblRuangTgl.setText(
                self.ui.lblRuangTgl.text().replace("&&", "&")
            )

        self.setup_table()
        self.connect_signals()
        self.load_daftar_ruang()

        QTimer.singleShot(0, self._terapkan_layout_konsisten)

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

        tabel.setColumnCount(4)
        tabel.setHorizontalHeaderLabels([
            "Kegiatan",
            "Mulai",
            "Selesai",
            "Status"
        ])

        header = tabel.horizontalHeader()
        for col in range(4):
            header.setSectionResizeMode(col, QHeaderView.Fixed)
        header.setStretchLastSection(False)
        header.setMinimumHeight(32)
        header.setDefaultAlignment(Qt.AlignCenter)

        tabel.verticalHeader().setVisible(False)
        tabel.verticalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents
        )
        tabel.setWordWrap(False)
        tabel.setSelectionBehavior(QAbstractItemView.SelectRows)
        tabel.setSelectionMode(QAbstractItemView.SingleSelection)
        tabel.setEditTriggers(QAbstractItemView.NoEditTriggers)
        tabel.setAlternatingRowColors(False)
        tabel.setSortingEnabled(False)

        # Hanya tabel Cek Jadwal Terpakai yang memakai scrollbar
        tabel.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        tabel.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        self._atur_kolom_normal()

    def _atur_kolom_normal(self):
        # Total 520px > lebar awal tabel 351px agar scrollbar horizontal muncul di dalam tabel
        lebar_normal = [220, 90, 90, 120]
        for col, lebar in enumerate(lebar_normal):
            self.ui.tableWidget.setColumnWidth(col, lebar)

    def _atur_kolom_maximize(self):
        if not self.isMaximized():
            return

        tabel = self.ui.tableWidget
        lebar_area = tabel.viewport().width()
        if lebar_area <= 0:
            lebar_area = max(0, tabel.width() - 2)
        if lebar_area <= 0:
            return

        proporsi = [0.52, 0.16, 0.16, 0.16]
        minimum = [220, 95, 95, 115]

        lebar_kolom = [
            max(minimum[i], int(lebar_area * proporsi[i]))
            for i in range(4)
        ]

        selisih = lebar_area - sum(lebar_kolom)
        if selisih > 0:
            lebar_kolom[0] += selisih
        elif selisih < 0:
            kelebihan = abs(selisih)
            for col in (0, 3, 2, 1):
                bisa_kurang = max(0, lebar_kolom[col] - minimum[col])
                potong = min(kelebihan, bisa_kurang)
                lebar_kolom[col] -= potong
                kelebihan -= potong
                if kelebihan <= 0:
                    break

        for col, lebar in enumerate(lebar_kolom):
            tabel.setColumnWidth(col, max(1, lebar))

    def _terapkan_layout_konsisten(self):
        if self._sedang_mengatur:
            return

        self._sedang_mengatur = True
        try:
            QApplication.processEvents()
            central = self.centralWidget()
            tabel = self.ui.tableWidget

            if not self.isMaximized():
                if central is not None:
                    central.resize(1000, 620)
                tabel.setGeometry(self._geometry_tabel_awal)
                self.ui.lblCatatan.setGeometry(self._geometry_catatan_awal)
                self.ui.lblOki.setGeometry(self._geometry_lbl_oki_awal)
                self.ui.garisHeader.setGeometry(self._geometry_garis_header_awal)
                self.ui.garisTengah.setGeometry(self._geometry_garis_tengah_awal)
                self.ui.lblStatusHasil.setGeometry(self._geometry_status_awal)
                self._atur_kolom_normal()
                return

            if central is not None:
                cw = max(1000, central.width())
                ch = max(620, central.height())
                central.resize(cw, ch)

                lebar_oki = max(190, self.ui.lblOki.sizeHint().width() + 12)
                self.ui.lblOki.setGeometry(
                    cw - lebar_oki - 20,
                    self._geometry_lbl_oki_awal.y(),
                    lebar_oki,
                    self._geometry_lbl_oki_awal.height()
                )

                self.ui.garisHeader.setGeometry(
                    self._geometry_garis_header_awal.x(),
                    self._geometry_garis_header_awal.y(),
                    max(765, cw - self._geometry_garis_header_awal.x() - 20),
                    self._geometry_garis_header_awal.height()
                )

                catatan_h = self._geometry_catatan_awal.height()
                margin_bawah = 16
                x_tbl = self._geometry_tabel_awal.x()
                y_tbl = self._geometry_tabel_awal.y()
                w_tbl = max(351, cw - x_tbl - 20)
                h_tbl = max(200, ch - y_tbl - catatan_h - 14 - margin_bawah)

                tabel.setGeometry(x_tbl, y_tbl, w_tbl, h_tbl)
                self.ui.lblCatatan.setGeometry(
                    x_tbl + 10,
                    y_tbl + h_tbl + 8,
                    max(330, w_tbl - 20),
                    catatan_h
                )

                bawah_tengah = max(
                    self._geometry_garis_tengah_awal.y() + self._geometry_garis_tengah_awal.height(),
                    self.ui.lblCatatan.y() + self.ui.lblCatatan.height()
                )
                self.ui.garisTengah.setGeometry(
                    self._geometry_garis_tengah_awal.x(),
                    self._geometry_garis_tengah_awal.y(),
                    self._geometry_garis_tengah_awal.width(),
                    max(520, bawah_tengah - self._geometry_garis_tengah_awal.y())
                )

                self._atur_kolom_maximize()
        finally:
            self._sedang_mengatur = False

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self._terapkan_layout_konsisten)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self._sedang_mengatur:
            QTimer.singleShot(0, self._terapkan_layout_konsisten)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange:
            QTimer.singleShot(0, self._terapkan_layout_konsisten)

    def connect_signals(self):
        self.ui.btnDashboard.clicked.connect(self.buka_dashboard)
        self.ui.btnDaftarRuang.clicked.connect(self.buka_daftar_ruang)
        self.ui.btnAjukanPinjam.clicked.connect(self.reset_form)
        self.ui.btnRiwayat.clicked.connect(self.buka_riwayat)
        self.ui.btnJadwal.clicked.connect(self.buka_jadwal)
        self.ui.btnLogout.clicked.connect(self.logout)

        self.ui.btnCekKetersediaan.clicked.connect(self.cek_ketersediaan)
        self.ui.btnPilihSurat.clicked.connect(self.pilih_surat)
        self.ui.btnReset.clicked.connect(self.reset_form)
        self.ui.btnKirim.clicked.connect(self.simpan_pengajuan)

        self.ui.comboRuang.currentIndexChanged.connect(self.update_info_jadwal)
        self.ui.dateTglPinjam.dateChanged.connect(self.update_info_jadwal)

        self.connect_menu()

    def connect_menu(self):
        semua_action = list(self.findChildren(QAction))
        if self.menuBar():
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
                    _fasilitas,
                    status_ruang
                ) = row

                if str(status_ruang or "").strip().lower() != "tersedia":
                    continue

                kode = str(kode_ruang or "-")
                nama = str(nama_ruang or "-")
                gedung = str(lokasi_gedung or "-")

                teks = f"{kode} - {nama} ({gedung}, {kapasitas} Org)"
                self.ui.comboRuang.addItem(teks, id_ruang)

            self.pilih_ruang(self.id_ruang_terpilih, self.kode_ruang_terpilih)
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

    def pilih_ruang(self, id_ruang=None, kode_ruang=None):
        if self.ui.comboRuang.count() == 0:
            return

        for index in range(self.ui.comboRuang.count()):
            data_id = self.ui.comboRuang.itemData(index)
            teks = self.ui.comboRuang.itemText(index)

            if id_ruang is not None and str(data_id) == str(id_ruang):
                self.ui.comboRuang.setCurrentIndex(index)
                return

            if kode_ruang:
                kode_item = teks.split(" - ", 1)[0].strip()
                if kode_item.lower() == str(kode_ruang).strip().lower():
                    self.ui.comboRuang.setCurrentIndex(index)
                    return

    def get_selected_room_id(self):
        return self.ui.comboRuang.currentData()

    def get_selected_room_code(self):
        index = self.ui.comboRuang.currentIndex()
        if index < 0:
            return None
        return self.ui.comboRuang.itemText(index).split(" - ", 1)[0].strip()

    def get_selected_date(self):
        return self.ui.dateTglPinjam.date().toPyDate()

    def get_selected_datetime(self):
        dt_mulai = self.ui.dateTglPinjam.date().toPyDate()
        mulai = datetime.combine(dt_mulai, self.ui.timeJamMulai.time().toPyTime())
        selesai = datetime.combine(dt_mulai, self.ui.timeJamSelesai.time().toPyTime())
        return mulai, selesai

    def cek_ketersediaan(self):
        id_ruang = self.get_selected_room_id()
        if id_ruang is None:
            QMessageBox.warning(self, "Peringatan", "Pilih ruang terlebih dahulu.")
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
                  AND status_pengajuan IN ('Menunggu', 'Disetujui')
                  AND (%s < tanggal_selesai AND %s > tanggal_mulai)
            """, (id_ruang, mulai, selesai))

            jumlah = cursor.fetchone()[0]

            if jumlah > 0:
                self.ui.lblStatusHasil.setText("Ruangan tidak tersedia pada waktu tersebut.")
                self.ui.lblStatusHasil.setStyleSheet("color: #FF5A5F; font-weight: bold;")
                self.load_jadwal_terpakai()
                return False

            self.ui.lblStatusHasil.setText("Ruangan tersedia pada waktu tersebut.")
            self.ui.lblStatusHasil.setStyleSheet("color: #36ADA3; font-weight: bold;")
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
            self.ui.tableWidget.setRowCount(0)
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
                  AND p.status_pengajuan IN ('Menunggu', 'Disetujui')
                ORDER BY p.tanggal_mulai ASC
            """, (id_ruang, tanggal))

            rows = cursor.fetchall() or []
            tabel = self.ui.tableWidget

            tabel.setUpdatesEnabled(False)
            tabel.setRowCount(0)

            for row in rows:
                nama_kegiatan, mulai, selesai, status = row
                row_index = tabel.rowCount()
                tabel.insertRow(row_index)

                values = [
                    str(nama_kegiatan or "-"),
                    mulai.strftime("%H:%M") if mulai else "-",
                    selesai.strftime("%H:%M") if selesai else "-",
                    str(status or "-"),
                ]

                for col, value in enumerate(values):
                    item = QTableWidgetItem(value)
                    if col in (1, 2, 3):
                        item.setTextAlignment(Qt.AlignCenter)
                    tabel.setItem(row_index, col, item)

            tabel.resizeRowsToContents()
            tabel.setUpdatesEnabled(True)
            tabel.viewport().update()

            kode = self.get_selected_room_code()
            if kode:
                self.ui.lblRuangTglIsi.setText(f"{kode} - {tanggal.strftime('%d-%m-%Y')}")

            if self.isMaximized():
                QTimer.singleShot(0, self._atur_kolom_maximize)

        except Exception:
            self.ui.tableWidget.setUpdatesEnabled(True)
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
            with open(file_path, "rb") as file:
                self.blob_surat = file.read()

            self.nama_file = os.path.basename(file_path)
            self.ui.editSurat.setText(self.nama_file)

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
            QMessageBox.warning(self, "Peringatan", "Nama kegiatan wajib diisi.")
            return

        if id_ruang is None:
            QMessageBox.warning(self, "Peringatan", "Pilih ruang terlebih dahulu.")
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
        self.ui.dateTglPinjam.setDate(QDate.currentDate())
        self.ui.timeJamMulai.setTime(QTime(8, 0))
        self.ui.timeJamSelesai.setTime(QTime(10, 0))
        self.load_jadwal_terpakai()

    def _pindah_halaman(self, controller_baru):
        sedang_max = self.isMaximized()
        geometri_normal = self.normalGeometry()
        self.win = controller_baru

        if sedang_max:
            self.win.showMaximized()
        else:
            if geometri_normal.isValid() and not geometri_normal.isEmpty():
                self.win.setGeometry(geometri_normal)
            self.win.show()

        self.win.raise_()
        self.win.activateWindow()
        self.close()

    def buka_dashboard(self):
        from controller.dashboard_oki import DashboardOKIController
        self._pindah_halaman(DashboardOKIController(self.user))

    def buka_daftar_ruang(self):
        from controller.oki_lihat_ruang import OkiLihatRuangController
        self._pindah_halaman(OkiLihatRuangController(self.user))

    def buka_riwayat(self):
        from controller.oki_riwayat_pengajuan import OkiRiwayatPengajuanController
        self._pindah_halaman(OkiRiwayatPengajuanController(self.user))

    def buka_jadwal(self):
        from controller.oki_jadwal_disetujui import OKIJadwalDisetujuiController
        self._pindah_halaman(OKIJadwalDisetujuiController(self.user))

    def buka_profil(self):
        from controller.oki_lihat_profil import OkiLihatProfilController
        self._pindah_halaman(OkiLihatProfilController(self.user))

    def logout(self):
        reply = QMessageBox.question(
            self,
            "Konfirmasi Logout",
            "Apakah Anda yakin ingin keluar dari sistem?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            from controller.login import LoginController
            self.win = LoginController()
            self.win.show()
            self.close()