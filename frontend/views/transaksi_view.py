import flet as ft
from datetime import datetime, timedelta
from backend.database import get_connection
from frontend.components.product_card import format_rupiah

if not hasattr(ft.border, "all") and hasattr(ft, "Border") and hasattr(ft.Border, "all"):
    ft.border.all = ft.Border.all

def create_transaksi_view(page: ft.Page, on_open_menu=None, on_view_receipt=None):
    selected_period = ["Semua"]
    search_keyword = [""]
    is_desktop_view = [False]

    # =========================================================================
    # HEADER SCREEN 2: LAPORAN TRANSAKSI (MERAH)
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
                                ft.Text("Laporan Transaksi", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                ft.Text("Lihat semua transaksi penjualan", size=11, color=ft.Colors.WHITE_70),
                            ]
                        )
                    ]
                ),
                ft.Container(
                    padding=8,
                    bgcolor="#33FFFFFF",
                    border_radius=10,
                    content=ft.Icon(ft.Icons.RECEIPT_LONG, color=ft.Colors.WHITE, size=20),
                )
            ]
        )
    )

    # Time Filter Pills
    filter_pills_row = ft.Row(spacing=8, scroll=ft.ScrollMode.AUTO)

    # Desktop Search Bar
    search_input = ft.TextField(
        hint_text="Cari no invoice / nama pembeli...",
        prefix_icon=ft.Icons.SEARCH,
        dense=True,
        height=38,
        expand=True,
        border_radius=10,
        bgcolor=ft.Colors.WHITE,
        on_change=lambda e: on_search_changed(e.control.value),
    )

    def on_search_changed(val):
        search_keyword[0] = (val or "").strip().lower()
        load_transactions()
        page.update()

    # 4 Metric Cards
    kpi_grid = ft.Column(spacing=10)

    # Feed List Transaksi
    trx_feed_list = ft.ListView(expand=True, spacing=10)

    # Desktop Grid Transaksi
    trx_grid = ft.GridView(
        expand=True,
        runs_count=2,
        max_extent=480,
        child_aspect_ratio=1.75,
        spacing=12,
        run_spacing=12,
    )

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
        load_transactions()
        page.update()

    def make_kpi_card(title, value, icon, bg_color, icon_color, text_color=ft.Colors.GREY_900):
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
                    ft.Text(value, size=14, weight=ft.FontWeight.BOLD, color=text_color),
                ]
            )
        )

    def load_transactions():
        conn = get_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM transactions ORDER BY id DESC")
        all_trxs = [dict(r) for r in c.fetchall()]
        conn.close()

        now_dt = datetime.now()
        period = selected_period[0]

        filtered = []
        for t in all_trxs:
            tgl = str(t.get("tanggal") or "")
            if period == "Hari Ini":
                if not tgl.startswith(now_dt.strftime("%Y-%m-%d")):
                    continue
            elif period == "Minggu Ini":
                try:
                    t_date = datetime.strptime(tgl[:10], "%Y-%m-%d")
                    if (now_dt - t_date).days > 7:
                        continue
                except Exception:
                    pass
            elif period == "Bulan Ini":
                if not tgl.startswith(now_dt.strftime("%Y-%m")):
                    continue

            # Keyword filter
            if search_keyword[0]:
                inv = str(t.get("no_invoice") or "").lower()
                cust = str(t.get("customer_nama") or "").lower()
                if search_keyword[0] not in inv and search_keyword[0] not in cust:
                    continue

            filtered.append(t)

        total_omzet = sum([int(t.get("total_harga") or 0) for t in filtered])
        total_diskon = sum([int(t.get("diskon_nominal") or 0) for t in filtered])
        count_trx = len(filtered)

        # Update KPI Cards:
        # Desktop: 1 Horizontal Row dengan 4 cards
        # Mobile: 2x2 Grid (2 baris berisi masing-masing 2 cards) persis di gambar
        c_trx = make_kpi_card("Total Transaksi", f"{count_trx}", ft.Icons.RECEIPT, "#FEE2E2", ft.Colors.RED_700)
        c_omzet = make_kpi_card("Total Penjualan", format_rupiah(total_omzet), ft.Icons.TRENDING_UP, "#DCFCE7", ft.Colors.GREEN_700, ft.Colors.GREEN_900)
        c_diskon = make_kpi_card("Total Diskon", format_rupiah(total_diskon), ft.Icons.DISCOUNT, "#FEF9C3", ft.Colors.AMBER_700)
        c_periode = make_kpi_card("Periode", period, ft.Icons.CALENDAR_MONTH, "#F3E8FF", ft.Colors.PURPLE_700)

        if is_desktop_view[0]:
            kpi_grid.controls = [
                ft.Row(
                    spacing=12,
                    controls=[c_trx, c_omzet, c_diskon, c_periode]
                )
            ]
        else:
            kpi_grid.controls = [
                ft.Row(spacing=10, controls=[c_trx, c_omzet]),
                ft.Row(spacing=10, controls=[c_diskon, c_periode]),
            ]

        # Render Transaction Cards
        trx_feed_list.controls.clear()
        trx_grid.controls.clear()

        if not filtered:
            empty_msg = ft.Container(
                alignment=ft.Alignment(0, 0),
                padding=30,
                content=ft.Text("Belum ada transaksi pada filter ini.", size=12, color=ft.Colors.GREY_600),
            )
            trx_feed_list.controls.append(empty_msg)
            trx_grid.controls.append(empty_msg)
        else:
            for t in filtered:
                tid = t.get("id")
                inv = t.get("no_invoice") or f"#TRX{tid:08d}"
                tgl_str = str(t.get("tanggal") or "-")
                cust = t.get("customer_nama") or "Pelanggan Umum"
                subtot = int(t.get("subtotal") or t.get("total_harga") or 0)
                diskon_val = int(t.get("diskon_nominal") or 0)
                tot = int(t.get("total_harga") or 0)
                metode = str(t.get("metode_bayar") or "CASH").upper()

                # Badge metode bayar
                if "TUNAI" in metode or "CASH" in metode:
                    pay_bg = ft.Colors.GREEN_50
                    pay_fg = ft.Colors.GREEN_800
                    pay_label = "CASH"
                elif "QRIS" in metode:
                    pay_bg = ft.Colors.PURPLE_50
                    pay_fg = ft.Colors.PURPLE_800
                    pay_label = "EWALLET"
                elif "DEBIT" in metode or "KREDIT" in metode:
                    pay_bg = ft.Colors.BLUE_50
                    pay_fg = ft.Colors.BLUE_800
                    pay_label = "DEBIT/EDC"
                else:
                    pay_bg = ft.Colors.AMBER_50
                    pay_fg = ft.Colors.AMBER_900
                    pay_label = "CICILAN"

                card_trx = ft.Card(
                    elevation=1,
                    content=ft.Container(
                        padding=14,
                        border_radius=14,
                        bgcolor=ft.Colors.WHITE,
                        ink=True,
                        on_click=(lambda e, x=tid: on_view_receipt(x)) if callable(on_view_receipt) else None,
                        content=ft.Column(
                            spacing=6,
                            controls=[
                                # Header Card: #TRX & Badge Metode
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Column(
                                            spacing=1,
                                            controls=[
                                                ft.Text(inv, size=12, weight=ft.FontWeight.BOLD),
                                                ft.Text(tgl_str, size=10, color=ft.Colors.GREY_600),
                                            ]
                                        ),
                                        ft.Container(
                                            padding=ft.Padding(left=8, top=3, right=8, bottom=3),
                                            bgcolor=pay_bg,
                                            border_radius=6,
                                            content=ft.Text(pay_label, size=9, weight=ft.FontWeight.BOLD, color=pay_fg),
                                        )
                                    ]
                                ),
                                # Pelanggan
                                ft.Row(
                                    spacing=4,
                                    controls=[
                                        ft.Icon(ft.Icons.PERSON, size=14, color=ft.Colors.GREY_700),
                                        ft.Text(cust, size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_800),
                                    ]
                                ),
                                ft.Divider(height=1),
                                # Baris Subtotal, Pajak/Diskon, Total
                                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Subtotal", size=11, color=ft.Colors.GREY_600), ft.Text(format_rupiah(subtot), size=11)]),
                                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Potongan Diskon", size=11, color=ft.Colors.GREY_600), ft.Text(f"-{format_rupiah(diskon_val)}", size=11, color=ft.Colors.RED_700)]) if diskon_val > 0 else ft.Container(),
                                ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    controls=[
                                        ft.Text("Total", size=12, weight=ft.FontWeight.BOLD),
                                        ft.Text(format_rupiah(tot), size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700),
                                    ]
                                ),
                            ]
                        )
                    )
                )
                trx_feed_list.controls.append(card_trx)
                trx_grid.controls.append(card_trx)

    render_filter_pills()
    load_transactions()

    trx_container_box = ft.Container(content=trx_feed_list, expand=True)

    top_filters_box = ft.Container(
        content=filter_pills_row
    )

    body_column = ft.Column(
        expand=True,
        spacing=12,
        controls=[
            top_filters_box,
            kpi_grid,
            ft.Divider(height=1),
            trx_container_box,
        ]
    )

    def set_responsive_mode(is_desktop: bool):
        is_desktop_view[0] = is_desktop
        if is_desktop:
            top_filters_box.content = ft.Row(
                spacing=12,
                controls=[
                    filter_pills_row,
                    search_input,
                ]
            )
            trx_container_box.content = trx_grid
        else:
            top_filters_box.content = filter_pills_row
            trx_container_box.content = trx_feed_list
        load_transactions()

    view_container = ft.Container(
        expand=True,
        bgcolor=ft.Colors.BLUE_GREY_50,
        content=ft.Column(
            spacing=0,
            expand=True,
            controls=[
                header,
                ft.Container(
                    padding=ft.Padding(left=16, top=12, right=16, bottom=12),
                    expand=True,
                    content=body_column,
                )
            ]
        )
    )

    return view_container, load_transactions, set_responsive_mode
