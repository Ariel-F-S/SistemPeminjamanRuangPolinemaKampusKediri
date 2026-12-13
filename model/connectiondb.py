import time
import mysql.connector

_last_sync_status = 0


def get_db_connection():
    global _last_sync_status
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="uas_pbo",
        use_pure=True
    )

    sekarang = time.time()
    if sekarang - _last_sync_status >= 5:
        _last_sync_status = sekarang
        cursor = None
        try:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE pengajuan_peminjaman
                SET status_pengajuan = 'Selesai'
                WHERE status_pengajuan = 'Disetujui'
                  AND tanggal_selesai < NOW()
            """)
            conn.commit()
        except Exception:
            pass
        finally:
            if cursor:
                cursor.close()

    return conn