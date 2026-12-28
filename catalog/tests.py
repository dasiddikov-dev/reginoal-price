from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Category, City, Price, Product, Store


class CatalogTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.city = City.objects.create(name="Qo'qon", hashtag="qoqon")
        cls.store = Store.objects.create(
            name="Bozor", city=cls.city, address="Navoiy 1"
        )
        cls.category = Category.objects.create(name="Oziq-ovqat")
        cls.product = Product.objects.create(
            name_uz="Shakar", category=cls.category, unit=Product.Unit.KILOGRAM
        )

    def build_price(self, **fields):
        return Price(
            **{"product": self.product, "store": self.store, "amount": 11000, **fields}
        )


class CityTests(CatalogTestCase):
    def test_hashtag_must_not_contain_hash_sign(self):
        with self.assertRaises(ValidationError):
            City(name="Andijon", hashtag="#andijon").full_clean()

    def test_plain_hashtag_is_valid(self):
        City(name="Andijon", hashtag="andijon").full_clean()


class PriceTests(CatalogTestCase):
    def test_new_price_keeps_the_old_one(self):
        self.build_price(amount=12000).save()
        self.build_price(amount=11000).save()
        amounts = list(self.product.prices.values_list("amount", flat=True))
        self.assertEqual(amounts, [11000, 12000])

    def test_zero_price_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.build_price(amount=0).full_clean()

    def test_promotion_needs_old_price(self):
        with self.assertRaises(ValidationError) as error:
            self.build_price(is_promotion=True).full_clean()
        self.assertIn("old_amount", error.exception.message_dict)

    def test_promotion_old_price_must_be_higher(self):
        with self.assertRaises(ValidationError):
            self.build_price(is_promotion=True, old_amount=11000).full_clean()

    def test_valid_promotion(self):
        self.build_price(is_promotion=True, old_amount=13000).full_clean()

    def test_promotion_cannot_end_before_it_starts(self):
        with self.assertRaises(ValidationError) as error:
            self.build_price(
                promo_start="2026-12-31", promo_end="2026-12-30"
            ).full_clean()
        self.assertIn("promo_end", error.exception.message_dict)

    def test_product_with_prices_cannot_be_deleted(self):
        self.build_price().save()
        with self.assertRaises(ProtectedError):
            self.product.delete()


class AdminTests(CatalogTestCase):
    def setUp(self):
        self.client.force_login(
            get_user_model().objects.create_superuser("admin", password=None)
        )

    def test_every_list_page_opens(self):
        self.build_price().save()
        for model in ["city", "store", "category", "product", "price"]:
            with self.subTest(model=model):
                response = self.client.get(reverse(f"admin:catalog_{model}_changelist"))
                self.assertEqual(response.status_code, 200)

    def test_saved_price_cannot_be_edited(self):
        price = self.build_price()
        price.save()
        url = reverse("admin:catalog_price_change", args=[price.pk])
        self.assertEqual(self.client.post(url, {"amount": 1}).status_code, 403)


class SeedDemoTests(TestCase):
    def seed(self):
        call_command("seed_demo", stdout=StringIO())

    def test_creates_enough_demo_data(self):
        self.seed()
        self.assertGreaterEqual(City.objects.count(), 3)
        self.assertGreaterEqual(Store.objects.count(), 8)
        self.assertGreaterEqual(Category.objects.count(), 5)
        self.assertGreaterEqual(Product.objects.count(), 30)

    def test_second_run_adds_nothing(self):
        self.seed()
        counts = [m.objects.count() for m in (City, Store, Category, Product, Price)]
        self.seed()
        self.assertEqual(
            counts, [m.objects.count() for m in (City, Store, Category, Product, Price)]
        )

    def test_prices_are_valid_and_cover_several_weeks(self):
        self.seed()
        oldest = Price.objects.earliest("recorded_at").recorded_at
        self.assertLess(oldest, timezone.now() - timedelta(weeks=4))
        self.assertTrue(Price.objects.filter(is_promotion=True).exists())
        # bulk_create() skips validation, so check the rows here.
        for price in Price.objects.select_related("product", "store__city"):
            price.full_clean()

    def test_some_products_are_missing_in_some_stores(self):
        self.seed()
        pairs = Price.objects.order_by().values("product", "store").distinct().count()
        self.assertLess(pairs, Product.objects.count() * Store.objects.count())
