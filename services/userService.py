from exceptions.customExceptions import (ValidationError, NameAndSurnameError,
                                         PasswordMismatchError)
from models.admin import Admin
from utils.validators import hash_password
from models.customer import Customer
from models.order import Order
 
 
class UserService:
    
 
    def __init__(self, user_repo, order_repo=None, auth_service=None):
        self.user_repo = user_repo
        self.order_repo = order_repo
        self.auth_service = auth_service
 
    
    def _customers(self):
        return [Customer.from_dict(d) for d in self.user_repo.get_all()
                if d.get("role") == "customer"]
 
    def _save(self, user):
        self.user_repo.update(user.id, user.to_dict())
 
    
    def get_all_customers(self, admin=None):
        """Admin.manage_users() bu adla çağirir."""
        return self._customers()
 
    def getCustomerById(self, customerId):
        for c in self._customers():
            if c.id == customerId:
                return c
        raise ValidationError("Customer tapilmadi")
 
    def getCustomerByGmail(self, gmail):
        gmail = (gmail or "").strip().lower()
        for c in self._customers():
            if c.gmail.lower() == gmail:
                return c
        raise ValidationError("Customer tapilmadi")
 
    def getCustomerOrders(self, customerId):
        self.getCustomerById(customerId)
        return [Order.from_dict(d) for d in self.order_repo.get_all()
                if d["customerId"] == customerId]
 
    def blockCustomer(self, customerId):
        customer = self.getCustomerById(customerId)    
        if customer.is_blocked:
            raise ValidationError("Customer artiq bloklanb")
        customer.is_blocked = True
        self._save(customer)                           
        return customer
 
    def unblockCustomer(self, customerId):
        customer = self.getCustomerById(customerId)
        if not customer.is_blocked:
            raise ValidationError("Customer bloklanmayib")
        customer.is_blocked = False
        self._save(customer)
        return customer
 
    
    def updateName(self, customer, name):
        NameAndSurnameError.check(name, customer.surname)
        customer.name = name.strip()
        self._save(customer)
 
    def updateSurname(self, customer, surname):
        NameAndSurnameError.check(customer.name, surname)
        customer.surname = surname.strip()
        self._save(customer)
 
    def changePassword(self, customer, oldPassword, newPassword):
        customer.change_password(oldPassword, newPassword)  
        self._save(customer)

    # ---- main.py (UI) üçün admin/müştəri ilə çağirilan adlar ----
    def search_customers(self, admin, keyword):
        keyword = (keyword or "").strip().lower()
        if not keyword:
            raise ValidationError("Axtariş sözü boş ola bilməz")
        return [c for c in self._customers()
                if keyword in c.name.lower() or keyword in c.surname.lower()
                or keyword in c.gmail.lower()]

    def block_user(self, admin, customerId):
        return self.blockCustomer(customerId)

    def unblock_user(self, admin, customerId):
        return self.unblockCustomer(customerId)

    def get_profile(self, user):
        return user.get_profile()

    def update_profile(self, user, name, surname):
        NameAndSurnameError.check(name, surname)
        user.name, user.surname = name.strip(), surname.strip()
        self._save(user)
        return user

    def change_password(self, user, oldPassword, newPassword, confirmPassword=None):
        if confirmPassword is not None:
            PasswordMismatchError.check(newPassword, confirmPassword)
        user.change_password(oldPassword, newPassword)
        self._save(user)

    def add_admin(self, admin, name, surname, gmail, password):
        """Mövcud admin yeni admin əlavə edir (auth.create_admin yalniz ilk admin üçündür)."""
        if getattr(admin, "role", None) != "admin":
            raise ValidationError("Yalniz admin yeni admin əlavə edə bilər")
        if self.auth_service is None:
            raise ValidationError("AuthService qoşulmayib")
        a = self.auth_service
        gmail = a.normalize_gmail(gmail)
        a._validate(name, surname, gmail, password)
        if a.find_by_gmail(gmail):
            raise ValidationError("Bu email artiq qeydiyyatdan keçib")
        new = Admin(name.strip(), surname.strip(), gmail, hash_password(password))
        self.user_repo.add(new.to_dict())
        return new