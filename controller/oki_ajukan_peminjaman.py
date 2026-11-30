import os
from datetime import datetime

from PyQt5.QtWidgets import (
    QMainWindow,
    QWidget,
    QMessageBox,
    QFileDialog,
    QLineEdit,
    QTextEdit,
    QPlainTextEdit,
    QComboBox,
    QDateEdit,
    QTimeEdit,
    QDateTimeEdit,
    QPushButton,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QAction,
)
from PyQt5.QtCore import QDate, QTime, QDateTime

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

        self.user = user_data
        self.model = User()
        self.path_surat = ""

        # ==========================================================
        # INFORMASI OKI
        # ==========================================================
        nama_oki = self.user.get(
            "nama_organisasi"
        ) or self.user.get(
            "nama",
            "OKI"
        )

        lbl_oki = self.ui.__dict__.get("lblOki")
        if not isinstance(lbl_oki, QLabel):
            lbl_oki = self.ui.__dict__.get("label_oki")

        if isinstance(lbl_oki, QLabel):
            lbl_oki.setText(f"OKI: {nama_oki}")

        # ==========================================================
        # CARI KOMPONEN FORM
        # ==========================================================

        self.cmb_ruang = self._cari_widget(
            ["cmbRuang", "comboRuang", "comboBox"],
            QComboBox
        )

        if not self.cmb_ruang:
            combos = self.findChildren(QComboBox)
            self.cmb_ruang = combos[0] if combos else None

        self.inp_keperluan = self._cari_widget(
            ["txtKeperluan", "textEdit", "plainTextEdit"],
            (QTextEdit, QPlainTextEdit)
        )

        self.lbl_file = self._cari_widget(
            [
                "lblFileSurat",
                "lblNamaFile",
                "lblFile",
                "lineEdit_2",
                "txtFileSurat",
                "inputFile",
            ],
            (QLabel, QLineEdit)
        )

        self.lbl_status_cek = self._cari_widget(
            ["lblStatusJadwal", "lblStatus", "label_status"],
            QLabel
        )

        self.tbl_jadwal = self._cari_widget(
            ["tblJadwal", "tableWidget"],
            QTableWidget
        )

        # ==========================================================
        # CARI KOMPONEN FILE
        # ==========================================================

        if not self.lbl_file:
            for widget in self.findChildren((QLabel, QLineEdit)):

                if isinstance(widget, QLabel):
                    teks_widget = widget.text().lower()

                else:
                    teks_widget = widget.placeholderText().lower()

                if (
                    any(
                        kata in teks_widget
                        for kata in (
                            "belum ada file",
                            "file surat",
                            "pilih file",
                            ".pdf",
                        )
                    )
                    or (
                        isinstance(widget, QLineEdit)
                        and widget.isReadOnly()
                    )
                ):
                    self.lbl_file = widget
                    break

        # ==========================================================
        # INPUT KEGIATAN
        # ==========================================================

        self.inp_kegiatan = self._cari_widget(
            [
                "txtKegiatan",
                "txtNamaKegiatan",
                "inputKegiatan",
                "inputNamaKegiatan",
                "lineEdit",
            ],
            QLineEdit
        )

        if not self.inp_kegiatan:
            self.inp_kegiatan = next(
                (
                    line_edit
                    for line_edit in self.findChildren(QLineEdit)
                    if (
                        line_edit != self.lbl_file
                        and not line_edit.isReadOnly()
                    )
                ),
                None
            )

        # ==========================================================
        # INPUT TANGGAL
        # ==========================================================

        date_edits = [
            widget
            for widget in self.findChildren(QDateEdit)
            if type(widget) is QDateEdit
        ]

        self.inp_tgl = date_edits[0] if date_edits else None

        # ==========================================================
        # INPUT JAM
        # ==========================================================

        time_edits = [
            widget
            for widget in self.findChildren(QTimeEdit)
            if type(widget) is QTimeEdit
        ]

        self.inp_jam_mulai = (
            time_edits[0]
            if len(time_edits) > 0
            else None
        )

        self.inp_jam_selesai = (
            time_edits[1]
            if len(time_edits) > 1
            else None
        )

        # ==========================================================
        # INPUT DATETIME
        # ==========================================================

        dt_edits = [
            widget
            for widget in self.findChildren(QDateTimeEdit)
            if type(widget) is QDateTimeEdit
        ]

        self.dt_mulai = (
            dt_edits[0]
            if len(dt_edits) > 0
            else None
        )

        self.dt_selesai = (
            dt_edits[1]
            if len(dt_edits) > 1
            else None
        )

        # ==========================================================
        # DEFAULT NILAI FORM
        # ==========================================================

        if self.inp_tgl:
            self.inp_tgl.setDate(QDate.currentDate())

        if self.inp_jam_mulai:
            self.inp_jam_mulai.setTime(QTime(8, 0))

        if self.inp_jam_selesai:
            self.inp_jam_selesai.setTime(QTime(12, 0))

        if self.dt_mulai:
            self.dt_mulai.setDateTime(
                QDateTime.currentDateTime()
            )

        if self.dt_selesai:
            self.dt_selesai.setDateTime(
                QDateTime.currentDateTime().addSecs(3600)
            )

        # ==========================================================
        # LOAD RUANGAN
        # ==========================================================

        self._load_daftar_ruang(
            id_ruang_terpilih,
            kode_ruang_terpilih
        )

        # ==========================================================
        # TOMBOL
        # ==========================================================

        btn_cek = self._cari_widget(
            [
                "btnCekJadwal",
                "btnCekKetersediaan",
                "pushButton_7",
            ],
            QPushButton
        )

        btn_pilih = self._cari_widget(
            [
                "btnPilihFile",
                "btnUpload",
                "btnBrowse",
                "pushButton_8",
            ],
            QPushButton
        )

        btn_reset = self._cari_widget(
            [
                "btnReset",
                "pushButton_9",
            ],
            QPushButton
        )

        btn_kirim = self._cari_widget(
            [
                "btnKirim",
                "btnAjukan",
                "btnSimpan",
                "pushButton_10",
            ],
            QPushButton
        )

        # ==========================================================
        # DETEKSI TOMBOL BERDASARKAN TEKS
        # ==========================================================

        for btn in self.findChildren(QPushButton):

            teks = btn.text().lower()

            if any(
                kata in teks
                for kata in (
                    "pilih file",
                    "file surat",
                    "upload",
                    "browse",
                    "lampir",
                )
            ):
                btn_pilih = btn

            elif any(
                kata in teks
                for kata in (
                    "cek jadwal",
                    "ketersediaan",
                    "cek ruang",
                )
            ):
                btn_cek = btn

            elif (
                "reset" in teks
                or "bersih" in teks
            ):
                btn_reset = btn

            elif any(
                kata in teks
                for kata in (
                    "kirim",
                    "ajukan pengajuan",
                    "simpan",
                )
            ):
                btn_kirim = btn

        # ==========================================================
        # CONNECT TOMBOL
        # ==========================================================

        if btn_cek:
            btn_cek.setEnabled(True)
            btn_cek.clicked.connect(
                self.cek_ketersediaan_jadwal
            )

        if btn_pilih:
            btn_pilih.setEnabled(True)
            btn_pilih.clicked.connect(
                self.pilih_file_surat
            )

        if btn_reset:
            btn_reset.setEnabled(True)
            btn_reset.clicked.connect(
                self.reset_form
            )

        if btn_kirim:
            btn_kirim.setEnabled(True)
            btn_kirim.clicked.connect(
                self.simpan_pengajuan
            )

        # ==========================================================
        # NAVIGASI
        # ==========================================================

        navigasi = [
            ("btnDashboard", self.buka_dashboard),
            ("btnDaftarRuang", self.buka_daftar_ruang),
            ("btnAjukanPinjam", self.reset_form),
            ("btnRiwayat", self.buka_riwayat),
            ("btnJadwal", self.buka_jadwal),
            ("btnLogout", self.logout),
        ]

        for nama, fungsi in navigasi:

            btn = getattr(
                self.ui,
                nama,
                None
            )

            if isinstance(btn, QPushButton):
                btn.clicked.connect(fungsi)

        self._setup_menubar()

    # ==============================================================
    # HELPER CARI WIDGET
    # ==============================================================

    def _cari_widget(self, kandidat, tipe):

        for nama in kandidat:

            widget = getattr(
                self.ui,
                nama,
                None
            )

            if isinstance(widget, tipe):
                return widget

        return None

    # ==============================================================
    # MENU BAR
    # ==============================================================

    def _setup_menubar(self):

        for act in self.findChildren(QAction):

            teks = (
                act.text()
                .lower()
                .replace("&", "")
                .strip()
            )

            if "dashboard" in teks:
                act.triggered.connect(
                    self.buka_dashboard
                )

            elif "daftar ruang" in teks:
                act.triggered.connect(
                    self.buka_daftar_ruang
                )

            elif "ajukan" in teks:
                act.triggered.connect(
                    self.reset_form
                )

            elif "riwayat" in teks:
                act.triggered.connect(
                    self.buka_riwayat
                )

            elif "jadwal" in teks:
                act.triggered.connect(
                    self.buka_jadwal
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
                    self.logout
                )

    # ==============================================================
    # LOAD DAFTAR RUANGAN
    # ==============================================================

    def _load_daftar_ruang(
        self,
        id_ruang_terpilih=None,
        kode_ruang_terpilih=None
    ):

        if not self.cmb_ruang:
            return

        self.cmb_ruang.setStyleSheet("")
        self.cmb_ruang.clear()

        conn = get_db_connection()
        cursor = conn.cursor()

        try:

            cursor.execute(
                """
                SELECT
                    id_ruang,
                    kode_ruang,
                    nama_ruang
                FROM ruang
                WHERE status_ruang = 'Tersedia'
                ORDER BY kode_ruang ASC
                """
            )

            data_ruang = cursor.fetchall() or []

            for ruang in data_ruang:

                self.cmb_ruang.addItem(
                    f"{ruang[1]} - {ruang[2]}",
                    ruang[0]
                )

        finally:
            cursor.close()
            conn.close()

        self.pilih_ruang(
            id_ruang_terpilih,
            kode_ruang_terpilih
        )

    # ==============================================================
    # PILIH RUANGAN
    # ==============================================================

    def pilih_ruang(
        self,
        id_ruang=None,
        kode_ruang=None
    ):

        if (
            not self.cmb_ruang
            or (
                id_ruang is None
                and not kode_ruang
            )
        ):
            return

        idx = -1

        if id_ruang is not None:
            idx = self.cmb_ruang.findData(
                id_ruang
            )

        if idx < 0 and kode_ruang:

            for i in range(
                self.cmb_ruang.count()
            ):

                if kode_ruang in self.cmb_ruang.itemText(i):

                    idx = i
                    break

        if idx >= 0:
            self.cmb_ruang.setCurrentIndex(idx)

    # ==============================================================
    # AMBIL WAKTU
    # ==============================================================

    def _ambil_waktu_mulai_selesai(self):

        if self.dt_mulai and self.dt_selesai:

            return (
                self.dt_mulai.dateTime().toPyDateTime(),
                self.dt_selesai.dateTime().toPyDateTime(),
            )

        tanggal = (
            self.inp_tgl.date().toPyDate()
            if self.inp_tgl
            else datetime.now().date()
        )

        jam_mulai = (
            self.inp_jam_mulai.time().toPyTime()
            if self.inp_jam_mulai
            else QTime(8, 0).toPyTime()
        )

        jam_selesai = (
            self.inp_jam_selesai.time().toPyTime()
            if self.inp_jam_selesai
            else QTime(12, 0).toPyTime()
        )

        return (
            datetime.combine(
                tanggal,
                jam_mulai
            ),
            datetime.combine(
                tanggal,
                jam_selesai
            ),
        )

    # ==============================================================
    # CEK KETERSEDIAAN JADWAL
    # ==============================================================

    def cek_ketersediaan_jadwal(self):

        if (
            not self.cmb_ruang
            or not self.cmb_ruang.currentData()
        ):
            return False

        id_ruang = self.cmb_ruang.currentData()

        dt_mulai, dt_selesai = (
            self._ambil_waktu_mulai_selesai()
        )

        if dt_selesai <= dt_mulai:

            QMessageBox.warning(
                self,
                "Validasi Waktu",
                "Jam selesai harus lebih akhir dari jam mulai!"
            )

            return False

        conn = get_db_connection()
        cursor = conn.cursor()

        try:

            if self.tbl_jadwal:

                cursor.execute(
                    """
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
                    """,
                    (
                        id_ruang,
                        dt_mulai,
                    )
                )

                jadwal_hari_ini = (
                    cursor.fetchall() or []
                )

                self.tbl_jadwal.setColumnCount(3)

                self.tbl_jadwal.setHorizontalHeaderLabels(
                    [
                        "Kegiatan",
                        "Jam",
                        "Status",
                    ]
                )

                self.tbl_jadwal.setRowCount(
                    len(jadwal_hari_ini)
                )

                for idx, jadwal in enumerate(
                    jadwal_hari_ini
                ):

                    jam_str = (
                        f"{jadwal[1].strftime('%H:%M')}"
                        f" - "
                        f"{jadwal[2].strftime('%H:%M')}"
                    )

                    self.tbl_jadwal.setItem(
                        idx,
                        0,
                        QTableWidgetItem(
                            jadwal[0]
                        )
                    )

                    self.tbl_jadwal.setItem(
                        idx,
                        1,
                        QTableWidgetItem(
                            jam_str
                        )
                    )

                    self.tbl_jadwal.setItem(
                        idx,
                        2,
                        QTableWidgetItem(
                            jadwal[3]
                        )
                    )

            cursor.execute(
                """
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
                """,
                (
                    id_ruang,
                    dt_mulai,
                    dt_selesai,
                )
            )

            bentrok = (
                cursor.fetchone()[0] > 0
            )

        finally:
            cursor.close()
            conn.close()

        if self.lbl_status_cek:

            if bentrok:

                self.lbl_status_cek.setText(
                    "Bentrok / Tidak Tersedia!"
                )

                self.lbl_status_cek.setStyleSheet(
                    "color: #C0392B; font-weight: bold;"
                )

            else:

                self.lbl_status_cek.setText(
                    "Tersedia!"
                )

                self.lbl_status_cek.setStyleSheet(
                    "color: #1E8449; font-weight: bold;"
                )

        return not bentrok

    # ==============================================================
    # PILIH FILE SURAT
    # ==============================================================

    def pilih_file_surat(self):

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Pilih Surat Pengajuan",
            "",
            "Dokumen (*.pdf *.jpg *.jpeg *.png);;"
            "Semua File (*.*)"
        )

        if not file_path:
            return

        if os.path.getsize(file_path) > 10 * 1024 * 1024:

            QMessageBox.warning(
                self,
                "Ukuran File",
                "Maksimal ukuran file surat adalah 10 MB."
            )

            return

        self.path_surat = file_path

        if self.lbl_file:

            self.lbl_file.setText(
                os.path.basename(file_path)
            )

    # ==============================================================
    # SIMPAN PENGAJUAN
    # ==============================================================

    def simpan_pengajuan(self):

        nama_kegiatan = (
            self.inp_kegiatan.text().strip()
            if self.inp_kegiatan
            else ""
        )

        id_ruang = (
            self.cmb_ruang.currentData()
            if self.cmb_ruang
            else None
        )

        dt_mulai, dt_selesai = (
            self._ambil_waktu_mulai_selesai()
        )

        # ----------------------------------------------------------
        # KEPERLUAN
        # ----------------------------------------------------------

        if isinstance(
            self.inp_keperluan,
            (QTextEdit, QPlainTextEdit)
        ):

            keperluan = (
                self.inp_keperluan
                .toPlainText()
                .strip()
            )

        elif isinstance(
            self.inp_keperluan,
            QLineEdit
        ):

            keperluan = (
                self.inp_keperluan
                .text()
                .strip()
            )

        else:

            keperluan = nama_kegiatan

        # ----------------------------------------------------------
        # VALIDASI
        # ----------------------------------------------------------

        if not nama_kegiatan:

            QMessageBox.warning(
                self,
                "Validasi",
                "Nama kegiatan wajib diisi!"
            )

            return

        if not id_ruang:

            QMessageBox.warning(
                self,
                "Validasi",
                "Pilih ruangan terlebih dahulu!"
            )

            return

        if dt_selesai <= dt_mulai:

            QMessageBox.warning(
                self,
                "Validasi",
                "Waktu selesai harus lebih akhir "
                "dari waktu mulai!"
            )

            return

        if (
            not self.path_surat
            or not os.path.exists(self.path_surat)
        ):

            QMessageBox.warning(
                self,
                "Validasi",
                "Pilih file surat pengajuan terlebih dahulu!"
            )

            return

        # ----------------------------------------------------------
        # CEK BENTROK
        # ----------------------------------------------------------

        if not self.cek_ketersediaan_jadwal():

            QMessageBox.warning(
                self,
                "Jadwal Bentrok",
                "Ruangan sudah dipakai pada jam tersebut!"
            )

            return

        # ----------------------------------------------------------
        # BACA FILE
        # ----------------------------------------------------------

        try:

            nama_file = os.path.basename(
                self.path_surat
            )

            with open(
                self.path_surat,
                "rb"
            ) as file:

                blob_surat = file.read()

        except Exception as e:

            QMessageBox.critical(
                self,
                "Error File",
                f"Gagal membaca file surat:\n{e}"
            )

            return

        # ----------------------------------------------------------
        # INSERT DATABASE
        # ----------------------------------------------------------

        sukses = self.model.insert_pengajuan_oki(
            id_oki=self.user["id_pengguna"],
            id_ruang=id_ruang,
            nama_kegiatan=nama_kegiatan,
            tanggal_mulai=dt_mulai,
            tanggal_selesai=dt_selesai,
            keperluan=keperluan,
            nama_file=nama_file,
            blob_surat=blob_surat,
        )

        if sukses:

            QMessageBox.information(
                self,
                "Berhasil",
                "Pengajuan peminjaman ruang berhasil dikirim!"
            )

            self.reset_form()

        else:

            QMessageBox.critical(
                self,
                "Gagal",
                "Gagal menyimpan pengajuan ke database."
            )

    # ==============================================================
    # RESET FORM
    # ==============================================================

    def reset_form(self):

        if self.inp_kegiatan:
            self.inp_kegiatan.clear()

        if isinstance(
            self.inp_keperluan,
            (QTextEdit, QPlainTextEdit, QLineEdit)
        ):

            self.inp_keperluan.clear()

        self.path_surat = ""

        if self.lbl_file:

            self.lbl_file.setText(
                "Belum ada file dipilih"
            )

        if self.lbl_status_cek:

            self.lbl_status_cek.clear()

    # ==============================================================
    # NAVIGASI DASHBOARD
    # ==============================================================

    def buka_dashboard(self):

        from controller.dashboard_oki import (
            DashboardOKIController
        )

        self.win = DashboardOKIController(
            self.user
        )

        self.win.show()
        self.close()

    # ==============================================================
    # NAVIGASI DAFTAR RUANG
    # ==============================================================

    def buka_daftar_ruang(self):

        from controller.oki_lihat_ruang import (
            OkiLihatRuangController
        )

        self.win = OkiLihatRuangController(
            self.user
        )

        self.win.show()
        self.close()

    # ==============================================================
    # NAVIGASI RIWAYAT
    # ==============================================================

    def buka_riwayat(self):

        from controller.oki_riwayat_pengajuan import (
            OkiRiwayatPengajuanController
        )

        self.win = OkiRiwayatPengajuanController(
            self.user
        )

        self.win.show()
        self.close()

    # ==============================================================
    # NAVIGASI JADWAL
    # ==============================================================

    def buka_jadwal(self):

        from controller.oki_jadwal_disetujui import (
            OKIJadwalDisetujuiController
        )

        self.win = OKIJadwalDisetujuiController(
            self.user
        )

        self.win.show()
        self.close()

    # ==============================================================
    # NAVIGASI PROFIL
    # ==============================================================

    def buka_profil(self):

        from controller.oki_lihat_profil import (
            OkiLihatProfilController
        )

        self.win = OkiLihatProfilController(
            self.user
        )

        self.win.show()
        self.close()

    # ==============================================================
    # LOGOUT
    # ==============================================================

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