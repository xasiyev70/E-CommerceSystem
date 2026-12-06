import hashlib
import hmac
import secrets
from exceptions.customExceptions import *
def getNameAndSurname():
    while True:
        try:
            name = input("Ad: ")
            surname = input("Soyad: ")
            NameAndSurnameError.check(name, surname)
            return name.strip(), surname.strip()
        except NameAndSurnameError as e:
            print(e)

def getPassword():
    while True:
        try:
            password = input("Password:").strip()
            PasswordError.check(password)
            return password
        except PasswordError as e:
            print(e)

def getGmail():
    while True:
        try:
            gmail = input("gmail:")
            GmailError.check(gmail)
            return gmail.strip()
        except GmailError as e:
            print(e)

def getConfirmPassword(password):
    while True:
        try:
            confirmPassword = input("confirmPassword:").strip()
            PasswordMismatchError.check(password,confirmPassword)
            return confirmPassword
        except PasswordMismatchError as e:
            print(e)

def getPrice(): 
      while True:
        try:
            value = float(input("qiymet daxil edin:"))
        except ValueError as e:
            print(e,"zehmet olmasa kesr eded tipinde qiymet daxil edin")
            continue
        if value <= 0:
            print("qiymet menfi ve 0 ola bilmez")
            continue
        return value

def getInt(): 
      while True:
        try:
            value = int(input("data daxil edin:"))
        except ValueError as e :
            print(e,"zehmet olmasa tam eded tipinde qiymet daxil edin")
            continue
        if value < 1:
            print("data menfi ve sifir ola bilmez")
            continue
        return value


def getStock(): 
      while True:
        try:
            value = int(input("data daxil edin:"))
        except ValueError as e:
            print(e,"zehmet olmasa tam eded tipinde qiymet daxil edin")
            continue
        if value < 0:
            print("data menfi  ola bilmez")
            continue
        return value

def getRole():
    while True:
      try:
        role = input("role daxil edin:")
        RoleError.check(role)
      except Exception as e:
        print(e)
        continue 
      return role.strip().lower()

def getText():
    while True:
        value = input("data daxil edin:")
        if len(value.strip()) == 0:
            print("data bos ola bilmez")
            continue
        return value.strip()

def hash_password(password):
    salt = secrets.token_bytes(16)      
    key = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return salt.hex() + ":" + key.hex()

def verify_password(password, password_hash):
    salt_hex, key_hex = password_hash.split(":")
    key = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex),
                         n=2**14, r=8, p=1)
    return hmac.compare_digest(key.hex(), key_hex)