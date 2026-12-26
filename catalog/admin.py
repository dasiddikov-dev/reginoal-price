from django.contrib import admin

from .models import Category, City, Price, Product, Store


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ["name", "hashtag"]
    search_fields = ["name"]


@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ["name", "city", "address", "is_new", "is_active"]
    list_filter = ["city", "is_new", "is_active"]
    list_select_related = ["city"]
    search_fields = ["name", "address"]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    search_fields = ["name"]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name_uz", "brand", "category", "unit"]
    list_filter = ["category"]
    list_select_related = ["category"]
    search_fields = ["name_uz", "name_ru", "brand"]


@admin.register(Price)
class PriceAdmin(admin.ModelAdmin):
    list_display = ["product", "store", "amount", "is_promotion", "recorded_at"]
    list_filter = ["is_promotion", "store__city"]
    list_select_related = ["product", "store__city"]
    autocomplete_fields = ["product", "store"]

    def has_change_permission(self, request, obj=None):
        # Price history is never overwritten: add a new price instead.
        return False
