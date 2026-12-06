class Category:
    def __init__(self, id, name, description,isActive = True):
        self.id = id
        self.name = name
        self.description = description
        self.isActive = isActive

    def addCategory(self, name, description):
        self.name = name
        self.description = description

  
        

    def updateCategory(self, name, description):
        self.name = name
        self.description = description

    def deleteCategory(self, categoryId):
        self.isActive = False   
        self.categoryId = categoryId
        

    def searchCategory(self, categoryId):
        self.categoryId = categoryId
        return self.categoryId

    def showAllCategories(self, categories):
        self.categories = categories
        return self.categories
    