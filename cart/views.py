# cart/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
from django.views.decorators.http import require_POST
from decimal import Decimal  # IMPORTANT: Add this import
from store.models import Laptop
from .models import Cart, CartItem

@login_required
def cart_detail(request):
    """View the shopping cart - FIXED VERSION"""
    try:
        cart = Cart.objects.filter(user=request.user).first()
        
        if not cart:
            cart = Cart.objects.create(user=request.user)
        
        cart_items = CartItem.objects.filter(cart=cart).select_related('laptop', 'laptop__brand')
        
        # Calculate totals - FIXED: Use Decimal properly
        cart_total = Decimal('0.00')
        cart_items_count = 0
        
        for item in cart_items:
            # Calculate item total - Handle Decimal properly
            if item.laptop.discount_price:
                item_price = item.laptop.discount_price
            else:
                item_price = item.laptop.price
            
            # Convert quantity to Decimal for multiplication
            item_total = item_price * Decimal(item.quantity)
            cart_total += item_total
            cart_items_count += item.quantity
        
        # Calculate tax and shipping - Use Decimal
        tax_rate = Decimal('0.10')  # 10% tax
        cart_tax = cart_total * tax_rate
        
        # Free shipping over $500
        free_shipping_threshold = Decimal('500.00')
        if cart_total > free_shipping_threshold:
            shipping = Decimal('0.00')
        else:
            shipping = Decimal('10.00')
        
        grand_total = cart_total + cart_tax + shipping
        
        context = {
            'cart': cart,
            'cart_items': cart_items,
            'cart_total': cart_total,
            'cart_tax': cart_tax,
            'shipping': shipping,
            'grand_total': grand_total,
            'cart_count': cart_items_count,
        }
        
        return render(request, 'cart/cart_detail.html', context)
        
    except Exception as e:
        print(f"Cart detail error: {e}")
        messages.error(request, "Error loading cart")
        # Return empty cart with Decimal zeros
        return render(request, 'cart/cart_detail.html', {
            'cart_items': [],
            'cart_total': Decimal('0.00'),
            'cart_tax': Decimal('0.00'),
            'shipping': Decimal('0.00'),
            'grand_total': Decimal('0.00'),
            'cart_count': 0,
        })

@login_required
@require_POST
def add_to_cart(request, laptop_id):
    """Add item to cart"""
    try:
        laptop = get_object_or_404(Laptop, id=laptop_id)
        cart, created = Cart.objects.get_or_create(user=request.user)
        
        # Get quantity from request
        quantity = int(request.POST.get('quantity', 1))
        
        # Check stock availability
        if laptop.stock < quantity:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': f"Only {laptop.stock} units available in stock"
                }, status=400)
            else:
                messages.error(request, f"Only {laptop.stock} units available in stock")
                return redirect('store:laptop_detail', pk=laptop_id)
        
        # Check if item already exists in cart
        cart_item, item_created = CartItem.objects.get_or_create(
            cart=cart,
            laptop=laptop,
            defaults={'quantity': quantity}
        )
        
        if not item_created:
            # Update quantity if item already exists
            cart_item.quantity += quantity
            cart_item.save()
            message = f"Updated {laptop.name} quantity in cart"
        else:
            message = f"Added {laptop.name} to cart"
        
        # Calculate updated totals
        cart_items = CartItem.objects.filter(cart=cart)
        cart_items_count = sum(item.quantity for item in cart_items)
        
        # Calculate cart total properly with Decimal
        cart_total = Decimal('0.00')
        for item in cart_items:
            if item.laptop.discount_price:
                item_price = item.laptop.discount_price
            else:
                item_price = item.laptop.price
            cart_total += item_price * Decimal(item.quantity)
        
        messages.success(request, message)
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'cart_count': cart_items_count,
                'cart_total': float(cart_total),  # Convert to float for JSON
                'message': message
            })
        
        # Redirect to where they came from or cart
        next_url = request.POST.get('next', 'cart:cart_detail')
        return redirect(next_url)
        
    except Exception as e:
        print(f"Add to cart error: {e}")
        messages.error(request, "Error adding item to cart")
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': "Error adding item to cart"
            })
        
        return redirect('store:laptop_detail', pk=laptop_id)

@login_required
def remove_from_cart(request, item_id):
    """Remove item from cart"""
    try:
        cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
        product_name = cart_item.laptop.name
        cart_item.delete()
        
        messages.success(request, f"Removed {product_name} from cart")
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f"Removed {product_name} from cart"
            })
        
        return redirect('cart:cart_detail')
        
    except Exception as e:
        print(f"Remove from cart error: {e}")
        messages.error(request, "Error removing item from cart")
        return redirect('cart:cart_detail')

@login_required
@require_POST
def update_cart(request, item_id):
    """Update cart item quantity"""
    try:
        cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
        quantity = int(request.POST.get('quantity', 1))
        
        # Validate quantity
        if quantity < 0:
            quantity = 0
        
        if quantity > 0:
            # Check stock
            if quantity > cart_item.laptop.stock:
                messages.error(request, f"Only {cart_item.laptop.stock} units available")
                return redirect('cart:cart_detail')
            
            cart_item.quantity = quantity
            cart_item.save()
            messages.success(request, "Cart updated")
        else:
            cart_item.delete()
            messages.success(request, "Item removed from cart")
        
        return redirect('cart:cart_detail')
        
    except Exception as e:
        print(f"Update cart error: {e}")
        messages.error(request, "Error updating cart")
        return redirect('cart:cart_detail')

@login_required
def clear_cart(request):
    """Clear all items from cart"""
    try:
        cart = get_object_or_404(Cart, user=request.user)
        items_count = sum(item.quantity for item in cart.items.all())
        cart.items.all().delete()
        
        messages.success(request, f"Cleared {items_count} items from cart")
        return redirect('cart:cart_detail')
        
    except Exception as e:
        print(f"Clear cart error: {e}")
        messages.error(request, "Error clearing cart")
        return redirect('cart:cart_detail')

# AJAX view for cart count
def cart_count(request):
    try:
        if request.user.is_authenticated:
            cart, created = Cart.objects.get_or_create(user=request.user)
            count = sum(item.quantity for item in cart.items.all())
        else:
            count = 0
        
        return JsonResponse({'count': count})
    except:
        return JsonResponse({'count': 0})