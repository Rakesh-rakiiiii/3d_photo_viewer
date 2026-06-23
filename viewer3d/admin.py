from django.contrib import admin

from .models import ProductModel


@admin.register(ProductModel)
class ProductModelAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "status", "created_at", "updated_at")
    list_filter = ("status",)
    readonly_fields = ("id", "created_at", "updated_at")
