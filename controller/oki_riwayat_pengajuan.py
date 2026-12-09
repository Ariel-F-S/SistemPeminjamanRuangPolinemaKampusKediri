import os
import traceback

from PyQt5.QtWidgets import (
    QMainWindow,
    QWidget,
    QFrame,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QComboBox,
    QPushButton,
    QLabel,
    QFileDialog,
    QAction,
    QApplication,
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
        min_w = max(800, central.width() if central is not None else self.width())
        min_h = max(520, central.height() if central is not None else self.height())
        self.setMinimumSize(min_w, min_h)

        self._geometry_tabel_normal = None
        self._margin_tabel = None
        self._geometry_parent_tabel_awal = None

        nama_oki = (
            self.user.get("nama_organisasi")
            or self.user.get("nama")
            or "OKI"
        )

        lbl_oki = getattr(self.ui, "lblOki", None)
        self._geometry_lbl_oki_awal = (
            lbl_oki.geometry()
            if isinstance(lbl_oki, QLabel)
            else None
        )

        if isinstance(lbl_oki, QLabel):
            lbl_oki.setText(f"OKI: {nama_oki}")

        if hasattr(self.ui, "garisSidebar") and self.ui.garisSidebar is not None:
            self.ui.garisSidebar.hide()

        self._geometry_garis_header_awal = (
            self.ui.garisHeader.geometry()
            if hasattr(self.ui, "garisHeader") and self.ui.garisHeader is not None
            else None
        )

        self._geometry_garis_filter_awal = (
            self.ui.garisFilter.geometry()
            if hasattr(self.ui, "garisFilter") and self.ui.garisFilter is not None
            else None
        )

        self._geometry_btn_cetak_awal = (
            self.ui.btnCetakBukti.geometry()
            if hasattr(self.ui, "btnCetakBukti") and self.ui.btnCetakBukti is not None
            else None
        )

        daftar_cmb = self.findChildren(QComboBox)
        self.cmb_status = daftar_cmb[0] if daftar_cmb else None

        if self.cmb_status:
            self.cmb_status.clear()
            self.cmb_status.addItems([
                "Semua",
                "Menunggu",
                "Disetujui",
                "Ditolak",
                "Selesai"
            ])
            self.cmb_status.currentTextChanged.connect(self.load_data)

        for btn in self.findChildren(QPushButton):
            if "cetak" in btn.text().lower():
                btn.clicked.connect(self.cetak_bukti_peminjaman)
                break

        daftar_tbl = self.findChildren(QTableWidget)
        self.tabel = daftar_tbl[0] if daftar_tbl else None

        if self.tabel:
            self.tabel.setStyleSheet("""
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

            self.tabel.setColumnCount(6)
            self.tabel.setHorizontalHeaderLabels([
                "ID",
                "Nama Kegiatan",
                "Ruang",
                "Waktu Pinjam",
                "Status",
                "Catatan BMN"
            ])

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

            self._geometry_tabel_normal = self.tabel.geometry()
            parent_widget = self.tabel.parentWidget()
            self._geometry_parent_tabel_awal = (
                parent_widget.geometry() if parent_widget else None
            )

            if parent_widget:
                self._margin_tabel = (
                    self.tabel.x(),
                    self.tabel.y(),
                    16,
                    16
                )

            self._atur_lebar_kolom_normal()

        self._widget_awal = self._rekam_widget_awal()

        for nama, fungsi in [
            ("btnDashboard", self.buka_dashboard),
            ("btnDaftarRuang", self.buka_daftar_ruang),
            ("btnAjukanPinjam", self.buka_ajukan_pinjam),
            ("btnRiwayat", self.load_data),
            ("btnJadwal", self.buka_jadwal),
            ("btnLogout", self.logout),
        ]:
            btn = getattr(self.ui, nama, None)
            if isinstance(btn, QPushButton):
                btn.clicked.connect(fungsi)

        self._setup_menubar()
        self.load_data()

        QTimer.singleShot(0, self._perbarui_layout_tabel)
        QTimer.singleShot(80, self._perbarui_layout_tabel)

    def _rekam_widget_awal(self):
        acuan = self.centralWidget() if isinstance(self, QMainWindow) else self
        data_widget = []
        if acuan is None:
            return data_widget

        for child in acuan.findChildren(QWidget):
            data_widget.append((
                child,
                child.parentWidget(),
                child.geometry(),
                not child.isHidden()
            ))
        return data_widget

    def _pulihkan_widget_normal(self):
        for child, parent_asli, geo_asli, terlihat_awal in self._widget_awal:
            if child is None or child is self.tabel:
                continue
            if parent_asli is not None and child.parentWidget() is not parent_asli:
                child.setParent(parent_asli)
            child.setGeometry(geo_asli)
            if terlihat_awal:
                child.show()

        self._rapikan_garis_sidebar(False)

        garis_set = {
            getattr(self.ui, "garisHeader", None),
            getattr(self.ui, "garisFilter", None),
        }
        for child, _, _, terlihat_awal in self._widget_awal:
            if child is None or child is self.tabel or child in garis_set:
                continue
            if terlihat_awal and not child.isHidden():
                child.raise_()

    def _rapikan_garis_sidebar(self, maximized):
        garis = getattr(self.ui, "garisSidebar", None)
        if isinstance(garis, QFrame):
            garis.hide()

    def _rapikan_garis(self, maximized):
        kanan_tabel = (
            self.tabel.x() + self.tabel.width()
            if self.tabel is not None
            else None
        )

        for garis, geo_awal in (
            (getattr(self.ui, "garisHeader", None), self._geometry_garis_header_awal),
            (getattr(self.ui, "garisFilter", None), self._geometry_garis_filter_awal),
        ):
            if garis is None or geo_awal is None:
                continue

            if not maximized:
                garis.setGeometry(geo_awal)
                garis.show()
            elif kanan_tabel is not None and kanan_tabel > geo_awal.x():
                garis.setGeometry(
                    geo_awal.x(),
                    geo_awal.y(),
                    max(geo_awal.width(), kanan_tabel - geo_awal.x()),
                    geo_awal.height()
                )
                garis.show()
            garis.raise_()

    def _rapikan_lbl_oki(self, maximized):
        lbl = getattr(self.ui, "lblOki", None)
        if not isinstance(lbl, QLabel) or self._geometry_lbl_oki_awal is None:
            return

        if not maximized:
            lbl.setGeometry(self._geometry_lbl_oki_awal)
            lbl.show()
            lbl.raise_()
            return

        parent_lbl = lbl.parentWidget()
        central = self.centralWidget() if isinstance(self, QMainWindow) else self
        if parent_lbl is None or central is None:
            return

        lebar_lbl = max(lbl.width(), lbl.sizeHint().width(), 150)
        tinggi_lbl = max(self._geometry_lbl_oki_awal.height(), lbl.height(), 24)

        top_right_in_central = QPoint(
            max(16, central.width() - lebar_lbl - 24),
            max(8, self._geometry_lbl_oki_awal.y())
        )
        pos_in_parent = central.mapTo(parent_lbl, top_right_in_central)

        lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lbl.setGeometry(pos_in_parent.x(), pos_in_parent.y(), lebar_lbl, tinggi_lbl)
        lbl.show()
        lbl.raise_()

    def _rapikan_tombol_cetak(self, maximized, kiri_tabel, lebar_tabel, bawah_tabel):
        btn = getattr(self.ui, "btnCetakBukti", None)
        geo_awal = self._geometry_btn_cetak_awal
        if not isinstance(btn, QPushButton) or geo_awal is None:
            return

        if not maximized:
            btn.setGeometry(geo_awal)
            btn.show()
            btn.raise_()
            return

        btn_y = bawah_tabel + 10
        btn.setGeometry(
            kiri_tabel,
            btn_y,
            min(geo_awal.width(), lebar_tabel),
            geo_awal.height()
        )
        btn.show()
        btn.raise_()

    def _atur_lebar_kolom_normal(self):
        if not self.tabel:
            return

        header = self.tabel.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Fixed)
        header.setStretchLastSection(False)

        lebar = [65, 230, 200, 190, 115, 220]
        for col, width in enumerate(lebar):
            self.tabel.setColumnWidth(col, width)

    def _atur_lebar_kolom_maximize(self):
        if not self.tabel or not self.isMaximized():
            return

        header = self.tabel.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Fixed)
        header.setStretchLastSection(False)

        self.tabel.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        viewport_width = self.tabel.viewport().width()
        if viewport_width <= 0:
            viewport_width = max(0, self.tabel.width() - 2)
        if viewport_width <= 0:
            return

        proporsi = [0.07, 0.23, 0.19, 0.20, 0.11, 0.20]
        minimum = [65, 190, 160, 175, 105, 180]

        lebar = [
            max(int(viewport_width * proporsi[i]), minimum[i])
            for i in range(6)
        ]

        total = sum(lebar)
        if total > viewport_width:
            kekurangan = total - viewport_width
            for col in (1, 5, 2, 3, 4, 0):
                ruang_tersedia = lebar[col] - minimum[col]
                if ruang_tersedia <= 0:
                    continue
                pengurangan = min(ruang_tersedia, kekurangan)
                lebar[col] -= pengurangan
                kekurangan -= pengurangan
                if kekurangan <= 0:
                    break

            while kekurangan > 0:
                col_terlebar = max(range(len(lebar)), key=lambda c: lebar[c])
                if lebar[col_terlebar] <= 40:
                    break
                potong = min(kelebihan, lebar[col_terlebar] - 40)
                if potong <= 0:
                    break
                lebar[col_terlebar] -= potong
                kelebihan -= potong
        else:
            lebar[1] += viewport_width - total

        for col, width in enumerate(lebar):
            self.tabel.setColumnWidth(col, max(1, width))

    def _perbarui_layout_tabel(self):
        if not self.tabel or self._sedang_mengatur:
            return

        self._sedang_mengatur = True
        try:
            parent_widget = self.tabel.parentWidget()
            central = self.centralWidget() if isinstance(self, QMainWindow) else None

            if self.isMaximized():
                QApplication.processEvents()

                if (
                    parent_widget
                    and parent_widget.layout() is None
                    and central is not None
                    and parent_widget is not central
                    and self._geometry_parent_tabel_awal
                ):
                    cw = central.width()
                    ch = central.height()
                    px = self._geometry_parent_tabel_awal.x()
                    py = self._geometry_parent_tabel_awal.y()
                    if cw > px and ch > py:
                        parent_widget.setGeometry(
                            px,
                            py,
                            max(450, cw - px),
                            max(300, ch - py)
                        )

                self._rapikan_lbl_oki(True)
                self._rapikan_garis_sidebar(True)

                if parent_widget and parent_widget.layout() is None and self._margin_tabel:
                    kiri, atas, kanan, bawah = self._margin_tabel
                    tinggi_cetak = (
                        self._geometry_btn_cetak_awal.height() + 18
                        if self._geometry_btn_cetak_awal is not None
                        else 0
                    )
                    bawah_efektif = max(bawah, tinggi_cetak)
                    area = parent_widget.contentsRect()

                    lebar = max(300, area.width() - kiri - kanan)
                    tinggi = max(200, area.height() - atas - bawah_efektif)

                    self.tabel.setGeometry(kiri, atas, lebar, tinggi)
                    self.tabel.show()
                    self.tabel.raise_()

                    self._rapikan_tombol_cetak(
                        True,
                        kiri_tabel=kiri,
                        lebar_tabel=lebar,
                        bawah_tabel=atas + tinggi
                    )

                self._rapikan_garis(True)
                self.tabel.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
                self._atur_lebar_kolom_maximize()
                QTimer.singleShot(0, self._atur_lebar_kolom_maximize)
            else:
                self._pulihkan_widget_normal()

                if (
                    parent_widget
                    and parent_widget.layout() is None
                    and self._geometry_tabel_normal
                ):
                    self.tabel.setGeometry(self._geometry_tabel_normal)
                    self.tabel.show()
                    self.tabel.raise_()

                self._rapikan_tombol_cetak(
                    False,
                    kiri_tabel=self._geometry_tabel_normal.x() if self._geometry_tabel_normal else 0,
                    lebar_tabel=self._geometry_tabel_normal.width() if self._geometry_tabel_normal else 0,
                    bawah_tabel=self._geometry_tabel_normal.bottom() if self._geometry_tabel_normal else 0
                )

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
            QTimer.singleShot(0, self._perbarui_layout_tabel)
            QTimer.singleShot(80, self._perbarui_layout_tabel)

    def _setup_menubar(self):
        for act in self.findChildren(QAction):
            teks = act.text().lower().replace("&", "").strip()
            if "dashboard" in teks:
                act.triggered.connect(self.buka_dashboard)
            elif "daftar ruang" in teks:
                act.triggered.connect(self.buka_daftar_ruang)
            elif "ajukan" in teks:
                act.triggered.connect(self.buka_ajukan_pinjam)
            elif "riwayat" in teks:
                act.triggered.connect(self.load_data)
            elif "jadwal" in teks:
                act.triggered.connect(self.buka_jadwal)
            elif "profil" in teks:
                act.triggered.connect(self.buka_profil)
            elif "logout" in teks or "keluar" in teks:
                act.triggered.connect(self.logout)

    def load_data(self):
        id_oki = self.user.get("id_pengguna")
        status_filter = (
            self.cmb_status.currentText()
            if self.cmb_status
            else "Semua"
        )

        conn = None
        cursor = None

        try:
            conn = get_db_connection()
            if conn is None:
                raise Exception("Koneksi database gagal.")

            cursor = conn.cursor()
            sql = """
                SELECT
                    p.id_pengajuan,
                    p.nama_kegiatan,
                    r.kode_ruang,
                    r.nama_ruang,
                    p.tanggal_mulai,
                    p.tanggal_selesai,
                    p.status_pengajuan,
                    p.catatan_verifikasi
                FROM pengajuan_peminjaman p
                JOIN ruang r
                    ON p.id_ruang = r.id_ruang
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
            QMessageBox.critical(
                self,
                "Gagal Memuat Data",
                f"Data riwayat pengajuan gagal dimuat.\n\n{e}"
            )
            return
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
                if row[4] and row[5]:
                    waktu = (
                        f"{row[4].strftime('%d-%m-%Y %H:%M')} "
                        f"s/d {row[5].strftime('%H:%M')}"
                    )
                else:
                    waktu = "-"

                items = [
                    str(row[0]),
                    str(row[1] or "-"),
                    f"{row[2] or '-'} - {row[3] or '-'}",
                    waktu,
                    str(row[6] or "-"),
                    str(row[7] or "-")
                ]

                for col, val in enumerate(items):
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
        if not self.tabel:
            return

        row_idx = self.tabel.currentRow()
        if row_idx < 0:
            return

        item_id = self.tabel.item(row_idx, 0)
        if not item_id:
            return

        id_pengajuan = item_id.data(Qt.UserRole)
        from controller.dialog_detail_pengajuan import DialogDetailPengajuanController

        dialog = DialogDetailPengajuanController(id_pengajuan, parent=self)
        dialog.exec_()

    def _tulis_pdf_bukti(self, doc, save_path):
        printer = QPrinter(QPrinter.ScreenResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setPageSize(QPrinter.A4)
        printer.setPageMargins(15, 15, 15, 15, QPrinter.Millimeter)
        printer.setOutputFileName(save_path)

        doc.setPageSize(QSizeF(printer.pageRect().size()))
        if doc.print_(printer) and os.path.exists(save_path) and os.path.getsize(save_path) > 0:
            return True

        # Fallback via QPainter jika backend cetak langsung mengembalikan False
        if os.path.exists(save_path):
            try:
                os.remove(save_path)
            except OSError:
                pass

        printer_fallback = QPrinter(QPrinter.ScreenResolution)
        printer_fallback.setOutputFormat(QPrinter.PdfFormat)
        printer_fallback.setPageSize(QPrinter.A4)
        printer_fallback.setPageMargins(15, 15, 15, 15, QPrinter.Millimeter)
        printer_fallback.setOutputFileName(save_path)

        page_rect = printer_fallback.pageRect()
        doc.setPageSize(QSizeF(page_rect.size()))

        painter = QPainter()
        if not painter.begin(printer_fallback):
            return False

        try:
            page_count = max(1, doc.pageCount())
            h = float(page_rect.height())
            for page_idx in range(page_count):
                if page_idx > 0:
                    printer_fallback.newPage()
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
            QMessageBox.warning(
                self,
                "Pilih Data",
                "Silakan klik/pilih baris peminjaman di tabel terlebih dahulu!"
            )
            return

        item_id = self.tabel.item(row_idx, 0)
        item_status = self.tabel.item(row_idx, 4)
        if not item_id or not item_status:
            return

        id_pengajuan = item_id.data(Qt.UserRole)
        status_pengajuan = item_status.text()

        if status_pengajuan not in ("Disetujui", "Selesai"):
            QMessageBox.warning(
                self,
                "Belum Disetujui",
                "Bukti peminjaman hanya dapat dicetak untuk pengajuan "
                "yang berstatus 'Disetujui' atau 'Selesai' "
                f"(status saat ini: {status_pengajuan})."
            )
            return

        conn = None
        cursor = None

        try:
            conn = get_db_connection()
            if conn is None:
                raise Exception("Koneksi database gagal.")

            cursor = conn.cursor()
            sql = """
                SELECT
                    p.id_pengajuan,
                    COALESCE(u.nama_organisasi, u.nama),
                    p.nama_kegiatan,
                    r.kode_ruang,
                    r.nama_ruang,
                    r.lokasi_gedung,
                    p.tanggal_mulai,
                    p.tanggal_selesai,
                    p.tanggal_pengajuan,
                    p.status_pengajuan,
                    COALESCE(p.catatan_verifikasi, '-'),
                    COALESCE(b.nama, 'Admin / BMN')
                FROM pengajuan_peminjaman p
                JOIN ruang r
                    ON p.id_ruang = r.id_ruang
                JOIN pengguna u
                    ON p.id_oki = u.id_pengguna
                LEFT JOIN pengguna b
                    ON p.id_bmn = b.id_pengguna
                WHERE p.id_pengajuan = %s
            """
            cursor.execute(sql, (id_pengajuan,))
            data = cursor.fetchone()
        except Exception as e:
            traceback.print_exc()
            QMessageBox.critical(
                self,
                "Gagal Mengambil Data",
                f"Data bukti peminjaman gagal diambil.\n\n{e}"
            )
            return
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

        if not data:
            QMessageBox.critical(self, "Error", "Data pengajuan tidak ditemukan.")
            return

        downloads_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        if not os.path.isdir(downloads_dir):
            downloads_dir = os.getcwd()

        default_nama = os.path.join(
            downloads_dir,
            f"Bukti_Peminjaman_Ruang_{data[0]}_{data[3]}.pdf"
        )
        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Simpan Bukti Peminjaman PDF",
            default_nama,
            "PDF Files (*.pdf)"
        )
        if not save_path:
            return

        if not save_path.lower().endswith(".pdf"):
            save_path += ".pdf"

        save_path = os.path.abspath(save_path)
        os.makedirs(os.path.dirname(save_path), exist_ok=True)

        html_bukti = f"""
        <html>
        <body style="font-family: Arial, sans-serif; color: #1F2937; font-size: 11pt;">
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
                <tr>
                    <td width="34%" style="background-color: #F1F5F9; font-weight: bold;">Organisasi / Peminjam</td>
                    <td width="66%">{data[1]}</td>
                </tr>
                <tr>
                    <td style="background-color: #F1F5F9; font-weight: bold;">Nama Kegiatan</td>
                    <td>{data[2]}</td>
                </tr>
                <tr>
                    <td style="background-color: #F1F5F9; font-weight: bold;">Ruangan</td>
                    <td>{data[3]} - {data[4]} ({data[5]})</td>
                </tr>
                <tr>
                    <td style="background-color: #F1F5F9; font-weight: bold;">Tanggal Penggunaan</td>
                    <td>{data[6].strftime('%d-%m-%Y')}</td>
                </tr>
                <tr>
                    <td style="background-color: #F1F5F9; font-weight: bold;">Waktu Penggunaan</td>
                    <td>{data[6].strftime('%H:%M')} - {data[7].strftime('%H:%M')} WIB</td>
                </tr>
                <tr>
                    <td style="background-color: #F1F5F9; font-weight: bold;">Tanggal Pengajuan</td>
                    <td>{data[8].strftime('%d-%m-%Y %H:%M')}</td>
                </tr>
                <tr>
                    <td style="background-color: #F1F5F9; font-weight: bold;">Status Verifikasi</td>
                    <td style="color: #1E8449; font-weight: bold;">{data[9].upper()}</td>
                </tr>
                <tr>
                    <td style="background-color: #F1F5F9; font-weight: bold;">Catatan BMN</td>
                    <td>{data[10]}</td>
                </tr>
            </table>

            <table width="100%" cellpadding="4" cellspacing="0" style="margin-top: 28px; font-size: 10.5pt;">
                <tr>
                    <td width="52%"></td>
                    <td width="48%" align="center">
                        Kediri, {data[6].strftime('%d-%m-%Y')}<br>
                        Mengetahui / Verifikator BMN,<br><br><br>
                        <b><u>{data[11]}</u></b>
                    </td>
                </tr>
            </table>

            <div style="margin-top: 24px; padding-top: 8px; border-top: 1px dashed #9CA3AF; font-size: 9pt; color: #4B5563;">
                Dokumen ini dicetak secara otomatis melalui Sistem Peminjaman Ruang POLINEMA PSDKU Kediri
                dan sah digunakan sebagai bukti izin pemakaian ruang.
            </div>
        </body>
        </html>
        """

        doc = QTextDocument()
        doc.setHtml(html_bukti)
        berhasil = self._tulis_pdf_bukti(doc, save_path)

        if not berhasil or not os.path.exists(save_path) or os.path.getsize(save_path) == 0:
            QMessageBox.critical(
                self,
                "Gagal Menyimpan PDF",
                "File PDF gagal dibuat atau tidak tersimpan ke tujuan.\n"
                f"Path: {save_path}\n"
                "Pastikan file dengan nama yang sama tidak sedang dibuka/terkunci."
            )
            return

        QMessageBox.information(
            self,
            "Berhasil",
            f"Bukti peminjaman berhasil dicetak ke:\n{save_path}"
        )

        QDesktopServices.openUrl(QUrl.fromLocalFile(save_path))

    def _pindah_halaman(self, controller_baru):
        sedang_max = self.isMaximized()
        geometri_normal = self.normalGeometry()
        self.win = controller_baru

        if sedang_max:
            self.win.showMaximized()
            if hasattr(self.win, "_perbarui_layout_tabel"):
                QTimer.singleShot(0, self.win._perbarui_layout_tabel)
                QTimer.singleShot(80, self.win._perbarui_layout_tabel)
            elif hasattr(self.win, "_atur_responsif_max"):
                QTimer.singleShot(0, self.win._atur_responsif_max)
                QTimer.singleShot(80, self.win._atur_responsif_max)
        else:
            if geometri_normal.isValid() and not geometri_normal.isEmpty():
                self.win.setGeometry(geometri_normal)
            self.win.show()
            if hasattr(self.win, "_terapkan_layout_konsisten"):
                QTimer.singleShot(0, self.win._terapkan_layout_konsisten)
            elif hasattr(self.win, "_perbarui_layout_tabel"):
                QTimer.singleShot(0, self.win._perbarui_layout_tabel)

        self.win.raise_()
        self.win.activateWindow()
        self.close()

    def buka_dashboard(self):
        from controller.dashboard_oki import DashboardOKIController
        self._pindah_halaman(DashboardOKIController(self.user))

    def buka_daftar_ruang(self):
        from controller.oki_lihat_ruang import OkiLihatRuangController
        self._pindah_halaman(OkiLihatRuangController(self.user))

    def buka_ajukan_pinjam(self):
        from controller.oki_ajukan_peminjaman import OkiAjukanPeminjamanController
        self._pindah_halaman(OkiAjukanPeminjamanController(self.user))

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
            self.login_win = LoginController()
            self.login_win.show()
            self.close()


OkiRiwayatController = OkiRiwayatPengajuanController