from django.db import models
from django.contrib.auth.models import User
from decimal import Decimal
from datetime import date


# ==================== ENUMS (TextChoices) ====================

class ClientType(models.TextChoices):
    DISTRICT_OFFICE = 'District Office', 'District Office'
    PRIVATE = 'Private', 'Private'
    OTHER = 'Other', 'Other'


class Status(models.TextChoices):
    ACTIVE = 'Active', 'Active'
    INACTIVE = 'Inactive', 'Inactive'


class POStatus(models.TextChoices):
    OPEN = 'Open', 'Open'
    COMPLETED = 'Completed', 'Completed'
    CANCELLED = 'Cancelled', 'Cancelled'


class PaymentMode(models.TextChoices):
    CHEQUE = 'Cheque', 'Cheque'
    BANK = 'Bank', 'Bank'
    CASH = 'Cash', 'Cash'


class TransactionType(models.TextChoices):
    CASH = 'Cash', 'Cash'
    CHEQUE = 'Cheque', 'Cheque'
    TRANSFER = 'Transfer', 'Transfer'


class EntryType(models.TextChoices):
    RECEIPT = 'Receipt', 'Receipt'
    PAYMENT = 'Payment', 'Payment'
    ADJUSTMENT = 'Adjustment', 'Adjustment'


class ChequeStatus(models.TextChoices):
    RECEIVED = 'Received', 'Received'
    CLEARED = 'Cleared', 'Cleared'
    BOUNCED = 'Bounced', 'Bounced'


class ExpenseCategory(models.TextChoices):
    TRANSPORT = 'Transport', 'Transport'
    OFFICE_EXPENSE = 'Office Expense', 'Office Expense'
    PURCHASE = 'Purchase', 'Purchase'
    UTILITY_BILLS = 'Utility Bills', 'Utility Bills'
    POL = 'POL', 'POL'
    SALARY = 'Salary', 'Salary'
    OTHER = 'Other', 'Other'


class UserRole(models.TextChoices):
    ADMIN = 'Admin', 'Admin'
    ACCOUNTS_USER = 'Accounts User', 'Accounts User'
    DATA_ENTRY_USER = 'Data Entry User', 'Data Entry User'
    VIEW_ONLY_USER = 'View-only User', 'View-only User'


class TaxType(models.TextChoices):
    FIXED = 'FIXED', 'FIXED'
    PERCENTAGE = 'PERCENTAGE', 'PERCENTAGE'


class TaxStatus(models.TextChoices):
    ACTIVE = 'ACTIVE', 'ACTIVE'
    INACTIVE = 'INACTIVE', 'INACTIVE'


# ==================== CORE MODELS ====================

class Company(models.Model):
    name = models.CharField(max_length=200)
    ntn = models.CharField(max_length=50, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    contact_details = models.TextField(blank=True, null=True)
    phone = models.CharField(max_length=50, blank=True, null=True)
    email = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'companies'

    def __str__(self):
        return self.name


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True)
    role = models.CharField(max_length=50, choices=UserRole.choices, default=UserRole.DATA_ENTRY_USER)

    class Meta:
        db_table = 'user_profiles'

    def __str__(self):
        return f"{self.user.username} - {self.role}"

    def has_permission(self, permission):
        if self.role == UserRole.ADMIN:
            return True
        elif self.role == UserRole.ACCOUNTS_USER:
            return permission in ['view', 'create', 'edit', 'delete', 'upload', 'report']
        elif self.role == UserRole.DATA_ENTRY_USER:
            return permission in ['view', 'create', 'edit', 'upload']
        return permission == 'view'



class BankAccount(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='bank_accounts')
    bank_name = models.CharField(max_length=200)
    account_number = models.CharField(max_length=50)
    account_title = models.CharField(max_length=200, blank=True, null=True)
    branch = models.CharField(max_length=200, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'bank_accounts'

    def __str__(self):
        return f"{self.bank_name} - {self.account_number}"


# ==================== INVENTORY ====================

class Item(models.Model):
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='items')
    tender_item_number = models.CharField(max_length=50, blank=True, null=True)
    item_name = models.CharField(max_length=500)
    brand = models.CharField(max_length=200, blank=True, null=True)
    unit = models.CharField(max_length=50, default='units')
    rate_per_unit = models.DecimalField(max_digits=15, decimal_places=2)
    stock_quantity = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    min_stock_level = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'items'

    def __str__(self):
        return self.item_name


class StockMovement(models.Model):
    MOVEMENT_TYPES = [
        ('IN', 'IN'),
        ('OUT', 'OUT'),
        ('ADJUSTMENT', 'Adjustment'),
    ]
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='stock_movements')
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='stock_movements')
    movement_type = models.CharField(max_length=50, choices=MOVEMENT_TYPES)
    quantity = models.DecimalField(max_digits=15, decimal_places=2)
    reference_type = models.CharField(max_length=50, blank=True, null=True)
    reference_id = models.IntegerField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='stock_movements')

    class Meta:
        db_table = 'stock_movements'


# ==================== CLIENTS & SUPPLY ====================

class Client(models.Model):
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='clients')
    name = models.CharField(max_length=200)
    client_type = models.CharField(max_length=50, choices=ClientType.choices)
    address = models.TextField(blank=True, null=True)
    contact_person = models.CharField(max_length=200, blank=True, null=True)
    contact_number = models.CharField(max_length=50, blank=True, null=True)
    ntn = models.CharField(max_length=50, blank=True, null=True)
    strn = models.CharField(max_length=50, blank=True, null=True)
    opening_balance = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    region = models.CharField(max_length=100, blank=True, null=True)
    district = models.CharField(max_length=100, blank=True, null=True)
    store_incharge = models.CharField(max_length=200, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'clients'

    def __str__(self):
        return self.name


class Supply(models.Model):
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='supplies')
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='supplies')
    supply_date = models.DateField()
    product = models.CharField(max_length=200)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    rate = models.DecimalField(max_digits=15, decimal_places=2)
    total_amount = models.DecimalField(max_digits=15, decimal_places=2)
    remarks = models.TextField(blank=True, null=True)
    attachment_path = models.CharField(max_length=500, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'supplies'

    def __str__(self):
        return f"{self.client.name} - {self.supply_date}"


# ==================== PURCHASE ORDERS ====================

class PurchaseOrder(models.Model):
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='purchase_orders')
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='purchase_orders')
    po_number = models.CharField(max_length=100, unique=True)
    po_date = models.DateField()
    po_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    document = models.FileField(upload_to='purchase_orders/', null=True, blank=True)
    status = models.CharField(max_length=20, choices=POStatus.choices, default=POStatus.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'purchase_orders'

    def __str__(self):
        return f"{self.po_number} - {self.client.name}"


class POItem(models.Model):
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='po_items')
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name='po_items')
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='po_items')
    quantity = models.IntegerField()
    rate = models.DecimalField(max_digits=15, decimal_places=2)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'po_items'


# ==================== DELIVERY CHALLANS ====================

class DeliveryChallan(models.Model):
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='delivery_challans')
    challan_number = models.CharField(max_length=100, unique=True)
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='delivery_challans')
    po = models.ForeignKey(PurchaseOrder, on_delete=models.SET_NULL, null=True, blank=True, related_name='delivery_challans')
    delivery_date = models.DateField()
    vehicle_info = models.CharField(max_length=200, blank=True, null=True)
    transport_info = models.CharField(max_length=200, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    generated_pdf_path = models.CharField(max_length=500, blank=True, null=True)
    signed_copy_path = models.CharField(max_length=500, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'delivery_challans'

    def __str__(self):
        return self.challan_number

    def save(self, *args, **kwargs):
        if not self.challan_number:
            last_dc = DeliveryChallan.objects.order_by('-id').first()
            if last_dc:
                last_id = int(last_dc.challan_number.split('-')[-1])
                new_id = last_id + 1
            else:
                new_id = 1
            self.challan_number = f"DC-{new_id:04d}"
        super().save(*args, **kwargs)


class DCItem(models.Model):
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='dc_items')
    delivery_challan = models.ForeignKey(DeliveryChallan, on_delete=models.CASCADE, related_name='dc_items')
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='dc_items')
    quantity = models.IntegerField()
    rate = models.DecimalField(max_digits=15, decimal_places=2)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'dc_items'


class ReceivingCopy(models.Model):
    delivery_challan = models.OneToOneField(DeliveryChallan, on_delete=models.CASCADE, related_name='receiving_copy')
    document_path = models.CharField(max_length=500, blank=True, null=True)
    received_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'receiving_copies'


# ==================== INVOICES ====================

class Invoice(models.Model):
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='invoices')
    invoice_number = models.CharField(max_length=100, unique=True)
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='invoices')
    po = models.ForeignKey(PurchaseOrder, on_delete=models.SET_NULL, null=True, blank=True, related_name='invoices')
    invoice_date = models.DateField()
    gross_amount = models.DecimalField(max_digits=15, decimal_places=2)
    tax = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    net_amount = models.DecimalField(max_digits=15, decimal_places=2)
    description = models.TextField(blank=True, null=True)
    generated_pdf_path = models.CharField(max_length=500, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'invoices'

    def __str__(self):
        return self.invoice_number

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            last_invoice = Invoice.objects.order_by('-id').first()
            if last_invoice:
                last_id = int(last_invoice.invoice_number.split('-')[-1])
                new_id = last_id + 1
            else:
                new_id = 1
            self.invoice_number = f"INV-{new_id:04d}"
        super().save(*args, **kwargs)


class InvoiceItem(models.Model):
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='invoice_items')
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='items')
    item = models.ForeignKey(Item, on_delete=models.SET_NULL, null=True, blank=True, related_name='invoice_items')
    supply = models.ForeignKey(Supply, on_delete=models.SET_NULL, null=True, blank=True, related_name='invoice_items')
    delivery_challan = models.ForeignKey(DeliveryChallan, on_delete=models.SET_NULL, null=True, blank=True, related_name='invoice_items')
    description = models.CharField(max_length=500, blank=True, null=True)
    quantity = models.IntegerField(blank=True, null=True)
    rate = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    amount = models.DecimalField(max_digits=15, decimal_places=2)

    class Meta:
        db_table = 'invoice_items'


class BillingRecord(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='billing_records')
    courier_name = models.CharField(max_length=200, blank=True, null=True)
    tracking_number = models.CharField(max_length=100, blank=True, null=True)
    dispatch_date = models.DateField()
    receipt_path = models.CharField(max_length=500, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'billing_records'


class FreightBill(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='freight_bills')
    transporter_name = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    bill_copy_path = models.CharField(max_length=500, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'freight_bills'


# ==================== PAYMENTS & CHEQUES ====================

class ClientPayment(models.Model):
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='client_payments')
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='payments')
    invoice = models.ForeignKey(Invoice, on_delete=models.SET_NULL, null=True, blank=True, related_name='payments')
    invoice_amount = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    invoice_date = models.DateField(blank=True, null=True)
    amount_received = models.DecimalField(max_digits=15, decimal_places=2)
    deduction_rate = models.DecimalField(max_digits=5, decimal_places=2, default=5)
    deduction_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    net_amount_received = models.DecimalField(max_digits=15, decimal_places=2)
    balance = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    payment_date = models.DateField()
    payment_mode = models.CharField(max_length=20, choices=PaymentMode.choices)
    cheque_number = models.CharField(max_length=100, blank=True, null=True)
    bank_details = models.TextField(blank=True, null=True)
    receiving_date = models.DateField(blank=True, null=True)
    deposit_date = models.DateField(blank=True, null=True)
    receipt_image = models.FileField(upload_to='payment_receipts/', blank=True, null=True)
    reference_number = models.CharField(max_length=200, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'client_payments'


class Cheque(models.Model):
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='cheques')
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='cheques')
    cheque_number = models.CharField(max_length=100)
    bank = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    cheque_date = models.DateField()
    cheque_image_path = models.CharField(max_length=500, blank=True, null=True)
    status = models.CharField(max_length=20, choices=ChequeStatus.choices, default=ChequeStatus.RECEIVED)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'cheques'


# ==================== EXPENSES ====================

class Expense(models.Model):
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='expenses')
    client = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True, related_name='expenses')
    expense_type = models.CharField(max_length=100)
    date = models.DateField()
    gross_amount = models.DecimalField(max_digits=15, decimal_places=2)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    tax_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    net_amount = models.DecimalField(max_digits=15, decimal_places=2)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    description = models.TextField(blank=True, null=True)
    attachment = models.FileField(upload_to='expense_attachments/', blank=True, null=True)
    generated_pdf_path = models.CharField(max_length=500, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'expenses'


# ==================== LEDGERS ====================

class BankLedger(models.Model):
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='bank_ledger')
    bank_account = models.ForeignKey(BankAccount, on_delete=models.SET_NULL, null=True, blank=True, related_name='ledger_entries')
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='bank_transactions')
    date = models.DateField()
    entry_type = models.CharField(max_length=20, choices=EntryType.choices)
    transaction_type = models.CharField(max_length=20, choices=TransactionType.choices)
    transfer_date = models.DateField(blank=True, null=True)
    deposit_date = models.DateField(blank=True, null=True)
    received_date = models.DateField(blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    debit = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    credit = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    balance = models.DecimalField(max_digits=15, decimal_places=2)
    reference_type = models.CharField(max_length=50, blank=True, null=True)
    reference_id = models.CharField(max_length=100, blank=True, null=True)
    attachment_path = models.CharField(max_length=500, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'bank_ledger'


class CashLedger(models.Model):
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='cash_ledger')
    date = models.DateField()
    description = models.CharField(max_length=500)
    cash_in = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    cash_out = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    balance = models.DecimalField(max_digits=15, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'cash_ledger'


class Deposit(models.Model):
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='deposits')
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='deposits')
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    bank_account = models.ForeignKey(BankAccount, on_delete=models.CASCADE, related_name='deposits')
    date = models.DateField()
    reference = models.CharField(max_length=200, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'deposits'


# ==================== TAX CONFIGURATION ====================

class TaxConfiguration(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    tax_type = models.CharField(max_length=20, choices=TaxType.choices)
    rate = models.DecimalField(max_digits=10, decimal_places=4, blank=True, null=True)
    is_deductible = models.BooleanField(default=True)
    status = models.CharField(max_length=20, choices=TaxStatus.choices, default=TaxStatus.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tax_configurations'

    def __str__(self):
        return self.name


class ClientTaxInfo(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='tax_info')
    tax_config = models.ForeignKey(TaxConfiguration, on_delete=models.CASCADE, related_name='client_assignments')
    custom_rate = models.DecimalField(max_digits=10, decimal_places=4, blank=True, null=True)
    net_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    paid_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    balance = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    is_exempt = models.BooleanField(default=False)
    exemption_reason = models.TextField(blank=True, null=True)
    effective_from = models.DateField()
    effective_to = models.DateField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'client_tax_info'


# ==================== NOTIFICATIONS ====================

class Notification(models.Model):
    NOTIFICATION_TYPES = (
        ('low_stock', 'Low Stock Alert'),
        ('pending_invoice', 'Pending Invoice'),
        ('payment_received', 'Payment Received'),
        ('system', 'System Notification'),
        ('expense', 'Expense Alert'),
    )
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='notifications')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications', null=True, blank=True)
    notification_type = models.CharField(max_length=50, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    link = models.CharField(max_length=500, blank=True, null=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        db_table = 'notifications'

    def __str__(self):
        return self.title