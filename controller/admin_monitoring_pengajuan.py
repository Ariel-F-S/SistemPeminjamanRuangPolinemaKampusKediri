from PyQt5.QtWidgets import (
    QMainWindow, QMessageBox, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QAction, QLabel, QPushButton
)
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QFont

from ui.pengajuan_admin import Ui_MainWindow
from model.User import User

TINGGI_BARIS_NORMAL = 36

KARTU_RINGKASAN_STYLE = """
    QFrame {
        background-color: #2C598A;
        border: 1px solid #4A7AB0;
        border-radius: 8px;
    }
    QLabel {
        background-color: transparent;
        border: none;
        color: #FFFFFF;
        font-weight: bold;
    }
"""

TABLE_STYLE = """
    QTableWidget {
        background-color: #FFFFFF; alternate-background-color: #F4F7F6;
        border: 2px solid #C8DFDB; border-radius: 8px; gridline-color: #E5ECEA;
        color: #1E293B; selection-background-color: #DCEAF5;
        selection-color: #1E293B; font-size: 10pt;
    }
    QTableWidget::item {
        color: #1E293B; padding: 6px;
        border-right: 1px solid #E5ECEA; border-bottom: 1px solid #E5ECEA;
    }
    QTableWidget::item:alternate { background-color: #F4F7F6; color: #1E293B; }
    QTableWidget::item:selected { background-color: #DCEAF5; color: #1E293B; }
    QHeaderView, QHeaderView::section { background-color: #2B9E90; }
    QHeaderView::section {
        color: #FFFFFF; font-weight: bold; font-size: 10pt;
        padding: 8px 6px; border: none; border-right: 1px solid #24877B;
    }
"""


class AdminMonitoringPengajuanController(QMainWindow):
    def __init__(self, user_data):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.user = user_data
        self.model = User()
        self.win = None

        self._sidebar_buttons = [
            self.ui.pushButton, self.ui.pushButton_2, self.ui.pushButton_3,
            self.ui.pushButton_4, self.ui.pushButton_5, self.ui.pushButton_6,
        ]
        self._frames = [self.ui.frame, self.ui.frame_2, self.ui.frame_3, self.ui.frame_4]

        # Simpan state awal widget dan label anak dari UI Designer
        widget_responsif = [
            self.ui.label_3, *self._sidebar_buttons, self.ui.label,
            *self._frames, self.ui.label_11, self.ui.tableWidget,
        ]
        self._state_awal = {}
        for w in widget_responsif:
            self._state_awal[w] = (
                w.geometry(), w.font(), w.styleSheet(),
                w.iconSize() if isinstance(w, QPushButton) else None
            )
            for child in w.findChildren(QLabel):
                self._state_awal[child] = (child.geometry(), child.font(), child.styleSheet(), None)

        for frm in self._frames:
            if frm.layout() is not None:
                frm.layout().setEnabled(False)

        self.ui.label_2.setText("Akun OKI :")
        self.ui.label_5.setText("Akun BMN :")
        self.ui.label_7.setText("Akun Admin :")

        self._setup_kartu_ringkasan_style()
        self._setup_tabel()
        self._hubungkan_tombol()
        self._setup_menubar()
        self.load_data()

    def _setup_kartu_ringkasan_style(self):
        for frm in self._frames:
            frm.setStyleSheet(KARTU_RINGKASAN_STYLE)
            for lbl in frm.findChildren(QLabel):
                lbl.setStyleSheet(
                    "background-color: transparent; border: none; color: #FFFFFF; font-weight: bold;"
                )

    def _rapikan_isi_kartu_max(self, tinggi_kartu):
        h_lbl = max(20, tinggi_kartu - 10)
        pasangan = [
            (self.ui.frame, self.ui.label_2, self.ui.label_4),
            (self.ui.frame_2, self.ui.label_5, self.ui.label_6),
            (self.ui.frame_3, self.ui.label_7, self.ui.label_8),
        ]
        for frm, lbl_judul, lbl_angka in pasangan:
            w_judul, x_judul, w_angka = 115, 16, 50
            sisa_tengah = max(0, frm.width() - (x_judul + w_judul))
            x_angka = x_judul + w_judul + max(8, (sisa_tengah - w_angka) // 2)

            lbl_judul.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            lbl_judul.setGeometry(x_judul, 5, w_judul, h_lbl)
            lbl_angka.setAlignment(Qt.AlignCenter | Qt.AlignVCenter)
            lbl_angka.setGeometry(x_angka, 5, w_angka, h_lbl)

        x_t4 = max(14, (self.ui.frame_4.width() - 303) // 2)
        self.ui.label_9.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.ui.label_9.setGeometry(x_t4, 5, 240, h_lbl)
        self.ui.label_10.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.ui.label_10.setGeometry(x_t4 + 248, 5, 55, h_lbl)

    def _kembalikan_geometry_awal(self):
        for w, (geo, font, _, icon_sz) in self._state_awal.items():
            w.setGeometry(geo)
            w.setFont(font)
            if icon_sz:
                w.setIconSize(icon_sz)
        self._setup_kartu_ringkasan_style()
        self._terapkan_tinggi_baris_normal()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not hasattr(self, "_state_awal"):
            return

        lebar, tinggi = self.ui.centralwidget.width(), self.ui.centralwidget.height()
        is_max = self.isMaximized()
        if lebar <= 820 and tinggi <= 620 and not is_max:
            return self._kembalikan_geometry_awal()

        margin_kiri = 20
        geo_judul = self._state_awal.get(self.ui.label_3, (self.ui.label_3.geometry(),))[0]
        x_judul = max(margin_kiri, geo_judul.x())
        y_judul = max(14, geo_judul.y())
        h_judul = max(34, geo_judul.height())

        self.ui.label_3.setGeometry(x_judul, y_judul, max(400, lebar - x_judul - 24), h_judul)
        self.ui.label_3.raise_()

        w_side, h_btn, gap_btn, font_pt, icon_sz = (205, 44, 14, 11, 20) if is_max else (160, 36, 12, 10, 16)
        y_sidebar = max(y_judul + h_judul + 14, 58)

        for idx, btn in enumerate(self._sidebar_buttons):
            btn.setGeometry(margin_kiri, y_sidebar + idx * (h_btn + gap_btn), w_side, h_btn)
            btn.setIconSize(QSize(icon_sz, icon_sz))
            font = QFont(self._state_awal.get(btn, (None, btn.font()))[1])
            font.setPointSizeF(font_pt)
            btn.setFont(font)

        x_konten = margin_kiri + w_side + 24
        w_konten = max(420, lebar - x_konten - 24)
        self.ui.label.setGeometry(x_konten, y_sidebar, w_konten, 24)

        gap_kartu = 14
        w_kartu = (w_konten - gap_kartu * 2) // 3
        sisa_kartu = w_konten - (w_kartu * 3 + gap_kartu * 2)
        h_kartu = 52 if is_max else 48
        y_kartu = y_sidebar + 30

        for i, frm in enumerate(self._frames[:3]):
            frm.setGeometry(x_konten + i * (w_kartu + gap_kartu), y_kartu, w_kartu + (sisa_kartu if i == 2 else 0), h_kartu)

        y_total = y_kartu + h_kartu + 12
        self.ui.frame_4.setGeometry(x_konten, y_total, w_konten, h_kartu)

        self._setup_kartu_ringkasan_style()
        self._rapikan_isi_kartu_max(h_kartu)

        y_judul_tabel = y_total + h_kartu + 18
        self.ui.label_11.setGeometry(x_konten, y_judul_tabel, w_konten, 24)

        y_tabel = y_judul_tabel + 28
        self.ui.tableWidget.setGeometry(x_konten, y_tabel, w_konten, max(180, tinggi - y_tabel - 20))
        self._terapkan_tinggi_baris_normal()

    def _terapkan_tinggi_baris_normal(self):
        table = self.ui.tableWidget
        table.verticalHeader().setDefaultSectionSize(TINGGI_BARIS_NORMAL)
        for row_idx in range(table.rowCount()):
            table.setRowHeight(row_idx, TINGGI_BARIS_NORMAL)

    def _setup_tabel(self):
        table = self.ui.tableWidget
        table.setColumnCount(6)
        table.setHorizontalHeaderLabels(["ID", "OKI", "Kegiatan", "Ruang", "Waktu Pinjam", "Status"])

        header = table.horizontalHeader()
        header.setStretchLastSection(False)
        for col, mode in enumerate((
            QHeaderView.ResizeToContents, QHeaderView.Stretch, QHeaderView.Stretch,
            QHeaderView.Stretch, QHeaderView.ResizeToContents, QHeaderView.ResizeToContents
        )):
            header.setSectionResizeMode(col, mode)
        header.setMinimumHeight(40)
        header.setMinimumSectionSize(60)
        header.setDefaultAlignment(Qt.AlignCenter)

        v_header = table.verticalHeader()
        v_header.setVisible(False)
        v_header.setDefaultSectionSize(TINGGI_BARIS_NORMAL)
        v_header.setMinimumSectionSize(TINGGI_BARIS_NORMAL)

        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setWordWrap(False)
        table.setAlternatingRowColors(True)
        table.setShowGrid(True)
        table.setGridStyle(Qt.SolidLine)
        table.setStyleSheet(TABLE_STYLE)
        table.doubleClicked.connect(self.buka_detail_pengajuan)

    def _hubungkan_tombol(self):
        slots = [
            self.buka_dashboard, self.buka_kelola_akun, self.buka_monitoring_ruang,
            self.load_data, self.buka_monitoring_peminjaman, self.logout
        ]
        for btn, slot in zip(self._sidebar_buttons, slots):
            btn.clicked.connect(slot)

    def _setup_menubar(self):
        routes = [
            (("dashboard",), self.buka_dashboard),
            (("kelola akun",), self.buka_kelola_akun),
            (("ruang",), self.buka_monitoring_ruang),
            (("pengajuan", "ajuan"), self.load_data),
            (("peminjaman", "riwayat"), self.buka_monitoring_peminjaman),
            (("profil",), self.buka_profil),
            (("logout", "keluar"), self.logout),
        ]
        for act in self.findChildren(QAction):
            teks = act.text().lower().replace("&", "").strip()
            for keys, slot in routes:
                if any(k in teks for k in keys):
                    act.triggered.connect(slot)
                    break

    def load_data(self):
        table = self.ui.tableWidget
        try:
            stat = self.model.get_statistik_dashboard()
            for lbl, key in zip(
                (self.ui.label_4, self.ui.label_6, self.ui.label_8, self.ui.label_10),
                ("OKI", "BMN", "Admin", "Disetujui")
            ):
                lbl.setText(str(stat[key]))

            rows = self.model.select_pengajuan_admin("Menunggu") or []
            table.setUpdatesEnabled(False)
            table.setRowCount(len(rows))

            for idx, row in enumerate(rows):
                waktu = (
                    f"{row[5].strftime('%d-%m-%Y %H:%M')} s/d {row[6].strftime('%H:%M')}"
                    if row[5] and row[6] else "-"
                )
                vals = [
                    str(row[0]), str(row[1] or "-"), str(row[2] or "-"),
                    f"{row[3] or '-'} - {row[4] or '-'}", waktu, str(row[7] or "-")
                ]
                for col, val in enumerate(vals):
                    item = QTableWidgetItem(val)
                    item.setData(Qt.UserRole, row[0])
                    item.setTextAlignment(Qt.AlignCenter if col in (0, 4, 5) else (Qt.AlignLeft | Qt.AlignVCenter))
                    table.setItem(idx, col, item)

            self._terapkan_tinggi_baris_normal()
            table.setUpdatesEnabled(True)
        except Exception as error:
            table.setUpdatesEnabled(True)
            QMessageBox.warning(self, "Gagal Memuat Data", f"Data pengajuan gagal dimuat:\n{error}")

    def buka_detail_pengajuan(self):
        row_idx = self.ui.tableWidget.currentRow()
        if row_idx < 0:
            return QMessageBox.warning(self, "Peringatan", "Pilih salah satu pengajuan terlebih dahulu!")

        item = self.ui.tableWidget.item(row_idx, 0)
        id_pengajuan = item.data(Qt.UserRole) if item else None
        if id_pengajuan:
            from controller.dialog_detail_pengajuan import DialogDetailPengajuanController
            DialogDetailPengajuanController(id_pengajuan, parent=self).exec_()
            self.load_data()

    def _pindah_halaman(self, controller_cls):
        is_max = self.isMaximized()
        self.win = controller_cls(self.user)
        self.win.show()
        if is_max:
            self.win.showMaximized()
        self.close()

    def buka_dashboard(self):
        from controller.dashboard_admin import DashboardAdminController
        self._pindah_halaman(DashboardAdminController)

    def buka_kelola_akun(self):
        from controller.admin_kelola_akun import AdminKelolaAkunController
        self._pindah_halaman(AdminKelolaAkunController)

    def buka_monitoring_ruang(self):
        from controller.admin_monitoring_ruang import AdminMonitoringRuangController
        self._pindah_halaman(AdminMonitoringRuangController)

    def buka_monitoring_peminjaman(self):
        from controller.admin_monitoring_peminjaman import AdminMonitoringPeminjamanController
        self._pindah_halaman(AdminMonitoringPeminjamanController)

    def buka_profil(self):
        from controller.admin_lihat_profil import AdminLihatProfilController
        self._pindah_halaman(AdminLihatProfilController)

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