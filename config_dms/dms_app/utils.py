from io import BytesIO
from django.http import HttpResponse
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT

def render_to_pdf(template_src, context_dict=None):
    """
    Dummy placeholder – keep only if used elsewhere.
    For actual PDF generation, use dedicated views with reportlab.
    """
    # If you have legacy code that calls render_to_pdf, adapt it here
    # Otherwise, remove this function entirely.
    raise NotImplementedError("Use reportlab directly in views, see InvoicePDFView")