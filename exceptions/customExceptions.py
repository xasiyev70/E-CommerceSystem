class EcommerceError(Exception):
    """Layihənin bütün xətalarinin əsas class-i"""



class ValidationError(EcommerceError):
    def __init__(self, message):
        self.message = message
        super().__init__(f"{self.__class__.__name__}:{message}")


class NameAndSurnameError(ValidationError):
    @classmethod
    def check(cls, name, surname):
        if len(name.strip()) == 0 or len(surname.strip()) == 0:
            raise cls("Ad və soyad boş ola bilməz")
        if len(name.strip()) < 3 or len(surname.strip()) < 3:
            raise cls("Ad və soyad 3 simvoldan az ola bilməz")

class PasswordError(ValidationError):
    @classmethod
    def check(cls,password):
        if len(password.strip()) == 0:
            raise cls("Password bos ola bilmez")
        if len(password.strip()) < 8:
            raise cls("passwordda simvol sayi 7den yuxari olmalidir")
        count = sum(1 for i in password if i.isupper())
        if count < 1:
            raise cls("passworda minimum 1 boyuk herf olmalidir")
class GmailError(ValidationError):
    @classmethod
    def check(cls,gmail):
        if len(gmail.strip()) == 0:
            raise cls("Gmail bos ola bilmez")
        if len(gmail.strip()) < 15:
            raise cls("gmailin adi minimum 15 simvol olmalidir")
        if gmail.count("@gmail.com") != 1 or not gmail.endswith("@gmail.com"):
            raise cls("gmaili dogru yaradin,meselen: name@gmail.com")
        
class PasswordMismatchError(ValidationError):
    @classmethod
    def check(cls,password,confirmPassword):
        if len(password.strip()) == 0 or len(confirmPassword.strip()) == 0:
            raise cls("password ve confirmPassword bos ola bilmez")
        if password.strip() != confirmPassword.strip():
            raise cls("confirmPassword emeliyyati ugurlu olmadi")

class RoleError(ValidationError):
    @classmethod
    def check(cls,role):
        if len(role.strip()) == 0:
            raise cls("role bos ola bilmez")
        if role.strip().lower() != "customer" and role.strip().lower() != "admin":
            raise cls("roleu duzgun daxil edin")
        

class DatabaseError(EcommerceError):
    "Json la isleyerken bas veren xetalar"