from utils.helpers import unikalID,createAt
from exceptions.customExceptions import PasswordError, ValidationError
from utils.validators import hash_password, verify_password
class User:
    def __init__(self,name,surname,gmail,password,role = "customer", id=None, create_At=None,is_blocked=False):
        self.name = name
        self.surname = surname
        self.gmail = gmail
        self.role = role
        self.__password = password
        self.id = id or unikalID()
        self.create_At = create_At or createAt() 
        self.is_blocked = is_blocked
    def getFullNAme(self):
        return f"NAME: {self.name} SURNAME: {self.surname}"
    
    def check_password(self, password):
        return verify_password(password, self.__password)

    def to_dict(self):
        return {
            "name": self.name,
            "surname": self.surname,
            "gmail": self.gmail,
            "password": self.__password,
            "role": self.role,
            "id": self.id,
            "create_At": self.create_At, 
            "is_blocked": self.is_blocked,
        }
    def change_password(self, old_password, new_password):
        if not verify_password(old_password, self.__password):
            raise ValidationError("Köhnə parol səhvdir")
        new_password = new_password.strip()
        PasswordError.check(new_password)
        self.__password = hash_password(new_password)

    def get_profile(self):
        return (f"ID: {self.id}\n"
                f"Ad Soyad: {self.getFullNAme()}\n"
                f"Email: {self.gmail}\n"
                f"Rol: {self.role}\n"
                f"Yaradilib: {self.create_At}")
    
    def get_dashboard(self):
        return f"Xoş gəldin, {self.getFullNAme()}"

    @classmethod
    def from_dict(cls, data):
        return cls(**data)