from exceptions.customExceptions import ValidationError
from models.orderitem import OrderItem
from utils.helpers import unikalID, createAt


class Order:
    STATUSES = ["Pending", "Confirmed", "Processing",
                "Shipped", "Delivered", "Cancelled"]

    TRANSITIONS = {
        "Pending": ["Confirmed", "Cancelled"],
        "Confirmed": ["Processing", "Cancelled"],
        "Processing": ["Shipped", "Cancelled"],
        "Shipped": ["Delivered"],
        "Delivered": [],
        "Cancelled": [],
    }

    def __init__(self, customerId, items, shippingAddress,
                 id=None, orderDate=None, status="Pending"):
        self.id = id or unikalID()
        self.customerId = customerId
        self.items = items                  # OrderItem obyektləri
        self.shippingAddress = shippingAddress
        self.orderDate = orderDate or createAt()
        self.status = status
 
    @property
    def totalPrice(self):
        return sum(item.getSubtotal() for item in self.items)

    def changeStatus(self, newStatus):
        if newStatus not in self.STATUSES:
            raise ValidationError("Belə status yoxdur")
        if newStatus not in self.TRANSITIONS[self.status]:
            raise ValidationError(
                f"{self.status} statusundan {newStatus} statusuna keçmək olmaz")
        self.status = newStatus

    def canCustomerCancel(self):
        return self.status in ("Pending", "Confirmed")

    def to_dict(self):
        return {
            "id": self.id,
            "customerId": self.customerId,
            "items": [item.to_dict() for item in self.items],
            "totalPrice": self.totalPrice,
            "shippingAddress": self.shippingAddress,
            "orderDate": self.orderDate,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data):
        items = [OrderItem.from_dict(i) for i in data["items"]]
        return cls(data["customerId"], items, data["shippingAddress"],
                   data["id"], data["orderDate"], data["status"])