from models.carts import Cart
from models.user import User


class Customer(User):
    def __init__(self, name, surname, gmail, password, role="customer",
                 id=None, create_At=None, is_blocked=False):
        super().__init__(name, surname, gmail, password, role,
                         id, create_At, is_blocked)
        self.cart = Cart(self.id)

    def get_dashboard(self):
        return f"CUSTOMER PANEL - {self.getFullNAme()}"

    def viewProducts(self, productService):
        return productService.getActiveProducts(self)

    def searchProducts(self, productService, keyword):
        return productService.searchProducts(self, keyword)

    def addToCart(self, cartService, productId, quantity):
        return cartService.addToCart(self, productId, quantity)

    def removeFromCart(self, cartService, productId):
        return cartService.removeFromCart(self, productId)

    def checkout(self, orderService, shippingAddress):
        return orderService.checkout(self, shippingAddress)

    def viewOrders(self, orderService):
        return orderService.getMyOrders(self)
    