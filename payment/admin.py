# payment/admin.py
from django.contrib import admin
from .models import Payment, TransactionLog


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['id', 'order', 'user', 'amount', 'payment_method', 'status', 'created_at']
    list_filter = ['payment_method', 'status', 'created_at']
    search_fields = ['transaction_id', 'order__id']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(TransactionLog)
class TransactionLogAdmin(admin.ModelAdmin):
    list_display = ['id', 'payment', 'action', 'status', 'created_at']
    list_filter = ['action', 'status', 'created_at']
    search_fields = ['action', 'details']
    readonly_fields = ['created_at']