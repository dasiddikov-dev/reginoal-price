import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from catalog.models import Category, City, Price, Product, Store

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

# Category -> (Uzbek name, Russian name, unit, approximate price in so'm)
PRODUCTS = {
    "Oziq-ovqat": [
        ("Shakar", "Сахар", KG, 12000),
        ("Guruch", "Рис", KG, 18000),
        ("Un", "Мука", KG, 7000),
        ("Kungaboqar yog'i", "Подсолнечное масло", LITRE, 20000),
        ("Makaron", "Макароны", PACK, 9000),
        ("Tuz", "Соль", PACK, 3000),
        ("Mosh", "Маш", KG, 17000),
        ("No'xat", "Нут", KG, 16000),
        ("Tuxum", "Яйцо", PIECE, 1500),
    ],
    "Sut mahsulotlari": [
        ("Sut", "Молоко", LITRE, 12000),
        ("Qatiq", "Катык", LITRE, 13000),
        ("Kefir", "Кефир", LITRE, 14000),
        ("Sariyog'", "Сливочное масло", PACK, 24000),
        ("Pishloq", "Сыр", KG, 85000),
        ("Smetana", "Сметана", PACK, 15000),
    ],
    "Meva va sabzavotlar": [
        ("Kartoshka", "Картофель", KG, 6000),
        ("Piyoz", "Лук", KG, 4000),
        ("Sabzi", "Морковь", KG, 5000),
        ("Pomidor", "Помидоры", KG, 16000),
        ("Olma", "Яблоки", KG, 14000),
    ],
    "Ichimliklar": [
        ("Ko'k choy", "Зелёный чай", PACK, 12000),
        ("Qora choy", "Чёрный чай", PACK, 14000),
        ("Mineral suv", "Минеральная вода", LITRE, 4000),
        ("Olma sharbati", "Яблочный сок", LITRE, 15000),
        ("Qahva", "Кофе", PACK, 45000),
    ],
    "Maishiy kimyo": [
        ("Kir yuvish kukuni", "Стиральный порошок", KG, 28000),
        ("Idish yuvish vositasi", "Средство для посуды", PIECE, 16000),
        ("Sovun", "Мыло", PIECE, 7000),
        ("Shampun", "Шампунь", PIECE, 35000),
        ("Tish pastasi", "Зубная паста", PIECE, 18000),
    ],
}

WEEKS_OF_HISTORY = 6


class Command(BaseCommand):
    help = "Fill the database with demo data. Safe to run more than once."

    # One transaction: if something fails, no half-filled data is left behind.
    @transaction.atomic
    def handle(self, *args, **options):
        self.create_stores()
        self.create_products()
        # Prices are history, so a second run must not add them again.
        if not Price.objects.exists():
            self.create_prices()
        self.stdout.write(
            self.style.SUCCESS(
                f"{Store.objects.count()} stores, {Product.objects.count()} products, "
                f"{Price.objects.count()} prices"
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
            for name_uz, name_ru, unit, _price in products:
                Product.objects.get_or_create(
                    name_uz=name_uz,
                    category=category,
                    defaults={"name_ru": name_ru, "unit": unit},
                )

    def create_prices(self):
        # A fixed seed gives the same demo prices on every computer.
        rng = random.Random(1)
        base_prices = {
            product[0]: product[3]
            for products in PRODUCTS.values()
            for product in products
        }
        products = Product.objects.filter(name_uz__in=base_prices)
        now = timezone.now()
        today = timezone.localdate()
        prices = []
        for store in Store.objects.all():
            store_level = rng.uniform(0.92, 1.08)  # some stores are cheaper overall
            for product in products:
                # Some products are missing, as in real stores.
                if rng.random() < 0.1:
                    continue
                price = base_prices[product.name_uz] * store_level
                for weeks_ago in range(WEEKS_OF_HISTORY, 0, -1):
                    price *= rng.uniform(0.97, 1.04)
                    amount = round(price / 100) * 100
                    prices.append(
                        Price(
                            product=product,
                            store=store,
                            amount=amount,
                            recorded_at=now - timedelta(weeks=weeks_ago),
                        )
                    )
                if rng.random() < 0.1:
                    prices.append(
                        Price(
                            product=product,
                            store=store,
                            amount=round(amount * 0.8 / 100) * 100,
                            old_amount=amount,
                            is_promotion=True,
                            promo_start=today,
                            promo_end=today + timedelta(days=10),
                            recorded_at=now,
                        )
                    )
        Price.objects.bulk_create(prices)
