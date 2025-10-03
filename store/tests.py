from django.test import TestCase

# Create your tests here.
from django.test import TestCase, Client
from django.contrib.auth.models import User
from .models import Product, Customer, Sale, SaleItem

class JVICKTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='staff', password='12345')
        self.product = Product.objects.create(
            name="Nike Air Max",
            brand="Nike",
            category="Sneakers",
            size=42,
            price=200.00,
            quantity=10
        )
        self.customer = Customer.objects.create(
            name="John Doe",
            phone="1234567890",
            email="john@example.com"
        )

    def test_login_view(self):
        response = self.client.post('/login/', {'username': 'staff', 'password': '12345'})
        self.assertEqual(response.status_code, 302)  # redirect after login

    def test_create_product(self):
        self.client.login(username='staff', password='12345')
        response = self.client.post('/products/add/', {
            'name': 'Adidas Boost',
            'brand': 'Adidas',
            'category': 'Running',
            'size': 40,
            'price': 150,
            'quantity': 5
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Product.objects.count(), 2)

    def test_create_sale(self):
        self.client.login(username='staff', password='12345')
        session = self.client.session
        session['cart'] = [{'product_id': self.product.id, 'quantity': 2}]
        session.save()

        response = self.client.post('/sales/new/', {'customer': self.customer.id})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Sale.objects.count(), 1)
        self.assertEqual(SaleItem.objects.count(), 1)

    def test_dashboard_view(self):
        self.client.login(username='staff', password='12345')
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/dashboard.html')
