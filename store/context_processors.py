# store/context_processors.py
from .models import Category, Brand, Laptop
from cart.models import Cart, CartItem

def categories_context(request):
    """Add categories, brands, and other shop data to all templates"""
    try:
        categories = Category.objects.all()
        all_brands = Brand.objects.all()
        top_brands = Brand.objects.all()[:8]
        new_arrivals_count = Laptop.objects.order_by('-created_at')[:5].count()
    except:
        # Return empty values if database tables don't exist yet
        categories = []
        all_brands = []
        top_brands = []
        new_arrivals_count = 0
    
    return {
        'categories': categories,
        'all_brands': all_brands,
        'top_brands': top_brands,
        'new_arrivals_count': new_arrivals_count,
    }

def cart_items_count(request):
    """Return cart items count for authenticated users"""
    if request.user.is_authenticated:
        try:
            cart = Cart.objects.get(user=request.user)
            return {'cart_items_count': cart.items.count()}
        except Cart.DoesNotExist:
            return {'cart_items_count': 0}
        except:
            return {'cart_items_count': 0}
    return {'cart_items_count': 0}