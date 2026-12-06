from user import User


class Customer(User):
    def __init__(self, id, name, surname, email, password, role, createdAt):
        super().__init__(id, name, surname, email, password, role, createdAt)



    def viewProducts(self, product):
        self.product = product
        return self.product



    def searchProducts(self, query):
        self.query = query
        return self.query



    def addToCart(self, productId, quantity):
        self.productId = productId
        self.quantity = quantity
        



    def removeFromCart(self, productId):
        self.productId = productId
        if productId in self.cart:
            del self.cart[productId]


    def checkout(self, cart, paymentMethod):
        self.cart = cart
        self.paymentMethod = paymentMethod
  

    def viewOrders(self, order):
        self.order = order
        if not self.order:
            raise ValueError("Sifarişlər mövcud deyil.")
        for order in self.order:
            print(f"Sifariş ID: {order.id}, Tarix: {order.createdAt}, Status: {order.status}")
        return self.order
    