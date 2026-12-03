from backend.database import get_connection

def add_column_if_not_exists(cursor, table_name, column_name, column_def):
    cursor.execute(f"PRAGMA table_info({table_name})")
    cols = [row[1] for row in cursor.fetchall()]
    if column_name not in cols:
        cursor.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_def}")

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # 1. Tabel Users
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            nama_lengkap TEXT NOT NULL,
            no_hp TEXT DEFAULT '',
            status TEXT DEFAULT 'Aktif',
            created_at TEXT
        )
    """)
    add_column_if_not_exists(cursor, "users", "no_hp", "TEXT DEFAULT ''")
    add_column_if_not_exists(cursor, "users", "status", "TEXT DEFAULT 'Aktif'")
    add_column_if_not_exists(cursor, "users", "created_at", "TEXT")

    # 2. Tabel Products
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kode_sku TEXT UNIQUE,
            nama_produk TEXT NOT NULL,
            merek TEXT NOT NULL,
            kategori TEXT NOT NULL,
            harga_modal INTEGER NOT NULL DEFAULT 0,
            harga INTEGER NOT NULL,
            diskon INTEGER NOT NULL DEFAULT 0,
            stok INTEGER NOT NULL DEFAULT 0,
            min_stok INTEGER NOT NULL DEFAULT 3,
            spesifikasi TEXT,
            lokasi_rak TEXT,
            garansi TEXT DEFAULT '1 Tahun Resmi TAM/iBox',
            gambar TEXT DEFAULT '',
            status TEXT DEFAULT 'Aktif',
            created_at TEXT
        )
    """)
    add_column_if_not_exists(cursor, "products", "kode_sku", "TEXT")
    add_column_if_not_exists(cursor, "products", "harga_modal", "INTEGER NOT NULL DEFAULT 0")
    add_column_if_not_exists(cursor, "products", "min_stok", "INTEGER NOT NULL DEFAULT 3")
    add_column_if_not_exists(cursor, "products", "garansi", "TEXT DEFAULT '1 Tahun Resmi TAM/iBox'")
    add_column_if_not_exists(cursor, "products", "gambar", "TEXT DEFAULT ''")
    add_column_if_not_exists(cursor, "products", "status", "TEXT DEFAULT 'Aktif'")
    add_column_if_not_exists(cursor, "products", "created_at", "TEXT")

    # 3. Tabel Product IMEI
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS product_imei (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            nomor_imei TEXT UNIQUE NOT NULL,
            status TEXT DEFAULT 'Tersedia',
            tanggal_masuk TEXT,
            tanggal_keluar TEXT,
            FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE CASCADE
        )
    """)
    add_column_if_not_exists(cursor, "product_imei", "tanggal_masuk", "TEXT")
    add_column_if_not_exists(cursor, "product_imei", "tanggal_keluar", "TEXT")

    # 4. Tabel Transactions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            no_invoice TEXT UNIQUE,
            customer_id INTEGER,
            customer_nama TEXT DEFAULT 'Pelanggan Umum',
            customer_telepon TEXT DEFAULT '-',
            total_item INTEGER NOT NULL DEFAULT 1,
            subtotal INTEGER NOT NULL DEFAULT 0,
            diskon_nominal INTEGER NOT NULL DEFAULT 0,
            voucher_kode TEXT DEFAULT '',
            voucher_nominal INTEGER DEFAULT 0,
            pajak_ppn INTEGER DEFAULT 0,
            total_harga INTEGER NOT NULL,
            metode_bayar TEXT NOT NULL,
            nominal_diterima INTEGER DEFAULT 0,
            kembalian INTEGER DEFAULT 0,
            kasir TEXT DEFAULT 'Kasir',
            catatan TEXT DEFAULT '-',
            status TEXT DEFAULT 'Selesai',
            tanggal TEXT NOT NULL,
            product_id INTEGER DEFAULT 0,
            qty INTEGER DEFAULT 1,
            imei TEXT DEFAULT '-'
        )
    """)
    add_column_if_not_exists(cursor, "transactions", "no_invoice", "TEXT")
    add_column_if_not_exists(cursor, "transactions", "customer_id", "INTEGER")
    add_column_if_not_exists(cursor, "transactions", "customer_nama", "TEXT DEFAULT 'Pelanggan Umum'")
    add_column_if_not_exists(cursor, "transactions", "customer_telepon", "TEXT DEFAULT '-'")
    add_column_if_not_exists(cursor, "transactions", "total_item", "INTEGER NOT NULL DEFAULT 1")
    add_column_if_not_exists(cursor, "transactions", "subtotal", "INTEGER NOT NULL DEFAULT 0")
    add_column_if_not_exists(cursor, "transactions", "voucher_kode", "TEXT DEFAULT ''")
    add_column_if_not_exists(cursor, "transactions", "voucher_nominal", "INTEGER DEFAULT 0")
    add_column_if_not_exists(cursor, "transactions", "pajak_ppn", "INTEGER DEFAULT 0")
    add_column_if_not_exists(cursor, "transactions", "nominal_diterima", "INTEGER DEFAULT 0")
    add_column_if_not_exists(cursor, "transactions", "kembalian", "INTEGER DEFAULT 0")
    add_column_if_not_exists(cursor, "transactions", "catatan", "TEXT DEFAULT '-'")
    add_column_if_not_exists(cursor, "transactions", "status", "TEXT DEFAULT 'Selesai'")
    add_column_if_not_exists(cursor, "transactions", "product_id", "INTEGER DEFAULT 0")
    add_column_if_not_exists(cursor, "transactions", "qty", "INTEGER DEFAULT 1")
    add_column_if_not_exists(cursor, "transactions", "imei", "TEXT DEFAULT '-'")

    # 5. Tabel Transaction Items (Multi-item shopping cart transactions)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transaction_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            nama_produk TEXT NOT NULL,
            merek TEXT DEFAULT '',
            kategori TEXT DEFAULT '',
            harga_satuan INTEGER NOT NULL,
            diskon_persen INTEGER DEFAULT 0,
            harga_akhir INTEGER NOT NULL,
            qty INTEGER NOT NULL DEFAULT 1,
            subtotal INTEGER NOT NULL,
            nomor_imei TEXT DEFAULT '-',
            FOREIGN KEY (transaction_id) REFERENCES transactions (id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    """)
    add_column_if_not_exists(cursor, "transaction_items", "merek", "TEXT DEFAULT ''")
    add_column_if_not_exists(cursor, "transaction_items", "harga_satuan", "INTEGER DEFAULT 0")
    add_column_if_not_exists(cursor, "transaction_items", "diskon_persen", "INTEGER DEFAULT 0")
    add_column_if_not_exists(cursor, "transaction_items", "harga_akhir", "INTEGER DEFAULT 0")

    # 6. Tabel Members (Loyalty Customer)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kode_member TEXT UNIQUE NOT NULL,
            nama TEXT NOT NULL,
            no_hp TEXT UNIQUE NOT NULL,
            email TEXT DEFAULT '',
            poin INTEGER DEFAULT 0,
            tipe_member TEXT DEFAULT 'Bronze',
            total_belanja INTEGER DEFAULT 0,
            created_at TEXT
        )
    """)

    # 7. Tabel Vouchers (Kupon Diskon Promo)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vouchers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kode_voucher TEXT UNIQUE NOT NULL,
            deskripsi TEXT DEFAULT '',
            tipe TEXT DEFAULT 'nominal',
            nilai INTEGER NOT NULL,
            min_belanja INTEGER DEFAULT 0,
            kuota INTEGER DEFAULT 100,
            terpakai INTEGER DEFAULT 0,
            berlaku_sampai TEXT,
            status TEXT DEFAULT 'Aktif'
        )
    """)

    # 8. Tabel Stock Logs (Kartu Stok & Audit Inventaris)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            tipe TEXT NOT NULL,
            qty_perubahan INTEGER NOT NULL,
            stok_sebelum INTEGER NOT NULL,
            stok_sesudah INTEGER NOT NULL,
            keterangan TEXT,
            operator TEXT DEFAULT 'Sistem',
            tanggal TEXT NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE CASCADE
        )
    """)

    # 9. Tabel Store Settings
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS store_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama_toko TEXT NOT NULL DEFAULT 'ERAFONE MEGASTORE',
            cabang TEXT NOT NULL DEFAULT 'Mall Kelapa Gading 3',
            alamat TEXT NOT NULL DEFAULT 'Jl. Boulevard Raya Blok M Lt. GF-22, Jakarta Utara',
            no_telepon TEXT NOT NULL DEFAULT '(021) 4585-3000',
            footer_struk TEXT NOT NULL DEFAULT 'Terima kasih telah berbelanja di Erafone! Simpan struk ini sebagai bukti garansi resmi.',
            qris_merchant_name TEXT NOT NULL DEFAULT 'ERAFONE OFFICIAL STORE',
            ppn_persen INTEGER NOT NULL DEFAULT 0
        )
    """)

    conn.commit()
    conn.close()
