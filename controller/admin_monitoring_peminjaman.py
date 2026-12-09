import os
from datetime import datetime

from PyQt5.QtWidgets import (
    QMainWindow, QMessageBox, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QFileDialog, QLabel, QAction,
    QWidget, QPushButton, QSizePolicy
)
from PyQt5.QtGui import (
    QStandardItemModel, QStandardItem, QDesktopServices,
    QPainter, QFont, QColor, QPen
)
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtCore import Qt, QUrl, QRect, QTimer, QSize

from ui.data_peminjaman_admin import Ui_MainWindow
from model.User import User
from model.connectiondb import get_db_connection

TINGGI_BARIS_NORMAL = 36

TABLE_STYLE_GAMBAR_1 = """
    QTableWidget, QTableView {
        background-color: #FFFFFF; alternate-background-color: #F4F7F6;
        color: #1E293B; border: 2px solid #C8DFDB; border-radius: 8px;
        gridline-color: #E5ECEA; selection-background-color: #DCEAF5;
        selection-color: #1E293B; font-size: 10pt;
    }
    QTableWidget::item, QTableView::item {
        color: #1E293B; padding: 6px;
        border-bottom: 1px solid #E5ECEA; border-right: 1px solid #E5ECEA;
    }
    QTableWidget::item:alternate, QTableView::item:alternate { background-color: #F4F7F6; color: #1E293B; }
    QTableWidget::item:selected, QTableView::item:selected { background-color: #DCEAF5; color: #1E293B; }
    QHeaderView, QHeaderView::section { background-color: #2B9E90; }
    QHeaderView::section {
        color: #FFFFFF; font-weight: bold; font-size: 10pt;
        padding: 8px 6px; border: none; border-right: 1px solid #24877B;
    }
"""


class AdminMonitoringPeminjamanController(QMainWindow):
    def __init__(self, user_data):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user_data
        self.model = User()
        self.win = None
        self.setWindowTitle("POLINEMA PSDKU KEDIRI - Data Peminjaman")

        self._central = self.centralWidget() or self
        self._sedang_mengatur = False

        # Simpan state awal widget dari Qt Designer
        self._state_awal = {
            w: (
                w.geometry(), QFont(w.font()), w.styleSheet(),
                (w.minimumSize(), w.maximumSize()),
                w.iconSize() if isinstance(w, QPushButton) else None
            )
            for w in self._central.findChildren(QWidget)
        }

        if hasattr(self.ui, "label_11"):
            self.ui.label_11.setText("Data Peminjaman Ruang (Disetujui & Selesai)")

        lbl_kartu = sorted(
            [lbl for lbl in self.findChildren(QLabel) if "akun oki" in lbl.text().lower()],
            key=lambda w: w.geometry().x()
        )
        if len(lbl_kartu) >= 3:
            for lbl, teks in zip(lbl_kartu, ("Akun OKI :", "Total Ruang :", "Menunggu :")):
                lbl.setText(teks)

        self.label_angka = sorted(
            [lbl for lbl in self.findChildren(QLabel) if lbl.text().strip().lower() == "textlabel"],
            key=lambda w: (round(w.geometry().y() / 15), w.geometry().x())
        )

        # Konfigurasi Tabel Aktif (tableWidget atau tableView)
        tabel = self._ambil_tabel()
        if tabel is not None:
            if hasattr(self.ui, "tableWidget"):
                tabel.setColumnCount(6)
                tabel.setHorizontalHeaderLabels(["ID", "OKI", "Kegiatan", "Ruang", "Waktu Pinjam", "Status"])
                self._atur_proporsi_kolom(tabel.horizontalHeader())
            else:
                self.table_model = QStandardItemModel()
                tabel.setModel(self.table_model)

            v_header = tabel.verticalHeader()
            v_header.setVisible(False)
            v_header.setDefaultSectionSize(TINGGI_BARIS_NORMAL)
            tabel.setWordWrap(False)
            tabel.setAlternatingRowColors(True)
            tabel.setStyleSheet(TABLE_STYLE_GAMBAR_1)
            tabel.setSelectionBehavior(QAbstractItemView.SelectRows)
            tabel.setSelectionMode(QAbstractItemView.SingleSelection)
            tabel.setEditTriggers(QAbstractItemView.NoEditTriggers)
            tabel.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            tabel.doubleClicked.connect(self.buka_detail_pengajuan)

        # Koneksi Tombol
        if hasattr(self.ui, "pushButton_7"):
            self.ui.pushButton_7.clicked.connect(self.cetak_riwayat_pdf)

        navigasi = [
            (self.ui.pushButton, self.buka_dashboard),
            (self.ui.pushButton_2, self.buka_kelola_akun),
            (self.ui.pushButton_3, self.buka_monitoring_ruang),
            (self.ui.pushButton_4, self.buka_monitoring_pengajuan),
            (self.ui.pushButton_5, self.load_data),
            (self.ui.pushButton_6, self.logout),
        ]
        for btn, slot in navigasi:
            btn.clicked.connect(slot)

        self._setup_menubar()
        self.load_data()

    def _ambil_tabel(self):
        return getattr(self.ui, "tableWidget", None) or getattr(self.ui, "tableView", None)

    def _rapikan_tombol_sidebar_max(self):
        buttons = [
            getattr(self.ui, f"pushButton{s}", None)
            for s in ("", "_2", "_3", "_4", "_5", "_6")
            if getattr(self.ui, f"pushButton{s}", None)
        ]
        if not buttons:
            return 160

        geo0 = self._state_awal.get(buttons[0], (buttons[0].geometry(),))[0]
        base_x, base_y = geo0.x(), geo0.y()
        btn_w = min(max(geo0.width() + 28, 185), 210)
        btn_h = max(geo0.height() + 8, 42)

        for idx, btn in enumerate(buttons):
            btn.setGeometry(base_x, base_y + idx * (btn_h + 12), btn_w, btn_h)
            btn.setIconSize(QSize(18, 18))
            font = QFont(self._state_awal.get(btn, (None, btn.font()))[1])
            font.setPointSizeF(10.5)
            btn.setFont(font)

        return base_x + btn_w

    def _rapikan_kartu_ringkasan_max(self, konten_x, konten_lebar):
        frames = [getattr(self.ui, n, None) for n in ("frame", "frame_2", "frame_3") if getattr(self.ui, n, None)]
        if len(frames) == 3:
            gap = 16
            w_kartu = max(180, (konten_lebar - gap * 2) // 3)
            sisa = konten_lebar - (w_kartu * 3 + gap * 2)

            for idx, frm in enumerate(frames):
                geo = self._state_awal.get(frm, (frm.geometry(),))[0]
                w_frm = w_kartu + (sisa if idx == 2 else 0)
                frm.setGeometry(konten_x + idx * (w_kartu + gap), geo.y(), w_frm, geo.height())

                lbls = sorted(
                    [w for w in frm.findChildren(QLabel) if w.parentWidget() is frm],
                    key=lambda w: self._state_awal.get(w, (w.geometry(),))[0].x()
                )
                if len(lbls) >= 2:
                    h_lbl = max(20, geo.height() - 8)
                    x_kanan = min(153, max(145, w_frm - 72))
                    lbls[0].setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                    lbls[0].setGeometry(16, 4, 125, h_lbl)
                    lbls[-1].setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                    lbls[-1].setGeometry(x_kanan, 4, 60, h_lbl)

        frame_4 = getattr(self.ui, "frame_4", None)
        if frame_4:
            geo4 = self._state_awal.get(frame_4, (frame_4.geometry(),))[0]
            frame_4.setGeometry(konten_x, geo4.y(), konten_lebar, geo4.height())
            lbls4 = sorted(
                [w for w in frame_4.findChildren(QLabel) if w.parentWidget() is frame_4],
                key=lambda w: self._state_awal.get(w, (w.geometry(),))[0].x()
            )
            if len(lbls4) >= 2:
                h_lbl4 = max(20, geo4.height() - 8)
                x_t4 = max(16, (frame_4.width() - 310) // 2)
                lbls4[0].setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                lbls4[0].setGeometry(x_t4, 4, 240, h_lbl4)
                lbls4[-1].setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                lbls4[-1].setGeometry(x_t4 + 250, 4, 60, h_lbl4)

    def _atur_responsif_max(self):
        if self._sedang_mengatur or not self.isMaximized():
            return
        width, height = self._central.width(), self._central.height()
        tabel = self._ambil_tabel()
        if width <= 0 or height <= 0 or tabel is None:
            return

        self._sedang_mengatur = True
        try:
            kanan_sidebar = self._rapikan_tombol_sidebar_max()
            geo_tabel = self._state_awal.get(tabel, (tabel.geometry(),))[0]

            tabel_x = max(kanan_sidebar + 24, geo_tabel.x())
            tabel_y = geo_tabel.y()
            tabel_w = max(300, width - tabel_x - 24)
            tabel_h = max(180, height - tabel_y - 22)

            for lbl_name in ("label", "label_11"):
                lbl = getattr(self.ui, lbl_name, None)
                if lbl:
                    geo_l = self._state_awal.get(lbl, (lbl.geometry(),))[0]
                    lbl.setGeometry(tabel_x, geo_l.y(), max(geo_l.width(), tabel_w), geo_l.height())

            self._rapikan_kartu_ringkasan_max(tabel_x, tabel_w)

            tabel.setGeometry(tabel_x, tabel_y, tabel_w, tabel_h)
            tabel.setStyleSheet(TABLE_STYLE_GAMBAR_1)
            header = tabel.horizontalHeader()
            self._atur_proporsi_kolom(header)
            header.setMinimumSectionSize(55)
            header.setDefaultAlignment(Qt.AlignCenter)
            tabel.verticalHeader().setDefaultSectionSize(TINGGI_BARIS_NORMAL)

            if tabel.model():
                for r in range(tabel.model().rowCount()):
                    tabel.setRowHeight(r, TINGGI_BARIS_NORMAL)

            sidebar_set = {getattr(self.ui, f"pushButton{s}", None) for s in ("", "_2", "_3", "_4", "_5", "_6")}
            card_frames = {getattr(self.ui, n, None) for n in ("frame", "frame_2", "frame_3", "frame_4")}

            for w, (_, font_awal, _, _, _) in self._state_awal.items():
                if not w or w in sidebar_set:
                    continue
                font = QFont(font_awal)
                uk = font_awal.pointSizeF() if font_awal.pointSizeF() > 0 else 10
                if w is tabel or isinstance(w, QPushButton):
                    font.setPointSizeF(min(uk + 0.5, 11.5))
                elif isinstance(w, QLabel):
                    font.setPointSizeF(min(uk, 11) if w.parentWidget() in card_frames else min(uk + 1, 14))
                w.setFont(font)

            if hasattr(self.ui, "pushButton_7"):
                btn = self.ui.pushButton_7
                geo = self._state_awal.get(btn, (btn.geometry(),))[0]
                btn_w, btn_h = max(geo.width() + 20, 140), max(geo.height() + 6, 38)
                btn_x = max(tabel_x, width - btn_w - 25)
                btn_y = max(geo.y(), height - btn_h - 20)
                btn.setGeometry(btn_x, btn_y, btn_w, btn_h)
                tabel.setGeometry(tabel_x, tabel_y, tabel_w, max(180, btn_y - tabel_y - 18))
        finally:
            self._sedang_mengatur = False

    def _kembalikan_tampilan_awal(self):
        if self._sedang_mengatur:
            return
        self._sedang_mengatur = True
        try:
            tabel = self._ambil_tabel()
            for w, (geo, font, style, (min_sz, max_sz), icon_sz) in self._state_awal.items():
                if not w:
                    continue
                w.setGeometry(geo)
                w.setFont(font)
                w.setMinimumSize(min_sz)
                w.setMaximumSize(max_sz)
                if w is not tabel:
                    w.setStyleSheet(style)
                if icon_sz:
                    w.setIconSize(icon_sz)

            if tabel:
                tabel.setStyleSheet(TABLE_STYLE_GAMBAR_1)
                self._atur_proporsi_kolom(tabel.horizontalHeader())
                tabel.verticalHeader().setDefaultSectionSize(TINGGI_BARIS_NORMAL)
                if tabel.model():
                    for r in range(tabel.model().rowCount()):
                        tabel.setRowHeight(r, TINGGI_BARIS_NORMAL)
        finally:
            self._sedang_mengatur = False

    def _cek_tampilan(self):
        if self.isMaximized():
            QTimer.singleShot(0, self._atur_responsif_max)
        else:
            self._kembalikan_tampilan_awal()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._cek_tampilan()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == event.WindowStateChange:
            self._cek_tampilan()

    def _setup_menubar(self):
        routes = [
            (("dashboard",), self.buka_dashboard),
            (("kelola akun",), self.buka_kelola_akun),
            (("ruang",), self.buka_monitoring_ruang),
            (("pengajuan", "ajuan"), self.buka_monitoring_pengajuan),
            (("peminjaman", "riwayat"), self.load_data),
            (("profil",), self.buka_profil),
            (("logout", "keluar"), self.logout),
        ]
        for act in self.findChildren(QAction):
            teks = act.text().lower().replace("&", "").strip()
            for keys, slot in routes:
                if any(k in teks for k in keys):
                    act.triggered.connect(slot)
                    break

    def _atur_proporsi_kolom(self, header):
        modes = [
            QHeaderView.ResizeToContents, QHeaderView.Stretch, QHeaderView.Stretch,
            QHeaderView.Stretch, QHeaderView.ResizeToContents, QHeaderView.ResizeToContents
        ]
        for col, mode in enumerate(modes):
            header.setSectionResizeMode(col, mode)

    def _update_statistik_kartu(self):
        conn = cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            queries = [
                "SELECT COUNT(*) FROM pengguna WHERE role = 'oki'",
                "SELECT COUNT(*) FROM ruang",
                "SELECT COUNT(*) FROM pengajuan_peminjaman WHERE status_pengajuan = 'Menunggu'",
                "SELECT COUNT(*) FROM pengajuan_peminjaman WHERE status_pengajuan IN ('Disetujui', 'Selesai')",
            ]
            hasil = []
            for q in queries:
                cursor.execute(q)
                hasil.append(cursor.fetchone()[0])
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

        for lbl, val in zip(self.label_angka, hasil):
            lbl.setText(str(val))

    def _ambil_data_peminjaman(self):
        data = (self.model.select_pengajuan_admin("Disetujui") or []) + (self.model.select_pengajuan_admin("Selesai") or [])
        return sorted(data, key=lambda r: r[0])

    def load_data(self):
        self._update_statistik_kartu()
        rows = self._ambil_data_peminjaman()
        headers = ["ID", "Organisasi (OKI)", "Nama Kegiatan", "Ruang", "Waktu Pinjam", "Status"]

        if hasattr(self.ui, "tableWidget"):
            table = self.ui.tableWidget
            table.setRowCount(len(rows))
            for idx, row in enumerate(rows):
                waktu = f"{row[5].strftime('%d-%m-%Y %H:%M')} s/d {row[6].strftime('%H:%M')}"
                vals = [str(row[0]), row[1], row[2], f"{row[3]} - {row[4]}", waktu, row[7]]
                for col, val in enumerate(vals):
                    item = QTableWidgetItem(str(val or "-"))
                    item.setData(Qt.UserRole, row[0])
                    if col in (0, 4, 5):
                        item.setTextAlignment(Qt.AlignCenter)
                    table.setItem(idx, col, item)
                table.setRowHeight(idx, TINGGI_BARIS_NORMAL)

        elif hasattr(self.ui, "tableView"):
            self.table_model.clear()
            self.table_model.setHorizontalHeaderLabels(headers)
            self._atur_proporsi_kolom(self.ui.tableView.horizontalHeader())
            for row in rows:
                waktu = f"{row[5].strftime('%d-%m-%Y %H:%M')} s/d {row[6].strftime('%H:%M')}"
                items = [
                    QStandardItem(str(row[0])),
                    QStandardItem(str(row[1] or "-")),
                    QStandardItem(str(row[2] or "-")),
                    QStandardItem(f"{row[3]} - {row[4]}"),
                    QStandardItem(waktu),
                    QStandardItem(str(row[7] or "-")),
                ]
                items[0].setData(row[0], Qt.UserRole)
                for col in (0, 4, 5):
                    items[col].setTextAlignment(Qt.AlignCenter)
                self.table_model.appendRow(items)

            for r in range(self.table_model.rowCount()):
                self.ui.tableView.setRowHeight(r, TINGGI_BARIS_NORMAL)

    def cetak_riwayat_pdf(self):
        rows = self._ambil_data_peminjaman()
        if not rows:
            return QMessageBox.warning(self, "Data Kosong", "Belum ada data peminjaman untuk dicetak.")

        default_name = f"Riwayat_Peminjaman_Ruang_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
        file_path, _ = QFileDialog.getSaveFileName(self, "Simpan Laporan Riwayat Peminjaman", default_name, "PDF Files (*.pdf)")
        if not file_path:
            return

        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(file_path)
        printer.setOrientation(QPrinter.Landscape)

        painter = QPainter()
        if not painter.begin(printer):
            return QMessageBox.critical(self, "Error", "Gagal membuat file PDF.")

        page_rect = printer.pageRect()
        margin = int(page_rect.width() * 0.04)
        usable_w = page_rect.width() - (2 * margin)
        y = margin

        nama_admin = self.user.get("nama", "Administrator Kampus (Admin)") if isinstance(self.user, dict) else "Administrator Kampus (Admin)"
        tgl_cetak = datetime.now().strftime("%d-%m-%Y %H:%M")

        kop = [
            (QColor("#3368A0"), QFont("Arial", 14, QFont.Bold), 320, 300, "POLITEKNIK NEGERI MALANG - PSDKU KEDIRI"),
            (QColor("#1E293B"), QFont("Arial", 11, QFont.Bold), 280, 280, "LAPORAN RIWAYAT PEMINJAMAN RUANG KAMPUS"),
            (QColor("#475569"), QFont("Arial", 8), 240, 260, f"Dicetak oleh: {nama_admin} (Admin) | Tanggal Cetak: {tgl_cetak}"),
        ]
        for color, font, h_box, step_y, teks in kop:
            painter.setPen(color)
            painter.setFont(font)
            painter.drawText(QRect(margin, y, usable_w, h_box), Qt.AlignCenter, teks)
            y += step_y

        painter.setPen(QPen(QColor("#3368A0"), 25))
        painter.drawLine(margin, y, margin + usable_w, y)
        y += 180

        col_widths = [int(usable_w * r) for r in (0.06, 0.20, 0.24, 0.20, 0.18, 0.12)]
        headers = ["No", "Organisasi (OKI)", "Nama Kegiatan", "Ruang", "Waktu Pinjam", "Status"]

        def gambar_baris(pos_y, row_h, values, is_header=False, bg_color=None):
            x = margin
            painter.setFont(QFont("Arial", 9 if is_header else 8, QFont.Bold if is_header else QFont.Normal))
            for i, val in enumerate(values):
                rect = QRect(x, pos_y, col_widths[i], row_h)
                painter.fillRect(rect, QColor("#3368A0") if is_header else bg_color)
                painter.setPen(QPen(QColor("#94A3B8" if is_header else "#CBD5E1"), 10))
                painter.drawRect(rect)
                painter.setPen(QColor("#FFFFFF" if is_header else "#1E293B"))

                if is_header:
                    painter.drawText(rect, Qt.AlignCenter | Qt.TextWordWrap, val)
                else:
                    align = Qt.AlignCenter if i in (0, 4, 5) else Qt.AlignLeft | Qt.AlignVCenter
                    painter.drawText(rect.adjusted(60, 30, -60, -30), align | Qt.TextWordWrap, val)
                x += col_widths[i]
            return pos_y + row_h

        y = gambar_baris(y, 420, headers, is_header=True)

        for no, row in enumerate(rows, start=1):
            if y + 520 > page_rect.height() - margin:
                printer.newPage()
                y = gambar_baris(margin, 420, headers, is_header=True)

            waktu = f"{row[5].strftime('%d-%m-%Y %H:%M')}\ns/d {row[6].strftime('%H:%M')}"
            isi = [str(no), str(row[1] or "-"), str(row[2] or "-"), f"{row[3]} - {row[4]}", waktu, str(row[7] or "-")]
            bg = QColor("#F4F7FA") if no % 2 == 0 else QColor("#FFFFFF")
            y = gambar_baris(y, 520, isi, bg_color=bg)

        painter.end()
        QMessageBox.information(self, "Berhasil", f"Laporan riwayat peminjaman berhasil disimpan di:\n{file_path}")
        QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.abspath(file_path)))

    def buka_detail_pengajuan(self):
        id_pengajuan = None
        if hasattr(self.ui, "tableWidget"):
            row_idx = self.ui.tableWidget.currentRow()
            item = self.ui.tableWidget.item(row_idx, 0) if row_idx >= 0 else None
            id_pengajuan = item.data(Qt.UserRole) if item else None
        elif hasattr(self.ui, "tableView"):
            indexes = self.ui.tableView.selectionModel().selectedRows()
            id_pengajuan = self.table_model.item(indexes[0].row(), 0).data(Qt.UserRole) if indexes else None

        if id_pengajuan:
            from controller.dialog_detail_pengajuan import DialogDetailPengajuanController
            DialogDetailPengajuanController(id_pengajuan, parent=self).exec_()

    def _pindah_halaman(self, controller_cls, *args):
        is_max = self.isMaximized()
        self.win = controller_cls(*args)
        self.win.show()
        if is_max:
            self.win.showMaximized()
        self.close()

    def buka_dashboard(self):
        from controller.dashboard_admin import DashboardAdminController
        self._pindah_halaman(DashboardAdminController, self.user)

    def buka_kelola_akun(self):
        from controller.admin_kelola_akun import AdminKelolaAkunController
        self._pindah_halaman(AdminKelolaAkunController, self.user)

    def buka_monitoring_ruang(self):
        from controller.admin_monitoring_ruang import AdminMonitoringRuangController
        self._pindah_halaman(AdminMonitoringRuangController, self.user)

    def buka_monitoring_pengajuan(self):
        from controller.admin_monitoring_pengajuan import AdminMonitoringPengajuanController
        self._pindah_halaman(AdminMonitoringPengajuanController, self.user)

    def buka_profil(self):
        from controller.admin_lihat_profil import AdminLihatProfilController
        self._pindah_halaman(AdminLihatProfilController, self.user)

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