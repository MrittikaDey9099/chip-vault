# payment/urls.py
from django.urls import path
from . import views

app_name = 'payment'

urlpatterns = [
    # SSLCommerz payment URLs
    path('initiate/<int:order_id>/', views.initiate_payment, name='initiate'),
    path('success/', views.payment_success, name='success'),
    path('fail/', views.payment_fail, name='fail'),
    path('cancel/', views.payment_cancel, name='cancel'),
    path('ipn/', views.payment_ipn, name='ipn'),
    path('status/<str:tran_id>/', views.payment_status, name='status'),
    
    # Demo/testing URLs
    path('demo/<int:order_id>/', views.demo_payment, name='demo'),
    path('demo/process/<int:order_id>/', views.process_demo_payment, name='process_demo'),
]