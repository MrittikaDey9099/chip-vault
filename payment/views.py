# payment/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.conf import settings
from django.urls import reverse
import uuid
import json
from decimal import Decimal

# Import SSLCommerz
from .sslcommerz import SSLCommerzPayment, get_sslcommerz

# Import order models if needed
try:
    from orders.models import Order
    ORDERS_APP_AVAILABLE = True
except ImportError:
    ORDERS_APP_AVAILABLE = False
    print("Orders app not available")

@login_required
def initiate_payment(request, order_id=None):
    """Initiate SSLCommerz payment for an order"""
    try:
        if not ORDERS_APP_AVAILABLE:
            messages.error(request, "Orders app is not available.")
            return redirect('home')
        
        # Get order
        order = get_object_or_404(Order, id=order_id, customer__user=request.user)
        
        # Check if already paid
        if order.payment_status == 'paid':
            messages.info(request, "This order is already paid.")
            return redirect('orders:detail', order_id=order.id)
        
        # Create transaction ID
        tran_id = str(uuid.uuid4())
        
        # Build callback URLs
        base_url = request.build_absolute_uri('/')[:-1]  # Remove trailing slash
        
        order_data = {
            'total_amount': float(order.total),
            'currency': 'BDT',
            'tran_id': tran_id,
            'success_url': f"{base_url}/payment/success/?tran_id={tran_id}",
            'fail_url': f"{base_url}/payment/fail/?tran_id={tran_id}",
            'cancel_url': f"{base_url}/payment/cancel/?tran_id={tran_id}",
            'ipn_url': f"{base_url}/payment/ipn/",
            'cus_name': order.customer.user.get_full_name() or order.customer.user.username,
            'cus_email': order.customer.user.email,
            'cus_add1': order.customer.address or 'N/A',
            'cus_city': 'Dhaka',
            'cus_postcode': '1200',
            'cus_country': 'Bangladesh',
            'cus_phone': order.customer.phone or 'N/A',
            'shipping_method': 'YES',
            'num_of_item': order.items.count(),
            'product_name': f'Order #{order.id} - The Chip Vault',
            'product_category': 'Electronics',
            'product_profile': 'general',
            'order_id': str(order.id),
            'user_id': str(request.user.id),
            'customer_email': order.customer.user.email,
            'customer_phone': order.customer.phone or '',
        }
        
        # Initialize SSLCommerz
        sslcz = get_sslcommerz()
        
        # Create payment session
        response = sslcz.create_payment_session(order_data)
        
        if response.get('status') == 'SUCCESS':
            # Save transaction ID to order
            order.transaction_id = tran_id
            order.save()
            
            # Redirect to SSLCommerz payment page
            gateway_url = response.get('GatewayPageURL')
            if gateway_url:
                return redirect(gateway_url)
            else:
                messages.error(request, "No payment gateway URL received.")
                return redirect('orders:detail', order_id=order.id)
        else:
            error_msg = response.get('failedreason', 'Payment initialization failed')
            messages.error(request, f"SSLCommerz Error: {error_msg}")
            return redirect('orders:detail', order_id=order.id)
            
    except Exception as e:
        print(f"Payment initiation error: {e}")
        messages.error(request, "Error initiating payment.")
        if order_id:
            return redirect('orders:detail', order_id=order_id)
        return redirect('home')

@login_required
def payment_success(request):
    """Handle successful payment return from SSLCommerz"""
    try:
        tran_id = request.GET.get('tran_id')
        
        if not tran_id:
            messages.error(request, "Invalid transaction.")
            return redirect('orders:list')
        
        # Find order by transaction ID
        if not ORDERS_APP_AVAILABLE:
            messages.error(request, "Orders app not available.")
            return redirect('home')
        
        order = Order.objects.get(transaction_id=tran_id, customer__user=request.user)
        
        # Validate payment with SSLCommerz
        sslcz = get_sslcommerz()
        validation_response = sslcz.transaction_query(tran_id)
        
        if validation_response.get('status') == 'VALID':
            # Payment verified
            order.payment_status = 'paid'
            order.status = 'processing'
            order.payment_date = timezone.now()
            order.save()
            
            # Clear cart if exists
            try:
                from cart.models import Cart
                cart = Cart.objects.filter(user=request.user).first()
                if cart:
                    cart.items.all().delete()
            except:
                pass
            
            messages.success(request, f"✅ Payment successful! Order #{order.id} is now processing.")
        else:
            # Payment verification failed
            messages.warning(request, "Payment verification pending. We'll notify you once confirmed.")
        
        return redirect('orders:detail', order_id=order.id)
        
    except Order.DoesNotExist:
        messages.error(request, "Order not found.")
        return redirect('orders:list')
    except Exception as e:
        print(f"Payment success error: {e}")
        messages.error(request, "Error processing payment.")
        return redirect('orders:list')

@login_required
def payment_fail(request):
    """Handle failed payment return from SSLCommerz"""
    try:
        tran_id = request.GET.get('tran_id')
        
        if tran_id and ORDERS_APP_AVAILABLE:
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
    except Exception as e:
        print(f"Payment fail error: {e}")
        messages.error(request, "Error processing payment failure.")
        return redirect('orders:list')

@login_required
def payment_cancel(request):
    """Handle cancelled payment return from SSLCommerz"""
    try:
        tran_id = request.GET.get('tran_id')
        
        if tran_id and ORDERS_APP_AVAILABLE:
            order = Order.objects.get(transaction_id=tran_id, customer__user=request.user)
            messages.info(request, f"Payment cancelled for Order #{order.id}.")
            return redirect('orders:detail', order_id=order.id)
        else:
            messages.info(request, "Payment cancelled.")
            return redirect('orders:list')
            
    except Order.DoesNotExist:
        messages.error(request, "Order not found.")
        return redirect('orders:list')
    except Exception as e:
        print(f"Payment cancel error: {e}")
        messages.error(request, "Error processing payment cancellation.")
        return redirect('orders:list')

def payment_ipn(request):
    """Handle Instant Payment Notification from SSLCommerz"""
    try:
        if request.method == 'POST':
            data = request.POST.dict()
            
            # Log IPN data
            print(f"IPN Received: {json.dumps(data, indent=2)}")
            
            tran_id = data.get('tran_id', '')
            status = data.get('status', '').lower()
            
            if tran_id and ORDERS_APP_AVAILABLE:
                try:
                    order = Order.objects.get(transaction_id=tran_id)
                    
                    if status == 'valid':
                        order.payment_status = 'paid'
                        order.status = 'processing'
                        order.payment_date = timezone.now()
                        order.save()
                        
                        # Clear cart
                        try:
                            from cart.models import Cart
                            cart = Cart.objects.filter(user=order.customer.user).first()
                            if cart:
                                cart.items.all().delete()
                        except:
                            pass
                            
                    elif status == 'failed':
                        order.payment_status = 'failed'
                        order.save()
                        
                    elif status == 'cancelled':
                        order.payment_status = 'pending'
                        order.save()
                    
                    return HttpResponse("IPN processed successfully", status=200)
                    
                except Order.DoesNotExist:
                    return HttpResponse("Order not found", status=404)
            
            return HttpResponse("Invalid IPN data", status=400)
                
        return HttpResponse("Invalid request method", status=400)
        
    except Exception as e:
        print(f"IPN error: {e}")
        return HttpResponse("Server error", status=500)

@login_required
def payment_status(request, tran_id):
    """Check payment status"""
    try:
        sslcz = get_sslcommerz()
        status = sslcz.transaction_query(tran_id)
        
        return JsonResponse(status)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

# Demo payment views for testing
@login_required
def demo_payment(request, order_id):
    """Demo payment page for testing"""
    if not ORDERS_APP_AVAILABLE:
        messages.error(request, "Orders app not available.")
        return redirect('home')
    
    order = get_object_or_404(Order, id=order_id, customer__user=request.user)
    
    context = {
        'order': order,
        'demo_mode': True,
    }
    
    return render(request, 'payment/demo_payment.html', context)

@login_required
def process_demo_payment(request, order_id):
    """Process demo payment (for testing)"""
    if request.method != 'POST':
        return redirect('payment:demo_payment', order_id=order_id)
    
    if not ORDERS_APP_AVAILABLE:
        messages.error(request, "Orders app not available.")
        return redirect('home')
    
    order = get_object_or_404(Order, id=order_id, customer__user=request.user)
    
    payment_status = request.POST.get('payment_status', 'success')
    
    if payment_status == 'success':
        order.payment_status = 'paid'
        order.status = 'processing'
        order.payment_date = timezone.now()
        order.save()
        
        messages.success(request, f"✅ Demo payment successful! Order #{order.id} is now processing.")
    elif payment_status == 'cod':
        order.payment_status = 'pending'
        order.status = 'processing'
        order.save()
        messages.success(request, f"✅ Order #{order.id} placed! Pay on delivery.")
    elif payment_status == 'fail':
        order.payment_status = 'failed'
        order.save()
        messages.error(request, f"❌ Demo payment failed for Order #{order.id}.")
    
    return redirect('orders:detail', order_id=order.id)