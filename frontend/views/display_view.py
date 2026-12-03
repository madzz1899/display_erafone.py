import flet as ft
from backend.database import get_connection
from frontend.components.product_card import create_product_card, format_rupiah, get_product_icon

def create_display_view(page: ft.Page):
    selected_brand = "Semua"
    selected_category = "Semua"
    sort_option = "Terpopuler"
    comparison_list = []  # Menyimpan maks 2 produk untuk perbandingan

    # =========================================================================
    # KOMPONEN FILTER & SEARCH
    # =========================================================================
    search_input = ft.TextField(
        hint_text="Cari gadget idaman (contoh: iPhone 16, S24 Ultra, Leica)...",
        prefix_icon=ft.Icons.SEARCH,
        width=380,
        height=44,
        dense=True,
        border_radius=8,
    )

    dropdown_sort = ft.Dropdown(
        width=190,
        height=44,
        value="Terpopuler",
        options=[
            ft.dropdown.Option("Terpopuler"),
            ft.dropdown.Option("Harga: Rendah ke Tinggi"),
            ft.dropdown.Option("Harga: Tinggi ke Rendah"),
            ft.dropdown.Option("Diskon Terbesar"),
        ],
    )

    brand_pills_row = ft.Row(spacing=8, scroll=ft.ScrollMode.AUTO)
    category_tabs_row = ft.Row(spacing=8, scroll=ft.ScrollMode.AUTO)

    grid = ft.GridView(
        expand=True,
        runs_count=3,
        max_extent=340,
        child_aspect_ratio=0.88,
        spacing=16,
        run_spacing=16,
    )

    # Bar perbandingan mengambang (Floating Comparison Bar)
    compare_bar = ft.Container(
        visible=False,
        bgcolor=ft.Colors.BLUE_900,
        padding=ft.Padding(left=20, top=10, right=20, bottom=10),
        border_radius=10,
    )

    # =========================================================================
    # DIALOG DETAIL PRODUK & SIMULASI CICILAN
    # =========================================================================
    def show_detail_dialog(prod: dict):
        harga = int(prod.get("harga", 0))
        diskon = int(prod.get("diskon", 0))
        harga_akhir = int(harga - (harga * diskon / 100))
        garansi = prod.get("garansi", "1 Tahun Resmi")
        rak = prod.get("lokasi_rak", "Meja Island")

        # Hitung cicilan 0%
        cicilan_3x = format_rupiah(int(harga_akhir / 3))
        cicilan_6x = format_rupiah(int(harga_akhir / 6))
        cicilan_12x = format_rupiah(int(harga_akhir / 12))
        cicilan_24x = format_rupiah(int(harga_akhir / 24))

        def close_dialog(e):
            page.pop_dialog()
            page.update()

        dialog = ft.AlertDialog(
            title=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Row(
                        spacing=10,
                        controls=[
                            ft.Icon(get_product_icon(prod.get("kategori", "")), color=ft.Colors.RED_700, size=28),
                            ft.Text(prod.get("nama_produk", "-"), size=18, weight=ft.FontWeight.BOLD),
                        ]
                    ),
                    ft.IconButton(ft.Icons.CLOSE, on_click=close_dialog),
                ]
            ),
            content=ft.Container(
                width=550,
                padding=10,
                content=ft.Column(
                    tight=True,
                    scroll=ft.ScrollMode.AUTO,
                    spacing=12,
                    controls=[
                        # Header Harga & Promo
                        ft.Container(
                            padding=14,
                            bgcolor=ft.Colors.RED_50,
                            border_radius=8,
                            content=ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Column(
                                        spacing=2,
                                        controls=[
                                            ft.Text("Harga Khusus Display Erafone:", size=11, color=ft.Colors.GREY_700),
                                            ft.Text(format_rupiah(harga_akhir), size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700),
                                            ft.Text(f"Harga Normal: {format_rupiah(harga)} (Hemat {diskon}%)", size=11, color=ft.Colors.GREY_600) if diskon > 0 else ft.Container(),
                                        ]
                                    ),
                                    ft.Container(
                                        padding=ft.Padding(left=10, top=6, right=10, bottom=6),
                                        bgcolor=ft.Colors.WHITE,
                                        border_radius=6,
                                        content=ft.Column(
                                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                            spacing=2,
                                            controls=[
                                                ft.Icon(ft.Icons.VERIFIED, color=ft.Colors.GREEN_700, size=18),
                                                ft.Text(garansi, size=10, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_800),
                                            ]
                                        )
                                    ),
                                ]
                            )
                        ),
                        # Spesifikasi Utama
                        ft.Text("Spesifikasi & Keunggulan:", size=14, weight=ft.FontWeight.BOLD),
                        ft.Container(
                            padding=12,
                            bgcolor=ft.Colors.BLUE_GREY_50,
                            border_radius=8,
                            content=ft.Text(prod.get("spesifikasi", "-"), size=12, color=ft.Colors.GREY_800),
                        ),
                        # Simulasi Cicilan 0%
                        ft.Text("Simulasi Cicilan 0% Bank Mitra & Paylater:", size=14, weight=ft.FontWeight.BOLD),
                        ft.Row(
                            spacing=8,
                            controls=[
                                ft.Container(
                                    expand=True,
                                    padding=8,
                                    bgcolor=ft.Colors.GREY_100,
                                    border_radius=6,
                                    content=ft.Column([
                                        ft.Text("3 Bulan", size=10, color=ft.Colors.GREY_700),
                                        ft.Text(cicilan_3x, size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                                    ])
                                ),
                                ft.Container(
                                    expand=True,
                                    padding=8,
                                    bgcolor=ft.Colors.GREY_100,
                                    border_radius=6,
                                    content=ft.Column([
                                        ft.Text("6 Bulan", size=10, color=ft.Colors.GREY_700),
                                        ft.Text(cicilan_6x, size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                                    ])
                                ),
                                ft.Container(
                                    expand=True,
                                    padding=8,
                                    bgcolor=ft.Colors.GREY_100,
                                    border_radius=6,
                                    content=ft.Column([
                                        ft.Text("12 Bulan", size=10, color=ft.Colors.GREY_700),
                                        ft.Text(cicilan_12x, size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                                    ])
                                ),
                                ft.Container(
                                    expand=True,
                                    padding=8,
                                    bgcolor=ft.Colors.GREY_100,
                                    border_radius=6,
                                    content=ft.Column([
                                        ft.Text("24 Bulan", size=10, color=ft.Colors.GREY_700),
                                        ft.Text(cicilan_24x, size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                                    ])
                                ),
                            ]
                        ),
                        # Info Lokasi Display di Toko
                        ft.Container(
                            padding=10,
                            bgcolor=ft.Colors.AMBER_50,
                            border_radius=6,
                            content=ft.Row([
                                ft.Icon(ft.Icons.STORE, color=ft.Colors.AMBER_900, size=20),
                                ft.Text(f"Unit demo tersedia untuk dicoba langsung di: {rak}", size=12, color=ft.Colors.AMBER_900, weight=ft.FontWeight.BOLD),
                            ])
                        ),
                    ]
                )
            ),
            actions=[
                ft.TextButton("Tutup", on_click=close_dialog),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.show_dialog(dialog)
        page.update()

    # =========================================================================
    # FITUR PERBANDINGAN GADGET (COMPARE 2 PRODUCTS)
    # =========================================================================
    def toggle_compare(prod: dict):
        pid = prod["id"]
        existing_ids = [p["id"] for p in comparison_list]

        if pid in existing_ids:
            comparison_list[:] = [p for p in comparison_list if p["id"] != pid]
        else:
            if len(comparison_list) >= 2:
                comparison_list.pop(0)  # Ganti yang pertama
            comparison_list.append(prod)

        update_compare_bar()

    def update_compare_bar():
        if not comparison_list:
            compare_bar.visible = False
        else:
            compare_bar.visible = True
            names = " VS ".join([p["nama_produk"] for p in comparison_list])
            compare_bar.content = ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Row([
                        ft.Icon(ft.Icons.COMPARE_ARROWS, color=ft.Colors.WHITE, size=22),
                        ft.Text(f"Perbandingan Gadget ({len(comparison_list)}/2): {names}", color=ft.Colors.WHITE, size=13, weight=ft.FontWeight.BOLD),
                    ]),
                    ft.Row([
                        ft.Container(
                            padding=ft.Padding(left=12, top=6, right=12, bottom=6),
                            bgcolor=ft.Colors.RED_600,
                            border_radius=6,
                            ink=True,
                            on_click=show_compare_modal,
                            content=ft.Text("Bandingkan Sekarang", color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD, size=12),
                        ),
                        ft.IconButton(ft.Icons.CLEAR, icon_color=ft.Colors.WHITE, on_click=lambda e: clear_compare()),
                    ])
                ]
            )
        page.update()

    def clear_compare():
        comparison_list.clear()
        update_compare_bar()

    def show_compare_modal(e):
        if len(comparison_list) < 2:
            return

        p1 = comparison_list[0]
        p2 = comparison_list[1]

        def close_comp(e):
            page.pop_dialog()
            page.update()

        h1 = int(p1["harga"] - (p1["harga"] * p1["diskon"] / 100))
        h2 = int(p2["harga"] - (p2["harga"] * p2["diskon"] / 100))

        dialog = ft.AlertDialog(
            title=ft.Text("Perbandingan Head-to-Head Gadget Erafone", weight=ft.FontWeight.BOLD),
            content=ft.Container(
                width=650,
                content=ft.DataTable(
                    columns=[
                        ft.DataColumn(ft.Text("Fitur / Spesifikasi")),
                        ft.DataColumn(ft.Text(p1["nama_produk"], weight=ft.FontWeight.BOLD)),
                        ft.DataColumn(ft.Text(p2["nama_produk"], weight=ft.FontWeight.BOLD)),
                    ],
                    rows=[
                        ft.DataRow(cells=[
                            ft.DataCell(ft.Text("Merek")),
                            ft.DataCell(ft.Text(p1["merek"])),
                            ft.DataCell(ft.Text(p2["merek"])),
                        ]),
                        ft.DataRow(cells=[
                            ft.DataCell(ft.Text("Kategori")),
                            ft.DataCell(ft.Text(p1["kategori"])),
                            ft.DataCell(ft.Text(p2["kategori"])),
                        ]),
                        ft.DataRow(cells=[
                            ft.DataCell(ft.Text("Harga Promo")),
                            ft.DataCell(ft.Text(format_rupiah(h1), weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700)),
                            ft.DataCell(ft.Text(format_rupiah(h2), weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700)),
                        ]),
                        ft.DataRow(cells=[
                            ft.DataCell(ft.Text("Diskon")),
                            ft.DataCell(ft.Text(f"{p1['diskon']}%")),
                            ft.DataCell(ft.Text(f"{p2['diskon']}%")),
                        ]),
                        ft.DataRow(cells=[
                            ft.DataCell(ft.Text("Garansi")),
                            ft.DataCell(ft.Text(p1.get("garansi", "-"))),
                            ft.DataCell(ft.Text(p2.get("garansi", "-"))),
                        ]),
                        ft.DataRow(cells=[
                            ft.DataCell(ft.Text("Lokasi Rak Toko")),
                            ft.DataCell(ft.Text(p1.get("lokasi_rak", "-"))),
                            ft.DataCell(ft.Text(p2.get("lokasi_rak", "-"))),
                        ]),
                        ft.DataRow(cells=[
                            ft.DataCell(ft.Text("Spesifikasi Teknis")),
                            ft.DataCell(ft.Text(p1.get("spesifikasi", "-"), size=11)),
                            ft.DataCell(ft.Text(p2.get("spesifikasi", "-"), size=11)),
                        ]),
                    ]
                )
            ),
            actions=[
                ft.TextButton("Tutup", on_click=close_comp),
            ]
        )
        page.show_dialog(dialog)
        page.update()

    # =========================================================================
    # LOAD PRODUCTS & RENDER GRID
    # =========================================================================
    def load_products(e=None):
        grid.controls.clear()
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM products WHERE status = 'Aktif' ORDER BY id DESC")
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()

        kw = (search_input.value or "").strip().lower()

        filtered = []
        for p in rows:
            nama = p.get("nama_produk", "").lower()
            merek = p.get("merek", "").lower()
            spek = p.get("spesifikasi", "").lower()
            kat = p.get("kategori", "")

            if kw and (kw not in nama and kw not in merek and kw not in spek):
                continue
            if selected_brand != "Semua" and p.get("merek") != selected_brand:
                continue
            if selected_category != "Semua" and kat != selected_category:
                continue

            filtered.append(p)

        # Sorting
        if dropdown_sort.value == "Harga: Rendah ke Tinggi":
            filtered.sort(key=lambda x: int(x.get("harga", 0) - (x.get("harga", 0) * x.get("diskon", 0) / 100)))
        elif dropdown_sort.value == "Harga: Tinggi ke Rendah":
            filtered.sort(key=lambda x: int(x.get("harga", 0) - (x.get("harga", 0) * x.get("diskon", 0) / 100)), reverse=True)
        elif dropdown_sort.value == "Diskon Terbesar":
            filtered.sort(key=lambda x: int(x.get("diskon", 0)), reverse=True)

        for p in filtered:
            card = create_product_card(
                product=p,
                on_detail=show_detail_dialog,
                on_action=toggle_compare,
                action_label="Bandingkan"
            )
            grid.controls.append(card)

        if not filtered:
            grid.controls.append(
                ft.Container(
                    padding=40,
                    alignment=ft.Alignment(0, 0),
                    content=ft.Column(
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=10,
                        controls=[
                            ft.Icon(ft.Icons.DEVICES_OTHER, size=48, color=ft.Colors.GREY_400),
                            ft.Text("Belum Ada Produk di Katalog", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_700),
                            ft.Text("Produk yang ditambahkan manual oleh admin akan otomatis tampil di sini.", size=12, color=ft.Colors.GREY_500),
                        ]
                    )
                )
            )

        render_brand_pills(rows)
        render_category_tabs()

        if e is not None:
            page.update()

    def set_brand(brand):
        nonlocal selected_brand
        selected_brand = brand
        load_products()

    def set_category(cat):
        nonlocal selected_category
        selected_category = cat
        load_products()

    def render_brand_pills(all_prods):
        brands = ["Semua"] + sorted(list(set([p.get("merek", "") for p in all_prods if p.get("merek")])))
        brand_pills_row.controls.clear()
        for b in brands:
            is_active = (b == selected_brand)
            bg = ft.Colors.RED_700 if is_active else ft.Colors.WHITE
            fg = ft.Colors.WHITE if is_active else ft.Colors.GREY_800
            pill = ft.Container(
                padding=ft.Padding(left=14, top=6, right=14, bottom=6),
                bgcolor=bg,
                border_radius=20,
                border=ft.Border.all(1, ft.Colors.RED_700 if is_active else ft.Colors.GREY_300),
                ink=True,
                on_click=lambda e, brand=b: set_brand(brand),
                content=ft.Text(b, size=12, weight=ft.FontWeight.BOLD, color=fg),
            )
            brand_pills_row.controls.append(pill)

    def render_category_tabs():
        categories = ["Semua", "Smartphone", "Tablet", "Audio", "Wearable", "Accessories"]
        category_tabs_row.controls.clear()
        for cat in categories:
            is_active = (cat == selected_category)
            bg = ft.Colors.BLUE_900 if is_active else ft.Colors.BLUE_GREY_50
            fg = ft.Colors.WHITE if is_active else ft.Colors.BLUE_GREY_900
            tab = ft.Container(
                padding=ft.Padding(left=16, top=7, right=16, bottom=7),
                bgcolor=bg,
                border_radius=8,
                ink=True,
                on_click=lambda e, c=cat: set_category(c),
                content=ft.Text(cat, size=12, weight=ft.FontWeight.BOLD, color=fg),
            )
            category_tabs_row.controls.append(tab)

    search_input.on_change = load_products
    setattr(dropdown_sort, "on_change", load_products)

    # Hero Banner Promo Toko
    hero_banner = ft.Container(
        padding=20,
        border_radius=12,
        gradient=ft.LinearGradient(
            begin=ft.Alignment(-1, -1),
            end=ft.Alignment(1, 1),
            colors=[ft.Colors.RED_800, ft.Colors.RED_600, ft.Colors.ORANGE_700],
        ),
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Column(
                    spacing=4,
                    controls=[
                        ft.Row([
                            ft.Icon(ft.Icons.FLASH_ON, color=ft.Colors.AMBER_300, size=24),
                            ft.Text("ERAFONE MEGA GADGET FESTIVAL 2026", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                        ]),
                        ft.Text("Diskon Gadget s/d 20% • Garansi Resmi TAM / iBox / SEIN 100% Original • Cicilan 0% s/d 24 Bulan", size=13, color=ft.Colors.WHITE),
                    ]
                ),
                ft.Container(
                    padding=ft.Padding(left=14, top=8, right=14, bottom=8),
                    bgcolor=ft.Colors.WHITE,
                    border_radius=8,
                    content=ft.Row([
                        ft.Icon(ft.Icons.TOUCH_APP, color=ft.Colors.RED_700, size=18),
                        ft.Text("Coba Unit di Meja Display", color=ft.Colors.RED_700, weight=ft.FontWeight.BOLD, size=12),
                    ])
                )
            ]
        )
    )

    load_products()

    container = ft.Container(
        padding=ft.Padding(left=24, top=16, right=24, bottom=16),
        expand=True,
        bgcolor=ft.Colors.BLUE_GREY_50,
        content=ft.Column(
            spacing=14,
            expand=True,
            controls=[
                hero_banner,
                compare_bar,
                # Filter & Search Controls
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Row([search_input, dropdown_sort], spacing=10),
                        category_tabs_row,
                    ]
                ),
                brand_pills_row,
                ft.Divider(height=1),
                grid,
            ]
        )
    )

    return container, load_products
