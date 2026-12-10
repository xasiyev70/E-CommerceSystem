from exceptions.customExceptions import ValidationError
from models.order import Order
from models.orderitem import OrderItem
from models.product import Product


class OrderService:

    def __init__(self, order_repo, product_repo, cart_service, user_repo=None):
        self.order_repo = order_repo
        self.product_repo = product_repo
        self.cart_service = cart_service
        self.user_repo = user_repo

    def _get(self, orderId):
        data = self.order_repo.get_by_id(orderId)
        if data is None:
            raise ValidationError("Sifariş tapilmadi")
        return Order.from_dict(data)

    def _changeStock(self, product, quantity):
        """quantity > 0 azaldir, quantity < 0 geri artirir."""
        if quantity > 0:
            product.reduceStock(quantity)
        else:
            product.increaseStock(-quantity)
        product.markUpdated()
        self.product_repo.update(product.id, product.to_dict())

    def _restoreStock(self, order):
        for item in order.items:
            data = self.product_repo.get_by_id(item.productId)
            if data:                    # məhsul silinibsə keçilir
                self._changeStock(Product.from_dict(data), -item.quantity)

    
    def previewCheckout(self, customer, shippingAddress):
        """Səbəti yoxlayir (boş, aktiv, stok) və yazmadan Order qaytarir."""
        if len((shippingAddress or "").strip()) < 10:
            raise ValidationError("Çatdirilma ünvani minimum 10 simvol olmalidir")
        cart = self.cart_service.getCart(customer)
        if not cart.items:
            raise ValidationError("Səbət boşdur")
        items = []
        for ci in cart.items:
            data = self.product_repo.get_by_id(ci.productId)
            if data is None or not data["is_active"]:
                raise ValidationError(f"'{ci.productName}' məhsulu artiq mövcud deyil")
            if ci.quantity > data["stock"]:
                raise ValidationError(f"'{ci.productName}' üçün stok kifayət deyil")
            # snapshot: ad və qiymət sifariş anındakı məhsuldan götürülür
            items.append(OrderItem(data["id"], data["name"], data["price"], ci.quantity))
        return Order(customer.id, items, shippingAddress.strip())

    def checkout(self, customer, shippingAddress):
        order = self.previewCheckout(customer, shippingAddress)
        for item in order.items:    
            product = Product.from_dict(self.product_repo.get_by_id(item.productId))
            self._changeStock(product, item.quantity)
        self.order_repo.add(order.to_dict())
        self.cart_service.clearCart(customer)
        return order

    def getMyOrders(self, customer):
        return [o for o in self.getAllOrders() if o.customerId == customer.id]

    def getMyOrder(self, customer, orderId):
        order = self._get(orderId)
        if order.customerId != customer.id:     
            raise ValidationError("Sifariş tapilmadi")
        return order

    def filterMyOrdersByStatus(self, customer, status):
        return [o for o in self.getMyOrders(customer) if o.status == status]

    def cancelOrder(self, customer, orderId):
        order = self.getMyOrder(customer, orderId)
        if not order.canCustomerCancel():
            raise ValidationError(f"{order.status} statusunda olan sifariş ləğv edilə bilməz")
        return self.updateStatus(orderId, "Cancelled")

    def getAllOrders(self):
        return [Order.from_dict(d) for d in self.order_repo.get_all()]

    def get_all_orders(self, admin=None, status=None):
        """Admin.manage_orders() və UI bu adla çağirir."""
        return self.filterOrdersByStatus(status) if status else self.getAllOrders()

    def getOrderById(self, orderId):
        return self._get(orderId)

    def filterOrdersByStatus(self, status):
        return [o for o in self.getAllOrders() if o.status == status]

    def updateStatus(self, orderId, newStatus):
        order = self._get(orderId)
        order.changeStatus(newStatus)  
        if newStatus == "Cancelled":    
            self._restoreStock(order)
        self.order_repo.update(order.id, order.to_dict())
        return order

    def formatOrder(self, order):
        user = self.user_repo.get_by_id(order.customerId) if self.user_repo else None
        name = f"{user['name']} {user['surname']}" if user else order.customerId
        lines = [f"Order ID: {order.id}", f"Customer: {name}", f"Date: {order.orderDate}",
                 f"Status: {order.status}", f"Address: {order.shippingAddress}"]
        lines += [f"{i.productName}  {i.unitPrice} x {i.quantity} = {i.getSubtotal()} AZN"
                  for i in order.items]
        return "\n".join(lines + [f"Total: {order.totalPrice} AZN"])

    def cancel_order(self, customer, orderId):
        return self.cancelOrder(customer, orderId)

    def update_status(self, admin, orderId, newStatus):
        return self.updateStatus(orderId, newStatus)