from exceptions.customExceptions import ValidationError
from models.carts import Cart
from models.product import Product


class CartService:
    def __init__(self, cart_repo, product_repo):
        self.cart_repo = cart_repo
        self.product_repo = product_repo

    # ---------- daxili köməkçilər ----------
    def _load_cart(self, customer):
        for data in self.cart_repo.get_all():
            if data.get("customerId") == customer.id:
                return Cart.fromDict(data)
        return Cart(customer.id)

    def _save_cart(self, cart):
        # carts.json-da "id" yoxdur, "customerId" var; ona görə
        # JsonRepository.update/get_by_id burada işləmir, siyahı birbaşa yazılır
        carts = [c for c in self.cart_repo.get_all()
                 if c.get("customerId") != cart.customerId]
        if cart.items:                       # boş səbət saxlanmır
            carts.append(cart.to_dict())
        self.cart_repo.write(carts)

    def _get_product(self, product_id):
        data = self.product_repo.get_by_id(product_id)
        if data is None:
            raise ValidationError("Məhsul tapılmadı")
        product = Product.from_dict(data)
        if not product.is_active:
            raise ValidationError("Bu məhsul satışda deyil")
        return product

    @staticmethod
    def _check_quantity(quantity):
        if not isinstance(quantity, int) or isinstance(quantity, bool):
            raise ValidationError("Say tam ədəd olmalıdır")

    # ---------- əsas əməliyyatlar ----------
    def addToCart(self, customer, product_id, quantity):
        self._check_quantity(quantity)
        product = self._get_product(product_id)
        cart = self._load_cart(customer)
        cart.addItem(product.id, product.name, product.getPrice(),
                     quantity, product.getStock())
        self._save_cart(cart)
        customer.cart = cart
        return cart

    def updateQuantity(self, customer, product_id, quantity):
        self._check_quantity(quantity)
        cart = self._load_cart(customer)
        if quantity == 0:
            cart.removeItem(product_id)
        else:
            product = self._get_product(product_id)
            cart.updateQuantity(product_id, quantity, product.getStock())
        self._save_cart(cart)
        customer.cart = cart
        return cart

    def removeFromCart(self, customer, product_id):
        cart = self._load_cart(customer)
        cart.removeItem(product_id)
        self._save_cart(cart)
        customer.cart = cart
        return cart

    def clearCart(self, customer):
        cart = self._load_cart(customer)
        cart.clear()
        self._save_cart(cart)
        customer.cart = cart
        return cart

    def viewCart(self, customer):
        """Səbəti məhsulların cari vəziyyəti ilə sinxronlaşdırır.
        (cart, xəbərdarlıqlar) qaytarır."""
        cart = self._load_cart(customer)
        warnings = []
        for item in list(cart.items):
            data = self.product_repo.get_by_id(item.productId)
            if data is None or not data.get("is_active", True):
                cart.items.remove(item)
                warnings.append(f"'{item.productName}' artıq satışda deyil, səbətdən çıxarıldı")
                continue
            product = Product.from_dict(data)
            if product.getStock() == 0:
                cart.items.remove(item)
                warnings.append(f"'{item.productName}' stokda qurtarıb, səbətdən çıxarıldı")
                continue
            if item.quantity > product.getStock():
                item.quantity = product.getStock()
                warnings.append(f"'{item.productName}' sayı stoka uyğun azaldıldı: {item.quantity}")
            if item.price != product.getPrice():
                warnings.append(
                    f"'{item.productName}' qiyməti dəyişib: {item.price} → {product.getPrice()}")
                item.price = product.getPrice()
        if warnings:
            self._save_cart(cart)
        customer.cart = cart
        return cart, warnings