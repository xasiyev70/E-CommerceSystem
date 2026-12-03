class CustomException(Exception):
    def __init__(self, message):
        self.message = message
        super().__init__(self.message)

    @staticmethod
    def nameAndSurnameExceptions(value):
        if len(value) < 3:
            raise CustomException("Name and surname simvols bigger than two characters")
    @staticmethod
    def passwordExceptions(value):
        if len(value) < 8:
            raise CustomException("Password simvols are bigger than seven characters")

    @staticmethod
    def emailExceptions(value):
        if not value.endswith("@gmail.com") or value.count("@gmail.com") != 1:
            raise CustomException("Email must be a valid Gmail address")

    @staticmethod
    def roleExceptions(value):
        if value != "admin" and value != "customer":
            raise CustomException("Role must be either 'admin' or 'customer'")