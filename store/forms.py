from django import forms
from django.contrib.auth.models import User
from .models import (
    Product, Customer, Sale, SaleItem,
    Expense, CashUp, Return, Branch, StaffProfile
)
from django.contrib.auth.forms import UserCreationForm


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = '__all__'


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = '__all__'


class SaleItemForm(forms.ModelForm):
    class Meta:
        model = SaleItem
        fields = ['product', 'quantity']


SaleItemFormSet = forms.inlineformset_factory(
    Sale, SaleItem, form=SaleItemForm,
    extra=1, can_delete=True
)


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ['description', 'amount', 'branch']


class CashUpForm(forms.ModelForm):
    class Meta:
        model = CashUp
        fields = ['shift_date', 'sales_total', 'expenses_total']


class ReturnForm(forms.ModelForm):
    class Meta:
        model = Return
        fields = ['sale', 'product', 'quantity', 'reason']


class ReportFilterForm(forms.Form):
    start_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    end_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    branch = forms.ModelChoiceField(queryset=Branch.objects.all(), required=False)
    staff = forms.ModelChoiceField(queryset=User.objects.all(), required=False)


class StaffRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    branch = forms.ModelChoiceField(queryset=Branch.objects.all(), required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2', 'branch']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            StaffProfile.objects.create(user=user, branch=self.cleaned_data['branch'])
        return user
