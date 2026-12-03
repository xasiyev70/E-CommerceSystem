from exceptions.customExceptions import CustomException


def getNameAndSurname(prompt="Ad və ya soyad daxil edin: "):
    while True:
        value = input(prompt)
        try:
            CustomException.nameAndSurnameExceptions(value)
            return value
        except CustomException as e:
            print(e.message)


def getPassword(prompt="Şifrə daxil edin: "):
    while True:
        value = input(prompt)
        try:
            CustomException.passwordExceptions(value)
            return value
        except CustomException as e:
            print(e.message)


def getEmail(prompt="Email daxil edin: "):
    while True:
        value = input(prompt)
        try:
            CustomException.emailExceptions(value)
            return value
        except CustomException as e:
            print(e.message)


def getRole(prompt="Rol daxil edin (admin/customer): "):
    while True:
        value = input(prompt)
        try:
            CustomException.roleExceptions(value)
            return value
        except CustomException as e:
            print(e.message)


name = getNameAndSurname("Ad daxil edin: ")
surname = getNameAndSurname("Soyad daxil edin: ")
password = getPassword()
email = getEmail()
role = getRole()

print(name, surname, password, email, role)