from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from backend.database import get_connection
from backend.models import init_db
from backend.seed import seed_data
from analytics.analyzer import get_sales_summary

# Inisialisasi DB & Seed
init_db()
seed_data()

app = FastAPI(
    title="Erafone Smart Retail Enterprise API",
    description="Backend API resmi untuk sistem POS kasir, katalog display, inventaris, CRM member, dan analitik toko Erafone.",
    version="2.0.0",
)

# =============================================================================
# PYDANTIC SCHEMAS
# =============================================================================
class LoginRequest(BaseModel):
    username: str
    password: str

class RestockRequest(BaseModel):
    qty: int
    keterangan: Optional[str] = "Restock barang masuk"
    operator: Optional[str] = "Admin"

class ProductCreate(BaseModel):
    kode_sku: str
    nama_produk: str
    merek: str
    kategori: str
    harga_modal: int = 0
    harga: int
    diskon: int = 0
    stok: int = 0
    min_stok: int = 3
    spesifikasi: Optional[str] = "-"
    lokasi_rak: Optional[str] = "Rak Utama"
    garansi: Optional[str] = "1 Tahun Resmi"

class ProductUpdate(BaseModel):
    nama_produk: Optional[str] = None
    merek: Optional[str] = None
    kategori: Optional[str] = None
    harga_modal: Optional[int] = None
    harga: Optional[int] = None
    diskon: Optional[int] = None
    stok: Optional[int] = None
    min_stok: Optional[int] = None
    spesifikasi: Optional[str] = None
    lokasi_rak: Optional[str] = None
    garansi: Optional[str] = None

class CartItemPayload(BaseModel):
    product_id: int
    qty: int = 1
    diskon_persen: int = 0
    nomor_imei: Optional[str] = "-"

class TransactionCheckout(BaseModel):
    customer_nama: Optional[str] = "Pelanggan Umum"
    customer_telepon: Optional[str] = "-"
    items: List[CartItemPayload]
    voucher_kode: Optional[str] = ""
    metode_bayar: str
    nominal_diterima: int
    kasir: Optional[str] = "Kasir"
    catatan: Optional[str] = "Transaksi POS"

class MemberCreate(BaseModel):
    nama: str
    no_hp: str
    email: Optional[str] = ""
    tipe_member: Optional[str] = "Bronze"

class VoucherCreate(BaseModel):
    kode_voucher: str
    deskripsi: Optional[str] = ""
    tipe: str = "nominal"
    nilai: int
    min_belanja: int = 0
    kuota: int = 100
    berlaku_sampai: str

class VoucherVerifyRequest(BaseModel):
    kode: str
    subtotal: int

# =============================================================================
# ROOT & HEALTH CHECK
# =============================================================================
@app.get("/")
def read_root():
    return {
        "status": "online",
        "system": "Erafone Smart Retail Enterprise POS & Display API",
        "version": "2.0.0",
        "documentation": "/docs"
    }

@app.get("/api/health")
def health_check():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}

# =============================================================================
# AUTHENTICATION
# =============================================================================
@app.post("/api/auth/login")
def login(req: LoginRequest):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, username, role, nama_lengkap, no_hp, status FROM users WHERE username = ? AND password = ?", (req.username, req.password))
    row = c.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=401, detail="Username atau password tidak valid")
    user = dict(row)
    if user.get("status") == "Nonaktif":
        raise HTTPException(status_code=403, detail="Akun dinonaktifkan oleh administrator")
    return {"status": "success", "user": user}

# =============================================================================
# PRODUK & INVENTARIS
# =============================================================================
@app.get("/api/products")
def list_products(
    q: Optional[str] = None,
    kategori: Optional[str] = None,
    merek: Optional[str] = None,
    stok_status: Optional[str] = None
):
    conn = get_connection()
    c = conn.cursor()
    query = "SELECT * FROM products WHERE status = 'Aktif'"
    params = []

    if q:
        query += " AND (nama_produk LIKE ? OR merek LIKE ? OR kode_sku LIKE ?)"
        term = f"%{q}%"
        params.extend([term, term, term])

    if kategori and kategori != "Semua":
        query += " AND kategori = ?"
        params.append(kategori)

    if merek and merek != "Semua":
        query += " AND merek = ?"
        params.append(merek)

    if stok_status == "low":
        query += " AND stok <= min_stok"
    elif stok_status == "out":
        query += " AND stok = 0"

    query += " ORDER BY id DESC"
    c.execute(query, params)
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return {"count": len(rows), "products": rows}

@app.get("/api/products/{product_id}")
def get_product(product_id: int):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    row = c.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Produk tidak ditemukan")
    prod = dict(row)
    c.execute("SELECT nomor_imei, status FROM product_imei WHERE product_id = ?", (product_id,))
    prod["imei_list"] = [dict(r) for r in c.fetchall()]
    conn.close()
    return prod

@app.post("/api/products")
def create_product(p: ProductCreate):
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute("""
            INSERT INTO products (
                kode_sku, nama_produk, merek, kategori, harga_modal, harga, diskon,
                stok, min_stok, spesifikasi, lokasi_rak, garansi, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Aktif', ?)
        """, (
            p.kode_sku, p.nama_produk, p.merek, p.kategori, p.harga_modal, p.harga, p.diskon,
            p.stok, p.min_stok, p.spesifikasi, p.lokasi_rak, p.garansi,
            datetime.now().strftime("%Y-%m-%d %H:%M")
        ))
        pid = c.lastrowid
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=f"Gagal menambahkan produk: {str(e)}")
    conn.close()
    return {"status": "success", "product_id": pid}

@app.put("/api/products/{product_id}")
def update_product(product_id: int, p: ProductUpdate):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM products WHERE id = ?", (product_id,))
    if not c.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Produk tidak ditemukan")

    updates = []
    params = []
    for field, val in p.model_dump(exclude_unset=True).items():
        if val is not None:
            updates.append(f"{field} = ?")
            params.append(val)

    if updates:
        params.append(product_id)
        query = f"UPDATE products SET {', '.join(updates)} WHERE id = ?"
        c.execute(query, params)
        conn.commit()

    conn.close()
    return {"status": "success", "message": f"Produk ID #{product_id} berhasil diperbarui"}

@app.delete("/api/products/{product_id}")
def delete_product(product_id: int):
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE products SET status = 'Arsip' WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()
    return {"status": "success", "message": f"Produk ID #{product_id} diarsipkan"}

@app.post("/api/products/{product_id}/restock")
def restock_product(product_id: int, req: RestockRequest):
    if req.qty <= 0:
        raise HTTPException(status_code=400, detail="Jumlah restock harus lebih dari 0")
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT stok, nama_produk FROM products WHERE id = ?", (product_id,))
    row = c.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Produk tidak ditemukan")

    stok_awal = row[0]
    stok_baru = stok_awal + req.qty
    c.execute("UPDATE products SET stok = ? WHERE id = ?", (stok_baru, product_id))
    c.execute("""
        INSERT INTO stock_logs (product_id, tipe, qty_perubahan, stok_sebelum, stok_sesudah, keterangan, operator, tanggal)
        VALUES (?, 'Restock Masuk', ?, ?, ?, ?, ?, ?)
    """, (
        product_id, req.qty, stok_awal, stok_baru, req.keterangan, req.operator,
        datetime.now().strftime("%Y-%m-%d %H:%M")
    ))
    conn.commit()
    conn.close()
    return {
        "status": "success",
        "product_id": product_id,
        "stok_sebelum": stok_awal,
        "stok_sesudah": stok_baru
    }

# =============================================================================
# IMEI MANAGEMENT
# =============================================================================
@app.get("/api/products/{product_id}/imei")
def get_available_imei(product_id: int):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT nomor_imei, status, tanggal_masuk FROM product_imei WHERE product_id = ? AND status = 'Tersedia'", (product_id,))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return {"product_id": product_id, "available_count": len(rows), "imeis": rows}

@app.post("/api/products/{product_id}/imei")
def add_product_imei(product_id: int, nomor_imei: str):
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute("""
            INSERT INTO product_imei (product_id, nomor_imei, status, tanggal_masuk)
            VALUES (?, ?, 'Tersedia', ?)
        """, (product_id, nomor_imei.strip(), datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=f"Nomor IMEI sudah terdaftar atau tidak valid: {str(e)}")
    conn.close()
    return {"status": "success", "nomor_imei": nomor_imei}

# =============================================================================
# TRANSAKSI POS & CHECKOUT
# =============================================================================
@app.get("/api/transactions")
def list_transactions(
    q: Optional[str] = None,
    kasir: Optional[str] = None,
    metode_bayar: Optional[str] = None,
    limit: int = 50
):
    conn = get_connection()
    c = conn.cursor()
    query = "SELECT * FROM transactions WHERE 1=1"
    params = []

    if q:
        query += " AND (no_invoice LIKE ? OR customer_nama LIKE ? OR kasir LIKE ?)"
        term = f"%{q}%"
        params.extend([term, term, term])

    if kasir and kasir != "Semua":
        query += " AND kasir = ?"
        params.append(kasir)

    if metode_bayar and metode_bayar != "Semua":
        query += " AND metode_bayar = ?"
        params.append(metode_bayar)

    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)

    c.execute(query, params)
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return {"count": len(rows), "transactions": rows}

@app.get("/api/transactions/{transaction_id}")
def get_transaction_detail(transaction_id: int):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM transactions WHERE id = ?", (transaction_id,))
    t_row = c.fetchone()
    if not t_row:
        conn.close()
        raise HTTPException(status_code=404, detail="Transaksi tidak ditemukan")
    trx = dict(t_row)
    c.execute("SELECT * FROM transaction_items WHERE transaction_id = ?", (transaction_id,))
    trx["items"] = [dict(r) for r in c.fetchall()]
    conn.close()
    return trx

@app.post("/api/transactions")
def checkout_pos(checkout: TransactionCheckout):
    if not checkout.items:
        raise HTTPException(status_code=400, detail="Keranjang belanja kosong")

    conn = get_connection()
    c = conn.cursor()

    subtotal = 0
    total_diskon_produk = 0
    total_qty = 0
    resolved_items = []

    # Validasi stok & harga item
    for item in checkout.items:
        c.execute("SELECT id, nama_produk, merek, kategori, harga, diskon, stok FROM products WHERE id = ?", (item.product_id,))
        p_row = c.fetchone()
        if not p_row:
            conn.close()
            raise HTTPException(status_code=400, detail=f"Produk ID #{item.product_id} tidak valid")

        p = dict(p_row)
        if item.qty > p["stok"]:
            conn.close()
            raise HTTPException(status_code=400, detail=f"Stok '{p['nama_produk']}' tidak mencukupi (Tersedia: {p['stok']})")

        harga_satuan = p["harga"]
        diskon_persen = max(p["diskon"], item.diskon_persen)
        potongan_satuan = int(harga_satuan * diskon_persen / 100)
        harga_akhir = harga_satuan - potongan_satuan
        subtot = harga_akhir * item.qty

        subtotal += harga_satuan * item.qty
        total_diskon_produk += potongan_satuan * item.qty
        total_qty += item.qty

        resolved_items.append({
            "product_id": p["id"],
            "nama_produk": p["nama_produk"],
            "merek": p["merek"],
            "kategori": p["kategori"],
            "harga_satuan": harga_satuan,
            "diskon_persen": diskon_persen,
            "harga_akhir": harga_akhir,
            "qty": item.qty,
            "subtotal": subtot,
            "nomor_imei": item.nomor_imei or "-"
        })

    # Validasi kupon voucher jika ada
    voucher_nominal = 0
    if checkout.voucher_kode:
        c.execute("SELECT * FROM vouchers WHERE kode_voucher = ? AND status = 'Aktif'", (checkout.voucher_kode.upper(),))
        v_row = c.fetchone()
        if v_row:
            v = dict(v_row)
            if subtotal >= v["min_belanja"] and v["terpakai"] < v["kuota"]:
                if v["tipe"] == "persen":
                    voucher_nominal = int((subtotal - total_diskon_produk) * v["nilai"] / 100)
                else:
                    voucher_nominal = v["nilai"]
                c.execute("UPDATE vouchers SET terpakai = terpakai + 1 WHERE id = ?", (v["id"],))

    total_diskon_keseluruhan = total_diskon_produk + voucher_nominal
    total_tagihan = max(0, subtotal - total_diskon_keseluruhan)

    if checkout.nominal_diterima < total_tagihan:
        conn.close()
        raise HTTPException(status_code=400, detail="Nominal pembayaran kurang dari total tagihan")

    kembalian = checkout.nominal_diterima - total_tagihan
    now_dt = datetime.now()
    now_str = now_dt.strftime("%Y-%m-%d %H:%M")
    no_invoice = f"INV/{now_dt.strftime('%Y%m%d')}/ERF-{int(now_dt.timestamp()) % 10000:04d}"

    # Cari customer jika ada
    customer_id = None
    if checkout.customer_telepon and checkout.customer_telepon != "-":
        c.execute("SELECT id, poin FROM members WHERE no_hp = ?", (checkout.customer_telepon,))
        m_row = c.fetchone()
        if m_row:
            customer_id = m_row[0]
            poin_baru = int(total_tagihan / 100000)  # 1 poin per 100rb
            c.execute("UPDATE members SET poin = poin + ?, total_belanja = total_belanja + ? WHERE id = ?", (poin_baru, total_tagihan, customer_id))

    # Simpan transaksi utama
    first_pid = resolved_items[0]["product_id"] if resolved_items else 0
    first_imei = resolved_items[0]["nomor_imei"] if resolved_items else "-"

    c.execute("""
        INSERT INTO transactions (
            no_invoice, customer_id, customer_nama, customer_telepon, total_item, subtotal,
            diskon_nominal, voucher_kode, voucher_nominal, pajak_ppn, total_harga,
            metode_bayar, nominal_diterima, kembalian, kasir, catatan, status, tanggal,
            product_id, qty, imei
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, ?, 'Selesai', ?, ?, ?, ?)
    """, (
        no_invoice, customer_id, checkout.customer_nama, checkout.customer_telepon,
        total_qty, subtotal, total_diskon_keseluruhan, checkout.voucher_kode.upper(), voucher_nominal,
        total_tagihan, checkout.metode_bayar, checkout.nominal_diterima, kembalian,
        checkout.kasir, checkout.catatan, now_str, first_pid, total_qty, first_imei
    ))
    trx_id = c.lastrowid

    # Simpan item transaksi, potong stok, update IMEI
    for it in resolved_items:
        c.execute("""
            INSERT INTO transaction_items (
                transaction_id, product_id, nama_produk, merek, kategori,
                harga_satuan, diskon_persen, harga_akhir, qty, subtotal, nomor_imei
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            trx_id, it["product_id"], it["nama_produk"], it["merek"], it["kategori"],
            it["harga_satuan"], it["diskon_persen"], it["harga_akhir"], it["qty"], it["subtotal"], it["nomor_imei"]
        ))

        # Potong stok produk
        c.execute("UPDATE products SET stok = MAX(0, stok - ?) WHERE id = ?", (it["qty"], it["product_id"]))

        # Catat stock_logs
        c.execute("SELECT stok FROM products WHERE id = ?", (it["product_id"],))
        s_now = c.fetchone()[0]
        c.execute("""
            INSERT INTO stock_logs (product_id, tipe, qty_perubahan, stok_sebelum, stok_sesudah, keterangan, operator, tanggal)
            VALUES (?, 'Penjualan POS', ?, ?, ?, ?, ?, ?)
        """, (
            it["product_id"], -it["qty"], s_now + it["qty"], s_now,
            f"Faktur {no_invoice}", checkout.kasir, now_str
        ))

        # Update status IMEI jika ada
        if it["nomor_imei"] and it["nomor_imei"] != "-":
            c.execute("""
                UPDATE product_imei 
                SET status = 'Terjual', tanggal_keluar = ?
                WHERE nomor_imei = ?
            """, (now_str, it["nomor_imei"]))

    conn.commit()
    conn.close()

    return {
        "status": "success",
        "transaction_id": trx_id,
        "no_invoice": no_invoice,
        "total_tagihan": total_tagihan,
        "kembalian": kembalian,
        "tanggal": now_str
    }

# =============================================================================
# MEMBER CRM & VOUCHERS
# =============================================================================
@app.get("/api/members")
def list_members(q: Optional[str] = None):
    conn = get_connection()
    c = conn.cursor()
    if q:
        term = f"%{q}%"
        c.execute("SELECT * FROM members WHERE nama LIKE ? OR no_hp LIKE ? OR kode_member LIKE ?", (term, term, term))
    else:
        c.execute("SELECT * FROM members ORDER BY id DESC")
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return {"count": len(rows), "members": rows}

@app.post("/api/members")
def create_member(m: MemberCreate):
    conn = get_connection()
    c = conn.cursor()
    kode_member = f"MBR-{int(datetime.now().timestamp()) % 100000:05d}"
    try:
        c.execute("""
            INSERT INTO members (kode_member, nama, no_hp, email, poin, tipe_member, total_belanja, created_at)
            VALUES (?, ?, ?, ?, 0, ?, 0, ?)
        """, (kode_member, m.nama, m.no_hp, m.email, m.tipe_member, datetime.now().strftime("%Y-%m-%d %H:%M")))
        mid = c.lastrowid
        conn.commit()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=400, detail=f"Nomor HP atau kode sudah terdaftar: {str(e)}")
    conn.close()
    return {"status": "success", "member_id": mid, "kode_member": kode_member}

@app.get("/api/vouchers")
def list_vouchers():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM vouchers WHERE status = 'Aktif'")
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return {"count": len(rows), "vouchers": rows}

@app.post("/api/vouchers/verify")
def verify_voucher(req: VoucherVerifyRequest):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM vouchers WHERE kode_voucher = ? AND status = 'Aktif'", (req.kode.upper().strip(),))
    row = c.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Kode kupon voucher tidak ditemukan atau tidak aktif")
    v = dict(row)
    if req.subtotal < v["min_belanja"]:
        raise HTTPException(
            status_code=400,
            detail=f"Minimal belanja untuk kupon ini adalah Rp {v['min_belanja']:,}".replace(",", ".")
        )
    if v["terpakai"] >= v["kuota"]:
        raise HTTPException(status_code=400, detail="Kuota voucher sudah habis")

    potongan = int(req.subtotal * v["nilai"] / 100) if v["tipe"] == "persen" else v["nilai"]
    return {
        "status": "valid",
        "kode": v["kode_voucher"],
        "tipe": v["tipe"],
        "nilai": v["nilai"],
        "potongan_nominal": potongan,
        "deskripsi": v["deskripsi"]
    }

# =============================================================================
# ANALYTICS & STORE SETTINGS
# =============================================================================
@app.get("/api/analytics/summary")
def get_analytics():
    return get_sales_summary()

@app.get("/api/store/settings")
def get_store_settings():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM store_settings LIMIT 1")
    row = c.fetchone()
    conn.close()
    return dict(row) if row else {}
