import os
import traceback
from datetime import datetime

from PyQt5.QtWidgets import (
    QMainWindow, QFrame, QMessageBox, QFileDialog, QTableWidgetItem,
    QAction, QHeaderView, QAbstractItemView, QApplication
)
from PyQt5.QtCore import Qt, QDate, QTime, QEvent, QTimer

from ui.ajukan_pinjam import Ui_MainWindow
from model.User import User
from model.connectiondb import get_db_connection

TABLE_STYLE = """
    QTableWidget {
        background-color: #FFFFFF; alternate-background-color: #F4F7FA;
        color: #111827; gridline-color: #D8E1EB; border: 2px solid #2F578A;
        border-radius: 6px; selection-background-color: #CBE7E3; selection-color: #111827;
    }
    QTableWidget::item { color: #111827; padding: 4px; }
    QHeaderView::section {
        background-color: #36ADA3; color: #FFFFFF;
        font-weight: bold; padding: 4px; border: none;
    }
"""


class OkiAjukanPeminjamanController(QMainWindow):
    def __init__(self, user_data, id_ruang_terpilih=None, kode_ruang_terpilih=None):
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

        nama_oki = self.user.get("nama_organisasi") or self.user.get("nama") or "OKI"
        self.ui.lblOki.setText(f"OKI: {nama_oki}")

        self.ui.dateTglPinjam.setDate(QDate.currentDate())
        self.ui.timeJamMulai.setTime(QTime(8, 0))
        self.ui.timeJamSelesai.setTime(QTime(10, 0))

        self._geo_awal = {
            w: w.geometry() for w in (
                self.ui.tableWidget, self.ui.lblOki, self.ui.garisHeader,
                self.ui.lblCatatan, self.ui.lblStatusHasil, self.ui.btnCekKetersediaan
            )
        }

        # Sembunyikan garis vertikal samping sidebar & garis vertikal dekat tabel (garisHeader tetap dibiarkan)
        self._sembunyikan_garis_vertikal()

        # Pastikan tombol cek ketersediaan cukup lebar agar teks tidak terpotong
        g_cek = self._geo_awal[self.ui.btnCekKetersediaan]
        w_cek = max(g_cek.width(), self.ui.btnCekKetersediaan.sizeHint().width() + 16)
        self.ui.btnCekKetersediaan.setGeometry(g_cek.x(), g_cek.y(), w_cek, g_cek.height())

        # Pastikan lblStatusHasil cukup lebar & mendukung wordWrap
        self.ui.lblStatusHasil.setWordWrap(True)
        self.ui.lblStatusHasil.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self._rapikan_label_status()

        if "&&" in (self.ui.lblRuangTgl.text() or ""):
            self.ui.lblRuangTgl.setText(self.ui.lblRuangTgl.text().replace("&&", "&"))

        self.setup_table()
        self.connect_signals()
        self.load_daftar_ruang()

        QTimer.singleShot(0, self._terapkan_layout_konsisten)

    def _sembunyikan_garis_vertikal(self):
        # 1. Garis vertikal di dekat tabel (garisTengah)
        if hasattr(self.ui, "garisTengah") and self.ui.garisTengah is not None:
            self.ui.garisTengah.hide()

        # 2. Garis vertikal di samping navigasi sidebar (baik bernama garisSidebar atau QFrame.VLine)
        for nama in ("garisSidebar", "garis_sidebar", "lineSidebar", "line"):
            obj = getattr(self.ui, nama, None)
            if isinstance(obj, QFrame) and obj is not self.ui.garisHeader:
                obj.hide()

        central = self.centralWidget()
        if central is not None:
            for frame in central.findChildren(QFrame):
                if frame is self.ui.garisHeader or frame is self.ui.tableWidget:
                    continue
                geo = frame.geometry()
                is_vline = (
                    frame.frameShape() == QFrame.VLine
                    or (0 < geo.width() <= 6 and geo.height() >= 100)
                )
                if is_vline:
                    frame.hide()

    def _rapikan_label_status(self):
        g_status = self._geo_awal[self.ui.lblStatusHasil]
        batas_kanan = self.ui.tableWidget.x() - 16
        lebar_aman = max(g_status.width(), batas_kanan - g_status.x())
        tinggi_aman = max(g_status.height(), 32)
        y_aman = g_status.y() - max(0, (tinggi_aman - g_status.height()) // 2)
        self.ui.lblStatusHasil.setGeometry(g_status.x(), y_aman, lebar_aman, tinggi_aman)

    def setup_table(self):
        tabel = self.ui.tableWidget
        tabel.setStyleSheet(TABLE_STYLE)
        tabel.setColumnCount(4)
        tabel.setHorizontalHeaderLabels(["Kegiatan", "Mulai", "Selesai", "Status"])

        header = tabel.horizontalHeader()
        for col in range(4):
            header.setSectionResizeMode(col, QHeaderView.Fixed)
        header.setStretchLastSection(False)
        header.setMinimumHeight(32)
        header.setDefaultAlignment(Qt.AlignCenter)

        tabel.verticalHeader().setVisible(False)
        tabel.verticalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        tabel.setWordWrap(False)
        tabel.setSelectionBehavior(QAbstractItemView.SelectRows)
        tabel.setSelectionMode(QAbstractItemView.SingleSelection)
        tabel.setEditTriggers(QAbstractItemView.NoEditTriggers)
        tabel.setAlternatingRowColors(False)
        tabel.setSortingEnabled(False)
        tabel.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        tabel.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        self._atur_kolom_normal()

    def _atur_kolom_normal(self):
        for col, w in enumerate((220, 90, 90, 120)):
            self.ui.tableWidget.setColumnWidth(col, w)

    def _atur_kolom_maximize(self):
        if not self.isMaximized():
            return
        tabel = self.ui.tableWidget
        w_area = tabel.viewport().width() or max(0, tabel.width() - 2)
        if w_area <= 0:
            return

        proporsi = (0.52, 0.16, 0.16, 0.16)
        minimum = (220, 95, 95, 115)
        lebar_kolom = [max(minimum[i], int(w_area * proporsi[i])) for i in range(4)]

        selisih = w_area - sum(lebar_kolom)
        if selisih > 0:
            lebar_kolom[0] += selisih
        elif selisih < 0:
            kelebihan = abs(selisih)
            for col in (0, 3, 2, 1):
                potong = min(kelebihan, max(0, lebar_kolom[col] - minimum[col]))
                lebar_kolom[col] -= potong
                kelebihan -= potong
                if kelebihan <= 0:
                    break

        for col, w in enumerate(lebar_kolom):
            tabel.setColumnWidth(col, max(1, w))

    def _terapkan_layout_konsisten(self):
        if self._sedang_mengatur:
            return
        self._sedang_mengatur = True
        try:
            QApplication.processEvents()
            central = self.centralWidget()
            tabel = self.ui.tableWidget

            self._sembunyikan_garis_vertikal()

            if not self.isMaximized():
                if central:
                    central.resize(1000, 620)
                for w, geo in self._geo_awal.items():
                    w.setGeometry(geo)
                g_cek = self._geo_awal[self.ui.btnCekKetersediaan]
                w_cek = max(g_cek.width(), self.ui.btnCekKetersediaan.sizeHint().width() + 16)
                self.ui.btnCekKetersediaan.setGeometry(g_cek.x(), g_cek.y(), w_cek, g_cek.height())
                self._rapikan_label_status()
                return self._atur_kolom_normal()

            if central:
                cw, ch = max(1000, central.width()), max(620, central.height())
                central.resize(cw, ch)

                g_oki = self._geo_awal[self.ui.lblOki]
                w_oki = max(190, self.ui.lblOki.sizeHint().width() + 12)
                self.ui.lblOki.setGeometry(cw - w_oki - 20, g_oki.y(), w_oki, g_oki.height())

                g_hdr = self._geo_awal[self.ui.garisHeader]
                self.ui.garisHeader.setGeometry(g_hdr.x(), g_hdr.y(), max(765, cw - g_hdr.x() - 20), g_hdr.height())
                self.ui.garisHeader.show()

                g_tbl, g_cat = self._geo_awal[tabel], self._geo_awal[self.ui.lblCatatan]
                w_tbl = max(351, cw - g_tbl.x() - 20)
                h_tbl = max(200, ch - g_tbl.y() - g_cat.height() - 30)

                tabel.setGeometry(g_tbl.x(), g_tbl.y(), w_tbl, h_tbl)
                self.ui.lblCatatan.setGeometry(g_tbl.x() + 10, g_tbl.y() + h_tbl + 8, max(330, w_tbl - 20), g_cat.height())

                self._rapikan_label_status()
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
        koneksi = [
            (self.ui.btnDashboard.clicked, self.buka_dashboard),
            (self.ui.btnDaftarRuang.clicked, self.buka_daftar_ruang),
            (self.ui.btnAjukanPinjam.clicked, self.reset_form),
            (self.ui.btnRiwayat.clicked, self.buka_riwayat),
            (self.ui.btnJadwal.clicked, self.buka_jadwal),
            (self.ui.btnLogout.clicked, self.logout),
            (self.ui.btnCekKetersediaan.clicked, self.cek_ketersediaan),
            (self.ui.btnPilihSurat.clicked, self.pilih_surat),
            (self.ui.btnReset.clicked, self.reset_form),
            (self.ui.btnKirim.clicked, self.simpan_pengajuan),
            (self.ui.comboRuang.currentIndexChanged, self.update_info_jadwal),
            (self.ui.dateTglPinjam.dateChanged, self.update_info_jadwal),
        ]
        for signal, slot in koneksi:
            signal.connect(slot)

        actions = list(self.findChildren(QAction))
        if self.menuBar():
            actions.extend(self.menuBar().actions())

        routes = [
            (("dashboard",), self.buka_dashboard),
            (("daftar ruang",), self.buka_daftar_ruang),
            (("ajukan",), self.reset_form),
            (("riwayat",), self.buka_riwayat),
            (("jadwal",), self.buka_jadwal),
            (("profil",), self.buka_profil),
            (("logout", "keluar"), self.logout),
        ]
        for act in dict.fromkeys(actions):
            teks = act.text().lower().replace("&", "").strip()
            for keys, slot in routes:
                if any(k in teks for k in keys):
                    act.triggered.connect(slot)
                    break

    def load_daftar_ruang(self):
        conn = cursor = None
        try:
            conn = get_db_connection()
            if not conn:
                raise Exception("Koneksi database gagal.")
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id_ruang, kode_ruang, nama_ruang, lokasi_gedung, kapasitas, status_ruang "
                "FROM ruang ORDER BY kode_ruang ASC"
            )
            self.ui.comboRuang.clear()
            for id_r, kode, nama, gedung, kap, status in cursor.fetchall() or []:
                if str(status or "").strip().lower() == "tersedia":
                    self.ui.comboRuang.addItem(f"{kode or '-'} - {nama or '-'} ({gedung or '-'}, {kap} Org)", id_r)

            self.pilih_ruang(self.id_ruang_terpilih, self.kode_ruang_terpilih)
            self.update_info_jadwal()
        except Exception as e:
            traceback.print_exc()
            QMessageBox.critical(self, "Database Error", f"Gagal mengambil daftar ruang.\n\n{e}")
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def pilih_ruang(self, id_ruang=None, kode_ruang=None):
        for i in range(self.ui.comboRuang.count()):
            if id_ruang is not None and str(self.ui.comboRuang.itemData(i)) == str(id_ruang):
                return self.ui.comboRuang.setCurrentIndex(i)
            if kode_ruang:
                kode_item = self.ui.comboRuang.itemText(i).split(" - ", 1)[0].strip()
                if kode_item.lower() == str(kode_ruang).strip().lower():
                    return self.ui.comboRuang.setCurrentIndex(i)

    def get_selected_room_id(self):
        return self.ui.comboRuang.currentData()

    def get_selected_room_code(self):
        idx = self.ui.comboRuang.currentIndex()
        return self.ui.comboRuang.itemText(idx).split(" - ", 1)[0].strip() if idx >= 0 else None

    def get_selected_date(self):
        return self.ui.dateTglPinjam.date().toPyDate()

    def get_selected_datetime(self):
        tgl = self.get_selected_date()
        return (
            datetime.combine(tgl, self.ui.timeJamMulai.time().toPyTime()),
            datetime.combine(tgl, self.ui.timeJamSelesai.time().toPyTime()),
        )

    def cek_ketersediaan(self):
        id_ruang = self.get_selected_room_id()
        if id_ruang is None:
            QMessageBox.warning(self, "Peringatan", "Pilih ruang terlebih dahulu.")
            return False

        mulai, selesai = self.get_selected_datetime()
        if selesai <= mulai:
            QMessageBox.warning(self, "Peringatan", "Jam selesai harus lebih besar dari jam mulai.")
            return False

        conn = cursor = None
        try:
            conn = get_db_connection()
            if not conn:
                raise Exception("Koneksi database gagal.")
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COUNT(*) FROM pengajuan_peminjaman
                WHERE id_ruang = %s AND status_pengajuan IN ('Menunggu', 'Disetujui')
                  AND (%s < tanggal_selesai AND %s > tanggal_mulai)
            """, (id_ruang, mulai, selesai))

            tersedia = cursor.fetchone()[0] == 0
            self._rapikan_label_status()
            self.ui.lblStatusHasil.setText(
                "Ruangan tersedia pada waktu tersebut." if tersedia else "Ruangan tidak tersedia pada waktu tersebut."
            )
            self.ui.lblStatusHasil.setStyleSheet(
                f"color: {'#36ADA3' if tersedia else '#FF5A5F'}; font-weight: bold;"
            )
            self.load_jadwal_terpakai()
            return tersedia
        except Exception as e:
            traceback.print_exc()
            QMessageBox.critical(self, "Error", f"Gagal mengecek ketersediaan.\n\n{e}")
            return False
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def update_info_jadwal(self):
        if self.ui.comboRuang.currentIndex() < 0:
            self.ui.tableWidget.setRowCount(0)
        else:
            self.load_jadwal_terpakai()

    def load_jadwal_terpakai(self):
        id_ruang = self.get_selected_room_id()
        if id_ruang is None:
            return self.ui.tableWidget.setRowCount(0)

        tanggal = self.get_selected_date()
        conn = cursor = None
        try:
            conn = get_db_connection()
            if not conn:
                raise Exception("Koneksi database gagal.")
            cursor = conn.cursor()
            cursor.execute("""
                SELECT nama_kegiatan, tanggal_mulai, tanggal_selesai, status_pengajuan
                FROM pengajuan_peminjaman
                WHERE id_ruang = %s AND DATE(tanggal_mulai) = DATE(%s)
                  AND status_pengajuan IN ('Menunggu', 'Disetujui')
                ORDER BY tanggal_mulai ASC
            """, (id_ruang, tanggal))
            rows = cursor.fetchall() or []

            tabel = self.ui.tableWidget
            tabel.setUpdatesEnabled(False)
            tabel.setRowCount(len(rows))

            for r_idx, (kegiatan, mulai, selesai, status) in enumerate(rows):
                vals = [
                    str(kegiatan or "-"),
                    mulai.strftime("%H:%M") if mulai else "-",
                    selesai.strftime("%H:%M") if selesai else "-",
                    str(status or "-"),
                ]
                for col, val in enumerate(vals):
                    item = QTableWidgetItem(val)
                    if col in (1, 2, 3):
                        item.setTextAlignment(Qt.AlignCenter)
                    tabel.setItem(r_idx, col, item)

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
        file_path, _ = QFileDialog.getOpenFileName(self, "Pilih Surat Pengajuan", "", "PDF Files (*.pdf)")
        if not file_path:
            return
        try:
            with open(file_path, "rb") as f:
                self.blob_surat = f.read()
            self.nama_file = os.path.basename(file_path)
            self.ui.editSurat.setText(self.nama_file)
        except Exception as e:
            traceback.print_exc()
            QMessageBox.critical(self, "Error", f"Gagal membaca file.\n\n{e}")

    def simpan_pengajuan(self):
        nama_kegiatan = self.ui.editNamaKegiatan.text().strip()
        id_ruang = self.get_selected_room_id()

        if not nama_kegiatan:
            return QMessageBox.warning(self, "Peringatan", "Nama kegiatan wajib diisi.")
        if id_ruang is None:
            return QMessageBox.warning(self, "Peringatan", "Pilih ruang terlebih dahulu.")

        mulai, selesai = self.get_selected_datetime()
        if selesai <= mulai:
            return QMessageBox.warning(self, "Peringatan", "Jam selesai harus lebih besar dari jam mulai.")
        if self.blob_surat is None:
            return QMessageBox.warning(self, "Peringatan", "Surat pengajuan wajib dilampirkan.")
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
                blob_surat=self.blob_surat,
            )
            QMessageBox.information(self, "Berhasil", "Pengajuan peminjaman berhasil dikirim.")
            self.reset_form()
        except Exception as e:
            traceback.print_exc()
            QMessageBox.critical(self, "Error", f"Gagal menyimpan pengajuan.\n\n{e}")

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

    def _pindah_halaman(self, controller_cls):
        sedang_max = self.isMaximized()
        geo_norm = self.normalGeometry()
        self.win = controller_cls(self.user)

        if sedang_max:
            self.win.showMaximized()
        else:
            if geo_norm.isValid() and not geo_norm.isEmpty():
                self.win.setGeometry(geo_norm)
            self.win.show()

        self.win.raise_()
        self.win.activateWindow()
        self.close()

    def buka_dashboard(self):
        from controller.dashboard_oki import DashboardOKIController
        self._pindah_halaman(DashboardOKIController)

    def buka_daftar_ruang(self):
        from controller.oki_lihat_ruang import OkiLihatRuangController
        self._pindah_halaman(OkiLihatRuangController)

    def buka_riwayat(self):
        from controller.oki_riwayat_pengajuan import OkiRiwayatPengajuanController
        self._pindah_halaman(OkiRiwayatPengajuanController)

    def buka_jadwal(self):
        from controller.oki_jadwal_disetujui import OKIJadwalDisetujuiController
        self._pindah_halaman(OKIJadwalDisetujuiController)

    def buka_profil(self):
        from controller.oki_lihat_profil import OkiLihatProfilController
        self._pindah_halaman(OkiLihatProfilController)

    def logout(self):
        if QMessageBox.question(self, "Konfirmasi Logout", "Apakah Anda yakin ingin keluar dari sistem?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            from controller.login import LoginController
            self.win = LoginController()
            self.win.show()
            self.close()