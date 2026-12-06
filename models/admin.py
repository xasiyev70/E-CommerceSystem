from models.user import User


class Admin(User):
    def __init__(self, id, name, surname, email, password, role="admin", createdAt=None):
        super().__init__(id, name, surname, email, password, role, createdAt)

    def addProduct(self, products, product):
        products.append(product)
        return product

    def updateProduct(self, products, product_id, name=None, description=None, price=None, quantity=None, category=None):
        for product in products:
            if getattr(product, "id", None) == product_id:
                if name is not None:
                    product.name = name
                if description is not None:
                    product.description = description
                if price is not None:
                    product.price = price
                if quantity is not None:
                    product.quantity = quantity
                if category is not None:
                    product.category = category
                return product
        return None

    def deleteProduct(self, products, product_id):
        for i, product in enumerate(products):
            if getattr(product, "id", None) == product_id:
                return products.pop(i)
        return None

    def manageOrders(self, orders, order_id, status):
        for order in orders:
            if getattr(order, "id", None) == order_id:
                order.status = status
                return order
        return None

    def manageUsers(self, users, user_id, is_active):
        for user in users:
            if getattr(user, "id", None) == user_id:
                user.isActive = is_active
                return user
        return None
        self.action = action