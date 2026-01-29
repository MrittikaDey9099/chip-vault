# store/admin.py
from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Category, Brand, Laptop, LaptopImage, 
    Review, Specification, Cart, CartItem
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'is_featured']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'is_featured']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']


@admin.register(Laptop)
class LaptopAdmin(admin.ModelAdmin):
    list_display = ['name', 'brand', 'category', 'price', 'stock', 'is_featured']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name', 'sku']
    list_filter = ['brand', 'category', 'is_featured']


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['laptop', 'user', 'rating', 'created_at']
    search_fields = ['laptop__name', 'user__username']
    list_filter = ['rating', 'created_at']


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['user', 'created_at']
    search_fields = ['user__username']


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ['cart', 'laptop', 'quantity', 'added_at']
    search_fields = ['laptop__name', 'cart__user__username']


# Register simple models
admin.site.register(LaptopImage)
admin.site.register(Specification)
