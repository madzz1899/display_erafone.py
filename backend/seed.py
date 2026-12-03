from datetime import datetime, timedelta
from backend.database import get_connection

def seed_data():
    conn = get_connection()
    cursor = conn.cursor()

    # 1. Seed Store Settings
    cursor.execute("SELECT COUNT(*) FROM store_settings")
    if cursor.fetchone()[0] == 0:
        cursor.execute("""
            INSERT INTO store_settings (nama_toko, cabang, alamat, no_telepon, footer_struk, qris_merchant_name, ppn_persen)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            "ERAFONE MEGASTORE",
            "Mall Kelapa Gading 3",
            "Jl. Boulevard Raya Blok M Lt. GF-22, Kelapa Gading, Jakarta Utara",
            "(021) 4585-3000",
            "Terima kasih telah berbelanja di Erafone Megastore!\nBarang 100% Original bergaransi resmi TAM / iBox / SEIN.\nSimpan struk digital & fisik ini sebagai bukti klaim garansi.",
            "ERAFONE OFFICIAL STORE - MKG3",
            0
        ))

    # 2. Seed Data Akun Login (Admin, Kasir, Manager)
    sample_users = [
        ("admin", "admin123", "admin", "Administrator Toko", "081299990001", "Aktif", "2026-01-01 08:00"),
        ("manager", "manager123", "admin", "Bambang Wijaya (Store Manager)", "081299990002", "Aktif", "2026-01-01 08:00"),
        ("kasir", "kasir123", "kasir", "Rian Ardiansyah (Kasir)", "081299990003", "Aktif", "2026-01-01 08:00"),
        ("kasir2", "kasir123", "kasir", "Dewi Sartika (Kasir)", "081299990004", "Aktif", "2026-01-01 08:00"),
    ]
    for u in sample_users:
        cursor.execute("SELECT id FROM users WHERE username = ?", (u[0],))
        if not cursor.fetchone():
            cursor.execute("""
                INSERT INTO users (username, password, role, nama_lengkap, no_hp, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, u)

    # Catatan: Master Produk TIDAK di-seed via kode/file agar Admin dapat menambahkan secara manual!

    # 3. Seed Data Member / Customer CRM
    sample_members = [
        ("MBR-001", "Andi Pratama", "081234567890", "andi.pratama@gmail.com", 250, "Gold", 35000000, "2026-02-15 11:20"),
        ("MBR-002", "Budi Santoso", "081987654321", "budi.santoso@yahoo.com", 580, "Platinum", 68000000, "2026-01-10 14:15"),
        ("MBR-003", "Siti Rahmawati", "085612349876", "siti.rahma@gmail.com", 90, "Silver", 12500000, "2026-04-20 16:45"),
        ("MBR-004", "Dedi Kurniawan", "081345671122", "dedi.kurnia@outlook.com", 20, "Bronze", 2499000, "2026-08-05 09:30"),
    ]
    for m in sample_members:
        cursor.execute("SELECT id FROM members WHERE kode_member = ? OR no_hp = ?", (m[0], m[2]))
        if not cursor.fetchone():
            cursor.execute("""
                INSERT INTO members (kode_member, nama, no_hp, email, poin, tipe_member, total_belanja, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, m)

    # 4. Seed Kupon / Voucher Diskon
    sample_vouchers = [
        ("ERAFONEHEMAT", "Potongan Langsung Rp 150.000 (Min. Belanja Rp 2.000.000)", "nominal", 150000, 2000000, 50, 12, "2026-12-31", "Aktif"),
        ("MEGASALE10", "Diskon Spesial 10% (Min. Belanja Rp 5.000.000)", "persen", 10, 5000000, 30, 8, "2026-12-31", "Aktif"),
        ("GADGETFEST50", "Cashback Ekstra Rp 50.000 (Min. Belanja Rp 500.000)", "nominal", 50000, 500000, 100, 35, "2026-12-31", "Aktif"),
        ("GAJIANPROMO", "Promo Gajian Diskon 5% (Min. Belanja Rp 1.000.000)", "persen", 5, 1000000, 50, 21, "2026-12-31", "Aktif"),
    ]
    for v in sample_vouchers:
        cursor.execute("SELECT id FROM vouchers WHERE kode_voucher = ?", (v[0],))
        if not cursor.fetchone():
            cursor.execute("""
                INSERT INTO vouchers (kode_voucher, deskripsi, tipe, nilai, min_belanja, kuota, terpakai, berlaku_sampai, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, v)

    conn.commit()
    conn.close()
