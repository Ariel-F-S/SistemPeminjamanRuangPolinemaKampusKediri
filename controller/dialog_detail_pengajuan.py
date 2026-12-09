import os
import tempfile
from PyQt5.QtWidgets import (
    QDialog, QMessageBox, QLabel, QLineEdit, QTextEdit, QPlainTextEdit, QPushButton
)
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtCore import QUrl, QPoint

import ui.detail_peminjaman as _ui_form
from model.connectiondb import get_db_connection

_ui_name = next(n for n in dir(_ui_form) if n.startswith("Ui_"))
_UiClass = getattr(_ui_form, _ui_name)


class DialogDetailPengajuanController(QDialog):
    def __init__(self, id_pengajuan, user_data=None, parent=None):
        if not isinstance(user_data, dict):
            parent, user_data = user_data, {}

        super().__init__(parent)
        self.ui = _UiClass()
        self.ui.setupUi(self)

        self.id_pengajuan = id_pengajuan
        self.user = user_data
        self.file_surat_path = None
        self.surat_blob = None
        self.nama_file_surat = None

        for btn in self.findChildren(QPushButton):
            ident = f"{btn.text()} {btn.objectName()}".lower()
            if any(k in ident for k in ("surat", "pdf", "berkas", "lampiran", "lihat")):
                btn.clicked.connect(self.buka_surat)
            elif any(k in ident for k in ("tutup", "batal", "close", "kembali", "ok")):
                btn.clicked.connect(self.reject)

        self.load_detail()

    def _pos_dialog(self, widget):
        return widget.mapTo(self, QPoint(0, 0))

    def _isi_field(self, kandidat_nama, nilai):
        for nama in kandidat_nama:
            w = getattr(self.ui, nama, None)
            if isinstance(w, QLabel):
                w.setText(str(nilai))
                return True
            if isinstance(w, QLineEdit):
                w.setText(str(nilai))
                w.setReadOnly(True)
                return True
            if isinstance(w, (QTextEdit, QPlainTextEdit)):
                w.setPlainText(str(nilai))
                w.setReadOnly(True)
                return True
        return False

    def _isi_label_berdasarkan_posisi(self, mapping_sejajar, mapping_bawah):
        semua_label = self.findChildren(QLabel)
        label_nilai = [lbl for lbl in semua_label if lbl.text().strip().lower() == "textlabel"]

        for mode, mappings in (("sejajar", mapping_sejajar), ("bawah", mapping_bawah)):
            for lbl_judul in semua_label:
                if lbl_judul in label_nilai:
                    continue
                teks_judul = lbl_judul.text().lower().strip()
                pos_j = self._pos_dialog(lbl_judul)

                for kunci, nilai in mappings:
                    if kunci not in teks_judul:
                        continue
                    if mode == "sejajar":
                        kandidat = [
                            v for v in label_nilai
                            if abs(self._pos_dialog(v).y() - pos_j.y()) <= 15 and self._pos_dialog(v).x() >= pos_j.x()
                        ]
                        key_fn = lambda v: self._pos_dialog(v).x()
                    else:
                        kandidat = [v for v in label_nilai if self._pos_dialog(v).y() > pos_j.y()]
                        key_fn = lambda v: self._pos_dialog(v).y()

                    if kandidat:
                        target = min(kandidat, key=key_fn)
                        target.setText(str(nilai))
                        if mode == "bawah":
                            target.setWordWrap(True)
                        target.adjustSize()
                        label_nilai.remove(target)
                    break

    def load_detail(self):
        conn = cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SHOW COLUMNS FROM pengajuan_peminjaman")
            kolom_db = {c[0] for c in cursor.fetchall()}

            sel_file = "p.file_surat_pengajuan" if "file_surat_pengajuan" in kolom_db else "NULL"
            sel_blob = "p.data_surat_pengajuan" if "data_surat_pengajuan" in kolom_db else "NULL"
            sel_tgl = "p.tanggal_pengajuan" if "tanggal_pengajuan" in kolom_db else "p.tanggal_mulai"
            sel_kep = "COALESCE(p.keperluan, '-')" if "keperluan" in kolom_db else "'-'"

            cursor.execute(f"""
                SELECT p.id_pengajuan, COALESCE(u.nama_organisasi, u.nama), p.nama_kegiatan,
                       {sel_tgl}, r.kode_ruang, r.nama_ruang, r.lokasi_gedung,
                       p.tanggal_mulai, p.tanggal_selesai, p.status_pengajuan,
                       {sel_kep}, COALESCE(p.catatan_verifikasi, '-'), {sel_file}, {sel_blob}
                FROM pengajuan_peminjaman p
                JOIN ruang r ON p.id_ruang = r.id_ruang
                JOIN pengguna u ON p.id_oki = u.id_pengguna
                WHERE p.id_pengajuan = %s
            """, (self.id_pengajuan,))
            row = cursor.fetchone()
        except Exception as e:
            return QMessageBox.critical(self, "Error Database", f"Gagal memuat detail pengajuan:\n{e}")
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

        if not row:
            return QMessageBox.warning(self, "Data Tidak Ditemukan", "Detail pengajuan tidak ditemukan.")

        self.file_surat_path, self.surat_blob = row[12], row[13]
        self.nama_file_surat = os.path.basename(self.file_surat_path) if self.file_surat_path else f"Surat_Pengajuan_{row[0]}.pdf"
        teks_surat = self.nama_file_surat if (self.file_surat_path or self.surat_blob) else "Tidak ada berkas terlampir"

        oki, kegiatan, status = row[1], row[2], row[9]
        tgl_ajukan = row[3].strftime("%d-%m-%Y %H:%M") if hasattr(row[3], "strftime") else str(row[3])
        ruang = f"{row[4]} - {row[5]} ({row[6]})"
        tanggal = row[7].strftime("%d-%m-%Y") if hasattr(row[7], "strftime") else str(row[7])
        waktu = f"{row[7].strftime('%H:%M')} - {row[8].strftime('%H:%M')} WIB" if hasattr(row[7], "strftime") and hasattr(row[8], "strftime") else "-"
        deskripsi = row[10] if row[10] and str(row[10]).strip() else "-"
        catatan = row[11] if row[11] and str(row[11]).strip() else "-"

        fields = [
            (["lblOki", "lblOrganisasi"], oki),
            (["lblKegiatan", "lblNamaKegiatan"], kegiatan),
            (["lblTanggalPengajuan", "lblTglPengajuan"], tgl_ajukan),
            (["lblRuang", "lblRuangan"], ruang),
            (["lblTanggal", "lblTanggalPinjam"], tanggal),
            (["lblWaktu", "lblJam"], waktu),
            (["lblStatus"], status),
            (["lblDeskripsi", "lblKeperluan", "txtDeskripsi", "txtKeperluan"], deskripsi),
            (["lblSurat", "lblNamaSurat", "txtSurat", "txtNamaSurat"], teks_surat),
            (["lblCatatan", "txtCatatan"], catatan),
        ]
        for names, val in fields:
            self._isi_field(names, val)

        self._isi_label_berdasarkan_posisi(
            mapping_sejajar=[
                ("organisasi", oki), ("nama kegiatan", kegiatan),
                ("tanggal pengajuan", tgl_ajukan), ("status", status),
                ("ruangan", ruang), ("tanggal pinjam", tanggal), ("waktu", waktu),
            ],
            mapping_bawah=[
                ("deskripsi", deskripsi), ("keperluan", deskripsi), ("surat pengajuan", teks_surat),
            ]
        )

    def buka_surat(self):
        if not self.file_surat_path and not self.surat_blob:
            return QMessageBox.information(self, "Lampiran Kosong", "Pengajuan ini tidak memiliki lampiran surat.")

        if isinstance(self.file_surat_path, str) and self.file_surat_path:
            nama_dasar = os.path.basename(self.file_surat_path)
            for path in (self.file_surat_path, os.path.join("uploads", nama_dasar), os.path.join("ui", "uploads", nama_dasar)):
                if os.path.exists(path):
                    QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.abspath(path)))
                    return

        if isinstance(self.surat_blob, (bytes, bytearray, memoryview)):
            nama_bersih = os.path.basename(self.nama_file_surat or f"Surat_PGJ_{self.id_pengajuan}.pdf")
            if not nama_bersih.lower().endswith(".pdf"):
                nama_bersih += ".pdf"

            temp_path = os.path.join(tempfile.gettempdir(), nama_bersih)
            with open(temp_path, "wb") as f:
                f.write(bytes(self.surat_blob))
            QDesktopServices.openUrl(QUrl.fromLocalFile(temp_path))
            return

        QMessageBox.warning(
            self, "File Tidak Ditemukan",
            f"File surat tidak ditemukan di folder penyimpanan maupun database:\n{self.file_surat_path}"
        )


DetailPengajuanController = DialogDetailPengajuanController
DialogDetailPeminjamanController = DialogDetailPengajuanController