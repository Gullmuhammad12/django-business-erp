from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from .models import *


# ==================== AUTHENTICATION FORMS ====================

class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter your email'
    }))
    first_name = forms.CharField(max_length=30, required=True, widget=forms.TextInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter your first name'
    }))
    last_name = forms.CharField(max_length=30, required=True, widget=forms.TextInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter your last name'
    }))
    role = forms.ChoiceField(choices=UserRole.choices, required=True, widget=forms.Select(attrs={
        'class': 'form-control'
    }))
    company = forms.ModelChoiceField(queryset=Company.objects.all(), required=True, widget=forms.Select(attrs={
        'class': 'form-control'
    }))

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2', 'role', 'company']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if field.widget.attrs.get('class'):
                field.widget.attrs['class'] += ' form-control'
            else:
                field.widget.attrs['class'] = 'form-control'
            if field_name not in ('role', 'company'):
                field.widget.attrs['placeholder'] = f'Enter {field_name.replace("_", " ")}'

        self.fields['username'].widget.attrs['placeholder'] = 'Choose a username'
        self.fields['password1'].widget.attrs['placeholder'] = 'Enter password'
        self.fields['password2'].widget.attrs['placeholder'] = 'Confirm password'

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
            UserProfile.objects.create(
                user=user,
                role=self.cleaned_data['role'],
                company=self.cleaned_data['company']
            )
        return user


class UserLoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter your username',
        'autofocus': True
    }))
    password = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter your password'
    }))
    error_messages = {
        'invalid_login': 'Invalid username or password. Please try again.',
        'inactive': 'This account is inactive. Please contact administrator.',
    }


class UserProfileUpdateForm(forms.Form):
    first_name = forms.CharField(max_length=30, required=True, widget=forms.TextInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter your first name'
    }))
    last_name = forms.CharField(max_length=30, required=True, widget=forms.TextInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter your last name'
    }))
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter your email address'
    }))
    role = forms.ChoiceField(choices=UserRole.choices, required=True, widget=forms.Select(attrs={
        'class': 'form-select'
    }))
    company = forms.ModelChoiceField(queryset=Company.objects.all(), required=True, widget=forms.Select(attrs={
        'class': 'form-select'
    }))

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if hasattr(field.widget, 'attrs'):
                field.widget.attrs['class'] = field.widget.attrs.get('class', '') + ' form-control-lg'

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if self.user and User.objects.filter(email=email).exclude(id=self.user.id).exists():
            raise forms.ValidationError('Email already exists.')
        return email


class ChangePasswordForm(forms.Form):
    current_password = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'form-control form-control-lg',
        'placeholder': 'Enter your current password'
    }))
    new_password = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'form-control form-control-lg',
        'placeholder': 'Enter new password'
    }))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'form-control form-control-lg',
        'placeholder': 'Confirm new password'
    }))

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

    def clean_current_password(self):
        current_password = self.cleaned_data.get('current_password')
        if self.user and not self.user.check_password(current_password):
            raise forms.ValidationError('Current password is incorrect.')
        return current_password

    def clean_confirm_password(self):
        new_password = self.cleaned_data.get('new_password')
        confirm_password = self.cleaned_data.get('confirm_password')
        if new_password != confirm_password:
            raise forms.ValidationError('New passwords do not match.')
        return confirm_password

    def clean_new_password(self):
        new_password = self.cleaned_data.get('new_password')
        if len(new_password) < 6:
            raise forms.ValidationError('Password must be at least 6 characters long.')
        return new_password


# ==================== ADMIN USER MANAGEMENT ====================

class AdminUserCreateForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter email address'
    }))
    first_name = forms.CharField(max_length=30, required=True, widget=forms.TextInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter first name'
    }))
    last_name = forms.CharField(max_length=30, required=True, widget=forms.TextInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter last name'
    }))
    role = forms.ChoiceField(choices=UserRole.choices, required=True, widget=forms.Select(attrs={
        'class': 'form-select'
    }))
    company = forms.ModelChoiceField(queryset=Company.objects.all(), required=False, widget=forms.Select(attrs={
        'class': 'form-select'
    }))

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if field_name not in ('role', 'company'):
                field.widget.attrs['class'] = 'form-control'
            if field_name == 'username':
                field.widget.attrs['placeholder'] = 'Choose a username'
            elif field_name == 'password1':
                field.widget.attrs['placeholder'] = 'Enter password'
            elif field_name == 'password2':
                field.widget.attrs['placeholder'] = 'Confirm password'

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
            UserProfile.objects.create(
                user=user,
                role=self.cleaned_data['role'],
                company=self.cleaned_data['company']
            )
        return user


class AdminUserUpdateForm(forms.ModelForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter email address'
    }))
    first_name = forms.CharField(max_length=30, required=True, widget=forms.TextInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter first name'
    }))
    last_name = forms.CharField(max_length=30, required=True, widget=forms.TextInput(attrs={
        'class': 'form-control',
        'placeholder': 'Enter last name'
    }))
    role = forms.ChoiceField(choices=UserRole.choices, required=True, widget=forms.Select(attrs={
        'class': 'form-select'
    }))
    company = forms.ModelChoiceField(queryset=Company.objects.all(), required=False, widget=forms.Select(attrs={
        'class': 'form-select'
    }))
    is_active = forms.BooleanField(required=False, widget=forms.CheckboxInput(attrs={
        'class': 'form-check-input'
    }))

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'is_active']

    def __init__(self, *args, **kwargs):
        self.user_id = kwargs.pop('user_id', None)
        super().__init__(*args, **kwargs)
        # Add form-control class to all fields except role, company, is_active
        for field_name, field in self.fields.items():
            if field_name not in ('role', 'company', 'is_active'):
                field.widget.attrs['class'] = 'form-control'
        # Set initial profile values
        if self.instance and self.instance.pk:
            profile = self.instance.profile
            self.fields['role'].initial = profile.role
            self.fields['company'].initial = profile.company

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exclude(pk=self.user_id).exists():
            raise forms.ValidationError('Username already exists.')
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exclude(pk=self.user_id).exists():
            raise forms.ValidationError('Email already exists.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
            profile = user.profile
            profile.role = self.cleaned_data['role']
            profile.company = self.cleaned_data['company']
            profile.save()
        return user


class UserRoleUpdateForm(forms.Form):
    role = forms.ChoiceField(choices=UserRole.choices, required=True, widget=forms.Select(attrs={
        'class': 'form-select'
    }))
    company = forms.ModelChoiceField(queryset=Company.objects.all(), required=False, widget=forms.Select(attrs={
        'class': 'form-select'
    }))

    def __init__(self, *args, **kwargs):
        self.user_id = kwargs.pop('user_id', None)
        super().__init__(*args, **kwargs)
        if self.user_id:
            user = User.objects.get(pk=self.user_id)
            self.fields['role'].initial = user.profile.role
            self.fields['company'].initial = user.profile.company


# ==================== CORE MODELS FORMS ====================

class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = '__all__'
        widgets = {
            'created_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'updated_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }


class BankAccountForm(forms.ModelForm):
    class Meta:
        model = BankAccount
        fields = ['bank_name', 'account_number', 'account_title', 'branch']
        widgets = {
            'bank_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Habib Bank'}),
            'account_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 1234-5678-90'}),
            'account_title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., ABC Company'}),
            'branch': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Main Branch'}),
        }

# ==================== INVENTORY FORMS ====================

class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = '__all__'
        widgets = {
            'rate_per_unit': forms.NumberInput(attrs={'step': '0.01'}),
            'stock_quantity': forms.NumberInput(attrs={'step': '0.01'}),
            'min_stock_level': forms.NumberInput(attrs={'step': '0.01'}),
            'created_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'updated_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }


class StockMovementForm(forms.ModelForm):
    MOVEMENT_CHOICES = [
        ('IN', 'IN  (Add to stock)'),
        ('OUT', 'OUT  (Remove from stock)'),
        ('ADJUSTMENT', 'ADJUSTMENT  (Set exact stock)'),
    ]
    movement_type = forms.ChoiceField(choices=MOVEMENT_CHOICES, widget=forms.Select(attrs={'class': 'form-control'}))
    quantity = forms.DecimalField(min_value=0, widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}))

    class Meta:
        model = StockMovement
        fields = ['item', 'movement_type', 'quantity', 'reference_type', 'reference_id', 'notes']
        widgets = {
            'item': forms.Select(attrs={'class': 'form-control'}),
            'reference_type': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., PO, Invoice'}),
            'reference_id': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Reference number'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Optional notes'}),
        }


# ==================== CLIENT FORMS ====================

class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = '__all__'
        widgets = {
            'opening_balance': forms.NumberInput(attrs={'step': '0.01'}),
            'created_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'updated_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }


class SupplyForm(forms.ModelForm):
    class Meta:
        model = Supply
        fields = '__all__'
        widgets = {
            'supply_date': forms.DateInput(attrs={'type': 'date'}),
            'quantity': forms.NumberInput(attrs={'step': '0.01'}),
            'rate': forms.NumberInput(attrs={'step': '0.01'}),
            'total_amount': forms.NumberInput(attrs={'step': '0.01'}),
            'created_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }


# ==================== PURCHASE ORDER FORMS ====================

class PurchaseOrderForm(forms.ModelForm):
    class Meta:
        model = PurchaseOrder
        fields = ['po_number', 'client', 'po_date', 'po_amount', 'document', 'status']
        widgets = {
            'po_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'PO-2024-001'}),
            'client': forms.Select(attrs={'class': 'form-select'}),
            'po_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'po_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'readonly': 'readonly'}),
            'document': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }


class POItemForm(forms.ModelForm):
    class Meta:
        model = POItem
        fields = ['item', 'quantity', 'rate', 'amount']
        widgets = {
            'item': forms.Select(attrs={'class': 'form-select'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'step': '1'}),
            'rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'readonly': 'readonly'}),
        }


# ==================== DELIVERY CHALLAN FORMS ====================

class DeliveryChallanForm(forms.ModelForm):
    class Meta:
        model = DeliveryChallan
        fields = ['client', 'po', 'delivery_date', 'vehicle_info', 'transport_info', 'description']
        widgets = {
            'client': forms.Select(attrs={'class': 'form-control'}),
            'po': forms.Select(attrs={'class': 'form-control'}),
            'delivery_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'vehicle_info': forms.TextInput(attrs={'class': 'form-control'}),
            'transport_info': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class DCItemForm(forms.ModelForm):
    class Meta:
        model = DCItem
        fields = ['item', 'quantity', 'rate', 'amount']
        widgets = {
            'item': forms.Select(attrs={'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'step': '1'}),
            'rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'readonly': 'readonly'}),
        }


class ReceivingCopyForm(forms.ModelForm):
    class Meta:
        model = ReceivingCopy
        fields = '__all__'
        widgets = {
            'received_date': forms.DateInput(attrs={'type': 'date'}),
            'created_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }


# ==================== INVOICE FORMS ====================

class InvoiceForm(forms.ModelForm):
    class Meta:
        model = Invoice
        fields = ['client', 'po', 'invoice_date', 'tax', 'description']
        widgets = {
            'client': forms.Select(attrs={'class': 'form-select'}),
            'po': forms.Select(attrs={'class': 'form-select'}),
            'invoice_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'tax': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def clean_tax(self):
        return self.cleaned_data.get('tax') or 0


class InvoiceItemForm(forms.ModelForm):
    class Meta:
        model = InvoiceItem
        fields = ['item', 'description', 'quantity', 'rate', 'amount']
        widgets = {
            'item': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.TextInput(attrs={'class': 'form-control'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'step': '1'}),
            'rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'readonly': 'readonly'}),
        }


class BillingRecordForm(forms.ModelForm):
    class Meta:
        model = BillingRecord
        fields = '__all__'
        widgets = {
            'dispatch_date': forms.DateInput(attrs={'type': 'date'}),
            'created_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }


class FreightBillForm(forms.ModelForm):
    class Meta:
        model = FreightBill
        fields = '__all__'
        widgets = {
            'amount': forms.NumberInput(attrs={'step': '0.01'}),
            'created_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }


# ==================== PAYMENT & CHEQUE FORMS ====================

class ClientPaymentForm(forms.ModelForm):
    class Meta:
        model = ClientPayment
        fields = ['client', 'invoice', 'amount_received', 'deduction_rate', 'deduction_amount',
                  'net_amount_received', 'payment_date', 'payment_mode', 'cheque_number',
                  'reference_number', 'bank_details', 'receiving_date', 'deposit_date', 'receipt_image']
        widgets = {
            'client': forms.Select(attrs={'class': 'form-control', 'id': 'id_client'}),
            'invoice': forms.Select(attrs={'class': 'form-control', 'id': 'id_invoice'}),
            'amount_received': forms.NumberInput(attrs={'class': 'form-control', 'id': 'id_amount_received', 'step': '0.01'}),
            'deduction_rate': forms.NumberInput(attrs={'class': 'form-control', 'id': 'id_deduction_rate', 'step': '0.01'}),
            'deduction_amount': forms.NumberInput(attrs={'class': 'form-control', 'id': 'id_deduction_amount', 'step': '0.01', 'readonly': 'readonly'}),
            'net_amount_received': forms.NumberInput(attrs={'class': 'form-control', 'id': 'id_net_amount_received', 'step': '0.01', 'readonly': 'readonly'}),
            'payment_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'payment_mode': forms.Select(attrs={'class': 'form-control'}),
            'cheque_number': forms.TextInput(attrs={'class': 'form-control'}),
            'reference_number': forms.TextInput(attrs={'class': 'form-control'}),
            'bank_details': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'receiving_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'deposit_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'receipt_image': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        }

    def __init__(self, *args, **kwargs):
        self.company = kwargs.pop('company', None)
        super().__init__(*args, **kwargs)

        # Restrict clients to the current company
        if self.company:
            self.fields['client'].queryset = Client.objects.filter(company=self.company, status='ACTIVE')

        # For existing payment, keep its invoice in the queryset and disable client change
        if self.instance and self.instance.pk:
            client = self.instance.client
            if client:
                self.fields['invoice'].queryset = Invoice.objects.filter(client=client, company=client.company).order_by('-invoice_date')
                self.fields['client'].disabled = True   # prevent client change on edit
        else:
            self.fields['invoice'].queryset = Invoice.objects.none()

        # If client is submitted via POST (new payment), filter invoices dynamically
        if 'client' in self.data:
            try:
                client_id = int(self.data.get('client'))
                if self.company:
                    self.fields['invoice'].queryset = Invoice.objects.filter(client_id=client_id, company=self.company).order_by('-invoice_date')
            except (ValueError, TypeError):
                pass

class ChequeForm(forms.ModelForm):
    class Meta:
        model = Cheque
        fields = '__all__'
        widgets = {
            'cheque_date': forms.DateInput(attrs={'type': 'date'}),
            'amount': forms.NumberInput(attrs={'step': '0.01'}),
            'created_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }


# ==================== EXPENSE & LEDGER FORMS ====================

class ExpenseForm(forms.ModelForm):
    expense_type = forms.ChoiceField(choices=ExpenseCategory.choices, widget=forms.Select(attrs={'class': 'form-control', 'required': True}))

    class Meta:
        model = Expense
        fields = ['expense_type', 'client', 'date', 'gross_amount', 'tax_rate', 'description', 'attachment']
        widgets = {
            'client': forms.Select(attrs={'class': 'form-control'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'required': True}),
            'gross_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'required': True}),
            'tax_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'value': '0'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'attachment': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

    def clean_gross_amount(self):
        gross = self.cleaned_data.get('gross_amount')
        if gross is None or gross < 0:
            raise forms.ValidationError('Gross amount must be a positive number.')
        return gross

    def clean_tax_rate(self):
        rate = self.cleaned_data.get('tax_rate')
        if rate is None:
            return 0
        if rate < 0 or rate > 100:
            raise forms.ValidationError('Tax rate must be between 0 and 100.')
        return rate


class BankLedgerForm(forms.ModelForm):
    class Meta:
        model = BankLedger
        fields = ['bank_account', 'client', 'date', 'entry_type', 'debit', 'credit', 'description']
        widgets = {
            'bank_account': forms.Select(attrs={'class': 'form-control'}),
            'client': forms.Select(attrs={'class': 'form-control'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'entry_type': forms.Select(attrs={'class': 'form-control'}),
            'debit': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'credit': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def clean(self):
        cleaned_data = super().clean()
        debit = cleaned_data.get('debit', 0)
        credit = cleaned_data.get('credit', 0)
        if debit > 0 and credit > 0:
            raise forms.ValidationError('Cannot have both Debit and Credit in the same entry.')
        if debit == 0 and credit == 0:
            raise forms.ValidationError('Either Debit or Credit must be greater than zero.')
        return cleaned_data


class CashLedgerForm(forms.ModelForm):
    class Meta:
        model = CashLedger
        fields = ['date', 'cash_in', 'cash_out', 'description']
        widgets = {
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'cash_in': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'cash_out': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def clean(self):
        cleaned_data = super().clean()
        cash_in = cleaned_data.get('cash_in', 0)
        cash_out = cleaned_data.get('cash_out', 0)
        if cash_in > 0 and cash_out > 0:
            raise forms.ValidationError('Cannot have both Cash In and Cash Out in the same entry.')
        if cash_in == 0 and cash_out == 0:
            raise forms.ValidationError('Either Cash In or Cash Out must be greater than zero.')
        return cleaned_data


class DepositForm(forms.ModelForm):
    class Meta:
        model = Deposit
        fields = '__all__'
        widgets = {
            'amount': forms.NumberInput(attrs={'step': '0.01'}),
            'date': forms.DateInput(attrs={'type': 'date'}),
            'created_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }


# ==================== TAX CONFIGURATION FORMS ====================

class TaxConfigurationForm(forms.ModelForm):
    class Meta:
        model = TaxConfiguration
        fields = '__all__'
        widgets = {
            'rate': forms.NumberInput(attrs={'step': '0.0001'}),
            'created_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'updated_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }


class ClientTaxInfoForm(forms.ModelForm):
    class Meta:
        model = ClientTaxInfo
        fields = '__all__'
        widgets = {
            'custom_rate': forms.NumberInput(attrs={'step': '0.0001'}),
            'net_amount': forms.NumberInput(attrs={'step': '0.01'}),
            'paid_amount': forms.NumberInput(attrs={'step': '0.01'}),
            'balance': forms.NumberInput(attrs={'step': '0.01'}),
            'effective_from': forms.DateInput(attrs={'type': 'date'}),
            'effective_to': forms.DateInput(attrs={'type': 'date'}),
            'created_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'updated_at': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }