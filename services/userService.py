from exceptions.customExceptions import (
    ValidationError, NameAndSurnameError, GmailError,
    PasswordError, PasswordMismatchError,
)
from models.admin import Admin
from models.customer import Customer
from utils.validators import hash_password


class UserService:
    def __init__(self, user_repo, auth_service):
        self.user_repo = user_repo
        self.auth_service = auth_service

    # ---------- daxili köməkçilər ----------
    @staticmethod
    def _require_admin(user):
        if user is None or getattr(user, "role", None) != "admin":
            raise ValidationError("Bu əməliyyat yalnız admin üçündür")

    @staticmethod
    def _to_user(data):
        if data.get("role") == "admin":
            return Admin.from_dict(data)
        return Customer.from_dict(data)

    def _load(self, user_id):
        data = self.user_repo.get_by_id(user_id)
        if data is None:
            raise ValidationError("İstifadəçi tapılmadı")
        return self._to_user(data)

    def _save(self, user):
        self.user_repo.update(user.id, user.to_dict())

    # ---------- admin: müştərilər ----------
    def get_all_customers(self, admin):
        self._require_admin(admin)
        return [Customer.from_dict(d) for d in self.user_repo.get_all()
                if d.get("role") == "customer"]

    def search_customers(self, admin, keyword):
        keyword = (keyword or "").strip().lower()
        if not keyword:
            raise ValidationError("Axtarış sözü boş ola bilməz")
        return [c for c in self.get_all_customers(admin)
                if keyword in c.name.lower()
                or keyword in c.surname.lower()
                or keyword in c.gmail.lower()]

    def get_customer(self, admin, user_id):
        self._require_admin(admin)
        user = self._load(user_id)
        if user.role != "customer":
            raise ValidationError("Müştəri tapılmadı")
        return user

    def block_user(self, admin, user_id):
        self._require_admin(admin)
        if user_id == admin.id:
            raise ValidationError("Özünüzü blok edə bilməzsiniz")
        user = self._load(user_id)
        if user.role == "admin":
            raise ValidationError("Admini blok etmək olmaz")
        if user.is_blocked:
            raise ValidationError("İstifadəçi artıq bloklanıb")
        user.is_blocked = True
        self._save(user)
        return user

    def unblock_user(self, admin, user_id):
        self._require_admin(admin)
        user = self._load(user_id)
        if not user.is_blocked:
            raise ValidationError("İstifadəçi bloklanmayıb")
        user.is_blocked = False
        self._save(user)
        return user

    def add_admin(self, admin, name, surname, gmail, password):
        self._require_admin(admin)
        gmail = self.auth_service.normalize_gmail(gmail)
        NameAndSurnameError.check(name, surname)
        GmailError.check(gmail)
        PasswordError.check(password)
        if self.auth_service.find_by_gmail(gmail):
            raise ValidationError("Bu email artıq qeydiyyatdan keçib")
        new_admin = Admin(name.strip(), surname.strip(), gmail,
                          hash_password(password))
        self.user_repo.add(new_admin.to_dict())
        return new_admin

    # ---------- istifadəçi: öz hesabı ----------
    def get_profile(self, user):
        """Təzə məlumatı fayldan oxuyub profil mətnini qaytarır."""
        return self._load(user.id).get_profile()

    def update_profile(self, user, name, surname):
        NameAndSurnameError.check(name, surname)
        fresh = self._load(user.id)
        fresh.name = name.strip()
        fresh.surname = surname.strip()
        self._save(fresh)
        return fresh        # çağıran tərəf current_user-i bununla əvəz etməlidir

    def change_password(self, user, old_password, new_password, confirm_password):
        PasswordMismatchError.check(new_password, confirm_password)
        fresh = self._load(user.id)
        if fresh.check_password(new_password):
            raise ValidationError("Yeni parol köhnə parolla eyni ola bilməz")
        fresh.change_password(old_password, new_password)   # köhnəni yoxlayır, yenini hash edir
        self._save(fresh)
        return fresh        # çağıran tərəf current_user-i bununla əvəz etməlidir