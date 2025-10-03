# store/utils.py

from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from weasyprint import HTML
from io import BytesIO
from django.conf import settings
import os
from xhtml2pdf import pisa


def render_to_pdf(template_src, context_dict={}):
    html = render_to_string(template_src, context_dict)
    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(html.encode("utf-8")), result)
    if not pdf.err:
        return result.getvalue()
    return None


def send_receipt_email(to_email, context):
    pdf = render_to_pdf('store/receipt_pdf.html', context)
    if pdf and to_email:
        email = EmailMessage(
            "Your Receipt - JVICK COLLECTION",
            "Please find your receipt attached.",
            settings.DEFAULT_FROM_EMAIL,
            [to_email]
        )
        email.attach("receipt.pdf", pdf, 'application/pdf')
        email.send()


def send_receipt_pdf(sale, to_email):
    html_string = render_to_string('store/receipt_pdf.html', {'sale': sale})
    pdf = HTML(string=html_string).write_pdf()

    email = EmailMessage(
        'Your Receipt - JVICK COLLECTION',
        'Thanks for your purchase. Please find your receipt attached.',
        to=[to_email]
    )
    email.attach(f"receipt_{sale.id}.pdf", pdf, 'application/pdf')
    email.send()

def log_action(user, action, model, details=''):
    from .models import ActivityLog
    ActivityLog.objects.create(user=user, action=action, model=model, details=details)
