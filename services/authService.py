from exceptions.customExceptions import (
    ValidationError, NameAndSurnameError, GmailError, PasswordError,
)
from models.admin import Admin
from models.customer import Customer
from utils.validators import hash_password, verify_password

# email tapılmayanda da scrypt işlətmək üçün (cavab müddəti eyni qalsın)
_DUMMY_HASH = hash_password("dummy-password")


class AuthService:
    def __init__(self, user_repo):
        self.user_repo = user_repo

    @staticmethod
    def normalize_gmail(gmail):
        return gmail.strip().lower()

    def find_by_gmail(self, gmail):
        gmail = self.normalize_gmail(gmail)
        for data in self.user_repo.get_all():
            if data.get("gmail", "").lower() == gmail:
                return data
        return None

    def to_user(self, data):
        if data.get("role") == "admin":
            return Admin.from_dict(data)
        return Customer.from_dict(data)

    def _validate(self, name, surname, gmail, password):
        NameAndSurnameError.check(name, surname)
        GmailError.check(gmail)
        PasswordError.check(password)

    def register(self, name, surname, gmail, password):
        gmail = self.normalize_gmail(gmail)
        self._validate(name, surname, gmail, password)
        if self.find_by_gmail(gmail):
            raise ValidationError("Bu email artiq qeydiyyatdan keçib")
        # rol həmişə customer
        customer = Customer(name.strip(), surname.strip(), gmail,
                            hash_password(password))
        self.user_repo.add(customer.to_dict())
        return customer

    def login(self, gmail, password):
        data = self.find_by_gmail(gmail)
        if data is None:
            verify_password(password, _DUMMY_HASH)   # vaxt fərqini gizlədir
            raise ValidationError("Email və ya parol səhvdir")
        user = self.to_user(data)
        if not user.check_password(password):
            raise ValidationError("Email və ya parol səhvdir")
        if user.is_blocked:
            raise ValidationError("Hesabiniz bloklanib")
        return user

    def has_admin(self):
        return any(d.get("role") == "admin" for d in self.user_repo.get_all())

    def create_admin(self, name, surname, gmail, password):
        """Yalniz admin yoxdursa ilkin admini yaradir."""
        if self.has_admin():
            raise ValidationError("Admin artiq mövcuddur")
        gmail = self.normalize_gmail(gmail)
        self._validate(name, surname, gmail, password)
        admin = Admin(name.strip(), surname.strip(), gmail,
                      hash_password(password))
        self.user_repo.add(admin.to_dict())
        return admin