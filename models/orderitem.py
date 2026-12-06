class OrderItem:
    def __init__(self, productId, productName, unitPrice, quantity):
        self.productId = productId
        self.productName = productName      
        self.unitPrice = unitPrice 
        self.quantity = quantity

    def getSubtotal(self):
        return self.unitPrice * self.quantity

    def to_dict(self):
        return {
            "productId": self.productId,
            "productName": self.productName,
            "unitPrice": self.unitPrice,
            "quantity": self.quantity,
            "subtotal": self.getSubtotal(),
        }

    @classmethod
    def from_dict(cls, data):
        return cls(data["productId"], data["productName"],
                   data["unitPrice"], data["quantity"])