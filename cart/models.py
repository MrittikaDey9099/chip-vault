from django.db import models
from django.contrib.auth.models import User
from store.models import Laptop
from decimal import Decimal  # Add this import

class Cart(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='user_cart')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Cart for {self.user.username}"
    
    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())
    
    @property
    def subtotal(self):
        total = Decimal('0.00')
        for item in self.items.all():
            total += item.total
        return total

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    laptop = models.ForeignKey(Laptop, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['cart', 'laptop']
    
    def __str__(self):
        return f"{self.quantity} x {self.laptop.name}"
    
    @property
    def total(self):
        """Calculate total price for this cart item with Decimal"""
        # Use current_price if it exists, otherwise use price
        if hasattr(self.laptop, 'current_price') and self.laptop.current_price:
            price = self.laptop.current_price
        else:
            price = self.laptop.price
        
        # Ensure both are Decimal for multiplication
        price_decimal = Decimal(str(price))
        quantity_decimal = Decimal(str(self.quantity))
        return price_decimal * quantity_decimal
    
    # Alias for compatibility with views
    def total_price(self):
        """Method version for compatibility"""
        return self.total