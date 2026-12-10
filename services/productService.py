from exceptions.customExceptions import ValidationError
from models.product import Product


def isNumber(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


class ProductService:

    FIELDS = ("name", "description", "price", "stock", "categoryId")

    def __init__(self, product_repo, category_service, order_repo=None):
        self.product_repo = product_repo
        self.category_service = category_service
        self.order_repo = order_repo

    
    def _validate(self, name, description, price, stock, categoryId):
        if not isinstance(name, str) or len(name.strip()) < 3:
            raise ValidationError("Məhsulun adi boş olmamali və minimum 3 simvol olmalidir")
        if not isinstance(description, str) or not description.strip():
            raise ValidationError("Description boş ola bilməz")
        if not isNumber(price) or price <= 0:
            raise ValidationError("Price rəqəm və sifirdan böyük olmalidir")
        if isinstance(stock, bool) or not isinstance(stock, int) or stock < 0:
            raise ValidationError("Stock mənfi olmayan tam ədəd olmalidir")
        self.category_service.checkCategoryExists(categoryId)

    def _get(self, productId):
        data = self.product_repo.get_by_id(productId)
        if data is None:
            raise ValidationError("Məhsul tapilmadi")
        return Product.from_dict(data)

    def _all(self):
        return [Product.from_dict(d) for d in self.product_repo.get_all()]

    def _categoryName(self, categoryId):
        try:
            return self.category_service.getCategory(categoryId).name
        except ValidationError:
            return "Unknown"

    def _search(self, products, keyword):
        keyword = (keyword or "").strip().lower()
        if not keyword:
            raise ValidationError("Axtariş sözü boş ola bilməz")
        return [p for p in products
                if keyword == p.id.lower() or keyword in p.name.lower()
                or keyword in self._categoryName(p.categoryId).lower()]

    
    def addProduct(self, name, description, price, stock, categoryId):
        self._validate(name, description, price, stock, categoryId)
        product = Product(name.strip(), description.strip(), price, stock, categoryId)
        self.product_repo.add(product.to_dict())
        return product

    def getAllProducts(self):
        return self._all()

    def searchProductsAdmin(self, keyword):
        return self._search(self._all(), keyword)

    def updateProduct(self, productId, data):
        """data: yalniz dəyişən sahələr, məs. {"price": 1400}"""
        product = self._get(productId)
        if not data or set(data) - set(self.FIELDS):
            raise ValidationError("Dəyişdirilə bilən sahələr: " + ", ".join(self.FIELDS))
        new = {"name": product.name, "description": product.description,
               "price": product.getPrice(), "stock": product.getStock(),
               "categoryId": product.categoryId, **data}
        self._validate(**new)           
        product.name = new["name"].strip()
        product.description = new["description"].strip()
        product.setPrice(new["price"])
        product.setStock(new["stock"])
        product.categoryId = new["categoryId"]
        product.markUpdated()
        self.product_repo.update(product.id, product.to_dict())
        return product

    def deleteProduct(self, productId):
        """Sifarişlərdə varsa deaktiv edir ("deactivated"), yoxsa silir ("deleted")."""
        product = self._get(productId)
        used = self.order_repo is not None and any(
            item["productId"] == productId
            for order in self.order_repo.get_all() for item in order["items"])
        if used:
            product.deactivate()
            self.product_repo.update(product.id, product.to_dict())
            return "deactivated"
        self.product_repo.delete(productId)
        return "deleted"

    
    def add_product(self, admin, name, description, price, stock, category_id):
        return self.addProduct(name, description, price, stock, category_id)

    def update_product(self, admin, product_id, data):
        return self.updateProduct(product_id, data)

    def delete_product(self, admin, product_id):
        return self.deleteProduct(product_id)


    def getActiveProducts(self, customer=None):
        return [p for p in self._all() if p.is_active]

    def searchProducts(self, customer, keyword):
        return self._search(self.getActiveProducts(), keyword)

    def filterProducts(self, customer=None, categoryId=None, minPrice=None,
                       maxPrice=None, onlyAvailable=False, sort=None):
        """sort: None | "asc" (Low to High) | "desc" (High to Low)"""
        if minPrice is not None and maxPrice is not None and minPrice > maxPrice:
            raise ValidationError("Minimum qiymət maksimum qiymətdən böyük ola bilməz")
        products = [p for p in self.getActiveProducts()
                    if (categoryId is None or p.categoryId == categoryId)
                    and (minPrice is None or p.getPrice() >= minPrice)
                    and (maxPrice is None or p.getPrice() <= maxPrice)
                    and (not onlyAvailable or p.getStock() > 0)]
        if sort:
            products.sort(key=lambda p: p.getPrice(), reverse=(sort == "desc"))
        return products

    def getProductDetails(self, productId, customer=None):
        product = self._get(productId)
        if customer is not None and not product.is_active:
            raise ValidationError("Məhsul tapilmadi")
        return product

    def formatProduct(self, p):
        return (f"ID: {p.id}\nName: {p.name}\nDescription: {p.description}\n"
                f"Price: {p.getPrice()} AZN\nStock: {p.getStockStatus()}\n"
                f"Category: {self._categoryName(p.categoryId)}")

    def activateProduct(self, productId):
        product = self._get(productId)
        if product.is_active:
            raise ValidationError("Məhsul artiq aktivdir")
        product.is_active = True
        product.markUpdated()
        self.product_repo.update(product.id, product.to_dict())
        return product

    def getLowStock(self, threshold=5):
        return [p for p in self._all() if p.getStock() <= threshold]

    def activate_product(self, admin, product_id):
        return self.activateProduct(product_id)

    def get_all_products(self, admin=None):
        return self.getAllProducts()

    def get_low_stock(self, admin=None, threshold=5):
        return self.getLowStock(threshold)

    def deactivateProduct(self, productId):
        product = self._get(productId)
        if not product.is_active:
            raise ValidationError("Məhsul artiq deaktivdir")
        product.deactivate()
        self.product_repo.update(product.id, product.to_dict())
        return product

    def deactivate_product(self, admin, product_id):
        return self.deactivateProduct(product_id)