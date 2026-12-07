from exceptions.customExceptions import ValidationError
from models.category import Category


class CategoryService:
    def __init__(self, category_repo, product_repo):
        self.category_repo = category_repo
        self.product_repo = product_repo

    # ---------- daxili köməkçilər ----------
    @staticmethod
    def _require_admin(user):
        if user is None or getattr(user, "role", None) != "admin":
            raise ValidationError("Bu əməliyyat yalnız admin üçündür")

    @staticmethod
    def _clean(name, description):
        name = (name or "").strip()
        description = (description or "").strip()
        if len(name) < 2:
            raise ValidationError("Kateqoriya adı minimum 2 simvol olmalıdır")
        if len(name) > 50:
            raise ValidationError("Kateqoriya adı 50 simvoldan uzun ola bilməz")
        return name, description

    def _name_exists(self, name, exclude_id=None):
        for data in self.category_repo.get_all():
            if data.get("id") == exclude_id:
                continue
            if data.get("name", "").strip().lower() == name.lower():
                return True
        return False

    def _load(self, category_id):
        data = self.category_repo.get_by_id(category_id)
        if data is None:
            raise ValidationError("Kateqoriya tapılmadı")
        return Category.from_dict(data)

    # ---------- oxuma (hamı üçün) ----------
    def get_active_categories(self):
        return [Category.from_dict(d) for d in self.category_repo.get_all()
                if d.get("is_active", True)]

    def get_category(self, category_id):
        category = self._load(category_id)
        if not category.is_active:
            raise ValidationError("Bu kateqoriya aktiv deyil")
        return category

    # ---------- admin əməliyyatları ----------
    def get_all_categories(self, admin):
        self._require_admin(admin)
        return [Category.from_dict(d) for d in self.category_repo.get_all()]

    def add_category(self, admin, name, description=""):
        self._require_admin(admin)
        name, description = self._clean(name, description)
        if self._name_exists(name):
            raise ValidationError("Bu adlı kateqoriya artıq mövcuddur")
        category = Category(name, description)
        self.category_repo.add(category.to_dict())
        return category

    def update_category(self, admin, category_id, name, description=""):
        self._require_admin(admin)
        category = self._load(category_id)
        name, description = self._clean(name, description)
        if self._name_exists(name, exclude_id=category.id):
            raise ValidationError("Bu adlı kateqoriya artıq mövcuddur")
        category.updateCategory(name, description)
        self.category_repo.update(category.id, category.to_dict())
        return category

    def deactivate_category(self, admin, category_id):
        self._require_admin(admin)
        category = self._load(category_id)
        if not category.is_active:
            raise ValidationError("Kateqoriya artıq deaktivdir")
        active_products = [
            p for p in self.product_repo.get_all()
            if p.get("categoryId") == category.id and p.get("is_active", True)
        ]
        if active_products:
            raise ValidationError(
                f"Bu kateqoriyada {len(active_products)} aktiv məhsul var. "
                "Əvvəlcə onları başqa kateqoriyaya keçirin və ya deaktiv edin")
        category.deactivate()
        self.category_repo.update(category.id, category.to_dict())
        return category

    def activate_category(self, admin, category_id):
        self._require_admin(admin)
        category = self._load(category_id)
        if category.is_active:
            raise ValidationError("Kateqoriya artıq aktivdir")
        category.is_active = True
        self.category_repo.update(category.id, category.to_dict())
        return category