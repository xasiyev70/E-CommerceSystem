from models.user import User


class Admin(User):
    def __init__(self, name, surname, gmail, password, role="admin",
                 id=None, create_At=None, is_blocked=False):
        super().__init__(name, surname, gmail, password, role,
                         id, create_At, is_blocked)

    def get_dashboard(self):
        return f"Xoş gəldin, {self.getFullNAme()}"

    def add_product(self, product_service, name, description, price,
                    stock, category_id):
        return product_service.add_product(self, name, description, price,
                                           stock, category_id)

    def update_product(self, product_service, product_id, data):
        return product_service.update_product(self, product_id, data)

    def delete_product(self, product_service, product_id):
        return product_service.delete_product(self, product_id)

    def manage_orders(self, order_service):
        return order_service.get_all_orders(self)

    def manage_users(self, user_service):
        return user_service.get_all_customers(self)