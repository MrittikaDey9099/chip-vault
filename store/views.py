# store/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.views.generic import ListView, DetailView, TemplateView
from django.db.models import Q, Count, Min, Max
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from .models import Laptop, Category, Brand
from cart.models import Cart, CartItem

class HomeView(TemplateView):
    template_name = 'store/home.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        try:
            # Featured laptops (with discount or marked as featured)
            featured_laptops = Laptop.objects.filter(
                Q(is_featured=True) | Q(discount_price__isnull=False)
            ).distinct()[:6]
            
            if not featured_laptops:
                featured_laptops = Laptop.objects.all().order_by('-created_at')[:6]
            
            context['featured_laptops'] = featured_laptops
            
            # Special offers (laptops with discount)
            context['special_offers'] = Laptop.objects.filter(
                discount_price__isnull=False
            ).order_by('-discount_percentage')[:3]
            
            # Categories for navigation
            categories = Category.objects.all()
            for category in categories:
                category._laptop_count = category.laptops.count()
            context['categories'] = sorted(
                [cat for cat in categories if cat._laptop_count > 0],
                key=lambda x: x._laptop_count,
                reverse=True
            )[:8]
            
            # Brands
            brands = Brand.objects.all()
            for brand in brands:
                brand._laptop_count = brand.laptops.count()
            context['brands'] = sorted(
                [brand for brand in brands if brand._laptop_count > 0],
                key=lambda x: x._laptop_count,
                reverse=True
            )[:6]
            
            # Statistics for hero section
            context['total_products'] = Laptop.objects.count()
            context['total_brands'] = Brand.objects.count()
            context['total_categories'] = Category.objects.count()
            
            # Get price range for stats
            price_stats = Laptop.objects.aggregate(
                min_price=Min('price'),
                max_price=Max('price')
            )
            context['price_stats'] = price_stats
            
        except Exception as e:
            print(f"HomeView error: {e}")
            # Provide default values if database is empty
            context['featured_laptops'] = []
            context['special_offers'] = []
            context['categories'] = []
            context['brands'] = []
            context['total_products'] = 0
            context['total_brands'] = 0
            context['total_categories'] = 0
            context['price_stats'] = {'min_price': 0, 'max_price': 0}
        
        return context

class LaptopListView(ListView):
    model = Laptop
    template_name = 'store/laptop_list.html'
    context_object_name = 'laptops'
    paginate_by = 12
    
    def get_queryset(self):
        queryset = Laptop.objects.all().select_related('brand', 'category')
        
        # Get filter parameters from request
        category_slug = self.request.GET.get('category')
        brand_slug = self.request.GET.get('brand')
        min_price = self.request.GET.get('min_price')
        max_price = self.request.GET.get('max_price')
        ram = self.request.GET.get('ram')
        storage = self.request.GET.get('storage')
        search_query = self.request.GET.get('q')
        sort_by = self.request.GET.get('sort', '-created_at')
        
        # Apply category filter
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)
        
        # Apply brand filter
        if brand_slug:
            queryset = queryset.filter(brand__slug=brand_slug)
        
        # Apply price range filter
        if min_price:
            try:
                queryset = queryset.filter(price__gte=float(min_price))
            except:
                pass
        
        if max_price:
            try:
                queryset = queryset.filter(price__lte=float(max_price))
            except:
                pass
        
        # Apply RAM filter
        if ram and ram.strip():
            try:
                # Convert to integer since ram field is IntegerField
                ram_value = int(ram)
                queryset = queryset.filter(ram=ram_value)
            except (ValueError, TypeError):
                # If conversion fails, skip the filter
                pass
        
        # Apply storage filter
        if storage and storage.strip():
            queryset = queryset.filter(storage__icontains=storage)
        
        # Apply search filter
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) |
                Q(description__icontains=search_query) |
                Q(processor__icontains=search_query) |
                Q(brand__name__icontains=search_query) |
                Q(category__name__icontains=search_query)
            )
        
        # Apply sorting
        if sort_by == 'price':
            queryset = queryset.order_by('price')
        elif sort_by == '-price':
            queryset = queryset.order_by('-price')
        elif sort_by == 'name':
            queryset = queryset.order_by('name')
        elif sort_by == '-name':
            queryset = queryset.order_by('-name')
        elif sort_by == 'created_at':
            queryset = queryset.order_by('created_at')
        elif sort_by == '-created_at':
            queryset = queryset.order_by('-created_at')
        elif sort_by == '-discount_percentage':
            queryset = queryset.order_by('-discount_percentage')
        elif sort_by == 'rating':
            queryset = queryset.order_by('-average_rating')
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get all categories with counts for filters
        categories = Category.objects.all()
        for category in categories:
            category._laptop_count = category.laptops.count()
        context['categories'] = sorted(
            [cat for cat in categories if cat._laptop_count > 0],
            key=lambda x: x._laptop_count,
            reverse=True
        )
        
        # Get all brands with counts for filters
        brands = Brand.objects.all()
        for brand in brands:
            brand._laptop_count = brand.laptops.count()
        context['brands'] = sorted(
            [brand for brand in brands if brand._laptop_count > 0],
            key=lambda x: x._laptop_count,
            reverse=True
        )
        
        # Get unique RAM sizes for filter - FIXED
        try:
            ram_sizes = Laptop.objects.exclude(ram__isnull=True).values_list('ram', flat=True).distinct()
            # Get human readable display using RAM_CHOICES from model
            from .models import Laptop as LaptopModel
            ram_choices_dict = dict(LaptopModel.RAM_CHOICES)
            context['ram_sizes'] = [
                {'value': ram, 'display': ram_choices_dict.get(ram, f"{ram}GB")}
                for ram in sorted(ram_sizes)
            ]
        except Exception as e:
            print(f"Error getting RAM sizes: {e}")
            context['ram_sizes'] = []
        
        # Get unique storage options for filter - FIXED
        try:
            storage_options = Laptop.objects.exclude(storage__isnull=True).exclude(storage='').values_list('storage', flat=True).distinct()
            # Get human readable display using STORAGE_CHOICES from model
            from .models import Laptop as LaptopModel
            storage_choices_dict = dict(LaptopModel.STORAGE_CHOICES)
            context['storage_options'] = [
                {'value': storage, 'display': storage_choices_dict.get(storage, storage)}
                for storage in sorted(storage_options)
            ]
        except Exception as e:
            print(f"Error getting storage options: {e}")
            context['storage_options'] = []
        
        # Get price range for filter
        try:
            price_range = Laptop.objects.aggregate(
                min_price=Min('price'),
                max_price=Max('price')
            )
            context['price_range'] = price_range
        except:
            context['price_range'] = {'min_price': 0, 'max_price': 0}
        
        # Current filter values
        context['current_category'] = self.request.GET.get('category', '')
        context['current_brand'] = self.request.GET.get('brand', '')
        context['current_min_price'] = self.request.GET.get('min_price', '')
        context['current_max_price'] = self.request.GET.get('max_price', '')
        context['current_ram'] = self.request.GET.get('ram', '')
        context['current_storage'] = self.request.GET.get('storage', '')
        context['current_search'] = self.request.GET.get('q', '')
        context['current_sort'] = self.request.GET.get('sort', '-created_at')
        
        # Total laptops count
        context['total_laptops'] = Laptop.objects.count()
        
        # For sidebar filters - top categories
        top_categories = Category.objects.all()
        for category in top_categories:
            category._laptop_count = category.laptops.count()
        context['top_categories'] = sorted(
            [cat for cat in top_categories if cat._laptop_count > 0],
            key=lambda x: x._laptop_count,
            reverse=True
        )[:6]
        
        return context

class LaptopDetailView(DetailView):
    model = Laptop
    template_name = 'store/laptop_detail.html'
    context_object_name = 'laptop'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get related laptops (same category or same brand)
        try:
            related_laptops = Laptop.objects.filter(
                Q(category=self.object.category) | Q(brand=self.object.brand)
            ).exclude(id=self.object.id).distinct()[:4]
            
            if not related_laptops:
                related_laptops = Laptop.objects.exclude(id=self.object.id)[:4]
                
            context['related_laptops'] = related_laptops
        except:
            context['related_laptops'] = Laptop.objects.exclude(id=self.object.id)[:4]
        
        # Check if laptop is in user's wishlist
        if self.request.user.is_authenticated:
            context['in_wishlist'] = self.object.wishlist.filter(
                id=self.request.user.id
            ).exists()
        else:
            context['in_wishlist'] = False
        
        # Get specifications as a list for easy display
        specs = []
        if self.object.processor:
            specs.append({'icon': 'microchip', 'label': 'Processor', 'value': self.object.display_processor})
        if self.object.ram:
            specs.append({'icon': 'memory', 'label': 'RAM', 'value': self.object.display_ram})
        if self.object.storage:
            specs.append({'icon': 'hdd', 'label': 'Storage', 'value': self.object.display_storage})
        if self.object.display_size:
            specs.append({'icon': 'desktop', 'label': 'Display', 'value': f"{self.object.display_size}\""})
        if self.object.graphics:
            specs.append({'icon': 'video', 'label': 'Graphics', 'value': self.object.graphics})
        if self.object.operating_system:
            specs.append({'icon': 'windows', 'label': 'OS', 'value': self.object.display_os})
        if self.object.battery:
            specs.append({'icon': 'battery-full', 'label': 'Battery', 'value': self.object.battery})
        if self.object.weight:
            specs.append({'icon': 'weight', 'label': 'Weight', 'value': f"{self.object.weight} kg"})
        
        context['specifications'] = specs
        
        # Calculate discount percentage if applicable
        if self.object.discount_price and self.object.price:
            discount = ((self.object.price - self.object.discount_price) / self.object.price) * 100
            context['discount_percentage'] = int(discount)
        else:
            context['discount_percentage'] = 0
        
        # Add to recent views (session-based)
        recent_views = self.request.session.get('recent_views', [])
        if self.object.id not in recent_views:
            recent_views.insert(0, self.object.id)
            recent_views = recent_views[:5]  # Keep only last 5
            self.request.session['recent_views'] = recent_views
        
        return context
    
    def get_object(self, queryset=None):
        # Get the object, using slug if provided, otherwise pk
        if 'slug' in self.kwargs:
            return get_object_or_404(Laptop, slug=self.kwargs['slug'])
        return super().get_object(queryset)

class DealsView(ListView):
    template_name = 'store/deals.html'
    context_object_name = 'laptops'
    paginate_by = 12
    
    def get_queryset(self):
        # Return laptops with discount, ordered by discount percentage
        queryset = Laptop.objects.filter(
            discount_price__isnull=False
        ).select_related('brand', 'category').order_by('-discount_percentage')
        
        # Apply search if any
        search_query = self.request.GET.get('q')
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) |
                Q(description__icontains=search_query) |
                Q(brand__name__icontains=search_query)
            )
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Hot Deals & Discounts'
        
        # Get categories
        categories = Category.objects.all()
        for category in categories:
            category._laptop_count = category.laptops.count()
        context['categories'] = sorted(
            [cat for cat in categories if cat._laptop_count > 0],
            key=lambda x: x._laptop_count,
            reverse=True
        )[:8]
        
        context['total_deals'] = Laptop.objects.filter(
            discount_price__isnull=False
        ).count()
        
        # Get best deals (highest discount percentage)
        context['best_deals'] = Laptop.objects.filter(
            discount_price__isnull=False
        ).order_by('-discount_percentage')[:3]
        
        return context

class BrandListView(ListView):
    template_name = 'store/brands.html'
    context_object_name = 'brands'
    
    def get_queryset(self):
        # Get brands and manually count laptops
        brands = Brand.objects.all()
        for brand in brands:
            brand._laptop_count = brand.laptops.count()
        return sorted(
            [brand for brand in brands if brand._laptop_count > 0],
            key=lambda x: x.name
        )
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Shop by Brand'
        
        # Get laptop count per brand
        brands_with_counts = []
        for brand in context['brands']:
            brands_with_counts.append({
                'brand': brand,
                'laptop_count': brand._laptop_count,
                'min_price': Laptop.objects.filter(brand=brand).aggregate(Min('price'))['price__min'],
                'max_price': Laptop.objects.filter(brand=brand).aggregate(Max('price'))['price__max']
            })
        context['brands_with_counts'] = brands_with_counts
        
        # Total brands count
        context['total_brands'] = Brand.objects.count()
        
        return context

class CategoryDetailView(DetailView):
    model = Category
    template_name = 'store/category_detail.html'
    context_object_name = 'category'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get laptops in this category with pagination
        laptops = Laptop.objects.filter(category=self.object).select_related('brand')
        
        # Apply sorting
        sort_by = self.request.GET.get('sort', '-created_at')
        if sort_by == 'price':
            laptops = laptops.order_by('price')
        elif sort_by == '-price':
            laptops = laptops.order_by('-price')
        elif sort_by == 'name':
            laptops = laptops.order_by('name')
        else:
            laptops = laptops.order_by('-created_at')
        
        # Paginate
        paginator = Paginator(laptops, 12)
        page = self.request.GET.get('page')
        
        try:
            laptops_page = paginator.page(page)
        except PageNotAnInteger:
            laptops_page = paginator.page(1)
        except EmptyPage:
            laptops_page = paginator.page(paginator.num_pages)
        
        context['laptops'] = laptops_page
        context['is_paginated'] = laptops_page.has_other_pages()
        context['page_obj'] = laptops_page
        
        # Get subcategories
        context['subcategories'] = self.object.children.all()
        
        # Get price range for this category
        price_range = laptops.aggregate(
            min_price=Min('price'),
            max_price=Max('price')
        )
        context['price_range'] = price_range
        
        # Get brands in this category
        brands_in_category = Brand.objects.filter(
            laptops__category=self.object
        ).distinct()
        for brand in brands_in_category:
            brand._laptop_count_in_category = brand.laptops.filter(category=self.object).count()
        context['brands'] = sorted(
            [brand for brand in brands_in_category if brand._laptop_count_in_category > 0],
            key=lambda x: x._laptop_count_in_category,
            reverse=True
        )
        
        return context

class SearchView(TemplateView):
    template_name = 'store/search_results.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query = self.request.GET.get('q', '')
        
        if query:
            # Search in laptops
            laptops = Laptop.objects.filter(
                Q(name__icontains=query) |
                Q(description__icontains=query) |
                Q(processor__icontains=query) |
                Q(brand__name__icontains=query) |
                Q(category__name__icontains=query)
            ).select_related('brand', 'category')
            
            # Search in categories
            categories = Category.objects.filter(
                Q(name__icontains=query) |
                Q(description__icontains=query)
            )
            
            # Search in brands
            brands = Brand.objects.filter(
                Q(name__icontains=query) |
                Q(description__icontains=query)
            )
            
            context.update({
                'query': query,
                'laptops': laptops,
                'categories': categories,
                'brands': brands,
                'laptops_count': laptops.count(),
                'categories_count': categories.count(),
                'brands_count': brands.count(),
                'total_results': laptops.count() + categories.count() + brands.count()
            })
        else:
            context.update({
                'query': '',
                'laptops': [],
                'categories': [],
                'brands': [],
                'laptops_count': 0,
                'categories_count': 0,
                'brands_count': 0,
                'total_results': 0
            })
        
        # Get popular searches
        context['popular_searches'] = [
            'gaming laptop', 'ultrabook', 'macbook', 'student laptop', 
            'business laptop', '16gb ram', 'under 1000', '2 in 1 laptop'
        ]
        
        return context

@login_required
def add_to_cart(request, laptop_id):
    if request.method == 'POST':
        try:
            laptop = get_object_or_404(Laptop, id=laptop_id)
            cart, created = Cart.objects.get_or_create(user=request.user)
            
            # Get quantity from request
            quantity = int(request.POST.get('quantity', 1))
            
            # Check if item already exists in cart
            cart_item, item_created = CartItem.objects.get_or_create(
                cart=cart,
                laptop=laptop,
                defaults={'quantity': quantity}
            )
            
            if not item_created:
                cart_item.quantity += quantity
                cart_item.save()
            
            # Calculate cart totals
            cart_items = CartItem.objects.filter(cart=cart)
            cart_items_count = sum(item.quantity for item in cart_items)
            cart_total = sum(item.total for item in cart_items)
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f'{laptop.name} added to cart successfully!',
                    'cart_items_count': cart_items_count,
                    'cart_total': float(cart_total),
                    'item_count': cart_item.quantity
                })
            else:
                messages.success(request, f'{laptop.name} added to cart!')
                return redirect('cart:view_cart')
                
        except Exception as e:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': str(e)
                }, status=400)
            else:
                messages.error(request, f'Error: {str(e)}')
                return redirect('store:laptop_detail', pk=laptop_id)
    else:
        return JsonResponse({
            'success': False,
            'message': 'Invalid request method'
        }, status=405)

@login_required
def update_cart_item(request, item_id):
    if request.method == 'POST':
        try:
            cart_item = get_object_or_404(
                CartItem, 
                id=item_id, 
                cart__user=request.user
            )
            
            action = request.POST.get('action')
            removed = False
            
            if action == 'increase':
                cart_item.quantity += 1
                cart_item.save()
            elif action == 'decrease':
                if cart_item.quantity > 1:
                    cart_item.quantity -= 1
                    cart_item.save()
                else:
                    cart_item.delete()
                    removed = True
            elif action == 'remove':
                cart_item.delete()
                removed = True
            
            # Recalculate cart totals
            cart = cart_item.cart if not removed else Cart.objects.get(user=request.user)
            cart_items = CartItem.objects.filter(cart=cart)
            cart_items_count = sum(item.quantity for item in cart_items)
            cart_total = sum(item.total for item in cart_items)
            
            return JsonResponse({
                'success': True,
                'quantity': cart_item.quantity if not removed else 0,
                'item_total': float(cart_item.total) if not removed else 0,
                'cart_items_count': cart_items_count,
                'cart_total': float(cart_total),
                'removed': removed
            })
                
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': str(e)
            }, status=400)
    else:
        return JsonResponse({
            'success': False,
            'message': 'Invalid request method'
        }, status=405)

@login_required
def add_to_wishlist(request, laptop_id):
    if request.method == 'POST':
        try:
            laptop = get_object_or_404(Laptop, id=laptop_id)
            user = request.user
            
            if laptop.wishlist.filter(id=user.id).exists():
                laptop.wishlist.remove(user)
                added = False
                message = 'Removed from wishlist'
            else:
                laptop.wishlist.add(user)
                added = True
                message = 'Added to wishlist'
            
            wishlist_count = user.wishlist_items.count()
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'added': added,
                    'message': message,
                    'wishlist_count': wishlist_count
                })
            else:
                messages.success(request, message)
                return redirect('store:laptop_detail', pk=laptop_id)
                
        except Exception as e:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': str(e)
                }, status=400)
            else:
                messages.error(request, f'Error: {str(e)}')
                return redirect('store:laptop_detail', pk=laptop_id)
    else:
        return JsonResponse({
            'success': False,
            'message': 'Invalid request method'
        }, status=405)

def quick_view(request, laptop_id):
    try:
        laptop = get_object_or_404(Laptop, id=laptop_id)
        
        # Calculate discount if any
        discount_html = ''
        if laptop.discount_price and laptop.price:
            discount = ((laptop.price - laptop.discount_price) / laptop.price) * 100
            discount_html = f'<span class="badge bg-danger ms-2">-{int(discount)}%</span>'
        
        html = f"""
        <div class="modal-header border-0 pb-0">
            <h5 class="modal-title fw-bold">{laptop.name}</h5>
            <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal"></button>
        </div>
        <div class="modal-body pt-0">
            <div class="row g-4">
                <div class="col-md-6">
                    <div class="product-image" style="height: 300px;">
                        {'<img src="' + laptop.image.url + '" class="img-fluid h-100" alt="' + laptop.name + '">' if laptop.image else '<i class="fas fa-laptop fa-5x text-muted"></i>'}
                    </div>
                </div>
                <div class="col-md-6">
                    <div class="d-flex align-items-center mb-3">
                        <h4 class="text-primary fw-bold mb-0">
                            ${laptop.current_price}
                        </h4>
                        {discount_html}
                    </div>
                    
                    <div class="mb-4">
                        <h6 class="text-light mb-2">Key Specifications</h6>
                        <div class="row g-2">
                            {('<div class="col-6"><small class="text-muted">Processor</small><div class="fw-bold">' + laptop.display_processor + '</div></div>' if laptop.processor else '')}
                            {('<div class="col-6"><small class="text-muted">RAM</small><div class="fw-bold">' + laptop.display_ram + '</div></div>' if laptop.ram else '')}
                            {('<div class="col-6"><small class="text-muted">Storage</small><div class="fw-bold">' + laptop.display_storage + '</div></div>' if laptop.storage else '')}
                            {('<div class="col-6"><small class="text-muted">Graphics</small><div class="fw-bold">' + str(laptop.graphics) + '</div></div>' if laptop.graphics else '')}
                        </div>
                    </div>
                    
                    <div class="d-grid gap-2">
                        <a href="{laptop.get_absolute_url()}" class="btn btn-primary">
                            <i class="fas fa-eye me-2"></i> View Full Details
                        </a>
                        {('<button class="btn btn-success" onclick="addToCart(' + str(laptop.id) + ')"><i class="fas fa-cart-plus me-2"></i> Add to Cart</button>' if laptop.in_stock else '<button class="btn btn-secondary" disabled><i class="fas fa-bell me-2"></i> Notify When Available</button>')}
                    </div>
                </div>
            </div>
        </div>
        """
        return JsonResponse({'html': html})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

# Additional helper views
def category_menu(request):
    """AJAX view for category menu"""
    categories = Category.objects.all()[:10]
    data = [{'name': cat.name, 'slug': cat.slug, 'url': f'/category/{cat.slug}/'} for cat in categories]
    return JsonResponse({'categories': data})

def brand_menu(request):
    """AJAX view for brand menu"""
    brands = Brand.objects.all()[:10]
    data = [{'name': brand.name, 'slug': brand.slug, 'url': f'/brand/{brand.slug}/'} for brand in brands]
    return JsonResponse({'brands': data})

# Custom 404 and 500 error views
def custom_404(request, exception):
    return render(request, 'store/404.html', status=404)

def custom_500(request):
    return render(request, 'store/500.html', status=500)