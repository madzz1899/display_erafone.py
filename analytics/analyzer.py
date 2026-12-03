import pandas as pd
from backend.database import get_connection

def format_rupiah(angka):
    try:
        val = int(angka)
        return f"Rp {val:,.0f}".replace(",", ".")
    except Exception:
        return "Rp 0"

def get_sales_summary():
    default_summary = {
        "total_revenue": 0,
        "gross_revenue": 0,
        "total_profit": 0,
        "profit_margin": 0.0,
        "total_discount": 0,
        "total_qty": 0,
        "total_trx": 0,
        "aov": 0,
        "top_product": "Belum ada data",
        "top_products_list": [],
        "revenue_by_brand": [],
        "sales_by_category": [],
        "sales_by_payment": [],
        "daily_trends": [],
        "low_stock_products": [],
        "cashier_performance": [],
    }

    try:
        conn = get_connection()

        # 1. Cek produk dengan stok menipis (Stok <= min_stok)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, kode_sku, nama_produk, merek, kategori, stok, min_stok, lokasi_rak
            FROM products
            WHERE stok <= min_stok AND status = 'Aktif'
            ORDER BY stok ASC
        """)
        low_stock_rows = cursor.fetchall()
        low_stock_products = [dict(r) for r in low_stock_rows]

        # 2. Query transaksi utama
        df_trx = pd.read_sql_query("SELECT * FROM transactions WHERE status = 'Selesai' OR status IS NULL", conn)

        # 3. Query item transaksi (jika ada, gabungkan untuk analisis produk per item)
        cursor.execute("SELECT COUNT(*) FROM transaction_items")
        has_items = cursor.fetchone()[0] > 0

        if has_items:
            items_query = """
                SELECT 
                    ti.id as item_id,
                    ti.transaction_id,
                    ti.product_id,
                    ti.nama_produk,
                    COALESCE(ti.merek, p.merek, 'Lainnya') as merek,
                    COALESCE(ti.kategori, p.kategori, 'Umum') as kategori,
                    ti.qty,
                    ti.harga_satuan,
                    ti.diskon_persen,
                    ti.harga_akhir,
                    ti.subtotal,
                    COALESCE(p.harga_modal, 0) as harga_modal,
                    t.tanggal,
                    t.metode_bayar,
                    t.kasir,
                    t.no_invoice
                FROM transaction_items ti
                JOIN transactions t ON ti.transaction_id = t.id
                LEFT JOIN products p ON ti.product_id = p.id
                WHERE t.status = 'Selesai' OR t.status IS NULL
            """
            df_items = pd.read_sql_query(items_query, conn)
        else:
            legacy_query = """
                SELECT 
                    t.id as transaction_id,
                    t.product_id,
                    p.nama_produk,
                    p.merek,
                    p.kategori,
                    t.qty,
                    p.harga as harga_satuan,
                    p.diskon as diskon_persen,
                    t.total_harga as subtotal,
                    COALESCE(p.harga_modal, 0) as harga_modal,
                    t.tanggal,
                    t.metode_bayar,
                    t.kasir,
                    t.diskon_nominal,
                    t.total_harga
                FROM transactions t
                JOIN products p ON t.product_id = p.id
                WHERE t.status = 'Selesai' OR t.status IS NULL
            """
            df_items = pd.read_sql_query(legacy_query, conn)

        conn.close()

        if df_trx.empty and df_items.empty:
            default_summary["low_stock_products"] = low_stock_products
            return default_summary

        # Metrik Finansial Utama
        total_revenue = int(df_trx["total_harga"].sum()) if not df_trx.empty else int(df_items["subtotal"].sum())
        total_discount = int(df_trx["diskon_nominal"].sum()) if not df_trx.empty else 0
        total_trx = int(len(df_trx)) if not df_trx.empty else int(df_items["transaction_id"].nunique())
        total_qty = int(df_items["qty"].sum()) if not df_items.empty else 0
        aov = int(total_revenue / total_trx) if total_trx > 0 else 0

        # Hitung HPP dan Laba Kotor
        if not df_items.empty and "harga_modal" in df_items.columns:
            df_items["modal_total"] = df_items["harga_modal"] * df_items["qty"]
            total_modal = int(df_items["modal_total"].sum())
            total_profit = max(0, total_revenue - total_modal)
            profit_margin = round((total_profit / total_revenue * 100), 1) if total_revenue > 0 else 0.0
        else:
            total_profit = int(total_revenue * 0.15)  # Estimasi jika HPP belum lengkap
            profit_margin = 15.0

        gross_revenue = total_revenue + total_discount

        # Top Produk
        top_product = "-"
        top_products_list = []
        if not df_items.empty and "nama_produk" in df_items.columns:
            prod_grp = (
                df_items.groupby("nama_produk", as_index=False)
                .agg({"qty": "sum", "subtotal": "sum"})
                .sort_values(by="subtotal", ascending=False)
            )
            if not prod_grp.empty:
                top_product = str(prod_grp.iloc[0]["nama_produk"])
                top_products_list = prod_grp.head(5).to_dict(orient="records")

        # Revenue per Merek / Brand
        revenue_by_brand = []
        if not df_items.empty and "merek" in df_items.columns:
            brand_grp = (
                df_items.groupby("merek", as_index=False)
                .agg({"qty": "sum", "subtotal": "sum"})
                .sort_values(by="subtotal", ascending=False)
            )
            total_brand_rev = brand_grp["subtotal"].sum()
            brand_grp["persen"] = brand_grp["subtotal"].apply(
                lambda x: round((x / total_brand_rev * 100), 1) if total_brand_rev > 0 else 0
            )
            revenue_by_brand = brand_grp.to_dict(orient="records")

        # Penjualan per Kategori
        sales_by_category = []
        if not df_items.empty and "kategori" in df_items.columns:
            cat_grp = (
                df_items.groupby("kategori", as_index=False)
                .agg({"qty": "sum", "subtotal": "sum"})
                .sort_values(by="subtotal", ascending=False)
            )
            total_cat_rev = cat_grp["subtotal"].sum()
            cat_grp["persen"] = cat_grp["subtotal"].apply(
                lambda x: round((x / total_cat_rev * 100), 1) if total_cat_rev > 0 else 0
            )
            sales_by_category = cat_grp.to_dict(orient="records")

        # Penjualan per Metode Pembayaran
        sales_by_payment = []
        if not df_trx.empty and "metode_bayar" in df_trx.columns:
            pay_grp = (
                df_trx.groupby("metode_bayar", as_index=False)
                .agg({"id": "count", "total_harga": "sum"})
                .rename(columns={"id": "jumlah_trx"})
                .sort_values(by="total_harga", ascending=False)
            )
            total_pay_rev = pay_grp["total_harga"].sum()
            pay_grp["persen"] = pay_grp["total_harga"].apply(
                lambda x: round((x / total_pay_rev * 100), 1) if total_pay_rev > 0 else 0
            )
            sales_by_payment = pay_grp.to_dict(orient="records")

        # Performa Kasir
        cashier_performance = []
        if not df_trx.empty and "kasir" in df_trx.columns:
            cashier_grp = (
                df_trx.groupby("kasir", as_index=False)
                .agg({"id": "count", "total_harga": "sum"})
                .rename(columns={"id": "jumlah_trx", "total_harga": "omzet"})
                .sort_values(by="omzet", ascending=False)
            )
            cashier_performance = cashier_grp.to_dict(orient="records")

        # Tren Harian
        daily_trends = []
        if not df_trx.empty and "tanggal" in df_trx.columns:
            try:
                df_trx["tgl_only"] = df_trx["tanggal"].str.slice(0, 10)
                daily_grp = (
                    df_trx.groupby("tgl_only", as_index=False)
                    .agg({"id": "count", "total_harga": "sum"})
                    .rename(columns={"id": "trx_count", "total_harga": "omzet", "tgl_only": "tanggal"})
                    .sort_values(by="tanggal", ascending=True)
                )
                daily_trends = daily_grp.to_dict(orient="records")
            except Exception:
                pass

        return {
            "total_revenue": total_revenue,
            "gross_revenue": gross_revenue,
            "total_profit": total_profit,
            "profit_margin": profit_margin,
            "total_discount": total_discount,
            "total_qty": total_qty,
            "total_trx": total_trx,
            "aov": aov,
            "top_product": top_product,
            "top_products_list": top_products_list,
            "revenue_by_brand": revenue_by_brand,
            "sales_by_category": sales_by_category,
            "sales_by_payment": sales_by_payment,
            "daily_trends": daily_trends,
            "low_stock_products": low_stock_products,
            "cashier_performance": cashier_performance,
        }

    except Exception as e:
        print(f"Info Analytics Error: {e}")
        return default_summary
