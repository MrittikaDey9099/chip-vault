# payment/models.py
from django.db import models
from django.conf import settings
from orders.models import Order
import uuid

class Payment(models.Model):
    PAYMENT_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
        ('refunded', 'Refunded'),
    ]
    
    PAYMENT_METHOD_CHOICES = [
        ('sslcommerz', 'SSLCommerz'),
        ('cod', 'Cash on Delivery'),
        ('bank', 'Bank Transfer'),
    ]
    
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='payments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    payment_id = models.CharField(max_length=100, unique=True)
    tran_id = models.CharField(max_length=100, unique=True, blank=True, null=True)
    val_id = models.CharField(max_length=100, blank=True, null=True)
    bank_tran_id = models.CharField(max_length=100, blank=True, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='sslcommerz')
    
    # SSLCommerz specific fields
    gateway_page_url = models.URLField(blank=True, null=True)
    session_key = models.CharField(max_length=255, blank=True, null=True)
    
    # Card information (if available)
    card_type = models.CharField(max_length=50, blank=True, null=True)
    card_no = models.CharField(max_length=50, blank=True, null=True)
    card_issuer = models.CharField(max_length=100, blank=True, null=True)
    card_brand = models.CharField(max_length=50, blank=True, null=True)
    card_issuer_country = models.CharField(max_length=100, blank=True, null=True)
    card_issuer_country_code = models.CharField(max_length=10, blank=True, null=True)
    
    # Dates
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    payment_date = models.DateTimeField(blank=True, null=True)
    
    # Refund information
    refund_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    refund_date = models.DateTimeField(blank=True, null=True)
    refund_remarks = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Payment #{self.payment_id} - {self.order.order_number} - {self.get_status_display()}"


class TransactionLog(models.Model):
    LOG_STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    LOG_ACTION_CHOICES = [
        ('PAYMENT_INITIATED', 'Payment Initiated'),
        ('PAYMENT_COMPLETED', 'Payment Completed'),
        ('PAYMENT_FAILED', 'Payment Failed'),
        ('PAYMENT_CANCELLED', 'Payment Cancelled'),
        ('IPN_RECEIVED', 'IPN Received'),
        ('REFUND_INITIATED', 'Refund Initiated'),
        ('REFUND_COMPLETED', 'Refund Completed'),
    ]
    
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='logs')
    action = models.CharField(max_length=50, choices=LOG_ACTION_CHOICES)
    status = models.CharField(max_length=20, choices=LOG_STATUS_CHOICES)
    message = models.TextField()
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True, null=True)
    request_data = models.JSONField(blank=True, null=True)
    response_data = models.JSONField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_action_display()} - {self.get_status_display()} - {self.created_at}"