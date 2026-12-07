from exceptions.customExceptions import ValidationError
from models.product import Product


class ProductService:
    EDITABLE_FIELDS = {"name", "description", "price", "stock", "categoryId"}

    def __init__(self, product_repo, category_service):
        self.product_repo = product_repo
        self.category_service = category_service

    # ---------- daxili köməkçilər ----------
    @staticmethod
    def _require_admin(user):
        if user is None or getattr(user, "role", None) != "admin":
            raise ValidationError("Bu əməliyyat yalnız admin üçündür")

    @staticmethod
    def _clean_name(name):
        name = (name or "").strip()
        if len(name) < 2:
            raise ValidationError("Məhsul adı minimum 2 simvol olmalıdır")
        if len(name) > 100:
            raise ValidationError("Məhsul adı 100 simvoldan uzun ola bilməz")
        return name

    @staticmethod
    def _clean_price(price):
        if isinstance(price, bool) or not isinstance(price, (int, float)):
            raise ValidationError("Qiymət ədəd olmalıdır")
        if price <= 0:
            raise ValidationError("Qiymət 0-dan böyük olmalıdır")
        return round(float(price), 2)

    @staticmethod
    def _clean_stock(stock):
        if isinstance(stock, bool) or not isinstance(stock, int):
            raise ValidationError("Stok tam ədəd olmalıdır")
        if stock < 0:
            raise ValidationError("Stok mənfi ola bilməz")
        return stock

    def _load(self, product_id):
        data = self.product_repo.get_by_id(product_id)
        if data is None:
            raise ValidationError("Məhsul tapılmadı")
        return Product.from_dict(data)

    def _save(self, product):
        product.markUpdated()
        self.product_repo.update(product.id, product.to_dict())

    # ---------- oxuma (müştəri) ----------
    def getActiveProducts(self, user=None, category_id=None):
        active_ids = {c.id for c in self.category_service.get_active_categories()}
        products = []
        for data in self.product_repo.get_all():
            if not data.get("is_active", True):
                continue
            if data.get("categoryId") not in active_ids:
                continue
            if category_id is not None and data.get("categoryId") != category_id:
                continue
            products.append(Product.from_dict(data))
        return sorted(products, key=lambda p: p.name.lower())

    def searchProducts(self, user, keyword):
        keyword = (keyword or "").strip().lower()
        if not keyword:
            raise ValidationError("Axtarış sözü boş ola bilməz")
        return [p for p in self.getActiveProducts(user)
                if keyword in p.name.lower()
                or keyword in (p.description or "").lower()]

    def get_product(self, product_id, user=None):
        product = self._load(product_id)
        is_admin = getattr(user, "role", None) == "admin"
        if not product.is_active and not is_admin:
            raise ValidationError("Məhsul tapılmadı")
        return product

    # ---------- admin ----------
    def get_all_products(self, admin):
        self._require_admin(admin)
        return [Product.from_dict(d) for d in self.product_repo.get_all()]

    def get_low_stock(self, admin, limit=5):
        self._require_admin(admin)
        return [p for p in self.get_all_products(admin)
                if p.is_active and p.getStock() <= limit]

    def add_product(self, admin, name, description, price, stock, category_id):
        self._require_admin(admin)
        self.category_service.get_category(category_id)   # mövcud və aktiv olmalıdır
        product = Product(
            self._clean_name(name),
            (description or "").strip(),
            self._clean_price(price),
            self._clean_stock(stock),
            category_id,
        )
        self.product_repo.add(product.to_dict())
        return product

    def update_product(self, admin, product_id, data):
        self._require_admin(admin)
        unknown = set(data) - self.EDITABLE_FIELDS
        if unknown:
            raise ValidationError(
                "Dəyişdirilə bilməyən sahələr: " + ", ".join(sorted(unknown)))
        if not data:
            raise ValidationError("Dəyişiklik göstərilməyib")

        product = self._load(product_id)
        if "categoryId" in data:
            self.category_service.get_category(data["categoryId"])
            product.categoryId = data["categoryId"]
        if "name" in data:
            product.name = self._clean_name(data["name"])
        if "description" in data:
            product.description = (data["description"] or "").strip()
        if "price" in data:
            product.setPrice(self._clean_price(data["price"]))
        if "stock" in data:
            product.setStock(self._clean_stock(data["stock"]))

        self._save(product)
        return product

    def delete_product(self, admin, product_id):
        """Fiziki silmir, deaktiv edir (köhnə sifarişlər qorunur)."""
        self._require_admin(admin)
        product = self._load(product_id)
        if not product.is_active:
            raise ValidationError("Məhsul artıq deaktivdir")
        product.deactivate()
        self.product_repo.update(product.id, product.to_dict())
        return product

    def activate_product(self, admin, product_id):
        self._require_admin(admin)
        product = self._load(product_id)
        if product.is_active:
            raise ValidationError("Məhsul artıq aktivdir")
        self.category_service.get_category(product.categoryId)  # kateqoriya aktiv olmalıdır
        product.is_active = True
        self._save(product)
        return product