import os
import traceback
import gradio as gr

from exceptions.customExceptions import EcommerceError, PasswordMismatchError
from repostories.jsonRepo import JsonRepository
from models.order import Order
from services.authService import AuthService
from services.userService import UserService
from services.categoryServise import CategoryService
from services.productService import ProductService
from services.cartService import CartService
from services.orderService import OrderService

# ============================================================
#  Repo və servislər
# ============================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(BASE_DIR, "database")
os.makedirs(DB_DIR, exist_ok=True)


def make_repo(filename):
    """JSON fayl yoxdursa və ya boşdursa [] ilə yaradır."""
    path = os.path.join(DB_DIR, filename)
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        with open(path, "w", encoding="utf-8") as f:
            f.write("[]")
    return JsonRepository(path)


user_repo = make_repo("users.json")
category_repo = make_repo("categories.json")
product_repo = make_repo("products.json")
cart_repo = make_repo("carts.json")
order_repo = make_repo("orders.json")

auth = AuthService(user_repo)
users = UserService(user_repo, order_repo, auth)
categories = CategoryService(category_repo, product_repo)
products = ProductService(product_repo, categories, order_repo)
carts = CartService(cart_repo, product_repo)
orders = OrderService(order_repo, product_repo, carts, user_repo)

STATUSES = list(Order.STATUSES)


# ============================================================
#  Köməkçi funksiyalar
# ============================================================
def show_error(e, n=1):
    """Xətanı ekranda göstərir, çıxışları dəyişmir (n = çıxış sayı)."""
    if not isinstance(e, EcommerceError):
        traceback.print_exc()
    gr.Warning(getattr(e, "message", None) or str(e))
    if n == 1:
        return gr.skip()
    return tuple(gr.skip() for _ in range(n))


def current_user(uid):
    """State-dəki id-yə görə istifadəçini fayldan təzədən oxuyur."""
    if not uid:
        raise ValueError("Əvvəlcə daxil olun")
    data = user_repo.get_by_id(uid)
    if data is None:
        raise ValueError("İstifadəçi tapılmadı")
    user = auth.to_user(data)
    if user.is_blocked:
        raise ValueError("Hesabınız bloklanıb")
    return user


def money(x):
    return f"{float(x):.2f} AZN"


def item_price(item):
    return getattr(item, "price", None) or getattr(item, "unitPrice", 0) or 0


def order_total(order):
    total = getattr(order, "totalPrice", None)
    if total is None:
        total = sum(item_price(i) * i.quantity for i in order.items)
    return total


def order_items_text(order):
    return ", ".join(f"{i.productName} × {i.quantity}" for i in order.items)


def dropdown(pairs):
    """pairs = [(yazı, dəyər), ...] — dropdown-u yeniləyir, seçimi sıfırlayır."""
    return gr.update(choices=pairs, value=None)


# ============================================================
#  Giriş / Qeydiyyat
# ============================================================
def login(gmail, password):
    gmail = (gmail or "").strip()
    if not gmail or not password:
        gr.Warning("Gmail və şifrəni daxil edin")
        return gr.skip(), gr.skip(), gr.skip(), gr.skip(), gr.skip()
    try:
        user = auth.login(gmail, password)
    except Exception as e:
        return show_error(e, 5)
    is_admin = user.role == "admin"
    rol = "Admin" if is_admin else "Müştəri"
    header = f"### 👤 {user.name} {user.surname} · {rol}"
    return (user.id,
            gr.update(visible=False),
            gr.update(visible=not is_admin),
            gr.update(visible=is_admin),
            header)


def logout():
    return None, gr.update(visible=True), gr.update(visible=False), \
        gr.update(visible=False), ""


def register(name, surname, gmail, password, confirm):
    try:
        if not all([(name or "").strip(), (surname or "").strip(),
                    (gmail or "").strip(), password, confirm]):
            raise ValueError("Bütün sahələri doldurun")
        PasswordMismatchError.check(password, confirm)
        auth.register(name, surname, gmail, password)
        gr.Info("Qeydiyyat uğurludur, indi daxil ola bilərsiniz")
        return "", "", "", "", ""
    except Exception as e:
        return show_error(e, 5)


def first_admin(name, surname, gmail, password):
    try:
        auth.create_admin(name, surname, gmail, password)
        gr.Info("İlkin admin yaradıldı, indi daxil ola bilərsiniz")
        return ""
    except Exception as e:
        return show_error(e, 1)


# ============================================================
#  Müştəri: məhsullar
# ============================================================
PROD_HEAD = ["ID", "Ad", "Kateqoriya", "Qiymət", "Stok", "Təsvir"]


def load_products(uid, keyword, cat_id):
    user = current_user(uid)
    cat_names = {c.id: c.name for c in categories.get_active_categories()}
    keyword = (keyword or "").strip()
    if keyword:
        items = products.searchProducts(user, keyword)
    else:
        items = products.getActiveProducts(user)
    if cat_id:
        items = [p for p in items if p.categoryId == cat_id]
    rows = [[p.id, p.name, cat_names.get(p.categoryId, "-"), money(p.getPrice()),
             p.getStock(), p.description or ""] for p in items]
    pairs = [(f"{p.name} — {money(p.getPrice())} (stok: {p.getStock()})", p.id)
             for p in items if p.getStock() > 0]
    return rows, dropdown(pairs)


def category_filter():
    pairs = [("Hamısı", "")]
    for c in categories.get_active_categories():
        pairs.append((c.name, c.id))
    return gr.update(choices=pairs, value="")


def search_products(uid, keyword, cat_id):
    try:
        return load_products(uid, keyword, cat_id)
    except Exception as e:
        return show_error(e, 2)


# ============================================================
#  Müştəri: səbət
# ============================================================
CART_HEAD = ["Məhsul ID", "Ad", "Qiymət", "Say", "Cəmi"]


def load_cart(uid):
    user = current_user(uid)
    cart, warnings = carts.getCartWarnings(user)
    for w in warnings:
        gr.Warning(w)
    rows = [[i.productId, i.productName, money(i.price), i.quantity,
             money(i.price * i.quantity)] for i in cart.items]
    total = sum(i.price * i.quantity for i in cart.items)
    summary = f"**Ümumi məbləğ:** {money(total)}" if rows else "Səbət boşdur"
    pairs = [(f"{i.productName} × {i.quantity}", i.productId) for i in cart.items]
    return rows, summary, dropdown(pairs)


def refresh_cart(uid):
    try:
        return load_cart(uid)
    except Exception as e:
        return show_error(e, 3)


def add_to_cart(uid, product_id, qty):
    try:
        if not product_id:
            raise ValueError("Məhsul seçin")
        carts.addToCart(current_user(uid), product_id, int(qty or 1))
        gr.Info("Səbətə əlavə edildi")
        return load_cart(uid)
    except Exception as e:
        return show_error(e, 3)


def set_quantity(uid, product_id, qty):
    try:
        if not product_id:
            raise ValueError("Səbətdən məhsul seçin")
        if qty is None:
            qty = 1
        carts.updateQuantity(current_user(uid), product_id, int(qty))
        return load_cart(uid)
    except Exception as e:
        return show_error(e, 3)


def remove_from_cart(uid, product_id):
    try:
        if not product_id:
            raise ValueError("Səbətdən məhsul seçin")
        carts.removeFromCart(current_user(uid), product_id)
        return load_cart(uid)
    except Exception as e:
        return show_error(e, 3)


def clear_cart(uid):
    try:
        carts.clearCart(current_user(uid))
        return load_cart(uid)
    except Exception as e:
        return show_error(e, 3)


# ============================================================
#  Müştəri: sifarişlər
# ============================================================
ORDER_HEAD = ["ID", "Tarix", "Status", "Məbləğ", "Məhsullar", "Ünvan"]


def load_my_orders(uid):
    user = current_user(uid)
    items = orders.getMyOrders(user)
    rows = []
    for o in items:
        address = getattr(o, "shippingAddress", "") or getattr(o, "address", "") or ""
        rows.append([o.id, str(o.orderDate)[:16], o.status,
                     money(order_total(o)), order_items_text(o), address])
    pairs = [(f"{str(o.orderDate)[:16]} · {o.status} · {money(order_total(o))}", o.id)
             for o in items if o.canCustomerCancel()]
    return rows, dropdown(pairs)


def refresh_my_orders(uid):
    try:
        return load_my_orders(uid)
    except Exception as e:
        return show_error(e, 2)


def checkout(uid, address):
    try:
        orders.checkout(current_user(uid), address)
        gr.Info("Sifariş verildi")
        cart_rows, cart_sum, cart_pick = load_cart(uid)
        ord_rows, ord_pick = load_my_orders(uid)
        prod_rows, prod_pick = load_products(uid, "", "")
        return (cart_rows, cart_sum, cart_pick, ord_rows, ord_pick,
                prod_rows, prod_pick, "")
    except Exception as e:
        return show_error(e, 8)


def cancel_order(uid, order_id):
    try:
        if not order_id:
            raise ValueError("Ləğv ediləcək sifarişi seçin")
        orders.cancel_order(current_user(uid), order_id)
        gr.Info("Sifariş ləğv edildi")
        ord_rows, ord_pick = load_my_orders(uid)
        prod_rows, prod_pick = load_products(uid, "", "")
        return ord_rows, ord_pick, prod_rows, prod_pick
    except Exception as e:
        return show_error(e, 4)


# ============================================================
#  Profil (müştəri və admin üçün ortaq)
# ============================================================
def load_profile(uid):
    user = current_user(uid)
    return users.get_profile(user), user.name, user.surname


def update_profile(uid, name, surname):
    try:
        fresh = users.update_profile(current_user(uid), name, surname)
        gr.Info("Profil yeniləndi")
        return users.get_profile(fresh), fresh.name, fresh.surname
    except Exception as e:
        return show_error(e, 3)


def change_password(uid, old, new, confirm):
    try:
        users.change_password(current_user(uid), old, new, confirm)
        gr.Info("Şifrə dəyişdirildi")
        return "", "", ""
    except Exception as e:
        return show_error(e, 3)


# ============================================================
#  Admin: kateqoriyalar
# ============================================================
CAT_HEAD = ["ID", "Ad", "Təsvir", "Aktiv"]


def active_category_choices():
    pairs = [(c.name, c.id) for c in categories.get_active_categories()]
    return gr.update(choices=pairs, value=None)


def load_categories(uid):
    admin = current_user(uid)
    items = categories.get_all_categories(admin)
    rows = [[c.id, c.name, c.description, "✅" if c.is_active else "❌"] for c in items]
    pairs = [(c.name + ("" if c.is_active else " (deaktiv)"), c.id) for c in items]
    return rows, dropdown(pairs), active_category_choices()


def add_category(uid, name, desc):
    try:
        categories.add_category(current_user(uid), name, desc)
        gr.Info("Kateqoriya əlavə edildi")
        return load_categories(uid)
    except Exception as e:
        return show_error(e, 3)


def update_category(uid, cat_id, name, desc):
    try:
        if not cat_id:
            raise ValueError("Kateqoriya seçin")
        categories.update_category(current_user(uid), cat_id, name, desc)
        gr.Info("Kateqoriya yeniləndi")
        return load_categories(uid)
    except Exception as e:
        return show_error(e, 3)


def deactivate_category(uid, cat_id):
    try:
        if not cat_id:
            raise ValueError("Kateqoriya seçin")
        categories.deactivate_category(current_user(uid), cat_id)
        gr.Info("Kateqoriya deaktiv edildi")
        return load_categories(uid)
    except Exception as e:
        return show_error(e, 3)


def activate_category(uid, cat_id):
    try:
        if not cat_id:
            raise ValueError("Kateqoriya seçin")
        categories.activate_category(current_user(uid), cat_id)
        gr.Info("Kateqoriya aktiv edildi")
        return load_categories(uid)
    except Exception as e:
        return show_error(e, 3)


# ============================================================
#  Admin: məhsullar
# ============================================================
APROD_HEAD = ["ID", "Ad", "Kateqoriya", "Qiymət", "Stok", "Aktiv"]


def load_admin_products(uid, low_only=False):
    admin = current_user(uid)
    cat_names = {c.id: c.name for c in categories.get_all_categories(admin)}
    if low_only:
        items = products.get_low_stock(admin)
    else:
        items = products.get_all_products(admin)
    rows = [[p.id, p.name, cat_names.get(p.categoryId, "-"), money(p.getPrice()),
             p.getStock(), "✅" if p.is_active else "❌"] for p in items]
    pairs = [(p.name + ("" if p.is_active else " (deaktiv)"), p.id) for p in items]
    return rows, dropdown(pairs)


def refresh_admin_products(uid, low_only):
    try:
        return load_admin_products(uid, low_only)
    except Exception as e:
        return show_error(e, 2)


def add_product(uid, name, desc, price, stock, cat_id):
    try:
        if not cat_id:
            raise ValueError("Kateqoriya seçin")
        if stock is not None:
            stock = int(stock)
        products.add_product(current_user(uid), name, desc, price, stock, cat_id)
        gr.Info("Məhsul əlavə edildi")
        return load_admin_products(uid)
    except Exception as e:
        return show_error(e, 2)


def update_product(uid, product_id, name, desc, price, stock, cat_id):
    try:
        if not product_id:
            raise ValueError("Məhsul seçin")
        data = {}
        if (name or "").strip():
            data["name"] = name
        if (desc or "").strip():
            data["description"] = desc
        if price is not None:
            data["price"] = price
        if stock is not None:
            data["stock"] = int(stock)
        if cat_id:
            data["categoryId"] = cat_id
        products.update_product(current_user(uid), product_id, data)
        gr.Info("Məhsul yeniləndi")
        return load_admin_products(uid)
    except Exception as e:
        return show_error(e, 2)


def deactivate_product(uid, product_id):
    try:
        if not product_id:
            raise ValueError("Məhsul seçin")
        products.deactivate_product(current_user(uid), product_id)
        gr.Info("Məhsul deaktiv edildi")
        return load_admin_products(uid)
    except Exception as e:
        return show_error(e, 2)


def activate_product(uid, product_id):
    try:
        if not product_id:
            raise ValueError("Məhsul seçin")
        products.activate_product(current_user(uid), product_id)
        gr.Info("Məhsul aktiv edildi")
        return load_admin_products(uid)
    except Exception as e:
        return show_error(e, 2)


# ============================================================
#  Admin: sifarişlər
# ============================================================
def load_admin_orders(uid, status):
    admin = current_user(uid)
    items = orders.get_all_orders(admin, status or None)
    names = {c.id: f"{c.name} {c.surname}" for c in users.get_all_customers(admin)}
    rows = []
    pairs = []
    for o in items:
        who = names.get(o.customerId, "?")
        rows.append([o.id, who, str(o.orderDate)[:16], o.status,
                     money(order_total(o)), order_items_text(o)])
        pairs.append((f"{who} · {o.status} · {money(order_total(o))}", o.id))
    return rows, dropdown(pairs)


def refresh_admin_orders(uid, status):
    try:
        return load_admin_orders(uid, status)
    except Exception as e:
        return show_error(e, 2)


def change_order_status(uid, order_id, new_status, filter_status):
    try:
        if not order_id or not new_status:
            raise ValueError("Sifariş və yeni statusu seçin")
        orders.update_status(current_user(uid), order_id, new_status)
        gr.Info("Status yeniləndi")
        return load_admin_orders(uid, filter_status)
    except Exception as e:
        return show_error(e, 2)


# ============================================================
#  Admin: müştərilər və yeni admin
# ============================================================
USER_HEAD = ["ID", "Ad", "Soyad", "Gmail", "Bloklu"]


def load_customers(uid, keyword=""):
    admin = current_user(uid)
    keyword = (keyword or "").strip()
    if keyword:
        items = users.search_customers(admin, keyword)
    else:
        items = users.get_all_customers(admin)
    rows = [[c.id, c.name, c.surname, c.gmail, "🚫" if c.is_blocked else "—"]
            for c in items]
    pairs = [(f"{c.name} {c.surname} ({c.gmail})" + (" 🚫" if c.is_blocked else ""), c.id)
             for c in items]
    return rows, dropdown(pairs)


def refresh_customers(uid, keyword):
    try:
        return load_customers(uid, keyword)
    except Exception as e:
        return show_error(e, 2)


def block_customer(uid, cust_id, keyword):
    try:
        if not cust_id:
            raise ValueError("Müştəri seçin")
        users.block_user(current_user(uid), cust_id)
        gr.Info("İstifadəçi bloklandı")
        return load_customers(uid, keyword)
    except Exception as e:
        return show_error(e, 2)


def unblock_customer(uid, cust_id, keyword):
    try:
        if not cust_id:
            raise ValueError("Müştəri seçin")
        users.unblock_user(current_user(uid), cust_id)
        gr.Info("Blok götürüldü")
        return load_customers(uid, keyword)
    except Exception as e:
        return show_error(e, 2)


def add_admin(uid, name, surname, gmail, password):
    try:
        users.add_admin(current_user(uid), name, surname, gmail, password)
        gr.Info("Yeni admin əlavə edildi")
        return "", "", "", ""
    except Exception as e:
        return show_error(e, 4)


# ============================================================
#  Giriş etdikdən sonra bütün məlumatları yüklə
# ============================================================
def load_customer_panel(uid):
    prod_rows, prod_pick = load_products(uid, "", "")
    cart_rows, cart_sum, cart_pick = load_cart(uid)
    ord_rows, ord_pick = load_my_orders(uid)
    prof, name, surname = load_profile(uid)
    return (prod_rows, prod_pick, category_filter(),
            cart_rows, cart_sum, cart_pick,
            ord_rows, ord_pick, prof, name, surname)          # 11


def load_admin_panel(uid):
    cat_rows, cat_pick, cat_active = load_categories(uid)
    prod_rows, prod_pick = load_admin_products(uid)
    ord_rows, ord_pick = load_admin_orders(uid, "")
    cust_rows, cust_pick = load_customers(uid)
    prof, name, surname = load_profile(uid)
    return (cat_rows, cat_pick, cat_active,
            prod_rows, prod_pick, ord_rows, ord_pick,
            cust_rows, cust_pick, prof, name, surname)        # 12


def after_login(uid):
    """Giriş uğurlu olandan sonra yalnız uyğun panelin məlumatını yükləyir."""
    skip_customer = tuple(gr.skip() for _ in range(11))
    skip_admin = tuple(gr.skip() for _ in range(12))
    if not uid:
        return skip_customer + skip_admin + (gr.skip(),)
    try:
        user = current_user(uid)
        if user.role == "admin":
            return skip_customer + load_admin_panel(uid) + (gr.update(visible=True),)
        return load_customer_panel(uid) + skip_admin + (gr.update(visible=True),)
    except Exception as e:
        gr.Warning(getattr(e, "message", None) or str(e))
        return skip_customer + skip_admin + (gr.skip(),)


def hide_logout_button():
    return gr.update(visible=False)


# ============================================================
#  İnterfeys
# ============================================================
def table(headers):
    return gr.Dataframe(headers=headers, interactive=False, wrap=True)


with gr.Blocks(title="E-Commerce") as demo:
    uid = gr.State(None)

    gr.Markdown("# 🛍️ E-Commerce")
    header = gr.Markdown()
    logout_btn = gr.Button("Çıxış", size="sm", visible=False)

    # ---------------- Giriş / Qeydiyyat ----------------
    with gr.Column(visible=True) as auth_col:
        with gr.Tabs():
            with gr.Tab("Giriş"):
                l_gmail = gr.Textbox(label="Gmail", placeholder="example@gmail.com")
                l_pass = gr.Textbox(label="Şifrə", type="password")
                l_btn = gr.Button("Daxil ol", variant="primary")
            with gr.Tab("Qeydiyyat"):
                r_name = gr.Textbox(label="Ad")
                r_surname = gr.Textbox(label="Soyad")
                r_gmail = gr.Textbox(label="Gmail", placeholder="example@gmail.com")
                r_pass = gr.Textbox(label="Şifrə", type="password")
                r_conf = gr.Textbox(label="Şifrəni təsdiqlə", type="password")
                r_btn = gr.Button("Qeydiyyatdan keç", variant="primary")
            with gr.Tab("İlkin admin"):
                gr.Markdown("Yalnız sistemdə heç bir admin yoxdursa işləyir.")
                s_name = gr.Textbox(label="Ad")
                s_surname = gr.Textbox(label="Soyad")
                s_gmail = gr.Textbox(label="Gmail")
                s_pass = gr.Textbox(label="Şifrə", type="password")
                s_btn = gr.Button("Admin yarat")

    # ---------------- Müştəri paneli ----------------
    with gr.Column(visible=False) as cust_col:
        with gr.Tabs():
            with gr.Tab("Məhsullar"):
                with gr.Row():
                    cp_kw = gr.Textbox(label="Axtarış", scale=3)
                    cp_cat = gr.Dropdown(label="Kateqoriya", choices=[("Hamısı", "")],
                                         value="", scale=2)
                    cp_btn = gr.Button("Axtar", scale=1)
                cp_table = table(PROD_HEAD)
                with gr.Row():
                    cp_pick = gr.Dropdown(label="Məhsul seç", choices=[], scale=3)
                    cp_qty = gr.Number(label="Say", value=1, precision=0, minimum=1, scale=1)
                    cp_add = gr.Button("Səbətə at", variant="primary", scale=1)

            with gr.Tab("Səbət"):
                cc_table = table(CART_HEAD)
                cc_sum = gr.Markdown()
                with gr.Row():
                    cc_pick = gr.Dropdown(label="Səbətdəki məhsul", choices=[], scale=3)
                    cc_qty = gr.Number(label="Yeni say (0 = sil)", value=1, precision=0,
                                       minimum=0, scale=1)
                with gr.Row():
                    cc_set = gr.Button("Sayı dəyiş")
                    cc_rm = gr.Button("Səbətdən çıxar")
                    cc_clear = gr.Button("Səbəti təmizlə")
                cc_addr = gr.Textbox(label="Çatdırılma ünvanı (min. 10 simvol)", lines=2)
                cc_checkout = gr.Button("Sifariş ver", variant="primary")

            with gr.Tab("Sifarişlərim"):
                co_table = table(ORDER_HEAD)
                with gr.Row():
                    co_pick = gr.Dropdown(label="Ləğv edilə bilən sifariş", choices=[], scale=3)
                    co_cancel = gr.Button("Sifarişi ləğv et", scale=1)
                co_refresh = gr.Button("Yenilə", size="sm")

            with gr.Tab("Profil"):
                cprof_md = gr.Markdown()
                cprof_name = gr.Textbox(label="Ad")
                cprof_surname = gr.Textbox(label="Soyad")
                cprof_save = gr.Button("Profili yenilə", variant="primary")
                gr.Markdown("#### Şifrəni dəyiş")
                cpw_old = gr.Textbox(label="Köhnə şifrə", type="password")
                cpw_new = gr.Textbox(label="Yeni şifrə", type="password")
                cpw_conf = gr.Textbox(label="Yeni şifrəni təsdiqlə", type="password")
                cpw_btn = gr.Button("Şifrəni dəyiş")

    # ---------------- Admin paneli ----------------
    with gr.Column(visible=False) as admin_col:
        with gr.Tabs():
            with gr.Tab("Kateqoriyalar"):
                ac_table = table(CAT_HEAD)
                with gr.Row():
                    ac_name = gr.Textbox(label="Ad")
                    ac_desc = gr.Textbox(label="Təsvir")
                ac_add = gr.Button("Yeni kateqoriya əlavə et", variant="primary")
                ac_pick = gr.Dropdown(label="Mövcud kateqoriya", choices=[])
                with gr.Row():
                    ac_upd = gr.Button("Seçilənin adını/təsvirini yenilə")
                    ac_off = gr.Button("Deaktiv et")
                    ac_on = gr.Button("Aktiv et")

            with gr.Tab("Məhsullar (admin)"):
                with gr.Row():
                    ap_low = gr.Checkbox(label="Yalnız az stoklular (≤5)")
                    ap_refresh = gr.Button("Yenilə", size="sm")
                ap_table = table(APROD_HEAD)
                gr.Markdown("#### Yeni məhsul əlavə et / seçilən məhsulu dəyiş")
                with gr.Row():
                    ap_name = gr.Textbox(label="Ad")
                    ap_price = gr.Number(label="Qiymət", value=None)
                    ap_stock = gr.Number(label="Stok", value=None, precision=0)
                with gr.Row():
                    ap_desc = gr.Textbox(label="Təsvir")
                    ap_cat = gr.Dropdown(label="Kateqoriya", choices=[])
                ap_add = gr.Button("Yeni məhsul əlavə et", variant="primary")
                ap_pick = gr.Dropdown(label="Mövcud məhsul", choices=[])
                gr.Markdown("Yeniləmək üçün yuxarıdakı sahələrdən yalnız lazım olanları doldurun.")
                with gr.Row():
                    ap_upd = gr.Button("Seçilən məhsulu yenilə")
                    ap_off = gr.Button("Deaktiv et")
                    ap_on = gr.Button("Aktiv et")

            with gr.Tab("Sifarişlər (admin)"):
                with gr.Row():
                    ao_filter = gr.Dropdown(
                        label="Status filtri",
                        choices=[("Hamısı", "")] + [(s, s) for s in STATUSES],
                        value="")
                    ao_refresh = gr.Button("Yenilə", size="sm")
                ao_table = table(["ID", "Müştəri", "Tarix", "Status", "Məbləğ", "Məhsullar"])
                with gr.Row():
                    ao_pick = gr.Dropdown(label="Sifariş", choices=[], scale=3)
                    ao_status = gr.Dropdown(label="Yeni status", choices=STATUSES, scale=2)
                    ao_btn = gr.Button("Statusu dəyiş", variant="primary", scale=1)

            with gr.Tab("Müştərilər"):
                with gr.Row():
                    au_kw = gr.Textbox(label="Axtarış (ad, soyad, gmail)", scale=3)
                    au_search = gr.Button("Axtar", scale=1)
                au_table = table(USER_HEAD)
                au_pick = gr.Dropdown(label="Müştəri", choices=[])
                with gr.Row():
                    au_block = gr.Button("Blokla")
                    au_unblock = gr.Button("Blokdan çıxar")

            with gr.Tab("Yeni admin"):
                na_name = gr.Textbox(label="Ad")
                na_surname = gr.Textbox(label="Soyad")
                na_gmail = gr.Textbox(label="Gmail")
                na_pass = gr.Textbox(label="Şifrə", type="password")
                na_btn = gr.Button("Admin əlavə et", variant="primary")

            with gr.Tab("Profil (admin)"):
                aprof_md = gr.Markdown()
                aprof_name = gr.Textbox(label="Ad")
                aprof_surname = gr.Textbox(label="Soyad")
                aprof_save = gr.Button("Profili yenilə", variant="primary")
                gr.Markdown("#### Şifrəni dəyiş")
                apw_old = gr.Textbox(label="Köhnə şifrə", type="password")
                apw_new = gr.Textbox(label="Yeni şifrə", type="password")
                apw_conf = gr.Textbox(label="Yeni şifrəni təsdiqlə", type="password")
                apw_btn = gr.Button("Şifrəni dəyiş")

    # ============================================================
    #  Düymələri funksiyalara bağlama
    # ============================================================
    # Giriş / çıxış
    panels = [uid, auth_col, cust_col, admin_col, header]
    customer_outputs = [cp_table, cp_pick, cp_cat, cc_table, cc_sum, cc_pick,
                        co_table, co_pick, cprof_md, cprof_name, cprof_surname]   # 11
    admin_outputs = [ac_table, ac_pick, ap_cat, ap_table, ap_pick,
                     ao_table, ao_pick, au_table, au_pick,
                     aprof_md, aprof_name, aprof_surname]                          # 12
    after_login_outputs = customer_outputs + admin_outputs + [logout_btn]

    l_btn.click(login, [l_gmail, l_pass], panels).then(
        after_login, [uid], after_login_outputs)
    l_pass.submit(login, [l_gmail, l_pass], panels).then(
        after_login, [uid], after_login_outputs)
    logout_btn.click(logout, None, panels).then(hide_logout_button, None, logout_btn)

    # Qeydiyyat və ilkin admin
    reg_fields = [r_name, r_surname, r_gmail, r_pass, r_conf]
    r_btn.click(register, reg_fields, reg_fields)
    r_conf.submit(register, reg_fields, reg_fields)
    s_btn.click(first_admin, [s_name, s_surname, s_gmail, s_pass], [s_pass])

    # Müştəri: məhsullar
    cp_btn.click(search_products, [uid, cp_kw, cp_cat], [cp_table, cp_pick])
    cp_kw.submit(search_products, [uid, cp_kw, cp_cat], [cp_table, cp_pick])
    cp_add.click(add_to_cart, [uid, cp_pick, cp_qty], [cc_table, cc_sum, cc_pick])

    # Müştəri: səbət
    cart_outputs = [cc_table, cc_sum, cc_pick]
    cc_set.click(set_quantity, [uid, cc_pick, cc_qty], cart_outputs)
    cc_rm.click(remove_from_cart, [uid, cc_pick], cart_outputs)
    cc_clear.click(clear_cart, [uid], cart_outputs)
    cc_checkout.click(
        checkout, [uid, cc_addr],
        [cc_table, cc_sum, cc_pick, co_table, co_pick, cp_table, cp_pick, cc_addr])

    # Müştəri: sifarişlər
    co_refresh.click(refresh_my_orders, [uid], [co_table, co_pick])
    co_cancel.click(cancel_order, [uid, co_pick], [co_table, co_pick, cp_table, cp_pick])

    # Müştəri: profil
    cprof_save.click(update_profile, [uid, cprof_name, cprof_surname],
                     [cprof_md, cprof_name, cprof_surname])
    cpw_btn.click(change_password, [uid, cpw_old, cpw_new, cpw_conf],
                  [cpw_old, cpw_new, cpw_conf])

    # Admin: kateqoriyalar
    cat_outputs = [ac_table, ac_pick, ap_cat]
    ac_add.click(add_category, [uid, ac_name, ac_desc], cat_outputs)
    ac_upd.click(update_category, [uid, ac_pick, ac_name, ac_desc], cat_outputs)
    ac_off.click(deactivate_category, [uid, ac_pick], cat_outputs)
    ac_on.click(activate_category, [uid, ac_pick], cat_outputs)

    # Admin: məhsullar
    aprod_outputs = [ap_table, ap_pick]
    ap_refresh.click(refresh_admin_products, [uid, ap_low], aprod_outputs)
    ap_low.change(refresh_admin_products, [uid, ap_low], aprod_outputs)
    ap_add.click(add_product,
                 [uid, ap_name, ap_desc, ap_price, ap_stock, ap_cat], aprod_outputs)
    ap_upd.click(update_product,
                 [uid, ap_pick, ap_name, ap_desc, ap_price, ap_stock, ap_cat], aprod_outputs)
    ap_off.click(deactivate_product, [uid, ap_pick], aprod_outputs)
    ap_on.click(activate_product, [uid, ap_pick], aprod_outputs)

    # Admin: sifarişlər
    aord_outputs = [ao_table, ao_pick]
    ao_refresh.click(refresh_admin_orders, [uid, ao_filter], aord_outputs)
    ao_filter.change(refresh_admin_orders, [uid, ao_filter], aord_outputs)
    ao_btn.click(change_order_status, [uid, ao_pick, ao_status, ao_filter], aord_outputs)

    # Admin: müştərilər
    acust_outputs = [au_table, au_pick]
    au_search.click(refresh_customers, [uid, au_kw], acust_outputs)
    au_kw.submit(refresh_customers, [uid, au_kw], acust_outputs)
    au_block.click(block_customer, [uid, au_pick, au_kw], acust_outputs)
    au_unblock.click(unblock_customer, [uid, au_pick, au_kw], acust_outputs)

    # Admin: yeni admin və profil
    new_admin_fields = [na_name, na_surname, na_gmail, na_pass]
    na_btn.click(add_admin, [uid] + new_admin_fields, new_admin_fields)
    aprof_save.click(update_profile, [uid, aprof_name, aprof_surname],
                     [aprof_md, aprof_name, aprof_surname])
    apw_btn.click(change_password, [uid, apw_old, apw_new, apw_conf],
                  [apw_old, apw_new, apw_conf])



    demo.launch(
        theme=gr.themes.Soft(primary_hue="indigo"),
        server_name="127.0.0.1",
        inbrowser=True,
    )