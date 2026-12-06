from exceptions.customExceptions import ValidationError
from utils.helpers import unikalID, createAt


class Product:
    def __init__(self, name, description, price, stock, categoryId,
                 id=None, create_At=None, updatedAt=None, is_active=True):
        self.id = id or unikalID()
        self.name = name
        self.description = description
        self.categoryId = categoryId
        self.setPrice(price)
        self.setStock(stock)
        self.create_At = create_At or createAt()
        self.updatedAt = updatedAt or self.create_At
        self.is_active = is_active

    def getPrice(self):
        return self.__price

    def setPrice(self, price):
        if price <= 0:
            raise ValidationError("Qiymət 0-dan böyük olmalidir")
        self.__price = price

    def getStock(self):
        return self.__stock

    def setStock(self, stock):
        if stock < 0:
            raise ValidationError("Stok mənfi ola bilməz")
        self.__stock = stock

    def reduceStock(self, quantity):
        if quantity <= 0:
            raise ValidationError("Say 0-dan böyük olmalidir")
        self.setStock(self.__stock - quantity)

    def increaseStock(self, quantity):
        if quantity <= 0:
            raise ValidationError("Say 0-dan böyük olmalidir")
        self.setStock(self.__stock + quantity)

    def markUpdated(self):
        self.updatedAt = createAt()

    def deactivate(self):
        self.is_active = False
        self.markUpdated()

    def getStockStatus(self):
        if self.__stock == 0:
            return "Out of Stock"
        return str(self.__stock)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "price": self.__price,
            "stock": self.__stock,
            "categoryId": self.categoryId,
            "create_At": self.create_At,
            "updatedAt": self.updatedAt,
            "is_active": self.is_active,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(**data)