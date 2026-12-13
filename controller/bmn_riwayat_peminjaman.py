import os
import html
import tempfile
import traceback
from datetime import datetime

from PyQt5.QtWidgets import (
    QMainWindow, QMessageBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QComboBox, QSpinBox,
    QPushButton, QLabel, QFileDialog, QAction, QMenu
)
from PyQt5.QtGui import (
    QTextDocument, QDesktopServices, QPixmap, QPainter,
    QPolygon, QColor
)
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtCore import Qt, QUrl, QTimer, QSize, QSizeF, QPoint

import ui.riwayat_peminjaman_BMN as _ui_form
from model.connectiondb import get_db_connection


NAMA_BULAN = (
    "Semua Bulan", "Januari", "Februari", "Maret", "April",
    "Mei", "Juni", "Juli", "Agustus", "September",
    "Oktober", "November", "Desember"
)

TABLE_STYLE = """
QTableWidget {
    background-color: #FFFFFF;
    alternate-background-color: #F4F7F6;
    color: #1E293B;
    border: 2px solid #C8DFDB;
    border-radius: 8px;
    gridline-color: #DCE5E3;
    selection-background-color: #DCEAF5;
    selection-color: #1E293B;
    font-size: 9pt;
}
QTableWidget::item {
    color: #1E293B;
    padding: 3px 6px;
    border-bottom: 1px solid #E5ECEA;
    border-right: 1px solid #E5ECEA;
}
QTableWidget::item:alternate {
    background-color: #F4F7F6;
    color: #1E293B;
}
QTableWidget::item:selected {
    background-color: #DCEAF5;
    color: #1E293B;
}
QHeaderView::section {
    background-color: #36ADA3;
    color: #FFFFFF;
    font-weight: bold;
    font-size: 9pt;
    padding: 5px;
    border: none;
    border-right: 1px solid #24877B;
}
"""

SPIN_STYLE = """
QSpinBox {
    color: #FFFFFF;
    background-color: #263B78;
    border: 1px solid #4964A8;
    border-radius: 4px;
    min-height: 26px;
    padding: 2px 6px;
}
QSpinBox::up-button, QSpinBox::down-button {
    width: 18px;
}
"""


def _buat_ikon_panah():
    temp_dir = tempfile.gettempdir()
    path_down = os.path.join(temp_dir, "bmn_arrow_down.png")
    path_up = os.path.join(temp_dir, "bmn_arrow_up.png")

    # Gambar segitiga panah ke bawah (v)
    pix_down = QPixmap(12, 12)
    pix_down.fill(Qt.transparent)
    p = QPainter(pix_down)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor("#FFFFFF"))
    p.setPen(Qt.NoPen)
    p.drawPolygon(QPolygon([
        QPoint(2, 4),
        QPoint(10, 4),
        QPoint(6, 9)
    ]))
    p.end()
    pix_down.save(path_down, "PNG")

    # Gambar segitiga panah ke atas (^)
    pix_up = QPixmap(12, 12)
    pix_up.fill(Qt.transparent)
    p = QPainter(pix_up)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor("#FFFFFF"))
    p.setPen(Qt.NoPen)
    p.drawPolygon(QPolygon([
        QPoint(6, 3),
        QPoint(10, 8),
        QPoint(2, 8)
    ]))
    p.end()
    pix_up.save(path_up, "PNG")

    return path_down.replace("\\", "/"), path_up.replace("\\", "/")


def _get_combo_style():
    arrow_down, arrow_up = _buat_ikon_panah()
    return f"""
    QComboBox {{
        color: #FFFFFF;
        background-color: #263B78;
        border: 1px solid #4964A8;
        border-radius: 4px;
        min-height: 26px;
        padding: 2px 24px 2px 8px;
    }}
    QComboBox::drop-down {{
        subcontrol-origin: padding;
        subcontrol-position: top right;
        width: 22px;
        border-left: 1px solid #4964A8;
        border-top-right-radius: 4px;
        border-bottom-right-radius: 4px;
    }}
    QComboBox::down-arrow {{
        image: url("{arrow_down}");
        width: 10px;
        height: 10px;
    }}
    QComboBox::down-arrow:on {{
        image: url("{arrow_up}");
    }}
    QComboBox QAbstractItemView {{
        background-color: #1B2A59;
        color: #FFFFFF;
        selection-background-color: #36ADA3;
        selection-color: #FFFFFF;
        border: 1px solid #4964A8;
        outline: none;
    }}
    """


class BmnRiwayatPeminjamanController(QMainWindow):

    def __init__(self, user=None):
        super().__init__()

        self.ui = _ui_form.Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user or {}
        self.win = None
        self.login_win = None
        self._data_terakhir = []
        self._sedang_mengatur = False

        self.setWindowTitle("Riwayat Peminjaman - BMN")
        self.setMinimumSize(900, 600)

        self.tabel = self.ui.tableWidget
        self.cmb_bulan = self.ui.comboBox
        self.cmb_ruang = self.ui.comboBox_2
        self.spin_tahun = self.ui.spinBox

        self.btn_dashboard = self.ui.pushButton
        self.btn_kelola_ruang = self.ui.pushButton_2
        self.btn_verifikasi = self.ui.pushButton_3
        self.btn_riwayat = self.ui.pushButton_4
        self.btn_logout = self.ui.pushButton_5
        self.btn_tampilkan = self.ui.pushButton_6
        self.btn_cetak = self.ui.pushButton_7

        self.lbl_judul = self.ui.label
        self.lbl_filter = self.ui.label_2
        self.lbl_bulan = self.ui.label_3
        self.lbl_tahun = self.ui.label_4
        self.lbl_ruang = self.ui.label_5

        self.setup_filters()
        self.setup_table()
        self.setup_layout()
        self.connect_signals()
        self.load_data()

    def setup_filters(self):

        combo_style = _get_combo_style()

        self.cmb_bulan.blockSignals(True)
        self.cmb_bulan.clear()

        for idx, nama in enumerate(NAMA_BULAN):
            self.cmb_bulan.addItem(
                nama,
                idx if idx > 0 else None
            )

        self.cmb_bulan.setCurrentIndex(0)
        self.cmb_bulan.setMaxVisibleItems(12)
        self.cmb_bulan.setStyleSheet(combo_style)
        self.cmb_bulan.setEnabled(True)
        self.cmb_bulan.setFocusPolicy(Qt.StrongFocus)
        self.cmb_bulan.blockSignals(False)

        self.spin_tahun.blockSignals(True)
        self.spin_tahun.setRange(2020, 2100)
        self.spin_tahun.setValue(datetime.now().year)
        self.spin_tahun.setStyleSheet(SPIN_STYLE)
        self.spin_tahun.setEnabled(True)
        self.spin_tahun.blockSignals(False)

        self.cmb_ruang.blockSignals(True)
        self.cmb_ruang.clear()
        self.cmb_ruang.addItem("Semua Ruang", None)
        self.cmb_ruang.setMaxVisibleItems(15)
        self.cmb_ruang.setStyleSheet(combo_style)
        self.cmb_ruang.setEnabled(True)
        self.cmb_ruang.setFocusPolicy(Qt.StrongFocus)

        conn = None
        cursor = None

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT id_ruang, kode_ruang, nama_ruang
                FROM ruang
                ORDER BY kode_ruang ASC
            """)

            rows = cursor.fetchall() or []

            for id_ruang, kode, nama in rows:
                self.cmb_ruang.addItem(
                    f"{kode} - {nama}",
                    id_ruang
                )

        except Exception:
            traceback.print_exc()

        finally:
            if cursor:
                cursor.close()

            if conn:
                conn.close()

        self.cmb_ruang.blockSignals(False)

    def setup_table(self):

        self.tabel.setColumnCount(7)

        self.tabel.setHorizontalHeaderLabels([
            "ID",
            "Organisasi",
            "Kegiatan",
            "Ruang",
            "Waktu Pinjam",
            "Status",
            "Verifikator"
        ])

        self.tabel.verticalHeader().setVisible(False)
        self.tabel.verticalHeader().setDefaultSectionSize(30)

        header = self.tabel.horizontalHeader()
        header.setFixedHeight(34)
        header.setDefaultAlignment(Qt.AlignCenter)
        header.setStretchLastSection(False)

        for col in range(7):
            header.setSectionResizeMode(
                col,
                QHeaderView.Fixed
            )

        self.tabel.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )

        self.tabel.setSelectionMode(
            QAbstractItemView.SingleSelection
        )

        self.tabel.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

        self.tabel.setAlternatingRowColors(True)
        self.tabel.setWordWrap(True)
        self.tabel.setShowGrid(True)
        self.tabel.setSortingEnabled(False)
        self.tabel.setStyleSheet(TABLE_STYLE)

        self.tabel.doubleClicked.connect(
            self.buka_detail_pengajuan
        )

    def setup_layout(self):

        self.central = self.ui.centralwidget

        self.sidebar = [
            self.btn_dashboard,
            self.btn_kelola_ruang,
            self.btn_verifikasi,
            self.btn_riwayat,
            self.btn_logout
        ]

        self._atur_layout()

    def _atur_layout(self):

        if self._sedang_mengatur:
            return

        self._sedang_mengatur = True

        try:
            cw = self.central.width()
            ch = self.central.height()

            if cw <= 0 or ch <= 0:
                return

            lebar_sidebar = 172
            x_sidebar = 17
            y_sidebar = 68
            tinggi_sidebar = 36
            jarak_sidebar = 48

            for i, btn in enumerate(self.sidebar):
                btn.setGeometry(
                    x_sidebar,
                    y_sidebar + i * jarak_sidebar,
                    lebar_sidebar,
                    tinggi_sidebar
                )
                btn.show()
                btn.raise_()

            x_konten = x_sidebar + lebar_sidebar + 20
            kanan = cw - 22
            lebar_konten = kanan - x_konten

            self.lbl_judul.setGeometry(
                17, 25, 600, 22
            )

            self.lbl_filter.setGeometry(
                x_konten, 65, 350, 22
            )

            y_filter = 106
            tinggi_filter = 30

            self.lbl_bulan.setGeometry(
                x_konten, y_filter, 48, tinggi_filter
            )

            self.cmb_bulan.setGeometry(
                x_konten + 48, y_filter, 138, tinggi_filter
            )

            self.lbl_tahun.setGeometry(
                x_konten + 196, y_filter, 48, tinggi_filter
            )

            self.spin_tahun.setGeometry(
                x_konten + 244, y_filter, 80, tinggi_filter
            )

            self.lbl_ruang.setGeometry(
                x_konten + 334, y_filter, 48, tinggi_filter
            )

            x_ruang = x_konten + 382
            lebar_tombol = 95
            lebar_ruang = max(
                130,
                kanan - x_ruang - lebar_tombol - 14
            )

            self.cmb_ruang.setGeometry(
                x_ruang,
                y_filter,
                lebar_ruang,
                tinggi_filter
            )

            self.btn_tampilkan.setGeometry(
                kanan - lebar_tombol,
                y_filter,
                lebar_tombol,
                tinggi_filter
            )

            y_tabel = 145
            tinggi_tabel = max(
                220,
                ch - y_tabel - 75
            )

            self.tabel.setGeometry(
                x_konten,
                y_tabel,
                lebar_konten,
                tinggi_tabel
            )

            lebar_cetak = min(300, lebar_konten)

            self.btn_cetak.setGeometry(
                x_konten + (lebar_konten - lebar_cetak) // 2,
                y_tabel + tinggi_tabel + 12,
                lebar_cetak,
                30
            )

            self._atur_kolom()

        finally:
            self._sedang_mengatur = False

    def _atur_kolom(self):

        if not self.tabel:
            return

        lebar = self.tabel.viewport().width()

        if lebar <= 0:
            return

        proporsi = (
            0.06,
            0.16,
            0.23,
            0.16,
            0.19,
            0.09,
            0.11
        )

        widths = [
            int(lebar * p)
            for p in proporsi
        ]

        widths[-1] = lebar - sum(widths[:-1])

        for col, width in enumerate(widths):
            self.tabel.setColumnWidth(
                col,
                max(1, width)
            )

    def resizeEvent(self, event):

        super().resizeEvent(event)

        QTimer.singleShot(
            0,
            self._atur_layout
        )

    def connect_signals(self):

        self.btn_dashboard.clicked.connect(
            self.menu_dashboard
        )

        self.btn_kelola_ruang.clicked.connect(
            self.menu_kelola_ruang
        )

        self.btn_verifikasi.clicked.connect(
            self.menu_verifikasi
        )

        self.btn_riwayat.clicked.connect(
            self.refresh_halaman
        )

        self.btn_logout.clicked.connect(
            self.menu_logout
        )

        self.btn_tampilkan.clicked.connect(
            self.load_data
        )

        self.btn_cetak.clicked.connect(
            self.cetak_riwayat_pdf
        )

        self.ui.actionLihat_Profil.triggered.connect(
            self.buka_profil
        )

    def refresh_halaman(self):

        bulan_sekarang = self.cmb_bulan.currentData()
        tahun_sekarang = self.spin_tahun.value()
        ruang_sekarang = self.cmb_ruang.currentData()

        self.setup_filters()

        index_bulan = self.cmb_bulan.findData(
            bulan_sekarang
        )

        if index_bulan >= 0:
            self.cmb_bulan.setCurrentIndex(index_bulan)

        self.spin_tahun.setValue(tahun_sekarang)

        index_ruang = self.cmb_ruang.findData(
            ruang_sekarang
        )

        if index_ruang >= 0:
            self.cmb_ruang.setCurrentIndex(index_ruang)

        self.load_data()

    def load_data(self):

        if not self.tabel:
            return

        bulan = self.cmb_bulan.currentData()
        tahun = self.spin_tahun.value()
        id_ruang = self.cmb_ruang.currentData()

        conn = None
        cursor = None

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            sql = """
                SELECT
                    p.id_pengajuan,
                    COALESCE(u.nama_organisasi, u.nama),
                    p.nama_kegiatan,
                    r.kode_ruang,
                    r.nama_ruang,
                    p.tanggal_mulai,
                    p.tanggal_selesai,
                    p.status_pengajuan,
                    COALESCE(b.nama, '-')
                FROM pengajuan_peminjaman p
                JOIN ruang r
                    ON p.id_ruang = r.id_ruang
                JOIN pengguna u
                    ON p.id_oki = u.id_pengguna
                LEFT JOIN pengguna b
                    ON p.id_bmn = b.id_pengguna
                WHERE p.status_pengajuan IN (
                    'Disetujui',
                    'Ditolak',
                    'Selesai'
                )
            """

            params = []

            if bulan is not None:
                sql += """
                    AND MONTH(p.tanggal_mulai) = %s
                """
                params.append(bulan)

            if tahun:
                sql += """
                    AND YEAR(p.tanggal_mulai) = %s
                """
                params.append(tahun)

            if id_ruang is not None:
                sql += """
                    AND p.id_ruang = %s
                """
                params.append(id_ruang)

            sql += """
                ORDER BY p.id_pengajuan ASC
            """

            cursor.execute(sql, tuple(params))

            rows = cursor.fetchall() or []

            self._data_terakhir = rows

            self.tabel.setUpdatesEnabled(False)
            self.tabel.setRowCount(len(rows))

            for r_idx, row in enumerate(rows):

                tgl_mulai = (
                    row[5].strftime("%d-%m-%Y %H:%M")
                    if hasattr(row[5], "strftime")
                    else str(row[5] or "-")
                )

                tgl_selesai = (
                    row[6].strftime("%H:%M")
                    if hasattr(row[6], "strftime")
                    else str(row[6] or "-")
                )

                values = [
                    str(row[0]),
                    str(row[1] or "-"),
                    str(row[2] or "-"),
                    f"{row[3] or '-'} - {row[4] or '-'}",
                    f"{tgl_mulai} s/d {tgl_selesai}",
                    str(row[7] or "-"),
                    str(row[8] or "-")
                ]

                for col, value in enumerate(values):

                    item = QTableWidgetItem(value)
                    item.setData(Qt.UserRole, row[0])

                    if col in (0, 4, 5, 6):
                        item.setTextAlignment(
                            Qt.AlignCenter
                        )
                    else:
                        item.setTextAlignment(
                            Qt.AlignVCenter | Qt.AlignLeft
                        )

                    self.tabel.setItem(
                        r_idx,
                        col,
                        item
                    )

                self.tabel.setRowHeight(
                    r_idx,
                    30
                )

            self.tabel.setUpdatesEnabled(True)
            self.tabel.viewport().update()

            self._atur_kolom()

        except Exception as e:

            self.tabel.setUpdatesEnabled(True)

            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error Database",
                f"Gagal memuat riwayat peminjaman:\n{e}"
            )

        finally:

            if cursor:
                cursor.close()

            if conn:
                conn.close()

    def buka_detail_pengajuan(self):

        if self.tabel.currentRow() < 0:
            return

        item = self.tabel.item(
            self.tabel.currentRow(),
            0
        )

        if item:
            try:
                from controller.dialog_detail_pengajuan import (
                    DialogDetailPengajuanController
                )

                DialogDetailPengajuanController(
                    item.data(Qt.UserRole),
                    parent=self
                ).exec_()

            except Exception as e:
                traceback.print_exc()

                QMessageBox.critical(
                    self,
                    "Error",
                    f"Gagal membuka detail pengajuan:\n{e}"
                )

    def _buat_printer_pdf(self, save_path):

        printer = QPrinter(QPrinter.ScreenResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setPageSize(QPrinter.A4)
        printer.setOrientation(QPrinter.Landscape)
        printer.setPageMargins(
            12, 12, 12, 12,
            QPrinter.Millimeter
        )
        printer.setOutputFileName(save_path)

        return printer

    def _tulis_pdf(self, doc, save_path):

        printer = self._buat_printer_pdf(save_path)

        doc.setPageSize(
            QSizeF(printer.pageRect().size())
        )

        doc.print_(printer)

        return (
            os.path.exists(save_path)
            and os.path.getsize(save_path) > 0
        )

    def cetak_riwayat_pdf(self):

        if not self._data_terakhir:

            QMessageBox.warning(
                self,
                "Data Kosong",
                "Tidak ada data riwayat peminjaman untuk dicetak."
            )

            return

        downloads_dir = os.path.join(
            os.path.expanduser("~"),
            "Downloads"
        )

        if not os.path.isdir(downloads_dir):
            downloads_dir = os.getcwd()

        bulan_str = self.cmb_bulan.currentText()
        tahun_str = str(self.spin_tahun.value())

        default_nama = os.path.join(
            downloads_dir,
            f"Riwayat_Peminjaman_BMN_{bulan_str}_{tahun_str}.pdf".replace(
                " ", "_"
            )
        )

        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Simpan Laporan Riwayat PDF",
            default_nama,
            "PDF Files (*.pdf)"
        )

        if not save_path:
            return

        if not save_path.lower().endswith(".pdf"):
            save_path += ".pdf"

        baris_html = ""

        for row in self._data_terakhir:

            tgl_mulai = (
                row[5].strftime("%d-%m-%Y %H:%M")
                if hasattr(row[5], "strftime")
                else str(row[5] or "-")
            )

            tgl_selesai = (
                row[6].strftime("%H:%M")
                if hasattr(row[6], "strftime")
                else str(row[6] or "-")
            )

            values = [
                str(row[0]),
                str(row[1] or "-"),
                str(row[2] or "-"),
                f"{row[3] or '-'} - {row[4] or '-'}",
                f"{tgl_mulai} s/d {tgl_selesai}",
                str(row[7] or "-"),
                str(row[8] or "-")
            ]

            baris_html += "<tr>"

            for col, value in enumerate(values):

                aman = html.escape(value)

                if col in (0, 4, 5, 6):
                    baris_html += (
                        f"<td align='center'>{aman}</td>"
                    )
                else:
                    baris_html += f"<td>{aman}</td>"

            baris_html += "</tr>"

        nama_ruang = html.escape(
            self.cmb_ruang.currentText()
        )

        bulan_aman = html.escape(bulan_str)

        html_pdf = f"""
        <html>
        <body style="
            font-family: Arial;
            font-size: 9pt;
            color: #1E293B;
        ">
            <div style="
                text-align: center;
                border-bottom: 2px solid #36ADA3;
                padding-bottom: 8px;
                margin-bottom: 14px;
            ">
                <div style="
                    font-size: 14pt;
                    font-weight: bold;
                    color: #121358;
                ">
                    POLITEKNIK NEGERI MALANG - PSDKU KEDIRI
                </div>

                <div style="
                    font-size: 11pt;
                    font-weight: bold;
                    color: #36ADA3;
                ">
                    LAPORAN RIWAYAT PEMINJAMAN RUANG (BMN)
                </div>

                <div>
                    Periode: {bulan_aman} {tahun_str}
                    | Ruang: {nama_ruang}
                </div>
            </div>

            <table width="100%"
                cellpadding="5"
                cellspacing="0"
                border="1"
                style="
                    border-collapse: collapse;
                    border-color: #CBD5E1;
                ">

                <tr bgcolor="#36ADA3" style="
                    color: white;
                    font-weight: bold;
                ">
                    <th width="5%">ID</th>
                    <th width="16%">Organisasi</th>
                    <th width="23%">Kegiatan</th>
                    <th width="17%">Ruang</th>
                    <th width="19%">Waktu Pinjam</th>
                    <th width="9%">Status</th>
                    <th width="11%">Verifikator</th>
                </tr>

                {baris_html}

            </table>
        </body>
        </html>
        """

        doc = QTextDocument()
        doc.setHtml(html_pdf)

        try:

            berhasil = self._tulis_pdf(
                doc,
                save_path
            )

            if berhasil:

                QMessageBox.information(
                    self,
                    "Berhasil",
                    f"Laporan berhasil disimpan:\n{save_path}"
                )

                QDesktopServices.openUrl(
                    QUrl.fromLocalFile(save_path)
                )

            else:

                QMessageBox.critical(
                    self,
                    "Gagal",
                    "Gagal menyimpan file PDF laporan."
                )

        except Exception as e:

            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Gagal",
                f"Gagal mencetak PDF:\n{e}"
            )

    def _pindah_halaman(self, controller_cls):

        try:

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

        except Exception as e:

            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Error Navigasi",
                f"Gagal membuka halaman:\n{e}"
            )

    def menu_dashboard(self):

        from controller.dashboard_bmn import (
            DashboardBMNController
        )

        self._pindah_halaman(
            DashboardBMNController
        )

    def menu_kelola_ruang(self):

        from controller.bmn_kelola_ruang import (
            BmnKelolaRuangController
        )

        self._pindah_halaman(
            BmnKelolaRuangController
        )

    def menu_verifikasi(self):

        from controller.bmn_kelola_pengajuan import (
            BmnKelolaPengajuanController
        )

        self._pindah_halaman(
            BmnKelolaPengajuanController
        )

    def buka_profil(self):

        from controller.bmn_lihat_profil import (
            BmnLihatProfilController
        )

        self._pindah_halaman(
            BmnLihatProfilController
        )

    def menu_logout(self):

        jawaban = QMessageBox.question(
            self,
            "Konfirmasi Logout",
            "Apakah Anda yakin ingin keluar dari sistem?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if jawaban == QMessageBox.Yes:

            from controller.login import LoginController

            self.login_win = LoginController()
            self.login_win.show()

            self.close()


RiwayatPeminjamanBMNController = BmnRiwayatPeminjamanController