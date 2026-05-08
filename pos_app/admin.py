from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from .models import Customer, Product, Transaction, TransactionItem, Category

# Register User admin with full permissions
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'first_name', 'last_name', 'is_staff', 'is_superuser']
    list_filter = ['is_staff', 'is_superuser', 'is_active']
    search_fields = ['username', 'email']

# Re-register User admin
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)

# Customer Admin
@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'phone', 'created_at']
    search_fields = ['name', 'email', 'phone']
    list_filter = ['created_at']
    actions = ['delete_selected']
    list_display_links = ['name', 'email']

# Category Admin
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'description']
    search_fields = ['name']

# Product Admin
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'price', 'stock', 'category', 'created_at']
    search_fields = ['name']
    list_filter = ['category', 'created_at']
    list_editable = ['price', 'stock']
    list_display_links = ['name']

# Transaction Item Inline
class TransactionItemInline(admin.TabularInline):
    model = TransactionItem
    extra = 1
    readonly_fields = ['price', 'subtotal']
    fields = ['product', 'quantity', 'price', 'subtotal']

    def subtotal(self, obj):
        return obj.subtotal
    subtotal.short_description = 'Subtotal'

# Transaction Admin
@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['receipt_number', 'customer', 'user', 'total_price', 'status', 'timestamp']
    list_filter = ['status', 'timestamp']
    search_fields = ['receipt_number', 'customer__name']
    readonly_fields = ['receipt_number', 'timestamp']
    inlines = [TransactionItemInline]
    list_editable = ['status']
    list_display_links = ['receipt_number']
    
    def save_model(self, request, obj, form, change):
        if not obj.user:
            obj.user = request.user
        super().save_model(request, obj, form, change)