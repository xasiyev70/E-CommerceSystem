from exceptions.customExceptions import ValidationError


class CartItem:
    def __init__(self, productId, productName, price, quantity):
        self.productId = productId
        self.productName = productName
        self.price = price
        self.quantity = quantity

    def getSum(self):
        return self.price * self.quantity

    def to_dict(self):
        return {
            "productId": self.productId,
            "productName": self.productName,
            "price": self.price,
            "quantity": self.quantity,
        }


class Cart:
    def __init__(self, customerId, items=None):
        self.customerId = customerId
        self.items = items or []

    def findItem(self, productId):
        for item in self.items:
            if item.productId == productId:
                return item
        return None

    def addItem(self, productId, productName, price, quantity, stock):
        if quantity <= 0:
            raise ValidationError("Say 0-dan böyük olmalidir")
        item = self.findItem(productId)
        total = quantity + (item.quantity if item else 0)
        if total > stock:
            raise ValidationError("Stokda kifayət qədər məhsul yoxdur")
        if item:
            item.quantity = total
        else:
            self.items.append(CartItem(productId, productName, price, quantity))

    def updateQuantity(self, productId, quantity, stock):
        if quantity == 0:
            self.removeItem(productId)
            return
        if quantity < 0 or quantity > stock:
            raise ValidationError("Say düzgün deyil")
        item = self.findItem(productId)
        if item is None:
            raise ValidationError("Məhsul səbətdə yoxdur")
        item.quantity = quantity

    def removeItem(self, productId):
        item = self.findItem(productId)
        if item is None:
            raise ValidationError("Məhsul səbətdə yoxdur")
        self.items.remove(item)

    def clear(self):
        self.items.clear()

    def getTotal(self):
        return sum(item.getSum() for item in self.items)

    def to_dict(self):
        return {
            "customerId": self.customerId,
            "items": [item.to_dict() for item in self.items],
        }

    @classmethod
    def fromDict(cls, data):
        items = [CartItem(**item) for item in data["items"]]
        return cls(data["customerId"], items)