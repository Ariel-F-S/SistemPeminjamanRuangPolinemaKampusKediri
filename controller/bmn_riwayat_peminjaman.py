import os
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QMessageBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QComboBox, QSpinBox, QPushButton, QLabel, QFileDialog, QAction
)
from PyQt5.QtGui import QTextDocument, QDesktopServices, QPainter, QFont, QColor, QPen
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtCore import Qt, QUrl, QDate, QRect
import ui.riwayat_peminjaman_BMN as _ui_form
from model.connectiondb import get_db_connection

_ui_name = [n for n in dir(_ui_form) if n.startswith("Ui_")][0]
_UiClass = getattr(_ui_form, _ui_name)
_BaseClass = QMainWindow if _ui_name == "Ui_MainWindow" else QWidget

_COMBO_STYLE = """
QComboBox {
    background-color: #FFFFFF;
    color: #1E293B;
    border: 1px solid #66A3BF;
    border-radius: 4px;
    padding: 2px 22px 2px 6px;
}
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 20px;
    border-left: 1px solid #66A3BF;
}
QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #1E293B;
    selection-background-color: #3368A0;
    selection-color: #FFFFFF;
}
"""


class BmnRiwayatPeminjamanController(_BaseClass):
    def __init__(self, user_data):
        super().__init__()
        self.ui = _UiClass()
        self.ui.setupUi(self)
        self.user = user_data
        self.data_terakhir = []
        self.pakai_filter = False

        nama_bmn = self.user.get("nama", "Petugas BMN")
        for nama_lbl in ("lblBmn", "lblUser", "label_user", "label_bmn"):
            lbl = getattr(self.ui, nama_lbl, None)
            if isinstance(lbl, QLabel):
                lbl.setText(f"BMN: {nama_bmn}")
                break

        self.cmb_bulan = getattr(self.ui, "comboBox", None)
        self.cmb_ruang = getattr(self.ui, "comboBox_2", None)

        if isinstance(self.cmb_bulan, QComboBox):
            self.cmb_bulan.setStyleSheet("")
            self.cmb_bulan.blockSignals(True)
            self.cmb_bulan.clear()
            daftar_bulan = [
                ("Semua", None),
                ("Januari", 1), ("Februari", 2), ("Maret", 3), ("April", 4),
                ("Mei", 5), ("Juni", 6), ("Juli", 7), ("Agustus", 8),
                ("September", 9), ("Oktober", 10), ("November", 11), ("Desember", 12)
            ]
            for teks, angka in daftar_bulan:
                self.cmb_bulan.addItem(teks, angka)
            self.cmb_bulan.blockSignals(False)

        if isinstance(self.cmb_ruang, QComboBox):
            self.cmb_ruang.setStyleSheet("")
            self._load_filter_ruang()

        daftar_spin = self.findChildren(QSpinBox)
        self.spin_tahun = daftar_spin[0] if daftar_spin else None
        if self.spin_tahun:
            self.spin_tahun.setValue(QDate.currentDate().year())

        daftar_tbl = self.findChildren(QTableWidget)
        self.tabel = daftar_tbl[0] if daftar_tbl else None
        if self.tabel:
            self.tabel.setColumnCount(7)
            self.tabel.setHorizontalHeaderLabels([
                "ID", "Organisasi", "Nama Kegiatan", "Ruang", "Waktu Pinjam", "Status", "Catatan BMN"
            ])
            header = self.tabel.horizontalHeader()
            header.setSectionResizeMode(QHeaderView.Interactive)
            header.setStretchLastSection(True)

            self.tabel.setColumnWidth(0, 38)
            self.tabel.setColumnWidth(1, 115)
            self.tabel.setColumnWidth(2, 145)
            self.tabel.setColumnWidth(3, 130)
            self.tabel.setColumnWidth(4, 110)
            self.tabel.setColumnWidth(5, 78)
            self.tabel.setColumnWidth(6, 135)

            self.tabel.verticalHeader().setVisible(False)
            self.tabel.setWordWrap(True)
            self.tabel.setSelectionBehavior(QAbstractItemView.SelectRows)
            self.tabel.setSelectionMode(QAbstractItemView.SingleSelection)
            self.tabel.setEditTriggers(QAbstractItemView.NoEditTriggers)
            self.tabel.doubleClicked.connect(self.buka_detail)

        for btn in self.findChildren(QPushButton):
            teks = btn.text().lower()
            if "dashboard" in teks:
                btn.clicked.connect(self.buka_dashboard)
            elif "kelola ruang" in teks:
                btn.clicked.connect(self.buka_kelola_ruang)
            elif "verifikasi" in teks or "ajuan" in teks or "pengajuan" in teks:
                btn.clicked.connect(self.buka_kelola_pengajuan)
            elif "riwayat pinjam" in teks:
                btn.clicked.connect(self.reset_dan_muat_semua)
            elif "profil" in teks:
                btn.clicked.connect(self.buka_profil)
            elif "logout" in teks:
                btn.clicked.connect(self.logout)
            elif "tampilkan" in teks or "cari" in teks or "filter" in teks:
                btn.clicked.connect(self.terapkan_filter)
            elif "cetak" in teks or "pdf" in teks:
                btn.clicked.connect(self.cetak_laporan_pdf)

        self._setup_menubar()
        self.load_data()

    def _setup_menubar(self):
        for act in self.findChildren(QAction):
            teks = act.text().lower().replace("&", "").strip()
            if "dashboard" in teks:
                act.triggered.connect(self.buka_dashboard)
            elif "kelola ruang" in teks:
                act.triggered.connect(self.buka_kelola_ruang)
            elif "verifikasi" in teks or "ajuan" in teks or "pengajuan" in teks:
                act.triggered.connect(self.buka_kelola_pengajuan)
            elif "riwayat" in teks:
                act.triggered.connect(self.reset_dan_muat_semua)
            elif "profil" in teks:
                act.triggered.connect(self.buka_profil)
            elif "logout" in teks or "keluar" in teks:
                act.triggered.connect(self.logout)

    def _load_filter_ruang(self):
        self.cmb_ruang.blockSignals(True)
        self.cmb_ruang.clear()
        self.cmb_ruang.addItem("Semua Ruang", None)
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id_ruang, kode_ruang, nama_ruang FROM ruang ORDER BY kode_ruang ASC")
        for r in cursor.fetchall() or []:
            self.cmb_ruang.addItem(f"{r[1]} - {r[2]}", r[0])
        conn.close()
        self.cmb_ruang.blockSignals(False)

    def terapkan_filter(self):
        self.pakai_filter = True
        self.load_data()

    def reset_dan_muat_semua(self):
        self.pakai_filter = False
        if isinstance(self.cmb_bulan, QComboBox):
            self.cmb_bulan.setCurrentIndex(0)
        if isinstance(self.cmb_ruang, QComboBox):
            self.cmb_ruang.setCurrentIndex(0)
        self.load_data()

    def load_data(self):
        bulan = self.cmb_bulan.currentData() if isinstance(self.cmb_bulan, QComboBox) else None
        id_ruang = self.cmb_ruang.currentData() if isinstance(self.cmb_ruang, QComboBox) else None
        tahun = self.spin_tahun.value() if (self.spin_tahun and self.pakai_filter) else None

        conn = get_db_connection()
        cursor = conn.cursor()
        sql = """
            SELECT p.id_pengajuan, COALESCE(u.nama_organisasi, u.nama), p.nama_kegiatan,
                   r.kode_ruang, r.nama_ruang, p.tanggal_mulai, p.tanggal_selesai,
                   p.status_pengajuan, COALESCE(p.catatan_verifikasi, '-')
            FROM pengajuan_peminjaman p
            JOIN ruang r ON p.id_ruang = r.id_ruang
            JOIN pengguna u ON p.id_oki = u.id_pengguna
            WHERE 1=1
        """
        params = []
        if bulan:
            sql += " AND MONTH(p.tanggal_mulai) = %s"
            params.append(bulan)
        if tahun:
            sql += " AND YEAR(p.tanggal_mulai) = %s"
            params.append(tahun)
        if id_ruang:
            sql += " AND p.id_ruang = %s"
            params.append(id_ruang)

        sql += " ORDER BY p.id_pengajuan ASC"

        cursor.execute(sql, tuple(params))
        rows = cursor.fetchall() or []
        conn.close()
        self.data_terakhir = rows

        if not self.tabel:
            return
        self.tabel.setRowCount(len(rows))
        for idx, row in enumerate(rows):
            waktu = f"{row[5].strftime('%d-%m-%Y')}\n{row[5].strftime('%H:%M')} - {row[6].strftime('%H:%M')}"
            items = [
                str(row[0]), row[1], row[2],
                f"{row[3]} - {row[4]}", waktu, row[7], row[8]
            ]
            for col, val in enumerate(items):
                item = QTableWidgetItem(val)
                item.setData(Qt.UserRole, row[0])
                if col in (0, 4, 5):
                    item.setTextAlignment(Qt.AlignCenter)
                self.tabel.setItem(idx, col, item)

        self.tabel.resizeRowsToContents()
        for r in range(self.tabel.rowCount()):
            if self.tabel.rowHeight(r) < 48:
                self.tabel.setRowHeight(r, 48)

    def buka_detail(self):
        if not self.tabel or self.tabel.currentRow() < 0:
            return
        id_pengajuan = self.tabel.item(self.tabel.currentRow(), 0).data(Qt.UserRole)
        from controller.dialog_detail_pengajuan import DialogDetailPengajuanController
        dialog = DialogDetailPengajuanController(id_pengajuan, parent=self)
        dialog.exec_()

    def cetak_laporan_pdf(self):
        if not self.data_terakhir:
            QMessageBox.warning(self, "Data Kosong", "Tidak ada data riwayat peminjaman untuk dicetak.")
            return

        save_path, _ = QFileDialog.getSaveFileName(
            self, "Simpan Laporan Riwayat BMN", "Laporan_Peminjaman_Ruang_BMN.pdf", "PDF Files (*.pdf)"
        )
        if not save_path:
            return

        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(save_path)
        printer.setOrientation(QPrinter.Landscape)

        painter = QPainter()
        if not painter.begin(printer):
            QMessageBox.critical(self, "Error", "Gagal membuat file PDF.")
            return

        page_rect = printer.pageRect()
        margin = int(page_rect.width() * 0.04)
        usable_w = page_rect.width() - (2 * margin)
        y = margin

        # Judul Laporan
        painter.setPen(QColor("#3368A0"))
        painter.setFont(QFont("Arial", 14, QFont.Bold))
        painter.drawText(QRect(margin, y, usable_w, 350), Qt.AlignCenter, "POLITEKNIK NEGERI MALANG - PSDKU KEDIRI")
        y += 320

        painter.setPen(QColor("#1E293B"))
        painter.setFont(QFont("Arial", 11, QFont.Bold))
        painter.drawText(QRect(margin, y, usable_w, 300), Qt.AlignCenter, "LAPORAN RIWAYAT PEMINJAMAN RUANG (BMN)")
        y += 350

        painter.setPen(QPen(QColor("#3368A0"), 25))
        painter.drawLine(margin, y, margin + usable_w, y)
        y += 200

        # Proporsi lebar 7 kolom (total = 1.0)
        rasio = [0.05, 0.16, 0.21, 0.18, 0.17, 0.10, 0.13]
        col_widths = [int(usable_w * r) for r in rasio]
        headers = ["No", "Organisasi", "Kegiatan", "Ruang", "Waktu", "Status", "Catatan BMN"]

        def gambar_header(pos_y):
            row_h = 420
            x = margin
            painter.setFont(QFont("Arial", 9, QFont.Bold))
            for i, h_text in enumerate(headers):
                rect = QRect(x, pos_y, col_widths[i], row_h)
                painter.fillRect(rect, QColor("#3368A0"))
                painter.setPen(QPen(QColor("#94A3B8"), 10))
                painter.drawRect(rect)
                painter.setPen(QColor("#FFFFFF"))
                painter.drawText(rect, Qt.AlignCenter | Qt.TextWordWrap, h_text)
                x += col_widths[i]
            return pos_y + row_h

        y = gambar_header(y)
        painter.setFont(QFont("Arial", 8))

        for idx, r in enumerate(self.data_terakhir, start=1):
            waktu = f"{r[5].strftime('%d-%m-%Y %H:%M')}\ns/d {r[6].strftime('%H:%M')}"
            isi_kolom = [
                str(idx),
                str(r[1] or "-"),
                str(r[2] or "-"),
                f"{r[3]} - {r[4]}",
                waktu,
                str(r[7] or "-"),
                str(r[8] or "-")
            ]

            row_h = 520
            if y + row_h > page_rect.height() - margin:
                printer.newPage()
                y = gambar_header(margin)
                painter.setFont(QFont("Arial", 8))

            x = margin
            bg_color = QColor("#F4F7FA") if idx % 2 == 0 else QColor("#FFFFFF")
            for i, val in enumerate(isi_kolom):
                rect = QRect(x, y, col_widths[i], row_h)
                painter.fillRect(rect, bg_color)
                painter.setPen(QPen(QColor("#CBD5E1"), 10))
                painter.drawRect(rect)

                painter.setPen(QColor("#1E293B"))
                text_rect = rect.adjusted(60, 30, -60, -30)
                align = (Qt.AlignCenter if i in (0, 4, 5) else (Qt.AlignLeft | Qt.AlignVCenter)) | Qt.TextWordWrap
                painter.drawText(text_rect, align, val)
                x += col_widths[i]

            y += row_h

        painter.end()

        QMessageBox.information(self, "Berhasil", f"Laporan berhasil dicetak ke:\n{save_path}")
        QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.abspath(save_path)))

    def buka_dashboard(self):
        from controller.dashboard_bmn import DashboardBMNController
        self.win = DashboardBMNController(self.user)
        self.win.show()
        self.close()

    def buka_kelola_ruang(self):
        from controller.bmn_kelola_ruang import BmnKelolaRuangController
        self.win = BmnKelolaRuangController(self.user)
        self.win.show()
        self.close()

    def buka_kelola_pengajuan(self):
        from controller.bmn_kelola_pengajuan import BmnKelolaPengajuanController
        self.win = BmnKelolaPengajuanController(self.user)
        self.win.show()
        self.close()

    def buka_profil(self):
        from controller.bmn_lihat_profil import BmnLihatProfilController
        self.win = BmnLihatProfilController(self.user)
        self.win.show()
        self.close()

    def logout(self):
        reply = QMessageBox.question(
            self, "Konfirmasi Logout", "Apakah Anda yakin ingin keluar dari sistem?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            from controller.login import LoginController
            self.win = LoginController()
            self.win.show()
            self.close()


RiwayatPeminjamanBMNController = BmnRiwayatPeminjamanController