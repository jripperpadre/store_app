# store/urls.py

from django.urls import path
from . import views

urlpatterns = [
    # Dashboard
    path('', views.dashboard, name='dashboard'),
    


    # Product Management
    path('products/', views.product_list, name='product_list'),
    path('products/add/', views.add_product, name='add_product'),
    path('products/edit/<int:pk>/', views.edit_product, name='edit_product'),
    path('products/delete/<int:pk>/', views.delete_product, name='delete_product'),

    # Customers
    path('customers/', views.customer_list, name='customer_list'),
    path('customers/add/', views.add_customer, name='add_customer'),

    # POS / Sales
    path('sales/', views.create_sale, name='create_sale'),
    path('sales/checkout/', views.checkout, name='checkout'),
    path('sales/receipt/<int:sale_id>/', views.print_receipt, name='print_receipt'),
    path('sales/receipt/email/<int:sale_id>/', views.email_receipt, name='email_receipt'),
    path("receipt/<int:sale_id>/", views.receipt, name="receipt"),


    # Expenses
    path("expenses/", views.expense_list, name="expense_list"),
    path("expenses/add/", views.add_expense, name="add_expense"),
    path("expenses/<int:pk>/edit/", views.edit_expense, name="edit_expense"),
    path("expenses/<int:pk>/delete/", views.delete_expense, name="delete_expense"),


    # Returns
    path('returns/', views.product_return, name='product_return'),

    # Reports
    path('reports/', views.reports, name='reports'),
    path('reports/export/sales/', views.export_sales_pdf, name='export_sales_pdf'),
    path('reports/export/expenses/', views.export_expenses_pdf, name='export_expenses_pdf'),
    path('reports/export/cashup/', views.export_cashup_pdf, name='export_cashup_pdf'),
    path('reports/export/returns/', views.export_returns_pdf, name='export_returns_pdf'),
    path('export/master-report/', views.export_master_report_pdf, name='export_master_report_pdf'),


    # Cash-up
    path('cash-up/', views.cash_up, name='cash_up'),
    path("cash-up/pdf/", views.cash_up_pdf, name="cash_up_pdf"),
]
