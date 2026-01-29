# store/urls.py
from django.urls import path
from . import views

app_name = 'store'

urlpatterns = [
    # Home page
    path('', views.HomeView.as_view(), name='home'),
    
    # Laptops
    path('laptops/', views.LaptopListView.as_view(), name='laptop_list'),
    path('laptop/<int:pk>/', views.LaptopDetailView.as_view(), name='laptop_detail'),
    path('laptop/<slug:slug>/', views.LaptopDetailView.as_view(), name='laptop_detail_slug'),
    
    # Deals & Offers
    path('deals/', views.DealsView.as_view(), name='deals'),
    
    # Brands
    path('brands/', views.BrandListView.as_view(), name='brands'),
    
    # Categories
    path('category/<slug:slug>/', views.CategoryDetailView.as_view(), name='category_detail'),
    
    # Search
    path('search/', views.SearchView.as_view(), name='search'),
    
    # Cart actions (AJAX)
    path('add-to-cart/<int:laptop_id>/', views.add_to_cart, name='add_to_cart'),
    path('update-cart-item/<int:item_id>/', views.update_cart_item, name='update_cart_item'),
    
    # Wishlist actions
    path('add-to-wishlist/<int:laptop_id>/', views.add_to_wishlist, name='add_to_wishlist'),
    
    # Quick view (AJAX)
    path('quick-view/<int:laptop_id>/', views.quick_view, name='quick_view'),
]