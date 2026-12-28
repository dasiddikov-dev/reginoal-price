from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import Category, City, Product, Store

CITIES = [
    ("Qo'qon", "qoqon"),
    ("Farg'ona", "fargona"),
    ("Andijon", "andijon"),
    ("Namangan", "namangan"),
]

# Invented stores: name, city, address, is_new
STORES = [
    ("Baraka Market", "Qo'qon", "Istiqlol ko'chasi, 12", False),
    ("Oila Savdo", "Qo'qon", "Turkiston ko'chasi, 45", False),
    ("Arzon Uy", "Qo'qon", "Navoiy ko'chasi, 8", True),
    ("Vodiy Market", "Farg'ona", "Mustaqillik ko'chasi, 21", False),
    ("Hamyon Savdo", "Farg'ona", "Al-Farg'oniy ko'chasi, 67", False),
    ("Bobur Market", "Andijon", "Bobur shoh ko'chasi, 30", False),
    ("Yangi Bozor", "Andijon", "Navoiy shoh ko'chasi, 102", True),
    ("Chorsu Savdo", "Namangan", "Uychi ko'chasi, 5", False),
]

KG, LITRE, PIECE, PACK = Product.Unit.values

# Category -> (Uzbek name, Russian name, unit)
PRODUCTS = {
    "Oziq-ovqat": [
        ("Shakar", "Сахар", KG),
        ("Guruch", "Рис", KG),
        ("Un", "Мука", KG),
        ("Kungaboqar yog'i", "Подсолнечное масло", LITRE),
        ("Makaron", "Макароны", PACK),
        ("Tuz", "Соль", PACK),
        ("Mosh", "Маш", KG),
        ("No'xat", "Нут", KG),
        ("Tuxum", "Яйцо", PIECE),
    ],
    "Sut mahsulotlari": [
        ("Sut", "Молоко", LITRE),
        ("Qatiq", "Катык", LITRE),
        ("Kefir", "Кефир", LITRE),
        ("Sariyog'", "Сливочное масло", PACK),
        ("Pishloq", "Сыр", KG),
        ("Smetana", "Сметана", PACK),
    ],
    "Meva va sabzavotlar": [
        ("Kartoshka", "Картофель", KG),
        ("Piyoz", "Лук", KG),
        ("Sabzi", "Морковь", KG),
        ("Pomidor", "Помидоры", KG),
        ("Olma", "Яблоки", KG),
    ],
    "Ichimliklar": [
        ("Ko'k choy", "Зелёный чай", PACK),
        ("Qora choy", "Чёрный чай", PACK),
        ("Mineral suv", "Минеральная вода", LITRE),
        ("Olma sharbati", "Яблочный сок", LITRE),
        ("Qahva", "Кофе", PACK),
    ],
    "Maishiy kimyo": [
        ("Kir yuvish kukuni", "Стиральный порошок", KG),
        ("Idish yuvish vositasi", "Средство для посуды", PIECE),
        ("Sovun", "Мыло", PIECE),
        ("Shampun", "Шампунь", PIECE),
        ("Tish pastasi", "Зубная паста", PIECE),
    ],
}


class Command(BaseCommand):
    help = "Fill the database with demo data. Safe to run more than once."

    # One transaction: if something fails, no half-filled data is left behind.
    @transaction.atomic
    def handle(self, *args, **options):
        self.create_stores()
        self.create_products()
        self.stdout.write(
            self.style.SUCCESS(
                f"{Store.objects.count()} stores, {Product.objects.count()} products"
            )
        )

    def create_stores(self):
        cities = {}
        for name, hashtag in CITIES:
            cities[name], _ = City.objects.get_or_create(
                name=name, defaults={"hashtag": hashtag}
            )
        for name, city, address, is_new in STORES:
            Store.objects.get_or_create(
                name=name,
                city=cities[city],
                address=address,
                defaults={"is_new": is_new},
            )

    def create_products(self):
        for category_name, products in PRODUCTS.items():
            category, _ = Category.objects.get_or_create(name=category_name)
            for name_uz, name_ru, unit in products:
                Product.objects.get_or_create(
                    name_uz=name_uz,
                    category=category,
                    defaults={"name_ru": name_ru, "unit": unit},
                )
