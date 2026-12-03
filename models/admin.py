from user import User

class Admin(User):
    def __init__(self, id, name, surname, email, password, role, createdAt):
        super().__init__(id, name, surname, email, password, role, createdAt)


    def addProduct(self, name, description, price, quantity, category):
        


    def updateProduct(self):
        pass


    def deleteProduct(self):
        pass



    def manageOrders(self):
        pass


    def manageUsers(self):
        pass