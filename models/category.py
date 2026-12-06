from utils.helpers import unikalID


class Category:
    def __init__(self, name, description, id=None, is_active=True):
        self.id = id or unikalID()
        self.name = name
        self.description = description
        self.is_active = is_active

    def updateCategory(self, name, description):
        self.name = name
        self.description = description

    def deactivate(self):
        self.is_active = False

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "is_active": self.is_active,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(**data)