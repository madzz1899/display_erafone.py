import csv
import os
import shutil
import time
import flet as ft
from datetime import datetime, timedelta
from backend.database import get_connection
from analytics.analyzer import get_sales_summary
from frontend.components.product_card import format_rupiah, get_product_icon

# Directory penyimpanan file upload foto produk
UPLOAD_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "uploads", "products"))
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Compatibility shims for Flet versions
if not hasattr(ft, "ElevatedButton") and hasattr(ft, "FilledButton"):
    ft.ElevatedButton = ft.FilledButton
if not hasattr(ft.border, "all") and hasattr(ft, "Border") and hasattr(ft.Border, "all"):
    ft.border.all = ft.Border.all
if not hasattr(ft, "ImageFit") and hasattr(ft, "BoxFit"):
    ft.ImageFit = ft.BoxFit

def choose_image_file():
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes('-topmost', True)
        file_path = filedialog.askopenfilename(
            title="Pilih File Foto Produk",
            filetypes=[
                ("File Gambar (*.jpg;*.jpeg;*.png;*.webp;*.gif)", "*.jpg;*.jpeg;*.png;*.webp;*.gif"),
                ("Semua File (*.*)", "*.*")
            ]
        )
        root.destroy()
        return file_path
    except Exception as ex:
        print(f"Error opening native file dialog: {ex}")
        return ""

def create_admin_view(page: ft.Page, on_inventory_change=None, on_view_receipt=None):
    is_desktop_view = [True]

    # =========================================================================
    # STATE FILTER & SELEKSI ADMIN
    # =========================================================================
    selected_time_filter = ["Semua"]
    selected_inv_cat = ["Semua"]
    selected_inv_stok = ["Semua"]
    selected_mobile_crm_tab = ["member"]
    selected_mobile_settings_tab = ["staff"]

    def show_toast(msg: str, color=ft.Colors.GREEN_700):
        try:
            page.show_dialog(ft.SnackBar(content=ft.Text(msg, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD), bgcolor=color, duration=2500))
            page.update()
        except Exception:
            pass

    # =========================================================================
    # KOMPONEN TAB 1: DASHBOARD & ANALITIK PANDAS
    # =========================================================================
    kpi_cards_grid = ft.Row(wrap=True, spacing=14)
    kpi_dashboard_mobile_grid = ft.Column(spacing=10)
    low_stock_banner = ft.Container(visible=False)

    brand_bars_column = ft.Column(spacing=8)
    category_bars_column = ft.Column(spacing=8)
    payment_bars_column = ft.Column(spacing=8)
    top_products_column = ft.Column(spacing=8)
    cashier_leaderboard_column = ft.Column(spacing=8)

    brand_bars_mobile_col = ft.Column(spacing=8)
    category_bars_mobile_col = ft.Column(spacing=8)
    payment_bars_mobile_col = ft.Column(spacing=8)
    top_products_mobile_col = ft.Column(spacing=8)
    cashier_leaderboard_mobile_col = ft.Column(spacing=8)

    selected_analytics_tab = ["merek"]
    analytics_pills_row = ft.Row(spacing=8, scroll=ft.ScrollMode.AUTO)
    analytics_mobile_display_card = ft.Card(elevation=1)

    def make_empty_analytics_box(icon, title, desc):
        return ft.Container(
            padding=ft.Padding(12, 16, 12, 16),
            alignment=ft.Alignment(0, 0),
            content=ft.Column(
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=4,
                controls=[
                    ft.Icon(icon, size=28, color=ft.Colors.GREY_400),
                    ft.Text(title, size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_700),
                    ft.Text(desc, size=9, color=ft.Colors.GREY_500, text_align=ft.TextAlign.CENTER),
                ]
            )
        )

    def switch_analytics_tab(tab_id):
        selected_analytics_tab[0] = tab_id
        render_analytics_mobile_card()
        page.update()

    def render_analytics_mobile_card():
        tabs = [
            ("merek", "🏷️ Merek"),
            ("kategori", "📦 Kategori"),
            ("pembayaran", "💳 Pembayaran"),
            ("top", "⭐ Top Gadget"),
            ("kasir", "👤 Kasir"),
            ("semua", "📋 Semua"),
        ]
        analytics_pills_row.controls.clear()
        for tab_id, tab_label in tabs:
            is_act = (tab_id == selected_analytics_tab[0])
            bg = ft.Colors.RED_700 if is_act else ft.Colors.WHITE
            fg = ft.Colors.WHITE if is_act else ft.Colors.GREY_800
            bd = ft.Colors.RED_700 if is_act else ft.Colors.GREY_300
            analytics_pills_row.controls.append(
                ft.Container(
                    padding=ft.Padding(12, 5, 12, 5),
                    bgcolor=bg,
                    border_radius=16,
                    border=ft.Border.all(1, bd),
                    ink=True,
                    on_click=lambda e, t=tab_id: switch_analytics_tab(t),
                    content=ft.Text(tab_label, size=10, weight=ft.FontWeight.BOLD if is_act else ft.FontWeight.NORMAL, color=fg),
                )
            )

        cur_tab = selected_analytics_tab[0]
        card_content_controls = []

        if cur_tab == "merek":
            card_content_controls = [
                ft.Row([
                    ft.Icon(ft.Icons.PIE_CHART, size=16, color=ft.Colors.BLUE_900),
                    ft.Text("Pangsa Pasar per Merek (Brand Share)", size=12, weight=ft.FontWeight.BOLD),
                ], spacing=6),
                ft.Divider(height=1),
                brand_bars_mobile_col if brand_bars_mobile_col.controls else make_empty_analytics_box(
                    ft.Icons.PIE_CHART_OUTLINE, "Belum Ada Penjualan per Merek", "Data pangsa pasar merek (Apple, Samsung, Xiaomi, dll.) akan muncul di sini."
                ),
            ]
        elif cur_tab == "kategori":
            card_content_controls = [
                ft.Row([
                    ft.Icon(ft.Icons.CATEGORY, size=16, color=ft.Colors.RED_700),
                    ft.Text("Penjualan per Kategori Produk", size=12, weight=ft.FontWeight.BOLD),
                ], spacing=6),
                ft.Divider(height=1),
                category_bars_mobile_col if category_bars_mobile_col.controls else make_empty_analytics_box(
                    ft.Icons.CATEGORY_OUTLINED, "Belum Ada Penjualan per Kategori", "Data perputaran kategori (Smartphone, Tablet, Audio, dll.) akan muncul di sini."
                ),
            ]
        elif cur_tab == "pembayaran":
            card_content_controls = [
                ft.Row([
                    ft.Icon(ft.Icons.PAYMENT, size=16, color=ft.Colors.GREEN_700),
                    ft.Text("Metode Pembayaran Pelanggan", size=12, weight=ft.FontWeight.BOLD),
                ], spacing=6),
                ft.Divider(height=1),
                payment_bars_mobile_col if payment_bars_mobile_col.controls else make_empty_analytics_box(
                    ft.Icons.PAYMENT_OUTLINED, "Belum Ada Transaksi Pembayaran", "Rincian metode bayar (Tunai, QRIS, EDC Debit) akan muncul di sini."
                ),
            ]
        elif cur_tab == "top":
            card_content_controls = [
                ft.Row([
                    ft.Icon(ft.Icons.STAR, size=16, color=ft.Colors.AMBER_800),
                    ft.Text("Top 5 Gadget Terlaris", size=12, weight=ft.FontWeight.BOLD),
                ], spacing=6),
                ft.Divider(height=1),
                top_products_mobile_col if top_products_mobile_col.controls else make_empty_analytics_box(
                    ft.Icons.STAR_OUTLINE, "Belum Ada Produk Terlaris", "Daftar 5 gadget paling banyak dibeli pelanggan akan muncul di sini."
                ),
            ]
        elif cur_tab == "kasir":
            card_content_controls = [
                ft.Row([
                    ft.Icon(ft.Icons.BADGE, size=16, color=ft.Colors.PURPLE_700),
                    ft.Text("Performa Kasir & Staf Toko", size=12, weight=ft.FontWeight.BOLD),
                ], spacing=6),
                ft.Divider(height=1),
                cashier_leaderboard_mobile_col if cashier_leaderboard_mobile_col.controls else make_empty_analytics_box(
                    ft.Icons.BADGE_OUTLINED, "Belum Ada Performa Kasir", "Pencapaian penjualan staf kasir akan muncul di sini."
                ),
            ]
        elif cur_tab == "semua":
            card_content_controls = [
                ft.Row([ft.Icon(ft.Icons.PIE_CHART, size=14, color=ft.Colors.BLUE_900), ft.Text("Pangsa Pasar per Merek", size=11, weight=ft.FontWeight.BOLD)], spacing=6),
                brand_bars_mobile_col if brand_bars_mobile_col.controls else make_empty_analytics_box(ft.Icons.PIE_CHART_OUTLINE, "Belum Ada Penjualan per Merek", "Data pangsa pasar akan muncul di sini."),
                ft.Divider(height=1),

                ft.Row([ft.Icon(ft.Icons.CATEGORY, size=14, color=ft.Colors.RED_700), ft.Text("Penjualan per Kategori", size=11, weight=ft.FontWeight.BOLD)], spacing=6),
                category_bars_mobile_col if category_bars_mobile_col.controls else make_empty_analytics_box(ft.Icons.CATEGORY_OUTLINED, "Belum Ada Penjualan per Kategori", "Data kategori akan muncul di sini."),
                ft.Divider(height=1),

                ft.Row([ft.Icon(ft.Icons.PAYMENT, size=14, color=ft.Colors.GREEN_700), ft.Text("Metode Pembayaran", size=11, weight=ft.FontWeight.BOLD)], spacing=6),
                payment_bars_mobile_col if payment_bars_mobile_col.controls else make_empty_analytics_box(ft.Icons.PAYMENT_OUTLINED, "Belum Ada Transaksi Pembayaran", "Data metode pembayaran akan muncul di sini."),
                ft.Divider(height=1),

                ft.Row([ft.Icon(ft.Icons.STAR, size=14, color=ft.Colors.AMBER_800), ft.Text("Top 5 Gadget Terlaris", size=11, weight=ft.FontWeight.BOLD)], spacing=6),
                top_products_mobile_col if top_products_mobile_col.controls else make_empty_analytics_box(ft.Icons.STAR_OUTLINE, "Belum Ada Produk Terlaris", "Daftar gadget terlaris akan muncul di sini."),
                ft.Divider(height=1),

                ft.Row([ft.Icon(ft.Icons.BADGE, size=14, color=ft.Colors.PURPLE_700), ft.Text("Performa Kasir & Staf", size=11, weight=ft.FontWeight.BOLD)], spacing=6),
                cashier_leaderboard_mobile_col if cashier_leaderboard_mobile_col.controls else make_empty_analytics_box(ft.Icons.BADGE_OUTLINED, "Belum Ada Performa Kasir", "Pencapaian kasir akan muncul di sini."),
            ]

        analytics_mobile_display_card.content = ft.Container(
            padding=14,
            border_radius=12,
            bgcolor=ft.Colors.WHITE,
            content=ft.Column(
                spacing=8,
                controls=card_content_controls,
            )
        )

    def make_kpi_card_desktop(title, value, subtext, icon, color):
        return ft.Card(
            elevation=2,
            content=ft.Container(
                width=260,
                padding=16,
                border_radius=10,
                bgcolor=ft.Colors.WHITE,
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Column(
                            spacing=4,
                            controls=[
                                ft.Text(title, size=11, color=ft.Colors.GREY_700),
                                ft.Text(value, size=18, weight=ft.FontWeight.BOLD),
                                ft.Text(subtext, size=10, color=color, weight=ft.FontWeight.BOLD),
                            ]
                        ),
                        ft.Container(
                            padding=10,
                            bgcolor=ft.Colors.with_opacity(0.12, color),
                            border_radius=8,
                            content=ft.Icon(icon, size=26, color=color),
                        )
                    ]
                )
            )
        )

    def make_pastel_kpi(title, value, subtext, icon, bg_color, icon_color, text_color=ft.Colors.GREY_900):
        return ft.Container(
            expand=True,
            padding=12,
            bgcolor=bg_color,
            border_radius=12,
            content=ft.Column(
                spacing=3,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(title, size=10, color=ft.Colors.GREY_700, max_lines=1),
                            ft.Icon(icon, size=16, color=icon_color),
                        ]
                    ),
                    ft.Text(value, size=14, weight=ft.FontWeight.BOLD, color=text_color, max_lines=1),
                    ft.Text(subtext, size=9, color=icon_color, weight=ft.FontWeight.BOLD, max_lines=1),
                ]
            )
        )

    # =========================================================================
    # KOMPONEN TAB 2: INVENTARIS & MASTER PRODUK
    # =========================================================================
    in_search_prod = ft.TextField(
        hint_text="Cari produk / SKU / Merek...",
        prefix_icon=ft.Icons.SEARCH,
        width=320,
        height=40,
        dense=True,
        border_radius=8,
    )
    in_search_prod_mobile = ft.TextField(
        hint_text="Cari produk / SKU / merek...",
        prefix_icon=ft.Icons.SEARCH,
        dense=True,
        height=38,
        expand=True,
        border_radius=10,
        bgcolor=ft.Colors.WHITE,
    )

    dd_filter_kat = ft.Dropdown(
        width=160,
        height=40,
        value="Semua",
        options=[
            ft.dropdown.Option("Semua"),
            ft.dropdown.Option("Smartphone"),
            ft.dropdown.Option("Tablet"),
            ft.dropdown.Option("Audio"),
            ft.dropdown.Option("Wearable"),
            ft.dropdown.Option("Accessories"),
        ]
    )
    dd_filter_stok = ft.Dropdown(
        width=160,
        height=40,
        value="Semua",
        options=[
            ft.dropdown.Option("Semua"),
            ft.dropdown.Option("Stok Menipis (Kritis)"),
            ft.dropdown.Option("Stok Habis"),
            ft.dropdown.Option("Stok Aman"),
        ]
    )

    inv_cat_pills_row = ft.Row(spacing=8, scroll=ft.ScrollMode.AUTO)
    inv_stok_pills_row = ft.Row(spacing=8, scroll=ft.ScrollMode.AUTO)
    txt_inv_mobile_summary = ft.Text("Total: 0 Produk", size=11, color=ft.Colors.GREY_600)

    tabel_inventaris = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Foto")),
            ft.DataColumn(ft.Text("SKU")),
            ft.DataColumn(ft.Text("Nama Produk")),
            ft.DataColumn(ft.Text("Kategori")),
            ft.DataColumn(ft.Text("HPP (Modal)")),
            ft.DataColumn(ft.Text("Harga Jual")),
            ft.DataColumn(ft.Text("Diskon")),
            ft.DataColumn(ft.Text("Harga Promo")),
            ft.DataColumn(ft.Text("Stok")),
            ft.DataColumn(ft.Text("Lokasi Rak")),
            ft.DataColumn(ft.Text("Aksi")),
        ],
        rows=[],
    )
    inventaris_mobile_list = ft.Column(spacing=10)

    def render_inv_cat_pills():
        inv_cat_pills_row.controls.clear()
        cats = ["Semua", "Smartphone", "Tablet", "Audio", "Wearable", "Accessories"]
        for c in cats:
            is_active = (c == selected_inv_cat[0])
            bg = ft.Colors.RED_700 if is_active else ft.Colors.WHITE
            fg = ft.Colors.WHITE if is_active else ft.Colors.GREY_800
            pill = ft.Container(
                padding=ft.Padding(left=14, top=6, right=14, bottom=6),
                bgcolor=bg,
                border_radius=18,
                border=ft.Border.all(1, ft.Colors.RED_700 if is_active else ft.Colors.GREY_300),
                ink=True,
                on_click=lambda e, cat=c: set_inv_cat(cat),
                content=ft.Text(c, size=11, weight=ft.FontWeight.BOLD if is_active else ft.FontWeight.NORMAL, color=fg),
            )
            inv_cat_pills_row.controls.append(pill)

    def set_inv_cat(cat):
        selected_inv_cat[0] = cat
        dd_filter_kat.value = cat
        render_inv_cat_pills()
        load_all_admin_data()

    def render_inv_stok_pills():
        inv_stok_pills_row.controls.clear()
        stok_opts = [
            ("Semua", "Semua"),
            ("Stok Menipis (Kritis)", "Kritis ⚠️"),
            ("Stok Habis", "Habis ❌"),
            ("Stok Aman", "Aman ✅")
        ]
        for val, label in stok_opts:
            is_active = (val == selected_inv_stok[0])
            bg = ft.Colors.RED_700 if is_active else ft.Colors.WHITE
            fg = ft.Colors.WHITE if is_active else ft.Colors.GREY_800
            pill = ft.Container(
                padding=ft.Padding(left=12, top=5, right=12, bottom=5),
                bgcolor=bg,
                border_radius=16,
                border=ft.Border.all(1, ft.Colors.RED_700 if is_active else ft.Colors.GREY_300),
                ink=True,
                on_click=lambda e, s=val: set_inv_stok(s),
                content=ft.Text(label, size=10, weight=ft.FontWeight.BOLD if is_active else ft.FontWeight.NORMAL, color=fg),
            )
            inv_stok_pills_row.controls.append(pill)

    def set_inv_stok(s):
        selected_inv_stok[0] = s
        dd_filter_stok.value = s
        render_inv_stok_pills()
        load_all_admin_data()

    in_search_prod.on_change = lambda e: (setattr(in_search_prod_mobile, "value", e.control.value), load_all_admin_data())
    in_search_prod_mobile.on_change = lambda e: (setattr(in_search_prod, "value", e.control.value), load_all_admin_data())
    dd_filter_kat.on_change = lambda e: (selected_inv_cat.__setitem__(0, dd_filter_kat.value), render_inv_cat_pills(), load_all_admin_data())
    dd_filter_stok.on_change = lambda e: (selected_inv_stok.__setitem__(0, dd_filter_stok.value), render_inv_stok_pills(), load_all_admin_data())

    # =========================================================================
    # KOMPONEN TAB 3: AUDIT TRANSAKSI & LAPORAN
    # =========================================================================
    cari_laporan = ft.TextField(
        hint_text="Cari invoice / pelanggan / IMEI / kasir...",
        prefix_icon=ft.Icons.SEARCH,
        width=340,
        height=40,
        dense=True,
        border_radius=8,
    )
    cari_laporan_mobile = ft.TextField(
        hint_text="Cari invoice / pelanggan / kasir...",
        prefix_icon=ft.Icons.SEARCH,
        dense=True,
        height=38,
        expand=True,
        border_radius=10,
        bgcolor=ft.Colors.WHITE,
    )
    dd_filter_waktu = ft.Dropdown(
        width=160,
        height=40,
        value="Semua",
        options=[
            ft.dropdown.Option("Semua"),
            ft.dropdown.Option("Hari Ini"),
            ft.dropdown.Option("7 Hari Terakhir"),
            ft.dropdown.Option("Bulan Ini"),
        ]
    )

    time_pills_row = ft.Row(spacing=8, scroll=ft.ScrollMode.AUTO)
    kpi_laporan_mobile_grid = ft.Column(spacing=10)

    txt_rekap_omzet = ft.Text("Total: Rp 0", weight=ft.FontWeight.BOLD, size=14, color=ft.Colors.GREEN_800)
    txt_rekap_trx = ft.Text("0 Transaksi", weight=ft.FontWeight.BOLD, size=14)

    tabel_laporan = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("No Invoice")),
            ft.DataColumn(ft.Text("Tanggal & Waktu")),
            ft.DataColumn(ft.Text("Pelanggan")),
            ft.DataColumn(ft.Text("Kasir")),
            ft.DataColumn(ft.Text("Qty Item")),
            ft.DataColumn(ft.Text("Diskon")),
            ft.DataColumn(ft.Text("Total Tagihan")),
            ft.DataColumn(ft.Text("Metode Bayar")),
            ft.DataColumn(ft.Text("Aksi")),
        ],
        rows=[],
    )
    laporan_mobile_list = ft.Column(spacing=10)

    def render_time_pills():
        time_pills_row.controls.clear()
        periods = ["Semua", "Hari Ini", "7 Hari Terakhir", "Bulan Ini"]
        for p in periods:
            is_active = (p == selected_time_filter[0])
            bg = ft.Colors.RED_700 if is_active else ft.Colors.WHITE
            fg = ft.Colors.WHITE if is_active else ft.Colors.GREY_800
            pill = ft.Container(
                padding=ft.Padding(left=14, top=6, right=14, bottom=6),
                bgcolor=bg,
                border_radius=18,
                border=ft.Border.all(1, ft.Colors.RED_700 if is_active else ft.Colors.GREY_300),
                ink=True,
                on_click=lambda e, pr=p: set_time_filter(pr),
                content=ft.Text(p, size=11, weight=ft.FontWeight.BOLD if is_active else ft.FontWeight.NORMAL, color=fg),
            )
            time_pills_row.controls.append(pill)

    def set_time_filter(p):
        selected_time_filter[0] = p
        dd_filter_waktu.value = p
        render_time_pills()
        load_all_admin_data()

    cari_laporan.on_change = lambda e: (setattr(cari_laporan_mobile, "value", e.control.value), load_all_admin_data())
    cari_laporan_mobile.on_change = lambda e: (setattr(cari_laporan, "value", e.control.value), load_all_admin_data())
    dd_filter_waktu.on_change = lambda e: (selected_time_filter.__setitem__(0, dd_filter_waktu.value), render_time_pills(), load_all_admin_data())

    # =========================================================================
    # KOMPONEN TAB 4: MEMBER CRM & TAB 5: VOUCHER
    # =========================================================================
    tabel_member = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Kode Member")),
            ft.DataColumn(ft.Text("Nama")),
            ft.DataColumn(ft.Text("No Telepon")),
            ft.DataColumn(ft.Text("Email")),
            ft.DataColumn(ft.Text("Tier")),
            ft.DataColumn(ft.Text("Poin Loyalty")),
            ft.DataColumn(ft.Text("Total Belanja")),
        ],
        rows=[],
    )
    crm_members_mobile_list = ft.Column(spacing=10)

    tabel_voucher = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Kode Kupon")),
            ft.DataColumn(ft.Text("Deskripsi Promo")),
            ft.DataColumn(ft.Text("Nilai Diskon")),
            ft.DataColumn(ft.Text("Min Belanja")),
            ft.DataColumn(ft.Text("Kuota / Terpakai")),
            ft.DataColumn(ft.Text("Masa Berlaku")),
            ft.DataColumn(ft.Text("Status")),
        ],
        rows=[],
    )
    crm_vouchers_mobile_list = ft.Column(spacing=10)

    crm_mobile_switcher_row = ft.Row(spacing=8)
    crm_mobile_content = ft.Column(spacing=10)

    def set_crm_mobile_tab(tab_name):
        selected_mobile_crm_tab[0] = tab_name
        render_crm_mobile()

    def render_crm_mobile():
        is_mem = (selected_mobile_crm_tab[0] == "member")
        crm_mobile_switcher_row.controls = [
            ft.Container(
                expand=True,
                padding=ft.Padding(0, 9, 0, 9),
                bgcolor=ft.Colors.BLUE_900 if is_mem else ft.Colors.WHITE,
                border_radius=10,
                border=ft.Border.all(1, ft.Colors.BLUE_900 if is_mem else ft.Colors.GREY_300),
                alignment=ft.Alignment(0, 0),
                ink=True,
                on_click=lambda e: set_crm_mobile_tab("member"),
                content=ft.Text(f"👥 Member Loyalty ({len(tabel_member.rows)})", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE if is_mem else ft.Colors.GREY_800),
            ),
            ft.Container(
                expand=True,
                padding=ft.Padding(0, 9, 0, 9),
                bgcolor=ft.Colors.RED_700 if not is_mem else ft.Colors.WHITE,
                border_radius=10,
                border=ft.Border.all(1, ft.Colors.RED_700 if not is_mem else ft.Colors.GREY_300),
                alignment=ft.Alignment(0, 0),
                ink=True,
                on_click=lambda e: set_crm_mobile_tab("voucher"),
                content=ft.Text(f"🎟️ Kupon Promo ({len(tabel_voucher.rows)})", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE if not is_mem else ft.Colors.GREY_800),
            ),
        ]
        if is_mem:
            crm_mobile_content.controls = [
                ft.FilledButton(
                    "+ Daftarkan Member Baru",
                    icon=ft.Icons.PERSON_ADD,
                    bgcolor=ft.Colors.BLUE_900,
                    color=ft.Colors.WHITE,
                    height=38,
                    on_click=open_modal_tambah_member,
                ),
                crm_members_mobile_list,
            ]
        else:
            crm_mobile_content.controls = [
                ft.FilledButton(
                    "+ Buat Kupon Baru",
                    icon=ft.Icons.ADD_CARD,
                    bgcolor=ft.Colors.RED_700,
                    color=ft.Colors.WHITE,
                    height=38,
                    on_click=open_modal_tambah_voucher,
                ),
                crm_vouchers_mobile_list,
            ]
        page.update()

    # =========================================================================
    # KOMPONEN TAB 6: PENGGUNA & TAB 7: PENGATURAN TOKO
    # =========================================================================
    tabel_user = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("ID")),
            ft.DataColumn(ft.Text("Username")),
            ft.DataColumn(ft.Text("Nama Lengkap")),
            ft.DataColumn(ft.Text("Peran (Role)")),
            ft.DataColumn(ft.Text("No Telepon")),
            ft.DataColumn(ft.Text("Status")),
        ],
        rows=[],
    )
    settings_staff_mobile_list = ft.Column(spacing=10)

    set_nama = ft.TextField(label="Nama Brand Toko", width=360)
    set_cabang = ft.TextField(label="Nama Cabang / Megastore", width=360)
    set_alamat = ft.TextField(label="Alamat Lengkap Toko", width=450, multiline=True, min_lines=2)
    set_telepon = ft.TextField(label="Nomor Telepon", width=250)
    set_qris = ft.TextField(label="Nama Merchant QRIS", width=300)
    set_footer = ft.TextField(label="Pesan Footer Struk Belanja", width=450, multiline=True, min_lines=2)

    settings_mobile_switcher_row = ft.Row(spacing=8)
    settings_mobile_content = ft.Column(spacing=10)

    def set_settings_mobile_tab(tab_name):
        selected_mobile_settings_tab[0] = tab_name
        render_settings_mobile()

    def render_settings_mobile():
        is_staff = (selected_mobile_settings_tab[0] == "staff")
        settings_mobile_switcher_row.controls = [
            ft.Container(
                expand=True,
                padding=ft.Padding(0, 9, 0, 9),
                bgcolor=ft.Colors.RED_700 if is_staff else ft.Colors.WHITE,
                border_radius=10,
                border=ft.Border.all(1, ft.Colors.RED_700 if is_staff else ft.Colors.GREY_300),
                alignment=ft.Alignment(0, 0),
                ink=True,
                on_click=lambda e: set_settings_mobile_tab("staff"),
                content=ft.Text(f"👤 Akun Staf ({len(tabel_user.rows)})", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE if is_staff else ft.Colors.GREY_800),
            ),
            ft.Container(
                expand=True,
                padding=ft.Padding(0, 9, 0, 9),
                bgcolor=ft.Colors.RED_700 if not is_staff else ft.Colors.WHITE,
                border_radius=10,
                border=ft.Border.all(1, ft.Colors.RED_700 if not is_staff else ft.Colors.GREY_300),
                alignment=ft.Alignment(0, 0),
                ink=True,
                on_click=lambda e: set_settings_mobile_tab("store"),
                content=ft.Text("🏪 Profil & Struk", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE if not is_staff else ft.Colors.GREY_800),
            ),
        ]
        if is_staff:
            settings_mobile_content.controls = [
                settings_staff_mobile_list,
            ]
        else:
            settings_mobile_content.controls = [
                ft.Card(
                    elevation=1,
                    content=ft.Container(
                        padding=14,
                        border_radius=12,
                        bgcolor=ft.Colors.WHITE,
                        content=ft.Column(
                            spacing=10,
                            controls=[
                                ft.Text("Konfigurasi Cabang Megastore", size=13, weight=ft.FontWeight.BOLD),
                                ft.TextField(label="Nama Brand Toko", value=set_nama.value, dense=True, on_change=lambda e: setattr(set_nama, "value", e.control.value)),
                                ft.TextField(label="Nama Cabang", value=set_cabang.value, dense=True, on_change=lambda e: setattr(set_cabang, "value", e.control.value)),
                                ft.TextField(label="Alamat Toko", value=set_alamat.value, multiline=True, min_lines=2, dense=True, on_change=lambda e: setattr(set_alamat, "value", e.control.value)),
                                ft.TextField(label="Nomor Telepon", value=set_telepon.value, dense=True, on_change=lambda e: setattr(set_telepon, "value", e.control.value)),
                                ft.TextField(label="Nama Merchant QRIS", value=set_qris.value, dense=True, on_change=lambda e: setattr(set_qris, "value", e.control.value)),
                                ft.TextField(label="Footer Struk", value=set_footer.value, multiline=True, min_lines=2, dense=True, on_change=lambda e: setattr(set_footer, "value", e.control.value)),
                                ft.FilledButton("Simpan Pengaturan Toko", bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE, height=40, on_click=simpan_pengaturan),
                            ]
                        )
                    )
                )
            ]
        page.update()

    # =========================================================================
    # DIALOG TAMBAH PRODUK BARU & UPLOAD FOTO
    # =========================================================================
    def open_modal_tambah_produk(e=None):
        cur_w = getattr(page, "width", 600) or 600
        dlg_w = min(560, int(cur_w * 0.92)) if cur_w < 650 else 560

        in_sku = ft.TextField(label="Kode SKU / Barcode", hint_text="cth: ERF-APL-IP16PM", expand=True, dense=True)
        in_nama = ft.TextField(label="Nama Produk *", hint_text="cth: iPhone 16 Pro Max 256GB", expand=True, dense=True)
        in_merek = ft.TextField(label="Merek (Brand)", hint_text="cth: Apple, Samsung, Xiaomi", expand=True, dense=True)
        in_kategori = ft.Dropdown(
            label="Kategori",
            expand=True,
            dense=True,
            value="Smartphone",
            options=[
                ft.dropdown.Option("Smartphone"),
                ft.dropdown.Option("Tablet"),
                ft.dropdown.Option("Audio"),
                ft.dropdown.Option("Wearable"),
                ft.dropdown.Option("Accessories"),
            ]
        )
        in_modal = ft.TextField(label="Harga Modal (HPP)", value="0", expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        in_jual = ft.TextField(label="Harga Jual Normal *", value="0", expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        in_diskon = ft.TextField(label="Diskon Promo (%)", value="0", expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        in_stok = ft.TextField(label="Stok Awal", value="10", expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        in_min_stok = ft.TextField(label="Batas Min Stok", value="3", expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        in_rak = ft.TextField(label="Lokasi Rak Toko", hint_text="cth: Meja Display A1", expand=True, dense=True)
        in_garansi = ft.TextField(label="Garansi Resmi", value="1 Tahun Resmi TAM/iBox", expand=True, dense=True)
        in_spek = ft.TextField(label="Spesifikasi Produk Display", expand=True, multiline=True, min_lines=2, dense=True)

        cur_img_path = [""]
        preview_box = ft.Container(
            width=80,
            height=80,
            bgcolor=ft.Colors.GREY_50,
            border=ft.Border.all(1, ft.Colors.GREY_300),
            border_radius=10,
            alignment=ft.Alignment(0, 0),
            content=ft.Column(
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=2,
                controls=[
                    ft.Icon(ft.Icons.ADD_A_PHOTO, size=24, color=ft.Colors.GREY_400),
                    ft.Text("Belum Ada\nFoto", size=8, color=ft.Colors.GREY_500, text_align=ft.TextAlign.CENTER),
                ]
            )
        )

        in_gambar = ft.TextField(
            label="Link / Lokasi File Foto",
            hint_text="Pilih file dari komputer atau tempel link gambar...",
            dense=True,
            expand=True,
        )

        def update_photo_preview(path_val: str):
            cur_img_path[0] = (path_val or "").strip()
            in_gambar.value = cur_img_path[0]
            if cur_img_path[0]:
                preview_box.content = ft.Image(src=cur_img_path[0], fit="contain", width=80, height=80, border_radius=8)
            else:
                preview_box.content = ft.Column(
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=2,
                    controls=[
                        ft.Icon(ft.Icons.ADD_A_PHOTO, size=24, color=ft.Colors.GREY_400),
                        ft.Text("Belum Ada\nFoto", size=8, color=ft.Colors.GREY_500, text_align=ft.TextAlign.CENTER),
                    ]
                )
            page.update()

        in_gambar.on_change = lambda e: update_photo_preview(in_gambar.value)

        def pick_local_file(e):
            chosen = choose_image_file()
            if chosen:
                try:
                    safe_name = os.path.basename(chosen).replace(" ", "_")
                    dest_name = f"prod_{int(time.time())}_{safe_name}"
                    dest_path = os.path.join(UPLOAD_DIR, dest_name)
                    shutil.copy2(chosen, dest_path)
                    rel_path = f"uploads/products/{dest_name}"
                    update_photo_preview(rel_path)
                except Exception as ex:
                    show_toast(f"Gagal menyalin foto: {ex}", ft.Colors.RED_700)

        photo_upload_section = ft.Container(
            padding=10,
            bgcolor=ft.Colors.WHITE,
            border=ft.Border.all(1, ft.Colors.GREY_300),
            border_radius=10,
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Text("Upload Foto Produk (Manual dari Komputer / Link)", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_800),
                    ft.Row(
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            preview_box,
                            ft.Column(
                                expand=True,
                                spacing=6,
                                controls=[
                                    ft.Row([
                                        ft.FilledButton(
                                            "Pilih File Foto",
                                            icon=ft.Icons.UPLOAD_FILE,
                                            bgcolor=ft.Colors.RED_700,
                                            color=ft.Colors.WHITE,
                                            height=34,
                                            on_click=pick_local_file
                                        ),
                                        ft.TextButton(
                                            "Hapus",
                                            icon=ft.Icons.DELETE_OUTLINE,
                                            icon_color=ft.Colors.RED_600,
                                            on_click=lambda e: update_photo_preview("")
                                        ),
                                    ]),
                                    in_gambar,
                                ]
                            )
                        ]
                    )
                ]
            )
        )

        def close_modal(e):
            page.pop_dialog()
            page.update()

        def save_product(e):
            if not in_nama.value or not in_jual.value:
                show_toast("Nama produk dan harga jual wajib diisi!", ft.Colors.RED_700)
                return
            try:
                h_modal = int(in_modal.value or "0")
                h_jual = int(in_jual.value or "0")
                d_pct = max(0, min(100, int(in_diskon.value or "0")))
                s_awal = max(0, int(in_stok.value or "0"))
                m_stok = max(1, int(in_min_stok.value or "3"))
                if h_jual <= 0:
                    raise ValueError
            except ValueError:
                show_toast("Format harga, stok, atau diskon tidak valid!", ft.Colors.RED_700)
                return

            sku_val = (in_sku.value or f"ERF-{datetime.now().strftime('%y%m%d%H%M%S')}").strip().upper()
            nama_val = in_nama.value.strip()

            conn = get_connection()
            c = conn.cursor()
            c.execute("""
                INSERT INTO products (
                    kode_sku, nama_produk, merek, kategori, harga_modal, harga, diskon,
                    stok, min_stok, spesifikasi, lokasi_rak, garansi, gambar, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Aktif', ?)
            """, (
                sku_val, nama_val, (in_merek.value or "Erafone").strip(), in_kategori.value,
                h_modal, h_jual, d_pct, s_awal, m_stok, (in_spek.value or "-").strip(),
                (in_rak.value or "Display Rak Toko").strip(), (in_garansi.value or "1 Tahun Resmi").strip(),
                cur_img_path[0], datetime.now().strftime("%Y-%m-%d %H:%M")
            ))
            pid = c.lastrowid

            # Catat kartu stok awal
            c.execute("""
                INSERT INTO stock_logs (product_id, tipe, qty_perubahan, stok_sebelum, stok_sesudah, keterangan, operator, tanggal)
                VALUES (?, 'Restock Masuk', ?, 0, ?, 'Stok Awal Produk Baru', 'Admin', ?)
            """, (pid, s_awal, s_awal, datetime.now().strftime("%Y-%m-%d %H:%M")))

            if in_kategori.value == "Smartphone" and s_awal > 0:
                base_imei = 352890000000000 + (pid * 10000)
                for i in range(s_awal):
                    imei_str = str(base_imei + i + 1)
                    c.execute("""
                        INSERT INTO product_imei (product_id, nomor_imei, status, tanggal_masuk)
                        VALUES (?, ?, 'Tersedia', ?)
                    """, (pid, imei_str, datetime.now().strftime("%Y-%m-%d %H:%M")))

            conn.commit()
            conn.close()

            page.pop_dialog()
            show_toast(f"Produk '{nama_val}' berhasil ditambahkan beserta foto!", ft.Colors.GREEN_700)
            load_all_admin_data()
            if callable(on_inventory_change):
                on_inventory_change()

        dialog_tambah = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.Icons.ADD_BOX, color=ft.Colors.RED_700, size=22),
                ft.Text("Tambah Produk Manual", size=16, weight=ft.FontWeight.BOLD),
            ]),
            content=ft.Container(
                width=dlg_w,
                content=ft.Column(
                    tight=True,
                    scroll=ft.ScrollMode.AUTO,
                    spacing=10,
                    controls=[
                        photo_upload_section,
                        in_nama,
                        ft.Row([in_merek, in_kategori], spacing=8),
                        ft.Row([in_sku, in_rak], spacing=8),
                        ft.Row([in_modal, in_jual], spacing=8),
                        ft.Row([in_diskon, in_stok, in_min_stok], spacing=8),
                        in_garansi,
                        in_spek,
                    ]
                )
            ),
            actions=[
                ft.TextButton("Batal", on_click=close_modal),
                ft.FilledButton("Simpan Produk", bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE, on_click=save_product),
            ]
        )
        page.show_dialog(dialog_tambah)
        page.update()

    # =========================================================================
    # DIALOG EDIT DATA & FOTO PRODUK
    # =========================================================================
    def open_modal_edit_produk(prod: dict):
        cur_w = getattr(page, "width", 600) or 600
        dlg_w = min(560, int(cur_w * 0.92)) if cur_w < 650 else 560
        pid = prod["id"]

        in_sku = ft.TextField(label="Kode SKU", value=prod.get("kode_sku", ""), expand=True, dense=True)
        in_nama = ft.TextField(label="Nama Produk *", value=prod.get("nama_produk", ""), expand=True, dense=True)
        in_merek = ft.TextField(label="Merek", value=prod.get("merek", ""), expand=True, dense=True)
        in_kategori = ft.Dropdown(
            label="Kategori",
            value=prod.get("kategori", "Smartphone"),
            expand=True,
            dense=True,
            options=[
                ft.dropdown.Option("Smartphone"),
                ft.dropdown.Option("Tablet"),
                ft.dropdown.Option("Audio"),
                ft.dropdown.Option("Wearable"),
                ft.dropdown.Option("Accessories"),
            ]
        )
        in_modal = ft.TextField(label="Harga Modal (HPP)", value=str(prod.get("harga_modal", 0)), expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        in_jual = ft.TextField(label="Harga Jual Normal *", value=str(prod.get("harga", 0)), expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        in_diskon = ft.TextField(label="Diskon Promo (%)", value=str(prod.get("diskon", 0)), expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        in_stok = ft.TextField(label="Stok", value=str(prod.get("stok", 0)), expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        in_min_stok = ft.TextField(label="Batas Min Stok", value=str(prod.get("min_stok", 3)), expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        in_rak = ft.TextField(label="Lokasi Rak", value=prod.get("lokasi_rak", ""), expand=True, dense=True)
        in_garansi = ft.TextField(label="Garansi", value=prod.get("garansi", ""), expand=True, dense=True)
        in_spek = ft.TextField(label="Spesifikasi", value=prod.get("spesifikasi", ""), expand=True, multiline=True, min_lines=2, dense=True)

        cur_img_path = [(prod.get("gambar") or "").strip()]
        preview_box = ft.Container(
            width=80,
            height=80,
            bgcolor=ft.Colors.GREY_50,
            border=ft.Border.all(1, ft.Colors.GREY_300),
            border_radius=10,
            alignment=ft.Alignment(0, 0),
            content=ft.Image(src=cur_img_path[0], fit="contain", width=80, height=80, border_radius=8) if cur_img_path[0] else ft.Column(
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=2,
                controls=[
                    ft.Icon(ft.Icons.IMAGE, size=24, color=ft.Colors.GREY_400),
                    ft.Text("Belum Ada\nFoto", size=8, color=ft.Colors.GREY_500, text_align=ft.TextAlign.CENTER),
                ]
            )
        )

        in_gambar = ft.TextField(
            label="Link / Path Foto Produk",
            value=cur_img_path[0],
            dense=True,
            expand=True,
        )

        def update_edit_preview(path_val: str):
            cur_img_path[0] = (path_val or "").strip()
            in_gambar.value = cur_img_path[0]
            if cur_img_path[0]:
                preview_box.content = ft.Image(src=cur_img_path[0], fit="contain", width=80, height=80, border_radius=8)
            else:
                preview_box.content = ft.Column(
                    tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=2,
                    controls=[
                        ft.Icon(ft.Icons.IMAGE, size=24, color=ft.Colors.GREY_400),
                        ft.Text("Belum Ada\nFoto", size=8, color=ft.Colors.GREY_500, text_align=ft.TextAlign.CENTER),
                    ]
                )
            page.update()

        in_gambar.on_change = lambda e: update_edit_preview(in_gambar.value)

        def pick_edit_file(e):
            chosen = choose_image_file()
            if chosen:
                try:
                    safe_name = os.path.basename(chosen).replace(" ", "_")
                    dest_name = f"prod_{int(time.time())}_{safe_name}"
                    dest_path = os.path.join(UPLOAD_DIR, dest_name)
                    shutil.copy2(chosen, dest_path)
                    rel_path = f"uploads/products/{dest_name}"
                    update_edit_preview(rel_path)
                except Exception as ex:
                    show_toast(f"Gagal menyalin foto: {ex}", ft.Colors.RED_700)

        photo_upload_section = ft.Container(
            padding=10,
            bgcolor=ft.Colors.WHITE,
            border=ft.Border.all(1, ft.Colors.GREY_300),
            border_radius=10,
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Text("Foto Produk (Ganti File / Edit URL)", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_800),
                    ft.Row(
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            preview_box,
                            ft.Column(
                                expand=True,
                                spacing=6,
                                controls=[
                                    ft.Row([
                                        ft.FilledButton(
                                            "Ganti File Foto",
                                            icon=ft.Icons.UPLOAD_FILE,
                                            bgcolor=ft.Colors.RED_700,
                                            color=ft.Colors.WHITE,
                                            height=34,
                                            on_click=pick_edit_file
                                        ),
                                        ft.TextButton(
                                            "Hapus",
                                            icon=ft.Icons.DELETE_OUTLINE,
                                            icon_color=ft.Colors.RED_600,
                                            on_click=lambda e: update_edit_preview("")
                                        ),
                                    ]),
                                    in_gambar,
                                ]
                            )
                        ]
                    )
                ]
            )
        )

        def close_modal(e):
            page.pop_dialog()
            page.update()

        def save_changes(e):
            if not in_nama.value or not in_jual.value:
                show_toast("Nama dan harga wajib diisi!", ft.Colors.RED_700)
                return
            try:
                h_modal = int(in_modal.value or "0")
                h_jual = int(in_jual.value or "0")
                d_pct = max(0, min(100, int(in_diskon.value or "0")))
                stk_val = max(0, int(in_stok.value or "0"))
                m_stok = max(1, int(in_min_stok.value or "3"))
            except ValueError:
                show_toast("Format angka tidak valid!", ft.Colors.RED_700)
                return

            conn = get_connection()
            c = conn.cursor()
            c.execute("""
                UPDATE products
                SET kode_sku = ?, nama_produk = ?, merek = ?, kategori = ?, harga_modal = ?, harga = ?, diskon = ?,
                    stok = ?, min_stok = ?, spesifikasi = ?, lokasi_rak = ?, garansi = ?, gambar = ?
                WHERE id = ?
            """, (
                in_sku.value.strip().upper(), in_nama.value.strip(), in_merek.value.strip(), in_kategori.value,
                h_modal, h_jual, d_pct, stk_val, m_stok, in_spek.value.strip(), in_rak.value.strip(),
                in_garansi.value.strip(), cur_img_path[0], pid
            ))
            conn.commit()
            conn.close()

            page.pop_dialog()
            show_toast(f"Data & foto produk '{in_nama.value.strip()}' berhasil diperbarui!", ft.Colors.GREEN_700)
            load_all_admin_data()
            if callable(on_inventory_change):
                on_inventory_change()

        dialog_edit = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.Icons.EDIT, color=ft.Colors.RED_700, size=22),
                ft.Text(f"Edit Produk: {prod.get('nama_produk', '')}", size=16, weight=ft.FontWeight.BOLD),
            ]),
            content=ft.Container(
                width=dlg_w,
                content=ft.Column(
                    tight=True,
                    scroll=ft.ScrollMode.AUTO,
                    spacing=10,
                    controls=[
                        photo_upload_section,
                        in_nama,
                        ft.Row([in_merek, in_kategori], spacing=8),
                        ft.Row([in_sku, in_rak], spacing=8),
                        ft.Row([in_modal, in_jual], spacing=8),
                        ft.Row([in_diskon, in_stok, in_min_stok], spacing=8),
                        in_garansi,
                        in_spek,
                    ]
                )
            ),
            actions=[
                ft.TextButton("Batal", on_click=close_modal),
                ft.FilledButton("Simpan Perubahan", bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE, on_click=save_changes),
            ]
        )
        page.show_dialog(dialog_edit)
        page.update()

    # =========================================================================
    # DIALOG HAPUS PRODUK
    # =========================================================================
    def confirm_delete_admin_product(prod: dict):
        pid = prod["id"]
        pname = prod.get("nama_produk", "Produk")

        def do_delete(e):
            conn = get_connection()
            c = conn.cursor()
            c.execute("DELETE FROM product_imei WHERE product_id = ?", (pid,))
            c.execute("DELETE FROM stock_logs WHERE product_id = ?", (pid,))
            c.execute("DELETE FROM products WHERE id = ?", (pid,))
            conn.commit()
            conn.close()
            page.pop_dialog()
            show_toast(f"Produk '{pname}' telah dihapus!", ft.Colors.RED_700)
            load_all_admin_data()
            if callable(on_inventory_change):
                on_inventory_change()

        dialog_del = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.Icons.WARNING_AMBER, color=ft.Colors.RED_700, size=24),
                ft.Text("Hapus Produk?", weight=ft.FontWeight.BOLD, size=16),
            ]),
            content=ft.Text(f"Apakah Anda yakin ingin menghapus '{pname}'? Data stok dan IMEI terkait juga akan dihapus."),
            actions=[
                ft.TextButton("Batal", on_click=lambda e: (page.pop_dialog(), page.update())),
                ft.FilledButton("Hapus Produk", bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE, on_click=do_delete),
            ]
        )
        page.show_dialog(dialog_del)
        page.update()

    # =========================================================================
    # DIALOG RESTOCK CEPAT
    # =========================================================================
    def open_quick_restock_modal(prod_id, prod_name, current_stock):
        cur_w = getattr(page, "width", 600) or 600
        dlg_w = min(420, int(cur_w * 0.92))

        in_qty_tambah = ft.TextField(label="Jumlah Unit Restock", value="5", expand=True, keyboard_type=ft.KeyboardType.NUMBER)
        in_catatan = ft.TextField(label="Nomor Surat Jalan / Supplier", value="Penerimaan Gudang Pusat Erajaya", expand=True)

        def close_restock(e):
            page.pop_dialog()
            page.update()

        def submit_restock(e):
            try:
                qty_add = int(in_qty_tambah.value or "0")
                if qty_add <= 0:
                    raise ValueError
            except ValueError:
                show_toast("Jumlah restock harus lebih dari 0!", ft.Colors.RED_700)
                return

            conn = get_connection()
            c = conn.cursor()
            c.execute("UPDATE products SET stok = stok + ? WHERE id = ?", (qty_add, prod_id))
            stok_baru = current_stock + qty_add

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
            c.execute("""
                INSERT INTO stock_logs (product_id, tipe, qty_perubahan, stok_sebelum, stok_sesudah, keterangan, operator, tanggal)
                VALUES (?, 'Restock Masuk', ?, ?, ?, ?, 'Admin Toko', ?)
            """, (prod_id, qty_add, current_stock, stok_baru, in_catatan.value or "Restock Masuk", now_str))

            c.execute("SELECT kategori FROM products WHERE id = ?", (prod_id,))
            kat = c.fetchone()[0]
            if kat == "Smartphone":
                c.execute("SELECT COUNT(*) FROM product_imei WHERE product_id = ?", (prod_id,))
                cnt = c.fetchone()[0]
                base_imei = 352890000000000 + (prod_id * 10000) + cnt
                for i in range(qty_add):
                    c.execute("""
                        INSERT INTO product_imei (product_id, nomor_imei, status, tanggal_masuk)
                        VALUES (?, ?, 'Tersedia', ?)
                    """, (prod_id, str(base_imei + i + 1), now_str))

            conn.commit()
            conn.close()

            page.pop_dialog()
            show_toast(f"Restock +{qty_add} unit '{prod_name}' berhasil! Stok baru: {stok_baru}", ft.Colors.GREEN_700)
            load_all_admin_data()
            if callable(on_inventory_change):
                on_inventory_change()

        dialog_restock = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.Icons.INVENTORY, color=ft.Colors.BLUE_900, size=24),
                ft.Text(f"Restock Cepat: {prod_name}", size=16, weight=ft.FontWeight.BOLD),
            ]),
            content=ft.Container(
                width=dlg_w,
                content=ft.Column(
                    tight=True,
                    spacing=12,
                    controls=[
                        ft.Text(f"Stok saat ini di sistem: {current_stock} unit", size=13, weight=ft.FontWeight.BOLD),
                        in_qty_tambah,
                        in_catatan,
                    ]
                )
            ),
            actions=[
                ft.TextButton("Batal", on_click=close_restock),
                ft.FilledButton("Konfirmasi Restock", bgcolor=ft.Colors.BLUE_900, color=ft.Colors.WHITE, on_click=submit_restock),
            ]
        )
        page.show_dialog(dialog_restock)
        page.update()

    # =========================================================================
    # DIALOG KELOLA IMEI PRODUK
    # =========================================================================
    def open_imei_manager_modal(prod_id, prod_name):
        cur_w = getattr(page, "width", 600) or 600
        dlg_w = min(550, int(cur_w * 0.92))

        conn = get_connection()
        c = conn.cursor()
        c.execute("SELECT nomor_imei, status, tanggal_masuk, tanggal_keluar FROM product_imei WHERE product_id = ? ORDER BY id DESC", (prod_id,))
        imei_rows = [dict(r) for r in c.fetchall()]
        conn.close()

        in_new_imei = ft.TextField(hint_text="Input nomor IMEI baru (15 digit)", expand=True, dense=True)

        tabel_imei = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Nomor IMEI")),
                ft.DataColumn(ft.Text("Status")),
                ft.DataColumn(ft.Text("Tgl Masuk")),
                ft.DataColumn(ft.Text("Tgl Keluar")),
            ],
            rows=[]
        )

        for im in imei_rows:
            st = im.get("status", "Tersedia")
            color_badge = ft.Colors.GREEN_800 if st == "Tersedia" else ft.Colors.RED_800
            bg_badge = ft.Colors.GREEN_100 if st == "Tersedia" else ft.Colors.RED_100
            tabel_imei.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(im["nomor_imei"], weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Container(
                        padding=ft.Padding(left=6, top=2, right=6, bottom=2),
                        bgcolor=bg_badge,
                        border_radius=4,
                        content=ft.Text(st, size=10, color=color_badge, weight=ft.FontWeight.BOLD),
                    )),
                    ft.DataCell(ft.Text(im.get("tanggal_masuk") or "-")),
                    ft.DataCell(ft.Text(im.get("tanggal_keluar") or "-")),
                ])
            )

        def add_single_imei(e):
            val = (in_new_imei.value or "").strip()
            if not val:
                show_toast("Nomor IMEI tidak boleh kosong!", ft.Colors.RED_700)
                return
            conn = get_connection()
            c = conn.cursor()
            try:
                c.execute("""
                    INSERT INTO product_imei (product_id, nomor_imei, status, tanggal_masuk)
                    VALUES (?, ?, 'Tersedia', ?)
                """, (prod_id, val, datetime.now().strftime("%Y-%m-%d %H:%M")))
                conn.commit()
                show_toast(f"IMEI {val} berhasil didaftarkan!", ft.Colors.GREEN_700)
                page.pop_dialog()
                open_imei_manager_modal(prod_id, prod_name)
            except Exception as ex:
                show_toast(f"Gagal: {str(ex)}", ft.Colors.RED_700)
            finally:
                conn.close()

        def close_imei(e):
            page.pop_dialog()
            page.update()

        dialog_imei = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.Icons.QR_CODE_2, color=ft.Colors.BLUE_900, size=24),
                ft.Text(f"Kelola IMEI: {prod_name}", size=16, weight=ft.FontWeight.BOLD),
            ]),
            content=ft.Container(
                width=dlg_w,
                height=350,
                content=ft.Column(
                    spacing=10,
                    scroll=ft.ScrollMode.AUTO,
                    controls=[
                        ft.Row([in_new_imei, ft.FilledButton("+ Tambah", on_click=add_single_imei)]),
                        tabel_imei,
                    ]
                )
            ),
            actions=[ft.TextButton("Tutup", on_click=close_imei)]
        )
        page.show_dialog(dialog_imei)
        page.update()

    # =========================================================================
    # DIALOG TAMBAH MEMBER & VOUCHER
    # =========================================================================
    def open_modal_tambah_member(e=None):
        cur_w = getattr(page, "width", 600) or 600
        dlg_w = min(420, int(cur_w * 0.92))

        m_nama = ft.TextField(label="Nama Lengkap Pelanggan", expand=True)
        m_hp = ft.TextField(label="Nomor WhatsApp / HP", expand=True)
        m_email = ft.TextField(label="Alamat Email (Opsional)", expand=True)
        m_tier = ft.Dropdown(
            label="Tier Member",
            expand=True,
            value="Bronze",
            options=[
                ft.dropdown.Option("Bronze"),
                ft.dropdown.Option("Silver"),
                ft.dropdown.Option("Gold"),
                ft.dropdown.Option("Platinum"),
            ]
        )

        def save_member(e):
            if not m_nama.value or not m_hp.value:
                show_toast("Nama dan No HP wajib diisi!", ft.Colors.RED_700)
                return
            conn = get_connection()
            c = conn.cursor()
            kode = f"MBR-{int(datetime.now().timestamp()) % 100000:05d}"
            try:
                c.execute("""
                    INSERT INTO members (kode_member, nama, no_hp, email, poin, tipe_member, total_belanja, created_at)
                    VALUES (?, ?, ?, ?, 0, ?, 0, ?)
                """, (kode, m_nama.value.strip(), m_hp.value.strip(), (m_email.value or "").strip(), m_tier.value, datetime.now().strftime("%Y-%m-%d %H:%M")))
                conn.commit()
                page.pop_dialog()
                show_toast(f"Member '{m_nama.value}' ({kode}) berhasil didaftarkan!", ft.Colors.GREEN_700)
                load_all_admin_data()
            except Exception as ex:
                show_toast(f"Gagal mendaftar: No HP mungkin sudah dipakai ({ex})", ft.Colors.RED_700)
            finally:
                conn.close()

        def close_m(e):
            page.pop_dialog()
            page.update()

        dialog_m = ft.AlertDialog(
            title=ft.Text("Pendaftaran Member Baru Erafone Club", weight=ft.FontWeight.BOLD),
            content=ft.Container(
                width=dlg_w,
                content=ft.Column(tight=True, spacing=10, controls=[m_nama, m_hp, m_email, m_tier])
            ),
            actions=[
                ft.TextButton("Batal", on_click=close_m),
                ft.FilledButton("Daftarkan Member", bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE, on_click=save_member),
            ]
        )
        page.show_dialog(dialog_m)
        page.update()

    def open_modal_tambah_voucher(e=None):
        cur_w = getattr(page, "width", 600) or 600
        dlg_w = min(440, int(cur_w * 0.92))

        v_kode = ft.TextField(label="Kode Kupon Promo", hint_text="cth: ERAFONESPECIAL", expand=True)
        v_deskripsi = ft.TextField(label="Deskripsi Promo", hint_text="cth: Diskon Rp 100rb Min Belanja 1jt", expand=True)
        v_tipe = ft.Dropdown(
            label="Tipe Potongan",
            expand=True,
            value="nominal",
            options=[ft.dropdown.Option("nominal", "Nominal (Rp)"), ft.dropdown.Option("persen", "Persen (%)")]
        )
        v_nilai = ft.TextField(label="Nilai Potongan", value="100000", expand=True, keyboard_type=ft.KeyboardType.NUMBER)
        v_min = ft.TextField(label="Minimal Belanja (Rp)", value="1000000", expand=True, keyboard_type=ft.KeyboardType.NUMBER)
        v_kuota = ft.TextField(label="Kuota Pemakaian", value="50", expand=True, keyboard_type=ft.KeyboardType.NUMBER)
        v_exp = ft.TextField(label="Berlaku Sampai (YYYY-MM-DD)", value="2026-12-31", expand=True)

        def save_v(e):
            if not v_kode.value or not v_nilai.value:
                show_toast("Kode kupon dan nilai potongan wajib diisi!", ft.Colors.RED_700)
                return
            conn = get_connection()
            c = conn.cursor()
            try:
                c.execute("""
                    INSERT INTO vouchers (kode_voucher, deskripsi, tipe, nilai, min_belanja, kuota, terpakai, berlaku_sampai, status)
                    VALUES (?, ?, ?, ?, ?, ?, 0, ?, 'Aktif')
                """, (
                    v_kode.value.strip().upper(), v_deskripsi.value or "Voucher Promo", v_tipe.value,
                    int(v_nilai.value or "0"), int(v_min.value or "0"), int(v_kuota.value or "100"),
                    v_exp.value or "2026-12-31"
                ))
                conn.commit()
                page.pop_dialog()
                show_toast(f"Voucher promo '{v_kode.value.upper()}' berhasil dibuat!", ft.Colors.GREEN_700)
                load_all_admin_data()
            except Exception as ex:
                show_toast(f"Gagal: {ex}", ft.Colors.RED_700)
            finally:
                conn.close()

        def close_v(e):
            page.pop_dialog()
            page.update()

        dialog_v = ft.AlertDialog(
            title=ft.Text("Buat Kupon Promo Voucher Baru", weight=ft.FontWeight.BOLD),
            content=ft.Container(
                width=dlg_w,
                content=ft.Column(tight=True, spacing=10, controls=[
                    v_kode, v_deskripsi, ft.Row([v_tipe, v_nilai]), ft.Row([v_min, v_kuota]), v_exp
                ])
            ),
            actions=[
                ft.TextButton("Batal", on_click=close_v),
                ft.FilledButton("Buat Voucher", bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE, on_click=save_v),
            ]
        )
        page.show_dialog(dialog_v)
        page.update()

    # =========================================================================
    # SIMPAN PENGATURAN TOKO
    # =========================================================================
    def simpan_pengaturan(e):
        conn = get_connection()
        c = conn.cursor()
        c.execute("""
            UPDATE store_settings
            SET nama_toko = ?, cabang = ?, alamat = ?, no_telepon = ?, footer_struk = ?, qris_merchant_name = ?
            WHERE id = (SELECT id FROM store_settings LIMIT 1)
        """, (
            set_nama.value, set_cabang.value, set_alamat.value,
            set_telepon.value, set_footer.value, set_qris.value
        ))
        conn.commit()
        conn.close()
        show_toast("Pengaturan toko & format struk berhasil disimpan!", ft.Colors.GREEN_700)

    # =========================================================================
    # EXPORT CSV LAPORAN
    # =========================================================================
    def export_csv_laporan(e=None):
        conn = get_connection()
        c = conn.cursor()
        c.execute("""
            SELECT t.no_invoice, t.tanggal, t.customer_nama, t.kasir, t.total_item,
                   t.subtotal, t.diskon_nominal, t.voucher_kode, t.total_harga, t.metode_bayar
            FROM transactions t
            ORDER BY t.id DESC
        """)
        rows = [dict(r) for r in c.fetchall()]
        conn.close()

        filename = f"laporan_penjualan_erafone_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        with open(filename, mode="w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["No Invoice", "Tanggal", "Pelanggan", "Kasir", "Total Unit", "Subtotal", "Diskon", "Kupon", "Total Bayar", "Metode Bayar"])
            for r in rows:
                w.writerow([
                    r["no_invoice"], r["tanggal"], r["customer_nama"], r["kasir"],
                    r["total_item"], r["subtotal"], r["diskon_nominal"], r["voucher_kode"],
                    r["total_harga"], r["metode_bayar"]
                ])
        show_toast(f"Laporan berhasil diekspor ke file: {filename}", ft.Colors.GREEN_700)

    # =========================================================================
    # LOAD ALL ADMIN DATA & REFRESH METRICS
    # =========================================================================
    def load_all_admin_data(e=None):
        conn = get_connection()
        cursor = conn.cursor()

        # ---------------------------------------------------------------------
        # 1. Load Produk & Inventaris (Desktop & Mobile)
        # ---------------------------------------------------------------------
        cursor.execute("SELECT * FROM products WHERE status = 'Aktif' ORDER BY id DESC")
        prod_rows = [dict(r) for r in cursor.fetchall()]

        kw_prod = (in_search_prod.value or in_search_prod_mobile.value or "").strip().lower()
        kat_pilihan = selected_inv_cat[0]
        stok_pilihan = selected_inv_stok[0]

        filtered_products = []
        count_kritis = 0
        count_habis = 0

        for p in prod_rows:
            nama = p.get("nama_produk", "")
            merek = p.get("merek", "")
            sku = p.get("kode_sku", "")
            kat = p.get("kategori", "")
            stok = int(p.get("stok", 0))
            min_stok = int(p.get("min_stok", 3))

            if stok <= 0:
                count_habis += 1
            elif stok <= min_stok:
                count_kritis += 1

            if kw_prod and (kw_prod not in nama.lower() and kw_prod not in merek.lower() and kw_prod not in sku.lower()):
                continue
            if kat_pilihan != "Semua" and kat != kat_pilihan:
                continue
            if stok_pilihan == "Stok Menipis (Kritis)" and (stok > min_stok or stok == 0):
                continue
            elif stok_pilihan == "Stok Habis" and stok > 0:
                continue
            elif stok_pilihan == "Stok Aman" and stok <= min_stok:
                continue

            filtered_products.append(p)

        txt_inv_mobile_summary.value = f"Total: {len(filtered_products)} Produk • {count_kritis} Kritis • {count_habis} Habis"

        # Render Desktop Tabel Inventaris
        tabel_inventaris.rows.clear()
        # Render Mobile Kartu Inventaris
        inventaris_mobile_list.controls.clear()

        for p in filtered_products:
            nama = p.get("nama_produk", "")
            sku = p.get("kode_sku", "")
            kat = p.get("kategori", "")
            stok = int(p.get("stok", 0))
            min_stok = int(p.get("min_stok", 3))
            h_modal = int(p.get("harga_modal", 0))
            h_jual = int(p.get("harga", 0))
            disc = int(p.get("diskon", 0))
            h_promo = int(h_jual - (h_jual * disc / 100))
            pid = p["id"]
            img_val = (p.get("gambar") or "").strip()

            # Badge stok
            if stok <= 0:
                badge_stok_dt = ft.Container(padding=ft.Padding(6,2,6,2), bgcolor=ft.Colors.RED_100, border_radius=4, content=ft.Text("Habis", size=11, color=ft.Colors.RED_900, weight=ft.FontWeight.BOLD))
                badge_stok_mb = ft.Container(padding=ft.Padding(6,2,6,2), bgcolor=ft.Colors.RED_100, border_radius=6, content=ft.Text("Habis", size=10, color=ft.Colors.RED_900, weight=ft.FontWeight.BOLD))
            elif stok <= min_stok:
                badge_stok_dt = ft.Container(padding=ft.Padding(6,2,6,2), bgcolor=ft.Colors.AMBER_100, border_radius=4, content=ft.Text(f"⚠️ {stok} Unit", size=11, color=ft.Colors.AMBER_900, weight=ft.FontWeight.BOLD))
                badge_stok_mb = ft.Container(padding=ft.Padding(6,2,6,2), bgcolor=ft.Colors.AMBER_100, border_radius=6, content=ft.Text(f"⚠️ {stok} Unit", size=10, color=ft.Colors.AMBER_900, weight=ft.FontWeight.BOLD))
            else:
                badge_stok_dt = ft.Container(padding=ft.Padding(6,2,6,2), bgcolor=ft.Colors.GREEN_100, border_radius=4, content=ft.Text(f"{stok} Unit", size=11, color=ft.Colors.GREEN_900, weight=ft.FontWeight.BOLD))
                badge_stok_mb = ft.Container(padding=ft.Padding(6,2,6,2), bgcolor=ft.Colors.GREEN_100, border_radius=6, content=ft.Text(f"{stok} Unit", size=10, color=ft.Colors.GREEN_900, weight=ft.FontWeight.BOLD))

            # Thumbnail
            if img_val:
                thumb_dt = ft.Container(width=40, height=40, border_radius=6, clip_behavior=ft.ClipBehavior.HARD_EDGE, content=ft.Image(src=img_val, fit="cover"))
                thumb_mb = ft.Container(width=56, height=56, border_radius=8, clip_behavior=ft.ClipBehavior.HARD_EDGE, content=ft.Image(src=img_val, fit="cover"))
            else:
                thumb_dt = ft.Container(width=40, height=40, border_radius=6, bgcolor=ft.Colors.RED_50, alignment=ft.Alignment(0, 0), content=ft.Icon(get_product_icon(kat), size=18, color=ft.Colors.RED_700))
                thumb_mb = ft.Container(width=56, height=56, border_radius=8, bgcolor=ft.Colors.RED_50, alignment=ft.Alignment(0, 0), content=ft.Icon(get_product_icon(kat), size=24, color=ft.Colors.RED_700))

            btn_edit = ft.IconButton(ft.Icons.EDIT_OUTLINED, icon_size=18, tooltip="Edit Data & Foto", on_click=lambda e, pr=p: open_modal_edit_produk(pr))
            btn_restock = ft.IconButton(ft.Icons.ADD_SHOPPING_CART, icon_size=18, tooltip="Restock Cepat", on_click=lambda e, x=pid, nm=nama, st=stok: open_quick_restock_modal(x, nm, st))
            btn_imei = ft.IconButton(ft.Icons.QR_CODE, icon_size=18, tooltip="Kelola IMEI", on_click=lambda e, x=pid, nm=nama: open_imei_manager_modal(x, nm)) if kat == "Smartphone" else ft.Container()
            btn_del = ft.IconButton(ft.Icons.DELETE_OUTLINE, icon_size=18, icon_color=ft.Colors.RED_600, tooltip="Hapus", on_click=lambda e, pr=p: confirm_delete_admin_product(pr))

            # Desktop Table Row
            tabel_inventaris.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(thumb_dt),
                    ft.DataCell(ft.Text(sku, size=11, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(nama, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(kat)),
                    ft.DataCell(ft.Text(format_rupiah(h_modal), size=11, color=ft.Colors.GREY_700)),
                    ft.DataCell(ft.Text(format_rupiah(h_jual), size=11)),
                    ft.DataCell(ft.Text(f"{disc}%", color=ft.Colors.RED_700 if disc > 0 else ft.Colors.GREY_600, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(format_rupiah(h_promo), weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900)),
                    ft.DataCell(badge_stok_dt),
                    ft.DataCell(ft.Text(p.get("lokasi_rak", "-"), size=11)),
                    ft.DataCell(ft.Row(tight=True, controls=[btn_edit, btn_restock, btn_imei, btn_del])),
                ])
            )

            # Mobile Product Card (Matching Reference Screen 4)
            card_p = ft.Card(
                elevation=1,
                content=ft.Container(
                    padding=12,
                    border_radius=12,
                    bgcolor=ft.Colors.WHITE,
                    content=ft.Column(
                        spacing=8,
                        controls=[
                            ft.Row(
                                spacing=10,
                                vertical_alignment=ft.CrossAxisAlignment.START,
                                controls=[
                                    thumb_mb,
                                    ft.Column(
                                        expand=True,
                                        spacing=2,
                                        controls=[
                                            ft.Row(
                                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                                controls=[
                                                    ft.Text(f"[{sku}] {kat}", size=9, color=ft.Colors.GREY_600),
                                                    badge_stok_mb,
                                                ]
                                            ),
                                            ft.Text(nama, size=12, weight=ft.FontWeight.BOLD, max_lines=2),
                                            ft.Row(
                                                spacing=6,
                                                controls=[
                                                    ft.Text(format_rupiah(h_promo if disc > 0 else h_jual), size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700 if disc > 0 else ft.Colors.GREY_900),
                                                    ft.Text(format_rupiah(h_jual), size=10, color=ft.Colors.GREY_500, decoration=ft.TextDecoration.LINE_THROUGH) if disc > 0 else ft.Container(),
                                                ]
                                            ),
                                            ft.Text(f"HPP Modal: {format_rupiah(h_modal)} • Rak: {p.get('lokasi_rak', '-')}", size=9, color=ft.Colors.GREY_600),
                                        ]
                                    )
                                ]
                            ),
                            ft.Divider(height=1),
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.TextButton("Edit", icon=ft.Icons.EDIT_OUTLINED, on_click=lambda e, pr=p: open_modal_edit_produk(pr)),
                                    ft.TextButton("Restock", icon=ft.Icons.ADD_SHOPPING_CART, on_click=lambda e, x=pid, nm=nama, st=stok: open_quick_restock_modal(x, nm, st)),
                                    ft.TextButton("IMEI", icon=ft.Icons.QR_CODE, on_click=lambda e, x=pid, nm=nama: open_imei_manager_modal(x, nm)) if kat == "Smartphone" else ft.Container(),
                                    ft.IconButton(ft.Icons.DELETE_OUTLINE, icon_color=ft.Colors.RED_600, icon_size=18, on_click=lambda e, pr=p: confirm_delete_admin_product(pr)),
                                ]
                            )
                        ]
                    )
                )
            )
            inventaris_mobile_list.controls.append(card_p)

        if not filtered_products:
            empty_item = ft.Container(
                padding=24,
                alignment=ft.Alignment(0, 0),
                content=ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=8,
                    controls=[
                        ft.Icon(ft.Icons.INVENTORY_2_OUTLINED, size=36, color=ft.Colors.GREY_400),
                        ft.Text("Tidak ada produk yang cocok.", size=12, color=ft.Colors.GREY_600),
                        ft.FilledButton("+ Tambah Produk Baru", height=32, bgcolor=ft.Colors.RED_700, on_click=open_modal_tambah_produk),
                    ]
                )
            )
            inventaris_mobile_list.controls.append(empty_item)

        # ---------------------------------------------------------------------
        # 2. Load Laporan Transaksi Kasir (Desktop & Mobile)
        # ---------------------------------------------------------------------
        cursor.execute("SELECT * FROM transactions ORDER BY id DESC")
        trx_rows = [dict(r) for r in cursor.fetchall()]

        kw_lap = (cari_laporan.value or cari_laporan_mobile.value or "").strip().lower()
        waktu_lap = selected_time_filter[0]

        filtered_trx = []
        now_dt = datetime.now()

        for t in trx_rows:
            inv = (t.get("no_invoice") or "").lower()
            cust = (t.get("customer_nama") or "").lower()
            kasir = (t.get("kasir") or "").lower()
            tgl = str(t.get("tanggal") or "")

            if kw_lap and (kw_lap not in inv and kw_lap not in cust and kw_lap not in kasir):
                continue

            if waktu_lap == "Hari Ini":
                if not tgl.startswith(now_dt.strftime("%Y-%m-%d")):
                    continue
            elif waktu_lap == "7 Hari Terakhir":
                try:
                    t_date = datetime.strptime(tgl[:10], "%Y-%m-%d")
                    if (now_dt - t_date).days > 7:
                        continue
                except Exception:
                    pass
            elif waktu_lap == "Bulan Ini":
                if not tgl.startswith(now_dt.strftime("%Y-%m")):
                    continue

            filtered_trx.append(t)

        tabel_laporan.rows.clear()
        laporan_mobile_list.controls.clear()

        rekap_omzet_val = 0
        rekap_diskon_val = 0

        for t in filtered_trx:
            tid = t.get("id")
            inv_code = t.get("no_invoice") or f"TRX-{tid}"
            tot = int(t.get("total_harga", 0))
            subtot = int(t.get("subtotal") or tot)
            disc_nom = int(t.get("diskon_nominal") or 0)
            metode = str(t.get("metode_bayar") or "Tunai")
            tgl_str = str(t.get("tanggal") or "-")
            cust_str = str(t.get("customer_nama") or "Pelanggan Umum")
            kasir_str = str(t.get("kasir") or "Kasir")
            qty_item = int(t.get("total_item") or 1)

            rekap_omzet_val += tot
            rekap_diskon_val += disc_nom

            # Badge Metode Bayar
            m_upper = metode.upper()
            if "TUNAI" in m_upper or "CASH" in m_upper:
                p_bg = ft.Colors.GREEN_50
                p_fg = ft.Colors.GREEN_800
            elif "QRIS" in m_upper or "EWALLET" in m_upper:
                p_bg = ft.Colors.PURPLE_50
                p_fg = ft.Colors.PURPLE_800
            elif "DEBIT" in m_upper or "BCA" in m_upper:
                p_bg = ft.Colors.BLUE_50
                p_fg = ft.Colors.BLUE_800
            else:
                p_bg = ft.Colors.AMBER_50
                p_fg = ft.Colors.AMBER_900

            # Desktop Table Row
            tabel_laporan.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(inv_code, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(tgl_str, size=11)),
                    ft.DataCell(ft.Text(cust_str)),
                    ft.DataCell(ft.Text(kasir_str, size=11)),
                    ft.DataCell(ft.Text(f"{qty_item} unit")),
                    ft.DataCell(ft.Text(format_rupiah(disc_nom), color=ft.Colors.RED_700)),
                    ft.DataCell(ft.Text(format_rupiah(tot), weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900)),
                    ft.DataCell(ft.Text(metode)),
                    ft.DataCell(ft.IconButton(
                        ft.Icons.PRINT,
                        icon_size=16,
                        tooltip="Lihat Struk",
                        on_click=(lambda e, x=tid: on_view_receipt(x)) if callable(on_view_receipt) else None
                    )),
                ])
            )

            # Mobile Transaction Card (Matching Reference Screen 2)
            card_trx = ft.Card(
                elevation=1,
                content=ft.Container(
                    padding=12,
                    border_radius=12,
                    bgcolor=ft.Colors.WHITE,
                    ink=True,
                    on_click=(lambda e, x=tid: on_view_receipt(x)) if callable(on_view_receipt) else None,
                    content=ft.Column(
                        spacing=6,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text(inv_code, size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_900),
                                    ft.Container(
                                        padding=ft.Padding(left=8, top=3, right=8, bottom=3),
                                        bgcolor=p_bg,
                                        border_radius=6,
                                        content=ft.Text(metode, size=9, weight=ft.FontWeight.BOLD, color=p_fg),
                                    )
                                ]
                            ),
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text(f"📅 {tgl_str}", size=10, color=ft.Colors.GREY_600),
                                    ft.Text(f"👤 {kasir_str}", size=10, color=ft.Colors.GREY_700),
                                ]
                            ),
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text(f"Pelanggan: {cust_str}", size=11, weight=ft.FontWeight.BOLD),
                                    ft.Text(f"📦 {qty_item} Unit", size=10, color=ft.Colors.GREY_700),
                                ]
                            ),
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text("Potongan Diskon:", size=10, color=ft.Colors.GREY_600),
                                    ft.Text(f"-{format_rupiah(disc_nom)}", size=10, color=ft.Colors.RED_700, weight=ft.FontWeight.BOLD),
                                ]
                            ) if disc_nom > 0 else ft.Container(),
                            ft.Divider(height=1),
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Column([
                                        ft.Text("Total Tagihan", size=9, color=ft.Colors.GREY_600),
                                        ft.Text(format_rupiah(tot), size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700),
                                    ], spacing=1),
                                    ft.IconButton(
                                        ft.Icons.RECEIPT_LONG_OUTLINED,
                                        icon_size=18,
                                        icon_color=ft.Colors.RED_700,
                                        tooltip="Lihat Struk",
                                        on_click=(lambda e, x=tid: on_view_receipt(x)) if callable(on_view_receipt) else None
                                    )
                                ]
                            )
                        ]
                    )
                )
            )
            laporan_mobile_list.controls.append(card_trx)

        if not filtered_trx:
            laporan_mobile_list.controls.append(
                ft.Container(
                    padding=24,
                    alignment=ft.Alignment(0, 0),
                    content=ft.Text("Belum ada riwayat transaksi pada filter ini.", size=12, color=ft.Colors.GREY_600)
                )
            )

        txt_rekap_omzet.value = f"Total Omzet: {format_rupiah(rekap_omzet_val)}"
        txt_rekap_trx.value = f"{len(filtered_trx)} Transaksi Ditemukan"

        # Update Mobile KPI 2x2 Cards for Laporan
        c_lap_omzet = make_pastel_kpi("Total Omzet", format_rupiah(rekap_omzet_val), "Pendapatan Riil", ft.Icons.MONETIZATION_ON, "#DCFCE7", ft.Colors.GREEN_700, ft.Colors.GREEN_900)
        c_lap_trx = make_pastel_kpi("Total Transaksi", f"{len(filtered_trx)} Struk", "Faktur Kasir", ft.Icons.RECEIPT_LONG, "#F3E8FF", ft.Colors.PURPLE_700)
        c_lap_disc = make_pastel_kpi("Total Diskon", format_rupiah(rekap_diskon_val), "Promo & Kupon", ft.Icons.DISCOUNT, "#FEE2E2", ft.Colors.RED_700)
        c_lap_filter = make_pastel_kpi("Periode Aktif", selected_time_filter[0], "Rentang Waktu", ft.Icons.CALENDAR_MONTH, "#E0F2FE", ft.Colors.BLUE_700)

        kpi_laporan_mobile_grid.controls = [
            ft.Row(spacing=10, controls=[c_lap_omzet, c_lap_trx]),
            ft.Row(spacing=10, controls=[c_lap_disc, c_lap_filter]),
        ]

        # ---------------------------------------------------------------------
        # 3. Load Member CRM (Desktop & Mobile)
        # ---------------------------------------------------------------------
        cursor.execute("SELECT * FROM members ORDER BY id DESC")
        members = [dict(r) for r in cursor.fetchall()]
        tabel_member.rows.clear()
        crm_members_mobile_list.controls.clear()

        for m in members:
            tier = m.get("tipe_member", "Bronze")
            tier_colors = {
                "Bronze": (ft.Colors.AMBER_100, ft.Colors.AMBER_900),
                "Silver": (ft.Colors.BLUE_GREY_100, ft.Colors.BLUE_GREY_900),
                "Gold": (ft.Colors.YELLOW_100, ft.Colors.YELLOW_900),
                "Platinum": (ft.Colors.PURPLE_100, ft.Colors.PURPLE_900),
            }
            bg_t, fg_t = tier_colors.get(tier, (ft.Colors.GREY_100, ft.Colors.GREY_900))

            tabel_member.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(m.get("kode_member", "-"), weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(m.get("nama", "-"))),
                    ft.DataCell(ft.Text(m.get("no_hp", "-"))),
                    ft.DataCell(ft.Text(m.get("email") or "-")),
                    ft.DataCell(ft.Text(tier, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(f"{m.get('poin', 0)} Poin", color=ft.Colors.GREEN_800, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(format_rupiah(m.get("total_belanja", 0)))),
                ])
            )

            # Mobile Member Card
            card_m = ft.Card(
                elevation=1,
                content=ft.Container(
                    padding=12,
                    border_radius=12,
                    bgcolor=ft.Colors.WHITE,
                    content=ft.Column(
                        spacing=6,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text(f"#{m.get('kode_member', '-')}", size=11, weight=ft.FontWeight.BOLD),
                                    ft.Container(
                                        padding=ft.Padding(left=8, top=2, right=8, bottom=2),
                                        bgcolor=bg_t,
                                        border_radius=6,
                                        content=ft.Text(f"Tier {tier}", size=9, weight=ft.FontWeight.BOLD, color=fg_t),
                                    )
                                ]
                            ),
                            ft.Text(m.get("nama", "-"), size=13, weight=ft.FontWeight.BOLD),
                            ft.Row(
                                spacing=6,
                                controls=[
                                    ft.Icon(ft.Icons.PHONE_ANDROID, size=13, color=ft.Colors.GREY_600),
                                    ft.Text(m.get("no_hp", "-"), size=11, color=ft.Colors.GREY_800),
                                    ft.Text("•", color=ft.Colors.GREY_400),
                                    ft.Text(m.get("email") or "Tidak ada email", size=10, color=ft.Colors.GREY_600),
                                ]
                            ),
                            ft.Divider(height=1),
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text(f"⭐ {m.get('poin', 0)} Poin Loyalty", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_800),
                                    ft.Text(f"Belanja: {format_rupiah(m.get('total_belanja', 0))}", size=11, weight=ft.FontWeight.BOLD),
                                ]
                            )
                        ]
                    )
                )
            )
            crm_members_mobile_list.controls.append(card_m)

        if not members:
            crm_members_mobile_list.controls.append(
                ft.Container(padding=20, alignment=ft.Alignment(0, 0), content=ft.Text("Belum ada member terdaftar.", size=12, color=ft.Colors.GREY_600))
            )

        # ---------------------------------------------------------------------
        # 4. Load Vouchers (Desktop & Mobile)
        # ---------------------------------------------------------------------
        cursor.execute("SELECT * FROM vouchers ORDER BY id DESC")
        vouchers = [dict(r) for r in cursor.fetchall()]
        tabel_voucher.rows.clear()
        crm_vouchers_mobile_list.controls.clear()

        for v in vouchers:
            val_txt = f"{v['nilai']}%" if v["tipe"] == "persen" else format_rupiah(v["nilai"])
            tabel_voucher.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(v.get("kode_voucher", "-"), weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700)),
                    ft.DataCell(ft.Text(v.get("deskripsi", "-"))),
                    ft.DataCell(ft.Text(val_txt, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(format_rupiah(v.get("min_belanja", 0)))),
                    ft.DataCell(ft.Text(f"{v.get('terpakai', 0)} / {v.get('kuota', 100)}")),
                    ft.DataCell(ft.Text(str(v.get("berlaku_sampai", "-")))),
                    ft.DataCell(ft.Text(v.get("status", "Aktif"), color=ft.Colors.GREEN_800, weight=ft.FontWeight.BOLD)),
                ])
            )

            # Mobile Voucher Card
            card_v = ft.Card(
                elevation=1,
                content=ft.Container(
                    padding=12,
                    border_radius=12,
                    bgcolor=ft.Colors.WHITE,
                    content=ft.Column(
                        spacing=6,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text(v.get("kode_voucher", "-"), size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700),
                                    ft.Container(
                                        padding=ft.Padding(left=6, top=2, right=6, bottom=2),
                                        bgcolor=ft.Colors.GREEN_100,
                                        border_radius=4,
                                        content=ft.Text(v.get("status", "Aktif"), size=9, color=ft.Colors.GREEN_900, weight=ft.FontWeight.BOLD),
                                    )
                                ]
                            ),
                            ft.Text(v.get("deskripsi", "-"), size=11, color=ft.Colors.GREY_800),
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text(f"Potongan: {val_txt}", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                                    ft.Text(f"Min Belanja: {format_rupiah(v.get('min_belanja', 0))}", size=10, color=ft.Colors.GREY_600),
                                ]
                            ),
                            ft.Divider(height=1),
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text(f"Kuota: {v.get('terpakai', 0)} / {v.get('kuota', 100)}", size=10, color=ft.Colors.GREY_700),
                                    ft.Text(f"Exp: {v.get('berlaku_sampai', '-')}", size=10, color=ft.Colors.GREY_700),
                                ]
                            )
                        ]
                    )
                )
            )
            crm_vouchers_mobile_list.controls.append(card_v)

        if not vouchers:
            crm_vouchers_mobile_list.controls.append(
                ft.Container(padding=20, alignment=ft.Alignment(0, 0), content=ft.Text("Belum ada kupon promo.", size=12, color=ft.Colors.GREY_600))
            )

        render_crm_mobile()

        # ---------------------------------------------------------------------
        # 5. Load Users (Desktop & Mobile)
        # ---------------------------------------------------------------------
        cursor.execute("SELECT id, username, role, nama_lengkap, no_hp, status FROM users ORDER BY id ASC")
        users = [dict(r) for r in cursor.fetchall()]
        tabel_user.rows.clear()
        settings_staff_mobile_list.controls.clear()

        for u in users:
            r_str = u.get("role", "kasir").upper()
            tabel_user.rows.append(
                ft.DataRow(cells=[
                    ft.DataCell(ft.Text(f"#{u['id']}")),
                    ft.DataCell(ft.Text(u.get("username", "-"), weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(u.get("nama_lengkap", "-"))),
                    ft.DataCell(ft.Text(r_str, weight=ft.FontWeight.BOLD)),
                    ft.DataCell(ft.Text(u.get("no_hp") or "-")),
                    ft.DataCell(ft.Text(u.get("status", "Aktif"), color=ft.Colors.GREEN_800)),
                ])
            )

            # Mobile Staff Card
            is_adm = (r_str == "ADMIN")
            card_u = ft.Card(
                elevation=1,
                content=ft.Container(
                    padding=12,
                    border_radius=12,
                    bgcolor=ft.Colors.WHITE,
                    content=ft.Row(
                        spacing=10,
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Row(
                                spacing=10,
                                controls=[
                                    ft.CircleAvatar(
                                        radius=18,
                                        bgcolor=ft.Colors.RED_100 if is_adm else ft.Colors.BLUE_100,
                                        content=ft.Icon(ft.Icons.ADMIN_PANEL_SETTINGS if is_adm else ft.Icons.POINT_OF_SALE, size=18, color=ft.Colors.RED_700 if is_adm else ft.Colors.BLUE_800),
                                    ),
                                    ft.Column(
                                        spacing=2,
                                        controls=[
                                            ft.Text(u.get("nama_lengkap", "-"), size=12, weight=ft.FontWeight.BOLD),
                                            ft.Text(f"@{u.get('username', '-')} • {u.get('no_hp') or '-'}", size=10, color=ft.Colors.GREY_600),
                                        ]
                                    )
                                ]
                            ),
                            ft.Container(
                                padding=ft.Padding(left=8, top=3, right=8, bottom=3),
                                bgcolor=ft.Colors.RED_100 if is_adm else ft.Colors.BLUE_100,
                                border_radius=6,
                                content=ft.Text(r_str, size=9, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_800 if is_adm else ft.Colors.BLUE_800),
                            )
                        ]
                    )
                )
            )
            settings_staff_mobile_list.controls.append(card_u)

        render_settings_mobile()

        # ---------------------------------------------------------------------
        # 6. Load Settings
        # ---------------------------------------------------------------------
        cursor.execute("SELECT * FROM store_settings LIMIT 1")
        setting_row = cursor.fetchone()
        if setting_row:
            s_dict = dict(setting_row)
            set_nama.value = s_dict.get("nama_toko", "ERAFONE MEGASTORE")
            set_cabang.value = s_dict.get("cabang", "Mall Kelapa Gading 3")
            set_alamat.value = s_dict.get("alamat", "Jakarta")
            set_telepon.value = s_dict.get("no_telepon", "(021) 4585-3000")
            set_qris.value = s_dict.get("qris_merchant_name", "ERAFONE OFFICIAL")
            set_footer.value = s_dict.get("footer_struk", "Terima kasih.")

        conn.close()

        # ---------------------------------------------------------------------
        # 7. Render Metrik KPI & Analytics (Pandas Engine)
        # ---------------------------------------------------------------------
        summary = get_sales_summary()

        # Desktop KPI Grid
        kpi_cards_grid.controls = [
            make_kpi_card_desktop("Omzet Bersih (Revenue)", format_rupiah(summary.get("total_revenue", 0)), "Pendapatan Riil", ft.Icons.MONETIZATION_ON, ft.Colors.GREEN_700),
            make_kpi_card_desktop("Estimasi Laba Kotor", format_rupiah(summary.get("total_profit", 0)), f"Margin: {summary.get('profit_margin', 0)}%", ft.Icons.SAVINGS, ft.Colors.BLUE_700),
            make_kpi_card_desktop("Total Diskon Toko", format_rupiah(summary.get("total_discount", 0)), "Kupon & Promo", ft.Icons.DISCOUNT, ft.Colors.RED_700),
            make_kpi_card_desktop("Unit Gadget Terjual", f"{summary.get('total_qty', 0)} Unit", "Volume Retail", ft.Icons.SHOPPING_BAG, ft.Colors.AMBER_800),
            make_kpi_card_desktop("Total Transaksi Kasir", f"{summary.get('total_trx', 0)} Struk", "Faktur Selesai", ft.Icons.RECEIPT_LONG, ft.Colors.PURPLE_700),
            make_kpi_card_desktop("Rata-rata Belanja (AOV)", format_rupiah(summary.get("aov", 0)), "Per Keranjang", ft.Icons.INSIGHTS, ft.Colors.TEAL_700),
        ]

        # Mobile KPI Grid (2x2 Pastel Cards)
        c_m_omzet = make_pastel_kpi("Omzet Bersih", format_rupiah(summary.get("total_revenue", 0)), "Pendapatan Riil", ft.Icons.MONETIZATION_ON, "#DCFCE7", ft.Colors.GREEN_700, ft.Colors.GREEN_900)
        c_m_laba = make_pastel_kpi("Laba Kotor", format_rupiah(summary.get("total_profit", 0)), f"Margin: {summary.get('profit_margin', 0)}%", ft.Icons.SAVINGS, "#DBEAFE", ft.Colors.BLUE_700, ft.Colors.BLUE_900)
        c_m_trx = make_pastel_kpi("Total Transaksi", f"{summary.get('total_trx', 0)} Struk", "Faktur Selesai", ft.Icons.RECEIPT_LONG, "#F3E8FF", ft.Colors.PURPLE_700)
        c_m_qty = make_pastel_kpi("Unit Terjual", f"{summary.get('total_qty', 0)} Unit", "Volume Penjualan", ft.Icons.SHOPPING_BAG, "#FEF3C7", ft.Colors.AMBER_800)
        c_m_disc = make_pastel_kpi("Total Diskon", format_rupiah(summary.get("total_discount", 0)), "Promo Diskon", ft.Icons.DISCOUNT, "#FEE2E2", ft.Colors.RED_700)
        c_m_aov = make_pastel_kpi("Rata-rata (AOV)", format_rupiah(summary.get("aov", 0)), "Per Faktur", ft.Icons.INSIGHTS, "#CCFBF1", ft.Colors.TEAL_700)

        kpi_dashboard_mobile_grid.controls = [
            ft.Row(spacing=10, controls=[c_m_omzet, c_m_laba]),
            ft.Row(spacing=10, controls=[c_m_trx, c_m_qty]),
            ft.Row(spacing=10, controls=[c_m_disc, c_m_aov]),
        ]

        # Low stock banner
        low_stocks = summary.get("low_stock_products", [])
        if low_stocks:
            low_stock_banner.visible = True
            names_warn = ", ".join([f"{p['nama_produk']} (Sisa {p['stok']})" for p in low_stocks[:3]])
            low_stock_banner.content = ft.Container(
                padding=12,
                bgcolor=ft.Colors.AMBER_100,
                border_radius=8,
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    wrap=True,
                    controls=[
                        ft.Row([
                            ft.Icon(ft.Icons.WARNING_AMBER, color=ft.Colors.AMBER_900, size=20),
                            ft.Text(f"Peringatan Stok ({len(low_stocks)} Produk): {names_warn}", color=ft.Colors.AMBER_900, weight=ft.FontWeight.BOLD, size=11),
                        ]),
                        ft.FilledButton(
                            "Restock",
                            height=30,
                            bgcolor=ft.Colors.AMBER_900,
                            color=ft.Colors.WHITE,
                            on_click=lambda e: open_quick_restock_modal(low_stocks[0]["id"], low_stocks[0]["nama_produk"], low_stocks[0]["stok"])
                        )
                    ]
                )
            )
        else:
            low_stock_banner.visible = False

        # Brand Bars
        brand_bars_column.controls.clear()
        brand_bars_mobile_col.controls.clear()
        brands_data = summary.get("revenue_by_brand", [])
        if brands_data:
            for b in brands_data:
                pct = b.get("persen", 0) / 100
                m_txt = f"{b.get('merek', '-')} ({b.get('qty', 0)} Unit)"
                s_txt = f"{format_rupiah(b.get('subtotal', 0))} ({b.get('persen', 0)}%)"
                # Desktop
                brand_bars_column.controls.append(
                    ft.Container(
                        padding=8,
                        bgcolor=ft.Colors.GREY_50,
                        border_radius=8,
                        content=ft.Column(
                            spacing=3,
                            controls=[
                                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text(m_txt, weight=ft.FontWeight.BOLD, size=11), ft.Text(s_txt, weight=ft.FontWeight.BOLD, size=11, color=ft.Colors.BLUE_900)]),
                                ft.ProgressBar(value=pct, color=ft.Colors.BLUE_700, bgcolor=ft.Colors.BLUE_50, height=6),
                            ]
                        )
                    )
                )
                # Mobile
                brand_bars_mobile_col.controls.append(
                    ft.Container(
                        padding=8,
                        bgcolor=ft.Colors.GREY_50,
                        border_radius=8,
                        content=ft.Column(
                            spacing=3,
                            controls=[
                                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text(m_txt, weight=ft.FontWeight.BOLD, size=11), ft.Text(s_txt, weight=ft.FontWeight.BOLD, size=11, color=ft.Colors.BLUE_900)]),
                                ft.ProgressBar(value=pct, color=ft.Colors.BLUE_700, bgcolor=ft.Colors.BLUE_50, height=6),
                            ]
                        )
                    )
                )
        else:
            brand_bars_column.controls.append(make_empty_analytics_box(ft.Icons.PIE_CHART_OUTLINE, "Belum Ada Penjualan per Merek", "Data pangsa pasar akan terisi otomatis setelah transaksi."))

        # Category Bars
        category_bars_column.controls.clear()
        category_bars_mobile_col.controls.clear()
        cat_data = summary.get("sales_by_category", [])
        if cat_data:
            for cat in cat_data:
                pct = cat.get("persen", 0) / 100
                c_txt = f"{cat.get('kategori', '-')} ({cat.get('qty', 0)} Unit)"
                s_txt = f"{format_rupiah(cat.get('subtotal', 0))} ({cat.get('persen', 0)}%)"
                # Desktop
                category_bars_column.controls.append(
                    ft.Container(
                        padding=8,
                        bgcolor=ft.Colors.GREY_50,
                        border_radius=8,
                        content=ft.Column(
                            spacing=3,
                            controls=[
                                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text(c_txt, weight=ft.FontWeight.BOLD, size=11), ft.Text(s_txt, weight=ft.FontWeight.BOLD, size=11, color=ft.Colors.RED_700)]),
                                ft.ProgressBar(value=pct, color=ft.Colors.RED_700, bgcolor=ft.Colors.RED_50, height=6),
                            ]
                        )
                    )
                )
                # Mobile
                category_bars_mobile_col.controls.append(
                    ft.Container(
                        padding=8,
                        bgcolor=ft.Colors.GREY_50,
                        border_radius=8,
                        content=ft.Column(
                            spacing=3,
                            controls=[
                                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text(c_txt, weight=ft.FontWeight.BOLD, size=11), ft.Text(s_txt, weight=ft.FontWeight.BOLD, size=11, color=ft.Colors.RED_700)]),
                                ft.ProgressBar(value=pct, color=ft.Colors.RED_700, bgcolor=ft.Colors.RED_50, height=6),
                            ]
                        )
                    )
                )
        else:
            category_bars_column.controls.append(make_empty_analytics_box(ft.Icons.CATEGORY_OUTLINED, "Belum Ada Penjualan per Kategori", "Data perputaran kategori produk akan terisi otomatis."))

        # Payment Bars
        payment_bars_column.controls.clear()
        payment_bars_mobile_col.controls.clear()
        pay_data = summary.get("sales_by_payment", [])
        if pay_data:
            for pay in pay_data:
                pct = pay.get("persen", 0) / 100
                p_txt = f"{pay.get('metode', '-')} ({pay.get('trx_count', 0)} Struk)"
                s_txt = f"{format_rupiah(pay.get('subtotal', 0))} ({pay.get('persen', 0)}%)"
                # Desktop
                payment_bars_column.controls.append(
                    ft.Container(
                        padding=8,
                        bgcolor=ft.Colors.GREY_50,
                        border_radius=8,
                        content=ft.Column(
                            spacing=3,
                            controls=[
                                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text(p_txt, weight=ft.FontWeight.BOLD, size=11), ft.Text(s_txt, weight=ft.FontWeight.BOLD, size=11, color=ft.Colors.GREEN_800)]),
                                ft.ProgressBar(value=pct, color=ft.Colors.GREEN_700, bgcolor=ft.Colors.GREEN_50, height=6),
                            ]
                        )
                    )
                )
                # Mobile
                payment_bars_mobile_col.controls.append(
                    ft.Container(
                        padding=8,
                        bgcolor=ft.Colors.GREY_50,
                        border_radius=8,
                        content=ft.Column(
                            spacing=3,
                            controls=[
                                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text(p_txt, weight=ft.FontWeight.BOLD, size=11), ft.Text(s_txt, weight=ft.FontWeight.BOLD, size=11, color=ft.Colors.GREEN_800)]),
                                ft.ProgressBar(value=pct, color=ft.Colors.GREEN_700, bgcolor=ft.Colors.GREEN_50, height=6),
                            ]
                        )
                    )
                )
        else:
            payment_bars_column.controls.append(make_empty_analytics_box(ft.Icons.PAYMENT_OUTLINED, "Belum Ada Transaksi Pembayaran", "Data metode pembayaran akan terisi otomatis setelah transaksi kasir."))

        # Top 5 Gadgets
        top_products_column.controls.clear()
        top_products_mobile_col.controls.clear()
        top_data = summary.get("top_products", [])
        if top_data:
            for tp in top_data:
                # Desktop
                top_products_column.controls.append(
                    ft.Container(
                        padding=8,
                        bgcolor=ft.Colors.GREY_50,
                        border_radius=8,
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Column([
                                    ft.Text(tp.get("nama_produk", "-"), weight=ft.FontWeight.BOLD, size=11, max_lines=1),
                                    ft.Text(f"Terjual {tp.get('total_qty', 0)} unit", size=9, color=ft.Colors.GREY_600),
                                ], spacing=1),
                                ft.Text(format_rupiah(tp.get("total_revenue", 0)), size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                            ]
                        )
                    )
                )
                # Mobile
                top_products_mobile_col.controls.append(
                    ft.Container(
                        padding=8,
                        bgcolor=ft.Colors.GREY_50,
                        border_radius=8,
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Column([
                                    ft.Text(tp.get("nama_produk", "-"), weight=ft.FontWeight.BOLD, size=11, max_lines=1),
                                    ft.Text(f"Terjual {tp.get('total_qty', 0)} unit", size=9, color=ft.Colors.GREY_600),
                                ], spacing=1),
                                ft.Text(format_rupiah(tp.get("total_revenue", 0)), size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                            ]
                        )
                    )
                )
        else:
            top_products_column.controls.append(make_empty_analytics_box(ft.Icons.STAR_OUTLINE, "Belum Ada Produk Terlaris", "Peringkat gadget terlaris akan terisi otomatis."))

        # Cashier Leaderboard
        cashier_leaderboard_column.controls.clear()
        cashier_leaderboard_mobile_col.controls.clear()
        cashier_data = summary.get("cashier_performance", [])
        if cashier_data:
            for cl in cashier_data:
                # Desktop
                cashier_leaderboard_column.controls.append(
                    ft.Container(
                        padding=8,
                        bgcolor=ft.Colors.GREY_50,
                        border_radius=8,
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Row([
                                    ft.Icon(ft.Icons.BADGE, size=16, color=ft.Colors.RED_700),
                                    ft.Column([
                                        ft.Text(cl.get("kasir", "-"), weight=ft.FontWeight.BOLD, size=11),
                                        ft.Text(f"{cl.get('trx_count', 0)} Transaksi", size=9, color=ft.Colors.GREY_600),
                                    ], spacing=1),
                                ], spacing=6),
                                ft.Text(format_rupiah(cl.get("total_sales", 0)), size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_800),
                            ]
                        )
                    )
                )
                # Mobile
                cashier_leaderboard_mobile_col.controls.append(
                    ft.Container(
                        padding=8,
                        bgcolor=ft.Colors.GREY_50,
                        border_radius=8,
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Row([
                                    ft.Icon(ft.Icons.BADGE, size=16, color=ft.Colors.RED_700),
                                    ft.Column([
                                        ft.Text(cl.get("kasir", "-"), weight=ft.FontWeight.BOLD, size=11),
                                        ft.Text(f"{cl.get('trx_count', 0)} Transaksi", size=9, color=ft.Colors.GREY_600),
                                    ], spacing=1),
                                ], spacing=6),
                                ft.Text(format_rupiah(cl.get("total_sales", 0)), size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_800),
                            ]
                        )
                    )
                )
        else:
            cashier_leaderboard_column.controls.append(make_empty_analytics_box(ft.Icons.BADGE_OUTLINED, "Belum Ada Performa Kasir", "Data pencapaian staf kasir akan terisi otomatis."))

        render_analytics_mobile_card()

        page.update()

    # Initial pill renders
    render_inv_cat_pills()
    render_inv_stok_pills()
    render_time_pills()
    load_all_admin_data()

    # =========================================================================
    # VIEW PANELS DEFINITIONS (DESKTOP & MOBILE)
    # =========================================================================

    # -------------------------------------------------------------------------
    # 1. Dashboard
    # -------------------------------------------------------------------------
    panel_dashboard_desktop = ft.Container(
        padding=20,
        expand=True,
        bgcolor=ft.Colors.BLUE_GREY_50,
        content=ft.Column(
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            spacing=14,
            controls=[
                ft.Text("Dashboard Analitik Finansial & Performa Retail (Pandas Engine)", size=20, weight=ft.FontWeight.BOLD),
                ft.Text("Monitoring real-time omzet bersih, laba kotor toko, perputaran stok, dan loyalitas pelanggan.", color=ft.Colors.GREY_700),
                low_stock_banner,
                kpi_cards_grid,
                ft.Divider(height=10),
                ft.Row(
                    alignment=ft.MainAxisAlignment.START,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    spacing=16,
                    controls=[
                        ft.Container(
                            expand=True,
                            content=ft.Column([
                                ft.Text("Pangsa Pasar per Merek (Brand Share)", size=15, weight=ft.FontWeight.BOLD),
                                brand_bars_column,
                            ])
                        ),
                        ft.Container(
                            expand=True,
                            content=ft.Column([
                                ft.Text("Penjualan per Kategori Produk", size=15, weight=ft.FontWeight.BOLD),
                                category_bars_column,
                            ])
                        ),
                    ]
                ),
                ft.Row(
                    alignment=ft.MainAxisAlignment.START,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    spacing=16,
                    controls=[
                        ft.Container(
                            expand=True,
                            content=ft.Column([
                                ft.Text("Metode Pembayaran Pelanggan", size=15, weight=ft.FontWeight.BOLD),
                                payment_bars_column,
                            ])
                        ),
                        ft.Container(
                            expand=True,
                            content=ft.Column([
                                ft.Text("Top 5 Gadget Terlaris", size=15, weight=ft.FontWeight.BOLD),
                                top_products_column,
                            ])
                        ),
                        ft.Container(
                            expand=True,
                            content=ft.Column([
                                ft.Text("Performa Kasir & Staf", size=15, weight=ft.FontWeight.BOLD),
                                cashier_leaderboard_column,
                            ])
                        ),
                    ]
                )
            ]
        )
    )

    panel_dashboard_mobile = ft.Container(
        padding=12,
        expand=True,
        bgcolor=ft.Colors.BLUE_GREY_50,
        content=ft.Column(
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            spacing=12,
            controls=[
                low_stock_banner,
                kpi_dashboard_mobile_grid,
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Row([
                            ft.Icon(ft.Icons.BAR_CHART, color=ft.Colors.RED_700, size=18),
                            ft.Text("Analisis & Statistik Retail", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_900),
                        ], spacing=6),
                        ft.Container(
                            padding=ft.Padding(8, 2, 8, 2),
                            bgcolor=ft.Colors.RED_50,
                            border_radius=10,
                            content=ft.Text("Real-Time", size=9, color=ft.Colors.RED_700, weight=ft.FontWeight.BOLD),
                        )
                    ]
                ),
                analytics_pills_row,
                analytics_mobile_display_card,
            ]
        )
    )

    # -------------------------------------------------------------------------
    # 2. Master Inventaris
    # -------------------------------------------------------------------------
    panel_inventaris_desktop = ft.Container(
        padding=16,
        expand=True,
        bgcolor=ft.Colors.BLUE_GREY_50,
        content=ft.Column(
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            spacing=14,
            controls=[
                ft.Row(
                    wrap=True,
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Column([
                            ft.Text("Manajemen Master Produk & Inventaris Toko", size=18, weight=ft.FontWeight.BOLD),
                            ft.Text("Kelola SKU, HPP modal, harga jual promo, nomor seri IMEI, dan kartu stok restock.", color=ft.Colors.GREY_700, size=11),
                        ], spacing=2),
                        ft.FilledButton(
                            "+ Tambah Produk Baru",
                            icon=ft.Icons.ADD_BOX,
                            bgcolor=ft.Colors.RED_700,
                            color=ft.Colors.WHITE,
                            height=38,
                            on_click=open_modal_tambah_produk,
                        ),
                    ]
                ),
                ft.Divider(height=1),
                ft.Row(wrap=True, spacing=10, controls=[in_search_prod, dd_filter_kat, dd_filter_stok]),
                ft.Row(scroll=ft.ScrollMode.AUTO, controls=[tabel_inventaris]),
            ]
        )
    )

    panel_inventaris_mobile = ft.Container(
        padding=12,
        expand=True,
        bgcolor=ft.Colors.BLUE_GREY_50,
        content=ft.Column(
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            spacing=10,
            controls=[
                in_search_prod_mobile,
                inv_cat_pills_row,
                inv_stok_pills_row,
                ft.FilledButton(
                    "+ Tambah Produk Baru",
                    icon=ft.Icons.ADD_BOX,
                    bgcolor=ft.Colors.RED_700,
                    color=ft.Colors.WHITE,
                    height=38,
                    on_click=open_modal_tambah_produk,
                ),
                txt_inv_mobile_summary,
                inventaris_mobile_list,
            ]
        )
    )

    # -------------------------------------------------------------------------
    # 3. Audit Transaksi Kasir & CSV
    # -------------------------------------------------------------------------
    panel_laporan_desktop = ft.Container(
        padding=20,
        expand=True,
        bgcolor=ft.Colors.BLUE_GREY_50,
        content=ft.Column(
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            spacing=14,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Column([
                            ft.Text("Audit Riwayat Transaksi & Struk Kasir", size=20, weight=ft.FontWeight.BOLD),
                            ft.Text("Audit trail seluruh transaksi kasir, rincian diskon promo, dan ekspor CSV.", color=ft.Colors.GREY_700),
                        ]),
                        ft.FilledButton(
                            "Export CSV (Excel)",
                            icon=ft.Icons.DOWNLOAD,
                            bgcolor=ft.Colors.GREEN_700,
                            color=ft.Colors.WHITE,
                            on_click=export_csv_laporan,
                        )
                    ]
                ),
                ft.Divider(height=1),
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Row([cari_laporan, dd_filter_waktu]),
                        ft.Row([txt_rekap_omzet, ft.Text("•", color=ft.Colors.GREY_500), txt_rekap_trx]),
                    ]
                ),
                tabel_laporan,
            ]
        )
    )

    panel_laporan_mobile = ft.Container(
        padding=12,
        expand=True,
        bgcolor=ft.Colors.BLUE_GREY_50,
        content=ft.Column(
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            spacing=10,
            controls=[
                cari_laporan_mobile,
                time_pills_row,
                kpi_laporan_mobile_grid,
                ft.FilledButton(
                    "📥 Unduh Laporan CSV (Excel)",
                    icon=ft.Icons.DOWNLOAD,
                    bgcolor=ft.Colors.GREEN_700,
                    color=ft.Colors.WHITE,
                    height=38,
                    on_click=export_csv_laporan,
                ),
                ft.Text("Daftar Riwayat Struk Kasir", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_800),
                laporan_mobile_list,
            ]
        )
    )

    # -------------------------------------------------------------------------
    # 4. Member CRM & Vouchers
    # -------------------------------------------------------------------------
    panel_crm_voucher_desktop = ft.Container(
        padding=20,
        expand=True,
        bgcolor=ft.Colors.BLUE_GREY_50,
        content=ft.Column(
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            spacing=14,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Column([
                            ft.Text("Customer Relationship Management (CRM) & Poin Loyalty", size=20, weight=ft.FontWeight.BOLD),
                            ft.Text("Data member resmi Erafone Club, riwayat belanja, dan akumulasi poin loyalty.", color=ft.Colors.GREY_700),
                        ]),
                        ft.FilledButton(
                            "+ Daftarkan Member Baru",
                            icon=ft.Icons.PERSON_ADD,
                            bgcolor=ft.Colors.BLUE_900,
                            color=ft.Colors.WHITE,
                            on_click=open_modal_tambah_member,
                        )
                    ]
                ),
                tabel_member,
                ft.Divider(height=15),
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Column([
                            ft.Text("Kupon & Voucher Diskon Promosi", size=20, weight=ft.FontWeight.BOLD),
                            ft.Text("Konfigurasi kupon promo kasir untuk meningkatkan nilai transaksi belanja.", color=ft.Colors.GREY_700),
                        ]),
                        ft.FilledButton(
                            "+ Buat Kupon Baru",
                            icon=ft.Icons.ADD_CARD,
                            bgcolor=ft.Colors.RED_700,
                            color=ft.Colors.WHITE,
                            on_click=open_modal_tambah_voucher,
                        )
                    ]
                ),
                tabel_voucher,
            ]
        )
    )

    panel_crm_voucher_mobile = ft.Container(
        padding=12,
        expand=True,
        bgcolor=ft.Colors.BLUE_GREY_50,
        content=ft.Column(
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            spacing=10,
            controls=[
                crm_mobile_switcher_row,
                crm_mobile_content,
            ]
        )
    )

    # -------------------------------------------------------------------------
    # 5. Staf & Pengaturan Toko
    # -------------------------------------------------------------------------
    panel_settings_desktop = ft.Container(
        padding=20,
        expand=True,
        bgcolor=ft.Colors.BLUE_GREY_50,
        content=ft.Column(
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            spacing=14,
            controls=[
                ft.Text("Manajemen Akun Staf Toko (Admin, Kasir, Manager)", size=20, weight=ft.FontWeight.BOLD),
                tabel_user,
                ft.Divider(height=15),
                ft.Text("Profil Cabang Megastore & Format Struk", size=20, weight=ft.FontWeight.BOLD),
                ft.Row([set_nama, set_cabang]),
                ft.Row([set_alamat, set_telepon]),
                ft.Row([set_qris, set_footer]),
                ft.FilledButton("Simpan Pengaturan Toko", bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE, on_click=simpan_pengaturan),
            ]
        )
    )

    panel_settings_mobile = ft.Container(
        padding=12,
        expand=True,
        bgcolor=ft.Colors.BLUE_GREY_50,
        content=ft.Column(
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            spacing=10,
            controls=[
                settings_mobile_switcher_row,
                settings_mobile_content,
            ]
        )
    )

    # Root Switcher Containers
    panel_dashboard = ft.Container(content=panel_dashboard_desktop, expand=True)
    panel_inventaris = ft.Container(content=panel_inventaris_desktop, expand=True)
    panel_laporan = ft.Container(content=panel_laporan_desktop, expand=True)
    panel_crm_voucher = ft.Container(content=panel_crm_voucher_desktop, expand=True)
    panel_settings = ft.Container(content=panel_settings_desktop, expand=True)

    def set_admin_responsive(is_desktop: bool):
        is_desktop_view[0] = is_desktop
        panel_dashboard.content = panel_dashboard_desktop if is_desktop else panel_dashboard_mobile
        panel_inventaris.content = panel_inventaris_desktop if is_desktop else panel_inventaris_mobile
        panel_laporan.content = panel_laporan_desktop if is_desktop else panel_laporan_mobile
        panel_crm_voucher.content = panel_crm_voucher_desktop if is_desktop else panel_crm_voucher_mobile
        panel_settings.content = panel_settings_desktop if is_desktop else panel_settings_mobile
        load_all_admin_data()

    admin_panels = {
        "dashboard": panel_dashboard,
        "inventaris": panel_inventaris,
        "laporan": panel_laporan,
        "crm_voucher": panel_crm_voucher,
        "settings": panel_settings,
    }

    return admin_panels, load_all_admin_data, set_admin_responsive
