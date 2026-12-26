from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class City(models.Model):
    name = models.CharField(_("nomi"), max_length=100, unique=True)
    # Stored without "#"; the sign is added when a post is built.
    hashtag = models.CharField(
        _("heshteg"),
        max_length=50,
        unique=True,
        validators=[
            RegexValidator(
                r"^[a-z0-9_]+\Z",
                _("Faqat kichik lotin harflari, raqamlar va _ belgisi, # belgisisiz."),
            )
        ],
    )

    class Meta:
        verbose_name = _("shahar")
        verbose_name_plural = _("shaharlar")
        ordering = ["name"]

    def __str__(self):
        return self.name


class Store(models.Model):
    name = models.CharField(_("nomi"), max_length=150)
    city = models.ForeignKey(
        City, on_delete=models.PROTECT, related_name="stores", verbose_name=_("shahar")
    )
    address = models.CharField(_("manzil"), max_length=255)
    map_url = models.URLField(_("xarita havolasi"), blank=True)
    opened_on = models.DateField(_("ochilgan sana"), null=True, blank=True)
    is_new = models.BooleanField(_("yangi do'kon"), default=False)
    is_active = models.BooleanField(_("ishlayapti"), default=True)

    class Meta:
        verbose_name = _("do'kon")
        verbose_name_plural = _("do'konlar")
        ordering = ["city__name", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "city", "address"], name="unique_store_per_address"
            )
        ]

    def __str__(self):
        return f"{self.name} ({self.city})"


class Category(models.Model):
    name = models.CharField(_("nomi"), max_length=100, unique=True)

    class Meta:
        verbose_name = _("kategoriya")
        verbose_name_plural = _("kategoriyalar")
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(models.Model):
    class Unit(models.TextChoices):
        KILOGRAM = "kg", _("kg")
        LITRE = "litre", _("litr")
        PIECE = "piece", _("dona")
        PACK = "pack", _("qadoq")

    name_uz = models.CharField(_("nomi (o'zbekcha)"), max_length=150)
    name_ru = models.CharField(_("nomi (ruscha)"), max_length=150, blank=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
        verbose_name=_("kategoriya"),
    )
    unit = models.CharField(_("o'lchov birligi"), max_length=10, choices=Unit.choices)
    brand = models.CharField(_("brend"), max_length=100, blank=True)
    description = models.TextField(_("tavsif"), blank=True)
    photo = models.ImageField(_("rasm"), upload_to="products/", blank=True)

    class Meta:
        verbose_name = _("mahsulot")
        verbose_name_plural = _("mahsulotlar")
        ordering = ["name_uz"]

    def __str__(self):
        return f"{self.name_uz} {self.brand}".strip()


class Price(models.Model):
    """One price seen in one store. A new price is a new row, so history is kept."""

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="prices",
        verbose_name=_("mahsulot"),
    )
    store = models.ForeignKey(
        Store,
        on_delete=models.PROTECT,
        related_name="prices",
        verbose_name=_("do'kon"),
    )
    amount = models.PositiveIntegerField(
        _("narx (so'm)"), validators=[MinValueValidator(1)]
    )
    recorded_at = models.DateTimeField(_("yozilgan vaqt"), default=timezone.now)
    is_promotion = models.BooleanField(_("chegirma"), default=False)
    old_amount = models.PositiveIntegerField(
        _("eski narx (so'm)"), null=True, blank=True
    )
    promo_start = models.DateField(_("chegirma boshlanishi"), null=True, blank=True)
    promo_end = models.DateField(_("chegirma tugashi"), null=True, blank=True)

    class Meta:
        verbose_name = _("narx")
        verbose_name_plural = _("narxlar")
        ordering = ["-recorded_at", "-id"]
        indexes = [models.Index(fields=["product", "store", "-recorded_at"])]

    def __str__(self):
        return f"{self.product}, {self.store}: {self.amount}"

    def clean(self):
        errors = {}
        if self.is_promotion:
            if self.old_amount is None:
                errors["old_amount"] = _("Chegirma uchun eski narxni kiriting.")
            elif self.amount is not None and self.old_amount <= self.amount:
                errors["old_amount"] = _("Eski narx yangi narxdan katta bo'lishi kerak.")
        if self.promo_start and self.promo_end and self.promo_end < self.promo_start:
            errors["promo_end"] = _("Tugash sanasi boshlanishidan oldin bo'lmasin.")
        if errors:
            raise ValidationError(errors)
