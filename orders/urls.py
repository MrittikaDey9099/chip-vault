# orders/urls.py - FIXED VERSION
from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    # Order views
    path('create/', views.create_order, name='create_order'),
    path('checkout/', views.checkout, name='checkout'),
    path('simple-checkout/', views.simple_checkout, name='simple_checkout'),
    path('test-checkout/', views.test_checkout, name='test_checkout'),
    path('debug-checkout/', views.debug_checkout, name='debug_checkout'),
    path('list/', views.order_list, name='list'),
    path('direct-test/', views.direct_test, name='direct_test'),
    
    # Specific order views
    path('<int:order_id>/', views.order_detail, name='detail'),
    path('<int:order_id>/cancel/', views.cancel_order, name='cancel_order'),
    
    # Payment views - CRITICAL: These must exist in views.py
    path('<int:order_id>/payment/', views.process_payment, name='process_payment'),
    path('<int:order_id>/payment/initiate/', views.initiate_payment, name='initiate_payment'),
    
    # Payment callback views
    path('payment/success/', views.payment_success, name='payment_success'),
    path('payment/fail/', views.payment_fail, name='payment_fail'),
    path('payment/cancel/', views.payment_cancel, name='payment_cancel'),
    path('payment/ipn/', views.payment_ipn, name='payment_ipn'),
    # Add this line to urlpatterns in orders/urls.py
path('<int:order_id>/payment/manual/', views.process_manual_payment, name='process_manual_payment'),
]