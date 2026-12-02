from user import User


class Customer(User):
    def __init__(self, id, name, surname, email, password, role, createdAt):
        super().__init__(id, name, surname, email, password, role, createdAt)



    def viewProducts(self, pr):
        pass



    def searchProducts(self):
        pass



    def addToCart(self):
        pass



    def removeFromCart(self):
        pass


    def checkout(self):
        pass


    def viewOrders(self):
        pass