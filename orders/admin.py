from django.contrib import admin
from .models import Order, OrderItem

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    readonly_fields = ('get_item_total',)
    fields = ('laptop', 'quantity', 'price', 'get_item_total')
    extra = 0
    
    def get_item_total(self, obj):
        return f"${obj.total:.2f}"
    get_item_total.short_description = 'Total'

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'get_customer', 'get_total_display', 'get_status', 'get_payment_status', 'created_at')
    list_filter = ('status', 'payment_status')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [OrderItemInline]
    search_fields = ('customer__username', 'customer__email', 'id')
    list_per_page = 20
    
    def get_customer(self, obj):
        return obj.customer.username
    get_customer.short_description = 'Customer'
    
    def get_total_display(self, obj):
        return f"${obj.total:.2f}"
    get_total_display.short_description = 'Total Amount'
    
    def get_status(self, obj):
        return obj.get_status_display()
    get_status.short_description = 'Status'
    
    def get_payment_status(self, obj):
        return obj.get_payment_status_display()
    get_payment_status.short_description = 'Payment Status'

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'get_order_id', 'get_laptop', 'quantity', 'price', 'get_total_display')
    list_filter = ('order__status',)
    search_fields = ('laptop__name', 'order__id')
    list_per_page = 20
    
    def get_order_id(self, obj):
        return f"Order #{obj.order.id}"
    get_order_id.short_description = 'Order'
    
    def get_laptop(self, obj):
        return obj.laptop.name
    get_laptop.short_description = 'Laptop'
    
    def get_total_display(self, obj):
        return f"${obj.total:.2f}"
    get_total_display.short_description = 'Total'