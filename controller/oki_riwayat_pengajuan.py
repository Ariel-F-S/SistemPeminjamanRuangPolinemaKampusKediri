import os
import traceback

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QFrame, QMessageBox, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QComboBox,
    QPushButton, QLabel, QFileDialog, QAction, QApplication
)
from PyQt5.QtGui import QTextDocument, QDesktopServices, QPainter
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtCore import Qt, QUrl, QTimer, QEvent, QPoint, QSizeF

from model.connectiondb import get_db_connection
import ui.riwayat_saya as ui_form

_ui_names = [n for n in dir(ui_form) if n.startswith("Ui_")]
_ui_name = _ui_names[0] if _ui_names else "Ui_MainWindow"
_UiClass = getattr(ui_form, _ui_name)
_BaseClass = QMainWindow if _ui_name == "Ui_MainWindow" else QWidget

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


class OkiRiwayatPengajuanController(_BaseClass):
    def __init__(self, user_data):
        super().__init__()
        self.ui = _UiClass()
        self.ui.setupUi(self)

        self.user = user_data or {}
        self.win = None
        self.login_win = None
        self._sedang_mengatur = False

        self.setWindowTitle("Riwayat Pengajuan - OKI")
        central = self.centralWidget() if isinstance(self, QMainWindow) else self
        self.setMinimumSize(
            max(800, central.width() if central else self.width()),
            max(520, central.height() if central else self.height()),
        )

        self._geo_tbl_normal = None
        self._margin_tbl = None
        self._geo_parent_tbl_awal = None

        nama_oki = self.user.get("nama_organisasi") or self.user.get("nama") or "OKI"
        lbl_oki = getattr(self.ui, "lblOki", None)
        self._geo_lbl_oki_awal = lbl_oki.geometry() if isinstance(lbl_oki, QLabel) else None
        if isinstance(lbl_oki, QLabel):
            lbl_oki.setText(f"OKI: {nama_oki}")

        if isinstance(getattr(self.ui, "garisSidebar", None), QFrame):
            self.ui.garisSidebar.hide()

        self._geo_garis_header = self.ui.garisHeader.geometry() if getattr(self.ui, "garisHeader", None) else None
        self._geo_garis_filter = self.ui.garisFilter.geometry() if getattr(self.ui, "garisFilter", None) else None
        self._geo_btn_cetak = self.ui.btnCetakBukti.geometry() if getattr(self.ui, "btnCetakBukti", None) else None

        self.cmb_status = next(iter(self.findChildren(QComboBox)), None)
        if self.cmb_status:
            self.cmb_status.clear()
            self.cmb_status.addItems(["Semua", "Menunggu", "Disetujui", "Ditolak", "Selesai"])
            self.cmb_status.currentTextChanged.connect(self.load_data)

        for btn in self.findChildren(QPushButton):
            if "cetak" in btn.text().lower():
                btn.clicked.connect(self.cetak_bukti_peminjaman)
                break

        self.tabel = next(iter(self.findChildren(QTableWidget)), None)
        if self.tabel:
            self.tabel.setStyleSheet(TABLE_STYLE)
            self.tabel.setColumnCount(6)
            self.tabel.setHorizontalHeaderLabels(["ID", "Nama Kegiatan", "Ruang", "Waktu Pinjam", "Status", "Catatan BMN"])

            header = self.tabel.horizontalHeader()
            for col in range(6):
                header.setSectionResizeMode(col, QHeaderView.Fixed)
            header.setStretchLastSection(False)

            self.tabel.verticalHeader().setVisible(False)
            self.tabel.setWordWrap(True)
            self.tabel.setAlternatingRowColors(False)
            self.tabel.setSortingEnabled(False)
            self.tabel.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            self.tabel.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            self.tabel.setSelectionBehavior(QAbstractItemView.SelectRows)
            self.tabel.setSelectionMode(QAbstractItemView.SingleSelection)
            self.tabel.setEditTriggers(QAbstractItemView.NoEditTriggers)
            self.tabel.doubleClicked.connect(self.buka_detail_pengajuan)

            self._geo_tbl_normal = self.tabel.geometry()
            parent_w = self.tabel.parentWidget()
            self._geo_parent_tbl_awal = parent_w.geometry() if parent_w else None
            if parent_w:
                self._margin_tbl = (self.tabel.x(), self.tabel.y(), 16, 16)

            self._atur_lebar_kolom_normal()

        self._widget_awal = [
            (w, w.parentWidget(), w.geometry(), not w.isHidden())
            for w in (central.findChildren(QWidget) if central else [])
        ]

        nav_map = (
            ("btnDashboard", self.buka_dashboard),
            ("btnDaftarRuang", self.buka_daftar_ruang),
            ("btnAjukanPinjam", self.buka_ajukan_pinjam),
            ("btnRiwayat", self.load_data),
            ("btnJadwal", self.buka_jadwal),
            ("btnLogout", self.logout),
        )
        for nama, slot in nav_map:
            btn = getattr(self.ui, nama, None)
            if isinstance(btn, QPushButton):
                btn.clicked.connect(slot)

        self._setup_menubar()
        self.load_data()

        for delay in (0, 80):
            QTimer.singleShot(delay, self._perbarui_layout_tabel)

    def _pulihkan_widget_normal(self):
        for child, parent_asli, geo_asli, terlihat_awal in self._widget_awal:
            if not child or child is self.tabel:
                continue
            if parent_asli and child.parentWidget() is not parent_asli:
                child.setParent(parent_asli)
            child.setGeometry(geo_asli)
            if terlihat_awal:
                child.show()

        if isinstance(getattr(self.ui, "garisSidebar", None), QFrame):
            self.ui.garisSidebar.hide()

        garis_set = {getattr(self.ui, "garisHeader", None), getattr(self.ui, "garisFilter", None)}
        for child, _, _, terlihat_awal in self._widget_awal:
            if child and child is not self.tabel and child not in garis_set:
                if terlihat_awal and not child.isHidden():
                    child.raise_()

    def _rapikan_garis(self, maximized):
        kanan_tbl = (self.tabel.x() + self.tabel.width()) if self.tabel else None
        for garis, geo_awal in ((getattr(self.ui, "garisHeader", None), self._geo_garis_header), (getattr(self.ui, "garisFilter", None), self._geo_garis_filter)):
            if not garis or not geo_awal:
                continue
            if not maximized:
                garis.setGeometry(geo_awal)
                garis.show()
            elif kanan_tbl and kanan_tbl > geo_awal.x():
                garis.setGeometry(geo_awal.x(), geo_awal.y(), max(geo_awal.width(), kanan_tbl - geo_awal.x()), geo_awal.height())
                garis.show()
            garis.raise_()

    def _rapikan_lbl_oki(self, maximized):
        lbl = getattr(self.ui, "lblOki", None)
        if not isinstance(lbl, QLabel) or not self._geo_lbl_oki_awal:
            return
        if not maximized:
            lbl.setGeometry(self._geo_lbl_oki_awal)
            lbl.show()
            return lbl.raise_()

        parent_lbl = lbl.parentWidget()
        central = self.centralWidget() if isinstance(self, QMainWindow) else self
        if parent_lbl and central:
            w_lbl = max(lbl.width(), lbl.sizeHint().width(), 150)
            h_lbl = max(self._geo_lbl_oki_awal.height(), lbl.height(), 24)
            pos = central.mapTo(parent_lbl, QPoint(max(16, central.width() - w_lbl - 24), max(8, self._geo_lbl_oki_awal.y())))
            lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            lbl.setGeometry(pos.x(), pos.y(), w_lbl, h_lbl)
            lbl.show()
            lbl.raise_()

    def _rapikan_tombol_cetak(self, maximized, kiri_tbl, lebar_tbl, bawah_tbl):
        btn = getattr(self.ui, "btnCetakBukti", None)
        geo_awal = self._geo_btn_cetak
        if not isinstance(btn, QPushButton) or not geo_awal:
            return
        if not maximized:
            btn.setGeometry(geo_awal)
        else:
            btn.setGeometry(kiri_tbl, bawah_tbl + 10, min(geo_awal.width(), lebar_tbl), geo_awal.height())
        btn.show()
        btn.raise_()

    def _atur_lebar_kolom_normal(self):
        if not self.tabel:
            return
        header = self.tabel.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Fixed)
        header.setStretchLastSection(False)
        for col, w in enumerate((65, 230, 200, 190, 115, 220)):
            self.tabel.setColumnWidth(col, w)

    def _atur_lebar_kolom_maximize(self):
        if not self.tabel or not self.isMaximized():
            return
        header = self.tabel.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Fixed)
        header.setStretchLastSection(False)
        self.tabel.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        w_area = self.tabel.viewport().width() or max(0, self.tabel.width() - 2)
        if w_area <= 0:
            return

        proporsi = (0.07, 0.23, 0.19, 0.20, 0.11, 0.20)
        minimum = (65, 190, 160, 175, 105, 180)
        lebar = [max(int(w_area * proporsi[i]), minimum[i]) for i in range(6)]
        total = sum(lebar)

        if total > viewport_width if (viewport_width := w_area) else False:
            kelebihan = total - w_area
            for col in (1, 5, 2, 3, 4, 0):
                potong = min(max(0, lebar[col] - minimum[col]), kelebihan)
                lebar[col] -= potong
                kelebihan -= potong
                if kelebihan <= 0:
                    break
            while kelebihan > 0:
                col_max = max(range(len(lebar)), key=lambda c: lebar[c])
                if lebar[col_max] <= 40:
                    break
                potong = min(kelebihan, lebar[col_max] - 40)
                lebar[col_max] -= potong
                kelebihan -= potong
        else:
            lebar[1] += w_area - total

        for col, w in enumerate(lebar):
            self.tabel.setColumnWidth(col, max(1, w))

    def _perbarui_layout_tabel(self):
        if not self.tabel or self._sedang_mengatur:
            return
        self._sedang_mengatur = True
        try:
            parent_w = self.tabel.parentWidget()
            central = self.centralWidget() if isinstance(self, QMainWindow) else None

            if self.isMaximized():
                QApplication.processEvents()
                if parent_w and parent_w.layout() is None and central and parent_w is not central and self._geo_parent_tbl_awal:
                    cw, ch = central.width(), central.height()
                    px, py = self._geo_parent_tbl_awal.x(), self._geo_parent_tbl_awal.y()
                    if cw > px and ch > py:
                        parent_w.setGeometry(px, py, max(450, cw - px), max(300, ch - py))

                self._rapikan_lbl_oki(True)
                if isinstance(getattr(self.ui, "garisSidebar", None), QFrame):
                    self.ui.garisSidebar.hide()

                if parent_w and parent_w.layout() is None and self._margin_tbl:
                    kiri, atas, kanan, bawah = self._margin_tbl
                    tinggi_cetak = (self._geo_btn_cetak.height() + 18) if self._geo_btn_cetak else 0
                    area = parent_w.contentsRect()
                    lebar = max(300, area.width() - kiri - kanan)
                    tinggi = max(200, area.height() - atas - max(bawah, tinggi_cetak))

                    self.tabel.setGeometry(kiri, atas, lebar, tinggi)
                    self.tabel.show()
                    self.tabel.raise_()
                    self._rapikan_tombol_cetak(True, kiri, lebar, atas + tinggi)

                self._rapikan_garis(True)
                self.tabel.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
                self._atur_lebar_kolom_maximize()
                QTimer.singleShot(0, self._atur_lebar_kolom_maximize)
            else:
                self._pulihkan_widget_normal()
                if parent_w and parent_w.layout() is None and self._geo_tbl_normal:
                    self.tabel.setGeometry(self._geo_tbl_normal)
                    self.tabel.show()
                    self.tabel.raise_()

                geo = self._geo_tbl_normal
                self._rapikan_tombol_cetak(False, geo.x() if geo else 0, geo.width() if geo else 0, geo.bottom() if geo else 0)
                self._rapikan_garis(False)
                self.tabel.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
                self._atur_lebar_kolom_normal()
        finally:
            self._sedang_mengatur = False

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self._sedang_mengatur:
            QTimer.singleShot(0, self._perbarui_layout_tabel)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange:
            for d in (0, 80):
                QTimer.singleShot(d, self._perbarui_layout_tabel)

    def _setup_menubar(self):
        routes = (
            (("dashboard",), self.buka_dashboard),
            (("daftar ruang",), self.buka_daftar_ruang),
            (("ajukan",), self.buka_ajukan_pinjam),
            (("riwayat",), self.load_data),
            (("jadwal",), self.buka_jadwal),
            (("profil",), self.buka_profil),
            (("logout", "keluar"), self.logout),
        )
        for act in self.findChildren(QAction):
            teks = act.text().lower().replace("&", "").strip()
            for keys, slot in routes:
                if any(k in teks for k in keys):
                    act.triggered.connect(slot)
                    break

    def load_data(self):
        id_oki = self.user.get("id_pengguna")
        status_filter = self.cmb_status.currentText() if self.cmb_status else "Semua"

        conn = cursor = None
        try:
            conn = get_db_connection()
            if not conn:
                raise Exception("Koneksi database gagal.")
            cursor = conn.cursor()

            sql = """
                SELECT p.id_pengajuan, p.nama_kegiatan, r.kode_ruang, r.nama_ruang,
                       p.tanggal_mulai, p.tanggal_selesai, p.status_pengajuan, p.catatan_verifikasi
                FROM pengajuan_peminjaman p
                JOIN ruang r ON p.id_ruang = r.id_ruang
                WHERE p.id_oki = %s
            """
            params = [id_oki]
            if status_filter and status_filter != "Semua":
                sql += " AND p.status_pengajuan = %s"
                params.append(status_filter)
            sql += " ORDER BY p.id_pengajuan ASC"

            cursor.execute(sql, tuple(params))
            rows = cursor.fetchall() or []
        except Exception as e:
            traceback.print_exc()
            return QMessageBox.critical(self, "Gagal Memuat Data", f"Data riwayat pengajuan gagal dimuat.\n\n{e}")
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

        if not self.tabel:
            return

        self.tabel.setUpdatesEnabled(False)
        try:
            self.tabel.setRowCount(len(rows))
            for idx, row in enumerate(rows):
                waktu = f"{row[4].strftime('%d-%m-%Y %H:%M')} s/d {row[5].strftime('%H:%M')}" if (row[4] and row[5]) else "-"
                vals = [str(row[0]), str(row[1] or "-"), f"{row[2] or '-'} - {row[3] or '-'}", waktu, str(row[6] or "-"), str(row[7] or "-")]

                for col, val in enumerate(vals):
                    item = QTableWidgetItem(val)
                    item.setData(Qt.UserRole, row[0])
                    if col in (0, 3, 4):
                        item.setTextAlignment(Qt.AlignCenter)
                    self.tabel.setItem(idx, col, item)
            self.tabel.resizeRowsToContents()
        finally:
            self.tabel.setUpdatesEnabled(True)
            self.tabel.viewport().update()

        QTimer.singleShot(0, self._perbarui_layout_tabel)

    def buka_detail_pengajuan(self):
        if not self.tabel or self.tabel.currentRow() < 0:
            return
        item_id = self.tabel.item(self.tabel.currentRow(), 0)
        if item_id:
            from controller.dialog_detail_pengajuan import DialogDetailPengajuanController
            DialogDetailPengajuanController(item_id.data(Qt.UserRole), parent=self).exec_()

    def _buat_printer_pdf(self, save_path):
        printer = QPrinter(QPrinter.ScreenResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setPageSize(QPrinter.A4)
        printer.setPageMargins(15, 15, 15, 15, QPrinter.Millimeter)
        printer.setOutputFileName(save_path)
        return printer

    def _tulis_pdf_bukti(self, doc, save_path):
        printer = self._buat_printer_pdf(save_path)
        doc.setPageSize(QSizeF(printer.pageRect().size()))
        if doc.print_(printer) and os.path.exists(save_path) and os.path.getsize(save_path) > 0:
            return True

        if os.path.exists(save_path):
            try:
                os.remove(save_path)
            except OSError:
                pass

        printer_fb = self._buat_printer_pdf(save_path)
        page_rect = printer_fb.pageRect()
        doc.setPageSize(QSizeF(page_rect.size()))

        painter = QPainter()
        if not painter.begin(printer_fb):
            return False

        try:
            h = float(page_rect.height())
            for page_idx in range(max(1, doc.pageCount())):
                if page_idx > 0:
                    printer_fb.newPage()
                painter.save()
                painter.translate(0.0, -page_idx * h)
                doc.drawContents(painter)
                painter.restore()
            return True
        finally:
            painter.end()

    def cetak_bukti_peminjaman(self):
        if not self.tabel:
            return
        row_idx = self.tabel.currentRow()
        if row_idx < 0:
            return QMessageBox.warning(self, "Pilih Data", "Silakan klik/pilih baris peminjaman di tabel terlebih dahulu!")

        item_id, item_status = self.tabel.item(row_idx, 0), self.tabel.item(row_idx, 4)
        if not item_id or not item_status:
            return

        status_pengajuan = item_status.text()
        if status_pengajuan not in ("Disetujui", "Selesai"):
            return QMessageBox.warning(
                self, "Belum Disetujui",
                f"Bukti peminjaman hanya dapat dicetak untuk pengajuan yang berstatus 'Disetujui' atau 'Selesai' (status saat ini: {status_pengajuan})."
            )

        conn = cursor = None
        try:
            conn = get_db_connection()
            if not conn:
                raise Exception("Koneksi database gagal.")
            cursor = conn.cursor()
            cursor.execute("""
                SELECT p.id_pengajuan, COALESCE(u.nama_organisasi, u.nama), p.nama_kegiatan,
                       r.kode_ruang, r.nama_ruang, r.lokasi_gedung,
                       p.tanggal_mulai, p.tanggal_selesai, p.tanggal_pengajuan,
                       p.status_pengajuan, COALESCE(p.catatan_verifikasi, '-'),
                       COALESCE(b.nama, 'Admin / BMN')
                FROM pengajuan_peminjaman p
                JOIN ruang r ON p.id_ruang = r.id_ruang
                JOIN pengguna u ON p.id_oki = u.id_pengguna
                LEFT JOIN pengguna b ON p.id_bmn = b.id_pengguna
                WHERE p.id_pengajuan = %s
            """, (item_id.data(Qt.UserRole),))
            data = cursor.fetchone()
        except Exception as e:
            traceback.print_exc()
            return QMessageBox.critical(self, "Gagal Mengambil Data", f"Data bukti peminjaman gagal diambil.\n\n{e}")
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

        if not data:
            return QMessageBox.critical(self, "Error", "Data pengajuan tidak ditemukan.")

        downloads_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        if not os.path.isdir(downloads_dir):
            downloads_dir = os.getcwd()

        default_nama = os.path.join(downloads_dir, f"Bukti_Peminjaman_Ruang_{data[0]}_{data[3]}.pdf")
        save_path, _ = QFileDialog.getSaveFileName(self, "Simpan Bukti Peminjaman PDF", default_nama, "PDF Files (*.pdf)")
        if not save_path:
            return

        if not save_path.lower().endswith(".pdf"):
            save_path += ".pdf"
        save_path = os.path.abspath(save_path)
        os.makedirs(os.path.dirname(save_path), exist_ok=True)

        html_bukti = f"""
        <html><body style="font-family: Arial, sans-serif; color: #1F2937; font-size: 11pt;">
            <div style="text-align: center; border-bottom: 2px solid #3368A0; padding-bottom: 10px;">
                <div style="font-size: 15pt; font-weight: bold; color: #3368A0;">POLITEKNIK NEGERI MALANG</div>
                <div style="font-size: 12pt; font-weight: bold; color: #3368A0; margin-top: 2px;">PSDKU KEDIRI</div>
                <div style="font-size: 10pt; color: #4B5563; margin-top: 3px;">Sistem Informasi Peminjaman Ruang Kampus</div>
            </div>
            <div style="text-align: center; margin-top: 18px; font-size: 12pt; font-weight: bold; text-decoration: underline;">
                BUKTI PERSETUJUAN PEMINJAMAN RUANG
            </div>
            <div style="text-align: center; font-size: 10pt; color: #4B5563; margin-top: 4px;">
                Nomor Registrasi: #PINJAM-{data[0]:04d}
            </div>
            <table width="100%" cellpadding="7" cellspacing="0" border="1" style="border-collapse: collapse; border-color: #CBD5E1; margin-top: 16px; font-size: 10.5pt;">
                <tr><td width="34%" style="background-color: #F1F5F9; font-weight: bold;">Organisasi / Peminjam</td><td width="66%">{data[1]}</td></tr>
                <tr><td style="background-color: #F1F5F9; font-weight: bold;">Nama Kegiatan</td><td>{data[2]}</td></tr>
                <tr><td style="background-color: #F1F5F9; font-weight: bold;">Ruangan</td><td>{data[3]} - {data[4]} ({data[5]})</td></tr>
                <tr><td style="background-color: #F1F5F9; font-weight: bold;">Tanggal Penggunaan</td><td>{data[6].strftime('%d-%m-%Y')}</td></tr>
                <tr><td style="background-color: #F1F5F9; font-weight: bold;">Waktu Penggunaan</td><td>{data[6].strftime('%H:%M')} - {data[7].strftime('%H:%M')} WIB</td></tr>
                <tr><td style="background-color: #F1F5F9; font-weight: bold;">Tanggal Pengajuan</td><td>{data[8].strftime('%d-%m-%Y %H:%M')}</td></tr>
                <tr><td style="background-color: #F1F5F9; font-weight: bold;">Status Verifikasi</td><td style="color: #1E8449; font-weight: bold;">{data[9].upper()}</td></tr>
                <tr><td style="background-color: #F1F5F9; font-weight: bold;">Catatan BMN</td><td>{data[10]}</td></tr>
            </table>
            <table width="100%" cellpadding="4" cellspacing="0" style="margin-top: 28px; font-size: 10.5pt;">
                <tr>
                    <td width="52%"></td>
                    <td width="48%" align="center">
                        Kediri, {data[6].strftime('%d-%m-%Y')}<br>Mengetahui / Verifikator BMN,<br><br><br>
                        <b><u>{data[11]}</u></b>
                    </td>
                </tr>
            </table>
            <div style="margin-top: 24px; padding-top: 8px; border-top: 1px dashed #9CA3AF; font-size: 9pt; color: #4B5563;">
                Dokumen ini dicetak secara otomatis melalui Sistem Peminjaman Ruang POLINEMA PSDKU Kediri
                dan sah digunakan sebagai bukti izin pemakaian ruang.
            </div>
        </body></html>
        """

        doc = QTextDocument()
        doc.setHtml(html_bukti)
        if not self._tulis_pdf_bukti(doc, save_path) or not os.path.exists(save_path) or os.path.getsize(save_path) == 0:
            return QMessageBox.critical(
                self, "Gagal Menyimpan PDF",
                f"File PDF gagal dibuat atau tidak tersimpan ke tujuan.\nPath: {save_path}\nPastikan file dengan nama yang sama tidak sedang dibuka/terkunci."
            )

        QMessageBox.information(self, "Berhasil", f"Bukti peminjaman berhasil dicetak ke:\n{save_path}")
        QDesktopServices.openUrl(QUrl.fromLocalFile(save_path))

    def _pindah_halaman(self, controller_cls):
        sedang_max = self.isMaximized()
        geo_norm = self.normalGeometry()
        self.win = controller_cls(self.user)

        if sedang_max:
            self.win.showMaximized()
            for delay in (0, 80):
                for m in ("_perbarui_layout_tabel", "_atur_responsif_max"):
                    if hasattr(self.win, m):
                        QTimer.singleShot(delay, getattr(self.win, m))
                        break
        else:
            if geo_norm.isValid() and not geo_norm.isEmpty():
                self.win.setGeometry(geo_norm)
            self.win.show()
            for m in ("_terapkan_layout_konsisten", "_perbarui_layout_tabel"):
                if hasattr(self.win, m):
                    QTimer.singleShot(0, getattr(self.win, m))
                    break

        self.win.raise_()
        self.win.activateWindow()
        self.close()

    def buka_dashboard(self):
        from controller.dashboard_oki import DashboardOKIController
        self._pindah_halaman(DashboardOKIController)

    def buka_daftar_ruang(self):
        from controller.oki_lihat_ruang import OkiLihatRuangController
        self._pindah_halaman(OkiLihatRuangController)

    def buka_ajukan_pinjam(self):
        from controller.oki_ajukan_peminjaman import OkiAjukanPeminjamanController
        self._pindah_halaman(OkiAjukanPeminjamanController)

    def buka_jadwal(self):
        from controller.oki_jadwal_disetujui import OKIJadwalDisetujuiController
        self._pindah_halaman(OKIJadwalDisetujuiController)

    def buka_profil(self):
        from controller.oki_lihat_profil import OkiLihatProfilController
        self._pindah_halaman(OkiLihatProfilController)

    def logout(self):
        if QMessageBox.question(self, "Konfirmasi Logout", "Apakah Anda yakin ingin keluar dari sistem?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            from controller.login import LoginController
            self.login_win = LoginController()
            self.login_win.show()
            self.close()


OkiRiwayatController = OkiRiwayatPengajuanController