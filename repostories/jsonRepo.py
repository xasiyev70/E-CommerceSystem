import json
import os

from exceptions.customExceptions import DatabaseError


class JsonRepository:
    def __init__(self, path):
        self.path = path

    def read(self):
        if not os.path.exists(self.path):
            self.write([])                    # fayl yoxdursa yaradılır
            return []
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                content = f.read().strip()
                return json.loads(content) if content else []
        except json.JSONDecodeError as e:
            raise DatabaseError(f"JSON formatı pozulub: {self.path}") from e
        except PermissionError as e:
            raise DatabaseError(f"Fayla icazə yoxdur: {self.path}") from e

    def write(self, data):
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except PermissionError as e:
            raise DatabaseError(f"Fayla yazmağa icazə yoxdur: {self.path}") from e

    def get_all(self):
        return self.read()

    def get_by_id(self, id):
        for item in self.read():
            if item["id"] == id:
                return item
        return None

    def add(self, data):
        items = self.read()
        items.append(data)
        self.write(items)

    def update(self, id, data):
        items = self.read()
        for i, item in enumerate(items):
            if item["id"] == id:
                items[i] = data
                self.write(items)
                return True
        return False

    def delete(self, id):
        items = self.read()
        newItems = [item for item in items if item["id"] != id]
        if len(newItems) == len(items):
            return False
        self.write(newItems)
        return True