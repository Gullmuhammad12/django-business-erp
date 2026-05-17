# Django ERP System

A modular ERP application for business management – built with Django.

## Features

- **Client Management** – CRUD, CSV/Excel import/export, client statistics
- **Inventory Management** – Items, stock movements (IN/OUT/Adjustment), low stock alerts
- **Purchase Orders** – Dynamic item rows, file upload, auto PO number generation
- **Delivery Challans** – Dynamic items, PDF generation with signature fields
- **Invoices** – Auto invoice number, tax calculation, PDF export
- **Payments** – Deduction calculation, receipt image upload, region/district filters
- **Cheques** – Status tracking (Received/Cleared/Bounced)
- **Expenses** – Tax calculation, file attachments
- **Ledgers** – Bank and Cash ledgers with running balance and date filters
- **Reports** – Analytics dashboard (charts), Excel exports for all modules
- **Notifications** – Low stock alerts, pending invoice reminders, real‑time bell
- **User Management** – Role‑based access (Admin, Accounts, Data Entry, View‑only)

## Tech Stack

- Django 3.2+
- Bootstrap 5, Chart.js
- ReportLab (PDF), OpenPyXL (Excel)
- SQLite / PostgreSQL

## Installation

```bash
git clone https://github.com/yourusername/django-erp.git
cd django-erp
python -m venv venv
source venv/bin/activate   # or venv\Scripts\activate on Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
