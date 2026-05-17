from django.urls import path
from . import views

urlpatterns = [
    # ==================== AUTHENTICATION ====================
    path('login/', views.UserLoginView.as_view(), name='login'),
    path('logout/', views.UserLogoutView.as_view(), name='logout'),
    path('register/', views.UserRegistrationView.as_view(), name='register'),
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('profile/edit/', views.ProfileUpdateView.as_view(), name='profile_edit'),
    path('change-password/', views.ChangePasswordView.as_view(), name='change_password'),

    # ==================== DASHBOARD ====================
    path('', views.DashboardView.as_view(), name='dashboard'),

    # ==================== CLIENTS ====================
    path('clients/', views.ClientListView.as_view(), name='client_list'),
    path('clients/create/', views.ClientCreateView.as_view(), name='client_create'),
    path('clients/<int:pk>/', views.ClientDetailView.as_view(), name='client_detail'),
    path('clients/<int:pk>/edit/', views.ClientUpdateView.as_view(), name='client_update'),
    path('clients/<int:pk>/delete/', views.ClientDeleteView.as_view(), name='client_delete'),
    path('clients/csv-upload/', views.ClientCSVUploadView.as_view(), name='client_csv_upload'),
    path('clients/csv-export/', views.ClientCSVExportView.as_view(), name='client_csv_export'),
    path('clients/excel-export/', views.ClientExcelExportView.as_view(), name='client_excel_export'),
    path('clients/sample-csv/', views.download_sample_csv, name='download_sample_csv'),
    path('clients/statistics/', views.ClientStatisticsView.as_view(), name='client_statistics'),

    # ==================== INVENTORY ====================
    path('inventory/items/', views.ItemListView.as_view(), name='item_list'),
    path('inventory/items/create/', views.ItemCreateView.as_view(), name='item_create'),
    path('inventory/items/<int:pk>/', views.ItemDetailView.as_view(), name='item_detail'),
    path('inventory/items/<int:pk>/edit/', views.ItemUpdateView.as_view(), name='item_update'),
    path('inventory/items/<int:pk>/delete/', views.ItemDeleteView.as_view(), name='item_delete'),
    path('inventory/stock-movements/', views.StockMovementListView.as_view(), name='stock_movement_list'),
    path('inventory/stock-movements/create/', views.StockMovementCreateView.as_view(), name='stock_movement_create'),

    # ==================== PURCHASE ORDERS ====================
    path('purchase-orders/', views.PurchaseOrderListView.as_view(), name='purchase_order_list'),
    path('purchase-orders/create/', views.PurchaseOrderCreateView.as_view(), name='purchase_order_create'),
    path('purchase-orders/<int:pk>/', views.PurchaseOrderDetailView.as_view(), name='purchase_order_detail'),
    path('purchase-orders/<int:pk>/edit/', views.PurchaseOrderUpdateView.as_view(), name='purchase_order_update'),
    path('purchase-orders/<int:pk>/delete/', views.PurchaseOrderDeleteView.as_view(), name='purchase_order_delete'),
    # Create Invoice / DC directly from a PO
    path('purchase-orders/<int:pk>/create-invoice/', views.CreateInvoiceFromPOView.as_view(), name='create_invoice_from_po'),
    path('purchase-orders/<int:pk>/create-dc/', views.CreateDCFromPOView.as_view(), name='create_dc_from_po'),

    # ==================== INVOICES ====================
    path('invoices/', views.InvoiceListView.as_view(), name='invoice_list'),
    path('invoices/<int:pk>/', views.InvoiceDetailView.as_view(), name='invoice_detail'),
    path('invoices/create/', views.InvoiceCreateView.as_view(), name='invoice_create'),
    path('invoices/<int:pk>/edit/', views.InvoiceUpdateView.as_view(), name='invoice_update'),
    path('invoices/<int:pk>/delete/', views.InvoiceDeleteView.as_view(), name='invoice_delete'),
    path('invoices/<int:pk>/pdf/', views.InvoicePDFView.as_view(), name='invoice_pdf'),

    # ==================== DELIVERY CHALLANS ====================
    path('delivery-challans/', views.DeliveryChallanListView.as_view(), name='delivery_challan_list'),
    path('delivery-challans/<int:pk>/', views.DeliveryChallanDetailView.as_view(), name='delivery_challan_detail'),
    path('delivery-challans/create/', views.DeliveryChallanCreateView.as_view(), name='delivery_challan_create'),
    path('delivery-challans/<int:pk>/edit/', views.DeliveryChallanUpdateView.as_view(), name='delivery_challan_update'),
    path('delivery-challans/<int:pk>/delete/', views.DeliveryChallanDeleteView.as_view(), name='delivery_challan_delete'),
    path('delivery-challans/<int:pk>/pdf/', views.DeliveryChallanPDFView.as_view(), name='delivery_challan_pdf'),

    # ==================== PAYMENTS ====================
    path('payments/', views.ClientPaymentListView.as_view(), name='client_payment_list'),
    path('payments/<int:pk>/', views.ClientPaymentDetailView.as_view(), name='client_payment_detail'),
    path('payments/create/', views.ClientPaymentCreateView.as_view(), name='client_payment_create'),
    path('payments/<int:pk>/edit/', views.ClientPaymentUpdateView.as_view(), name='client_payment_update'),
    path('payments/<int:pk>/delete/', views.ClientPaymentDeleteView.as_view(), name='client_payment_delete'),
    path('api/client-invoices/', views.client_invoices_api, name='client_invoices_api'),

    # ==================== CHEQUES ====================
    path('cheques/', views.ChequeListView.as_view(), name='cheque_list'),
    path('cheques/<int:pk>/', views.ChequeDetailView.as_view(), name='cheque_detail'),
    path('cheques/create/', views.ChequeCreateView.as_view(), name='cheque_create'),
    path('cheques/<int:pk>/edit/', views.ChequeUpdateView.as_view(), name='cheque_update'),
    path('cheques/<int:pk>/delete/', views.ChequeDeleteView.as_view(), name='cheque_delete'),
    path('cheques/<int:pk>/status/', views.ChequeStatusUpdateView.as_view(), name='cheque_status_update'),

    # ==================== EXPENSES ====================
    path('expenses/', views.ExpenseListView.as_view(), name='expense_list'),
    path('expenses/<int:pk>/', views.ExpenseDetailView.as_view(), name='expense_detail'),
    path('expenses/create/', views.ExpenseCreateView.as_view(), name='expense_create'),
    path('expenses/<int:pk>/edit/', views.ExpenseUpdateView.as_view(), name='expense_update'),
    path('expenses/<int:pk>/delete/', views.ExpenseDeleteView.as_view(), name='expense_delete'),

    # ==================== BANK ACCOUNTS ====================
    path('bank-accounts/', views.BankAccountListView.as_view(), name='bank_account_list'),
    path('bank-accounts/create/', views.BankAccountCreateView.as_view(), name='bank_account_create'),
    path('bank-accounts/<int:pk>/edit/', views.BankAccountUpdateView.as_view(), name='bank_account_update'),
    path('bank-accounts/<int:pk>/delete/', views.BankAccountDeleteView.as_view(), name='bank_account_delete'),

    # ==================== LEDGERS ====================
    # Bank Ledger
    path('ledgers/bank/', views.BankLedgerListView.as_view(), name='bank_ledger_list'),
    path('ledgers/bank/create/', views.BankLedgerCreateView.as_view(), name='bank_ledger_create'),
    path('ledgers/bank/<int:pk>/delete/', views.BankLedgerDeleteView.as_view(), name='bank_ledger_delete'),
    # Cash Ledger
    path('ledgers/cash/', views.CashLedgerListView.as_view(), name='cash_ledger_list'),
    path('ledgers/cash/create/', views.CashLedgerCreateView.as_view(), name='cash_ledger_create'),
    path('ledgers/cash/<int:pk>/delete/', views.CashLedgerDeleteView.as_view(), name='cash_ledger_delete'),

    # ==================== REPORTS ====================
    path('reports/', views.ReportsDashboardView.as_view(), name='reports_dashboard'),
    path('reports/clients/', views.ClientReportView.as_view(), name='client_report'),
    path('reports/invoices/', views.InvoiceReportView.as_view(), name='invoice_report'),
    path('reports/payments/', views.PaymentReportView.as_view(), name='payment_report'),
    path('reports/expenses/', views.ExpenseReportView.as_view(), name='expense_report'),
    path('reports/purchase-orders/', views.POReportView.as_view(), name='po_report'),
    path('reports/profit-loss/', views.ProfitLossReportView.as_view(), name='profit_loss_report'),

    # ==================== EXCEL EXPORTS ====================
    path('export/clients/', views.ExportClientsView.as_view(), name='export_clients'),
    path('export/invoices/', views.ExportInvoicesView.as_view(), name='export_invoices'),
    path('export/payments/', views.ExportPaymentsView.as_view(), name='export_payments'),
    path('export/expenses/', views.ExportExpensesView.as_view(), name='export_expenses'),
    path('export/purchase-orders/', views.ExportPurchaseOrdersView.as_view(), name='export_purchase_orders'),
    path('export/profit-loss/', views.ExportProfitLossView.as_view(), name='export_profit_loss'),

    # ==================== NOTIFICATIONS ====================
    path('notifications/', views.NotificationListView.as_view(), name='notification_list'),
    path('notifications/mark-read/<int:pk>/', views.NotificationMarkReadView.as_view(), name='notification_mark_read'),
    path('notifications/mark-all-read/', views.NotificationMarkAllReadView.as_view(), name='notification_mark_all_read'),
    path('notifications/delete/<int:pk>/', views.NotificationDeleteView.as_view(), name='notification_delete'),

    # ==================== SETTINGS (Admin Only) ====================
    path('settings/', views.SettingsDashboardView.as_view(), name='settings_dashboard'),

    # Company management
    path('settings/companies/', views.CompanyListView.as_view(), name='company_list'),
    path('settings/companies/create/', views.CompanyCreateView.as_view(), name='company_create'),
    path('settings/companies/<int:pk>/edit/', views.CompanyUpdateView.as_view(), name='company_update'),
    path('settings/companies/<int:pk>/delete/', views.CompanyDeleteView.as_view(), name='company_delete'),

    # Tax configuration
    path('settings/taxes/', views.TaxConfigurationListView.as_view(), name='tax_configuration_list'),
    path('settings/taxes/create/', views.TaxConfigurationCreateView.as_view(), name='tax_configuration_create'),
    path('settings/taxes/<int:pk>/edit/', views.TaxConfigurationUpdateView.as_view(), name='tax_configuration_update'),
    path('settings/taxes/<int:pk>/delete/', views.TaxConfigurationDeleteView.as_view(), name='tax_configuration_delete'),

    # Bank accounts (alternate path under settings)
    path('settings/banks/', views.BankAccountListView.as_view(), name='settings_bank_account_list'),
    path('settings/banks/create/', views.BankAccountCreateView.as_view(), name='settings_bank_account_create'),
    path('settings/banks/<int:pk>/edit/', views.BankAccountUpdateView.as_view(), name='settings_bank_account_update'),
    path('settings/banks/<int:pk>/delete/', views.BankAccountDeleteView.as_view(), name='settings_bank_account_delete'),

    # User management
    path('settings/users/', views.UserManagementListView.as_view(), name='user_management'),
    path('settings/users/create/', views.UserCreateView.as_view(), name='user_create'),
    path('settings/users/<int:pk>/', views.UserDetailView.as_view(), name='user_detail'),
    path('settings/users/<int:pk>/edit/', views.UserUpdateView.as_view(), name='user_edit'),
    path('settings/users/<int:pk>/delete/', views.UserDeleteView.as_view(), name='user_delete'),
    path('settings/users/<int:pk>/toggle-status/', views.UserStatusToggleView.as_view(), name='user_toggle_status'),
    path('settings/users/<int:pk>/role/', views.UserRoleUpdateView.as_view(), name='user_role_update'),
]