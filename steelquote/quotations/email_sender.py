"""Email delivery for quotations."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

from django.conf import settings
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.utils import timezone

if TYPE_CHECKING:
    from steelquote.estimation.models import Estimate
    from steelquote.rfq.models import Project

logger = logging.getLogger(__name__)


def send_quotation_email(
    project: Project,
    estimate: Estimate,
    pdf_path: Path,
    recipients: list[str],
    cc: list[str] | None = None,
    message: str = "",
) -> bool:
    """
    Send quotation via email with PDF attachment.
    
    Args:
        project: Project instance
        estimate: Estimate instance
        pdf_path: Path to PDF file
        recipients: List of recipient email addresses
        cc: Optional list of CC addresses
        message: Optional custom message
        
    Returns:
        True if email sent successfully
    """
    try:
        # Prepare email content
        subject = f"Quotation for {project.name} - {project.code}"
        
        quote_context = getattr(settings, 'QUOTE_TEMPLATE_CONTEXT', {})
        company_name = quote_context.get('company_name', getattr(settings, 'QUOTE_TEMPLATE_COMPANY_NAME', 'SteelQuote'))
        
        context = {
            "project": project,
            "estimate": estimate,
            "message": message,
            "company_name": company_name,
        }
        
        html_body = render_to_string("quotations/quote_email.html", context)
        
        # Plain text fallback
        text_body = f"""
Dear Client,

Please find attached our quotation for {project.name}.

Project: {project.name}
Code: {project.code}
Total: {float(estimate.grand_total):,.2f} AED

{message}

Valid for: 30 days from date of quotation.

Best regards,
{company_name}
"""
        
        # Create email
        email = EmailMessage(
            subject=subject,
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=recipients,
            cc=cc or [],
        )
        
        # Add HTML version
        email.content_subtype = "html"
        email.body = html_body
        
        # Attach PDF
        if pdf_path.exists():
            email.attach_file(str(pdf_path))
            logger.info(f"Attached PDF: {pdf_path.name}")
        else:
            logger.warning(f"PDF not found: {pdf_path}")
        
        # Send
        email.send(fail_silently=False)
        
        logger.info(f"Sent quotation email to {', '.join(recipients)}")
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return False


