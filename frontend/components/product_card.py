import flet as ft

def format_rupiah(angka):
    try:
        val = int(angka)
        return f"Rp {val:,.0f}".replace(",", ".")
    except Exception:
        return "Rp 0"

def get_product_icon(kategori: str):
    kat = (kategori or "").lower()
    if "phone" in kat or "hp" in kat:
        return ft.Icons.SMARTPHONE
    elif "tablet" in kat or "pad" in kat:
        return ft.Icons.TABLET_MAC
    elif "audio" in kat or "head" in kat or "ear" in kat:
        return ft.Icons.HEADPHONES
    elif "wear" in kat or "watch" in kat:
        return ft.Icons.WATCH
    else:
        return ft.Icons.DEVICES_OTHER

def create_product_card(product: dict, on_detail=None, on_action=None, action_label="Tambah ke Kasir"):
    nama = product.get("nama_produk", "Produk")
    merek = product.get("merek", "Erafone")
    kategori = product.get("kategori", "Smartphone")
    harga = int(product.get("harga", 0))
    diskon = int(product.get("diskon", 0))
    stok = int(product.get("stok", 0))
    min_stok = int(product.get("min_stok", 3))
    rak = product.get("lokasi_rak", "Rak Utama")
    spek = product.get("spesifikasi", "-")
    garansi = product.get("garansi", "1 Tahun Resmi")
    sku = product.get("kode_sku", "-")

    harga_akhir = int(harga - (harga * diskon / 100))

    # Badge status stok
    if stok <= 0:
        badge_stok_bg = ft.Colors.RED_50
        badge_stok_color = ft.Colors.RED_800
        stok_label = "Habis"
    elif stok <= min_stok:
        badge_stok_bg = ft.Colors.AMBER_50
        badge_stok_color = ft.Colors.AMBER_900
        stok_label = f"Sisa {stok}"
    else:
        badge_stok_bg = ft.Colors.GREEN_50
        badge_stok_color = ft.Colors.GREEN_800
        stok_label = f"Stok: {stok}"

    badge_controls = [
        ft.Container(
            padding=ft.Padding(left=8, top=3, right=8, bottom=3),
            bgcolor=badge_stok_bg,
            border_radius=6,
            content=ft.Text(stok_label, size=10, color=badge_stok_color, weight=ft.FontWeight.BOLD),
        )
    ]

    if diskon > 0:
        badge_controls.insert(
            0,
            ft.Container(
                padding=ft.Padding(left=8, top=3, right=8, bottom=3),
                bgcolor=ft.Colors.RED_600,
                border_radius=6,
                content=ft.Text(f"-{diskon}%", size=10, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
            )
        )

    # Harga
    if diskon > 0:
        price_column = ft.Column(
            spacing=1,
            controls=[
                ft.Text(
                    format_rupiah(harga),
                    size=11,
                    color=ft.Colors.GREY_500,
                    style=ft.TextStyle(decoration=ft.TextDecoration.LINE_THROUGH),
                ),
                ft.Text(
                    format_rupiah(harga_akhir),
                    size=15,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.RED_700,
                ),
            ],
        )
    else:
        price_column = ft.Text(
            format_rupiah(harga),
            size=15,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.BLUE_900,
        )

    action_buttons = []
    if on_detail:
        action_buttons.append(
            ft.Container(
                padding=ft.Padding(left=10, top=6, right=10, bottom=6),
                bgcolor=ft.Colors.BLUE_GREY_50,
                border_radius=6,
                ink=True,
                on_click=lambda e: on_detail(product),
                content=ft.Row(
                    tight=True,
                    spacing=4,
                    controls=[
                        ft.Icon(ft.Icons.INFO_OUTLINE, size=14, color=ft.Colors.BLUE_GREY_800),
                        ft.Text("Detail", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_GREY_800),
                    ]
                )
            )
        )

    if on_action:
        is_disabled = stok <= 0
        btn_bg = ft.Colors.GREY_300 if is_disabled else ft.Colors.RED_600
        btn_txt = "Habis" if is_disabled else action_label

        action_buttons.append(
            ft.Container(
                padding=ft.Padding(left=12, top=6, right=12, bottom=6),
                bgcolor=btn_bg,
                border_radius=6,
                ink=not is_disabled,
                on_click=(lambda e: on_action(product)) if not is_disabled else None,
                content=ft.Row(
                    tight=True,
                    spacing=4,
                    controls=[
                        ft.Icon(ft.Icons.ADD_SHOPPING_CART, size=14, color=ft.Colors.WHITE),
                        ft.Text(btn_txt, size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ]
                )
            )
        )

    return ft.Card(
        elevation=2,
        content=ft.Container(
            padding=14,
            border_radius=10,
            bgcolor=ft.Colors.WHITE,
            content=ft.Column(
                spacing=8,
                controls=[
                    # Header: Icon & Badges
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Container(
                                width=42,
                                height=42,
                                border_radius=8,
                                clip_behavior=ft.ClipBehavior.HARD_EDGE,
                                content=ft.Image(src=product["gambar"].strip(), fit="cover")
                            ) if product.get("gambar") and product["gambar"].strip() else ft.Container(
                                padding=8,
                                border_radius=8,
                                bgcolor=ft.Colors.RED_50,
                                content=ft.Icon(get_product_icon(kategori), size=26, color=ft.Colors.RED_700),
                            ),
                            ft.Row(spacing=4, controls=badge_controls),
                        ],
                    ),
                    # Judul Produk & Merek
                    ft.Column(
                        spacing=2,
                        controls=[
                            ft.Text(
                                nama,
                                size=14,
                                weight=ft.FontWeight.BOLD,
                                max_lines=2,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                            ft.Row(
                                spacing=6,
                                controls=[
                                    ft.Container(
                                        padding=ft.Padding(left=6, top=2, right=6, bottom=2),
                                        bgcolor=ft.Colors.BLUE_50,
                                        border_radius=4,
                                        content=ft.Text(merek, size=10, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800),
                                    ),
                                    ft.Text(f"• {kategori}", size=11, color=ft.Colors.GREY_600),
                                ]
                            ),
                        ],
                    ),
                    # Garansi & Rak
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Row(
                                spacing=3,
                                controls=[
                                    ft.Icon(ft.Icons.VERIFIED, size=12, color=ft.Colors.BLUE_700),
                                    ft.Text(garansi, size=10, color=ft.Colors.GREY_700, max_lines=1),
                                ]
                            ),
                            ft.Row(
                                spacing=3,
                                controls=[
                                    ft.Icon(ft.Icons.LOCATION_ON, size=12, color=ft.Colors.AMBER_800),
                                    ft.Text(rak, size=10, color=ft.Colors.GREY_700, max_lines=1),
                                ]
                            ),
                        ]
                    ),
                    ft.Container(expand=True),
                    ft.Divider(height=1),
                    # Footer: Price & Actions
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            price_column,
                            ft.Row(spacing=6, controls=action_buttons),
                        ],
                    ),
                ],
            ),
        ),
    )
