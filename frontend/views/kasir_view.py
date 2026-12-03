import io
import qrcode
import flet as ft
from datetime import datetime
from backend.database import get_connection
from frontend.components.product_card import format_rupiah, get_product_icon

# Compatibility shims for Flet versions
if not hasattr(ft, "ElevatedButton") and hasattr(ft, "FilledButton"):
    ft.ElevatedButton = ft.FilledButton
if not hasattr(ft.border, "all") and hasattr(ft, "Border") and hasattr(ft.Border, "all"):
    ft.border.all = ft.Border.all

def generate_qr_bytes(data: str) -> bytes:
    try:
        qr = qrcode.QRCode(box_size=3, border=1)
        qr.add_data(data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        buf = io.BytesIO()
        img.save(buf)
        return buf.getvalue()
    except Exception:
        return b""

def create_kasir_view(page: ft.Page, on_transaction_success=None, get_current_user=None, on_open_menu=None):
    # =========================================================================
    # STATE KERANJANG BELANJA & KASIR POS
    # =========================================================================
    cart_items = []
    applied_voucher = {"kode": "", "tipe": "nominal", "nilai": 0, "nominal": 0}
    selected_member = {"id": None, "nama": "Pelanggan Umum", "no_hp": "-", "tipe": "Umum", "poin": 0}
    selected_category = ["Semua"]
    is_desktop_view = [False]

    # Badge Keranjang di Header Mobile
    txt_cart_badge = ft.Text("0", size=10, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    cart_badge_container = ft.Container(
        padding=ft.Padding(left=6, top=1, right=6, bottom=1),
        bgcolor=ft.Colors.RED_900,
        border_radius=10,
        content=txt_cart_badge,
        visible=False,
    )

    # Floating Bottom Cart Bar (Mobile)
    floating_cart_bar = ft.Container(visible=False)

    # =========================================================================
    # HEADER SCREEN 1: KASIR ERAFONE (MERAH)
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
                                ft.Text("Kasir Erafone", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                ft.Text("Kelola penjualan retail gadget dengan mudah", size=11, color=ft.Colors.WHITE_70),
                            ]
                        )
                    ]
                ),
                ft.Container(
                    padding=ft.Padding(left=8, top=4, right=8, bottom=4),
                    bgcolor="#33FFFFFF",
                    border_radius=12,
                    ink=True,
                    on_click=lambda e: open_cart_modal(),
                    content=ft.Row(
                        spacing=4,
                        tight=True,
                        controls=[
                            ft.Icon(ft.Icons.SHOPPING_BAG, color=ft.Colors.WHITE, size=18),
                            cart_badge_container,
                        ]
                    )
                )
            ]
        )
    )

    # Category Filter Pills Row (Horizontally Scrollable)
    category_pills_row = ft.Row(spacing=8, scroll=ft.ScrollMode.AUTO)

    # Search Bar
    search_input = ft.TextField(
        hint_text="Cari produk gadget / IMEI...",
        prefix_icon=ft.Icons.SEARCH,
        dense=True,
        height=42,
        expand=True,
        border_radius=12,
        bgcolor=ft.Colors.WHITE,
    )

    # 2-Column Product Grid (Mobile) / Multi-Column (Desktop)
    product_grid = ft.GridView(
        expand=True,
        runs_count=2,
        max_extent=240,
        child_aspect_ratio=0.88,
        spacing=12,
        run_spacing=12,
    )

    # Desktop Side Cart Components
    desktop_cart_list = ft.ListView(expand=True, spacing=8)
    desktop_subtotal = ft.Text("Rp 0", size=12, weight=ft.FontWeight.BOLD)
    desktop_diskon = ft.Text("Rp 0", size=12, color=ft.Colors.RED_700, weight=ft.FontWeight.BOLD)
    desktop_total = ft.Text("Rp 0", size=18, color=ft.Colors.RED_700, weight=ft.FontWeight.BOLD)
    desktop_item_cnt = ft.Text("0 Item", size=12, color=ft.Colors.GREY_600)

    dropdown_members = ft.Dropdown(
        label="Member Loyalty",
        dense=True,
        height=38,
        border_radius=8,
    )
    in_voucher = ft.TextField(
        hint_text="Kode Voucher",
        dense=True,
        height=38,
        width=130,
        border_radius=8,
    )

    def calculate_totals():
        subtotal = 0
        total_diskon_prod = 0
        total_qty = 0

        for item in cart_items:
            h_normal = item["harga"]
            h_akhir = item["harga_akhir"]
            q = item["qty"]
            subtotal += h_normal * q
            total_diskon_prod += (h_normal - h_akhir) * q
            total_qty += q

        voucher_potongan = 0
        if applied_voucher["kode"]:
            if applied_voucher["tipe"] == "persen":
                voucher_potongan = int((subtotal - total_diskon_prod) * applied_voucher["nilai"] / 100)
            else:
                voucher_potongan = applied_voucher["nilai"]

        total_akhir = max(0, subtotal - total_diskon_prod - voucher_potongan)
        applied_voucher["nominal"] = voucher_potongan

        # Update Mobile Badge & Floating Bar
        if total_qty > 0:
            cart_badge_container.visible = True
            txt_cart_badge.value = str(total_qty)
            floating_cart_bar.visible = True
            floating_cart_bar.content = ft.Container(
                padding=ft.Padding(left=16, top=10, right=16, bottom=10),
                bgcolor=ft.Colors.RED_700,
                border_radius=25,
                shadow=ft.BoxShadow(spread_radius=1, blur_radius=8, color=ft.Colors.RED_200),
                ink=True,
                on_click=lambda e: open_cart_modal(),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Row([
                            ft.Icon(ft.Icons.SHOPPING_BAG, color=ft.Colors.WHITE, size=18),
                            ft.Text(f"{total_qty} Item | {format_rupiah(total_akhir)}", color=ft.Colors.WHITE, size=12, weight=ft.FontWeight.BOLD),
                        ]),
                        ft.Row([
                            ft.Text("Bayar Sekarang", color=ft.Colors.WHITE, size=12, weight=ft.FontWeight.BOLD),
                            ft.Icon(ft.Icons.ARROW_FORWARD_IOS, color=ft.Colors.WHITE, size=14),
                        ])
                    ]
                )
            )
        else:
            cart_badge_container.visible = False
            floating_cart_bar.visible = False

        # Update Desktop Cart Panel
        desktop_subtotal.value = format_rupiah(subtotal)
        desktop_diskon.value = f"-{format_rupiah(total_diskon_prod + voucher_potongan)}"
        desktop_total.value = format_rupiah(total_akhir)
        desktop_item_cnt.value = f"{total_qty} Item Terpilih"
        render_desktop_cart_items()

        return subtotal, total_diskon_prod, voucher_potongan, total_akhir, total_qty

    def render_desktop_cart_items():
        desktop_cart_list.controls.clear()
        if not cart_items:
            desktop_cart_list.controls.append(
                ft.Container(
                    alignment=ft.Alignment(0, 0),
                    padding=20,
                    content=ft.Text("Keranjang masih kosong.\nKlik tombol (+) pada kartu produk.", size=11, color=ft.Colors.GREY_500, text_align=ft.TextAlign.CENTER),
                )
            )
        else:
            for idx, it in enumerate(cart_items):
                imei_text = f" • IMEI: {it['imei']}" if it.get("imei") and it["imei"] != "-" else ""
                desktop_cart_list.controls.append(
                    ft.Container(
                        padding=8,
                        bgcolor=ft.Colors.WHITE,
                        border_radius=8,
                        border=ft.Border.all(1, ft.Colors.GREY_200),
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Column([
                                    ft.Text(it["nama"], size=12, weight=ft.FontWeight.BOLD, max_lines=1),
                                    ft.Text(f"{format_rupiah(it['harga_akhir'])}{imei_text}", size=10, color=ft.Colors.GREY_600),
                                ], spacing=1, expand=True),
                                ft.Row([
                                    ft.IconButton(ft.Icons.REMOVE_CIRCLE_OUTLINE, icon_size=16, icon_color=ft.Colors.RED_600, on_click=lambda e, i=idx: update_qty(i, -1)),
                                    ft.Text(str(it["qty"]), size=12, weight=ft.FontWeight.BOLD),
                                    ft.IconButton(ft.Icons.ADD_CIRCLE_OUTLINE, icon_size=16, icon_color=ft.Colors.GREEN_700, on_click=lambda e, i=idx: update_qty(i, 1)),
                                    ft.Text(format_rupiah(it["harga_akhir"] * it["qty"]), size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700),
                                    ft.IconButton(ft.Icons.DELETE_OUTLINE, icon_size=16, icon_color=ft.Colors.GREY_500, on_click=lambda e, i=idx: remove_item(i)),
                                ], spacing=2)
                            ]
                        )
                    )
                )

    def update_qty(i, delta):
        if i < len(cart_items):
            nq = cart_items[i]["qty"] + delta
            if nq <= 0:
                cart_items.pop(i)
            else:
                cart_items[i]["qty"] = nq
            calculate_totals()
            page.update()

    def remove_item(i):
        if i < len(cart_items):
            cart_items.pop(i)
            calculate_totals()
            page.update()

    def render_category_pills():
        category_pills_row.controls.clear()
        cats = ["Semua", "Smartphone", "Tablet", "Audio", "Wearable", "Accessories"]
        for c in cats:
            is_active = (c == selected_category[0])
            bg = ft.Colors.RED_700 if is_active else ft.Colors.WHITE
            fg = ft.Colors.WHITE if is_active else ft.Colors.GREY_800
            pill = ft.Container(
                padding=ft.Padding(left=14, top=7, right=14, bottom=7),
                bgcolor=bg,
                border_radius=20,
                border=ft.Border.all(1, ft.Colors.RED_700 if is_active else ft.Colors.GREY_300),
                ink=True,
                on_click=lambda e, cat=c: set_category(cat),
                content=ft.Text(f"# {c}" if c == "Semua" else c, size=11, weight=ft.FontWeight.BOLD, color=fg),
            )
            category_pills_row.controls.append(pill)

    def set_category(cat):
        selected_category[0] = cat
        render_category_pills()
        load_products_grid()
        page.update()

    def add_product_to_cart(prod: dict):
        pid = prod["id"]
        kategori = prod.get("kategori", "")

        if kategori == "Smartphone":
            conn = get_connection()
            c = conn.cursor()
            c.execute("SELECT nomor_imei FROM product_imei WHERE product_id = ? AND status = 'Tersedia'", (pid,))
            rows = c.fetchall()
            conn.close()

            available_imeis = [r[0] for r in rows]
            used_imeis = [it.get("imei") for it in cart_items if it.get("imei")]
            available_imeis = [im for im in available_imeis if im not in used_imeis]

            if not available_imeis:
                show_toast(f"Semua unit IMEI untuk {prod['nama_produk']} sudah di keranjang!", ft.Colors.RED_700)
                return

            def select_imei(chosen_imei):
                page.pop_dialog()
                push_to_cart(prod, chosen_imei)

            def close_imei_dialog(e):
                page.pop_dialog()
                page.update()

            imei_buttons = []
            for im in available_imeis[:8]:
                imei_buttons.append(
                    ft.Container(
                        padding=ft.Padding(left=12, top=8, right=12, bottom=8),
                        bgcolor=ft.Colors.RED_50,
                        border_radius=6,
                        ink=True,
                        on_click=lambda e, chosen=im: select_imei(chosen),
                        content=ft.Row(
                            tight=True,
                            spacing=6,
                            controls=[
                                ft.Icon(ft.Icons.QR_CODE, size=16, color=ft.Colors.RED_700),
                                ft.Text(im, size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700),
                            ]
                        )
                    )
                )

            dialog_imei = ft.AlertDialog(
                title=ft.Row([
                    ft.Icon(ft.Icons.SECURITY, color=ft.Colors.RED_700, size=22),
                    ft.Text(f"Pilih IMEI Unit ({prod['nama_produk']})", size=15, weight=ft.FontWeight.BOLD),
                ]),
                content=ft.Container(
                    width=420,
                    content=ft.Column(
                        tight=True,
                        spacing=10,
                        controls=[
                            ft.Text("Pilih nomor seri fisik yang akan diserahkan ke pelanggan:", size=11, color=ft.Colors.GREY_700),
                            ft.Row(wrap=True, spacing=8, controls=imei_buttons),
                        ]
                    )
                ),
                actions=[ft.TextButton("Batal", on_click=close_imei_dialog)]
            )
            page.show_dialog(dialog_imei)
            page.update()
        else:
            push_to_cart(prod, "-")

    def push_to_cart(prod, imei_num):
        if imei_num == "-":
            for it in cart_items:
                if it["product_id"] == prod["id"]:
                    if it["qty"] + 1 > prod["stok"]:
                        show_toast(f"Stok maksimal hanya {prod['stok']}!", ft.Colors.RED_700)
                        return
                    it["qty"] += 1
                    calculate_totals()
                    show_toast(f"+1 {prod['nama_produk']} ditambahkan!", ft.Colors.GREEN_700)
                    page.update()
                    return

        harga = int(prod.get("harga", 0))
        modal = int(prod.get("harga_modal", 0))
        diskon = int(prod.get("diskon", 0))
        harga_akhir = int(harga - (harga * diskon / 100))

        cart_items.append({
            "product_id": prod["id"],
            "sku": prod.get("kode_sku", f"SKU-{prod['id']}"),
            "nama": prod.get("nama_produk", "Produk"),
            "merek": prod.get("merek", "Erafone"),
            "kategori": prod.get("kategori", "Umum"),
            "harga": harga,
            "modal": modal,
            "diskon": diskon,
            "harga_akhir": harga_akhir,
            "qty": 1,
            "imei": imei_num,
        })
        calculate_totals()
        show_toast(f"{prod['nama_produk']} masuk ke keranjang!", ft.Colors.GREEN_700)
        page.update()

    # =========================================================================
    # LOAD PRODUK GRID
    # =========================================================================
    def load_products_grid(e=None):
        conn = get_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM products WHERE status = 'Aktif' AND stok > 0 ORDER BY id DESC")
        all_prods = [dict(r) for r in c.fetchall()]

        # Load Member Dropdown
        c.execute("SELECT id, nama, tipe_member, poin FROM members ORDER BY nama ASC")
        members = [dict(r) for r in c.fetchall()]
        dropdown_members.options = [ft.dropdown.Option(key="0", text="Pelanggan Umum")]
        for m in members:
            dropdown_members.options.append(ft.dropdown.Option(key=str(m["id"]), text=f"{m['nama']} ({m['tipe_member']})"))

        conn.close()

        kw = (search_input.value or "").strip().lower()
        cat = selected_category[0]

        filtered = []
        for p in all_prods:
            nama = p.get("nama_produk", "").lower()
            merek = p.get("merek", "").lower()
            if kw and (kw not in nama and kw not in merek):
                continue
            if cat != "Semua" and p.get("kategori") != cat:
                continue
            filtered.append(p)

        product_grid.controls.clear()
        for p in filtered:
            pid = p["id"]
            nama = p.get("nama_produk", "Produk")
            kategori = p.get("kategori", "Smartphone")
            harga = int(p.get("harga", 0))
            modal = int(p.get("harga_modal", 0))
            diskon = int(p.get("diskon", 0))
            stok = int(p.get("stok", 0))
            harga_akhir = int(harga - (harga * diskon / 100))

            card = ft.Card(
                elevation=1,
                content=ft.Container(
                    padding=12,
                    bgcolor=ft.Colors.WHITE,
                    border_radius=16,
                    border=ft.Border.all(1, ft.Colors.GREY_200),
                    content=ft.Column(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        spacing=8,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Container(
                                        width=36,
                                        height=36,
                                        border_radius=8,
                                        clip_behavior=ft.ClipBehavior.HARD_EDGE,
                                        content=ft.Image(src=p["gambar"].strip(), fit="cover")
                                    ) if p.get("gambar") and p["gambar"].strip() else ft.Container(
                                        padding=6,
                                        bgcolor="#FEF2F2",
                                        border_radius=8,
                                        content=ft.Icon(get_product_icon(kategori), size=20, color=ft.Colors.RED_700),
                                    ),
                                    ft.Container(
                                        padding=ft.Padding(left=6, top=2, right=6, bottom=2),
                                        bgcolor="#DCFCE7",
                                        border_radius=10,
                                        content=ft.Text(f"{stok}", size=10, color=ft.Colors.GREEN_800, weight=ft.FontWeight.BOLD),
                                    )
                                ]
                            ),
                            ft.Text(nama, size=12, weight=ft.FontWeight.BOLD, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Column([
                                        ft.Text(format_rupiah(harga_akhir), size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700),
                                        ft.Text(f"Modal: {format_rupiah(modal)}", size=9, color=ft.Colors.GREY_600),
                                    ], spacing=1),
                                    ft.Container(
                                        width=28,
                                        height=28,
                                        bgcolor=ft.Colors.RED_700,
                                        border_radius=14,
                                        ink=True,
                                        on_click=lambda e, pr=p: add_product_to_cart(pr),
                                        alignment=ft.Alignment(0, 0),
                                        content=ft.Icon(ft.Icons.ADD, size=16, color=ft.Colors.WHITE),
                                    )
                                ]
                            )
                        ]
                    )
                )
            )
            product_grid.controls.append(card)

        if not filtered:
            product_grid.controls.append(
                ft.Container(
                    padding=24,
                    alignment=ft.Alignment(0, 0),
                    content=ft.Column(
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=8,
                        controls=[
                            ft.Icon(ft.Icons.SEARCH_OFF, size=36, color=ft.Colors.GREY_400),
                            ft.Text("Belum Ada Produk Tersedia", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_700),
                            ft.Text("Silakan tambahkan produk secara manual di menu Kelola Produk atau Admin Inventaris.", size=10, color=ft.Colors.GREY_500, text_align=ft.TextAlign.CENTER),
                        ]
                    )
                )
            )

        calculate_totals()
        if e is not None:
            page.update()

    search_input.on_change = load_products_grid

    # =========================================================================
    # MODAL KERANJANG BELANJA (MOBILE)
    # =========================================================================
    def open_cart_modal():
        if not cart_items:
            show_toast("Keranjang belanja masih kosong!", ft.Colors.RED_700)
            return

        items_col = ft.Column(spacing=6, scroll=ft.ScrollMode.AUTO, height=220)

        def refresh_cart_list():
            items_col.controls.clear()
            for idx, it in enumerate(cart_items):
                imei_text = f" • IMEI: {it['imei']}" if it.get("imei") and it["imei"] != "-" else ""
                items_col.controls.append(
                    ft.Container(
                        padding=8,
                        bgcolor=ft.Colors.WHITE,
                        border_radius=8,
                        border=ft.Border.all(1, ft.Colors.GREY_200),
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Column([
                                    ft.Text(it["nama"], size=12, weight=ft.FontWeight.BOLD, max_lines=1),
                                    ft.Text(f"{format_rupiah(it['harga_akhir'])}{imei_text}", size=10, color=ft.Colors.GREY_600),
                                ], spacing=1),
                                ft.Row([
                                    ft.IconButton(ft.Icons.REMOVE_CIRCLE_OUTLINE, icon_size=16, icon_color=ft.Colors.RED_600, on_click=lambda e, i=idx: (update_qty(i, -1), refresh_cart_list())),
                                    ft.Text(str(it["qty"]), size=12, weight=ft.FontWeight.BOLD),
                                    ft.IconButton(ft.Icons.ADD_CIRCLE_OUTLINE, icon_size=16, icon_color=ft.Colors.GREEN_700, on_click=lambda e, i=idx: (update_qty(i, 1), refresh_cart_list())),
                                    ft.Text(format_rupiah(it["harga_akhir"] * it["qty"]), size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700),
                                    ft.IconButton(ft.Icons.DELETE_OUTLINE, icon_size=16, icon_color=ft.Colors.GREY_500, on_click=lambda e, i=idx: (remove_item(i), refresh_cart_list())),
                                ], spacing=4)
                            ]
                        )
                    )
                )

        refresh_cart_list()
        sub, disc, v_pot, tot, qty = calculate_totals()

        cart_dialog = ft.AlertDialog(
            title=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Row([
                        ft.Icon(ft.Icons.SHOPPING_BAG, color=ft.Colors.RED_700, size=22),
                        ft.Text("Keranjang Belanja POS", size=16, weight=ft.FontWeight.BOLD),
                    ]),
                    ft.IconButton(ft.Icons.CLOSE, on_click=lambda e: (page.pop_dialog(), page.update())),
                ]
            ),
            content=ft.Container(
                width=440,
                content=ft.Column(
                    tight=True,
                    spacing=10,
                    controls=[
                        items_col,
                        ft.Divider(height=1),
                        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Subtotal", size=11), ft.Text(format_rupiah(sub), size=11)]),
                        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Total Diskon", size=11), ft.Text(f"-{format_rupiah(disc + v_pot)}", size=11, color=ft.Colors.RED_700)]),
                        ft.Divider(height=1),
                        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("TOTAL BAYAR:", size=13, weight=ft.FontWeight.BOLD), ft.Text(format_rupiah(tot), size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700)]),
                    ]
                )
            ),
            actions=[
                ft.TextButton("Tutup", on_click=lambda e: (page.pop_dialog(), page.update())),
                ft.FilledButton("Lanjut Pembayaran", bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE, on_click=lambda e: (page.pop_dialog(), open_checkout_dialog())),
            ]
        )
        page.show_dialog(cart_dialog)
        page.update()

    # =========================================================================
    # DIALOG CHECKOUT MULTI-METODE
    # =========================================================================
    def open_checkout_dialog():
        subtotal, total_diskon_prod, voucher_potongan, total_tagihan, total_qty = calculate_totals()
        selected_method = ["Tunai"]
        in_cash_received = ft.TextField(label="Uang Tunai (Rp)", value=str(total_tagihan), keyboard_type=ft.KeyboardType.NUMBER, width=240)
        txt_kembalian = ft.Text("Kembalian: Rp 0", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_800)

        def update_kembalian(e=None):
            try:
                nominal = int(in_cash_received.value or "0")
            except ValueError:
                nominal = 0
            change = nominal - total_tagihan
            if change >= 0:
                txt_kembalian.value = f"Kembalian: {format_rupiah(change)}"
                txt_kembalian.color = ft.Colors.GREEN_800
            else:
                txt_kembalian.value = f"Kurang: -{format_rupiah(abs(change))}"
                txt_kembalian.color = ft.Colors.RED_700
            page.update()

        in_cash_received.on_change = update_kembalian
        method_box = ft.Container()
        pay_tabs_row = ft.Row(spacing=6)

        qris_bytes = generate_qr_bytes(f"00020101021126580014ID.LINKAJA.WWW0118936009110021111111520459995802ID5916ERAFONE OFFICIAL6007JAKARTA6304{total_tagihan}")
        qris_img = ft.Image(src=qris_bytes, width=130, height=130) if qris_bytes else ft.Icon(ft.Icons.QR_CODE, size=100)

        def switch_pay(m):
            selected_method[0] = m
            render_pay_buttons()
            if m == "Tunai":
                method_box.content = ft.Column([
                    in_cash_received,
                    ft.Row([
                        ft.OutlinedButton("Uang Pas", on_click=lambda e: (setattr(in_cash_received, "value", str(total_tagihan)), update_kembalian())),
                        ft.OutlinedButton("50rb", on_click=lambda e: (setattr(in_cash_received, "value", "50000"), update_kembalian())),
                        ft.OutlinedButton("100rb", on_click=lambda e: (setattr(in_cash_received, "value", "100000"), update_kembalian())),
                        ft.OutlinedButton("500rb", on_click=lambda e: (setattr(in_cash_received, "value", "500000"), update_kembalian())),
                        ft.OutlinedButton("1jt", on_click=lambda e: (setattr(in_cash_received, "value", "1000000"), update_kembalian())),
                    ], wrap=True, spacing=4),
                    txt_kembalian
                ], spacing=6)
            elif m == "QRIS":
                method_box.content = ft.Column([
                    qris_img,
                    ft.Text("Scan QRIS Erafone Official Store", size=11, color=ft.Colors.GREY_700),
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6)
            elif m == "Debit / Kredit":
                method_box.content = ft.Column([
                    ft.Dropdown(label="Bank EDC", value="BCA", options=[ft.dropdown.Option("BCA"), ft.dropdown.Option("Mandiri"), ft.dropdown.Option("BRI")]),
                    ft.TextField(label="Approval Code / Ref (Opsional)", hint_text="cth: 981241"),
                ], spacing=6)
            elif m == "Cicilan / Paylater":
                c3 = format_rupiah(int(total_tagihan / 3))
                c6 = format_rupiah(int(total_tagihan / 6))
                c12 = format_rupiah(int(total_tagihan / 12))
                method_box.content = ft.Column([
                    ft.Text(f"3x: {c3}/bln • 6x: {c6}/bln • 12x: {c12}/bln", size=11, weight=ft.FontWeight.BOLD),
                    ft.Dropdown(label="Paylater", value="Kredivo 0%", options=[ft.dropdown.Option("Kredivo 0%"), ft.dropdown.Option("Akulaku Pay")]),
                ], spacing=6)
            page.update()

        def render_pay_buttons():
            pay_tabs_row.controls.clear()
            for m in ["Tunai", "QRIS", "Debit / Kredit", "Cicilan / Paylater"]:
                act = (m == selected_method[0])
                pay_tabs_row.controls.append(
                    ft.Container(
                        padding=ft.Padding(left=10, top=6, right=10, bottom=6),
                        bgcolor=ft.Colors.RED_700 if act else ft.Colors.GREY_100,
                        border_radius=8,
                        ink=True,
                        on_click=lambda e, method_name=m: switch_pay(method_name),
                        content=ft.Text(m, size=10, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE if act else ft.Colors.GREY_800),
                    )
                )

        switch_pay("Tunai")

        def finish_payment(e):
            method = selected_method[0]
            try:
                nominal_cash = int(in_cash_received.value or "0") if method == "Tunai" else total_tagihan
            except ValueError:
                nominal_cash = total_tagihan

            if method == "Tunai" and nominal_cash < total_tagihan:
                show_toast("Uang tunai kurang dari total tagihan!", ft.Colors.RED_700)
                return

            kembalian = max(0, nominal_cash - total_tagihan) if method == "Tunai" else 0
            now_dt = datetime.now()
            now_str = now_dt.strftime("%Y-%m-%d %H:%M")
            invoice_code = f"INV/{now_dt.strftime('%Y%m%d')}/ERF-{int(now_dt.timestamp()) % 10000:04d}"

            nama_kasir = "Kasir"
            if callable(get_current_user):
                u_info = get_current_user()
                if isinstance(u_info, dict):
                    nama_kasir = u_info.get("nama_lengkap", "Kasir")

            conn = get_connection()
            c = conn.cursor()

            first_pid = cart_items[0]["product_id"] if cart_items else 0
            first_imei = cart_items[0]["imei"] if cart_items else "-"

            c.execute("""
                INSERT INTO transactions (
                    no_invoice, customer_id, customer_nama, customer_telepon, total_item, subtotal,
                    diskon_nominal, voucher_kode, voucher_nominal, pajak_ppn, total_harga,
                    metode_bayar, nominal_diterima, kembalian, kasir, catatan, status, tanggal,
                    product_id, qty, imei
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, 'Transaksi Berhasil', 'Selesai', ?, ?, ?, ?)
            """, (
                invoice_code, selected_member.get("id"), selected_member.get("nama", "Pelanggan Umum"),
                selected_member.get("no_hp", "-"), total_qty, subtotal,
                (total_diskon_prod + voucher_potongan), applied_voucher["kode"], voucher_potongan,
                total_tagihan, method, nominal_cash, kembalian, nama_kasir, now_str,
                first_pid, total_qty, first_imei
            ))
            trx_id = c.lastrowid

            for it in cart_items:
                c.execute("""
                    INSERT INTO transaction_items (
                        transaction_id, product_id, nama_produk, merek, kategori,
                        harga_satuan, diskon_persen, harga_akhir, qty, subtotal, nomor_imei
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    trx_id, it["product_id"], it["nama"], it["merek"], it["kategori"],
                    it["harga"], it["diskon"], it["harga_akhir"], it["qty"], it["harga_akhir"] * it["qty"], it["imei"]
                ))
                c.execute("UPDATE products SET stok = MAX(0, stok - ?) WHERE id = ?", (it["qty"], it["product_id"]))

                if it["imei"] and it["imei"] != "-":
                    c.execute("""
                        UPDATE product_imei 
                        SET status = 'Terjual', tanggal_keluar = ?
                        WHERE nomor_imei = ?
                    """, (now_str, it["imei"]))

            conn.commit()
            conn.close()

            page.pop_dialog()
            show_receipt_dialog(trx_id, invoice_code, now_str, nama_kasir, method, nominal_cash, kembalian)
            cart_items.clear()
            calculate_totals()
            load_products_grid()
            if callable(on_transaction_success):
                on_transaction_success()

        checkout_dialog = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.Icons.POINT_OF_SALE, color=ft.Colors.RED_700, size=22),
                ft.Text("Proses Pembayaran", size=16, weight=ft.FontWeight.BOLD),
            ]),
            content=ft.Container(
                width=420,
                content=ft.Column(
                    tight=True,
                    spacing=10,
                    controls=[
                        ft.Container(
                            padding=12,
                            bgcolor=ft.Colors.RED_50,
                            border_radius=8,
                            content=ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text("Tagihan:", size=12, color=ft.Colors.GREY_700),
                                    ft.Text(format_rupiah(total_tagihan), size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700),
                                ]
                            )
                        ),
                        pay_tabs_row,
                        method_box,
                    ]
                )
            ),
            actions=[
                ft.TextButton("Batal", on_click=lambda e: (page.pop_dialog(), page.update())),
                ft.FilledButton("Konfirmasi Bayar", bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE, on_click=finish_payment),
            ]
        )
        page.show_dialog(checkout_dialog)
        page.update()

    # =========================================================================
    # DIALOG STRUK DIGITAL RESMI ERAFONE
    # =========================================================================
    def show_receipt_dialog(trx_id, invoice_code, waktu, nama_kasir, metode, bayar, kembali):
        conn = get_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM store_settings LIMIT 1")
        setting = dict(c.fetchone() or {})
        c.execute("SELECT * FROM transactions WHERE id = ?", (trx_id,))
        trx = dict(c.fetchone() or {})
        c.execute("SELECT * FROM transaction_items WHERE transaction_id = ?", (trx_id,))
        items = [dict(r) for r in c.fetchall()]
        conn.close()

        qr_bytes = generate_qr_bytes(f"https://erafone.com/verify?inv={invoice_code}")
        qr_img = ft.Image(src=qr_bytes, width=80, height=80) if qr_bytes else ft.Container()

        struk_dialog = ft.AlertDialog(
            title=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text("Struk Pembayaran Sukses", size=15, weight=ft.FontWeight.BOLD),
                    ft.IconButton(ft.Icons.CLOSE, on_click=lambda e: (page.pop_dialog(), page.update())),
                ]
            ),
            content=ft.Container(
                width=360,
                padding=10,
                border_radius=8,
                bgcolor=ft.Colors.WHITE,
                content=ft.Column(
                    tight=True,
                    scroll=ft.ScrollMode.AUTO,
                    spacing=6,
                    controls=[
                        ft.Column(
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=1,
                            controls=[
                                ft.Text(setting.get("nama_toko", "ERAFONE MEGASTORE"), size=14, weight=ft.FontWeight.BOLD),
                                ft.Text(setting.get("cabang", "Mall Kelapa Gading 3"), size=11, color=ft.Colors.GREY_700),
                            ]
                        ),
                        ft.Divider(height=1),
                        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("No Invoice:", size=10), ft.Text(invoice_code, size=10, weight=ft.FontWeight.BOLD)]),
                        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Waktu:", size=10), ft.Text(waktu, size=10)]),
                        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Kasir:", size=10), ft.Text(nama_kasir, size=10)]),
                        ft.Divider(height=1),
                        *[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text(f"{it['nama_produk']} x{it['qty']}", size=11),
                                    ft.Text(format_rupiah(it['subtotal']), size=11, weight=ft.FontWeight.BOLD),
                                ]
                            ) for it in items
                        ],
                        ft.Divider(height=1),
                        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("TOTAL BAYAR:", size=12, weight=ft.FontWeight.BOLD), ft.Text(format_rupiah(trx.get('total_harga', 0)), size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700)]),
                        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text(f"Metode ({metode}):", size=10), ft.Text(format_rupiah(bayar), size=10)]),
                        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Kembalian:", size=10), ft.Text(format_rupiah(kembali), size=10, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_800)]),
                        ft.Divider(height=1),
                        ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[qr_img, ft.Text("Barang resmi garansi TAM / iBox / SEIN", size=9, color=ft.Colors.GREY_600)])
                    ]
                )
            ),
            actions=[
                ft.FilledButton("Selesai", bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE, on_click=lambda e: (page.pop_dialog(), page.update())),
            ]
        )
        page.show_dialog(struk_dialog)
        page.update()

    def show_toast(msg: str, color=ft.Colors.GREEN_700):
        try:
            page.show_dialog(ft.SnackBar(content=ft.Text(msg, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD), bgcolor=color, duration=2200))
            page.update()
        except Exception:
            pass

    render_category_pills()
    load_products_grid()

    # =========================================================================
    # DYNAMIC LAYOUT: MOBILE VS DESKTOP
    # =========================================================================
    # 1. Mobile Layout Container
    mobile_content = ft.Container(
        padding=ft.Padding(left=16, top=12, right=16, bottom=8),
        expand=True,
        content=ft.Column(
            expand=True,
            spacing=10,
            controls=[
                category_pills_row,
                search_input,
                product_grid,
                floating_cart_bar,
            ]
        )
    )

    # 2. Desktop Layout Side-by-Side (Catalog on Left, Live Cart on Right)
    desktop_cart_panel = ft.Container(
        width=360,
        padding=16,
        bgcolor=ft.Colors.WHITE,
        border_radius=16,
        border=ft.Border.all(1, ft.Colors.GREY_200),
        content=ft.Column(
            spacing=10,
            expand=True,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Row([
                            ft.Icon(ft.Icons.SHOPPING_BAG, color=ft.Colors.RED_700, size=20),
                            ft.Text("Keranjang Kasir", size=15, weight=ft.FontWeight.BOLD),
                        ]),
                        desktop_item_cnt,
                    ]
                ),
                dropdown_members,
                ft.Divider(height=1),
                desktop_cart_list,
                ft.Divider(height=1),
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Subtotal:", size=11, color=ft.Colors.GREY_600), desktop_subtotal]),
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Potongan Diskon:", size=11, color=ft.Colors.GREY_600), desktop_diskon]),
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Text("Total Tagihan:", size=13, weight=ft.FontWeight.BOLD), desktop_total]),
                ft.Container(
                    height=44,
                    bgcolor=ft.Colors.RED_700,
                    border_radius=8,
                    ink=True,
                    on_click=lambda e: open_checkout_dialog(),
                    alignment=ft.Alignment(0, 0),
                    content=ft.Text("PROSES PEMBAYARAN", color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD, size=13),
                )
            ]
        )
    )

    desktop_catalog_col = ft.Container(
        expand=True,
        content=ft.Column(
            spacing=10,
            expand=True,
            controls=[
                ft.Row([search_input, category_pills_row]),
                product_grid,
            ]
        )
    )

    desktop_content = ft.Container(
        padding=16,
        expand=True,
        content=ft.Row(
            spacing=16,
            expand=True,
            controls=[
                desktop_catalog_col,
                desktop_cart_panel,
            ]
        )
    )

    body_container = ft.Container(content=mobile_content, expand=True)

    def set_responsive_mode(is_desktop: bool):
        is_desktop_view[0] = is_desktop
        if is_desktop:
            product_grid.max_extent = 280
            product_grid.runs_count = 3
            body_container.content = desktop_content
        else:
            product_grid.max_extent = 240
            product_grid.runs_count = 2
            body_container.content = mobile_content
        load_products_grid()

    # Container View Utama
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

    return view_container, load_products_grid, show_receipt_dialog, set_responsive_mode
