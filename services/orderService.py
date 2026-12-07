from exceptions.customExceptions import ValidationError
from models.order import Order
from models.orderitem import OrderItem
from models.product import Product


class OrderService:
    def __init__(self, order_repo, product_repo, cart_service):
        self.order_repo = order_repo
        self.product_repo = product_repo
        self.cart_service = cart_service

    # ---------- daxili köməkçilər ----------
    @staticmethod
    def _require_admin(user):
        if user is None or getattr(user, "role", None) != "admin":
            raise ValidationError("Bu əməliyyat yalnız admin üçündür")

    def _load_order(self, order_id):
        data = self.order_repo.get_by_id(order_id)
        if data is None:
            raise ValidationError("Sifariş tapılmadı")
        return Order.from_dict(data)

    def _write_products(self, products):
        """Məhsulları yazır; xəta olsa əvvəlki vəziyyətə qaytarır."""
        originals = {p.id: self.product_repo.get_by_id(p.id) for p in products}
        try:
            for p in products:
                p.markUpdated()
                self.product_repo.update(p.id, p.to_dict())
        except Exception:
            self._rollback_products(originals)
            raise
        return originals

    def _rollback_products(self, originals):
        for product_id, data in originals.items():
            if data is not None:
                self.product_repo.update(product_id, data)

    def _restore_stock(self, order):
        """Ləğv edilmiş sifarişin stokunu geri qaytarır. Əvvəlki halı qaytarır."""
        products = []
        for item in order.items:
            data = self.product_repo.get_by_id(item.productId)
            if data is None:            # məhsul sonradan silinibsə, keçirik
                continue
            product = Product.from_dict(data)
            product.increaseStock(item.quantity)
            products.append(product)
        return self._write_products(products)

    def _change_status(self, order, new_status):
        order.changeStatus(new_status)               # keçidi yoxlayır
        originals = {}
        if new_status == "Cancelled":
            originals = self._restore_stock(order)
        try:
            self.order_repo.update(order.id, order.to_dict())
        except Exception:
            self._rollback_products(originals)
            raise
        return order

    # ---------- müştəri ----------
    def checkout(self, customer, shipping_address):
        address = (shipping_address or "").strip()
        if len(address) < 10:
            raise ValidationError("Çatdırılma ünvanı minimum 10 simvol olmalıdır")

        # səbət məhsulların cari qiyməti və stoku ilə sinxronlaşdırılır
        cart, warnings = self.cart_service.viewCart(customer)
        if not cart.items:
            raise ValidationError("Səbət boşdur")
        if warnings:
            raise ValidationError(
                "Səbətdə dəyişikliklər oldu: " + "; ".join(warnings)
                + ". Səbəti yoxlayıb yenidən cəhd edin")

        # əvvəlcə hamısı yoxlanır və yaddaşda hesablanır, sonra yazılır
        products = []
        order_items = []
        for cart_item in cart.items:
            data = self.product_repo.get_by_id(cart_item.productId)
            if data is None:
                raise ValidationError(f"'{cart_item.productName}' tapılmadı")
            product = Product.from_dict(data)
            if not product.is_active:
                raise ValidationError(f"'{product.name}' satışda deyil")
            if cart_item.quantity > product.getStock():
                raise ValidationError(f"'{product.name}' üçün stok kifayət etmir")
            product.reduceStock(cart_item.quantity)
            products.append(product)
            order_items.append(OrderItem(product.id, product.name,
                                         product.getPrice(), cart_item.quantity))

        order = Order(customer.id, order_items, address)
        originals = self._write_products(products)
        try:
            self.order_repo.add(order.to_dict())
        except Exception:
            self._rollback_products(originals)
            raise

        self.cart_service.clearCart(customer)
        return order

    def getMyOrders(self, customer):
        orders = [Order.from_dict(d) for d in self.order_repo.get_all()
                  if d.get("customerId") == customer.id]
        return sorted(orders, key=lambda o: o.orderDate, reverse=True)

    def get_order(self, user, order_id):
        order = self._load_order(order_id)
        is_admin = getattr(user, "role", None) == "admin"
        if not is_admin and order.customerId != user.id:
            raise ValidationError("Sifariş tapılmadı")   # başqasının sifarişi gizlədilir
        return order

    def cancel_order(self, customer, order_id):
        order = self._load_order(order_id)
        if order.customerId != customer.id:
            raise ValidationError("Sifariş tapılmadı")
        if not order.canCustomerCancel():
            raise ValidationError(
                f"'{order.status}' statusunda olan sifarişi ləğv etmək olmaz")
        return self._change_status(order, "Cancelled")

    # ---------- admin ----------
    def get_all_orders(self, admin, status=None):
        self._require_admin(admin)
        orders = [Order.from_dict(d) for d in self.order_repo.get_all()]
        if status is not None:
            if status not in Order.STATUSES:
                raise ValidationError("Belə status yoxdur")
            orders = [o for o in orders if o.status == status]
        return sorted(orders, key=lambda o: o.orderDate, reverse=True)

    def update_status(self, admin, order_id, new_status):
        self._require_admin(admin)
        order = self._load_order(order_id)
        return self._change_status(order, new_status)