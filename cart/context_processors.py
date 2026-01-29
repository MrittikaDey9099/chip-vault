# cart/context_processors.py
from decimal import Decimal
from django.conf import settings

def cart_context(request):  # ← Renamed from 'cart' to 'cart_context'
    """
    Context processor for cart data
    """
    context = {
        'cart': {},
        'cart_items': [],
        'cart_items_count': 0,
        'cart_total': Decimal('0.00'),
        'cart_subtotal': Decimal('0.00'),
        'empty_cart': True,
    }
    
    if not hasattr(request, 'session'):
        return context
    
    # Get cart from session
    cart_data = request.session.get('cart', {})
    
    if not cart_data:
        return context
    
    # Process cart items
    items = []
    total_items = 0
    subtotal = Decimal('0.00')
    
    for item_id, item_info in cart_data.items():
        if isinstance(item_info, dict):
            quantity = item_info.get('quantity', 1)
            price_str = item_info.get('price', '0.00')
        else:
            quantity = item_info
            price_str = '0.00'
        
        try:
            price = Decimal(str(price_str))
        except:
            price = Decimal('0.00')
        
        item_total = price * quantity
        
        items.append({
            'id': item_id,
            'quantity': quantity,
            'price': price,
            'total': item_total,
        })
        
        total_items += quantity
        subtotal += item_total
    
    # Update context
    context.update({
        'cart': cart_data,
        'cart_items': items,
        'cart_items_count': total_items,
        'cart_subtotal': subtotal,
        'cart_total': subtotal,
        'empty_cart': total_items == 0,
    })
    
    return context