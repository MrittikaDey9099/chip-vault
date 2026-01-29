# orders/views.py - COMPLETE WORKING VERSION
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse
from django.utils import timezone
from django.conf import settings
from django.urls import reverse
from decimal import Decimal
import uuid
import requests
import json
import traceback
from .models import Order, OrderItem
from store.models import Laptop
from cart.models import Cart, CartItem
from accounts.models import Customer

# SSLCommerz is always available since we're using direct API calls
SSLCOMMERZ_AVAILABLE = True

# ==================== DEBUGGING ====================
print("DEBUG: Loading orders/views.py successfully...")

# ==================== SSLCOMMERZ HELPER FUNCTIONS ====================
def create_sslcommerz_session(post_data):
    """Create SSLCommerz session using direct API"""
    store_id = getattr(settings, 'SSLCOMMERZ_STORE_ID', 'testbox')
    store_passwd = getattr(settings, 'SSLCOMMERZ_STORE_PASSWORD', 'qwerty')
    is_sandbox = getattr(settings, 'SSLCOMMERZ_IS_SANDBOX', True)
    
    if is_sandbox:
        base_url = "https://sandbox.sslcommerz.com"
    else:
        base_url = "https://securepay.sslcommerz.com"
    
    # Prepare API parameters
    params = {
        'store_id': store_id,
        'store_passwd': store_passwd,
        'total_amount': str(post_data.get('total_amount', 0)),
        'currency': 'BDT',
        'tran_id': post_data.get('tran_id', ''),
        'success_url': post_data.get('success_url', ''),
        'fail_url': post_data.get('fail_url', ''),
        'cancel_url': post_data.get('cancel_url', ''),
        'cus_name': post_data.get('cus_name', ''),
        'cus_email': post_data.get('cus_email', ''),
        'cus_phone': post_data.get('cus_phone', ''),
        'cus_add1': post_data.get('cus_add1', 'N/A'),
        'cus_city': 'Dhaka',
        'cus_country': 'Bangladesh',
        'shipping_method': 'YES',
        'num_of_item': post_data.get('num_of_item', 1),
        'product_name': post_data.get('product_name', 'Order'),
        'product_category': 'General',
        'product_profile': 'general',
    }
    
    try:
        response = requests.post(
            f"{base_url}/gwprocess/v4/api.php",
            data=params,
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return {'status': 'FAILED', 'failedreason': f'HTTP Error {response.status_code}'}
            
    except requests.exceptions.RequestException as e:
        return {'status': 'FAILED', 'failedreason': f'Connection error: {str(e)}'}

def validate_sslcommerz_payment(val_id):
    """Validate payment with SSLCommerz"""
    store_id = getattr(settings, 'SSLCOMMERZ_STORE_ID', 'testbox')
    store_passwd = getattr(settings, 'SSLCOMMERZ_STORE_PASSWORD', 'qwerty')
    is_sandbox = getattr(settings, 'SSLCOMMERZ_IS_SANDBOX', True)
    
    if is_sandbox:
        base_url = "https://sandbox.sslcommerz.com"
    else:
        base_url = "https://securepay.sslcommerz.com"
    
    params = {
        'val_id': val_id,
        'store_id': store_id,
        'store_passwd': store_passwd,
        'format': 'json'
    }
    
    try:
        response = requests.get(
            f"{base_url}/validator/api/validationserverAPI.php",
            params=params,
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return None
            
    except requests.exceptions.RequestException:
        return None

# ==================== PAYMENT VIEWS ====================
@login_required
def process_payment(request, order_id):
    """Show payment page with payment method options"""
    print(f"DEBUG [process_payment]: Loading payment page for order #{order_id}")
    
    try:
        customer = Customer.objects.get(user=request.user)
        order = get_object_or_404(Order, id=order_id, customer=customer)
        
        # Check if order is already paid
        if order.payment_status == 'paid':
            messages.info(request, "This order is already paid.")
            return redirect('orders:detail', order_id=order.id)
        
        context = {
            'order': order,
            'sslcommerz_available': SSLCOMMERZ_AVAILABLE,
            'is_sandbox': getattr(settings, 'SSLCOMMERZ_IS_SANDBOX', True),
        }
        
        return render(request, 'orders/process_payment.html', context)
        
    except Customer.DoesNotExist:
        messages.error(request, "Customer profile not found.")
        return redirect('orders:list')
    except Exception as e:
        print(f"Error in process_payment: {e}")
        messages.error(request, "Error loading payment page.")
        return redirect('orders:list')

@login_required
def initiate_payment(request, order_id):
    """Initiate payment with SSLCommerz using direct API"""
    print(f"DEBUG [initiate_payment]: Starting payment for order #{order_id}")
    
    try:
        customer = Customer.objects.get(user=request.user)
        order = get_object_or_404(Order, id=order_id, customer=customer)
        
        # Check if order is already paid
        if order.payment_status == 'paid':
            messages.info(request, "This order is already paid.")
            return redirect('orders:detail', order_id=order.id)
        
        # Create unique transaction ID
        transaction_id = f"TXN{order.id}{uuid.uuid4().hex[:8]}".upper()
        
        # Prepare payment data
        post_data = {
            'total_amount': float(order.total),
            'tran_id': transaction_id,
            'success_url': request.build_absolute_uri(reverse('orders:payment_success')),
            'fail_url': request.build_absolute_uri(reverse('orders:payment_fail')),
            'cancel_url': request.build_absolute_uri(reverse('orders:payment_cancel')),
            'cus_name': customer.user.get_full_name() or customer.user.username,
            'cus_email': customer.user.email,
            'cus_phone': customer.phone or '01700000000',
            'cus_add1': customer.address or 'N/A',
            'num_of_item': order.items.count(),
            'product_name': f'Order #{order.id}',
        }
        
        print(f"DEBUG [initiate_payment]: Sending to SSLCommerz - Email: {customer.user.email}")
        
        # Create SSLCommerz session
        response = create_sslcommerz_session(post_data)
        
        if response.get('status') == 'SUCCESS':
            # Save transaction ID to order
            order.transaction_id = transaction_id
            order.save()
            
            # Redirect to SSLCommerz payment page
            gateway_url = response.get('GatewayPageURL')
            if gateway_url:
                print(f"DEBUG [initiate_payment]: Redirecting to SSLCommerz: {gateway_url}")
                return redirect(gateway_url)
            else:
                messages.error(request, "Payment gateway URL not received.")
                return redirect('orders:detail', order_id=order.id)
        else:
            error_reason = response.get('failedreason', 'Unknown error')
            print(f"DEBUG [initiate_payment]: SSLCommerz error: {error_reason}")
            messages.error(request, f"Payment initiation failed: {error_reason}")
            return redirect('orders:detail', order_id=order.id)
            
    except Exception as e:
        print(f"DEBUG [initiate_payment]: Error: {e}")
        traceback.print_exc()
        messages.error(request, "Error initiating payment.")
        return redirect('orders:detail', order_id=order_id)

@login_required
def payment_success(request):
    """Handle successful payment"""
    print("DEBUG [payment_success]: Handling payment success callback")
    
    try:
        # Get data from SSLCommerz response
        tran_id = request.GET.get('tran_id') or request.POST.get('tran_id', '')
        val_id = request.GET.get('val_id') or request.POST.get('val_id', '')
        
        print(f"DEBUG [payment_success]: Transaction ID: {tran_id}, Validation ID: {val_id}")
        
        if not tran_id:
            messages.error(request, "Invalid transaction.")
            return redirect('orders:list')
        
        # Find order by transaction ID
        order = Order.objects.get(transaction_id=tran_id, customer__user=request.user)
        
        # For sandbox testing (always mark as successful)
        is_sandbox = getattr(settings, 'SSLCOMMERZ_IS_SANDBOX', True)
        
        if is_sandbox:
            # Sandbox mode - mark as paid without validation
            order.payment_status = 'paid'
            order.status = 'processing'
            order.payment_date = timezone.now()
            order.save()
            
            # Clear cart if exists
            try:
                cart = Cart.objects.filter(user=request.user).first()
                if cart:
                    CartItem.objects.filter(cart=cart).delete()
                    print(f"DEBUG [payment_success]: Cleared cart for user {request.user}")
            except:
                pass
            
            messages.success(request, f"✅ Payment successful! Order #{order.id} is now processing.")
        else:
            # Production mode - validate payment
            if val_id:
                validation = validate_sslcommerz_payment(val_id)
                if validation and validation.get('status') == 'VALID':
                    order.payment_status = 'paid'
                    order.status = 'processing'
                    order.payment_date = timezone.now()
                    order.save()
                    messages.success(request, f"✅ Payment successful! Order #{order.id} is now processing.")
                else:
                    messages.warning(request, "Payment verification pending. We'll notify you once confirmed.")
            else:
                messages.warning(request, "Payment verification pending. We'll notify you once confirmed.")
        
        return redirect('orders:detail', order_id=order.id)
            
    except Order.DoesNotExist:
        messages.error(request, "Order not found.")
        return redirect('orders:list')
    except Exception as e:
        print(f"DEBUG [payment_success]: Error: {e}")
        traceback.print_exc()
        messages.error(request, "Error processing payment success.")
        return redirect('orders:list')

@login_required
def payment_fail(request):
    """Handle failed payment"""
    print("DEBUG [payment_fail]: Handling payment failure")
    
    try:
        tran_id = request.GET.get('tran_id', '')
        print(f"DEBUG [payment_fail]: Transaction ID: {tran_id}")
        
        if tran_id:
            order = Order.objects.get(transaction_id=tran_id, customer__user=request.user)
            order.payment_status = 'failed'
            order.save()
            messages.error(request, f"❌ Payment failed for Order #{order.id}. Please try again.")
            return redirect('orders:detail', order_id=order.id)
        else:
            messages.error(request, "Payment failed.")
            return redirect('orders:list')
            
    except Order.DoesNotExist:
        messages.error(request, "Order not found.")
        return redirect('orders:list')

@login_required
def payment_cancel(request):
    """Handle cancelled payment"""
    print("DEBUG [payment_cancel]: Handling payment cancellation")
    
    try:
        tran_id = request.GET.get('tran_id', '')
        print(f"DEBUG [payment_cancel]: Transaction ID: {tran_id}")
        
        if tran_id:
            order = Order.objects.get(transaction_id=tran_id, customer__user=request.user)
            messages.info(request, f"Payment cancelled for Order #{order.id}.")
            return redirect('orders:detail', order_id=order.id)
        else:
            messages.info(request, "Payment cancelled.")
            return redirect('orders:list')
            
    except Order.DoesNotExist:
        messages.error(request, "Order not found.")
        return redirect('orders:list')

def payment_ipn(request):
    """Handle Instant Payment Notification (IPN) from SSLCommerz"""
    print("DEBUG [payment_ipn]: Received IPN notification")
    
    try:
        if request.method == 'POST':
            data = request.POST
            tran_id = data.get('tran_id', '')
            print(f"DEBUG [payment_ipn]: Transaction ID: {tran_id}")
            
            if tran_id:
                order = Order.objects.filter(transaction_id=tran_id).first()
                if order:
                    # Update order based on payment status
                    status = data.get('status', '').lower()
                    print(f"DEBUG [payment_ipn]: Status: {status}")
                    
                    if status == 'valid':
                        order.payment_status = 'paid'
                        order.status = 'processing'
                        order.payment_date = timezone.now()
                        order.save()
                        print(f"DEBUG [payment_ipn]: Order #{order.id} marked as paid")
                        
                    elif status == 'failed':
                        order.payment_status = 'failed'
                        order.save()
                        print(f"DEBUG [payment_ipn]: Order #{order.id} marked as failed")
                        
                    elif status == 'cancelled':
                        order.payment_status = 'pending'
                        order.save()
                        print(f"DEBUG [payment_ipn]: Order #{order.id} marked as cancelled")
                        
                    return HttpResponse("IPN processed successfully", status=200)
                else:
                    print(f"DEBUG [payment_ipn]: Order not found for tran_id {tran_id}")
                    return HttpResponse("Order not found", status=404)
            else:
                print("DEBUG [payment_ipn]: No transaction ID in request")
                return HttpResponse("Invalid transaction", status=400)
                
        return HttpResponse("Invalid request", status=400)
        
    except Exception as e:
        print(f"DEBUG [payment_ipn]: Error: {e}")
        traceback.print_exc()
        return HttpResponse("Server error", status=500)

# ==================== MAIN CHECKOUT VIEW ====================
@login_required
def checkout(request):
    """Checkout page - review order before payment"""
    print("DEBUG [checkout]: Loading checkout page")
    
    try:
        # Get cart from database
        cart = Cart.objects.filter(user=request.user).first()
        
        if not cart:
            messages.warning(request, "Your cart is empty.")
            return redirect('cart:cart_detail')
        
        cart_items = CartItem.objects.filter(cart=cart).select_related('laptop', 'laptop__brand')
        
        if not cart_items:
            messages.warning(request, "Your cart is empty.")
            return redirect('cart:cart_detail')
        
        # Calculate totals using Decimal
        cart_total = Decimal('0.00')
        cart_items_list = []
        
        for item in cart_items:
            # Get price - try discount price first, then regular price
            if item.laptop.discount_price:
                price = item.laptop.discount_price
            else:
                price = item.laptop.price
            
            item_total = price * Decimal(item.quantity)
            cart_total += item_total
            
            cart_items_list.append({
                'laptop': item.laptop,
                'quantity': item.quantity,
                'price': price,
                'total': item_total
            })
        
        # Calculate totals
        shipping = Decimal('0.00') if cart_total >= Decimal('500.00') else Decimal('25.00')
        tax = cart_total * Decimal('0.10')
        grand_total = cart_total + shipping + tax
        
        context = {
            'cart_items': cart_items_list,
            'cart_total': cart_total,
            'shipping': shipping,
            'tax': tax,
            'grand_total': grand_total,
            'cart_count': cart_items.count(),
            'cart': cart,
            'sslcommerz_available': SSLCOMMERZ_AVAILABLE,
        }
        
        return render(request, 'orders/checkout.html', context)
        
    except Exception as e:
        print(f"DEBUG [checkout]: Error: {str(e)}")
        messages.error(request, f"Error loading checkout page: {str(e)}")
        return redirect('cart:cart_detail')

# ==================== SIMPLE CHECKOUT (ALWAYS WORKS) ====================
@login_required
def simple_checkout(request):
    """Simple checkout that always works - for testing"""
    print("DEBUG [simple_checkout]: Loading simple checkout")
    
    # Hardcoded test data
    try:
        test_laptop = Laptop.objects.first()
        
        if test_laptop:
            cart_items = [{
                'laptop': test_laptop,
                'quantity': 1,
                'price': float(test_laptop.discount_price) if test_laptop.discount_price else float(test_laptop.price),
                'total': float(test_laptop.discount_price) if test_laptop.discount_price else float(test_laptop.price)
            }]
            cart_total = float(test_laptop.discount_price) if test_laptop.discount_price else float(test_laptop.price)
            cart_count = 1
        else:
            cart_items = []
            cart_total = 0
            cart_count = 0
            messages.warning(request, "No laptops in database for testing.")
    except Exception as e:
        cart_items = []
        cart_total = 0
        cart_count = 0
    
    shipping = 0 if cart_total >= 500 else 25
    tax = cart_total * 0.10
    grand_total = cart_total + shipping + tax
    
    context = {
        'cart_items': cart_items,
        'cart_total': cart_total,
        'shipping': shipping,
        'tax': tax,
        'grand_total': grand_total,
        'cart_count': cart_count,
        'test_mode': True,
        'sslcommerz_available': SSLCOMMERZ_AVAILABLE,
    }
    
    return render(request, 'orders/checkout.html', context)

# ==================== TEST: ADD ITEM TO CART ====================
@login_required
def test_checkout(request):
    """Test view to manually add items to cart and test checkout"""
    print("DEBUG [test_checkout]: Adding test item to cart")
    
    # Get the first laptop from database to test
    try:
        test_laptop = Laptop.objects.first()
        
        if test_laptop:
            # Add test item to cart
            cart, created = Cart.objects.get_or_create(user=request.user)
            
            cart_item, item_created = CartItem.objects.get_or_create(
                cart=cart,
                laptop=test_laptop,
                defaults={'quantity': 1}
            )
            
            if not item_created:
                cart_item.quantity = 1
                cart_item.save()
            
            messages.success(request, f"✅ Added test item '{test_laptop.name}' to cart!")
        else:
            messages.warning(request, "No laptops found in database.")
            
    except Exception as e:
        messages.error(request, f"Error: {str(e)}")
    
    # Now redirect to checkout
    return redirect('orders:checkout')

# ==================== DEBUG: CHECK CART STATUS ====================
@login_required
def debug_checkout(request):
    """Debug view to see cart status"""
    print("DEBUG [debug_checkout]: Loading debug info")
    
    context = {}
    
    # Check cart status
    cart = Cart.objects.filter(user=request.user).first()
    context['has_cart'] = cart is not None
    
    if cart:
        cart_items = CartItem.objects.filter(cart=cart)
        context['cart_items_count'] = cart_items.count()
        context['cart_items_list'] = list(cart_items.values('id', 'laptop__name', 'quantity', 'laptop__price', 'laptop__discount_price'))
        
        # Calculate total
        cart_total = 0
        for item in cart_items:
            if item.laptop.discount_price:
                price = float(item.laptop.discount_price)
            else:
                price = float(item.laptop.price)
            cart_total += price * item.quantity
        
        context['cart_total'] = cart_total
    else:
        context['cart_items_count'] = 0
        context['cart_items_list'] = []
        context['cart_total'] = 0
    
    # User info
    context['user'] = request.user
    context['is_authenticated'] = request.user.is_authenticated
    context['sslcommerz_available'] = SSLCOMMERZ_AVAILABLE
    
    return render(request, 'orders/debug.html', context)

# ==================== ORDER LIST ====================
@login_required
def order_list(request):
    """Display list of orders for the current customer"""
    print("DEBUG [order_list]: Loading order list")
    
    try:
        customer = Customer.objects.get(user=request.user)
        orders = Order.objects.filter(customer=customer).order_by('-created_at')
    except Customer.DoesNotExist:
        orders = []
        messages.warning(request, "Customer profile not found.")
    
    return render(request, 'orders/order_list.html', {'orders': orders})

# ==================== ORDER DETAIL ====================
@login_required
def order_detail(request, order_id):
    """Display details of a specific order"""
    print(f"DEBUG [order_detail]: Loading order #{order_id}")
    
    try:
        customer = Customer.objects.get(user=request.user)
        order = get_object_or_404(Order, id=order_id, customer=customer)
    except Customer.DoesNotExist:
        messages.error(request, "Customer profile not found.")
        return redirect('orders:list')
    
    context = {
        'order': order,
        'sslcommerz_available': SSLCOMMERZ_AVAILABLE,
        'is_sandbox': getattr(settings, 'SSLCOMMERZ_IS_SANDBOX', True),
    }
    
    return render(request, 'orders/order_detail.html', context)

# ==================== CREATE ORDER ====================
@login_required
def create_order(request):
    """Create order from cart items"""
    print("DEBUG [create_order]: Creating order")
    
    if request.method != 'POST':
        return redirect('orders:checkout')
    
    try:
        # Get cart from database
        cart = Cart.objects.filter(user=request.user).first()
        
        if not cart:
            messages.error(request, "Cannot create order: Cart is empty.")
            return redirect('cart:cart_detail')
        
        cart_items = CartItem.objects.filter(cart=cart)
        
        if not cart_items:
            messages.error(request, "Cannot create order: Cart is empty.")
            return redirect('cart:cart_detail')
        
        # Get form data
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        address = request.POST.get('address', '').strip()
        city = request.POST.get('city', '').strip()
        state = request.POST.get('state', '').strip()
        zip_code = request.POST.get('zip_code', '').strip()
        phone = request.POST.get('phone', '').strip()
        payment_method = request.POST.get('payment_method', 'credit_card')
        
        # Validate required fields
        if not all([first_name, last_name, email, address, city, state, zip_code, phone]):
            messages.error(request, "Please fill in all required fields.")
            return redirect('orders:checkout')
        
        # Calculate totals from cart items
        cart_total = Decimal('0.00')
        for item in cart_items:
            if item.laptop.discount_price:
                price = item.laptop.discount_price
            else:
                price = item.laptop.price
            cart_total += price * Decimal(item.quantity)
        
        shipping = Decimal('0.00') if cart_total >= Decimal('500.00') else Decimal('25.00')
        tax = cart_total * Decimal('0.10')
        grand_total = cart_total + shipping + tax
        
        # Get or create customer
        customer, created = Customer.objects.get_or_create(
            user=request.user,
            defaults={
                'phone': phone,
                'address': address,
            }
        )
        
        # Update customer info
        customer.phone = phone
        customer.address = f"{address}, {city}, {state} {zip_code}"
        customer.save()
        
        # Create the order
        order = Order.objects.create(
            customer=customer,
            total=grand_total,
            status='pending',
            payment_status='pending',
            shipping_address=f"{address}, {city}, {state} {zip_code}",
        )
        
        # Create order items from cart items
        for cart_item in cart_items:
            # Get price for order item
            if cart_item.laptop.discount_price:
                price = cart_item.laptop.discount_price
            else:
                price = cart_item.laptop.price
            
            OrderItem.objects.create(
                order=order,
                laptop=cart_item.laptop,
                quantity=cart_item.quantity,
                price=price
            )
        
        # Clear the cart after successful order creation
        cart_items.delete()
        
        messages.success(request, f"✅ Order #{order.id} created successfully!")
        
        # Redirect based on payment method
        if payment_method in ['credit_card', 'debit_card', 'mobile_banking'] and SSLCOMMERZ_AVAILABLE:
            return redirect('orders:initiate_payment', order_id=order.id)
        elif payment_method == 'cod':
            # For Cash on Delivery
            order.status = 'processing'
            order.save()
            messages.success(request, f"Order #{order.id} placed successfully! Pay on delivery.")
            return redirect('orders:detail', order_id=order.id)
        else:
            return redirect('orders:detail', order_id=order.id)
        
    except Exception as e:
        print(f"DEBUG [create_order]: Error: {str(e)}")
        messages.error(request, f"Error creating order: {str(e)}")
        return redirect('orders:checkout')

# ==================== CANCEL ORDER ====================
@login_required
def cancel_order(request, order_id):
    """Cancel a pending order"""
    print(f"DEBUG [cancel_order]: Cancelling order #{order_id}")
    
    try:
        customer = Customer.objects.get(user=request.user)
        order = get_object_or_404(Order, id=order_id, customer=customer)
        
        if order.status == 'pending':
            order.status = 'cancelled'
            order.save()
            messages.success(request, f"Order #{order.id} has been cancelled.")
        else:
            messages.warning(request, f"Only pending orders can be cancelled.")
        
        return redirect('orders:detail', order_id=order.id)
        
    except Customer.DoesNotExist:
        messages.error(request, "Customer profile not found.")
        return redirect('orders:list')

# ==================== DIRECT TEST VIEW ====================
def direct_test(request):
    """Direct test view that doesn't require login"""
    print("DEBUG [direct_test]: Loading test links page")
    return render(request, 'orders/test_links.html', {
        'message': 'Test Links Page',
        'user': request.user,
        'sslcommerz_available': SSLCOMMERZ_AVAILABLE,
    })

# ==================== DIAGNOSE EMAIL (FOR DEBUGGING) ====================
def diagnose_email(request):
    """Debug view to diagnose email issues"""
    print("DEBUG [diagnose_email]: Loading email diagnosis page")
    
    context = {}
    
    if request.user.is_authenticated:
        context['user_email'] = request.user.email
        context['has_email'] = bool(request.user.email)
        
        try:
            customer = Customer.objects.get(user=request.user)
            context['customer_email'] = getattr(customer, 'email', None)
            context['customer_phone'] = customer.phone
            context['customer_address'] = customer.address
        except Customer.DoesNotExist:
            context['customer_exists'] = False
    
    context['sslcommerz_store_id'] = getattr(settings, 'SSLCOMMERZ_STORE_ID', 'Not set')
    context['sslcommerz_sandbox'] = getattr(settings, 'SSLCOMMERZ_IS_SANDBOX', True)
    
    return render(request, 'orders/diagnose_email.html', context)

# ==================== PROCESS MANUAL PAYMENT ====================
@login_required
def process_manual_payment(request, order_id):
    """Process manual payment methods (COD, Bank Transfer) - FORM SUBMISSION"""
    print(f"DEBUG [process_manual_payment]: Processing manual payment for order #{order_id}")
    
    if request.method != 'POST':
        return redirect('orders:detail', order_id=order_id)
    
    try:
        customer = Customer.objects.get(user=request.user)
        order = get_object_or_404(Order, id=order_id, customer=customer)
        
        payment_method = request.POST.get('payment_method', 'cod')
        
        if payment_method == 'cod':
            # Cash on Delivery
            order.payment_status = 'pending'
            order.status = 'processing'
            try:
                order.payment_method = 'cod'
            except:
                pass
            order.save()
            
            messages.success(request, f"✅ Order #{order.id} placed successfully! Pay ${order.total} when delivered.")
            
        elif payment_method == 'bank_transfer':
            # Bank Transfer
            order.payment_status = 'pending'
            order.status = 'processing'
            try:
                order.payment_method = 'bank_transfer'
            except:
                pass
            order.save()
            
            messages.success(request, f"✅ Order #{order.id} marked for bank transfer. Please complete your payment.")
            
        else:
            messages.error(request, "Invalid payment method.")
            
        return redirect('orders:detail', order_id=order.id)
        
    except Exception as e:
        print(f"DEBUG [process_manual_payment]: Error: {e}")
        messages.error(request, "Error processing payment.")
        return redirect('orders:detail', order_id=order_id)