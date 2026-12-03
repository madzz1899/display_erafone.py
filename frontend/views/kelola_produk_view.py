import os
import shutil
import time
import flet as ft
from datetime import datetime
from backend.database import get_connection
from frontend.components.product_card import format_rupiah, get_product_icon
from frontend.views.admin_view import choose_image_file, UPLOAD_DIR

if not hasattr(ft, "ElevatedButton") and hasattr(ft, "FilledButton"):
    ft.ElevatedButton = ft.FilledButton
if not hasattr(ft.border, "all") and hasattr(ft, "Border") and hasattr(ft.Border, "all"):
    ft.border.all = ft.Border.all

def create_kelola_produk_view(page: ft.Page, on_open_menu=None, on_inventory_changed=None):
    selected_category = ["Semua"]
    search_keyword = [""]
    is_desktop_view = [False]

    # =========================================================================
    # HEADER SCREEN 4: KELOLA PRODUK (MERAH)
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
                                ft.Text("Kelola Produk", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                ft.Text("Manage menu dan stok produk", size=11, color=ft.Colors.WHITE_70),
                            ]
                        )
                    ]
                ),
                ft.Container(
                    padding=8,
                    bgcolor="#33FFFFFF",
                    border_radius=10,
                    content=ft.Icon(ft.Icons.INVENTORY_2, color=ft.Colors.WHITE, size=20),
                )
            ]
        )
    )

    # Category Filter Pills
    category_pills_row = ft.Row(spacing=8, scroll=ft.ScrollMode.AUTO)

    # Desktop Search Bar
    search_input = ft.TextField(
        hint_text="Cari nama produk / SKU...",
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
        load_product_data()
        page.update()

    # Hero Summary Card
    hero_card_box = ft.Container()

    # Mobile Product Items List
    prod_items_list = ft.ListView(expand=True, spacing=8)

    # Desktop Product Grid
    prod_grid = ft.GridView(
        expand=True,
        runs_count=2,
        max_extent=480,
        child_aspect_ratio=2.6,
        spacing=10,
        run_spacing=10,
    )

    # =========================================================================
    # DIALOG TAMBAH PRODUK BARU & UPLOAD FOTO (RESPONSIF MOBILE & DESKTOP)
    # =========================================================================
    def open_modal_tambah_produk(e=None):
        is_mob = not is_desktop_view[0]
        cur_w = getattr(page, "width", 400) or 400
        dlg_w = 360 if is_mob else min(560, int(cur_w * 0.9))

        in_nama = ft.TextField(label="Nama Produk *", hint_text="cth: iPhone 16 Pro Max 256GB", expand=True, dense=True)
        in_merek = ft.TextField(label="Merek (Brand)", hint_text="cth: Apple, Samsung, Xiaomi", expand=True, dense=True)
        in_sku = ft.TextField(label="Kode SKU (Otomatis jika kosong)", hint_text="cth: ERF-APL-IP16PM", expand=True, dense=True)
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
        in_diskon = ft.TextField(label="Diskon (%)", value="0", expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        in_stok = ft.TextField(label="Stok Awal", value="10", expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        in_min_stok = ft.TextField(label="Min Stok", value="3", expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        in_rak = ft.TextField(label="Lokasi Rak", hint_text="cth: Meja Display A1", expand=True, dense=True)
        in_garansi = ft.TextField(label="Garansi", value="1 Tahun Resmi TAM/iBox", expand=True, dense=True)
        in_spek = ft.TextField(label="Spesifikasi Singkat", hint_text="cth: RAM 8GB, 256GB, Layar OLED 120Hz...", expand=True, multiline=True, min_lines=2, dense=True)

        # Foto produk state & live preview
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
            label="Link / Path Foto Produk",
            hint_text="Pilih file atau tempel link URL foto...",
            dense=True,
            expand=True,
        )

        def update_photo_preview(path_val: str):
            cur_img_path[0] = (path_val or "").strip()
            in_gambar.value = cur_img_path[0]
            if cur_img_path[0]:
                preview_box.content = ft.Image(
                    src=cur_img_path[0],
                    fit="contain",
                    width=80,
                    height=80,
                    border_radius=8,
                )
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

        photo_section = ft.Container(
            padding=10,
            bgcolor=ft.Colors.WHITE,
            border=ft.Border.all(1, ft.Colors.GREY_300),
            border_radius=10,
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Text("Foto Produk (Upload Komputer / Tempel Link)", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_800),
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
                                        ft.FilledButton("Pilih File Foto", icon=ft.Icons.UPLOAD_FILE, bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE, height=34, on_click=pick_local_file),
                                        ft.TextButton("Hapus", icon=ft.Icons.DELETE_OUTLINE, icon_color=ft.Colors.RED_600, on_click=lambda e: update_photo_preview("")),
                                    ]),
                                    in_gambar,
                                ]
                            )
                        ]
                    )
                ]
            )
        )

        def close_m(e):
            page.pop_dialog()
            page.update()

        def save_p(e):
            if not in_nama.value or not in_jual.value:
                show_toast("Nama produk dan harga jual wajib diisi!", ft.Colors.RED_700)
                return
            try:
                h_m = int(in_modal.value or "0")
                h_j = int(in_jual.value or "0")
                disc = max(0, min(100, int(in_diskon.value or "0")))
                stk = max(0, int(in_stok.value or "0"))
                min_s = max(1, int(in_min_stok.value or "3"))
                if h_j <= 0:
                    raise ValueError
            except ValueError:
                show_toast("Format harga, diskon, atau stok tidak valid!", ft.Colors.RED_700)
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
                sku_val, nama_val, (in_merek.value or "Erafone").strip(), in_kategori.value or "Smartphone",
                h_m, h_j, disc, stk, min_s, (in_spek.value or "-").strip(),
                (in_rak.value or "Rak Utama").strip(), (in_garansi.value or "1 Tahun Resmi").strip(),
                cur_img_path[0], datetime.now().strftime("%Y-%m-%d %H:%M")
            ))
            pid = c.lastrowid

            # Catat kartu stok awal
            c.execute("""
                INSERT INTO stock_logs (product_id, tipe, qty_perubahan, stok_sebelum, stok_sesudah, keterangan, operator, tanggal)
                VALUES (?, 'Restock Masuk', ?, 0, ?, 'Stok Awal Produk Baru', 'Admin', ?)
            """, (pid, stk, stk, datetime.now().strftime("%Y-%m-%d %H:%M")))

            if in_kategori.value == "Smartphone" and stk > 0:
                base_imei = 352890000000000 + (pid * 10000)
                for i in range(stk):
                    c.execute("""
                        INSERT INTO product_imei (product_id, nomor_imei, status, tanggal_masuk)
                        VALUES (?, ?, 'Tersedia', ?)
                    """, (pid, str(base_imei + i + 1), datetime.now().strftime("%Y-%m-%d %H:%M")))

            conn.commit()
            conn.close()

            page.pop_dialog()
            show_toast(f"Produk '{nama_val}' berhasil ditambahkan!", ft.Colors.GREEN_700)
            load_product_data()
            if callable(on_inventory_changed):
                on_inventory_changed()

        form_controls = [
            photo_section,
            in_nama,
            ft.Row([in_merek, in_kategori], spacing=8),
            ft.Row([in_sku, in_rak], spacing=8),
            ft.Row([in_modal, in_jual], spacing=8),
            ft.Row([in_diskon, in_stok, in_min_stok], spacing=8),
            in_garansi,
            in_spek,
        ]

        dialog_tambah = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.Icons.ADD_BOX, color=ft.Colors.RED_700, size=22),
                ft.Text("Tambah Produk Manual", size=16, weight=ft.FontWeight.BOLD),
            ]),
            content=ft.Container(
                width=dlg_w,
                content=ft.Column(tight=True, scroll=ft.ScrollMode.AUTO, spacing=10, controls=form_controls)
            ),
            actions=[
                ft.TextButton("Batal", on_click=close_m),
                ft.FilledButton("Simpan Produk", bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE, on_click=save_p),
            ]
        )
        page.show_dialog(dialog_tambah)
        page.update()

    # =========================================================================
    # DIALOG EDIT DATA & FOTO PRODUK (MOBILE & DESKTOP)
    # =========================================================================
    def open_modal_edit_produk(prod: dict):
        pid = prod["id"]
        is_mob = not is_desktop_view[0]
        cur_w = getattr(page, "width", 400) or 400
        dlg_w = 360 if is_mob else min(560, int(cur_w * 0.9))

        in_nama = ft.TextField(label="Nama Produk *", value=prod.get("nama_produk", ""), expand=True, dense=True)
        in_merek = ft.TextField(label="Merek (Brand)", value=prod.get("merek", ""), expand=True, dense=True)
        in_sku = ft.TextField(label="Kode SKU", value=prod.get("kode_sku", ""), expand=True, dense=True)
        in_kategori = ft.Dropdown(
            label="Kategori",
            expand=True,
            dense=True,
            value=prod.get("kategori", "Smartphone"),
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
        in_diskon = ft.TextField(label="Diskon (%)", value=str(prod.get("diskon", 0)), expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        in_stok = ft.TextField(label="Stok Unit", value=str(prod.get("stok", 0)), expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        in_min_stok = ft.TextField(label="Min Stok", value=str(prod.get("min_stok", 3)), expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        in_rak = ft.TextField(label="Lokasi Rak", value=prod.get("lokasi_rak", "Rak Utama"), expand=True, dense=True)
        in_garansi = ft.TextField(label="Garansi", value=prod.get("garansi", "1 Tahun Resmi"), expand=True, dense=True)
        in_spek = ft.TextField(label="Spesifikasi Singkat", value=prod.get("spesifikasi", "-"), expand=True, multiline=True, min_lines=2, dense=True)

        cur_img_path = [prod.get("gambar", "") or ""]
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

        photo_section = ft.Container(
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
                                        ft.FilledButton("Ganti File Foto", icon=ft.Icons.UPLOAD_FILE, bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE, height=34, on_click=pick_edit_file),
                                        ft.TextButton("Hapus", icon=ft.Icons.DELETE_OUTLINE, icon_color=ft.Colors.RED_600, on_click=lambda e: update_edit_preview("")),
                                    ]),
                                    in_gambar,
                                ]
                            )
                        ]
                    )
                ]
            )
        )

        def close_e(e):
            page.pop_dialog()
            page.update()

        def save_e(e):
            if not in_nama.value or not in_jual.value:
                show_toast("Nama produk dan harga jual wajib diisi!", ft.Colors.RED_700)
                return
            try:
                h_m = int(in_modal.value or "0")
                h_j = int(in_jual.value or "0")
                disc = max(0, min(100, int(in_diskon.value or "0")))
                stk = max(0, int(in_stok.value or "0"))
                min_s = max(1, int(in_min_stok.value or "3"))
            except ValueError:
                show_toast("Format harga / stok tidak valid!", ft.Colors.RED_700)
                return

            conn = get_connection()
            c = conn.cursor()
            c.execute("""
                UPDATE products
                SET kode_sku = ?, nama_produk = ?, merek = ?, kategori = ?,
                    harga_modal = ?, harga = ?, diskon = ?, stok = ?, min_stok = ?,
                    lokasi_rak = ?, garansi = ?, spesifikasi = ?, gambar = ?
                WHERE id = ?
            """, (
                in_sku.value.strip(), in_nama.value.strip(), in_merek.value.strip(), in_kategori.value,
                h_m, h_j, disc, stk, min_s, in_rak.value.strip(), in_garansi.value.strip(),
                in_spek.value.strip(), cur_img_path[0], pid
            ))
            conn.commit()
            conn.close()

            page.pop_dialog()
            show_toast(f"Data '{in_nama.value}' berhasil diperbarui!", ft.Colors.GREEN_700)
            load_product_data()
            if callable(on_inventory_changed):
                on_inventory_changed()

        form_controls = [
            photo_section,
            in_nama,
            ft.Row([in_merek, in_kategori], spacing=8),
            ft.Row([in_sku, in_rak], spacing=8),
            ft.Row([in_modal, in_jual], spacing=8),
            ft.Row([in_diskon, in_stok, in_min_stok], spacing=8),
            in_garansi,
            in_spek,
        ]

        dialog_edit = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.Icons.EDIT_NOTE, color=ft.Colors.RED_700, size=22),
                ft.Text("Edit Produk & Foto", size=16, weight=ft.FontWeight.BOLD),
            ]),
            content=ft.Container(
                width=dlg_w,
                content=ft.Column(tight=True, scroll=ft.ScrollMode.AUTO, spacing=10, controls=form_controls)
            ),
            actions=[
                ft.TextButton("Batal", on_click=close_e),
                ft.FilledButton("Simpan Perubahan", bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE, on_click=save_e),
            ]
        )
        page.show_dialog(dialog_edit)
        page.update()

    # =========================================================================
    # DIALOG HAPUS PRODUK
    # =========================================================================
    def confirm_delete_produk(prod: dict):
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
            load_product_data()
            if callable(on_inventory_changed):
                on_inventory_changed()

        dialog_del = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.Icons.WARNING_AMBER, color=ft.Colors.RED_700, size=24),
                ft.Text("Hapus Produk?", weight=ft.FontWeight.BOLD, size=16),
            ]),
            content=ft.Text(f"Apakah Anda yakin ingin menghapus produk '{pname}'? Data stok & seri IMEI terkait juga akan dihapus."),
            actions=[
                ft.TextButton("Batal", on_click=lambda e: (page.pop_dialog(), page.update())),
                ft.FilledButton("Hapus Produk", bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE, on_click=do_delete),
            ]
        )
        page.show_dialog(dialog_del)
        page.update()

    # =========================================================================
    # ACTION MENU SHEET UNTUK MOBILE (KLIK KARTU PRODUK)
    # =========================================================================
    def open_product_action_sheet(prod: dict):
        pname = prod.get("nama_produk", "Produk")
        stk = int(prod.get("stok", 0))

        def on_act_edit(e):
            page.pop_dialog()
            open_modal_edit_produk(prod)

        def on_act_restock(e):
            page.pop_dialog()
            open_quick_restock_modal(prod["id"], pname, stk)

        def on_act_delete(e):
            page.pop_dialog()
            confirm_delete_produk(prod)

        dialog_act = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.Icons.TUNE, color=ft.Colors.RED_700, size=22),
                ft.Text(f"Aksi Produk", size=15, weight=ft.FontWeight.BOLD),
            ]),
            content=ft.Container(
                width=320,
                content=ft.Column(
                    tight=True,
                    spacing=6,
                    controls=[
                        ft.Text(pname, size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_800),
                        ft.Text(f"Stok saat ini: {stk} unit • {format_rupiah(prod.get('harga', 0))}", size=11, color=ft.Colors.GREY_600),
                        ft.Divider(height=8),
                        ft.ListTile(leading=ft.Icon(ft.Icons.EDIT_OUTLINED, color=ft.Colors.BLUE_800), title=ft.Text("Edit Data & Ganti Foto", size=13), on_click=on_act_edit),
                        ft.ListTile(leading=ft.Icon(ft.Icons.ADD_SHOPPING_CART, color=ft.Colors.GREEN_700), title=ft.Text("Restock Unit Cepat (+)", size=13), on_click=on_act_restock),
                        ft.ListTile(leading=ft.Icon(ft.Icons.DELETE_OUTLINE, color=ft.Colors.RED_700), title=ft.Text("Hapus Produk", size=13, color=ft.Colors.RED_700), on_click=on_act_delete),
                    ]
                )
            ),
            actions=[ft.TextButton("Tutup", on_click=lambda e: (page.pop_dialog(), page.update()))]
        )
        page.show_dialog(dialog_act)
        page.update()

    # =========================================================================
    # DIALOG RESTOCK UNIT PRODUK
    # =========================================================================
    def open_quick_restock_modal(prod_id, prod_name, current_stock):
        in_qty = ft.TextField(label="Jumlah Tambahan Unit", value="5", width=180, keyboard_type=ft.KeyboardType.NUMBER)

        def close_r(e):
            page.pop_dialog()
            page.update()

        def submit_r(e):
            try:
                qty_add = int(in_qty.value or "0")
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
                VALUES (?, 'Restock Masuk', ?, ?, ?, 'Restock Barang Masuk', 'Admin', ?)
            """, (prod_id, qty_add, current_stock, stok_baru, now_str))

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
            load_product_data()
            if callable(on_inventory_changed):
                on_inventory_changed()

        dialog_r = ft.AlertDialog(
            title=ft.Text(f"Restock Unit: {prod_name}", weight=ft.FontWeight.BOLD),
            content=ft.Container(
                width=360,
                content=ft.Column(tight=True, spacing=10, controls=[
                    ft.Text(f"Stok saat ini: {current_stock} unit", size=12, color=ft.Colors.GREY_700),
                    in_qty,
                ])
            ),
            actions=[
                ft.TextButton("Batal", on_click=close_r),
                ft.FilledButton("Simpan Restock", bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE, on_click=submit_r),
            ]
        )
        page.show_dialog(dialog_r)
        page.update()

    def render_category_pills():
        category_pills_row.controls.clear()
        cats = ["Semua", "Smartphone", "Tablet", "Audio", "Wearable", "Accessories"]
        for c in cats:
            is_active = (c == selected_category[0])
            bg = ft.Colors.RED_700 if is_active else ft.Colors.WHITE
            fg = ft.Colors.WHITE if is_active else ft.Colors.GREY_800
            pill = ft.Container(
                padding=ft.Padding(left=16, top=7, right=16, bottom=7),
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
        load_product_data()
        page.update()

    def load_product_data():
        conn = get_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM products WHERE status = 'Aktif' ORDER BY id DESC")
        all_prods = [dict(r) for r in c.fetchall()]
        conn.close()

        cat = selected_category[0]
        filtered = []
        for p in all_prods:
            if cat != "Semua" and p.get("kategori") != cat:
                continue
            if search_keyword[0]:
                nm = str(p.get("nama_produk") or "").lower()
                sk = str(p.get("kode_sku") or "").lower()
                if search_keyword[0] not in nm and search_keyword[0] not in sk:
                    continue
            filtered.append(p)

        # Hitung Nilai Aset Barang, Total Stok, dan Est. Profit
        total_nilai_barang = sum([int(p.get("harga") or 0) * int(p.get("stok") or 0) for p in all_prods])
        total_stok_pcs = sum([int(p.get("stok") or 0) for p in all_prods])
        jenis_produk_count = len(all_prods)
        est_profit = sum([
            (int(p.get("harga") or 0) - int(p.get("harga_modal") or 0)) * int(p.get("stok") or 0)
            for p in all_prods
        ])

        # 1. Hero Card Persis seperti di gambar (Screen 4)
        hero_card_box.content = ft.Container(
            padding=16,
            border_radius=16,
            bgcolor=ft.Colors.RED_700,
            content=ft.Column(
                spacing=12,
                controls=[
                    # Baris Atas: Total Nilai Barang & Graph Button
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Column(
                                spacing=2,
                                controls=[
                                    ft.Text("Total Nilai Barang (Aset)", size=11, color=ft.Colors.WHITE_70),
                                    ft.Text(format_rupiah(total_nilai_barang), size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                ]
                            ),
                            ft.Container(
                                padding=8,
                                bgcolor="#33FFFFFF",
                                border_radius=10,
                                content=ft.Icon(ft.Icons.AUTO_GRAPH, color=ft.Colors.WHITE, size=18),
                            )
                        ]
                    ),
                    # Baris Bawah: 3 Kotak Transparan (Jenis Produk, Total Stok, Est. Profit)
                    ft.Row(
                        spacing=8,
                        controls=[
                            ft.Container(
                                expand=True,
                                padding=8,
                                bgcolor="#26FFFFFF",
                                border_radius=10,
                                content=ft.Column(
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    spacing=2,
                                    controls=[
                                        ft.Icon(ft.Icons.CATEGORY, size=14, color=ft.Colors.WHITE),
                                        ft.Text("Jenis Produk", size=9, color=ft.Colors.WHITE_70),
                                        ft.Text(f"{jenis_produk_count}", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                    ]
                                )
                            ),
                            ft.Container(
                                expand=True,
                                padding=8,
                                bgcolor="#26FFFFFF",
                                border_radius=10,
                                content=ft.Column(
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    spacing=2,
                                    controls=[
                                        ft.Icon(ft.Icons.INVENTORY, size=14, color=ft.Colors.WHITE),
                                        ft.Text("Total Stok", size=9, color=ft.Colors.WHITE_70),
                                        ft.Text(f"{total_stok_pcs} Pcs", size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                    ]
                                )
                            ),
                            ft.Container(
                                expand=True,
                                padding=8,
                                bgcolor="#26FFFFFF",
                                border_radius=10,
                                content=ft.Column(
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    spacing=2,
                                    controls=[
                                        ft.Icon(ft.Icons.MONETIZATION_ON, size=14, color=ft.Colors.WHITE),
                                        ft.Text("Est. Profit", size=9, color=ft.Colors.WHITE_70),
                                        ft.Text(format_rupiah(est_profit), size=11, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                                    ]
                                )
                            ),
                        ]
                    )
                ]
            )
        )

        # 2. Product Items (Horizontal List Cards) Persis di gambar
        prod_items_list.controls.clear()
        prod_grid.controls.clear()

        if not filtered:
            empty_banner = ft.Container(
                padding=30,
                alignment=ft.Alignment(0, 0),
                content=ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=10,
                    controls=[
                        ft.Icon(ft.Icons.INVENTORY_2_OUTLINED, size=52, color=ft.Colors.GREY_400),
                        ft.Text("Belum Ada Produk Tersedia", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_700),
                        ft.Text("Katalog produk masih kosong. Tambahkan barang baru secara manual beserta fotonya.", size=11, color=ft.Colors.GREY_500, text_align=ft.TextAlign.CENTER),
                        ft.FilledButton(
                            "+ Tambah Produk Manual",
                            icon=ft.Icons.ADD,
                            bgcolor=ft.Colors.RED_700,
                            color=ft.Colors.WHITE,
                            on_click=open_modal_tambah_produk,
                        )
                    ]
                )
            )
            prod_items_list.controls.append(empty_banner)
            prod_grid.controls.append(empty_banner)
        else:
            for p in filtered:
                pid = p.get("id")
                nama = p.get("nama_produk", "-")
                kategori = p.get("kategori", "Smartphone")
                stok = int(p.get("stok") or 0)
                h_jual = int(p.get("harga") or 0)
                h_modal = int(p.get("harga_modal") or 0)

                # Badge Stok
                if stok <= 0:
                    stk_bg = ft.Colors.RED_50
                    stk_fg = ft.Colors.RED_800
                    stk_label = "Habis"
                elif stok <= 3:
                    stk_bg = ft.Colors.AMBER_50
                    stk_fg = ft.Colors.AMBER_900
                    stk_label = f"Sisa {stok}"
                else:
                    stk_bg = ft.Colors.GREEN_50
                    stk_fg = ft.Colors.GREEN_800
                    stk_label = f"Stok: {stok}"

                item_card = ft.Card(
                    elevation=1,
                    content=ft.Container(
                        padding=12,
                        border_radius=14,
                        bgcolor=ft.Colors.WHITE,
                        ink=True,
                        tooltip="Klik untuk Edit, Restock, atau Hapus Produk",
                        on_click=lambda e, pr=p: open_product_action_sheet(pr),
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Row(
                                    spacing=10,
                                    expand=True,
                                    controls=[
                                        ft.Container(
                                            width=38,
                                            height=38,
                                            border_radius=8,
                                            clip_behavior=ft.ClipBehavior.HARD_EDGE,
                                            content=ft.Image(src=p["gambar"].strip(), fit="cover")
                                        ) if p.get("gambar") and p["gambar"].strip() else ft.Container(
                                            padding=8,
                                            bgcolor=ft.Colors.RED_50,
                                            border_radius=10,
                                            content=ft.Icon(get_product_icon(kategori), size=20, color=ft.Colors.RED_700),
                                        ),
                                        ft.Column(
                                            spacing=2,
                                            expand=True,
                                            controls=[
                                                ft.Text(nama, size=13, weight=ft.FontWeight.BOLD, max_lines=1),
                                                ft.Row(
                                                    spacing=6,
                                                    tight=True,
                                                    controls=[
                                                        ft.Container(
                                                            padding=ft.Padding(left=6, top=2, right=6, bottom=2),
                                                            bgcolor=stk_bg,
                                                            border_radius=4,
                                                            content=ft.Text(stk_label, size=9, weight=ft.FontWeight.BOLD, color=stk_fg),
                                                        ),
                                                        ft.Text("• Ketuk untuk opsi", size=9, color=ft.Colors.GREY_500),
                                                    ]
                                                ),
                                            ]
                                        ),
                                    ]
                                ),
                                ft.Column(
                                    horizontal_alignment=ft.CrossAxisAlignment.END,
                                    spacing=1,
                                    controls=[
                                        ft.Text(format_rupiah(h_jual), size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.RED_700),
                                        ft.Text(f"Modal: {format_rupiah(h_modal)}", size=10, color=ft.Colors.GREY_600),
                                    ]
                                )
                            ]
                        )
                    )
                )
                prod_items_list.controls.append(item_card)
                prod_grid.controls.append(item_card)

    def show_toast(msg: str, color=ft.Colors.GREEN_700):
        try:
            page.show_dialog(ft.SnackBar(content=ft.Text(msg, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD), bgcolor=color, duration=2500))
            page.update()
        except Exception:
            pass

    render_category_pills()
    load_product_data()

    # Floating Bottom Button: + Tambah Menu / Produk (Mobile)
    btn_floating_tambah = ft.Container(
        padding=ft.Padding(left=20, top=12, right=20, bottom=12),
        bgcolor=ft.Colors.RED_700,
        border_radius=25,
        shadow=ft.BoxShadow(spread_radius=1, blur_radius=8, color=ft.Colors.RED_200),
        ink=True,
        on_click=open_modal_tambah_produk,
        content=ft.Row(
            tight=True,
            spacing=6,
            controls=[
                ft.Icon(ft.Icons.ADD, size=18, color=ft.Colors.WHITE),
                ft.Text("Tambah Menu / Produk", color=ft.Colors.WHITE, size=12, weight=ft.FontWeight.BOLD),
            ]
        )
    )

    # Desktop Header Action Button
    btn_desktop_tambah = ft.FilledButton(
        "Tambah Produk Baru",
        icon=ft.Icons.ADD,
        bgcolor=ft.Colors.RED_700,
        color=ft.Colors.WHITE,
        height=38,
        on_click=open_modal_tambah_produk,
    )

    # Mobile Layout (Vertical scrollable list persis Screen 4)
    mobile_content = ft.Container(
        padding=ft.Padding(left=16, top=12, right=16, bottom=8),
        expand=True,
        content=ft.Column(
            expand=True,
            spacing=12,
            controls=[
                category_pills_row,
                hero_card_box,
                prod_items_list,
                ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[btn_floating_tambah]),
            ]
        )
    )

    # Desktop Layout
    desktop_content = ft.Container(
        padding=16,
        expand=True,
        content=ft.Column(
            expand=True,
            spacing=14,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        category_pills_row,
                        ft.Row(
                            spacing=10,
                            controls=[
                                ft.Container(width=280, content=search_input),
                                btn_desktop_tambah,
                            ]
                        )
                    ]
                ),
                hero_card_box,
                prod_grid,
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
        load_product_data()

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

    return view_container, load_product_data, set_responsive_mode
