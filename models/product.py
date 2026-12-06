

class Product:
    def __init__(self, id, name, description, price, stock, categoryID, createdAt, updatedAt, isActive ):
        self.id = id
        self.name = name
        self.description = description
        self.price = price
        self.stock = stock
        self.categoryID = categoryID
        self.createdAt = createdAt
        self.updatedAt = updatedAt
        self.isActive = isActive

    def addProduct(self, name, description, price, stock, categoryID):
        self.name = name
        self.description = description
        self.price = price
        self.stock = stock
        self.categoryID = categoryID
        if self.stock < 0:
            raise ValueError("Məhsulun sayi mənfi ola bilməz.")
        

    def updateProduct(self, name, description, price, stock, categoryID):
        self.name = name
        self.description = description
        self.price = price
        self.stock = stock
        self.categoryID = categoryID

    def deleteProduct(self, id):
        self.id = id
        for product in products:
            if product.id == id:
                products.remove(product)
                return True
        self.isActive = False