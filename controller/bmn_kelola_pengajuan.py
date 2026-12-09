from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QMessageBox, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QPushButton, QLabel, QApplication
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt, QTimer, QEvent, QPoint, QSize

import ui.verifikasi_ajuan_BMN as _ui_form
from model.connectiondb import get_db_connection

_ui_name = next(n for n in dir(_ui_form) if n.startswith("Ui_"))
_UiClass = getattr(_ui_form, _ui_name)
_BaseClass = QMainWindow if _ui_name == "Ui_MainWindow" else QWidget

TABLE_STYLE = """
    QTableWidget {
        background-color: #FFFFFF; alternate-background-color: #F4F7F6;
        color: #1E293B; border: 2px solid #C8DFDB; border-radius: 8px;
        gridline-color: #DCE5E3; selection-background-color: #DCEAF5;
        selection-color: #1E293B; font-size: 10pt;
    }
    QTableWidget::item {
        color: #1E293B; padding: 3px 6px;
        border-bottom: 1px solid #E5ECEA; border-right: 1px solid #E5ECEA;
    }
    QTableWidget::item:alternate { background-color: #F4F7F6; color: #1E293B; }
    QTableWidget::item:selected { background-color: #DCEAF5; color: #1E293B; }
    QHeaderView, QHeaderView::section { background-color: #2B9E90; }
    QHeaderView::section {
        color: #FFFFFF; font-weight: bold; font-size: 10pt;
        padding: 5px 6px; border: none; border-right: 1px solid #24877B;
    }
"""


class BmnKelolaPengajuanController(_BaseClass):
    def __init__(self, user_data=None):
        super().__init__()
        self.ui = _UiClass()
        self.ui.setupUi(self)

        self.user = user_data or {}
        self.win = None
        self._sedang_menyesuaikan = False

        # Simpan state awal widget & navigasi
        self._sidebar_buttons = [
            b for b in (
                self.ui.pushButton, self.ui.pushButton_2, self.ui.pushButton_3,
                self.ui.pushButton_4, self.ui.pushButton_5
            ) if isinstance(b, QPushButton)
        ]
        self._font_nav_awal = {btn: QFont(btn.font()) for btn in self._sidebar_buttons}

        widget_list = [
            self.ui.label, *self._sidebar_buttons,
            self.ui.label_2, self.ui.label_3, self.ui.comboBox,
            self.ui.label_4, self.ui.lineEdit, self.ui.pushButton_6,
            self.ui.label_5, self.ui.tableWidget, self.ui.pushButton_7,
        ]
        self._ukuran_awal = {w: w.geometry() for w in widget_list if w is not None}

        self._lbl_bmn = next(
            (getattr(self.ui, n) for n in ("lblBmn", "lblBMN", "lblUser", "label_user", "label_bmn", "lblOki")
             if isinstance(getattr(self.ui, n, None), QLabel)), None
        )
        self._geometry_lbl_bmn_awal = None
        if isinstance(self._lbl_bmn, QLabel):
            self._lbl_bmn.setText(f"BMN: {self.user.get('nama', 'Petugas BMN')}")
            self._geometry_lbl_bmn_awal = self._lbl_bmn.geometry()

        # Setup Tabel
        self.tabel = self.ui.tableWidget
        self.tabel.setStyleSheet(TABLE_STYLE)
        self.tabel.setColumnCount(7)
        self.tabel.setHorizontalHeaderLabels([
            "ID", "Organisasi (OKI)", "Nama Kegiatan", "Ruang", "Waktu Pinjam", "Surat", "Status"
        ])
        self.tabel.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabel.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabel.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabel.setAlternatingRowColors(True)
        self.tabel.setShowGrid(True)
        self.tabel.verticalHeader().setVisible(False)
        self.tabel.setWordWrap(True)

        header = self.tabel.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        for col in (0, 5, 6):
            header.setSectionResizeMode(col, QHeaderView.ResizeToContents)

        # Koneksi Event
        self.cmb_oki = self.ui.comboBox
        self.inp_cari = self.ui.lineEdit

        koneksi = [
            (self.cmb_oki.currentIndexChanged, self.load_data),
            (self.inp_cari.returnPressed, self.load_data),
            (self.ui.pushButton_6.clicked, self.load_data),
            (self.ui.pushButton_7.clicked, self.buka_dialog_verifikasi),
            (self.tabel.doubleClicked, self.buka_dialog_verifikasi),
            (self.ui.pushButton.clicked, self.buka_dashboard),
            (self.ui.pushButton_2.clicked, self.buka_kelola_ruang),
            (self.ui.pushButton_3.clicked, self.load_data),
            (self.ui.pushButton_4.clicked, self.buka_riwayat_bmn),
            (self.ui.pushButton_5.clicked, self.logout),
        ]
        for signal, slot in koneksi:
            signal.connect(slot)

        if hasattr(self.ui, "actionLihat_Profil"):
            self.ui.actionLihat_Profil.triggered.connect(self.buka_profil)

        self._load_filter_oki()
        self.load_data()
        for delay in (0, 80, 180):
            QTimer.singleShot(delay, self._sesuaikan_ukuran_window)

    def _set_pos(self, widget, x, y, w, h, align=None):
        if widget is not None:
            if align is not None:
                widget.setAlignment(align)
            widget.setGeometry(x, y, w, h)
            widget.raise_()

    def _rapikan_lbl_bmn(self, maximized):
        lbl = self._lbl_bmn
        if not isinstance(lbl, QLabel) or self._geometry_lbl_bmn_awal is None:
            return
        if not maximized:
            lbl.setGeometry(self._geometry_lbl_bmn_awal)
            lbl.raise_()
            return

        parent_lbl = lbl.parentWidget()
        central = self.centralWidget() if isinstance(self, QMainWindow) else self.ui.centralwidget
        if parent_lbl and central:
            w_lbl = max(lbl.width(), lbl.sizeHint().width(), 150)
            h_lbl = max(self._geometry_lbl_bmn_awal.height(), lbl.height(), 24)
            pos = central.mapTo(parent_lbl, QPoint(max(16, central.width() - w_lbl - 24), max(8, self._geometry_lbl_bmn_awal.y())))
            self._set_pos(lbl, pos.x(), pos.y(), w_lbl, h_lbl, Qt.AlignRight | Qt.AlignVCenter)

    def _rapikan_navigasi_sidebar(self, maximized):
        if not self._sidebar_buttons:
            return 160

        w_side, h_btn, gap, font_pt, icon_sz = (200, 42, 14, 11.0, 18) if maximized else (165, 36, 12, 10.0, 16)
        geo0 = self._ukuran_awal.get(self._sidebar_buttons[0], self._sidebar_buttons[0].geometry())
        x_side, y_side = max(20, geo0.x()), geo0.y()

        for idx, btn in enumerate(self._sidebar_buttons):
            self._set_pos(btn, x_side, y_side + idx * (h_btn + gap), w_side, h_btn)
            btn.setIconSize(QSize(icon_sz, icon_sz))
            font = QFont(self._font_nav_awal.get(btn, btn.font()))
            font.setPointSizeF(font_pt)
            btn.setFont(font)

        return x_side + w_side

    def showEvent(self, event):
        super().showEvent(event)
        if self.isMaximized():
            self._sesuaikan_ukuran_window()
        QTimer.singleShot(150, self._sesuaikan_ukuran_window)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.isMaximized():
            self._sesuaikan_ukuran_window()
        QTimer.singleShot(50, self._sesuaikan_ukuran_window)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange:
            if self.isMaximized():
                self._sesuaikan_ukuran_window()
            QTimer.singleShot(150, self._sesuaikan_ukuran_window)

    def _atur_responsif_max(self):
        self._sesuaikan_ukuran_window()

    def _sesuaikan_ukuran_window(self):
        if self._sedang_menyesuaikan:
            return
        self._sedang_menyesuaikan = True

        try:
            central = self.ui.centralwidget
            if not self.isMaximized():
                for w, geo in self._ukuran_awal.items():
                    if w is not None:
                        w.setGeometry(geo)

                kanan_nav = self._rapikan_navigasi_sidebar(False)
                self._rapikan_lbl_bmn(False)
                gt = self._ukuran_awal.get(self.ui.tableWidget)
                x_norm = max(gt.x(), kanan_nav + 20) if gt else kanan_nav + 20

                if self.ui.label_2 in self._ukuran_awal:
                    g2 = self._ukuran_awal[self.ui.label_2]
                    self._set_pos(self.ui.label_2, x_norm, g2.y(), max(g2.width(), 240), g2.height())
                if self.ui.label_5 in self._ukuran_awal:
                    g5 = self._ukuran_awal[self.ui.label_5]
                    self._set_pos(self.ui.label_5, x_norm, g5.y(), max(g5.width(), 220), g5.height())

                if gt:
                    w_norm = max(300, gt.width() - max(0, x_norm - gt.x()))
                    self.ui.tableWidget.setGeometry(x_norm, gt.y(), w_norm, gt.height())
                    if self.ui.pushButton_7 in self._ukuran_awal:
                        gb = self._ukuran_awal[self.ui.pushButton_7]
                        self.ui.pushButton_7.setGeometry(x_norm, gb.y(), w_norm, gb.height())

                self.tabel.resizeRowsToContents()
                return

            QApplication.processEvents()
            if central and central.layout() is None and self.screen():
                avail = self.screen().availableGeometry()
                tw, th = max(self.width(), avail.width()), max(self.height(), avail.height())
                if tw > central.width() and th > central.height():
                    central.resize(tw, th)

            lebar, tinggi = central.width(), central.height()
            kanan_nav = self._rapikan_navigasi_sidebar(True)
            self._rapikan_lbl_bmn(True)

            x_konten = kanan_nav + 20
            margin_kanan = 30
            w_konten = max(400, lebar - x_konten - margin_kanan)

            if self.ui.label_2 in self._ukuran_awal:
                g2 = self._ukuran_awal[self.ui.label_2]
                self._set_pos(self.ui.label_2, x_konten, g2.y(), max(g2.width(), 280), g2.height())

            y_filter, h_ctrl, x_cur = 92, 30, x_konten
            self._set_pos(self.ui.label_3, x_cur, y_filter, 48, h_ctrl, Qt.AlignLeft | Qt.AlignVCenter)
            x_cur += 54
            self._set_pos(self.ui.comboBox, x_cur, y_filter, 175, h_ctrl)
            x_cur += 191
            self._set_pos(self.ui.label_4, x_cur, y_filter, 52, h_ctrl, Qt.AlignLeft | Qt.AlignVCenter)
            x_cur += 58

            w_cari = 92
            x_cari = max(x_cur + 120, lebar - margin_kanan - w_cari)
            self._set_pos(self.ui.lineEdit, x_cur, y_filter, max(160, x_cari - x_cur - 12), h_ctrl)
            self._set_pos(self.ui.pushButton_6, x_cari, y_filter, w_cari, h_ctrl)

            if self.ui.label_5 in self._ukuran_awal:
                g5 = self._ukuran_awal[self.ui.label_5]
                self._set_pos(self.ui.label_5, x_konten, 136, max(g5.width(), 240), max(g5.height(), 22))

            y_tabel, h_btn, gap_btn = 166, 38, 15
            h_tabel = max(250, tinggi - y_tabel - h_btn - gap_btn - 35)
            self.ui.tableWidget.setGeometry(x_konten, y_tabel, w_konten, h_tabel)
            self.ui.pushButton_7.setGeometry(x_konten, y_tabel + h_tabel + gap_btn, w_konten, h_btn)
            self.tabel.resizeRowsToContents()
        finally:
            self._sedang_menyesuaikan = False

    def _load_filter_oki(self):
        self.cmb_oki.blockSignals(True)
        self.cmb_oki.clear()
        self.cmb_oki.addItem("Semua OKI", None)

        conn = cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT DISTINCT u.id_pengguna, COALESCE(u.nama_organisasi, u.nama) AS nama_oki
                FROM pengguna u
                JOIN pengajuan_peminjaman p ON p.id_oki = u.id_pengguna
                ORDER BY nama_oki ASC
            """)
            for id_oki, nama_oki in cursor.fetchall() or []:
                self.cmb_oki.addItem(str(nama_oki), id_oki)
        except Exception as e:
            QMessageBox.warning(self, "Gagal Memuat Filter", str(e))
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()
            self.cmb_oki.blockSignals(False)

    def load_data(self):
        id_oki = self.cmb_oki.currentData()
        keyword = self.inp_cari.text().strip()

        conn = cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            sql = """
                SELECT
                    p.id_pengajuan, COALESCE(u.nama_organisasi, u.nama), p.nama_kegiatan,
                    r.kode_ruang, r.nama_ruang, p.tanggal_mulai, p.tanggal_selesai,
                    CASE
                        WHEN (p.file_surat_pengajuan IS NOT NULL AND p.file_surat_pengajuan != '')
                             OR p.data_surat_pengajuan IS NOT NULL THEN 'Terlampir'
                        ELSE '-'
                    END,
                    p.status_pengajuan
                FROM pengajuan_peminjaman p
                JOIN ruang r ON p.id_ruang = r.id_ruang
                JOIN pengguna u ON p.id_oki = u.id_pengguna
                WHERE 1=1
            """
            params = []
            if id_oki:
                sql += " AND p.id_oki = %s"
                params.append(id_oki)
            if keyword:
                sql += """
                    AND (p.nama_kegiatan LIKE %s OR u.nama_organisasi LIKE %s
                         OR r.kode_ruang LIKE %s OR r.nama_ruang LIKE %s OR p.status_pengajuan LIKE %s)
                """
                params.extend([f"%{keyword}%"] * 5)

            sql += " ORDER BY p.id_pengajuan ASC"
            cursor.execute(sql, tuple(params))
            rows = cursor.fetchall() or []
        except Exception as e:
            return QMessageBox.warning(self, "Gagal Memuat Data", str(e))
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

        self.tabel.setUpdatesEnabled(False)
        self.tabel.setRowCount(len(rows))
        for r_idx, row in enumerate(rows):
            mulai, selesai = row[5], row[6]
            waktu = f"{mulai.strftime('%d-%m-%Y')}\n{mulai.strftime('%H:%M')} - {selesai.strftime('%H:%M')}" if mulai and selesai else "-"
            vals = [
                str(row[0]), str(row[1] or "-"), str(row[2] or "-"),
                f"{row[3] or '-'} - {row[4] or '-'}", waktu, str(row[7] or "-"), str(row[8] or "-")
            ]
            for c_idx, val in enumerate(vals):
                item = QTableWidgetItem(val)
                item.setData(Qt.UserRole, row[0])
                if c_idx in (0, 4, 5, 6):
                    item.setTextAlignment(Qt.AlignCenter)
                self.tabel.setItem(r_idx, c_idx, item)

        self.tabel.resizeRowsToContents()
        self.tabel.setUpdatesEnabled(True)

    def buka_dialog_verifikasi(self):
        row = self.tabel.currentRow()
        if row < 0:
            return QMessageBox.warning(self, "Pilih Pengajuan", "Pilih baris pengajuan terlebih dahulu.")

        item = self.tabel.item(row, 0)
        if not item:
            return

        try:
            from controller.dialog_verifikasi_pengajuan import DialogVerifikasiPengajuanController
            DialogVerifikasiPengajuanController(item.data(Qt.UserRole), self.user, parent=self).exec_()
            self._load_filter_oki()
            self.load_data()
        except Exception as e:
            QMessageBox.warning(self, "Gagal Membuka Detail", str(e))

    def _pindah_halaman(self, controller_baru):
        sedang_max = self.isMaximized()
        geo_norm = self.normalGeometry()
        self.win = controller_baru

        if sedang_max:
            self.win.showMaximized()
            for delay in (0, 80, 180):
                for method in ("_atur_responsif_max", "_sesuaikan_ukuran_window", "_perbarui_layout_tabel"):
                    if hasattr(self.win, method):
                        QTimer.singleShot(delay, getattr(self.win, method))
                        break
        else:
            if geo_norm.isValid() and not geo_norm.isEmpty():
                self.win.setGeometry(geo_norm)
            self.win.show()

        self.win.raise_()
        self.win.activateWindow()
        self.close()

    def _buka_halaman(self, controller_class):
        try:
            self._pindah_halaman(controller_class(self.user))
        except Exception as e:
            QMessageBox.warning(self, "Gagal Membuka Halaman", str(e))

    def buka_dashboard(self):
        from controller.dashboard_bmn import DashboardBMNController
        self._buka_halaman(DashboardBMNController)

    def buka_kelola_ruang(self):
        from controller.bmn_kelola_ruang import BmnKelolaRuangController
        self._buka_halaman(BmnKelolaRuangController)

    def buka_riwayat_bmn(self):
        from controller.bmn_riwayat_peminjaman import RiwayatPeminjamanBMNController
        self._buka_halaman(RiwayatPeminjamanBMNController)

    def buka_profil(self):
        from controller.bmn_lihat_profil import BmnLihatProfilController
        self._buka_halaman(BmnLihatProfilController)

    def logout(self):
        jawaban = QMessageBox.question(
            self, "Konfirmasi Logout", "Apakah Anda yakin ingin keluar dari sistem?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if jawaban == QMessageBox.Yes:
            from controller.login import LoginController
            self.win = LoginController()
            self.win.show()
            self.close()