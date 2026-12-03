import sys
import os

# Otomatis mendaftarkan root workspace agar seluruh package backend, frontend & analytics terbaca
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import flet as ft

# Compatibility shims for Flet versions
if not hasattr(ft, "ElevatedButton") and hasattr(ft, "FilledButton"):
    ft.ElevatedButton = ft.FilledButton
if not hasattr(ft.border, "all") and hasattr(ft, "Border") and hasattr(ft.Border, "all"):
    ft.border.all = ft.Border.all
if not hasattr(ft.Colors, "WHITE70") and hasattr(ft.Colors, "WHITE_70"):
    ft.Colors.WHITE70 = ft.Colors.WHITE_70
if not hasattr(ft.Colors, "BLACK12") and hasattr(ft.Colors, "BLACK_12"):
    ft.Colors.BLACK12 = ft.Colors.BLACK_12

from backend.database import get_connection
from backend.models import init_db
from backend.seed import seed_data
from frontend.views.kasir_view import create_kasir_view
from frontend.views.transaksi_view import create_transaksi_view
from frontend.views.keuangan_view import create_keuangan_view
from frontend.views.kelola_produk_view import create_kelola_produk_view
from frontend.views.admin_view import create_admin_view
from frontend.views.display_view import create_display_view

def main(page: ft.Page):
    init_db()
    seed_data()

    page.title = "Erafone Smart Retail - Kasly POS & Admin Edition (Red Theme)"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.window.width = 1120
    page.window.height = 780
    page.window.min_width = 380
    page.window.min_height = 600
    page.padding = 0

    current_user = {"username": "", "role": "", "nama_lengkap": ""}
    is_desktop_mode = [True]  # State Desktop vs Mobile
    manual_override = [False] # Apakah user memilih mode secara manual
    active_tab_idx = [0]      # 0-3 Kasir, 10-14 Admin

    def get_user():
        return current_user

    # Root Container
    root_container = ft.Container(expand=True, bgcolor=ft.Colors.BLUE_GREY_100)

    # =========================================================================
    # FORM LOGIN ELEGAN
    # =========================================================================
    in_user = ft.TextField(
        label="Username",
        width=320,
        prefix_icon=ft.Icons.PERSON,
        border_radius=10,
        dense=True,
    )
    in_pass = ft.TextField(
        label="Password",
        password=True,
        can_reveal_password=True,
        width=320,
        prefix_icon=ft.Icons.LOCK,
        border_radius=10,
        dense=True,
    )
    login_err = ft.Text("", color=ft.Colors.RED_700, weight=ft.FontWeight.BOLD, size=11)

    def proses_logout(e=None):
        current_user["username"] = ""
        current_user["role"] = ""
        current_user["nama_lengkap"] = ""
        in_user.value = ""
        in_pass.value = ""
        login_err.value = ""
        show_login_view()

    # =========================================================================
    # INISIALISASI VIEW POS & VIEW ADMIN BACKOFFICE
    # =========================================================================
    app_body = ft.Container(expand=True)

    def on_transaction_done():
        r_kasir()
        r_trx()
        r_keu()
        r_prod()
        load_admin_data()

    # View 1: Kasir POS
    v_kasir, r_kasir, show_receipt_fn, set_kasir_responsive = create_kasir_view(
        page, on_transaction_done, get_user, lambda e: open_main_drawer()
    )

    # View 2: Laporan Transaksi
    v_trx, r_trx, set_trx_responsive = create_transaksi_view(
        page, lambda e: open_main_drawer(), on_view_receipt=lambda tid: view_receipt_by_id(tid)
    )

    # View 3: Laporan Keuangan (P&L)
    v_keu, r_keu, set_keu_responsive = create_keuangan_view(
        page, lambda e: open_main_drawer()
    )

    # View 4: Kelola Produk & Stok
    v_prod, r_prod, set_prod_responsive = create_kelola_produk_view(
        page, lambda e: open_main_drawer(), on_inventory_changed=on_transaction_done
    )

    # View 5: Display Kiosk
    v_display, r_display = create_display_view(page)

    def view_receipt_by_id(tid):
        conn = get_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM transactions WHERE id = ?", (tid,))
        row = c.fetchone()
        conn.close()
        if row:
            t = dict(row)
            show_receipt_fn(
                t["id"], t["no_invoice"], t["tanggal"], t.get("kasir", "Kasir"),
                t.get("metode_bayar", "Tunai"), t.get("nominal_diterima", t["total_harga"]), t.get("kembalian", 0)
            )

    # View 6: Admin Backoffice Suite (Dashboard, Inventaris, Laporan, CRM, Settings)
    admin_panels, load_admin_data, set_admin_responsive = create_admin_view(
        page, on_inventory_change=on_transaction_done, on_view_receipt=lambda tid: view_receipt_by_id(tid)
    )

    def apply_responsive_to_views(is_desktop: bool):
        set_kasir_responsive(is_desktop)
        set_trx_responsive(is_desktop)
        set_keu_responsive(is_desktop)
        set_prod_responsive(is_desktop)
        set_admin_responsive(is_desktop)

    # =========================================================================
    # MOBILE HEADER UNTUK VIEW ADMIN
    # =========================================================================
    def make_admin_mobile_header(title: str, subtitle: str = "Admin Backoffice"):
        return ft.Container(
            bgcolor=ft.Colors.RED_700,
            padding=ft.Padding(left=16, top=14, right=16, bottom=14),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Row(
                        spacing=10,
                        controls=[
                            ft.IconButton(ft.Icons.MENU, icon_color=ft.Colors.WHITE, on_click=lambda e: open_main_drawer()),
                            ft.Column(
                                spacing=1,
                                controls=[
                                    ft.Text(title, size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                    ft.Text(subtitle, size=11, color=ft.Colors.WHITE_70),
                                ]
                            )
                        ]
                    ),
                    ft.Container(
                        padding=8,
                        bgcolor="#33FFFFFF",
                        border_radius=10,
                        content=ft.Icon(ft.Icons.ADMIN_PANEL_SETTINGS, color=ft.Colors.WHITE, size=20),
                    )
                ]
            )
        )

    # =========================================================================
    # BOTTOM NAVIGATION BAR (MOBILE)
    # =========================================================================
    nav_tabs_row = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_AROUND,
        spacing=0,
    )

    def make_nav_item(idx, icon, label):
        is_active = (active_tab_idx[0] == idx)
        color = ft.Colors.RED_700 if is_active else ft.Colors.GREY_600
        return ft.Container(
            padding=ft.Padding(left=8, top=6, right=8, bottom=6),
            ink=True,
            on_click=lambda e: switch_tab(idx),
            content=ft.Column(
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=2,
                controls=[
                    ft.Icon(icon, size=19, color=color),
                    ft.Text(label, size=9, weight=ft.FontWeight.BOLD if is_active else ft.FontWeight.NORMAL, color=color),
                ]
            )
        )

    def render_bottom_nav():
        is_admin = (current_user.get("role") == "admin")
        if is_admin:
            nav_tabs_row.controls = [
                make_nav_item(10, ft.Icons.DASHBOARD, "Dashboard"),
                make_nav_item(11, ft.Icons.INVENTORY, "Inventaris"),
                make_nav_item(12, ft.Icons.RECEIPT_LONG, "Audit"),
                make_nav_item(13, ft.Icons.LOYALTY, "CRM"),
                make_nav_item(14, ft.Icons.SETTINGS, "Toko"),
            ]
        else:
            nav_tabs_row.controls = [
                make_nav_item(0, ft.Icons.POINT_OF_SALE, "Kasir"),
                make_nav_item(1, ft.Icons.RECEIPT_LONG, "Transaksi"),
                make_nav_item(2, ft.Icons.SAVINGS, "Keuangan"),
                make_nav_item(3, ft.Icons.INVENTORY_2, "Produk"),
            ]

    bottom_bar = ft.Container(
        height=58,
        bgcolor=ft.Colors.WHITE,
        border=ft.Border(top=ft.BorderSide(1, ft.Colors.GREY_200)),
        content=nav_tabs_row,
    )

    # Phone Frame Container (Mobile View Centered)
    phone_frame = ft.Container(
        width=460,
        expand=True,
        bgcolor=ft.Colors.WHITE,
        border_radius=16,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        shadow=ft.BoxShadow(spread_radius=2, blur_radius=12, color=ft.Colors.BLACK_12),
        content=ft.Column(
            spacing=0,
            expand=True,
            controls=[
                app_body,
                bottom_bar,
            ]
        )
    )

    # =========================================================================
    # SIDEBAR NAVIGATION (DESKTOP MODE)
    # =========================================================================
    sidebar_items_col = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO)
    txt_desktop_header_title = ft.Text("Kasir Retail Erafone", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_800)
    sidebar_brand_title = ft.Text("ERAFONE POS", color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD, size=14)
    sidebar_brand_subtitle = ft.Text("Smart Retail System", color=ft.Colors.WHITE_70, size=10)
    sidebar_brand_icon = ft.Icon(ft.Icons.STOREFRONT, color=ft.Colors.WHITE, size=24)
    txt_user_name = ft.Text("Kasir Erafone", size=11, weight=ft.FontWeight.BOLD, max_lines=1)
    txt_user_role = ft.Text("Online • KASIR", size=9, color=ft.Colors.GREY_600)

    def make_sidebar_item(idx, icon, label):
        is_active = (active_tab_idx[0] == idx)
        bg = ft.Colors.RED_700 if is_active else ft.Colors.TRANSPARENT
        fg = ft.Colors.WHITE if is_active else ft.Colors.GREY_800
        icon_fg = ft.Colors.WHITE if is_active else ft.Colors.RED_700

        return ft.Container(
            padding=ft.Padding(left=12, top=9, right=12, bottom=9),
            border_radius=8,
            bgcolor=bg,
            ink=True,
            on_click=lambda e: switch_tab(idx),
            content=ft.Row(
                spacing=10,
                controls=[
                    ft.Icon(icon, size=17, color=icon_fg),
                    ft.Text(label, size=12, weight=ft.FontWeight.BOLD if is_active else ft.FontWeight.NORMAL, color=fg),
                ]
            )
        )

    def make_section_label(text):
        return ft.Container(
            padding=ft.Padding(left=8, top=10, right=8, bottom=2),
            content=ft.Text(text, size=10, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_500),
        )

    def render_sidebar():
        is_admin = (current_user.get("role") == "admin")
        txt_user_name.value = current_user.get("nama_lengkap") or ("Admin Utama" if is_admin else "Kasir Erafone")

        if is_admin:
            sidebar_brand_title.value = "ERAFONE ADMIN"
            sidebar_brand_subtitle.value = "Backoffice & Management"
            sidebar_brand_icon.name = ft.Icons.ADMIN_PANEL_SETTINGS
            txt_user_role.value = "Online • ADMINISTRATOR"

            sidebar_items_col.controls = [
                make_section_label("DASHBOARD & ANALISIS"),
                make_sidebar_item(10, ft.Icons.DASHBOARD, "Dashboard Analitik"),
                make_section_label("MASTER DATA & INVENTARIS"),
                make_sidebar_item(11, ft.Icons.INVENTORY_2, "Master Inventaris & Stok"),
                make_sidebar_item(12, ft.Icons.RECEIPT_LONG, "Audit Transaksi (CSV)"),
                make_sidebar_item(13, ft.Icons.LOYALTY, "Member CRM & Kupon"),
                make_sidebar_item(14, ft.Icons.SETTINGS, "Staf & Pengaturan Toko"),
                ft.Divider(height=12, color=ft.Colors.GREY_200),
                ft.Container(
                    padding=ft.Padding(left=12, top=8, right=12, bottom=8),
                    border_radius=8,
                    ink=True,
                    on_click=lambda e: show_kiosk_display(),
                    content=ft.Row(
                        spacing=10,
                        controls=[
                            ft.Icon(ft.Icons.DEVICES, size=17, color=ft.Colors.BLUE_900),
                            ft.Text("Kiosk Display", size=12, color=ft.Colors.BLUE_900, weight=ft.FontWeight.BOLD),
                        ]
                    )
                ),
            ]
        else:
            sidebar_brand_title.value = "ERAFONE POS"
            sidebar_brand_subtitle.value = "Smart Retail System"
            sidebar_brand_icon.name = ft.Icons.STOREFRONT
            txt_user_role.value = "Online • KASIR POS"

            sidebar_items_col.controls = [
                make_section_label("MENU UTAMA KASIR"),
                make_sidebar_item(0, ft.Icons.POINT_OF_SALE, "Kasir POS"),
                make_sidebar_item(1, ft.Icons.RECEIPT_LONG, "Laporan Transaksi"),
                make_sidebar_item(2, ft.Icons.SAVINGS, "Laporan Keuangan"),
                make_sidebar_item(3, ft.Icons.INVENTORY_2, "Kelola Produk"),
                ft.Divider(height=12, color=ft.Colors.GREY_200),
                ft.Container(
                    padding=ft.Padding(left=12, top=8, right=12, bottom=8),
                    border_radius=8,
                    ink=True,
                    on_click=lambda e: show_kiosk_display(),
                    content=ft.Row(
                        spacing=10,
                        controls=[
                            ft.Icon(ft.Icons.DEVICES, size=17, color=ft.Colors.BLUE_900),
                            ft.Text("Kiosk Display", size=12, color=ft.Colors.BLUE_900, weight=ft.FontWeight.BOLD),
                        ]
                    )
                ),
            ]

    # Desktop Workspace Layout
    desktop_workspace = ft.Row(
        spacing=0,
        expand=True,
        controls=[
            # Sidebar Kiri (width=250)
            ft.Container(
                width=250,
                bgcolor=ft.Colors.WHITE,
                border=ft.Border(right=ft.BorderSide(1, ft.Colors.GREY_200)),
                padding=ft.Padding(left=12, top=14, right=12, bottom=14),
                content=ft.Column(
                    spacing=10,
                    expand=True,
                    controls=[
                        # Logo & Brand Header
                        ft.Container(
                            padding=12,
                            bgcolor=ft.Colors.RED_700,
                            border_radius=12,
                            content=ft.Row(
                                spacing=10,
                                controls=[
                                    sidebar_brand_icon,
                                    ft.Column(
                                        spacing=1,
                                        controls=[
                                            sidebar_brand_title,
                                            sidebar_brand_subtitle,
                                        ]
                                    )
                                ]
                            )
                        ),
                        # User Profile Card
                        ft.Container(
                            padding=10,
                            bgcolor=ft.Colors.GREY_50,
                            border_radius=10,
                            border=ft.Border.all(1, ft.Colors.GREY_200),
                            content=ft.Row(
                                spacing=8,
                                controls=[
                                    ft.CircleAvatar(
                                        radius=16,
                                        bgcolor=ft.Colors.RED_100,
                                        content=ft.Icon(ft.Icons.PERSON, color=ft.Colors.RED_700, size=16),
                                    ),
                                    ft.Column(
                                        spacing=1,
                                        expand=True,
                                        controls=[
                                            txt_user_name,
                                            ft.Row(
                                                spacing=4,
                                                controls=[
                                                    ft.Container(width=6, height=6, bgcolor=ft.Colors.GREEN_600, border_radius=3),
                                                    txt_user_role,
                                                ]
                                            ),
                                        ]
                                    )
                                ]
                            )
                        ),
                        # Menu Navigasi
                        ft.Container(
                            expand=True,
                            content=sidebar_items_col,
                        ),
                        # Bawah Sidebar: Mode Switcher & Logout
                        ft.Column(
                            spacing=6,
                            controls=[
                                ft.OutlinedButton(
                                    "📱 Tampilan Mobile",
                                    icon=ft.Icons.SMARTPHONE,
                                    width=224,
                                    on_click=lambda e: toggle_responsive_mode(False),
                                ),
                                ft.FilledButton(
                                    "Logout",
                                    icon=ft.Icons.LOGOUT,
                                    bgcolor=ft.Colors.RED_50,
                                    color=ft.Colors.RED_700,
                                    width=224,
                                    on_click=proses_logout,
                                ),
                            ]
                        )
                    ]
                )
            ),
            # Area Utama Kanan (Desktop Content)
            ft.Container(
                expand=True,
                bgcolor=ft.Colors.BLUE_GREY_50,
                content=ft.Column(
                    spacing=0,
                    expand=True,
                    controls=[
                        # Top Bar Desktop
                        ft.Container(
                            height=52,
                            padding=ft.Padding(left=20, top=0, right=20, bottom=0),
                            bgcolor=ft.Colors.WHITE,
                            border=ft.Border(bottom=ft.BorderSide(1, ft.Colors.GREY_200)),
                            content=ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    txt_desktop_header_title,
                                    ft.Row(
                                        spacing=10,
                                        controls=[
                                            ft.Container(
                                                padding=ft.Padding(left=10, top=4, right=10, bottom=4),
                                                bgcolor=ft.Colors.GREEN_50,
                                                border_radius=8,
                                                content=ft.Row(
                                                    spacing=6,
                                                    tight=True,
                                                    controls=[
                                                        ft.Container(width=7, height=7, bgcolor=ft.Colors.GREEN_600, border_radius=4),
                                                        ft.Text("Sistem Online", size=10, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_800),
                                                    ]
                                                )
                                            ),
                                            ft.FilledButton(
                                                "📱 Switch ke Mobile",
                                                icon=ft.Icons.SMARTPHONE,
                                                bgcolor=ft.Colors.RED_700,
                                                color=ft.Colors.WHITE,
                                                height=34,
                                                on_click=lambda e: toggle_responsive_mode(False),
                                            ),
                                        ]
                                    )
                                ]
                            )
                        ),
                        # Body View Desktop
                        app_body,
                    ]
                )
            )
        ]
    )

    # =========================================================================
    # DRAWER MENU UNTUK MOBILE (DARI TOMBOL HAMBURGER ≡)
    # =========================================================================
    def open_main_drawer(e=None):
        def select_nav(idx):
            page.pop_dialog()
            switch_tab(idx)

        is_admin = (current_user.get("role") == "admin")
        drawer_controls = []

        if is_admin:
            drawer_controls = [
                ft.ListTile(leading=ft.Icon(ft.Icons.DASHBOARD, color=ft.Colors.RED_700), title=ft.Text("1. Dashboard Analitik", size=13), on_click=lambda e: select_nav(10)),
                ft.ListTile(leading=ft.Icon(ft.Icons.INVENTORY_2, color=ft.Colors.RED_700), title=ft.Text("2. Master Inventaris & Stok", size=13), on_click=lambda e: select_nav(11)),
                ft.ListTile(leading=ft.Icon(ft.Icons.RECEIPT_LONG, color=ft.Colors.RED_700), title=ft.Text("3. Audit Transaksi Kasir", size=13), on_click=lambda e: select_nav(12)),
                ft.ListTile(leading=ft.Icon(ft.Icons.LOYALTY, color=ft.Colors.RED_700), title=ft.Text("4. Member CRM & Kupon", size=13), on_click=lambda e: select_nav(13)),
                ft.ListTile(leading=ft.Icon(ft.Icons.SETTINGS, color=ft.Colors.RED_700), title=ft.Text("5. Staf & Pengaturan Toko", size=13), on_click=lambda e: select_nav(14)),
                ft.Divider(height=1),
                ft.ListTile(leading=ft.Icon(ft.Icons.DEVICES, color=ft.Colors.BLUE_900), title=ft.Text("Katalog Display Pengunjung", size=13), on_click=lambda e: (page.pop_dialog(), show_kiosk_display())),
                ft.ListTile(leading=ft.Icon(ft.Icons.COMPUTER, color=ft.Colors.RED_700), title=ft.Text("🖥️ Beralih ke Tampilan Desktop", size=13), on_click=lambda e: (page.pop_dialog(), toggle_responsive_mode(True))),
                ft.ListTile(leading=ft.Icon(ft.Icons.LOGOUT, color=ft.Colors.RED_700), title=ft.Text("Keluar (Logout)", size=13), on_click=lambda e: (page.pop_dialog(), proses_logout())),
            ]
        else:
            drawer_controls = [
                ft.ListTile(leading=ft.Icon(ft.Icons.POINT_OF_SALE, color=ft.Colors.RED_700), title=ft.Text("1. Kasir POS", size=13), on_click=lambda e: select_nav(0)),
                ft.ListTile(leading=ft.Icon(ft.Icons.RECEIPT_LONG, color=ft.Colors.RED_700), title=ft.Text("2. Laporan Transaksi", size=13), on_click=lambda e: select_nav(1)),
                ft.ListTile(leading=ft.Icon(ft.Icons.SAVINGS, color=ft.Colors.RED_700), title=ft.Text("3. Laporan Keuangan (P&L)", size=13), on_click=lambda e: select_nav(2)),
                ft.ListTile(leading=ft.Icon(ft.Icons.INVENTORY_2, color=ft.Colors.RED_700), title=ft.Text("4. Kelola Produk & Stok", size=13), on_click=lambda e: select_nav(3)),
                ft.Divider(height=1),
                ft.ListTile(leading=ft.Icon(ft.Icons.DEVICES, color=ft.Colors.BLUE_900), title=ft.Text("Katalog Display Pengunjung", size=13), on_click=lambda e: (page.pop_dialog(), show_kiosk_display())),
                ft.ListTile(leading=ft.Icon(ft.Icons.COMPUTER, color=ft.Colors.RED_700), title=ft.Text("🖥️ Beralih ke Tampilan Desktop", size=13), on_click=lambda e: (page.pop_dialog(), toggle_responsive_mode(True))),
                ft.ListTile(leading=ft.Icon(ft.Icons.LOGOUT, color=ft.Colors.RED_700), title=ft.Text("Keluar (Logout)", size=13), on_click=lambda e: (page.pop_dialog(), proses_logout())),
            ]

        drawer_dialog = ft.AlertDialog(
            title=ft.Row([
                ft.Container(
                    padding=6,
                    bgcolor=ft.Colors.RED_700,
                    border_radius=8,
                    content=ft.Icon(ft.Icons.ADMIN_PANEL_SETTINGS if is_admin else ft.Icons.STOREFRONT, color=ft.Colors.WHITE, size=20),
                ),
                ft.Column([
                    ft.Text("Erafone Megastore", size=15, weight=ft.FontWeight.BOLD),
                    ft.Text(f"👤 {current_user['nama_lengkap'] or 'Pengguna'} ({'Admin' if is_admin else 'Kasir'})", size=11, color=ft.Colors.GREY_700),
                ], spacing=1),
            ]),
            content=ft.Container(
                width=320,
                content=ft.Column(tight=True, spacing=4, controls=drawer_controls)
            ),
            actions=[ft.TextButton("Tutup", on_click=lambda e: (page.pop_dialog(), page.update()))],
        )
        page.show_dialog(drawer_dialog)
        page.update()

    def switch_tab(idx):
        is_admin = (current_user.get("role") == "admin")
        # Role-Based Access: Penjualan kasir hanya untuk akun kasir, admin fokus pada backoffice & inventaris
        if is_admin and idx < 10:
            idx = 10
        elif not is_admin and idx >= 10:
            idx = 0

        active_tab_idx[0] = idx
        is_desktop = is_desktop_mode[0]

        # TABS KASIR POS (0-3)
        if idx == 0:
            txt_desktop_header_title.value = "Kasir Retail Erafone (POS)"
            r_kasir()
            app_body.content = v_kasir
        elif idx == 1:
            txt_desktop_header_title.value = "Laporan Transaksi & Riwayat Penjualan"
            r_trx()
            app_body.content = v_trx
        elif idx == 2:
            txt_desktop_header_title.value = "Laporan Keuangan & Analisis Laba Rugi (P&L)"
            r_keu()
            app_body.content = v_keu
        elif idx == 3:
            txt_desktop_header_title.value = "Kelola Master Data Produk & Inventori"
            r_prod()
            app_body.content = v_prod

        # TABS ADMIN BACKOFFICE (10-14)
        elif idx == 10:
            txt_desktop_header_title.value = "Executive Admin Dashboard & Analitik Retail"
            load_admin_data()
            if not is_desktop:
                app_body.content = ft.Column([make_admin_mobile_header("Dashboard Analitik", "Monitoring KPI Bisnis"), admin_panels["dashboard"]], expand=True, spacing=0)
            else:
                app_body.content = admin_panels["dashboard"]
        elif idx == 11:
            txt_desktop_header_title.value = "Master Inventaris, SKU, HPP Modal & Seri IMEI"
            load_admin_data()
            if not is_desktop:
                app_body.content = ft.Column([make_admin_mobile_header("Master Inventaris", "Kelola SKU, HPP & Stok"), admin_panels["inventaris"]], expand=True, spacing=0)
            else:
                app_body.content = admin_panels["inventaris"]
        elif idx == 12:
            txt_desktop_header_title.value = "Audit Trail Riwayat Transaksi Kasir & Ekspor CSV"
            load_admin_data()
            if not is_desktop:
                app_body.content = ft.Column([make_admin_mobile_header("Audit Transaksi", "Arsip Struk Kasir & CSV"), admin_panels["laporan"]], expand=True, spacing=0)
            else:
                app_body.content = admin_panels["laporan"]
        elif idx == 13:
            txt_desktop_header_title.value = "Customer CRM Loyalty & Kupon Voucher Promosi"
            load_admin_data()
            if not is_desktop:
                app_body.content = ft.Column([make_admin_mobile_header("CRM & Voucher", "Loyalty Poin & Diskon"), admin_panels["crm_voucher"]], expand=True, spacing=0)
            else:
                app_body.content = admin_panels["crm_voucher"]
        elif idx == 14:
            txt_desktop_header_title.value = "Manajemen Akun Staf & Konfigurasi Toko Cabang"
            load_admin_data()
            if not is_desktop:
                app_body.content = ft.Column([make_admin_mobile_header("Pengaturan Toko", "Staf Kasir & Cabang"), admin_panels["settings"]], expand=True, spacing=0)
            else:
                app_body.content = admin_panels["settings"]

        render_bottom_nav()
        render_sidebar()
        page.update()

    def toggle_responsive_mode(to_desktop: bool):
        is_desktop_mode[0] = to_desktop
        manual_override[0] = True
        apply_layout()

    def apply_layout():
        is_desk = is_desktop_mode[0]
        apply_responsive_to_views(is_desk)

        if is_desk:
            render_sidebar()
            root_container.content = desktop_workspace
        else:
            render_bottom_nav()
            # Buat mobile frame di tengah layar desktop atau full screen jika jendela kecil
            w_frame = 460 if (page.width and page.width > 500) else None
            phone_frame.width = w_frame
            root_container.content = ft.Container(
                expand=True,
                alignment=ft.Alignment(0, 0),
                bgcolor=ft.Colors.BLUE_GREY_100,
                content=ft.Column(
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        # Top bar switch to desktop if screen allows
                        ft.Container(
                            padding=ft.Padding(left=16, top=8, right=16, bottom=0),
                            visible=bool(page.width and page.width > 600),
                            content=ft.Row(
                                alignment=ft.MainAxisAlignment.CENTER,
                                controls=[
                                    ft.FilledButton(
                                        "🖥️ Buka Tampilan Desktop Penuh",
                                        icon=ft.Icons.DESKTOP_WINDOWS,
                                        bgcolor=ft.Colors.RED_700,
                                        color=ft.Colors.WHITE,
                                        height=34,
                                        on_click=lambda e: toggle_responsive_mode(True),
                                    )
                                ]
                            )
                        ),
                        phone_frame,
                    ]
                )
            )

        switch_tab(active_tab_idx[0])
        page.update()

    def on_window_resize(e):
        if not manual_override[0]:
            # Auto responsif berdasarkan ukuran jendela window
            cur_w = page.width or (page.window.width if hasattr(page, "window") else 1120)
            new_mode = (cur_w >= 850)
            if new_mode != is_desktop_mode[0]:
                is_desktop_mode[0] = new_mode
                apply_layout()

    page.on_resize = on_window_resize

    def show_app_workspace():
        cur_w = page.width or 1120
        if not manual_override[0]:
            is_desktop_mode[0] = (cur_w >= 850)

        # ROLE-BASED LANDING PAGE:
        # Jika Login sebagai ADMIN: Buka langsung Dashboard & Analitik Admin (Tab 10)!
        # Jika Login sebagai KASIR: Buka langsung Kasir POS (Tab 0)!
        if current_user.get("role") == "admin":
            active_tab_idx[0] = 10
        else:
            active_tab_idx[0] = 0

        apply_layout()

    def show_kiosk_display():
        if callable(r_display):
            try:
                r_display()
            except Exception:
                pass
        root_container.content = ft.Container(
            expand=True,
            content=ft.Column(
                spacing=0,
                expand=True,
                controls=[
                    ft.Container(
                        bgcolor=ft.Colors.RED_700,
                        padding=ft.Padding(left=16, top=10, right=16, bottom=10),
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Row(
                                    spacing=10,
                                    controls=[
                                        ft.Icon(ft.Icons.DEVICES, color=ft.Colors.WHITE, size=24),
                                        ft.Column(
                                            spacing=2,
                                            tight=True,
                                            controls=[
                                                ft.Text("ERAFONE SMART KIOSK DISPLAY", color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD, size=15),
                                                ft.Text("Mode Katalog Pengunjung Interaktif", color=ft.Colors.WHITE_70, size=11),
                                            ]
                                        )
                                    ]
                                ),
                                ft.FilledButton(
                                    "Keluar ke Login",
                                    icon=ft.Icons.LOGOUT,
                                    bgcolor=ft.Colors.RED_900,
                                    color=ft.Colors.WHITE,
                                    height=36,
                                    tooltip="Keluar dari mode display dan kembali ke halaman login",
                                    on_click=lambda e: proses_logout(),
                                ),
                            ]
                        )
                    ),
                    v_display,
                ]
            )
        )
        page.update()

    # =========================================================================
    # LOGIN FLOW
    # =========================================================================
    def proses_login(e=None):
        u = (in_user.value or "").strip()
        p = (in_pass.value or "").strip()

        if not u or not p:
            login_err.value = "⚠️ Masukkan Username dan Password!"
            page.update()
            return

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ? AND password = ?", (u, p))
        row = cursor.fetchone()
        conn.close()

        if row:
            user_data = dict(row)
            current_user["username"] = str(user_data.get("username", ""))
            current_user["role"] = str(user_data.get("role", "kasir")).lower()
            current_user["nama_lengkap"] = str(user_data.get("nama_lengkap", "User"))
            show_app_workspace()
        else:
            login_err.value = "⚠️ Username atau Password salah!"
            page.update()

    in_pass.on_submit = proses_login

    def quick_login(u, p):
        in_user.value = u
        in_pass.value = p
        login_err.value = ""
        proses_login()

    def show_login_view():
        root_container.content = ft.Container(
            expand=True,
            alignment=ft.Alignment(0, 0),
            bgcolor=ft.Colors.BLUE_GREY_100,
            content=ft.Card(
                elevation=4,
                content=ft.Container(
                    width=380,
                    padding=28,
                    border_radius=16,
                    bgcolor=ft.Colors.WHITE,
                    content=ft.Column(
                        tight=True,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=12,
                        controls=[
                            ft.Container(
                                padding=12,
                                bgcolor=ft.Colors.RED_50,
                                border_radius=40,
                                content=ft.Icon(ft.Icons.STOREFRONT, size=38, color=ft.Colors.RED_700),
                            ),
                            ft.Text("Erafone Retail Management", size=19, weight=ft.FontWeight.BOLD),
                            ft.Text("Smart POS & Executive Backoffice Suite", size=11, color=ft.Colors.GREY_600),
                            ft.Divider(height=6),
                            in_user,
                            in_pass,
                            login_err,
                            ft.FilledButton(
                                "Masuk ke Sistem",
                                width=320,
                                bgcolor=ft.Colors.RED_700,
                                color=ft.Colors.WHITE,
                                on_click=proses_login,
                            ),
                            ft.Row([
                                ft.OutlinedButton("Kasir Demo", on_click=lambda e: quick_login("kasir", "kasir123")),
                                ft.OutlinedButton("Admin Demo", on_click=lambda e: quick_login("admin", "admin123")),
                            ], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
                            ft.Divider(height=6),
                            ft.TextButton(
                                "Masuk Mode Display Kiosk",
                                icon=ft.Icons.DEVICES,
                                icon_color=ft.Colors.BLUE_GREY_700,
                                on_click=lambda e: show_kiosk_display(),
                            ),
                        ]
                    )
                )
            )
        )
        page.update()

    page.add(root_container)
    show_login_view()

if __name__ == "__main__":
    runner = getattr(ft, "app", None) or getattr(ft, "run", None)
    if callable(runner):
        runner(main)
