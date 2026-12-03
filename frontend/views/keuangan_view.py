import flet as ft
from datetime import datetime
from backend.database import get_connection
from analytics.analyzer import get_sales_summary
from frontend.components.product_card import format_rupiah

if not hasattr(ft.border, "all") and hasattr(ft, "Border") and hasattr(ft.Border, "all"):
    ft.border.all = ft.Border.all

def create_keuangan_view(page: ft.Page, on_open_menu=None):
    selected_period = ["Semua"]
    is_desktop_view = [False]

    # =========================================================================
    # HEADER SCREEN 3: LAPORAN KEUANGAN (MERAH)
    # =========================================================================
    header = ft.Container(
        bgcolor=ft.Colors.RED_700,
        padding=ft.Padding(left=16, top=14, right=16, bottom=14),
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Row(
                    spacing=10,
                    controls=[
                        ft.IconButton(ft.Icons.MENU, icon_color=ft.Colors.WHITE, on_click=on_open_menu),
                        ft.Column(
                            spacing=1,
                            controls=[
                                ft.Text("Laporan Keuangan", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                ft.Text("Analisis keuangan bisnis Anda", size=11, color=ft.Colors.WHITE_70),
                            ]
                        )
                    ]
                ),
                ft.Container(
                    padding=8,
                    bgcolor="#33FFFFFF",
                    border_radius=10,
                    content=ft.Icon(ft.Icons.SAVINGS, color=ft.Colors.WHITE, size=20),
                )
            ]
        )
    )

    # Time Filter Pills
    filter_pills_row = ft.Row(spacing=8, scroll=ft.ScrollMode.AUTO)

    # Card P&L Container
    pnl_card_box = ft.Container()

    # 4 Metrik Penting
    metrics_grid = ft.Column(spacing=10)

    # Breakdown Bars (Kategori)
    breakdown_column = ft.Column(spacing=6)

    # Breakdown Metode Pembayaran (Desktop)
    payment_column = ft.Column(spacing=6)

    def render_filter_pills():
        filter_pills_row.controls.clear()
        periods = ["Semua", "Hari Ini", "Minggu Ini", "Bulan Ini"]
        for p in periods:
            is_active = (p == selected_period[0])
            bg = ft.Colors.RED_700 if is_active else ft.Colors.WHITE
            fg = ft.Colors.WHITE if is_active else ft.Colors.GREY_800
            pill = ft.Container(
                padding=ft.Padding(left=16, top=7, right=16, bottom=7),
                bgcolor=bg,
                border_radius=20,
                border=ft.Border.all(1, ft.Colors.RED_700 if is_active else ft.Colors.GREY_300),
                ink=True,
                on_click=lambda e, pr=p: set_period(pr),
                content=ft.Text(p, size=11, weight=ft.FontWeight.BOLD, color=fg),
            )
            filter_pills_row.controls.append(pill)

    def set_period(p):
        selected_period[0] = p
        render_filter_pills()
        load_financial_data()
        page.update()

    def make_metric_card(title, value, icon, bg_color, icon_color):
        return ft.Container(
            expand=True,
            padding=12,
            bgcolor=bg_color,
            border_radius=14,
            content=ft.Column(
                spacing=4,
                controls=[
                    ft.Icon(icon, size=18, color=icon_color),
                    ft.Text(title, size=10, color=ft.Colors.GREY_700),
                    ft.Text(value, size=14, weight=ft.FontWeight.BOLD),
                ]
            )
        )

    def load_financial_data():
        summary = get_sales_summary()
        tot_rev = summary.get("total_revenue", 0)
        tot_profit = summary.get("total_profit", 0)
        tot_disc = summary.get("total_discount", 0)
        tot_qty = summary.get("total_qty", 0)
        tot_trx = summary.get("total_trx", 0)
        aov = summary.get("aov", 0)
        margin = summary.get("profit_margin", 0.0)

        # Hitung HPP (Estimasi atau Riil)
        hpp_val = max(0, tot_rev - tot_profit)
        gross_profit = tot_rev - hpp_val
        net_profit = max(0, gross_profit - tot_disc)
        net_margin = round((net_profit / tot_rev * 100), 1) if tot_rev > 0 else 0.0

        # 1. Card P&L Persis seperti di gambar (Screen 3)
        pnl_card_box.content = ft.Card(
            elevation=1,
            content=ft.Container(
                padding=16,
                border_radius=16,
                bgcolor=ft.Colors.WHITE,
                content=ft.Column(
                    spacing=6,
                    controls=[
                        ft.Text("Laporan Keuangan (P&L)", size=13, weight=ft.FontWeight.BOLD),
                        ft.Divider(height=6),
                        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Pendapatan Penjualan", size=11, color=ft.Colors.GREY_700), ft.Text(format_rupiah(tot_rev), size=12, weight=ft.FontWeight.BOLD)]),
                        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Harga Pokok Penjualan", size=11, color=ft.Colors.GREY_700), ft.Text(f"-{format_rupiah(hpp_val)}", size=12, color=ft.Colors.RED_700, weight=ft.FontWeight.BOLD)]),
                        ft.Divider(height=4),
                        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                            ft.Column([ft.Text("Laba Kotor", size=11, weight=ft.FontWeight.BOLD), ft.Text(f"{margin}% Margin Kotor", size=9, color=ft.Colors.GREY_600)], spacing=0),
                            ft.Text(format_rupiah(gross_profit), size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900)
                        ]),
                        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Diskon Promo Toko", size=11, color=ft.Colors.GREY_700), ft.Text(f"-{format_rupiah(tot_disc)}", size=12, color=ft.Colors.RED_700, weight=ft.FontWeight.BOLD)]),
                        ft.Divider(height=4),
                        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                            ft.Column([ft.Text("LABA BERSIH", size=12, weight=ft.FontWeight.BOLD), ft.Text(f"{net_margin}% Net Margin", size=9, color=ft.Colors.GREEN_800)], spacing=0),
                            ft.Text(format_rupiah(net_profit), size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_700)
                        ]),
                    ]
                )
            )
        )

        # 2. Metrik Penting
        m_trx = make_metric_card("Transaksi", f"{tot_trx}", ft.Icons.RECEIPT, "#FEE2E2", ft.Colors.RED_700)
        m_qty = make_metric_card("Item Terjual", f"{tot_qty}", ft.Icons.SHOPPING_BAG, "#FEF9C3", ft.Colors.AMBER_700)
        m_aov = make_metric_card("Rata-rata Transaksi", format_rupiah(aov), ft.Icons.TRENDING_UP, "#DCFCE7", ft.Colors.GREEN_700)
        m_disc = make_metric_card("Total Diskon", format_rupiah(tot_disc), ft.Icons.DISCOUNT, "#F3E8FF", ft.Colors.PURPLE_700)

        if is_desktop_view[0]:
            metrics_grid.controls = [
                ft.Row(spacing=12, controls=[m_trx, m_qty, m_aov, m_disc])
            ]
        else:
            metrics_grid.controls = [
                ft.Row(spacing=10, controls=[m_trx, m_qty]),
                ft.Row(spacing=10, controls=[m_aov, m_disc]),
            ]

        # 3. Ringkasan Kategori
        breakdown_column.controls.clear()
        breakdown_column.controls.append(ft.Text("Penjualan Berdasarkan Kategori", size=12, weight=ft.FontWeight.BOLD))
        categories = summary.get("sales_by_category", [])
        if not categories:
            breakdown_column.controls.append(ft.Text("Belum ada data kategori penjualan.", size=11, color=ft.Colors.GREY_600))
        else:
            for cat in categories[:4]:
                pct = cat.get("persen", 0) / 100
                breakdown_column.controls.append(
                    ft.Container(
                        padding=8,
                        bgcolor=ft.Colors.WHITE,
                        border_radius=8,
                        content=ft.Column(
                            spacing=3,
                            controls=[
                                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                                    ft.Text(cat.get("kategori", "-"), size=11, weight=ft.FontWeight.BOLD),
                                    ft.Text(format_rupiah(cat.get("subtotal", 0)), size=11, color=ft.Colors.RED_700, weight=ft.FontWeight.BOLD),
                                ]),
                                ft.ProgressBar(value=pct, color=ft.Colors.RED_700, bgcolor=ft.Colors.RED_50, height=6),
                            ]
                        )
                    )
                )

        # 4. Distribusi Metode Pembayaran (Desktop)
        payment_column.controls.clear()
        payment_column.controls.append(ft.Text("Metode Pembayaran", size=12, weight=ft.FontWeight.BOLD))
        payments = summary.get("sales_by_payment", [])
        if not payments:
            payment_column.controls.append(ft.Text("Belum ada data pembayaran.", size=11, color=ft.Colors.GREY_600))
        else:
            for p in payments[:4]:
                pct = p.get("persen", 0) / 100
                payment_column.controls.append(
                    ft.Container(
                        padding=8,
                        bgcolor=ft.Colors.WHITE,
                        border_radius=8,
                        content=ft.Column(
                            spacing=3,
                            controls=[
                                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[
                                    ft.Text(str(p.get("metode", "-")).upper(), size=11, weight=ft.FontWeight.BOLD),
                                    ft.Text(f"{p.get('count', 0)}x ({format_rupiah(p.get('total', 0))})", size=11, color=ft.Colors.BLUE_900, weight=ft.FontWeight.BOLD),
                                ]),
                                ft.ProgressBar(value=pct, color=ft.Colors.BLUE_800, bgcolor=ft.Colors.BLUE_50, height=6),
                            ]
                        )
                    )
                )

    render_filter_pills()
    load_financial_data()

    # Mobile Layout (Vertical scrollable stack persis Screen 3)
    mobile_content = ft.Container(
        padding=ft.Padding(left=16, top=12, right=16, bottom=12),
        expand=True,
        content=ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=12,
            controls=[
                filter_pills_row,
                pnl_card_box,
                ft.Text("Metrik Penting", size=13, weight=ft.FontWeight.BOLD),
                metrics_grid,
                ft.Divider(height=1),
                breakdown_column,
            ]
        )
    )

    # Desktop Layout (Widescreen Dashboard)
    desktop_content = ft.Container(
        padding=16,
        expand=True,
        content=ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=16,
            controls=[
                filter_pills_row,
                metrics_grid,
                ft.Row(
                    spacing=16,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    controls=[
                        ft.Container(
                            expand=6,
                            content=pnl_card_box,
                        ),
                        ft.Container(
                            expand=6,
                            content=ft.Column(
                                spacing=12,
                                controls=[
                                    breakdown_column,
                                    ft.Divider(height=1),
                                    payment_column,
                                ]
                            )
                        )
                    ]
                )
            ]
        )
    )

    body_container = ft.Container(content=mobile_content, expand=True)

    def set_responsive_mode(is_desktop: bool):
        is_desktop_view[0] = is_desktop
        if is_desktop:
            body_container.content = desktop_content
        else:
            body_container.content = mobile_content
        load_financial_data()

    view_container = ft.Container(
        expand=True,
        bgcolor=ft.Colors.BLUE_GREY_50,
        content=ft.Column(
            spacing=0,
            expand=True,
            controls=[
                header,
                body_container,
            ]
        )
    )

    return view_container, load_financial_data, set_responsive_mode
