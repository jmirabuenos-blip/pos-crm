from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.db.models import Sum
from django.utils import timezone
from datetime import timedelta
from functools import wraps
from .models import Customer, Product, Transaction, TransactionItem, Category, UserProfile
from .forms import CustomerForm, ProductForm

# ========== ROLE HELPERS ==========

def get_role(user):
    try:
        return user.profile.role
    except UserProfile.DoesNotExist:
        return 'user'

def admin_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if get_role(request.user) != 'admin':
            messages.error(request, 'Admin access required.')
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper

def staff_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if get_role(request.user) not in ['admin', 'staff']:
            messages.error(request, 'Staff access required.')
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper

# ========== AUTH VIEWS ==========

def home(request):
    return render(request, 'pos_app/home.html')

def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserProfile.objects.create(user=user, role='user')
            messages.success(request, 'Registration successful! Please log in.')
            return redirect('login')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = UserCreationForm()
    return render(request, 'pos_app/register.html', {'form': form})

def user_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            UserProfile.objects.get_or_create(user=user, defaults={'role': 'user'})
            login(request, user)
            messages.success(request, f'Welcome back, {username}!')
            next_url = request.GET.get('next')
            return redirect(next_url if next_url else 'dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
            return render(request, 'pos_app/login.html')
    return render(request, 'pos_app/login.html')

def user_logout(request):
    logout(request)
    messages.info(request, 'Logged out successfully!')
    return redirect('home')

# ========== DASHBOARD ==========

@login_required
def dashboard(request):
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    role = get_role(request.user)

    context = {
        'role': role,
        'total_customers': Customer.objects.count(),
        'total_products': Product.objects.count(),
        'total_transactions': Transaction.objects.count(),
        'today_sales': Transaction.objects.filter(
            timestamp__date=today, status='completed'
        ).aggregate(total=Sum('total_price'))['total'] or 0,
        'week_sales': Transaction.objects.filter(
            timestamp__date__gte=week_ago, status='completed'
        ).aggregate(total=Sum('total_price'))['total'] or 0,
        'month_sales': Transaction.objects.filter(
            timestamp__date__gte=month_ago, status='completed'
        ).aggregate(total=Sum('total_price'))['total'] or 0,
        'low_stock': Product.objects.filter(stock__lt=10),
        'recent_transactions': Transaction.objects.all().order_by('-timestamp')[:5],
    }
    return render(request, 'pos_app/dashboard.html', context)

# ========== CUSTOMER MANAGEMENT ==========

@login_required
def customer_list(request):
    customers = Customer.objects.all().order_by('-created_at')
    return render(request, 'pos_app/customers/list.html', {'customers': customers})

@staff_required
def customer_create(request):
    if request.method == 'POST':
        form = CustomerForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Customer added successfully!')
            return redirect('customer_list')
    else:
        form = CustomerForm()
    return render(request, 'pos_app/customers/form.html', {'form': form, 'title': 'Add Customer'})

@staff_required
def customer_edit(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == 'POST':
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            messages.success(request, 'Customer updated successfully!')
            return redirect('customer_list')
    else:
        form = CustomerForm(instance=customer)
    return render(request, 'pos_app/customers/form.html', {'form': form, 'title': 'Edit Customer'})

@admin_required
def customer_delete(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == 'POST':
        customer.delete()
        messages.success(request, 'Customer deleted successfully!')
        return redirect('customer_list')
    return render(request, 'pos_app/customers/confirm_delete.html', {'customer': customer})

# ========== PRODUCT MANAGEMENT ==========

@login_required
def product_list(request):
    products = Product.objects.all().order_by('-created_at')
    return render(request, 'pos_app/products/list.html', {'products': products})

@staff_required
def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Product added successfully!')
            return redirect('product_list')
    else:
        form = ProductForm()
    return render(request, 'pos_app/products/form.html', {'form': form, 'title': 'Add Product'})

@staff_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, 'Product updated successfully!')
            return redirect('product_list')
    else:
        form = ProductForm(instance=product)
    return render(request, 'pos_app/products/form.html', {'form': form, 'title': 'Edit Product'})

@admin_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.delete()
        messages.success(request, 'Product deleted successfully!')
        return redirect('product_list')
    return render(request, 'pos_app/products/confirm_delete.html', {'product': product})

# ========== POS / TRANSACTION ==========

@staff_required
def pos(request):
    products = Product.objects.filter(stock__gt=0)
    customers = Customer.objects.all()

    if request.method == 'POST':
        customer_id = request.POST.get('customer')
        customer = None
        if customer_id:
            customer = get_object_or_404(Customer, id=customer_id)

        transaction = Transaction.objects.create(
            customer=customer,
            user=request.user,
            status='completed'
        )

        total = 0
        product_ids = request.POST.getlist('product_id')
        quantities = request.POST.getlist('quantity')

        for product_id, quantity in zip(product_ids, quantities):
            if product_id and quantity:
                product = get_object_or_404(Product, id=product_id)
                qty = int(quantity)
                if product.reduce_stock(qty):
                    TransactionItem.objects.create(
                        transaction=transaction,
                        product=product,
                        quantity=qty,
                        price=product.price
                    )
                    total += product.price * qty

        transaction.total_price = total
        transaction.save()

        messages.success(request, f'Transaction completed! Receipt: {transaction.receipt_number}')
        return redirect('receipt', pk=transaction.pk)

    return render(request, 'pos_app/pos.html', {'products': products, 'customers': customers})

@staff_required
def receipt(request, pk):
    transaction = get_object_or_404(Transaction, pk=pk)
    return render(request, 'pos_app/receipt.html', {'transaction': transaction})

@staff_required
def transaction_list(request):
    transactions = Transaction.objects.all().order_by('-timestamp')
    return render(request, 'pos_app/transactions/list.html', {'transactions': transactions})

# ========== USER MANAGEMENT (Admin only) ==========

@admin_required
def user_list(request):
    profiles = UserProfile.objects.select_related('user').all()
    return render(request, 'pos_app/users/list.html', {'profiles': profiles})

@admin_required
def user_change_role(request, pk):
    profile = get_object_or_404(UserProfile, pk=pk)
    if request.method == 'POST':
        new_role = request.POST.get('role')
        if new_role in ['admin', 'staff', 'user']:
            profile.role = new_role
            profile.save()
            messages.success(request, f'Role updated for {profile.user.username}.')
        return redirect('user_list')
    return render(request, 'pos_app/users/change_role.html', {'profile': profile})