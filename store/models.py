# store/models.py - ONLY product models
from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
from django.urls import reverse
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver


class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, default='temp')
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='categories/', blank=True, null=True)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='children')
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']
    
    def save(self, *args, **kwargs):
        if self.slug == 'temp' or not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.name
    
    def get_absolute_url(self):
        return reverse('store:category_detail', args=[self.slug])
    
    @property
    def laptop_count(self):
        return self.laptops.count()


class Brand(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, default='temp')
    logo = models.ImageField(upload_to='brands/', blank=True, null=True)
    description = models.TextField(blank=True)
    website = models.URLField(blank=True)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
    
    def save(self, *args, **kwargs):
        if self.slug == 'temp' or not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.name
    
    def get_absolute_url(self):
        return reverse('store:brand_detail', args=[self.slug])
    
    @property
    def laptop_count(self):
        return self.laptops.count()


# REMOVED Customer, Order, Cart, CartItem, OrderItem from here
# These will be in separate apps


class Laptop(models.Model):
    # Processor Choices
    PROCESSOR_CHOICES = [
        ('i3', 'Intel Core i3'),
        ('i5', 'Intel Core i5'),
        ('i7', 'Intel Core i7'),
        ('i9', 'Intel Core i9'),
        ('ryzen3', 'AMD Ryzen 3'),
        ('ryzen5', 'AMD Ryzen 5'),
        ('ryzen7', 'AMD Ryzen 7'),
        ('ryzen9', 'AMD Ryzen 9'),
        ('m1', 'Apple M1'),
        ('m2', 'Apple M2'),
        ('m3', 'Apple M3'),
        ('m3_pro', 'Apple M3 Pro'),
        ('m3_max', 'Apple M3 Max'),
    ]
    
    # RAM Choices
    RAM_CHOICES = [
        (4, '4GB'),
        (8, '8GB'),
        (16, '16GB'),
        (32, '32GB'),
        (64, '64GB'),
        (128, '128GB'),
    ]
    
    # Storage Choices
    STORAGE_CHOICES = [
        ('256gb_ssd', '256GB SSD'),
        ('512gb_ssd', '512GB SSD'),
        ('1tb_ssd', '1TB SSD'),
        ('2tb_ssd', '2TB SSD'),
        ('512gb_hdd', '512GB HDD'),
        ('1tb_hdd', '1TB HDD'),
        ('2tb_hdd', '2TB HDD'),
    ]
    
    # OS Choices
    OS_CHOICES = [
        ('windows_11', 'Windows 11'),
        ('windows_10', 'Windows 10'),
        ('macos', 'macOS'),
        ('linux', 'Linux'),
        ('chromeos', 'Chrome OS'),
    ]
    
    # Basic Information
    name = models.CharField(max_length=200, help_text="Product name/title")
    slug = models.SlugField(unique=True, max_length=200)
    brand = models.ForeignKey(Brand, on_delete=models.CASCADE, related_name='laptops')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='laptops')
    
    # Pricing
    price = models.DecimalField(max_digits=10, decimal_places=2)
    discount_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    # Specifications
    processor = models.CharField(max_length=50, choices=PROCESSOR_CHOICES)
    ram = models.IntegerField(choices=RAM_CHOICES, help_text="RAM in GB")
    storage = models.CharField(max_length=20, choices=STORAGE_CHOICES)
    display_size = models.DecimalField(max_digits=4, decimal_places=1, help_text="Display size in inches")
    resolution = models.CharField(max_length=20, default='1920x1080', help_text="e.g., 1920x1080, 2560x1440, 3840x2160")
    refresh_rate = models.IntegerField(default=60, help_text="Refresh rate in Hz")
    graphics = models.CharField(max_length=100, help_text="Graphics card model")
    operating_system = models.CharField(max_length=20, choices=OS_CHOICES)
    battery = models.CharField(max_length=50, help_text="Battery life in hours")
    weight = models.DecimalField(max_digits=4, decimal_places=2, help_text="Weight in kg")
    
    # Additional Details
    description = models.TextField()
    short_description = models.TextField(max_length=200, blank=True)
    features = models.TextField(blank=True, help_text="Key features (one per line)")
    
    # Inventory & Status
    stock = models.IntegerField(default=10)
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    sku = models.CharField(max_length=50, unique=True, blank=True)
    
    # Images
    image = models.ImageField(upload_to='laptops/main/')
    image_2 = models.ImageField(upload_to='laptops/alternate/', blank=True, null=True)
    image_3 = models.ImageField(upload_to='laptops/alternate/', blank=True, null=True)
    image_4 = models.ImageField(upload_to='laptops/alternate/', blank=True, null=True)
    
    # Ratings & Reviews
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.0)
    review_count = models.IntegerField(default=0)
    
    # Wishlist
    wishlist = models.ManyToManyField(User, related_name='wishlist_items', blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['price']),
            models.Index(fields=['brand']),
            models.Index(fields=['category']),
        ]
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        
        # Generate SKU if not provided
        if not self.sku:
            # We'll update this after save
            pass
        
        super().save(*args, **kwargs)
        
        # Now we have an ID, we can generate SKU
        if not self.sku or self.sku == '':
            self.sku = f"LAP-{self.brand.name[:3].upper()}-{self.id:04d}"
            # Save again without triggering save() recursion
            super().save(update_fields=['sku'])
    
    def __str__(self):
        return self.name
    
    # Properties for easy access
    @property
    def current_price(self):
        """Returns the current price (discount price if available, otherwise regular price)"""
        return self.discount_price if self.discount_price else self.price
    
    @property
    def discount_percentage(self):
        """Calculate discount percentage if discount price exists"""
        if self.discount_price and self.price:
            discount = ((self.price - self.discount_price) / self.price) * 100
            return int(discount)
        return 0
    
    @property
    def in_stock(self):
        """Check if product is in stock"""
        return self.stock > 0
    
    @property
    def stock_status(self):
        """Get stock status text"""
        if self.stock > 10:
            return "In Stock"
        elif self.stock > 0:
            return f"Only {self.stock} left"
        else:
            return "Out of Stock"
    
    @property
    def display_storage(self):
        """Get human readable storage"""
        return dict(self.STORAGE_CHOICES).get(self.storage, self.storage)
    
    @property
    def display_ram(self):
        """Get human readable RAM"""
        return dict(self.RAM_CHOICES).get(self.ram, f"{self.ram}GB")
    
    @property
    def display_processor(self):
        """Get human readable processor"""
        return dict(self.PROCESSOR_CHOICES).get(self.processor, self.processor)
    
    @property
    def display_os(self):
        """Get human readable OS"""
        return dict(self.OS_CHOICES).get(self.operating_system, self.operating_system)
    
    @property
    def features_list(self):
        """Convert features text to list"""
        if self.features:
            return [feature.strip() for feature in self.features.split('\n') if feature.strip()]
        return []
    
    def get_absolute_url(self):
        """Get absolute URL for the laptop"""
        return reverse('store:laptop_detail', args=[self.id])
    
    def add_to_wishlist(self, user):
        """Add laptop to user's wishlist"""
        if not self.wishlist.filter(id=user.id).exists():
            self.wishlist.add(user)
            return True
        return False
    
    def remove_from_wishlist(self, user):
        """Remove laptop from user's wishlist"""
        if self.wishlist.filter(id=user.id).exists():
            self.wishlist.remove(user)
            return True
        return False


class LaptopImage(models.Model):
    """Additional images for laptops"""
    laptop = models.ForeignKey(Laptop, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='laptops/gallery/')
    caption = models.CharField(max_length=100, blank=True)
    is_primary = models.BooleanField(default=False)
    order = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['order', '-is_primary']
    
    def __str__(self):
        return f"{self.laptop.name} - Image {self.order}"


class Review(models.Model):
    """Customer reviews for laptops"""
    RATING_CHOICES = [
        (1, '1 Star'),
        (2, '2 Stars'),
        (3, '3 Stars'),
        (4, '4 Stars'),
        (5, '5 Stars'),
    ]
    
    laptop = models.ForeignKey(Laptop, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(choices=RATING_CHOICES)
    title = models.CharField(max_length=200)
    comment = models.TextField()
    pros = models.TextField(blank=True, help_text="Pros (one per line)")
    cons = models.TextField(blank=True, help_text="Cons (one per line)")
    is_verified = models.BooleanField(default=False)
    is_helpful = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        unique_together = ['laptop', 'user']
    
    def __str__(self):
        return f"{self.laptop.name} - {self.user.username} - {self.rating} Stars"
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update laptop's average rating
        self.update_laptop_rating()
    
    def update_laptop_rating(self):
        """Update the laptop's average rating"""
        reviews = self.laptop.reviews.all()
        if reviews:
            avg_rating = sum(review.rating for review in reviews) / reviews.count()
            self.laptop.average_rating = round(avg_rating, 2)
            self.laptop.review_count = reviews.count()
            self.laptop.save()


class Specification(models.Model):
    """Additional specifications for laptops"""
    laptop = models.ForeignKey(Laptop, on_delete=models.CASCADE, related_name='specifications')
    key = models.CharField(max_length=100)
    value = models.CharField(max_length=200)
    order = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return f"{self.laptop.name} - {self.key}"


# Signal to update laptop rating when a review is deleted
@receiver(post_delete, sender=Review)
def update_rating_on_delete(sender, instance, **kwargs):
    """Update laptop rating when a review is deleted"""
    instance.update_laptop_rating()
    # Add to store/models.py (at the end)

class Cart(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='cart')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Cart for {self.user.username}"
    
    @property
    def total_items(self):
        return self.items.count()
    
    @property
    def subtotal(self):
        return sum(item.total for item in self.items.all())


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    laptop = models.ForeignKey(Laptop, on_delete=models.CASCADE, related_name='cart_items')
    quantity = models.IntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['cart', 'laptop']
    
    def __str__(self):
        return f"{self.quantity} x {self.laptop.name}"
    
    @property
    def total(self):
        return self.quantity * self.laptop.current_price