from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from .models import *

# User Profile Inline
class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'User Profile'

# Custom User Admin
class CustomUserAdmin(UserAdmin):
    inlines = [UserProfileInline]
    list_display = ['username', 'email', 'first_name', 'last_name', 'is_staff', 'get_role']
    list_filter = ['is_staff', 'is_active', 'profile__role']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    
    def get_role(self, obj):
        return obj.profile.role if hasattr(obj, 'profile') else 'No Role'
    get_role.short_description = 'Role'

# Unregister default User admin and register custom one
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)

# Company Admin
@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ['name', 'ntn', 'phone', 'email', 'created_at']
    search_fields = ['name', 'ntn', 'email']
    list_filter = ['created_at']

# UserProfile Admin
@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'company', 'role']
    list_filter = ['role', 'company']
    search_fields = ['user__username', 'user__email']

# BankAccount Admin
@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    list_display = ['bank_name', 'account_number', 'account_title', 'company']
    search_fields = ['bank_name', 'account_number']
    list_filter = ['company']

# Item Admin
@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ['item_name', 'brand', 'unit', 'rate_per_unit', 'stock_quantity', 'is_active']
    search_fields = ['item_name', 'brand', 'tender_item_number']
    list_filter = ['is_active', 'company', 'unit']
    readonly_fields = ['created_at', 'updated_at']

# StockMovement Admin
@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ['item', 'movement_type', 'quantity', 'reference_type', 'created_at']
    list_filter = ['movement_type', 'reference_type', 'created_at']
    search_fields = ['item__item_name', 'notes']
    readonly_fields = ['created_at']

# Client Admin
@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['name', 'client_type', 'contact_number', 'status', 'region']
    search_fields = ['name', 'contact_number', 'ntn', 'strn']
    list_filter = ['client_type', 'status', 'region', 'district']
    readonly_fields = ['created_at', 'updated_at']

# Supply Admin
@admin.register(Supply)
class SupplyAdmin(admin.ModelAdmin):
    list_display = ['client', 'supply_date', 'product', 'quantity', 'total_amount']
    list_filter = ['supply_date', 'client']
    search_fields = ['client__name', 'product']
    readonly_fields = ['created_at']

# PurchaseOrder Admin
class POItemInline(admin.TabularInline):
    model = POItem
    extra = 1
    fields = ['item', 'quantity', 'rate', 'amount']
    # No readonly_fields because POItem doesn't have created_at

@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ['po_number', 'client', 'po_date', 'po_amount', 'status', 'created_at']
    list_filter = ['status', 'po_date', 'created_at']
    search_fields = ['po_number', 'client__name']
    readonly_fields = ['created_at']
    inlines = [POItemInline]
    fieldsets = (
        ('Order Information', {
            'fields': ('company', 'client', 'po_number', 'po_date', 'po_amount')
        }),
        ('Additional Information', {
            'fields': ('document_path', 'status')
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )

# DeliveryChallan Admin
class DCItemInline(admin.TabularInline):
    model = DCItem
    extra = 1
    fields = ['item', 'quantity', 'rate', 'amount']
    # No readonly_fields because DCItem doesn't have created_at

@admin.register(DeliveryChallan)
class DeliveryChallanAdmin(admin.ModelAdmin):
    list_display = ['challan_number', 'client', 'delivery_date', 'po', 'created_at']
    list_filter = ['delivery_date', 'created_at']
    search_fields = ['challan_number', 'client__name']
    readonly_fields = ['created_at']
    inlines = [DCItemInline]

# ReceivingCopy Admin
@admin.register(ReceivingCopy)
class ReceivingCopyAdmin(admin.ModelAdmin):
    list_display = ['delivery_challan', 'received_date', 'created_at']
    list_filter = ['received_date']
    search_fields = ['delivery_challan__challan_number']
    readonly_fields = ['created_at']

# Invoice Admin
class InvoiceItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 1
    fields = ['item', 'supply', 'delivery_challan', 'description', 'quantity', 'rate', 'amount']
    # No readonly_fields because InvoiceItem doesn't have created_at

@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ['invoice_number', 'client', 'invoice_date', 'gross_amount', 'tax', 'net_amount', 'created_at']
    list_filter = ['invoice_date', 'created_at']
    search_fields = ['invoice_number', 'client__name']
    readonly_fields = ['created_at']
    inlines = [InvoiceItemInline]
    fieldsets = (
        ('Invoice Information', {
            'fields': ('company', 'client', 'po', 'invoice_number', 'invoice_date')
        }),
        ('Amount Details', {
            'fields': ('gross_amount', 'tax', 'net_amount')
        }),
        ('Additional Information', {
            'fields': ('description', 'generated_pdf_path')
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )

# BillingRecord Admin
@admin.register(BillingRecord)
class BillingRecordAdmin(admin.ModelAdmin):
    list_display = ['invoice', 'courier_name', 'tracking_number', 'dispatch_date']
    list_filter = ['dispatch_date']
    search_fields = ['invoice__invoice_number', 'courier_name', 'tracking_number']
    readonly_fields = ['created_at']

# FreightBill Admin
@admin.register(FreightBill)
class FreightBillAdmin(admin.ModelAdmin):
    list_display = ['invoice', 'transporter_name', 'amount', 'created_at']
    list_filter = ['invoice']
    search_fields = ['transporter_name', 'invoice__invoice_number']
    readonly_fields = ['created_at']

# ClientPayment Admin
@admin.register(ClientPayment)
class ClientPaymentAdmin(admin.ModelAdmin):
    list_display = ['client', 'invoice', 'amount_received', 'net_amount_received', 'payment_date', 'payment_mode']
    list_filter = ['payment_mode', 'payment_date', 'client']
    search_fields = ['client__name', 'invoice__invoice_number', 'cheque_number']
    readonly_fields = ['created_at']

# Cheque Admin
@admin.register(Cheque)
class ChequeAdmin(admin.ModelAdmin):
    list_display = ['cheque_number', 'client', 'bank', 'amount', 'cheque_date', 'status']
    list_filter = ['status', 'bank', 'cheque_date']
    search_fields = ['cheque_number', 'client__name']
    readonly_fields = ['created_at']

# Expense Admin
@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ['expense_type', 'client', 'date', 'gross_amount', 'net_amount']
    list_filter = ['expense_type', 'date', 'client']
    search_fields = ['expense_type', 'description']
    readonly_fields = ['created_at']

# BankLedger Admin
@admin.register(BankLedger)
class BankLedgerAdmin(admin.ModelAdmin):
    list_display = ['client', 'date', 'entry_type', 'transaction_type', 'debit', 'credit', 'balance']
    list_filter = ['entry_type', 'transaction_type', 'date']
    search_fields = ['client__name', 'description']
    readonly_fields = ['created_at']

# CashLedger Admin
@admin.register(CashLedger)
class CashLedgerAdmin(admin.ModelAdmin):
    list_display = ['date', 'description', 'cash_in', 'cash_out', 'balance']
    list_filter = ['date']
    search_fields = ['description']
    readonly_fields = ['created_at']

# Deposit Admin
@admin.register(Deposit)
class DepositAdmin(admin.ModelAdmin):
    list_display = ['client', 'amount', 'bank_account', 'date', 'reference']
    list_filter = ['date', 'bank_account']
    search_fields = ['client__name', 'reference']
    readonly_fields = ['created_at']

# TaxConfiguration Admin
@admin.register(TaxConfiguration)
class TaxConfigurationAdmin(admin.ModelAdmin):
    list_display = ['name', 'tax_type', 'rate', 'is_deductible', 'status']
    list_filter = ['tax_type', 'status', 'is_deductible']
    search_fields = ['name']
    readonly_fields = ['created_at', 'updated_at']

# ClientTaxInfo Admin
@admin.register(ClientTaxInfo)
class ClientTaxInfoAdmin(admin.ModelAdmin):
    list_display = ['client', 'tax_config', 'custom_rate', 'net_amount', 'balance', 'is_exempt']
    list_filter = ['is_exempt', 'effective_from', 'tax_config']
    search_fields = ['client__name', 'tax_config__name']
    readonly_fields = ['created_at', 'updated_at']

# POItem Admin (if you need separate admin)
@admin.register(POItem)
class POItemAdmin(admin.ModelAdmin):
    list_display = ['purchase_order', 'item', 'quantity', 'rate', 'amount']
    list_filter = ['purchase_order']
    search_fields = ['purchase_order__po_number', 'item__item_name']
    # No readonly_fields because POItem doesn't have created_at

# DCItem Admin (if you need separate admin)
@admin.register(DCItem)
class DCItemAdmin(admin.ModelAdmin):
    list_display = ['delivery_challan', 'item', 'quantity', 'rate', 'amount']
    list_filter = ['delivery_challan']
    search_fields = ['delivery_challan__challan_number', 'item__item_name']
    # No readonly_fields because DCItem doesn't have created_at

# InvoiceItem Admin (if you need separate admin)
@admin.register(InvoiceItem)
class InvoiceItemAdmin(admin.ModelAdmin):
    list_display = ['invoice', 'item', 'supply', 'delivery_challan', 'description', 'quantity', 'rate', 'amount']
    list_filter = ['invoice']
    search_fields = ['invoice__invoice_number', 'item__item_name']
    # No readonly_fields because InvoiceItem doesn't have created_at