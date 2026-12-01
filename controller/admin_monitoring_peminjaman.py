import os
from datetime import datetime
from PyQt5.QtWidgets import (
    QMainWindow, QMessageBox, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QFileDialog, QLabel, QAction
)
from PyQt5.QtGui import (
    QStandardItemModel, QStandardItem, QDesktopServices,
    QPainter, QFont, QColor, QPen
)
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtCore import Qt, QUrl, QRect
from ui.data_peminjaman_admin import Ui_MainWindow
from model.User import User
from model.connectiondb import get_db_connection


class AdminMonitoringPeminjamanController(QMainWindow):
    def __init__(self, user_data):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.user = user_data
        self.model = User()

        self.setWindowTitle("POLINEMA PSDKU KEDIRI - Data Peminjaman")

        if hasattr(self.ui, "label_11"):
            self.ui.label_11.setText("Data Peminjaman Ruang (Disetujui & Selesai)")

        lbl_judul = sorted(
            [lbl for lbl in self.findChildren(QLabel) if "akun oki" in lbl.text().lower()],
            key=lambda w: w.mapToGlobal(w.rect().topLeft()).x()
        )
        if len(lbl_judul) >= 3:
            lbl_judul[0].setText("Akun OKI :")
            lbl_judul[1].setText("Total Ruang :")
            lbl_judul[2].setText("Menunggu :")

        self.label_angka = sorted(
            [lbl for lbl in self.findChildren(QLabel) if lbl.text().strip().lower() == "textlabel"],
            key=lambda w: (
                round(w.mapToGlobal(w.rect().topLeft()).y() / 15),
                w.mapToGlobal(w.rect().topLeft()).x()
            )
        )

        if hasattr(self.ui, "tableWidget"):
            self.ui.tableWidget.setColumnCount(6)
            self.ui.tableWidget.setHorizontalHeaderLabels([
                "ID", "OKI", "Kegiatan", "Ruang", "Waktu Pinjam", "Status"
            ])
            self._atur_proporsi_kolom(self.ui.tableWidget.horizontalHeader())
            self.ui.tableWidget.verticalHeader().setVisible(False)
            self.ui.tableWidget.setWordWrap(True)
            self.ui.tableWidget.setSelectionBehavior(QAbstractItemView.SelectRows)
            self.ui.tableWidget.setSelectionMode(QAbstractItemView.SingleSelection)
            self.ui.tableWidget.setEditTriggers(QAbstractItemView.NoEditTriggers)
            self.ui.tableWidget.doubleClicked.connect(self.buka_detail_pengajuan)
        elif hasattr(self.ui, "tableView"):
            self.table_model = QStandardItemModel()
            self.ui.tableView.setModel(self.table_model)
            self.ui.tableView.verticalHeader().setVisible(False)
            self.ui.tableView.setWordWrap(True)
            self.ui.tableView.setSelectionBehavior(QAbstractItemView.SelectRows)
            self.ui.tableView.setSelectionMode(QAbstractItemView.SingleSelection)
            self.ui.tableView.setEditTriggers(QAbstractItemView.NoEditTriggers)
            self.ui.tableView.doubleClicked.connect(self.buka_detail_pengajuan)

        if hasattr(self.ui, "pushButton_7"):
            self.ui.pushButton_7.clicked.connect(self.cetak_riwayat_pdf)

        self.ui.pushButton.clicked.connect(self.buka_dashboard)
        self.ui.pushButton_2.clicked.connect(self.buka_kelola_akun)
        self.ui.pushButton_3.clicked.connect(self.buka_monitoring_ruang)
        self.ui.pushButton_4.clicked.connect(self.buka_monitoring_pengajuan)
        self.ui.pushButton_5.clicked.connect(self.load_data)
        self.ui.pushButton_6.clicked.connect(self.logout)

        self._setup_menubar()
        self.load_data()

    def _setup_menubar(self):
        for act in self.findChildren(QAction):
            teks = act.text().lower().replace("&", "").strip()
            if "dashboard" in teks:
                act.triggered.connect(self.buka_dashboard)
            elif "kelola akun" in teks:
                act.triggered.connect(self.buka_kelola_akun)
            elif "ruang" in teks:
                act.triggered.connect(self.buka_monitoring_ruang)
            elif "pengajuan" in teks or "ajuan" in teks:
                act.triggered.connect(self.buka_monitoring_pengajuan)
            elif "peminjaman" in teks or "riwayat" in teks:
                act.triggered.connect(self.load_data)
            elif "profil" in teks:
                act.triggered.connect(self.buka_profil)
            elif "logout" in teks or "keluar" in teks:
                act.triggered.connect(self.logout)

    def _atur_proporsi_kolom(self, header):
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)

    def _update_statistik_kartu(self):
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM pengguna WHERE role = 'oki'")
        jml_oki = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM ruang")
        jml_ruang = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM pengajuan_peminjaman WHERE status_pengajuan = 'Menunggu'")
        jml_menunggu = cursor.fetchone()[0]

        cursor.execute(
            "SELECT COUNT(*) FROM pengajuan_peminjaman WHERE status_pengajuan IN ('Disetujui', 'Selesai')"
        )
        jml_disetujui = cursor.fetchone()[0]
        conn.close()

        if len(self.label_angka) >= 4:
            self.label_angka[0].setText(str(jml_oki))
            self.label_angka[1].setText(str(jml_ruang))
            self.label_angka[2].setText(str(jml_menunggu))
            self.label_angka[3].setText(str(jml_disetujui))

    def _ambil_data_peminjaman(self):
        data = (self.model.select_pengajuan_admin("Disetujui") or []) + (
            self.model.select_pengajuan_admin("Selesai") or []
        )
        return sorted(data, key=lambda r: r[0])

    def load_data(self):
        self._update_statistik_kartu()
        rows = self._ambil_data_peminjaman()
        headers = ["ID", "Organisasi (OKI)", "Nama Kegiatan", "Ruang", "Waktu Pinjam", "Status"]

        if hasattr(self.ui, "tableWidget"):
            self.ui.tableWidget.setRowCount(len(rows))
            for idx, row in enumerate(rows):
                waktu = f"{row[5].strftime('%d-%m-%Y %H:%M')} s/d {row[6].strftime('%H:%M')}"
                items = [str(row[0]), row[1], row[2], f"{row[3]} - {row[4]}", waktu, row[7]]
                for col, val in enumerate(items):
                    item = QTableWidgetItem(val)
                    item.setData(Qt.UserRole, row[0])
                    if col in (0, 4, 5):
                        item.setTextAlignment(Qt.AlignCenter)
                    self.ui.tableWidget.setItem(idx, col, item)
            self.ui.tableWidget.resizeRowsToContents()

        elif hasattr(self.ui, "tableView"):
            self.table_model.clear()
            self.table_model.setHorizontalHeaderLabels(headers)
            self._atur_proporsi_kolom(self.ui.tableView.horizontalHeader())

            for row in rows:
                waktu = f"{row[5].strftime('%d-%m-%Y %H:%M')} s/d {row[6].strftime('%H:%M')}"

                item_id = QStandardItem(str(row[0]))
                item_id.setData(row[0], Qt.UserRole)
                item_id.setTextAlignment(Qt.AlignCenter)

                item_waktu = QStandardItem(waktu)
                item_waktu.setTextAlignment(Qt.AlignCenter)

                item_status = QStandardItem(row[7])
                item_status.setTextAlignment(Qt.AlignCenter)

                self.table_model.appendRow([
                    item_id,
                    QStandardItem(row[1]),
                    QStandardItem(row[2]),
                    QStandardItem(f"{row[3]} - {row[4]}"),
                    item_waktu,
                    item_status,
                ])
            self.ui.tableView.resizeRowsToContents()

    def cetak_riwayat_pdf(self):
        rows = self._ambil_data_peminjaman()
        if not rows:
            QMessageBox.warning(self, "Data Kosong", "Belum ada data peminjaman untuk dicetak.")
            return

        default_name = f"Riwayat_Peminjaman_Ruang_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Simpan Laporan Riwayat Peminjaman", default_name, "PDF Files (*.pdf)"
        )
        if not file_path:
            return

        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(file_path)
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
        painter.drawText(QRect(margin, y, usable_w, 320), Qt.AlignCenter, "POLITEKNIK NEGERI MALANG - PSDKU KEDIRI")
        y += 300

        painter.setPen(QColor("#1E293B"))
        painter.setFont(QFont("Arial", 11, QFont.Bold))
        painter.drawText(QRect(margin, y, usable_w, 280), Qt.AlignCenter, "LAPORAN RIWAYAT PEMINJAMAN RUANG KAMPUS")
        y += 280

        nama_admin = self.user.get("nama", "Administrator Kampus (Admin)") if isinstance(self.user, dict) else "Administrator Kampus (Admin)"
        tgl_cetak = datetime.now().strftime("%d-%m-%Y %H:%M")
        painter.setPen(QColor("#475569"))
        painter.setFont(QFont("Arial", 8))
        painter.drawText(
            QRect(margin, y, usable_w, 240),
            Qt.AlignCenter,
            f"Dicetak oleh: {nama_admin} (Admin) | Tanggal Cetak: {tgl_cetak}"
        )
        y += 260

        painter.setPen(QPen(QColor("#3368A0"), 25))
        painter.drawLine(margin, y, margin + usable_w, y)
        y += 180

        # Proporsi lebar 6 kolom (total = 1.0)
        rasio = [0.06, 0.20, 0.24, 0.20, 0.18, 0.12]
        col_widths = [int(usable_w * r) for r in rasio]
        headers = ["No", "Organisasi (OKI)", "Nama Kegiatan", "Ruang", "Waktu Pinjam", "Status"]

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

        for no, row in enumerate(rows, start=1):
            waktu = f"{row[5].strftime('%d-%m-%Y %H:%M')}\ns/d {row[6].strftime('%H:%M')}"
            isi_kolom = [
                str(no),
                str(row[1] or "-"),
                str(row[2] or "-"),
                f"{row[3]} - {row[4]}",
                waktu,
                str(row[7] or "-")
            ]

            row_h = 520
            if y + row_h > page_rect.height() - margin:
                printer.newPage()
                y = gambar_header(margin)
                painter.setFont(QFont("Arial", 8))

            x = margin
            bg_color = QColor("#F4F7FA") if no % 2 == 0 else QColor("#FFFFFF")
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

        QMessageBox.information(self, "Berhasil", f"Laporan riwayat peminjaman berhasil disimpan di:\n{file_path}")
        QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.abspath(file_path)))

    def buka_detail_pengajuan(self):
        id_pengajuan = None
        if hasattr(self.ui, "tableWidget"):
            row_idx = self.ui.tableWidget.currentRow()
            if row_idx < 0:
                return
            id_pengajuan = self.ui.tableWidget.item(row_idx, 0).data(Qt.UserRole)
        elif hasattr(self.ui, "tableView"):
            indexes = self.ui.tableView.selectionModel().selectedRows()
            if not indexes:
                return
            id_pengajuan = self.table_model.item(indexes[0].row(), 0).data(Qt.UserRole)

        if id_pengajuan:
            from controller.dialog_detail_pengajuan import DialogDetailPengajuanController
            dialog = DialogDetailPengajuanController(id_pengajuan, parent=self)
            dialog.exec_()

    def buka_dashboard(self):
        from controller.dashboard_admin import DashboardAdminController
        self.win = DashboardAdminController(self.user)
        self.win.show()
        self.close()

    def buka_kelola_akun(self):
        from controller.admin_kelola_akun import AdminKelolaAkunController
        self.win = AdminKelolaAkunController(self.user)
        self.win.show()
        self.close()

    def buka_monitoring_ruang(self):
        from controller.admin_monitoring_ruang import AdminMonitoringRuangController
        self.win = AdminMonitoringRuangController(self.user)
        self.win.show()
        self.close()

    def buka_monitoring_pengajuan(self):
        from controller.admin_monitoring_pengajuan import AdminMonitoringPengajuanController
        self.win = AdminMonitoringPengajuanController(self.user)
        self.win.show()
        self.close()

    def buka_profil(self):
        from controller.admin_lihat_profil import AdminLihatProfilController
        self.win = AdminLihatProfilController(self.user)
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