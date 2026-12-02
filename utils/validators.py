def getName(message):
    while True:
        try:
            value = input(message)
        except Exception as e:
            print("error", e)

        if len(value) == 0:
            print("data must not empty")
            continue

        if len(value) < 3:
            print("name simvols bigger than two")
            continue
        return value




            
def getSurname(message):
    while True:
        try:
            value = input(message)
        except Exception as e:
            print("error", e)

        if len(value) == 0:
            print("data must not empty")
            continue

        if len(value) < 3:
            print("surname simvols are bigger than two")
            continue
        return value 


def getPassword(message):
    while True:
        try:
            value = input(message)
        except Exception as e:
            print("error", e)

        if len(value) == 0:
            print("password must not empty")
            continue

        if len(value) < 8:
            print("password simvols are bigger than seven")

        return value


def getEmail(message):
    while True:
        try:
            value = input(message)
        except Exception as e:
            print("error", e)
            continue
        if len(value) == 0:
            print("email must not empty")
            continue
        if value.endswith("@gmail.com") and value.count("@gmail.com") == 1:
           return value
        else: 
            print("please correct gmail enter, for example: example@gmail.com")
         

def getRole(message):
    while True:
        try:
            value = input(message)
        except Exception as e:
            print("error", e)
            continue
        if len(value) == 0:
            print("role must not empty")
            continue
        if value == "admin" or value == "customer":
            return value
        else:
            print("role must be admin or customer")