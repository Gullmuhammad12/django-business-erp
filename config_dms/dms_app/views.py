from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.urls import reverse, reverse_lazy
from django.contrib import messages
from django.contrib.auth import login, authenticate, update_session_auth_hash
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import (
    ListView, DetailView, CreateView, UpdateView, DeleteView,
    TemplateView, FormView, View, RedirectView
)
from django.db.models import Sum, Count, Q, F
from django.db.models.functions import TruncMonth
from django.utils import timezone
from django.forms import inlineformset_factory

from datetime import datetime, timedelta
from decimal import Decimal
from io import BytesIO
import csv
import io

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT

# Local imports
from .models import *
from .forms import *
from .decorators import permission_required, role_required


# ============================================================================
# AUTHENTICATION VIEWS
# ============================================================================

class UserLoginView(LoginView):
    template_name = 'dms/accounts/login.html'
    authentication_form = UserLoginForm
    redirect_authenticated_user = True
    success_url = reverse_lazy('dashboard')

    def form_valid(self, form):
        messages.success(self.request, f'Welcome back {form.get_user().username}!')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Invalid username or password. Please try again.')
        return super().form_invalid(form)

    def get_success_url(self):
        return self.success_url


class UserRegistrationView(FormView):
    template_name = 'dms/accounts/register.html'
    form_class = UserRegistrationForm
    success_url = reverse_lazy('login')

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(self.request, 'Registration successful! Welcome to ERP System.')
        return redirect('dashboard')

    def form_invalid(self, form):
        for field, errors in form.errors.items():
            for error in errors:
                messages.error(self.request, f'{field}: {error}')
        return super().form_invalid(form)


class UserLogoutView(LogoutView):
    next_page = reverse_lazy('login')

    def dispatch(self, request, *args, **kwargs):
        messages.info(request, 'You have been logged out successfully.')
        return super().dispatch(request, *args, **kwargs)


class ProfileView(LoginRequiredMixin, TemplateView):
    template_name = 'dms/accounts/profile.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        if user.profile.role == 'Admin':
            stats = {
                'total_clients': Client.objects.count(),
                'total_invoices': Invoice.objects.count(),
            }
        else:
            stats = {
                'total_clients': Client.objects.filter(company=user.profile.company).count(),
                'total_invoices': Invoice.objects.filter(company=user.profile.company).count(),
            }
        context['user'] = user
        context['profile'] = user.profile
        context['stats'] = stats
        context['recent_activities'] = self.get_recent_activities(user)
        return context

    def get_recent_activities(self, user):
        activities = []
        try:
            if user.profile.role == 'Admin':
                recent_clients = Client.objects.all().order_by('-created_at')[:5]
                recent_invoices = Invoice.objects.all().order_by('-created_at')[:5]
            else:
                recent_clients = Client.objects.filter(company=user.profile.company).order_by('-created_at')[:5]
                recent_invoices = Invoice.objects.filter(company=user.profile.company).order_by('-created_at')[:5]
            for client in recent_clients:
                activities.append({
                    'type': 'create',
                    'description': f'Client added: {client.name}',
                    'created_at': client.created_at
                })
            for invoice in recent_invoices:
                activities.append({
                    'type': 'create',
                    'description': f'Invoice created: {invoice.invoice_number}',
                    'created_at': invoice.created_at
                })
            activities.sort(key=lambda x: x['created_at'], reverse=True)
        except Exception:
            activities = []
        return activities[:10]


class ProfileUpdateView(LoginRequiredMixin, FormView):
    template_name = 'dms/accounts/profile_edit.html'
    form_class = UserProfileUpdateForm
    success_url = reverse_lazy('profile')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_initial(self):
        user = self.request.user
        return {
            'first_name': user.first_name,
            'last_name': user.last_name,
            'email': user.email,
            'role': user.profile.role,
            'company': user.profile.company,
        }

    def form_valid(self, form):
        user = self.request.user
        user.first_name = form.cleaned_data['first_name']
        user.last_name = form.cleaned_data['last_name']
        user.email = form.cleaned_data['email']
        user.save()
        profile = user.profile
        profile.role = form.cleaned_data['role']
        profile.company = form.cleaned_data['company']
        profile.save()
        messages.success(self.request, 'Your profile has been updated successfully!')
        return super().form_valid(form)

    def form_invalid(self, form):
        for field, errors in form.errors.items():
            for error in errors:
                messages.error(self.request, f'{field}: {error}')
        return super().form_invalid(form)


class ChangePasswordView(LoginRequiredMixin, FormView):
    template_name = 'dms/accounts/change_password.html'
    form_class = ChangePasswordForm
    success_url = reverse_lazy('profile')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        user = self.request.user
        user.set_password(form.cleaned_data['new_password'])
        user.save()
        update_session_auth_hash(self.request, user)
        messages.success(self.request, 'Your password has been changed successfully!')
        return super().form_valid(form)

    def form_invalid(self, form):
        for field, errors in form.errors.items():
            for error in errors:
                messages.error(self.request, error)
        return super().form_invalid(form)


# ============================================================================
# DASHBOARD
# ============================================================================

class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'dms/index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        company = self.request.user.profile.company
        today = timezone.now().date()
        current_month_start = today.replace(day=1)
        last_month_start = (current_month_start - timedelta(days=1)).replace(day=1)
        last_month_end = current_month_start - timedelta(days=1)

        # Statistics cards
        context['total_clients'] = Client.objects.filter(company=company).count()
        context['total_invoices'] = Invoice.objects.filter(company=company).count()
        context['total_revenue'] = ClientPayment.objects.filter(company=company).aggregate(total=Sum('net_amount_received'))['total'] or 0
        context['low_stock_items'] = Item.objects.filter(company=company, stock_quantity__lte=F('min_stock_level'), is_active=True).count()
        context['total_pos'] = PurchaseOrder.objects.filter(company=company).count()
        context['total_po_amount'] = PurchaseOrder.objects.filter(company=company).aggregate(total=Sum('po_amount'))['total'] or 0
        context['total_dcs'] = DeliveryChallan.objects.filter(company=company).count()
        context['total_dc_amount'] = DCItem.objects.filter(delivery_challan__company=company).aggregate(total=Sum('amount'))['total'] or 0

        # Growth calculations
        current_month_clients = Client.objects.filter(company=company, created_at__gte=current_month_start).count()
        last_month_clients = Client.objects.filter(company=company, created_at__range=[last_month_start, last_month_end]).count()
        context['client_growth'] = 0 if last_month_clients == 0 else round(((current_month_clients - last_month_clients) / last_month_clients) * 100, 1)

        current_month_invoices = Invoice.objects.filter(company=company, created_at__gte=current_month_start).count()
        last_month_invoices = Invoice.objects.filter(company=company, created_at__range=[last_month_start, last_month_end]).count()
        context['invoice_growth'] = 0 if last_month_invoices == 0 else round(((current_month_invoices - last_month_invoices) / last_month_invoices) * 100, 1)

        current_month_revenue = ClientPayment.objects.filter(company=company, payment_date__gte=current_month_start).aggregate(total=Sum('net_amount_received'))['total'] or 0
        last_month_revenue = ClientPayment.objects.filter(company=company, payment_date__range=[last_month_start, last_month_end]).aggregate(total=Sum('net_amount_received'))['total'] or 0
        context['revenue_growth'] = 0 if last_month_revenue == 0 else round(((current_month_revenue - last_month_revenue) / last_month_revenue) * 100, 1)

        # Low stock list
        context['low_stock_items_list'] = Item.objects.filter(company=company, stock_quantity__lte=F('min_stock_level'), is_active=True).values('id', 'item_name', 'stock_quantity', 'unit', 'min_stock_level')[:10]

        # Recent data
        context['recent_invoices'] = Invoice.objects.filter(company=company).select_related('client').order_by('-created_at')[:10]
        context['recent_payments'] = ClientPayment.objects.filter(company=company).select_related('client', 'invoice').order_by('-created_at')[:10]

        # Revenue chart (last 12 months)
        revenue_labels, revenue_data = [], []
        for i in range(11, -1, -1):
            month_date = today.replace(day=1) - timedelta(days=30*i)
            month_start = month_date.replace(day=1)
            if month_date.month == 12:
                next_month = month_date.replace(year=month_date.year+1, month=1, day=1)
            else:
                next_month = month_date.replace(month=month_date.month+1, day=1)
            monthly_revenue = ClientPayment.objects.filter(company=company, payment_date__gte=month_start, payment_date__lt=next_month).aggregate(total=Sum('net_amount_received'))['total'] or 0
            revenue_labels.append(month_date.strftime('%b %Y'))
            revenue_data.append(float(monthly_revenue))
        context['revenue_labels'] = revenue_labels
        context['revenue_data'] = revenue_data

        # PO monthly amount chart
        po_monthly_labels, po_monthly_amounts = [], []
        for i in range(11, -1, -1):
            month_date = today.replace(day=1) - timedelta(days=30*i)
            month_start = month_date.replace(day=1)
            if month_date.month == 12:
                next_month = month_date.replace(year=month_date.year+1, month=1, day=1)
            else:
                next_month = month_date.replace(month=month_date.month+1, day=1)
            monthly_po = PurchaseOrder.objects.filter(company=company, po_date__gte=month_start, po_date__lt=next_month).aggregate(total=Sum('po_amount'))['total'] or 0
            po_monthly_labels.append(month_date.strftime('%b %Y'))
            po_monthly_amounts.append(float(monthly_po))
        context['po_monthly_labels'] = po_monthly_labels
        context['po_monthly_amounts'] = po_monthly_amounts

        # DC monthly counts
        dc_monthly_counts = []
        for i in range(11, -1, -1):
            month_date = today.replace(day=1) - timedelta(days=30*i)
            month_start = month_date.replace(day=1)
            if month_date.month == 12:
                next_month = month_date.replace(year=month_date.year+1, month=1, day=1)
            else:
                next_month = month_date.replace(month=month_date.month+1, day=1)
            monthly_dc_count = DeliveryChallan.objects.filter(company=company, delivery_date__gte=month_start, delivery_date__lt=next_month).count()
            dc_monthly_counts.append(monthly_dc_count)
        context['dc_monthly_counts'] = dc_monthly_counts

        # Client type distribution
        client_type_stats = Client.objects.filter(company=company).values('client_type').annotate(count=Count('id'))
        context['client_type_labels'] = [dict(ClientType.choices).get(item['client_type'], item['client_type']) for item in client_type_stats]
        context['client_type_data'] = [item['count'] for item in client_type_stats]

        # Recent activities
        recent_activities = []
        for inv in context['recent_invoices'][:5]:
            recent_activities.append({
                'type': 'invoice',
                'description': f'Invoice <strong>{inv.invoice_number}</strong> created for <strong>{inv.client.name}</strong>',
                'amount': f"PKR {inv.net_amount:,.2f}",
                'created_at': inv.created_at,
                'icon': 'fa-file-invoice',
                'color': 'success'
            })
        for pay in context['recent_payments'][:5]:
            recent_activities.append({
                'type': 'payment',
                'description': f'Payment of <strong>PKR {pay.net_amount_received:,.2f}</strong> received from <strong>{pay.client.name}</strong>',
                'amount': f"PKR {pay.net_amount_received:,.2f}",
                'created_at': pay.created_at,
                'icon': 'fa-money-bill-wave',
                'color': 'info'
            })
        for client in Client.objects.filter(company=company).order_by('-created_at')[:5]:
            recent_activities.append({
                'type': 'client',
                'description': f'New client <strong>{client.name}</strong> added',
                'amount': None,
                'created_at': client.created_at,
                'icon': 'fa-user-plus',
                'color': 'primary'
            })
        for po in PurchaseOrder.objects.filter(company=company).select_related('client').order_by('-created_at')[:5]:
            recent_activities.append({
                'type': 'purchase_order',
                'description': f'Purchase Order <strong>{po.po_number}</strong> created for <strong>{po.client.name}</strong>',
                'amount': f"PKR {po.po_amount:,.2f}",
                'created_at': po.created_at,
                'icon': 'fa-shopping-cart',
                'color': 'warning'
            })
        recent_activities.sort(key=lambda x: x['created_at'], reverse=True)
        context['recent_activities'] = recent_activities[:15]
        context['today'] = today
        return context


# ============================================================================
# CLIENTS
# ============================================================================

class ClientListView(LoginRequiredMixin, ListView):
    model = Client
    template_name = 'dms/clients/client_list.html'
    context_object_name = 'clients'
    paginate_by = 20

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = Client.objects.filter(company=company)
        search = self.request.GET.get('search')
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(contact_number__icontains=search) | Q(ntn__icontains=search) | Q(contact_person__icontains=search))
        client_type = self.request.GET.get('type')
        if client_type:
            qs = qs.filter(client_type=client_type)
        status = self.request.GET.get('status')
        if status:
            qs = qs.filter(status=status)
        region = self.request.GET.get('region')
        if region:
            qs = qs.filter(region=region)
        return qs.annotate(total_revenue=Sum('payments__net_amount_received')).order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        qs = self.get_queryset()
        context['total_clients'] = qs.count()
        context['active_clients'] = qs.filter(status='ACTIVE').count()
        context['inactive_clients'] = qs.filter(status='INACTIVE').count()
        context['district_clients'] = qs.filter(client_type='DISTRICT_OFFICE').count()
        context['private_clients'] = qs.filter(client_type='PRIVATE').count()
        total_revenue = qs.aggregate(total=Sum('total_revenue'))['total'] or 0
        total_invoiced = Invoice.objects.filter(client__in=qs).aggregate(total=Sum('net_amount'))['total'] or 0
        context['total_revenue'] = total_revenue
        context['total_balance'] = total_invoiced - total_revenue
        context['client_types'] = Client._meta.get_field('client_type').choices
        context['status_choices'] = Client._meta.get_field('status').choices
        company = self.request.user.profile.company
        context['regions'] = Client.objects.filter(company=company).values_list('region', flat=True).distinct().exclude(region='')
        context['current_search'] = self.request.GET.get('search', '')
        context['current_type'] = self.request.GET.get('type', '')
        context['current_status'] = self.request.GET.get('status', '')
        context['current_region'] = self.request.GET.get('region', '')

        type_counts = qs.values('client_type').annotate(cnt=Count('id'))
        context['client_type_labels'] = [Client(client_type=t['client_type']).get_client_type_display() for t in type_counts]
        context['client_type_data'] = [t['cnt'] for t in type_counts]

        six_months_ago = timezone.now().date() - timedelta(days=180)
        monthly = qs.filter(created_at__date__gte=six_months_ago).annotate(month=TruncMonth('created_at')).values('month').annotate(cnt=Count('id')).order_by('month')
        context['monthly_labels'] = [m['month'].strftime('%b %Y') for m in monthly]
        context['monthly_data'] = [m['cnt'] for m in monthly]
        return context


class ClientDetailView(LoginRequiredMixin, DetailView):
    model = Client
    template_name = 'dms/clients/client_detail.html'
    context_object_name = 'client'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        client = self.get_object()
        invoices = Invoice.objects.filter(client=client).order_by('-created_at')
        context['invoices'] = invoices[:10]
        context['total_invoices'] = invoices.count()
        context['total_invoiced'] = invoices.aggregate(total=Sum('net_amount'))['total'] or 0
        payments = ClientPayment.objects.filter(client=client).order_by('-created_at')
        context['payments'] = payments[:10]
        context['total_payments'] = payments.count()
        context['total_paid'] = payments.aggregate(total=Sum('net_amount_received'))['total'] or 0
        pos = PurchaseOrder.objects.filter(client=client).order_by('-created_at')
        context['purchase_orders'] = pos[:10]
        context['total_pos'] = pos.count()
        context['balance'] = context['total_invoiced'] - context['total_paid']
        six_months_ago = timezone.now().date() - timedelta(days=180)
        trends = payments.filter(payment_date__gte=six_months_ago).annotate(month=TruncMonth('payment_date')).values('month').annotate(total=Sum('net_amount_received')).order_by('month')
        context['payment_months'] = [t['month'].strftime('%b %Y') for t in trends]
        context['payment_amounts'] = [float(t['total']) for t in trends]
        return context


class ClientCreateView(LoginRequiredMixin, CreateView):
    model = Client
    form_class = ClientForm
    template_name = 'dms/clients/client_form.html'
    success_url = reverse_lazy('client_list')

    def form_valid(self, form):
        form.instance.company = self.request.user.profile.company
        messages.success(self.request, f'Client {form.instance.name} created successfully.')
        return super().form_valid(form)


class ClientUpdateView(LoginRequiredMixin, UpdateView):
    model = Client
    form_class = ClientForm
    template_name = 'dms/clients/client_form.html'
    success_url = reverse_lazy('client_list')

    def form_valid(self, form):
        messages.success(self.request, f'Client {form.instance.name} updated successfully.')
        return super().form_valid(form)


class ClientDeleteView(LoginRequiredMixin, DeleteView):
    model = Client
    template_name = 'dms/clients/client_confirm_delete.html'
    success_url = reverse_lazy('client_list')

    def delete(self, request, *args, **kwargs):
        client = self.get_object()
        messages.success(request, f'Client {client.name} deleted successfully.')
        return super().delete(request, *args, **kwargs)


class ClientCSVUploadView(LoginRequiredMixin, View):
    def post(self, request):
        if not request.user.profile.has_permission('create'):
            return JsonResponse({'error': 'Permission denied'}, status=403)
        csv_file = request.FILES.get('csv_file')
        if not csv_file:
            return JsonResponse({'error': 'No file uploaded'}, status=400)
        if not csv_file.name.endswith('.csv'):
            return JsonResponse({'error': 'File must be CSV format'}, status=400)

        TYPE_MAPPING = {'DISTRICT_OFFICE': 'DISTRICT_OFFICE', 'PRIVATE': 'PRIVATE', 'OTHER': 'OTHER', 'HEALTH_CENTRE': 'OTHER', 'WAREHOUSE': 'OTHER'}
        try:
            decoded = csv_file.read().decode('utf-8')
            io_string = io.StringIO(decoded)
            reader = csv.DictReader(io_string)
            required = {'name', 'client_type'}
            if not required.issubset(reader.fieldnames):
                return JsonResponse({'error': f'Missing columns: {required}'}, status=400)

            success_count = 0
            error_count = 0
            errors = []
            for row in reader:
                if not row.get('name'):
                    continue
                try:
                    client_type = TYPE_MAPPING.get(row.get('client_type', 'PRIVATE'), 'OTHER')
                    status = row.get('status', 'ACTIVE')
                    if status not in ['ACTIVE', 'INACTIVE']:
                        status = 'ACTIVE'
                    Client.objects.create(
                        company=request.user.profile.company,
                        name=row['name'],
                        client_type=client_type,
                        contact_person=row.get('contact_person', ''),
                        contact_number=row.get('contact_number', ''),
                        address=row.get('address', ''),
                        ntn=row.get('ntn', ''),
                        strn=row.get('strn', ''),
                        region=row.get('region', ''),
                        district=row.get('district', ''),
                        status=status,
                    )
                    success_count += 1
                except Exception as e:
                    error_count += 1
                    errors.append(f'Row {reader.line_num}: {str(e)}')
            return JsonResponse({'success': True, 'success_count': success_count, 'error_count': error_count, 'errors': errors[:10]})
        except Exception as e:
            return JsonResponse({'error': f'Processing error: {str(e)}'}, status=500)


class ClientCSVExportView(LoginRequiredMixin, View):
    def get(self, request):
        if not request.user.profile.has_permission('view'):
            messages.error(request, 'Permission denied')
            return redirect('client_list')
        company = request.user.profile.company
        clients = Client.objects.filter(company=company).values('id', 'name', 'client_type', 'contact_person', 'contact_number', 'ntn', 'strn', 'address', 'region', 'district', 'status', 'created_at')
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="clients_export.csv"'
        writer = csv.writer(response)
        writer.writerow(['ID', 'Name', 'Client Type', 'Contact Person', 'Contact Number', 'NTN', 'STRN', 'Address', 'Region', 'District', 'Status', 'Created Date'])
        for c in clients:
            writer.writerow([c['id'], c['name'], c['client_type'], c['contact_person'], c['contact_number'], c['ntn'], c['strn'], c['address'], c['region'], c['district'], c['status'], c['created_at'].date() if c['created_at'] else ''])
        return response


class ClientExcelExportView(LoginRequiredMixin, View):
    def get(self, request):
        if not request.user.profile.has_permission('view'):
            messages.error(request, 'Permission denied')
            return redirect('client_list')
        company = request.user.profile.company
        clients = Client.objects.filter(company=company).values('id', 'name', 'client_type', 'contact_person', 'contact_number', 'ntn', 'strn', 'address', 'region', 'district', 'status', 'created_at')
        df = pd.DataFrame(list(clients))
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename="clients_export.xlsx"'
        with pd.ExcelWriter(response, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Clients', index=False)
        return response


def download_sample_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="clients_sample.csv"'
    writer = csv.writer(response)
    writer.writerow(['name', 'client_type', 'contact_person', 'contact_number', 'address', 'ntn', 'strn', 'region', 'district', 'status'])
    writer.writerow(['PPHI District Office Hyderabad', 'DISTRICT_OFFICE', 'Mohammad Ali', '0300 2935971', 'PPHI Complex...', '', '', 'Region-I', 'Hyderabad', 'ACTIVE'])
    writer.writerow(['RHC Tando Jam', 'HEALTH_CENTRE', 'Naddia', '0334-3022729', 'RHC Tandojam...', '', '', 'Region-I', 'Hyderabad', 'ACTIVE'])
    writer.writerow(['District Office PPHI Jamshoro-A', 'DISTRICT_OFFICE', 'Imtiaz Laghari', '0334 3707144', 'Banglow A-13/6...', '', '', 'Region-I', 'Jamshoro', 'ACTIVE'])
    writer.writerow(['PPHI Warehouse Sehwan', 'WAREHOUSE', 'Amir Rasheed', '0311-1207874', 'Opposite Al-Murad Masjid...', '', '', 'Region-I', 'Jamshoro', 'ACTIVE'])
    return response


class ClientStatisticsView(LoginRequiredMixin, View):
    def get(self, request):
        company = request.user.profile.company
        qs = Client.objects.filter(company=company)
        type_stats = qs.values('client_type').annotate(cnt=Count('id'))
        monthly = qs.annotate(month=TruncMonth('created_at')).values('month').annotate(cnt=Count('id')).order_by('month')
        data = {
            'client_types': {
                'labels': [Client(client_type=t['client_type']).get_client_type_display() for t in type_stats],
                'data': [t['cnt'] for t in type_stats]
            },
            'monthly_registrations': {
                'labels': [m['month'].strftime('%b %Y') for m in monthly],
                'data': [m['cnt'] for m in monthly]
            }
        }
        return JsonResponse(data)


# ============================================================================
# INVENTORY (ITEMS & STOCK MOVEMENTS)
# ============================================================================

class ItemListView(LoginRequiredMixin, ListView):
    model = Item
    template_name = 'dms/inventory/item_list.html'
    context_object_name = 'items'
    paginate_by = 20

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = Item.objects.filter(company=company)
        search = self.request.GET.get('search')
        if search:
            qs = qs.filter(Q(item_name__icontains=search) | Q(brand__icontains=search) | Q(tender_item_number__icontains=search))
        low_stock = self.request.GET.get('low_stock')
        if low_stock == 'yes':
            qs = qs.filter(stock_quantity__lte=F('min_stock_level'))
        is_active = self.request.GET.get('is_active')
        if is_active == 'true':
            qs = qs.filter(is_active=True)
        elif is_active == 'false':
            qs = qs.filter(is_active=False)
        return qs.order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        company = self.request.user.profile.company
        context['total_items'] = Item.objects.filter(company=company).count()
        context['low_stock_count'] = Item.objects.filter(company=company, stock_quantity__lte=F('min_stock_level')).count()
        context['current_search'] = self.request.GET.get('search', '')
        context['current_low_stock'] = self.request.GET.get('low_stock', '')
        context['current_is_active'] = self.request.GET.get('is_active', '')
        return context


class ItemDetailView(LoginRequiredMixin, DetailView):
    model = Item
    template_name = 'dms/inventory/item_detail.html'
    context_object_name = 'item'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['stock_movements'] = StockMovement.objects.filter(item=self.get_object()).order_by('-created_at')[:15]
        return context


class ItemCreateView(LoginRequiredMixin, CreateView):
    model = Item
    fields = ['tender_item_number', 'item_name', 'brand', 'unit', 'rate_per_unit', 'stock_quantity', 'min_stock_level', 'description', 'is_active']
    template_name = 'dms/inventory/item_form.html'
    success_url = reverse_lazy('item_list')

    def form_valid(self, form):
        form.instance.company = self.request.user.profile.company
        messages.success(self.request, f'Item "{form.instance.item_name}" created successfully.')
        return super().form_valid(form)


class ItemUpdateView(LoginRequiredMixin, UpdateView):
    model = Item
    fields = ['tender_item_number', 'item_name', 'brand', 'unit', 'rate_per_unit', 'stock_quantity', 'min_stock_level', 'description', 'is_active']
    template_name = 'dms/inventory/item_form.html'
    success_url = reverse_lazy('item_list')

    def form_valid(self, form):
        messages.success(self.request, f'Item "{form.instance.item_name}" updated successfully.')
        return super().form_valid(form)


class ItemDeleteView(LoginRequiredMixin, DeleteView):
    model = Item
    template_name = 'dms/inventory/item_confirm_delete.html'
    success_url = reverse_lazy('item_list')

    def delete(self, request, *args, **kwargs):
        item = self.get_object()
        messages.success(request, f'Item "{item.item_name}" deleted successfully.')
        return super().delete(request, *args, **kwargs)


class StockMovementListView(LoginRequiredMixin, ListView):
    model = StockMovement
    template_name = 'dms/inventory/stock_movement_list.html'
    context_object_name = 'movements'
    paginate_by = 30

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = StockMovement.objects.filter(item__company=company).select_related('item', 'created_by')
        item_id = self.request.GET.get('item')
        if item_id:
            qs = qs.filter(item_id=item_id)
        movement_type = self.request.GET.get('type')
        if movement_type:
            qs = qs.filter(movement_type=movement_type)
        from_date = self.request.GET.get('from_date')
        if from_date:
            qs = qs.filter(created_at__date__gte=from_date)
        to_date = self.request.GET.get('to_date')
        if to_date:
            qs = qs.filter(created_at__date__lte=to_date)
        return qs.order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        company = self.request.user.profile.company
        qs = self.get_queryset()
        context['total_movements'] = qs.count()
        context['total_in'] = qs.filter(movement_type='IN').count()
        context['total_out'] = qs.filter(movement_type='OUT').count()
        context['total_adjustments'] = qs.filter(movement_type='ADJUSTMENT').count()
        context['items'] = Item.objects.filter(company=company, is_active=True)
        context['current_item'] = self.request.GET.get('item', '')
        context['current_type'] = self.request.GET.get('type', '')
        context['from_date'] = self.request.GET.get('from_date', '')
        context['to_date'] = self.request.GET.get('to_date', '')
        return context


class StockMovementCreateView(LoginRequiredMixin, CreateView):
    model = StockMovement
    form_class = StockMovementForm
    template_name = 'dms/inventory/stock_movement_form.html'
    success_url = reverse_lazy('stock_movement_list')

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        form.instance.company = self.request.user.profile.company
        movement = form.save()
        item = movement.item
        if movement.movement_type == 'IN':
            item.stock_quantity += movement.quantity
        elif movement.movement_type == 'OUT':
            item.stock_quantity -= movement.quantity
        else:
            item.stock_quantity = movement.quantity
        item.save()
        messages.success(self.request, f'Stock movement recorded for "{item.item_name}".')
        return super().form_valid(form)


# ============================================================================
# PURCHASE ORDERS
# ============================================================================

POItemFormSet = inlineformset_factory(
    PurchaseOrder, POItem, fields=['id', 'item', 'quantity', 'rate', 'amount'],
    extra=0, can_delete=True
)


class PurchaseOrderListView(LoginRequiredMixin, ListView):
    model = PurchaseOrder
    template_name = 'dms/purchase_orders/purchase_order_list.html'
    context_object_name = 'purchase_orders'
    paginate_by = 20

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = PurchaseOrder.objects.filter(company=company).select_related('client')
        search = self.request.GET.get('search')
        if search:
            qs = qs.filter(po_number__icontains=search)
        status = self.request.GET.get('status')
        if status:
            qs = qs.filter(status=status)
        region = self.request.GET.get('region')
        if region:
            qs = qs.filter(client__region=region)
        district = self.request.GET.get('district')
        if district:
            qs = qs.filter(client__district=district)
        return qs.order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        qs = self.get_queryset()
        context['total_pos'] = qs.count()
        context['open_pos'] = qs.filter(status='OPEN').count()
        context['completed_pos'] = qs.filter(status='COMPLETED').count()
        context['cancelled_pos'] = qs.filter(status='CANCELLED').count()
        context['total_po_amount'] = qs.aggregate(total=Sum('po_amount'))['total'] or 0
        context['current_search'] = self.request.GET.get('search', '')
        context['current_status'] = self.request.GET.get('status', '')
        context['current_region'] = self.request.GET.get('region', '')
        context['current_district'] = self.request.GET.get('district', '')
        company = self.request.user.profile.company
        context['regions'] = Client.objects.filter(company=company).values_list('region', flat=True).distinct().exclude(region='')
        context['districts'] = Client.objects.filter(company=company).values_list('district', flat=True).distinct().exclude(district='')
        return context


class PurchaseOrderDetailView(LoginRequiredMixin, DetailView):
    model = PurchaseOrder
    template_name = 'dms/purchase_orders/purchase_order_detail.html'
    context_object_name = 'po'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        po = self.get_object()
        context['items'] = po.po_items.select_related('item')
        context['invoices'] = po.invoices.all()
        context['delivery_challans'] = po.delivery_challans.all()
        return context

import re
from datetime import datetime
from django.db.models import Sum
from django.forms import inlineformset_factory
from django.shortcuts import redirect
from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView, DeleteView, ListView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin
from .models import PurchaseOrder, POItem, POStatus
from .forms import PurchaseOrderForm, POItemForm

# Define the formset once (with 'id' included)
POItemFormSet = inlineformset_factory(
    PurchaseOrder, POItem,
    fields=['id', 'item', 'quantity', 'rate', 'amount'],  # 'id' is essential for updates
    extra=0,          # no empty row by default (added via JS)
    can_delete=True   # enable deletion checkbox
)


class PurchaseOrderCreateView(LoginRequiredMixin, CreateView):
    model = PurchaseOrder
    form_class = PurchaseOrderForm
    template_name = 'dms/purchase_orders/purchase_order_form.html'
    success_url = reverse_lazy('purchase_order_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        company = self.request.user.profile.company
        year = datetime.now().year

        # Get the most recent PO for this company
        last_po = PurchaseOrder.objects.filter(company=company).order_by('-id').first()

        if last_po and last_po.po_number:
            # Extract numeric suffix from the end of the PO number
            match = re.search(r'(\d+)$', last_po.po_number)
            if match:
                last_num = int(match.group(1))
                next_num = last_num + 1
            else:
                # Fallback: count existing POs
                next_num = PurchaseOrder.objects.filter(company=company).count() + 1
        else:
            next_num = 1

        context['suggested_po_number'] = f"PO-{year}-{next_num:04d}"
        context['status_choices'] = [{'value': choice.value, 'label': choice.label} for choice in POStatus]

        if self.request.POST:
            context['formset'] = POItemFormSet(self.request.POST, self.request.FILES)
        else:
            context['formset'] = POItemFormSet()

        return context

    def form_valid(self, form):
        context = self.get_context_data()
        formset = context['formset']
        if formset.is_valid():
            self.object = form.save(commit=False)
            self.object.company = self.request.user.profile.company
            self.object.save()
            formset.instance = self.object
            formset.save()
            total = self.object.po_items.aggregate(total=Sum('amount'))['total'] or 0
            self.object.po_amount = total
            self.object.save()
            messages.success(self.request, f'Purchase Order {self.object.po_number} created successfully.')
            return redirect(self.success_url)
        messages.error(self.request, 'Please correct the errors below.')
        return self.render_to_response(self.get_context_data(form=form))


class PurchaseOrderUpdateView(LoginRequiredMixin, UpdateView):
    model = PurchaseOrder
    form_class = PurchaseOrderForm
    template_name = 'dms/purchase_orders/purchase_order_form.html'
    success_url = reverse_lazy('purchase_order_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['status_choices'] = [{'value': choice.value, 'label': choice.label} for choice in POStatus]
        context['suggested_po_number'] = self.object.po_number   # keep existing number

        if self.request.POST:
            context['formset'] = POItemFormSet(self.request.POST, self.request.FILES, instance=self.object)
        else:
            context['formset'] = POItemFormSet(instance=self.object)
        return context

    def form_valid(self, form):
        context = self.get_context_data()
        formset = context['formset']
        if formset.is_valid():
            self.object = form.save()
            formset.instance = self.object
            formset.save()
            total = self.object.po_items.aggregate(total=Sum('amount'))['total'] or 0
            self.object.po_amount = total
            self.object.save()
            messages.success(self.request, f'Purchase Order {self.object.po_number} updated successfully.')
            return redirect(self.success_url)
        messages.error(self.request, 'Please correct item errors.')
        return self.render_to_response(self.get_context_data(form=form))    

class PurchaseOrderDeleteView(LoginRequiredMixin, DeleteView):
    model = PurchaseOrder
    template_name = 'dms/purchase_orders/purchase_order_confirm_delete.html'
    success_url = reverse_lazy('purchase_order_list')


class CreateInvoiceFromPOView(LoginRequiredMixin, RedirectView):
    def get_redirect_url(self, *args, **kwargs):
        return reverse('invoice_create') + f'?po_id={self.kwargs["pk"]}'


class CreateDCFromPOView(LoginRequiredMixin, RedirectView):
    def get_redirect_url(self, *args, **kwargs):
        return reverse('delivery_challan_create') + f'?po_id={self.kwargs["pk"]}'


# ============================================================================
# INVOICES
# ============================================================================

InvoiceItemFormSet = inlineformset_factory(
    Invoice, InvoiceItem, form=InvoiceItemForm,
    fields=['item', 'description', 'quantity', 'rate', 'amount'],
    extra=1, can_delete=True
)


class InvoiceListView(LoginRequiredMixin, ListView):
    model = Invoice
    template_name = 'dms/invoices/invoice_list.html'
    context_object_name = 'invoices'
    paginate_by = 20

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = Invoice.objects.filter(company=company).select_related('client', 'po')
        search = self.request.GET.get('search')
        if search:
            qs = qs.filter(Q(invoice_number__icontains=search) | Q(client__name__icontains=search) | Q(po__po_number__icontains=search))
        status = self.request.GET.get('status')
        if status == 'PAID':
            qs = qs.filter(payments__isnull=False)
        elif status == 'UNPAID':
            qs = qs.filter(payments__isnull=True)
        region = self.request.GET.get('region')
        if region:
            qs = qs.filter(client__region=region)
        district = self.request.GET.get('district')
        if district:
            qs = qs.filter(client__district=district)
        return qs.order_by('-invoice_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        qs = self.get_queryset()
        context['total_invoices'] = qs.count()
        context['total_amount'] = qs.aggregate(total=Sum('net_amount'))['total'] or 0
        context['paid_count'] = qs.filter(payments__isnull=False).count()
        context['unpaid_count'] = qs.filter(payments__isnull=True).count()
        context['current_search'] = self.request.GET.get('search', '')
        context['current_status'] = self.request.GET.get('status', '')
        context['current_region'] = self.request.GET.get('region', '')
        context['current_district'] = self.request.GET.get('district', '')
        company = self.request.user.profile.company
        context['regions'] = Client.objects.filter(company=company).values_list('region', flat=True).distinct().exclude(region='')
        context['districts'] = Client.objects.filter(company=company).values_list('district', flat=True).distinct().exclude(district='')
        return context


class InvoiceDetailView(LoginRequiredMixin, DetailView):
    model = Invoice
    template_name = 'dms/invoices/invoice_detail.html'
    context_object_name = 'invoice'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['items'] = self.object.items.select_related('item')
        context['payments'] = self.object.payments.all()
        return context


class InvoiceCreateView(LoginRequiredMixin, CreateView):
    model = Invoice
    form_class = InvoiceForm
    template_name = 'dms/invoices/invoice_form.html'
    success_url = reverse_lazy('invoice_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.POST:
            context['formset'] = InvoiceItemFormSet(self.request.POST)
        else:
            context['formset'] = InvoiceItemFormSet()
            po_id = self.request.GET.get('po_id')
            if po_id:
                try:
                    po = PurchaseOrder.objects.get(id=po_id)
                    context['form'].initial = {
                        'client': po.client,
                        'po': po,
                        'invoice_date': timezone.now().date(),
                        'tax': 0,
                    }
                    initial_items = []
                    for po_item in po.po_items.select_related('item'):
                        initial_items.append({
                            'item': po_item.item,
                            'description': po_item.item.item_name,
                            'quantity': po_item.quantity,
                            'rate': po_item.rate,
                            'amount': po_item.amount,
                        })
                    context['formset'] = InvoiceItemFormSet(initial=initial_items)
                except PurchaseOrder.DoesNotExist:
                    pass
        return context

    def form_valid(self, form):
        context = self.get_context_data()
        formset = context['formset']
        if formset.is_valid():
            self.object = form.save(commit=False)
            self.object.company = self.request.user.profile.company
            self.object.gross_amount = 0
            self.object.net_amount = 0
            self.object.save()
            formset.instance = self.object
            formset.save()
            total = self.object.items.aggregate(total=Sum('amount'))['total'] or 0
            self.object.gross_amount = total
            self.object.net_amount = total - (self.object.tax or 0)
            self.object.save()
            messages.success(self.request, f'Invoice {self.object.invoice_number} created successfully.')
            return redirect('invoice_detail', pk=self.object.pk)
        messages.error(self.request, 'Please correct the errors below.')
        return self.render_to_response(self.get_context_data(form=form))

    def form_invalid(self, form):
        messages.error(self.request, 'Please correct the errors below.')
        return self.render_to_response(self.get_context_data(form=form))


class InvoiceUpdateView(LoginRequiredMixin, UpdateView):
    model = Invoice
    form_class = InvoiceForm
    template_name = 'dms/invoices/invoice_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.POST:
            context['formset'] = InvoiceItemFormSet(self.request.POST, instance=self.object)
        else:
            context['formset'] = InvoiceItemFormSet(instance=self.object)
        return context

    def form_valid(self, form):
        context = self.get_context_data()
        formset = context['formset']
        if formset.is_valid():
            self.object = form.save()
            formset.instance = self.object
            formset.save()
            total = self.object.items.aggregate(total=Sum('amount'))['total'] or 0
            self.object.gross_amount = total
            self.object.net_amount = total - self.object.tax
            self.object.save()
            messages.success(self.request, 'Invoice updated successfully.')
            return redirect('invoice_detail', pk=self.object.pk)
        return self.render_to_response(self.get_context_data(form=form))


class InvoiceDeleteView(LoginRequiredMixin, DeleteView):
    model = Invoice
    template_name = 'dms/invoices/invoice_confirm_delete.html'
    success_url = reverse_lazy('invoice_list')


class InvoicePDFView(LoginRequiredMixin, View):
    def get(self, request, pk):
        invoice = get_object_or_404(Invoice, pk=pk)
        company = request.user.profile.company
        client = invoice.client
        items = invoice.items.select_related('item')
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="INVOICE-{invoice.invoice_number}.pdf"'
        doc = SimpleDocTemplate(response, pagesize=A4, topMargin=20*mm, bottomMargin=20*mm, leftMargin=15*mm, rightMargin=15*mm)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(name='Title', parent=styles['Heading1'], fontSize=16, textColor=colors.HexColor('#1F7D53'), alignment=TA_CENTER)
        normal_style = styles['Normal']
        story = []

        story.append(Paragraph(company.name or "Mairaj Traders", title_style))
        story.append(Paragraph(company.address or "Flat no.A-05 near Soneri Bank, Karachi", normal_style))
        story.append(Paragraph(f"Phone: {company.phone or '+92 301 2130303'} | NTN: {company.ntn or '4222321-7'}", normal_style))
        story.append(Spacer(1, 5*mm))
        story.append(Paragraph("TAX INVOICE", title_style))
        story.append(Spacer(1, 5*mm))

        data = [
            ["Bill To:", f"{client.name}", "Invoice Details:", f"Invoice #: {invoice.invoice_number}"],
            ["", f"{client.address or '-'}", "", f"Date: {invoice.invoice_date.strftime('%d-%m-%Y')}"],
            ["", f"NTN: {client.ntn or '-'}", "", f"PO #: {invoice.po.po_number if invoice.po else '-'}"],
        ]
        table = Table(data, colWidths=[40*mm, 70*mm, 35*mm, 50*mm])
        table.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP'), ('FONTNAME', (0,0), (-1,-1), 'Helvetica'), ('FONTSIZE', (0,0), (-1,-1), 9), ('TOPPADDING', (0,0), (-1,-1), 3), ('BOTTOMPADDING', (0,0), (-1,-1), 3)]))
        story.append(table)
        story.append(Spacer(1, 10*mm))

        item_data = [["#", "Description", "Qty", "Unit Price (PKR)", "Amount (PKR)"]]
        for idx, itm in enumerate(items, 1):
            desc = itm.item.item_name if itm.item else itm.description
            item_data.append([str(idx), desc, str(itm.quantity), f"{itm.rate:.2f}", f"{itm.amount:.2f}"])
        item_data.append(["", "", "", "Sub Total:", f"{invoice.gross_amount:.2f}"])
        if invoice.tax:
            item_data.append(["", "", "", "Tax:", f"{invoice.tax:.2f}"])
        item_data.append(["", "", "", "NET TOTAL:", f"{invoice.net_amount:.2f}"])

        item_table = Table(item_data, colWidths=[10*mm, 85*mm, 20*mm, 35*mm, 35*mm])
        item_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1F7D53')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('ALIGN', (1,1), (1,-1), 'LEFT'),
            ('ALIGN', (3,1), (4,-1), 'RIGHT'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 10),
            ('FONTSIZE', (0,1), (-1,-1), 9),
            ('GRID', (0,0), (-1,-3), 0.5, colors.grey),
            ('LINEABOVE', (0,-2), (-1,-2), 0.5, colors.black),
            ('LINEABOVE', (0,-1), (-1,-1), 1, colors.black),
            ('BACKGROUND', (-2,-1), (-1,-1), colors.HexColor('#1F7D53')),
            ('TEXTCOLOR', (-2,-1), (-1,-1), colors.white),
            ('FONTNAME', (-2,-1), (-1,-1), 'Helvetica-Bold'),
        ]))
        story.append(item_table)
        story.append(Spacer(1, 20*mm))
        story.append(Paragraph("Authorized Signature", ParagraphStyle(name='Sig', parent=normal_style, alignment=TA_RIGHT)))
        doc.build(story)
        return response


# ============================================================================
# DELIVERY CHALLANS
# ============================================================================

DCItemFormSet = inlineformset_factory(
    DeliveryChallan, DCItem, form=DCItemForm,
    fields=['id', 'item', 'quantity', 'rate', 'amount'],
    extra=1, can_delete=True
)


class DeliveryChallanListView(LoginRequiredMixin, ListView):
    model = DeliveryChallan
    template_name = 'dms/delivery_challans/delivery_challan_list.html'
    context_object_name = 'dcs'
    paginate_by = 20

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = DeliveryChallan.objects.filter(company=company).select_related('client', 'po')
        search = self.request.GET.get('search')
        if search:
            qs = qs.filter(challan_number__icontains=search)
        region = self.request.GET.get('region')
        if region:
            qs = qs.filter(client__region=region)
        district = self.request.GET.get('district')
        if district:
            qs = qs.filter(client__district=district)
        return qs.order_by('-delivery_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        qs = self.get_queryset()
        context['total_dcs'] = qs.count()
        total_amount = 0
        for dc in qs:
            total_amount += dc.dc_items.aggregate(total=Sum('amount'))['total'] or 0
        context['total_amount'] = total_amount
        today = timezone.now().date()
        context['this_month_dcs'] = qs.filter(delivery_date__year=today.year, delivery_date__month=today.month).count()
        context['distinct_clients'] = qs.values('client').distinct().count()
        context['current_search'] = self.request.GET.get('search', '')
        context['current_region'] = self.request.GET.get('region', '')
        context['current_district'] = self.request.GET.get('district', '')
        company = self.request.user.profile.company
        context['regions'] = Client.objects.filter(company=company).values_list('region', flat=True).distinct().exclude(region='')
        context['districts'] = Client.objects.filter(company=company).values_list('district', flat=True).distinct().exclude(district='')
        return context


class DeliveryChallanDetailView(LoginRequiredMixin, DetailView):
    model = DeliveryChallan
    template_name = 'dms/delivery_challans/delivery_challan_detail.html'
    context_object_name = 'dc'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['items'] = self.get_object().dc_items.all().select_related('item')
        return context


class DeliveryChallanCreateView(LoginRequiredMixin, CreateView):
    model = DeliveryChallan
    form_class = DeliveryChallanForm
    template_name = 'dms/delivery_challans/delivery_challan_form.html'
    success_url = reverse_lazy('delivery_challan_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.POST:
            context['formset'] = DCItemFormSet(self.request.POST)
        else:
            context['formset'] = DCItemFormSet()
            po_id = self.request.GET.get('po_id')
            if po_id:
                try:
                    po = PurchaseOrder.objects.get(id=po_id)
                    context['form'].initial = {
                        'client': po.client,
                        'po': po,
                        'delivery_date': timezone.now().date(),
                    }
                    initial_items = []
                    for po_item in po.po_items.select_related('item'):
                        initial_items.append({
                            'item': po_item.item,
                            'quantity': po_item.quantity,
                            'rate': po_item.rate,
                            'amount': po_item.amount,
                        })
                    context['formset'] = DCItemFormSet(initial=initial_items)
                except PurchaseOrder.DoesNotExist:
                    pass
        return context

    def form_valid(self, form):
        context = self.get_context_data()
        formset = context['formset']
        if formset.is_valid():
            self.object = form.save(commit=False)
            self.object.company = self.request.user.profile.company
            self.object.save()
            formset.instance = self.object
            formset.save()
            messages.success(self.request, f'Delivery Challan {self.object.challan_number} created successfully.')
            return redirect('delivery_challan_detail', pk=self.object.pk)
        messages.error(self.request, 'Please correct item errors.')
        return self.render_to_response(self.get_context_data(form=form))


class DeliveryChallanUpdateView(LoginRequiredMixin, UpdateView):
    model = DeliveryChallan
    form_class = DeliveryChallanForm
    template_name = 'dms/delivery_challans/delivery_challan_form.html'
    success_url = reverse_lazy('delivery_challan_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.POST:
            context['formset'] = DCItemFormSet(self.request.POST, self.request.FILES, instance=self.object)
        else:
            context['formset'] = DCItemFormSet(instance=self.object)
        return context

    def form_valid(self, form):
        context = self.get_context_data()
        formset = context['formset']
        if formset.is_valid():
            self.object = form.save()
            formset.instance = self.object
            formset.save()
            messages.success(self.request, f'Delivery Challan {self.object.challan_number} updated successfully.')
            return redirect('delivery_challan_detail', pk=self.object.pk)
        print(formset.errors)
        return self.render_to_response(self.get_context_data(form=form))


class DeliveryChallanDeleteView(LoginRequiredMixin, DeleteView):
    model = DeliveryChallan
    template_name = 'dms/delivery_challans/delivery_challan_confirm_delete.html'
    success_url = reverse_lazy('delivery_challan_list')

    def delete(self, request, *args, **kwargs):
        dc = self.get_object()
        messages.success(request, f'Delivery Challan {dc.challan_number} deleted successfully.')
        return super().delete(request, *args, **kwargs)


class DeliveryChallanPDFView(LoginRequiredMixin, View):
    def get(self, request, pk):
        dc = get_object_or_404(DeliveryChallan, pk=pk)
        company = request.user.profile.company
        client = dc.client
        items = dc.dc_items.select_related('item')
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="DC-{dc.challan_number}.pdf"'
        doc = SimpleDocTemplate(response, pagesize=A4, topMargin=20*mm, bottomMargin=20*mm)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(name='Title', parent=styles['Heading1'], fontSize=16, textColor=colors.HexColor('#1F7D53'), alignment=TA_CENTER)
        normal_style = styles['Normal']
        story = []
        story.append(Paragraph(company.name or "Mairaj Traders", title_style))
        story.append(Paragraph("DELIVERY CHALLAN", title_style))
        story.append(Paragraph(f"Challan #: {dc.challan_number}", normal_style))
        story.append(Spacer(1, 5*mm))
        data = [
            ["Deliver To:", f"{client.name}", "Delivery Details:", f"Date: {dc.delivery_date}"],
            ["", f"{client.address or '-'}", "", f"PO #: {dc.po.po_number if dc.po else '-'}"],
            ["", f"Contact: {client.contact_number or '-'}", "", f"Vehicle: {dc.vehicle_info or '-'}"],
        ]
        table = Table(data, colWidths=[35*mm, 70*mm, 35*mm, 55*mm])
        table.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP'), ('FONTSIZE', (0,0), (-1,-1), 9)]))
        story.append(table)
        story.append(Spacer(1, 8*mm))
        item_data = [["#", "Item Description", "Quantity"]]
        for idx, itm in enumerate(items, 1):
            item_data.append([str(idx), itm.item.item_name, str(itm.quantity)])
        item_table = Table(item_data, colWidths=[15*mm, 120*mm, 40*mm])
        item_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1F7D53')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
        ]))
        story.append(item_table)
        story.append(Spacer(1, 30*mm))
        sig_data = [["Received by (Signature & Stamp)", "Delivered by (Signature)"]]
        sig_table = Table(sig_data, colWidths=[80*mm, 80*mm])
        sig_table.setStyle(TableStyle([('ALIGN', (0,0), (-1,-1), 'CENTER'), ('LINEABOVE', (0,0), (1,0), 0.5, colors.black)]))
        story.append(sig_table)
        doc.build(story)
        return response


# ============================================================================
# PAYMENTS & CHEQUES
# ============================================================================

class ClientPaymentListView(LoginRequiredMixin, ListView):
    model = ClientPayment
    template_name = 'dms/payments/payment_list.html'
    context_object_name = 'payments'
    paginate_by = 20

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = ClientPayment.objects.filter(company=company).select_related('client', 'invoice')
        search = self.request.GET.get('search')
        if search:
            qs = qs.filter(Q(client__name__icontains=search) | Q(reference_number__icontains=search) | Q(cheque_number__icontains=search))
        payment_mode = self.request.GET.get('payment_mode')
        if payment_mode:
            qs = qs.filter(payment_mode=payment_mode)
        region = self.request.GET.get('region')
        if region:
            qs = qs.filter(client__region=region)
        district = self.request.GET.get('district')
        if district:
            qs = qs.filter(client__district=district)
        return qs.order_by('-payment_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        qs = self.get_queryset()
        context['total_payments'] = qs.count()
        context['total_amount'] = qs.aggregate(total=Sum('net_amount_received'))['total'] or 0
        context['payment_modes'] = PaymentMode.choices
        context['current_search'] = self.request.GET.get('search', '')
        context['current_mode'] = self.request.GET.get('payment_mode', '')
        context['current_region'] = self.request.GET.get('region', '')
        context['current_district'] = self.request.GET.get('district', '')
        company = self.request.user.profile.company
        context['regions'] = Client.objects.filter(company=company).values_list('region', flat=True).distinct().exclude(region='')
        context['districts'] = Client.objects.filter(company=company).values_list('district', flat=True).distinct().exclude(district='')
        return context


class ClientPaymentDetailView(LoginRequiredMixin, DetailView):
    model = ClientPayment
    template_name = 'dms/payments/payment_detail.html'
    context_object_name = 'payment'


class ClientPaymentCreateView(LoginRequiredMixin, CreateView):
    model = ClientPayment
    form_class = ClientPaymentForm
    template_name = 'dms/payments/payment_form.html'
    success_url = reverse_lazy('client_payment_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['company'] = self.request.user.profile.company
        return kwargs

    def form_valid(self, form):
        form.instance.company = self.request.user.profile.company
        amount_received = form.cleaned_data.get('amount_received', 0)
        deduction_rate = form.cleaned_data.get('deduction_rate', 0)
        deduction_amount = (amount_received * deduction_rate) / 100
        form.instance.deduction_amount = deduction_amount
        form.instance.net_amount_received = amount_received - deduction_amount
        messages.success(self.request, 'Payment recorded successfully.')
        return super().form_valid(form)


class ClientPaymentUpdateView(LoginRequiredMixin, UpdateView):
    model = ClientPayment
    form_class = ClientPaymentForm
    template_name = 'dms/payments/payment_form.html'
    success_url = reverse_lazy('client_payment_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['company'] = self.request.user.profile.company
        return kwargs

    def form_valid(self, form):
        amount_received = form.cleaned_data.get('amount_received', 0)
        deduction_rate = form.cleaned_data.get('deduction_rate', 0)
        deduction_amount = (amount_received * deduction_rate) / 100
        form.instance.deduction_amount = deduction_amount
        form.instance.net_amount_received = amount_received - deduction_amount
        messages.success(self.request, 'Payment updated successfully.')
        return super().form_valid(form)


class ClientPaymentDeleteView(LoginRequiredMixin, DeleteView):
    model = ClientPayment
    template_name = 'dms/payments/payment_confirm_delete.html'
    success_url = reverse_lazy('client_payment_list')


# API for dynamic invoice loading
def client_invoices_api(request):
    client_id = request.GET.get('client_id')
    if client_id and request.user.is_authenticated:
        company = request.user.profile.company
        invoices = Invoice.objects.filter(
            client_id=client_id,
            company=company
        ).exclude(
            payments__isnull=False   # exclude fully paid invoices
        ).values('id', 'invoice_number', 'net_amount')
        return JsonResponse(list(invoices), safe=False)
    return JsonResponse([], safe=False)

    
# ==================== CHEQUE MANAGEMENT ====================

class ChequeListView(LoginRequiredMixin, ListView):
    model = Cheque
    template_name = 'dms/cheques/cheque_list.html'
    context_object_name = 'cheques'
    paginate_by = 20

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = Cheque.objects.filter(company=company).select_related('client')
        search = self.request.GET.get('search')
        if search:
            qs = qs.filter(
                Q(cheque_number__icontains=search) |
                Q(client__name__icontains=search) |
                Q(bank__icontains=search)
            )
        status = self.request.GET.get('status')
        if status:
            qs = qs.filter(status=status)
        region = self.request.GET.get('region')
        if region:
            qs = qs.filter(client__region=region)
        district = self.request.GET.get('district')
        if district:
            qs = qs.filter(client__district=district)
        return qs.order_by('-cheque_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        qs = self.get_queryset()
        context['total_cheques'] = qs.count()
        context['total_amount'] = qs.aggregate(total=Sum('amount'))['total'] or 0
        context['received_count'] = qs.filter(status='RECEIVED').count()
        context['cleared_count'] = qs.filter(status='CLEARED').count()
        context['bounced_count'] = qs.filter(status='BOUNCED').count()
        context['status_choices'] = ChequeStatus.choices
        context['current_search'] = self.request.GET.get('search', '')
        context['current_status'] = self.request.GET.get('status', '')
        context['current_region'] = self.request.GET.get('region', '')
        context['current_district'] = self.request.GET.get('district', '')
        company = self.request.user.profile.company
        context['regions'] = Client.objects.filter(company=company).values_list('region', flat=True).distinct().exclude(region='')
        context['districts'] = Client.objects.filter(company=company).values_list('district', flat=True).distinct().exclude(district='')
        return context


class ChequeDetailView(LoginRequiredMixin, DetailView):
    model = Cheque
    template_name = 'dms/cheques/cheque_detail.html'
    context_object_name = 'cheque'


class ChequeCreateView(LoginRequiredMixin, CreateView):
    model = Cheque
    form_class = ChequeForm
    template_name = 'dms/cheques/cheque_form.html'
    success_url = reverse_lazy('cheque_list')

    def form_valid(self, form):
        form.instance.company = self.request.user.profile.company
        messages.success(self.request, 'Cheque recorded successfully.')
        return super().form_valid(form)


class ChequeUpdateView(LoginRequiredMixin, UpdateView):
    model = Cheque
    form_class = ChequeForm
    template_name = 'dms/cheques/cheque_form.html'
    success_url = reverse_lazy('cheque_list')

    def form_valid(self, form):
        # Debug: print the updated object
        print(f"[UPDATE] Cheque #{form.instance.pk} updated.")
        messages.success(self.request, 'Cheque updated successfully.')
        return super().form_valid(form)

    def form_invalid(self, form):
        print("[UPDATE ERROR] Form errors:", form.errors)
        messages.error(self.request, 'Please correct the errors below.')
        return super().form_invalid(form)


class ChequeDeleteView(LoginRequiredMixin, DeleteView):
    model = Cheque
    context_object_name = 'cheque'
    template_name = 'dms/cheques/cheque_confirm_delete.html'
    success_url = reverse_lazy('cheque_list')

    def delete(self, request, *args, **kwargs):
        print(f"[DELETE] Cheque #{self.get_object().pk} deleted.")
        messages.success(request, 'Cheque deleted successfully.')
        return super().delete(request, *args, **kwargs)


class ChequeStatusUpdateView(LoginRequiredMixin, View):
    def post(self, request, pk):
        cheque = get_object_or_404(Cheque, pk=pk)
        new_status = request.POST.get('status')
        if new_status in ['RECEIVED', 'CLEARED', 'BOUNCED']:
            cheque.status = new_status
            cheque.save()
            messages.success(request, f'Cheque status updated to {cheque.get_status_display()}')
        return redirect('cheque_detail', pk=cheque.id)
# ============================================================================
# EXPENSES
# ============================================================================

class ExpenseListView(LoginRequiredMixin, ListView):
    model = Expense
    template_name = 'dms/expenses/expense_list.html'
    context_object_name = 'expenses'
    paginate_by = 20

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = Expense.objects.filter(company=company).select_related('client')
        search = self.request.GET.get('search')
        if search:
            qs = qs.filter(description__icontains=search)
        expense_type = self.request.GET.get('expense_type')
        if expense_type:
            qs = qs.filter(expense_type=expense_type)
        return qs.order_by('-date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        qs = self.get_queryset()
        context['total_expenses'] = qs.count()
        context['total_amount'] = qs.aggregate(total=Sum('amount'))['total'] or 0
        # Pass expense types as a list of tuples (value, label)
        context['expense_types'] = ExpenseCategory.choices
        context['current_search'] = self.request.GET.get('search', '')
        context['current_type'] = self.request.GET.get('expense_type', '')
        # This month count
        from django.utils import timezone
        today = timezone.now().date()
        context['this_month_count'] = Expense.objects.filter(
            company=self.request.user.profile.company,
            date__year=today.year,
            date__month=today.month
        ).count()
        return context

class ExpenseCreateView(LoginRequiredMixin, CreateView):
    model = Expense
    form_class = ExpenseForm
    template_name = 'dms/expenses/expense_form.html'
    success_url = reverse_lazy('expense_list')

    def form_valid(self, form):
        form.instance.company = self.request.user.profile.company
        gross = form.cleaned_data.get('gross_amount', 0)
        tax_rate = form.cleaned_data.get('tax_rate', 0)
        tax_amt = gross * tax_rate / 100
        form.instance.tax_amount = tax_amt
        form.instance.net_amount = gross + tax_amt
        form.instance.amount = gross + tax_amt

        # Handle file upload
        if 'attachment' in self.request.FILES:
            form.instance.attachment = self.request.FILES['attachment']

        messages.success(self.request, 'Expense recorded successfully.')
        return super().form_valid(form)

    def form_invalid(self, form):
        # Print errors to terminal for debugging
        print("Form errors:", form.errors)
        messages.error(self.request, 'Please correct the errors below.')
        return self.render_to_response(self.get_context_data(form=form))


class ExpenseDetailView(LoginRequiredMixin, DetailView):
    model = Expense
    template_name = 'dms/expenses/expense_detail.html'
    context_object_name = 'expense'


class ExpenseUpdateView(LoginRequiredMixin, UpdateView):
    model = Expense
    form_class = ExpenseForm
    template_name = 'dms/expenses/expense_form.html'
    success_url = reverse_lazy('expense_list')

    def get_initial(self):
        initial = super().get_initial()
        # Ensure existing data is loaded
        return initial

    def form_valid(self, form):
        gross = form.cleaned_data.get('gross_amount', 0)
        tax_rate = form.cleaned_data.get('tax_rate', 0)
        tax_amt = gross * tax_rate / 100
        form.instance.tax_amount = tax_amt
        form.instance.net_amount = gross + tax_amt
        form.instance.amount = gross + tax_amt

        # Handle file upload – replace if new file provided
        if 'attachment' in self.request.FILES:
            form.instance.attachment = self.request.FILES['attachment']

        messages.success(self.request, 'Expense updated successfully.')
        return super().form_valid(form)


class ExpenseDeleteView(LoginRequiredMixin, DeleteView):
    model = Expense
    template_name = 'dms/expenses/expense_confirm_delete.html'
    success_url = reverse_lazy('expense_list')


# ==================== BANK LEDGER ====================

class BankLedgerListView(LoginRequiredMixin, ListView):
    model = BankLedger
    template_name = 'dms/ledgers/bank_ledger_list.html'
    context_object_name = 'entries'
    paginate_by = 30

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = BankLedger.objects.filter(company=company).select_related('bank_account', 'client')
        account_id = self.request.GET.get('account')
        if account_id:
            qs = qs.filter(bank_account_id=account_id)
        from_date = self.request.GET.get('from_date')
        if from_date:
            qs = qs.filter(date__gte=from_date)
        to_date = self.request.GET.get('to_date')
        if to_date:
            qs = qs.filter(date__lte=to_date)
        return qs.order_by('-date', '-id')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        company = self.request.user.profile.company
        context['bank_accounts'] = BankAccount.objects.filter(company=company)
        context['current_account'] = self.request.GET.get('account', '')
        context['from_date'] = self.request.GET.get('from_date', '')
        context['to_date'] = self.request.GET.get('to_date', '')
        entries = self.get_queryset()
        total_debit = entries.aggregate(total=Sum('debit'))['total'] or 0
        total_credit = entries.aggregate(total=Sum('credit'))['total'] or 0
        context['total_debit'] = total_debit
        context['total_credit'] = total_credit
        context['balance'] = total_debit - total_credit
        return context


class BankLedgerCreateView(LoginRequiredMixin, CreateView):
    model = BankLedger
    form_class = BankLedgerForm
    template_name = 'dms/ledgers/bank_ledger_form.html'
    success_url = reverse_lazy('bank_ledger_list')

    def form_valid(self, form):
        form.instance.company = self.request.user.profile.company
        bank_account = form.cleaned_data.get('bank_account')
        date = form.cleaned_data.get('date')
        debit = form.cleaned_data.get('debit', 0)
        credit = form.cleaned_data.get('credit', 0)

        # Calculate running balance
        last_entry = BankLedger.objects.filter(
            company=self.request.user.profile.company,
            bank_account=bank_account,
            date__lte=date
        ).order_by('-date', '-id').first()
        last_balance = last_entry.balance if last_entry else 0
        form.instance.balance = last_balance + debit - credit

        messages.success(self.request, 'Bank ledger entry added successfully.')
        return super().form_valid(form)


class BankLedgerDeleteView(LoginRequiredMixin, DeleteView):
    model = BankLedger
    template_name = 'dms/ledgers/bank_ledger_confirm_delete.html'
    success_url = reverse_lazy('bank_ledger_list')


# ==================== CASH LEDGER ====================

class CashLedgerListView(LoginRequiredMixin, ListView):
    model = CashLedger
    template_name = 'dms/ledgers/cash_ledger_list.html'
    context_object_name = 'entries'
    paginate_by = 30

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = CashLedger.objects.filter(company=company)
        from_date = self.request.GET.get('from_date')
        if from_date:
            qs = qs.filter(date__gte=from_date)
        to_date = self.request.GET.get('to_date')
        if to_date:
            qs = qs.filter(date__lte=to_date)
        return qs.order_by('-date', '-id')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        entries = self.get_queryset()
        context['total_cash_in'] = entries.aggregate(total=Sum('cash_in'))['total'] or 0
        context['total_cash_out'] = entries.aggregate(total=Sum('cash_out'))['total'] or 0
        context['balance'] = context['total_cash_in'] - context['total_cash_out']
        context['from_date'] = self.request.GET.get('from_date', '')
        context['to_date'] = self.request.GET.get('to_date', '')
        return context


class CashLedgerCreateView(LoginRequiredMixin, CreateView):
    model = CashLedger
    form_class = CashLedgerForm
    template_name = 'dms/ledgers/cash_ledger_form.html'
    success_url = reverse_lazy('cash_ledger_list')

    def form_valid(self, form):
        form.instance.company = self.request.user.profile.company
        date = form.cleaned_data.get('date')
        cash_in = form.cleaned_data.get('cash_in', 0)
        cash_out = form.cleaned_data.get('cash_out', 0)

        # Calculate running balance
        last_entry = CashLedger.objects.filter(
            company=self.request.user.profile.company,
            date__lte=date
        ).order_by('-date', '-id').first()
        last_balance = last_entry.balance if last_entry else 0
        form.instance.balance = last_balance + cash_in - cash_out

        messages.success(self.request, 'Cash entry added successfully.')
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, 'Please correct the errors below.')
        return self.render_to_response(self.get_context_data(form=form))


class CashLedgerDeleteView(LoginRequiredMixin, DeleteView):
    model = CashLedger
    template_name = 'dms/ledgers/cash_ledger_confirm_delete.html'
    success_url = reverse_lazy('cash_ledger_list')


# ==================== BANK LEDGER ====================

class BankLedgerListView(LoginRequiredMixin, ListView):
    model = BankLedger
    template_name = 'dms/ledgers/bank_ledger_list.html'
    context_object_name = 'entries'
    paginate_by = 30

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = BankLedger.objects.filter(company=company).select_related('bank_account', 'client')
        account_id = self.request.GET.get('account')
        if account_id:
            qs = qs.filter(bank_account_id=account_id)
        from_date = self.request.GET.get('from_date')
        if from_date:
            qs = qs.filter(date__gte=from_date)
        to_date = self.request.GET.get('to_date')
        if to_date:
            qs = qs.filter(date__lte=to_date)
        return qs.order_by('-date', '-id')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        company = self.request.user.profile.company
        context['bank_accounts'] = BankAccount.objects.filter(company=company)
        context['current_account'] = self.request.GET.get('account', '')
        context['from_date'] = self.request.GET.get('from_date', '')
        context['to_date'] = self.request.GET.get('to_date', '')
        entries = self.get_queryset()
        total_debit = entries.aggregate(total=Sum('debit'))['total'] or 0
        total_credit = entries.aggregate(total=Sum('credit'))['total'] or 0
        context['total_debit'] = total_debit
        context['total_credit'] = total_credit
        context['balance'] = total_debit - total_credit
        return context


class BankLedgerCreateView(LoginRequiredMixin, CreateView):
    model = BankLedger
    form_class = BankLedgerForm
    template_name = 'dms/ledgers/bank_ledger_form.html'
    success_url = reverse_lazy('bank_ledger_list')

    def form_valid(self, form):
        form.instance.company = self.request.user.profile.company
        bank_account = form.cleaned_data.get('bank_account')
        date = form.cleaned_data.get('date')
        debit = form.cleaned_data.get('debit', 0)
        credit = form.cleaned_data.get('credit', 0)

        # Calculate running balance
        last_entry = BankLedger.objects.filter(
            company=self.request.user.profile.company,
            bank_account=bank_account,
            date__lte=date
        ).order_by('-date', '-id').first()
        last_balance = last_entry.balance if last_entry else 0
        form.instance.balance = last_balance + debit - credit

        messages.success(self.request, 'Bank ledger entry added successfully.')
        return super().form_valid(form)


class BankLedgerDeleteView(LoginRequiredMixin, DeleteView):
    model = BankLedger
    template_name = 'dms/ledgers/bank_ledger_confirm_delete.html'
    success_url = reverse_lazy('bank_ledger_list')
    # ==================== BANK ACCOUNTS ====================

class BankAccountListView(LoginRequiredMixin, ListView):
    model = BankAccount
    template_name = 'dms/bank_accounts/bank_account_list.html'
    context_object_name = 'accounts'
    paginate_by = 20

    def get_queryset(self):
        return BankAccount.objects.filter(
            company=self.request.user.profile.company
        ).order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_accounts'] = self.get_queryset().count()
        return context


class BankAccountCreateView(LoginRequiredMixin, CreateView):
    model = BankAccount
    form_class = BankAccountForm
    template_name = 'dms/bank_accounts/bank_account_form.html'
    success_url = reverse_lazy('bank_account_list')

    def form_valid(self, form):
        form.instance.company = self.request.user.profile.company
        messages.success(self.request, 'Bank account created successfully.')
        return super().form_valid(form)

class BankAccountUpdateView(LoginRequiredMixin, UpdateView):
    model = BankAccount
    form_class = BankAccountForm
    template_name = 'dms/bank_accounts/bank_account_form.html'
    success_url = reverse_lazy('bank_account_list')

    def form_valid(self, form):
        messages.success(self.request, 'Bank account updated successfully.')
        return super().form_valid(form)


class BankAccountDeleteView(LoginRequiredMixin, DeleteView):
    model = BankAccount
    template_name = 'dms/bank_accounts/bank_account_confirm_delete.html'
    success_url = reverse_lazy('bank_account_list')
# ============================================================================
# REPORTS & EXPORTS
# ============================================================================

def export_to_excel(queryset, model_name, columns, data_rows):
    wb = Workbook()
    ws = wb.active
    ws.title = model_name
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1F7D53", end_color="1F7D53", fill_type="solid")
    header_alignment = Alignment(horizontal="center")
    for col_idx, col_name in enumerate(columns, 1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
    for row_idx, row_data in enumerate(data_rows, 2):
        for col_idx, value in enumerate(row_data, 1):
            ws.cell(row=row_idx, column=col_idx, value=value)
    for col in ws.columns:
        max_length = 0
        col_letter = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        ws.column_dimensions[col_letter].width = min(max_length + 2, 30)
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{model_name}_{datetime.now().strftime("%Y%m%d")}.xlsx"'
    wb.save(response)
    return response


class ReportsDashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'dms/reports/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        company = self.request.user.profile.company
        today = timezone.now().date()
        months = []
        revenue_data = []
        expense_data = []
        for i in range(11, -1, -1):
            month_date = today.replace(day=1) - timedelta(days=30*i)
            month_start = month_date.replace(day=1)
            if month_date.month == 12:
                month_end = month_date.replace(year=month_date.year+1, month=1, day=1)
            else:
                month_end = month_date.replace(month=month_date.month+1, day=1)
            monthly_revenue = ClientPayment.objects.filter(company=company, payment_date__gte=month_start, payment_date__lt=month_end).aggregate(total=Sum('net_amount_received'))['total'] or 0
            monthly_expense = Expense.objects.filter(company=company, date__gte=month_start, date__lt=month_end).aggregate(total=Sum('net_amount'))['total'] or 0
            months.append(month_date.strftime('%b %Y'))
            revenue_data.append(float(monthly_revenue))
            expense_data.append(float(monthly_expense))
        context['months'] = months
        context['revenue_data'] = revenue_data
        context['expense_data'] = expense_data
        expense_by_category = Expense.objects.filter(company=company).values('expense_type').annotate(total=Sum('net_amount'))
        context['expense_categories'] = [dict(ExpenseCategory.choices).get(e['expense_type'], e['expense_type']) for e in expense_by_category]
        context['expense_category_amounts'] = [float(e['total']) for e in expense_by_category]
        top_clients = Client.objects.filter(company=company).annotate(total_revenue=Sum('payments__net_amount_received')).filter(total_revenue__isnull=False).order_by('-total_revenue')[:5]
        context['top_clients'] = top_clients
        payment_modes = ClientPayment.objects.filter(company=company).values('payment_mode').annotate(count=Count('id'))
        context['payment_mode_labels'] = [dict(PaymentMode.choices).get(p['payment_mode'], p['payment_mode']) for p in payment_modes]
        context['payment_mode_counts'] = [p['count'] for p in payment_modes]
        context['total_invoices'] = Invoice.objects.filter(company=company).count()
        context['total_paid'] = ClientPayment.objects.filter(company=company).aggregate(total=Sum('net_amount_received'))['total'] or 0
        context['total_expenses'] = Expense.objects.filter(company=company).aggregate(total=Sum('net_amount'))['total'] or 0
        context['total_clients'] = Client.objects.filter(company=company).count()
        return context


class ExportClientsView(LoginRequiredMixin, View):
    def get(self, request):
        company = request.user.profile.company
        clients = Client.objects.filter(company=company).values('name', 'client_type', 'contact_person', 'contact_number', 'ntn', 'region', 'district', 'address', 'status', 'created_at')
        columns = ['Name', 'Client Type', 'Contact Person', 'Contact Number', 'NTN', 'Region', 'District', 'Address', 'Status', 'Created Date']
        data_rows = [[c['name'], c['client_type'], c['contact_person'] or '', c['contact_number'] or '', c['ntn'] or '', c['region'] or '', c['district'] or '', c['address'] or '', c['status'], c['created_at'].date() if c['created_at'] else ''] for c in clients]
        return export_to_excel(None, 'Clients', columns, data_rows)


class ExportInvoicesView(LoginRequiredMixin, View):
    def get(self, request):
        company = request.user.profile.company
        invoices = Invoice.objects.filter(company=company).select_related('client').values('invoice_number', 'client__name', 'invoice_date', 'gross_amount', 'tax', 'net_amount')
        columns = ['Invoice #', 'Client', 'Date', 'Gross Amount', 'Tax', 'Net Amount']
        data_rows = [[i['invoice_number'], i['client__name'], i['invoice_date'], i['gross_amount'], i['tax'], i['net_amount']] for i in invoices]
        return export_to_excel(None, 'Invoices', columns, data_rows)


class ExportPaymentsView(LoginRequiredMixin, View):
    def get(self, request):
        company = request.user.profile.company
        payments = ClientPayment.objects.filter(company=company).select_related('client', 'invoice').values('client__name', 'invoice__invoice_number', 'amount_received', 'deduction_rate', 'deduction_amount', 'net_amount_received', 'payment_date', 'payment_mode', 'reference_number')
        columns = ['Client', 'Invoice #', 'Amount Received', 'Deduction %', 'Deduction Amt', 'Net Received', 'Payment Date', 'Mode', 'Reference']
        data_rows = [[p['client__name'], p['invoice__invoice_number'] or '-', p['amount_received'], p['deduction_rate'], p['deduction_amount'], p['net_amount_received'], p['payment_date'], p['payment_mode'], p['reference_number'] or ''] for p in payments]
        return export_to_excel(None, 'Payments', columns, data_rows)


class ExportExpensesView(LoginRequiredMixin, View):
    def get(self, request):
        company = request.user.profile.company
        expenses = Expense.objects.filter(company=company).values('date', 'expense_type', 'description', 'gross_amount', 'tax_rate', 'tax_amount', 'net_amount')
        columns = ['Date', 'Type', 'Description', 'Gross Amount', 'Tax Rate %', 'Tax Amount', 'Net Amount']
        data_rows = [[e['date'], e['expense_type'], e['description'], e['gross_amount'], e['tax_rate'], e['tax_amount'], e['net_amount']] for e in expenses]
        return export_to_excel(None, 'Expenses', columns, data_rows)


class ExportPurchaseOrdersView(LoginRequiredMixin, View):
    def get(self, request):
        company = request.user.profile.company
        pos = PurchaseOrder.objects.filter(company=company).select_related('client').values('po_number', 'client__name', 'po_date', 'po_amount', 'status')
        columns = ['PO #', 'Client', 'PO Date', 'Amount', 'Status']
        data_rows = [[p['po_number'], p['client__name'], p['po_date'], p['po_amount'], p['status']] for p in pos]
        return export_to_excel(None, 'Purchase Orders', columns, data_rows)


class ClientReportView(LoginRequiredMixin, ListView):
    model = Client
    template_name = 'dms/reports/client_report.html'
    context_object_name = 'clients'
    paginate_by = 20

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = Client.objects.filter(company=company)
        search = self.request.GET.get('search')
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(contact_number__icontains=search))
        client_type = self.request.GET.get('type')
        if client_type:
            qs = qs.filter(client_type=client_type)
        region = self.request.GET.get('region')
        if region:
            qs = qs.filter(region=region)
        return qs.annotate(total_revenue=Sum('payments__net_amount_received')).order_by('-total_revenue')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        qs = self.get_queryset()
        context['total_clients'] = qs.count()
        context['district_clients'] = qs.filter(client_type='District Office').count()
        context['total_revenue'] = qs.aggregate(total=Sum('total_revenue'))['total'] or 0
        context['search'] = self.request.GET.get('search', '')
        context['type'] = self.request.GET.get('type', '')
        context['region'] = self.request.GET.get('region', '')
        context['client_types'] = Client._meta.get_field('client_type').choices
        company = self.request.user.profile.company
        context['regions'] = Client.objects.filter(company=company).values_list('region', flat=True).distinct().exclude(region='')
        return context


class InvoiceReportView(LoginRequiredMixin, ListView):
    model = Invoice
    template_name = 'dms/reports/invoice_report.html'
    context_object_name = 'invoices'
    paginate_by = 20

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = Invoice.objects.filter(company=company).select_related('client')
        search = self.request.GET.get('search')
        if search:
            qs = qs.filter(Q(invoice_number__icontains=search) | Q(client__name__icontains=search))
        status = self.request.GET.get('status')
        if status == 'PAID':
            qs = qs.filter(payments__isnull=False)
        elif status == 'UNPAID':
            qs = qs.filter(payments__isnull=True)
        from_date = self.request.GET.get('from_date')
        if from_date:
            qs = qs.filter(invoice_date__gte=from_date)
        to_date = self.request.GET.get('to_date')
        if to_date:
            qs = qs.filter(invoice_date__lte=to_date)
        return qs.order_by('-invoice_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        qs = self.get_queryset()
        context['total_invoices'] = qs.count()
        context['total_amount'] = qs.aggregate(total=Sum('net_amount'))['total'] or 0
        context['paid_count'] = qs.filter(payments__isnull=False).count()
        context['unpaid_count'] = qs.filter(payments__isnull=True).count()
        context['search'] = self.request.GET.get('search', '')
        context['status'] = self.request.GET.get('status', '')
        context['from_date'] = self.request.GET.get('from_date', '')
        context['to_date'] = self.request.GET.get('to_date', '')
        today = datetime.now().date()
        months = []
        monthly_totals = []
        for i in range(5, -1, -1):
            month_date = today.replace(day=1) - timedelta(days=30*i)
            month_start = month_date.replace(day=1)
            if month_date.month == 12:
                month_end = month_date.replace(year=month_date.year+1, month=1, day=1)
            else:
                month_end = month_date.replace(month=month_date.month+1, day=1)
            total = Invoice.objects.filter(company=self.request.user.profile.company, invoice_date__gte=month_start, invoice_date__lt=month_end).aggregate(total=Sum('net_amount'))['total'] or 0
            months.append(month_date.strftime('%b %Y'))
            monthly_totals.append(float(total))
        context['months'] = months
        context['monthly_totals'] = monthly_totals
        return context


class PaymentReportView(LoginRequiredMixin, ListView):
    model = ClientPayment
    template_name = 'dms/reports/payment_report.html'
    context_object_name = 'payments'
    paginate_by = 20

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = ClientPayment.objects.filter(company=company).select_related('client', 'invoice')
        client_name = self.request.GET.get('client')
        if client_name:
            qs = qs.filter(client__name__icontains=client_name)
        mode = self.request.GET.get('mode')
        if mode:
            qs = qs.filter(payment_mode=mode)
        from_date = self.request.GET.get('from')
        if from_date:
            qs = qs.filter(payment_date__gte=from_date)
        to_date = self.request.GET.get('to')
        if to_date:
            qs = qs.filter(payment_date__lte=to_date)
        return qs.order_by('-payment_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        qs = self.get_queryset()
        context['total_payments'] = qs.count()
        total_amount = qs.aggregate(total=Sum('net_amount_received'))['total'] or 0
        context['total_amount'] = total_amount
        context['avg_payment'] = total_amount / qs.count() if qs.count() > 0 else 0
        context['client_name'] = self.request.GET.get('client', '')
        context['mode'] = self.request.GET.get('mode', '')
        context['from_date'] = self.request.GET.get('from', '')
        context['to_date'] = self.request.GET.get('to', '')
        context['modes'] = PaymentMode.choices
        return context


class ExpenseReportView(LoginRequiredMixin, ListView):
    model = Expense
    template_name = 'dms/reports/expense_report.html'
    context_object_name = 'expenses'
    paginate_by = 20

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = Expense.objects.filter(company=company)
        expense_type = self.request.GET.get('type')
        if expense_type:
            qs = qs.filter(expense_type=expense_type)
        from_date = self.request.GET.get('from')
        if from_date:
            qs = qs.filter(date__gte=from_date)
        to_date = self.request.GET.get('to')
        if to_date:
            qs = qs.filter(date__lte=to_date)
        return qs.order_by('-date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        qs = self.get_queryset()
        context['total_expenses'] = qs.count()
        total_amount = qs.aggregate(total=Sum('net_amount'))['total'] or 0
        context['total_amount'] = total_amount
        context['avg_expense'] = total_amount / qs.count() if qs.count() > 0 else 0
        context['type'] = self.request.GET.get('type', '')
        context['from_date'] = self.request.GET.get('from', '')
        context['to_date'] = self.request.GET.get('to', '')
        context['types'] = ExpenseCategory.choices
        today = datetime.now().date()
        months = []
        monthly_data = []
        for i in range(11, -1, -1):
            month_date = today.replace(day=1) - timedelta(days=30*i)
            month_start = month_date.replace(day=1)
            if month_date.month == 12:
                month_end = month_date.replace(year=month_date.year+1, month=1, day=1)
            else:
                month_end = month_date.replace(month=month_date.month+1, day=1)
            total = Expense.objects.filter(company=self.request.user.profile.company, date__gte=month_start, date__lt=month_end).aggregate(total=Sum('net_amount'))['total'] or 0
            months.append(month_date.strftime('%b %Y'))
            monthly_data.append(float(total))
        context['months'] = months
        context['monthly_data'] = monthly_data
        return context


class POReportView(LoginRequiredMixin, ListView):
    model = PurchaseOrder
    template_name = 'dms/reports/po_report.html'
    context_object_name = 'pos'
    paginate_by = 20

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = PurchaseOrder.objects.filter(company=company).select_related('client')
        search = self.request.GET.get('search')
        if search:
            qs = qs.filter(po_number__icontains=search)
        status = self.request.GET.get('status')
        if status:
            qs = qs.filter(status=status)
        from_date = self.request.GET.get('from')
        if from_date:
            qs = qs.filter(po_date__gte=from_date)
        to_date = self.request.GET.get('to')
        if to_date:
            qs = qs.filter(po_date__lte=to_date)
        return qs.order_by('-po_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        qs = self.get_queryset()
        context['total_pos'] = qs.count()
        context['total_amount'] = qs.aggregate(total=Sum('po_amount'))['total'] or 0
        context['open_pos'] = qs.filter(status='OPEN').count()
        context['completed_pos'] = qs.filter(status='COMPLETED').count()
        context['search'] = self.request.GET.get('search', '')
        context['status'] = self.request.GET.get('status', '')
        context['from_date'] = self.request.GET.get('from', '')
        context['to_date'] = self.request.GET.get('to', '')
        return context


class ProfitLossReportView(LoginRequiredMixin, TemplateView):
    template_name = 'dms/reports/profit_loss_report.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        company = self.request.user.profile.company
        from_date_str = self.request.GET.get('from')
        to_date_str = self.request.GET.get('to')
        if from_date_str:
            from_date = datetime.strptime(from_date_str, '%Y-%m-%d').date()
        else:
            from_date = timezone.now().date().replace(day=1)
        if to_date_str:
            to_date = datetime.strptime(to_date_str, '%Y-%m-%d').date()
        else:
            to_date = timezone.now().date()
        payments = ClientPayment.objects.filter(company=company, payment_date__gte=from_date, payment_date__lte=to_date)
        total_revenue = payments.aggregate(total=Sum('net_amount_received'))['total'] or 0
        expenses = Expense.objects.filter(company=company, date__gte=from_date, date__lte=to_date)
        total_expenses = expenses.aggregate(total=Sum('net_amount'))['total'] or 0
        expense_by_category = expenses.values('expense_type').annotate(total=Sum('net_amount')).order_by('-total')
        expenses_by_category = [(dict(ExpenseCategory.choices).get(item['expense_type'], item['expense_type']), item['total'] or 0) for item in expense_by_category]
        net_profit = total_revenue - total_expenses
        today = timezone.now().date()
        months = []
        revenue_series = []
        expense_series = []
        for i in range(11, -1, -1):
            month_date = today.replace(day=1) - timedelta(days=30*i)
            month_start = month_date.replace(day=1)
            if month_date.month == 12:
                month_end = month_date.replace(year=month_date.year+1, month=1, day=1)
            else:
                month_end = month_date.replace(month=month_date.month+1, day=1)
            month_rev = ClientPayment.objects.filter(company=company, payment_date__gte=month_start, payment_date__lt=month_end).aggregate(total=Sum('net_amount_received'))['total'] or 0
            month_exp = Expense.objects.filter(company=company, date__gte=month_start, date__lt=month_end).aggregate(total=Sum('net_amount'))['total'] or 0
            months.append(month_date.strftime('%b %Y'))
            revenue_series.append(float(month_rev))
            expense_series.append(float(month_exp))
        context.update({
            'from_date': from_date,
            'to_date': to_date,
            'total_revenue': total_revenue,
            'expenses_by_category': expenses_by_category,
            'total_expenses': total_expenses,
            'net_profit': net_profit,
            'revenue_labels': months,
            'revenue_series': revenue_series,
            'expense_series': expense_series,
        })
        return context


class ExportProfitLossView(LoginRequiredMixin, View):
    def get(self, request):
        company = request.user.profile.company
        from_date_str = request.GET.get('from')
        to_date_str = request.GET.get('to')
        if from_date_str:
            from_date = datetime.strptime(from_date_str, '%Y-%m-%d').date()
        else:
            from_date = timezone.now().date().replace(day=1)
        if to_date_str:
            to_date = datetime.strptime(to_date_str, '%Y-%m-%d').date()
        else:
            to_date = timezone.now().date()
        payments = ClientPayment.objects.filter(company=company, payment_date__gte=from_date, payment_date__lte=to_date)
        total_revenue = payments.aggregate(total=Sum('net_amount_received'))['total'] or 0
        expenses = Expense.objects.filter(company=company, date__gte=from_date, date__lte=to_date)
        total_expenses = expenses.aggregate(total=Sum('net_amount'))['total'] or 0
        expense_by_cat = expenses.values('expense_type').annotate(total=Sum('net_amount'))
        wb = Workbook()
        ws = wb.active
        ws.title = "Profit & Loss"
        header_fill = PatternFill(start_color="1F7D53", end_color="1F7D53", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")
        ws['A1'] = "Profit & Loss Statement"
        ws['A1'].font = Font(bold=True, size=14)
        ws['A2'] = f"Period: {from_date} to {to_date}"
        ws.merge_cells('A1:C1')
        ws.merge_cells('A2:C2')
        ws['A4'] = "Revenue"
        ws['A4'].font = Font(bold=True)
        ws['A5'] = "Total Revenue"
        ws['B5'] = total_revenue
        ws['C5'] = "PKR"
        ws['A7'] = "Expenses"
        ws['A7'].font = Font(bold=True)
        row = 8
        for cat in expense_by_cat:
            label = dict(ExpenseCategory.choices).get(cat['expense_type'], cat['expense_type'])
            ws[f'A{row}'] = label
            ws[f'B{row}'] = cat['total'] or 0
            ws[f'C{row}'] = "PKR"
            row += 1
        ws[f'A{row}'] = "Total Expenses"
        ws[f'B{row}'] = total_expenses
        ws[f'C{row}'] = "PKR"
        ws[f'A{row}'].font = Font(bold=True)
        net = total_revenue - total_expenses
        row += 2
        ws[f'A{row}'] = "Net Profit / Loss"
        ws[f'B{row}'] = net
        ws[f'C{row}'] = "PKR"
        ws[f'A{row}'].font = Font(bold=True, color="1F7D53" if net >= 0 else "DC3545")
        ws[f'B{row}'].font = Font(bold=True, color="1F7D53" if net >= 0 else "DC3545")
        for col in ['A', 'B', 'C']:
            ws.column_dimensions[col].width = 25
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = f'attachment; filename="Profit_Loss_{from_date}_to_{to_date}.xlsx"'
        wb.save(response)
        return response


# ============================================================================
# SETTINGS (COMPANY, TAX, BANK)
# ============================================================================

class SettingsDashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'dms/settings/settings_dashboard.html'

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role != 'Admin':
            messages.error(request, 'Only administrators can access settings.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_companies'] = Company.objects.count()
        context['total_taxes'] = TaxConfiguration.objects.count()
        context['active_taxes'] = TaxConfiguration.objects.filter(status='ACTIVE').count()
        context['total_bank_accounts'] = BankAccount.objects.count()
        context['recent_companies'] = Company.objects.all().order_by('-created_at')[:5]
        context['recent_taxes'] = TaxConfiguration.objects.all().order_by('-created_at')[:5]
        context['recent_banks'] = BankAccount.objects.all().order_by('-created_at')[:5]
        return context


class CompanyListView(LoginRequiredMixin, ListView):
    model = Company
    template_name = 'dms/settings/company_list.html'
    context_object_name = 'companies'
    paginate_by = 20

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role != 'Admin':
            messages.error(request, 'Only administrators can access company settings.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        queryset = Company.objects.all()
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(Q(name__icontains=search) | Q(ntn__icontains=search) | Q(email__icontains=search))
        return queryset.order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_companies'] = Company.objects.count()
        context['active_companies'] = Company.objects.count()
        return context


class CompanyCreateView(LoginRequiredMixin, CreateView):
    model = Company
    form_class = CompanyForm
    template_name = 'dms/settings/company_form.html'
    success_url = reverse_lazy('company_list')

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role != 'Admin':
            messages.error(request, 'Only administrators can create companies.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        messages.success(self.request, f'Company {form.instance.name} created successfully!')
        return super().form_valid(form)


class CompanyUpdateView(LoginRequiredMixin, UpdateView):
    model = Company
    form_class = CompanyForm
    template_name = 'dms/settings/company_form.html'
    success_url = reverse_lazy('company_list')

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role != 'Admin':
            messages.error(request, 'Only administrators can edit companies.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        messages.success(self.request, f'Company {form.instance.name} updated successfully!')
        return super().form_valid(form)


class CompanyDeleteView(LoginRequiredMixin, DeleteView):
    model = Company
    template_name = 'dms/settings/company_confirm_delete.html'
    success_url = reverse_lazy('company_list')

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role != 'Admin':
            messages.error(request, 'Only administrators can delete companies.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def delete(self, request, *args, **kwargs):
        company = self.get_object()
        messages.success(request, f'Company {company.name} deleted successfully!')
        return super().delete(request, *args, **kwargs)


class TaxConfigurationListView(LoginRequiredMixin, ListView):
    model = TaxConfiguration
    template_name = 'dms/settings/tax_list.html'
    context_object_name = 'taxes'
    paginate_by = 20

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role != 'Admin':
            messages.error(request, 'Only administrators can access tax settings.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        queryset = TaxConfiguration.objects.all()
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(name__icontains=search)
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        return queryset.order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_taxes'] = TaxConfiguration.objects.count()
        context['active_taxes'] = TaxConfiguration.objects.filter(status='ACTIVE').count()
        context['status_choices'] = TaxStatus.choices
        return context


class TaxConfigurationCreateView(LoginRequiredMixin, CreateView):
    model = TaxConfiguration
    form_class = TaxConfigurationForm
    template_name = 'dms/settings/tax_form.html'
    success_url = reverse_lazy('tax_configuration_list')

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role != 'Admin':
            messages.error(request, 'Only administrators can create tax configurations.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        messages.success(self.request, f'Tax configuration {form.instance.name} created successfully!')
        return super().form_valid(form)


class TaxConfigurationUpdateView(LoginRequiredMixin, UpdateView):
    model = TaxConfiguration
    form_class = TaxConfigurationForm
    template_name = 'dms/settings/tax_form.html'
    success_url = reverse_lazy('tax_configuration_list')

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role != 'Admin':
            messages.error(request, 'Only administrators can edit tax configurations.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        messages.success(self.request, f'Tax configuration {form.instance.name} updated successfully!')
        return super().form_valid(form)


class TaxConfigurationDeleteView(LoginRequiredMixin, DeleteView):
    model = TaxConfiguration
    template_name = 'dms/settings/tax_confirm_delete.html'
    success_url = reverse_lazy('tax_configuration_list')

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role != 'Admin':
            messages.error(request, 'Only administrators can delete tax configurations.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)


class SettingsBankAccountListView(LoginRequiredMixin, ListView):
    model = BankAccount
    template_name = 'dms/settings/bank_list.html'
    context_object_name = 'accounts'
    paginate_by = 20

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role not in ['Admin', 'Accounts User']:
            messages.error(request, 'You do not have permission to view bank accounts.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        if self.request.user.profile.role == 'Admin':
            queryset = BankAccount.objects.all()
        else:
            queryset = BankAccount.objects.filter(company=self.request.user.profile.company)
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(Q(bank_name__icontains=search) | Q(account_number__icontains=search))
        return queryset.order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_accounts'] = self.get_queryset().count()
        return context


class SettingsBankAccountCreateView(LoginRequiredMixin, CreateView):
    model = BankAccount
    form_class = BankAccountForm
    template_name = 'dms/settings/bank_form.html'
    success_url = reverse_lazy('bank_account_list')

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role not in ['Admin', 'Accounts User']:
            messages.error(request, 'You do not have permission to create bank accounts.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        if self.request.user.profile.role != 'Admin':
            form.instance.company = self.request.user.profile.company
        messages.success(self.request, f'Bank account {form.instance.bank_name} created successfully!')
        return super().form_valid(form)


class SettingsBankAccountUpdateView(LoginRequiredMixin, UpdateView):
    model = BankAccount
    form_class = BankAccountForm
    template_name = 'dms/settings/bank_form.html'
    success_url = reverse_lazy('bank_account_list')

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role not in ['Admin', 'Accounts User']:
            messages.error(request, 'You do not have permission to edit bank accounts.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        messages.success(self.request, f'Bank account {form.instance.bank_name} updated successfully!')
        return super().form_valid(form)


class SettingsBankAccountDeleteView(LoginRequiredMixin, DeleteView):
    model = BankAccount
    template_name = 'dms/settings/bank_confirm_delete.html'
    success_url = reverse_lazy('bank_account_list')

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role not in ['Admin', 'Accounts User']:
            messages.error(request, 'You do not have permission to delete bank accounts.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)


# ============================================================================
# USER MANAGEMENT (ADMIN ONLY)
# ============================================================================

class UserManagementListView(LoginRequiredMixin, ListView):
    model = User
    template_name = 'dms/settings/users/user_list.html'
    context_object_name = 'users'
    paginate_by = 20

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role != 'Admin':
            messages.error(request, 'Only administrators can access user management.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        queryset = User.objects.all().select_related('profile__company')
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(Q(username__icontains=search) | Q(email__icontains=search) | Q(first_name__icontains=search) | Q(last_name__icontains=search))
        role = self.request.GET.get('role')
        if role:
            queryset = queryset.filter(profile__role=role)
        status = self.request.GET.get('status')
        if status == 'active':
            queryset = queryset.filter(is_active=True)
        elif status == 'inactive':
            queryset = queryset.filter(is_active=False)
        company = self.request.GET.get('company')
        if company:
            queryset = queryset.filter(profile__company_id=company)
        return queryset.order_by('-date_joined')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_users'] = User.objects.count()
        context['active_users'] = User.objects.filter(is_active=True).count()
        context['inactive_users'] = User.objects.filter(is_active=False).count()
        context['admin_count'] = User.objects.filter(profile__role='Admin').count()
        context['accounts_count'] = User.objects.filter(profile__role='Accounts User').count()
        context['data_entry_count'] = User.objects.filter(profile__role='Data Entry User').count()
        context['view_only_count'] = User.objects.filter(profile__role='View-only User').count()
        context['role_choices'] = UserRole.choices
        context['companies'] = Company.objects.all()
        context['current_role'] = self.request.GET.get('role', '')
        context['current_status'] = self.request.GET.get('status', '')
        context['current_company'] = self.request.GET.get('company', '')
        context['current_search'] = self.request.GET.get('search', '')
        return context


class UserDetailView(LoginRequiredMixin, DetailView):
    model = User
    template_name = 'dms/settings/users/user_detail.html'
    context_object_name = 'user_obj'

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role != 'Admin':
            messages.error(request, 'Only administrators can view user details.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user_obj = self.get_object()
        if user_obj.profile.role == 'Admin':
            context['user_stats'] = {
                'clients_created': Client.objects.count(),
                'invoices_created': Invoice.objects.count(),
                'payments_recorded': ClientPayment.objects.count(),
            }
        else:
            context['user_stats'] = {
                'clients_created': Client.objects.filter(company=user_obj.profile.company).count(),
                'invoices_created': Invoice.objects.filter(company=user_obj.profile.company).count(),
                'payments_recorded': ClientPayment.objects.filter(company=user_obj.profile.company).count(),
            }
        context['recent_activities'] = self.get_user_activities(user_obj)
        return context

    def get_user_activities(self, user):
        activities = []
        if user.profile.role == 'Admin':
            recent_clients = Client.objects.all().order_by('-created_at')[:5]
            recent_invoices = Invoice.objects.all().order_by('-created_at')[:5]
            recent_payments = ClientPayment.objects.all().order_by('-created_at')[:5]
        else:
            recent_clients = Client.objects.filter(company=user.profile.company).order_by('-created_at')[:5]
            recent_invoices = Invoice.objects.filter(company=user.profile.company).order_by('-created_at')[:5]
            recent_payments = ClientPayment.objects.filter(company=user.profile.company).order_by('-created_at')[:5]
        for client in recent_clients:
            activities.append({'type': 'client', 'action': 'created', 'description': f'Client added: {client.name}', 'date': client.created_at})
        for invoice in recent_invoices:
            activities.append({'type': 'invoice', 'action': 'created', 'description': f'Invoice created: {invoice.invoice_number}', 'date': invoice.created_at})
        for payment in recent_payments:
            activities.append({'type': 'payment', 'action': 'recorded', 'description': f'Payment recorded: PKR {payment.amount_received:,.2f}', 'date': payment.created_at})
        activities.sort(key=lambda x: x['date'], reverse=True)
        return activities[:15]


class UserCreateView(LoginRequiredMixin, CreateView):
    model = User
    form_class = AdminUserCreateForm
    template_name = 'dms/settings/users/user_form.html'
    success_url = reverse_lazy('user_management')

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role != 'Admin':
            messages.error(request, 'Only administrators can create users.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Add New User'
        context['submit_text'] = 'Create User'
        return context

    def form_valid(self, form):
        messages.success(self.request, f'User {form.cleaned_data["username"]} created successfully!')
        return super().form_valid(form)


class UserUpdateView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = AdminUserUpdateForm
    template_name = 'dms/settings/users/user_form.html'
    success_url = reverse_lazy('user_management')

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role != 'Admin':
            messages.error(request, 'Only administrators can edit users.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user_id'] = self.object.id
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Edit User: {self.object.username}'
        context['submit_text'] = 'Update User'
        return context

    def form_valid(self, form):
        messages.success(self.request, f'User {form.cleaned_data["username"]} updated successfully!')
        return super().form_valid(form)


class UserDeleteView(LoginRequiredMixin, DeleteView):
    model = User
    template_name = 'dms/settings/users/user_confirm_delete.html'
    success_url = reverse_lazy('user_management')

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role != 'Admin':
            messages.error(request, 'Only administrators can delete users.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def delete(self, request, *args, **kwargs):
        user = self.get_object()
        if user == request.user:
            messages.error(request, 'You cannot delete your own account.')
            return redirect('user_management')
        username = user.username
        user.delete()
        messages.success(request, f'User {username} deleted successfully!')
        return redirect(self.success_url)


class UserStatusToggleView(LoginRequiredMixin, View):
    def post(self, request, pk):
        if request.user.profile.role != 'Admin':
            return JsonResponse({'error': 'Unauthorized'}, status=403)
        user = get_object_or_404(User, pk=pk)
        if user == request.user:
            return JsonResponse({'error': 'You cannot change your own status'}, status=400)
        user.is_active = not user.is_active
        user.save()
        status = 'activated' if user.is_active else 'deactivated'
        return JsonResponse({'success': True, 'message': f'User {status} successfully', 'is_active': user.is_active})


class UserRoleUpdateView(LoginRequiredMixin, FormView):
    template_name = 'dms/settings/users/user_role_update.html'
    form_class = UserRoleUpdateForm
    success_url = reverse_lazy('user_management')

    def dispatch(self, request, *args, **kwargs):
        if request.user.profile.role != 'Admin':
            messages.error(request, 'Only administrators can update user roles.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user_id'] = self.kwargs.get('pk')
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user_obj'] = get_object_or_404(User, pk=self.kwargs.get('pk'))
        return context

    def form_valid(self, form):
        user = get_object_or_404(User, pk=self.kwargs.get('pk'))
        user.profile.role = form.cleaned_data['role']
        user.profile.company = form.cleaned_data['company']
        user.profile.save()
        messages.success(self.request, f'Role updated for user {user.username} successfully!')
        return super().form_valid(form)


# ============================================================================
# NOTIFICATIONS
# ============================================================================

class NotificationListView(LoginRequiredMixin, ListView):
    model = Notification
    template_name = 'dms/notifications/notification_list.html'
    context_object_name = 'notifications'
    paginate_by = 30

    def get_queryset(self):
        company = self.request.user.profile.company
        qs = Notification.objects.filter(company=company, user=self.request.user)
        status = self.request.GET.get('status')
        if status == 'unread':
            qs = qs.filter(is_read=False)
        elif status == 'read':
            qs = qs.filter(is_read=True)
        return qs.order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        qs = self.get_queryset()
        context['total_notifications'] = qs.count()
        context['unread_count'] = qs.filter(is_read=False).count()
        context['current_status'] = self.request.GET.get('status', '')
        return context


class NotificationMarkReadView(LoginRequiredMixin, View):
    def post(self, request, pk):
        notification = get_object_or_404(Notification, pk=pk, user=request.user)
        notification.is_read = True
        notification.save()
        return JsonResponse({'status': 'success'})


class NotificationMarkAllReadView(LoginRequiredMixin, View):
    def post(self, request):
        Notification.objects.filter(company=request.user.profile.company, user=request.user, is_read=False).update(is_read=True)
        return JsonResponse({'status': 'success'})


class NotificationDeleteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        notification = get_object_or_404(Notification, pk=pk, user=request.user)
        notification.delete()
        return JsonResponse({'status': 'success'})


def create_notification(company, user, notification_type, title, message, link=None):
    Notification.objects.create(company=company, user=user, notification_type=notification_type, title=title, message=message, link=link)


def check_low_stock_notifications():
    for item in Item.objects.filter(stock_quantity__lte=F('min_stock_level'), is_active=True):
        users = User.objects.filter(profile__company=item.company, profile__role__in=['Admin', 'Data Entry User'])
        for user in users:
            if not Notification.objects.filter(company=item.company, user=user, notification_type='low_stock', title__icontains=item.item_name, created_at__gte=timezone.now() - timedelta(days=1)).exists():
                create_notification(item.company, user, 'low_stock', f'Low Stock Alert: {item.item_name}', f'Current stock: {item.stock_quantity} {item.unit}. Minimum required: {item.min_stock_level}.', f'/inventory/items/{item.id}/')


def check_pending_invoices_notifications():
    thirty_days_ago = timezone.now().date() - timedelta(days=30)
    for invoice in Invoice.objects.filter(invoice_date__lte=thirty_days_ago, company__isnull=False).exclude(payments__isnull=False):
        paid_amount = ClientPayment.objects.filter(invoice=invoice).aggregate(total=Sum('net_amount_received'))['total'] or 0
        if paid_amount < invoice.net_amount:
            users = User.objects.filter(profile__company=invoice.company, profile__role__in=['Admin', 'Accounts User'])
            for user in users:
                if not Notification.objects.filter(company=invoice.company, user=user, notification_type='pending_invoice', title__icontains=invoice.invoice_number, created_at__gte=timezone.now() - timedelta(days=1)).exists():
                    create_notification(invoice.company, user, 'pending_invoice', f'Pending Invoice: {invoice.invoice_number}', f'Invoice of PKR {invoice.net_amount:,.2f} is overdue for client {invoice.client.name}.', f'/invoices/{invoice.id}/')