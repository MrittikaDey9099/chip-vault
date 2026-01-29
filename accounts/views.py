from django.shortcuts import render, redirect
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Account created successfully! You can now login.')
            return redirect('accounts:login')
    else:
        form = UserCreationForm()
    return render(request, 'accounts/register.html', {'form': form})

@login_required
def profile(request):
    return render(request, 'accounts/profile.html', {'user': request.user})

@login_required
def order_list(request):
    # This will be implemented later with orders app
    orders = []  # Empty for now
    return render(request, 'accounts/orders.html', {'orders': orders})

@login_required
def wishlist(request):
    # This will be implemented later
    wishlist_items = []  # Empty for now
    return render(request, 'accounts/wishlist.html', {'wishlist_items': wishlist_items})