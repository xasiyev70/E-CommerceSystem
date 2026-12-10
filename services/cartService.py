from exceptions.customExceptions import ValidationError
from models.carts import Cart
from models.product import Product


class CartService:
    """Customer səbəti ilə bağli bütün əməliyyatlar.

    cart_repo    -> carts.json  (hər customer üçün bir sənəd, açar: customerId)
    product_repo -> products.json
    """

    def __init__(self, cart_repo, product_repo):
        self.cart_repo = cart_repo
        self.product_repo = product_repo

    
    def _load(self, customer):
        """Customer-in səbətini JSON-dan oxuyur, yoxdursa boş səbət qaytarir."""
        for data in self.cart_repo.get_all():
            if data.get("customerId") == customer.id:
                cart = Cart.fromDict(data)
                break
        else:
            cart = Cart(customer.id)
        customer.cart = cart            
        return cart

    def _save(self, cart):

        carts = self.cart_repo.get_all()
        for i, data in enumerate(carts):
            if data.get("customerId") == cart.customerId:
                carts[i] = cart.to_dict()
                break
        else:
            carts.append(cart.to_dict())
        self.cart_repo.write(carts)

    def _get_product(self, productId):
        """Məhsulu tapir; mövcud və aktiv olmalidir."""
        data = self.product_repo.get_by_id(productId)
        if data is None:
            raise ValidationError("Məhsul tapilmadi")
        product = Product.from_dict(data)
        if not product.is_active:
            raise ValidationError("Məhsul aktiv deyil")
        return product

    @staticmethod
    def _check_quantity(quantity):
        if isinstance(quantity, bool) or not isinstance(quantity, int):
            raise ValidationError("Say tam ədəd olmalidir")

    def addToCart(self, customer, productId, quantity):
        self._check_quantity(quantity)
        product = self._get_product(productId)
        if product.getStock() <= 0:
            raise ValidationError("Out of Stock")
        cart = self._load(customer)

        cart.addItem(product.id, product.name, product.getPrice(),
                     quantity, product.getStock())
        self._save(cart)
        return cart

    
    def getCart(self, customer):
        return self._load(customer)

    def viewCart(self, customer):
        cart = self._load(customer)
        line = "=" * 32
        if not cart.items:
            return f"{line}\n          SHOPPING CART\n{line}\n\nSəbət boşdur\n{line}"
        parts = [line, "          SHOPPING CART", line, ""]
        for item in cart.items:
            parts += [
                f"Product: {item.productName}",
                f"Price: {item.price} AZN",
                f"Quantity: {item.quantity}",
                f"Subtotal: {item.getSum()} AZN",
                "",
            ]
        parts += ["-" * 32, f"Total: {cart.getTotal()} AZN", line]
        return "\n".join(parts)

    
    def updateQuantity(self, customer, productId, quantity):
        self._check_quantity(quantity)
        cart = self._load(customer)
        if cart.findItem(productId) is None:
            raise ValidationError("Məhsul səbətdə yoxdur")
        if quantity == 0:               
            cart.removeItem(productId)
        else:
            product = self._get_product(productId)
            cart.updateQuantity(productId, quantity, product.getStock())
        self._save(cart)
        return cart

    
    def removeFromCart(self, customer, productId):
        cart = self._load(customer)
        cart.removeItem(productId)     
        self._save(cart)
        return cart


    def clearCart(self, customer):
        cart = self._load(customer)
        cart.clear()
        self._save(cart)
        return cart

    def getCartWarnings(self, customer):
        """Səbəti dəyişmədən problemləri (silinib/deaktiv/stok azalıb) qaytarir."""
        cart = self._load(customer)
        warnings = []
        for item in cart.items:
            data = self.product_repo.get_by_id(item.productId)
            if data is None or not data.get("is_active", True):
                warnings.append(f"'{item.productName}' artiq mövcud deyil")
            elif item.quantity > data["stock"]:
                warnings.append(f"'{item.productName}' üçün stok azalib (qalıb: {data['stock']})")
            elif item.price != data["price"]:
                warnings.append(f"'{item.productName}' qiyməti dəyişib ({item.price} → {data['price']} AZN)")
        return cart, warnings