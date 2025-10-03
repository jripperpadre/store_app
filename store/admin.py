from django.contrib import admin
from .models import (
    Branch, StaffProfile, Category, Brand, Size, Product,
    Customer, Supplier, Sale, SaleItem,
    Expense, CashUp, Return, ActivityLog
)

# Inline for sale items within Sale
class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0

@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'branch', 'total', 'created_at')
    list_filter = ('branch', 'user', 'created_at')
    inlines = [SaleItemInline]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'brand', 'category', 'size', 'price', 'quantity', 'is_low_stock')
    list_filter = ('brand', 'category', 'size')
    search_fields = ('name',)
    readonly_fields = ('created_at', 'updated_at')

    def is_low_stock(self, obj):
        return obj.quantity < 5
    is_low_stock.boolean = True
    is_low_stock.short_description = "Low Stock?"


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'email', 'created_at')
    search_fields = ('name', 'phone', 'email')


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('description', 'amount', 'added_by', 'branch', 'created_at')
    list_filter = ('branch', 'added_by')


@admin.register(CashUp)
class CashUpAdmin(admin.ModelAdmin):
    list_display = ('staff', 'branch', 'shift_date', 'sales_total', 'expenses_total', 'profit')
    list_filter = ('branch', 'staff', 'shift_date')


@admin.register(Return)
class ReturnAdmin(admin.ModelAdmin):
    list_display = ('sale', 'product', 'quantity', 'created_at')
    search_fields = ('product__name',)


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'created_at')
    list_filter = ('user', 'created_at')


admin.site.register(Branch)
admin.site.register(StaffProfile)
admin.site.register(Category)
admin.site.register(Brand)
admin.site.register(Size)
admin.site.register(Supplier)
'''
admin.site.register(Product)
admin.site.register(Customer)
admin.site.register(Sale)
admin.site.register(SaleItem)
admin.site.register(Expense)
admin.site.register(Return)
admin.site.register(CashUp)
admin.site.register(Supplier)
admin.site.register(Branch)
admin.site.register(ActivityLog)
admin.site.register(StaffProfile)'''