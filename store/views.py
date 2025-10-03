from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import HttpResponse
from django.utils import timezone
from django.db.models import Sum
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from weasyprint import HTML
import tempfile

from .models import *
from .forms import *

from django.template.loader import get_template
from xhtml2pdf import pisa
import io

from .models import Expense
from .forms import ReportFilterForm

def is_admin(user):
    return user.is_superuser or user.groups.filter(name='Admin').exists()

def is_cashier(user):
    return user.groups.filter(name='Cashier').exists()

# ============================
# DASHBOARD
# ============================
@login_required
def dashboard(request):
    today = timezone.now().date()

    # Today's sales
    sales_today_qs = Sale.objects.filter(created_at__date=today, user=request.user)
    today_sales = sales_today_qs.aggregate(Sum('total'))['total__sum'] or 0

    # Today's expenses
    expenses_today_qs = Expense.objects.filter(created_at__date=today)
    today_expenses = expenses_today_qs.aggregate(Sum('amount'))['amount__sum'] or 0

    # Net profit
    net_profit = today_sales - today_expenses

    # Products
    product_count = Product.objects.count()
    low_stock = Product.objects.filter(quantity__lt=5)

    # Recent sales (last 5)
    recent_sales = Sale.objects.order_by('-created_at')[:5]

    # Chart data (optional: last 7 days)
    last_7_days = [today - timezone.timedelta(days=i) for i in range(6, -1, -1)]
    chart_labels = [d.strftime("%b %d") for d in last_7_days]
    chart_data = []
    for d in last_7_days:
        daily_total = Sale.objects.filter(created_at__date=d).aggregate(Sum('total'))['total__sum'] or 0
        chart_data.append(float(daily_total))

    return render(request, 'store/dashboard.html', {
        'today_sales': today_sales,
        'today_expenses': today_expenses,
        'net_profit': net_profit,
        'product_count': product_count,
        'low_stock': low_stock,
        'recent_sales': recent_sales,
        'chart_labels': chart_labels,
        'chart_data': chart_data,
    })


# ============================
# PRODUCT MANAGEMENT
# ============================
@login_required
def product_list(request):
    products = Product.objects.all()
    return render(request, 'store/product_list.html', {'products': products})

@login_required
def add_product(request):
    form = ProductForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Product added successfully.")
        return redirect('product_list')
    return render(request, 'store/add_product.html', {'form': form, 'title': 'Add Product'})

@login_required
def edit_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    if form.is_valid():
        form.save()
        messages.success(request, "Product updated.")
        return redirect('product_list')
    return render(request, 'store/product_form.html', {'form': form, 'title': 'Edit Product'})

@login_required
def delete_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    product.delete()
    messages.success(request, "Product deleted.")
    return redirect('product_list')


# ============================
# CUSTOMER MANAGEMENT
# ============================
@login_required
def customer_list(request):
    customers = Customer.objects.all()
    return render(request, 'store/customer_list.html', {'customers': customers})

@login_required
def add_customer(request):
    form = CustomerForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Customer added.")
        return redirect('customer_list')
    return render(request, 'store/customer_form.html', {'form': form, 'title': 'Add Customer'})


# ============================
# STAFF REGISTRATION
# ============================
@user_passes_test(is_admin)
def register_staff(request):
    form = StaffRegisterForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Staff account created.")
        return redirect('dashboard')
    return render(request, 'store/staff_register.html', {'form': form})


# ============================
# SALES / POS
# ============================
@login_required
def create_sale(request):
    cart = request.session.get('cart', [])
    sale_form = SaleItemForm(request.POST or None)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == "add" and sale_form.is_valid():
            product = sale_form.cleaned_data['product']
            quantity = sale_form.cleaned_data['quantity']

            if product.quantity >= quantity:
                cart.append({
                    'product_id': product.id,
                    'name': product.name,
                    'price': float(product.price),
                    'quantity': quantity
                })
                request.session['cart'] = cart
                messages.success(request, f"{product.name} added to cart.")
            else:
                messages.error(request, f"Not enough stock for {product.name}.")

        elif action == "complete":
            if cart:
                # Create Sale
                sale = Sale.objects.create(
                    user=request.user,
                    branch=getattr(getattr(request.user, "staffprofile", None), "branch", None),
                    total=sum(item['price'] * item['quantity'] for item in cart),
                    paid=True
                )

                # Create SaleItems and update stock
                for item in cart:
                    product = Product.objects.get(pk=item['product_id'])
                    SaleItem.objects.create(
                        sale=sale,
                        product=product,
                        quantity=item['quantity'],
                        price=item['price']
                    )
                    product.quantity -= item['quantity']
                    product.save()

                # Clear cart
                request.session['cart'] = []
                messages.success(request, f"Sale #{sale.id} completed successfully.")
                return redirect('receipt', sale_id=sale.id)  # <-- redirect to receipt page

            else:
                messages.error(request, "Cart is empty. Cannot complete sale.")

    total = sum(item['price'] * item['quantity'] for item in cart)
    return render(request, 'store/pos.html', {
        'sale_form': sale_form,
        'cart': cart,
        'total': total
    })


@login_required
def checkout(request):
    cart = request.session.get('cart', [])
    customer_id = request.POST.get('customer_id')
    customer = get_object_or_404(Customer, pk=customer_id)
    branch = request.user.staffprofile.branch

    if cart:
        sale = Sale.objects.create(user=request.user, customer=customer, branch=branch)
        for item in cart:
            product = Product.objects.get(id=item['product_id'])
            SaleItem.objects.create(sale=sale, product=product, quantity=item['quantity'], price=product.price)
            product.quantity -= item['quantity']
            product.save()
        sale.total = sum(item['price'] * item['quantity'] for item in cart)
        sale.save()

        request.session['cart'] = []
        messages.success(request, "Sale completed.")
        return redirect('print_receipt', sale.id)
    return redirect('create_sale')


@login_required
def print_receipt(request, sale_id):
    sale = get_object_or_404(Sale, id=sale_id)
    return render(request, 'store/receipt.html', {'sale': sale})


@login_required
def email_receipt(request, sale_id):
    sale = get_object_or_404(Sale, id=sale_id)
    customer_email = sale.customer.email

    html_string = render_to_string('store/receipt_pdf.html', {'sale': sale})
    html = HTML(string=html_string)
    result = html.write_pdf()

    email = EmailMessage('Your Receipt from JVICK COLLECTION', 'Please find attached your receipt.', to=[customer_email])
    email.attach(f"receipt_{sale.id}.pdf", result, 'application/pdf')
    email.send()

    messages.success(request, "Receipt emailed.")
    return redirect('dashboard')


# ============================
# EXPENSES
# ============================
# store/views.py
@login_required
def expense_list(request):
    form = ReportFilterForm(request.GET or None)
    expenses = Expense.objects.all()

    if form.is_valid():
        start = form.cleaned_data.get("start_date")
        end = form.cleaned_data.get("end_date")
        branch = form.cleaned_data.get("branch")
        staff = form.cleaned_data.get("staff")

        if start:
            expenses = expenses.filter(created_at__date__gte=start)
        if end:
            expenses = expenses.filter(created_at__date__lte=end)
        if branch:
            expenses = expenses.filter(branch=branch)
        if staff:
            expenses = expenses.filter(added_by=staff)

    return render(request, "store/expenses.html", {
        "expenses": expenses,
        "form": form,
    })


@login_required
def add_expense(request):
    form = ExpenseForm(request.POST or None)
    if form.is_valid():
        expense = form.save(commit=False)
        expense.added_by = request.user
        expense.branch = getattr(getattr(request.user, "staffprofile", None), "branch", None)
        expense.save()
        messages.success(request, "Expense added successfully.")
        return redirect('expense_list')
    return render(request, 'store/expense_form.html', {'form': form, 'title': 'Add Expense'})


@login_required
def edit_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    form = ExpenseForm(request.POST or None, instance=expense)
    if form.is_valid():
        form.save()
        messages.success(request, "Expense updated successfully.")
        return redirect('expense_list')
    return render(request, 'store/expense_form.html', {'form': form, 'title': 'Edit Expense'})


@login_required
def delete_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    if request.method == "POST":
        expense.delete()
        messages.success(request, "Expense deleted successfully.")
        return redirect('expense_list')
    return render(request, 'store/confirm_delete.html', {'object': expense, 'type': 'Expense'})


# ============================
# CASH-UP / SHIFT REPORT
# ============================
@login_required
def cash_up(request):
    today = timezone.now().date()

    sales = Sale.objects.filter(
        created_at__date=today,
        user=request.user
    )
    sales_total = sales.aggregate(Sum('total'))['total__sum'] or 0

    branch = getattr(getattr(request.user, "staffprofile", None), "branch", None)

    expenses = Expense.objects.filter(
        created_at__date=today,
        branch=branch if branch else None
    )
    expenses_total = expenses.aggregate(Sum('amount'))['amount__sum'] or 0

    profit = sales_total - expenses_total

    if request.method == 'POST':
        CashUp.objects.create(
            staff=request.user,
            branch=branch,
            sales_total=sales_total,
            expenses_total=expenses_total,
            profit=profit
        )
        messages.success(request, "Cash-up recorded.")
        return redirect('dashboard')

    return render(request, 'store/cash_up.html', {
        'sales_total': sales_total,
        'expenses_total': expenses_total,
        'profit': profit,
        'sales': sales,
        'expenses': expenses,
    })

@login_required
def cash_up_pdf(request):
    today = timezone.now().date()

    sales = Sale.objects.filter(
        created_at__date=today,
        user=request.user
    )
    sales_total = sales.aggregate(Sum('total'))['total__sum'] or 0

    branch = getattr(getattr(request.user, "staffprofile", None), "branch", None)

    expenses = Expense.objects.filter(
        created_at__date=today,
        branch=branch if branch else None
    )
    expenses_total = expenses.aggregate(Sum('amount'))['amount__sum'] or 0

    profit = sales_total - expenses_total

    # Render HTML for PDF
    html_string = render_to_string('store/cash_up_pdf.html', {
        'user': request.user,
        'today': today,
        'sales': sales,
        'expenses': expenses,
        'sales_total': sales_total,
        'expenses_total': expenses_total,
        'profit': profit,
        'branch': branch,
    })

    # Generate PDF in memory
    response = HttpResponse(content_type="application/pdf")
    response['Content-Disposition'] = f'inline; filename="cashup_{today}.pdf"'

    with tempfile.NamedTemporaryFile(delete=True) as tmp:
        HTML(string=html_string).write_pdf(target=response)

    return response

# ============================
# RETURNS
# ============================
@login_required
def product_return(request):
    form = ReturnForm(request.POST or None)
    if form.is_valid():
        ret = form.save()
        product = ret.product
        product.quantity += ret.quantity
        product.save()

        ret.sale.total -= ret.product.price * ret.quantity
        ret.sale.save()

        messages.success(request, "Return recorded.")
        return redirect('dashboard')
    return render(request, 'store/return_form.html', {'form': form})


# ============================
# REPORTS
# ============================
@login_required
def reports(request):
    form = ReportFilterForm(request.GET or None)
    sales = Sale.objects.all()
    products = Product.objects.all()
    expenses = Expense.objects.all()
    returns = Return.objects.all()

    # Apply filters if available
    if form.is_valid():
        if form.cleaned_data['start_date']:
            sales = sales.filter(created_at__date__gte=form.cleaned_data['start_date'])
            expenses = expenses.filter(created_at__date__gte=form.cleaned_data['start_date'])
            returns = returns.filter(created_at__date__gte=form.cleaned_data['start_date'])
        if form.cleaned_data['end_date']:
            sales = sales.filter(created_at__date__lte=form.cleaned_data['end_date'])
            expenses = expenses.filter(created_at__date__lte=form.cleaned_data['end_date'])
            returns = returns.filter(created_at__date__lte=form.cleaned_data['end_date'])
        if form.cleaned_data['branch']:
            sales = sales.filter(branch=form.cleaned_data['branch'])
            expenses = expenses.filter(branch=form.cleaned_data['branch'])
            returns = returns.filter(branch=form.cleaned_data['branch'])
        if form.cleaned_data['staff']:
            sales = sales.filter(user=form.cleaned_data['staff'])
            returns = returns.filter(user=form.cleaned_data['staff'])

    # Totals
    total_sales = sales.aggregate(Sum('total'))['total__sum'] or 0
    total_expenses = expenses.aggregate(Sum('amount'))['amount__sum'] or 0
    net_profit = total_sales - total_expenses

    return render(request, 'store/reports.html', {
        'form': form,
        'sales': sales,
        'products': products,
        'expenses': expenses,
        'returns': returns,
        'total_sales': total_sales,
        'total_expenses': total_expenses,
        'net_profit': net_profit,
    })

# ============================
# REPORT EXPORTS (PDF)
# ============================
@login_required
def export_sales_pdf(request):
    sales = Sale.objects.all()
    html_string = render_to_string('store/sales_pdf.html', {'sales': sales})
    html = HTML(string=html_string)
    pdf_file = html.write_pdf()

    response = HttpResponse(pdf_file, content_type='application/pdf')
    response['Content-Disposition'] = 'filename="sales_report.pdf"'
    return response


@login_required
def export_expenses_pdf(request):
    expenses = Expense.objects.all()
    html_string = render_to_string('store/expenses_pdf.html', {'expenses': expenses})
    html = HTML(string=html_string)
    pdf_file = html.write_pdf()

    response = HttpResponse(pdf_file, content_type='application/pdf')
    response['Content-Disposition'] = 'filename="expenses_report.pdf"'
    return response


@login_required
def export_cashup_pdf(request):
    cashups = CashUp.objects.all()
    html_string = render_to_string('store/cashup_pdf.html', {'cashups': cashups})
    html = HTML(string=html_string)
    pdf_file = html.write_pdf()

    response = HttpResponse(pdf_file, content_type='application/pdf')
    response['Content-Disposition'] = 'filename="cashup_report.pdf"'
    return response


@login_required
def export_returns_pdf(request):
    returns = Return.objects.all()
    html_string = render_to_string('store/returns_pdf.html', {'returns': returns})
    html = HTML(string=html_string)
    pdf_file = html.write_pdf()

    response = HttpResponse(pdf_file, content_type='application/pdf')
    response['Content-Disposition'] = 'filename="returns_report.pdf"'
    return response

@login_required
def export_master_report_pdf(request):
    form = ReportFilterForm(request.GET or None)
    sales = Sale.objects.all()
    products = Product.objects.all()
    expenses = Expense.objects.all()
    returns = Return.objects.all()

    # Apply filters (same as reports view)
    if form.is_valid():
        if form.cleaned_data['start_date']:
            sales = sales.filter(created_at__date__gte=form.cleaned_data['start_date'])
            expenses = expenses.filter(created_at__date__gte=form.cleaned_data['start_date'])
            returns = returns.filter(created_at__date__gte=form.cleaned_data['start_date'])
        if form.cleaned_data['end_date']:
            sales = sales.filter(created_at__date__lte=form.cleaned_data['end_date'])
            expenses = expenses.filter(created_at__date__lte=form.cleaned_data['end_date'])
            returns = returns.filter(created_at__date__lte=form.cleaned_data['end_date'])
        if form.cleaned_data['branch']:
            sales = sales.filter(branch=form.cleaned_data['branch'])
            expenses = expenses.filter(branch=form.cleaned_data['branch'])
            returns = returns.filter(branch=form.cleaned_data['branch'])
        if form.cleaned_data['staff']:
            sales = sales.filter(user=form.cleaned_data['staff'])
            returns = returns.filter(user=form.cleaned_data['staff'])

    # Totals
    total_sales = sales.aggregate(Sum('total'))['total__sum'] or 0
    total_expenses = expenses.aggregate(Sum('amount'))['amount__sum'] or 0
    net_profit = total_sales - total_expenses

    # Render template for PDF
    html_string = render_to_string('store/master_report_pdf.html', {
        'form': form,
        'sales': sales,
        'products': products,
        'expenses': expenses,
        'returns': returns,
        'total_sales': total_sales,
        'total_expenses': total_expenses,
        'net_profit': net_profit,
    })

    # Generate PDF
    response = HttpResponse(content_type="application/pdf")
    response['Content-Disposition'] = 'inline; filename="master_report.pdf"'
    HTML(string=html_string).write_pdf(target=response)

    return response

@login_required
def export_expenses_pdf(request):
    expenses = Expense.objects.all()
    template = get_template("store/expenses_pdf.html")
    html = template.render({"expenses": expenses})

    response = HttpResponse(content_type="application/pdf")
    response['Content-Disposition'] = 'attachment; filename="expenses_report.pdf"'
    pisa.CreatePDF(io.BytesIO(html.encode("UTF-8")), dest=response, encoding="UTF-8")
    return response

@login_required
def receipt(request, sale_id):
    sale = get_object_or_404(Sale, id=sale_id)
    items = sale.saleitem_set.all()  # ✅ use default reverse relation

    return render(request, "store/receipt.html", {
        "sale": sale,
        "items": items,
        "branch": getattr(getattr(request.user, "staffprofile", None), "branch", None),
    })




@login_required
def export_expenses_pdf(request):
    # Apply filters same as in expenses list
    expenses = Expense.objects.all()
    form = ReportFilterForm(request.GET)

    if form.is_valid():
        if form.cleaned_data.get("start_date"):
            expenses = expenses.filter(created_at__date__gte=form.cleaned_data["start_date"])
        if form.cleaned_data.get("end_date"):
            expenses = expenses.filter(created_at__date__lte=form.cleaned_data["end_date"])
        if form.cleaned_data.get("branch"):
            expenses = expenses.filter(branch=form.cleaned_data["branch"])
        if form.cleaned_data.get("staff"):
            expenses = expenses.filter(added_by=form.cleaned_data["staff"])

    # Render template to HTML
    template = get_template("store/expenses_pdf.html")
    html = template.render({
        "expenses": expenses,
        "filters": form.cleaned_data if form.is_valid() else {},
    })

    # Generate PDF
    response = HttpResponse(content_type="application/pdf")
    response['Content-Disposition'] = 'attachment; filename="expenses_report.pdf"'
    pisa.CreatePDF(io.BytesIO(html.encode("UTF-8")), dest=response, encoding="UTF-8")
    return response
