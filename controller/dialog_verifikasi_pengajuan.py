import os
import tempfile
from PyQt5.QtWidgets import (
    QDialog, QMessageBox, QLabel, QLineEdit, QTextEdit, QPlainTextEdit, QPushButton
)
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtCore import QUrl

import ui.detail_dan_verifikasi_pengajuan as _ui_form
from model.connectiondb import get_db_connection

_ui_names = [n for n in dir(_ui_form) if n.startswith("Ui_")]
_UiClass = getattr(_ui_form, _ui_names[0] if _ui_names else "Ui_Dialog")


class DialogVerifikasiPengajuanController(QDialog):
    def __init__(self, id_pengajuan, user_data, parent=None):
        super().__init__(parent)
        self.ui = _UiClass()
        self.ui.setupUi(self)

        self.id_pengajuan = id_pengajuan
        self.user = user_data or {}
        self.file_surat_path = None
        self.surat_blob = None
        self.nama_file_surat = None

        texts = self.findChildren(QTextEdit)
        plains = self.findChildren(QPlainTextEdit)
        line_edits = sorted(self.findChildren(QLineEdit), key=lambda w: w.y())

        self.txt_nama_surat = line_edits[0] if line_edits else None
        if isinstance(self.txt_nama_surat, QLineEdit):
            self.txt_nama_surat.setReadOnly(True)

        self.inp_catatan = (
            texts[0] if texts
            else plains[0] if plains
            else (line_edits[-1] if len(line_edits) > 1 else None)
        )

        for btn in self.findChildren(QPushButton):
            ident = f"{btn.text()} {btn.objectName()}".lower()
            if any(k in ident for k in ("setuju", "terima", "approve")):
                btn.clicked.connect(lambda checked=False: self.simpan_verifikasi("Disetujui"))
            elif any(k in ident for k in ("tolak", "reject")):
                btn.clicked.connect(lambda checked=False: self.simpan_verifikasi("Ditolak"))
            elif any(k in ident for k in ("surat", "pdf", "berkas", "lampiran", "lihat")):
                btn.clicked.connect(self.buka_surat)
            elif any(k in ident for k in ("tutup", "batal", "close", "kembali")):
                btn.clicked.connect(self.reject)

        self.load_detail()

    def _isi_field(self, kandidat_nama, nilai):
        for nama in kandidat_nama:
            w = getattr(self.ui, nama, None)
            if isinstance(w, QLabel):
                w.setWordWrap(True)
                w.setText(str(nilai))
                return True
            if isinstance(w, QLineEdit):
                w.setText(str(nilai))
                w.setReadOnly(True)
                return True
        return False

    def _isi_textlabel_berdasarkan_posisi(self, mapping_judul_nilai):
        semua_label = self.findChildren(QLabel)
        sudah_diisi = set()

        for kunci, nilai in mapping_judul_nilai:
            kunci_low = kunci.lower().strip()
            for lbl_judul in semua_label:
                if lbl_judul in sudah_diisi:
                    continue
                teks_judul = lbl_judul.text().lower().strip()
                if teks_judul != "textlabel" and kunci_low in teks_judul:
                    kandidat = [
                        v for v in semua_label
                        if v is not lbl_judul and v not in sudah_diisi
                        and v.text().strip().lower() == "textlabel"
                        and abs(v.y() - lbl_judul.y()) <= 10 and v.x() > lbl_judul.x()
                    ]
                    if kandidat:
                        target = min(kandidat, key=lambda v: v.x())
                        target.setWordWrap(True)
                        target.setText(str(nilai))
                        sudah_diisi.add(target)
                    break

    def load_detail(self):
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SHOW COLUMNS FROM pengajuan_peminjaman")
        kolom_db = {c[0] for c in cursor.fetchall()}

        sel_file = "p.file_surat_pengajuan" if "file_surat_pengajuan" in kolom_db else "NULL"
        sel_blob = "p.data_surat_pengajuan" if "data_surat_pengajuan" in kolom_db else "NULL"

        cursor.execute(f"""
            SELECT p.id_pengajuan, COALESCE(u.nama_organisasi, u.nama), p.nama_kegiatan,
                   r.kode_ruang, r.nama_ruang, r.lokasi_gedung,
                   p.tanggal_mulai, p.tanggal_selesai, p.status_pengajuan,
                   COALESCE(p.catatan_verifikasi, ''), {sel_file}, {sel_blob}
            FROM pengajuan_peminjaman p
            JOIN ruang r ON p.id_ruang = r.id_ruang
            JOIN pengguna u ON p.id_oki = u.id_pengguna
            WHERE p.id_pengajuan = %s
        """, (self.id_pengajuan,))
        row = cursor.fetchone()
        conn.close()

        if not row:
            return QMessageBox.warning(self, "Data Tidak Ditemukan", "Detail pengajuan tidak ditemukan.")

        self.file_surat_path, self.surat_blob = row[10], row[11]
        self.nama_file_surat = os.path.basename(self.file_surat_path) if self.file_surat_path else f"Surat_Pengajuan_{row[0]}.pdf"

        if isinstance(self.txt_nama_surat, QLineEdit):
            self.txt_nama_surat.setText(self.nama_file_surat if (self.file_surat_path or self.surat_blob) else "Tidak ada berkas terlampir")

        id_str = f"PGJ-{int(row[0]):04d}" if str(row[0]).isdigit() else str(row[0])
        oki_str, kegiatan_str = str(row[1] or "-"), str(row[2] or "-")
        ruang_str = f"{row[3]} - {row[4]} ({row[5]})"
        tanggal_str = row[6].strftime("%d-%m-%Y") if row[6] else "-"
        waktu_str = f"{row[6].strftime('%H:%M')} - {row[7].strftime('%H:%M')} WIB" if row[6] and row[7] else "-"
        status_str, catatan_str = str(row[8] or "-"), str(row[9] or "")

        fields = [
            (["lblId", "lblIdPengajuan", "txtId", "label_6"], id_str),
            (["lblOki", "lblOrganisasi", "txtOki", "txtOrganisasi", "label_13"], oki_str),
            (["lblKegiatan", "lblNamaKegiatan", "txtKegiatan", "txtNamaKegiatan", "label_7"], kegiatan_str),
            (["lblRuang", "txtRuang", "label_8"], ruang_str),
            (["lblTanggal", "txtTanggal", "label_14"], tanggal_str),
            (["lblWaktu", "lblJam", "txtWaktu", "label_9"], waktu_str),
            (["lblStatus", "txtStatus", "label_15"], status_str),
        ]
        if not all(self._isi_field(names, val) for names, val in fields):
            self._isi_textlabel_berdasarkan_posisi([
                ("id pengajuan", id_str), ("nama kegiatan", kegiatan_str),
                ("ruang dipinjam", ruang_str), ("waktu pinjam", waktu_str),
                ("organisasi", oki_str), ("tanggal", tanggal_str), ("status", status_str),
            ])

        if self.inp_catatan and catatan_str:
            (self.inp_catatan.setPlainText if hasattr(self.inp_catatan, "setPlainText") else self.inp_catatan.setText)(catatan_str)

    def buka_surat(self):
        if not self.file_surat_path and not self.surat_blob:
            return QMessageBox.information(self, "Lampiran Kosong", "Pengajuan ini tidak memiliki lampiran surat.")

        if isinstance(self.file_surat_path, str) and os.path.exists(self.file_surat_path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.abspath(self.file_surat_path)))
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
            f"File surat tidak ditemukan di folder lokal maupun database:\n{self.file_surat_path}"
        )

    def simpan_verifikasi(self, status_baru):
        catatan = ""
        if self.inp_catatan:
            catatan = (self.inp_catatan.toPlainText() if hasattr(self.inp_catatan, "toPlainText") else self.inp_catatan.text()).strip()

        # Wajib isi alasan jika pengajuan ditolak
        if status_baru == "Ditolak" and not catatan:
            QMessageBox.warning(
                self,
                "Alasan Penolakan Wajib Diisi",
                "Harap isi keterangan / alasan penolakan terlebih dahulu sebelum menolak pengajuan!"
            )
            if self.inp_catatan:
                self.inp_catatan.setFocus()
            return

        # Jika disetujui dan catatan kosong, beri keterangan default
        if status_baru == "Disetujui" and not catatan:
            catatan = "Disetujui oleh pihak BMN."

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute("SHOW COLUMNS FROM pengajuan_peminjaman")
            kolom_db = {c[0] for c in cursor.fetchall()}

            set_parts = ["status_pengajuan = %s", "catatan_verifikasi = %s"]
            params = [status_baru, catatan]

            if "id_bmn" in kolom_db:
                set_parts.append("id_bmn = %s")
                params.append(self.user.get("id_pengguna"))
            if "tanggal_verifikasi" in kolom_db:
                set_parts.append("tanggal_verifikasi = NOW()")

            params.append(self.id_pengajuan)
            cursor.execute(f"UPDATE pengajuan_peminjaman SET {', '.join(set_parts)} WHERE id_pengajuan = %s", tuple(params))
            conn.commit()
            conn.close()

            QMessageBox.information(self, "Verifikasi Berhasil", f"Pengajuan berhasil diperbarui menjadi '{status_baru}'.")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Error Database", f"Gagal menyimpan hasil verifikasi:\n{e}")