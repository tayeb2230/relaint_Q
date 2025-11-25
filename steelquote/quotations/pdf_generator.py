"""PDF generation for quotations using WeasyPrint."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone

if TYPE_CHECKING:
    from steelquote.estimation.models import Estimate
    from steelquote.rfq.models import Project

logger = logging.getLogger(__name__)


def generate_quotation_pdf(project: Project, estimate: Estimate, language: str = "en") -> tuple[Path, bool, str | None]:
    """
    Generate PDF quotation from estimate.
    
    Args:
        project: Project instance
        estimate: Estimate instance  
        language: Language code (en/ar)
        
    Returns:
        Tuple of (file_path, is_pdf, error_message)
        - file_path: Path to generated file (PDF or text)
        - is_pdf: True if PDF was generated, False if fallback text
        - error_message: Error message if PDF generation failed, None if successful
    """
    try:
        from weasyprint import HTML, CSS
        
        # Prepare context
        # Get company info from settings
        quote_context = getattr(settings, 'QUOTE_TEMPLATE_CONTEXT', {})
        company_name = quote_context.get('company_name', 'SteelQuote')
        company_trn = quote_context.get('trn', 'TRN000000')
        
        # Calculate margin amount
        margin_amount = estimate.sell_price - estimate.direct_cost - estimate.overheads - estimate.contingency
        
        context = {
            "project": project,
            "estimate": estimate,
            "items": estimate.items.all().order_by('category', 'id'),
            "generated_at": timezone.now(),
            "company_name": company_name,
            "company_trn": company_trn,
            "validity_days": 30,
            "language": language,
            "STATIC_ROOT": str(settings.BASE_DIR / "static"),  # For logo access
            "margin_amount": margin_amount,  # Pre-calculated margin for template
        }
        
        # Render HTML
        html_string = render_to_string(f"quotations/quote_pdf_{language}.html", context)
        
        # Output directory
        output_dir = Path(settings.MEDIA_ROOT) / "quotations"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Output filename
        timestamp = int(timezone.now().timestamp())
        filename = f"quote_{project.code}_{estimate.id}_{timestamp}.pdf"
        output_path = output_dir / filename
        
        # Generate PDF - create HTML object first, then write PDF
        # Use base_url for loading static assets like images
        base_url = str(settings.BASE_DIR / "static" / "")
        html_doc = HTML(string=html_string, base_url=base_url)
        
        # Write PDF to file
        html_doc.write_pdf(target=str(output_path))
        
        logger.info(f"Generated PDF: {output_path}")
        
        return output_path, True, None
        
    except ImportError as e:
        logger.error(f"WeasyPrint not installed: {e}")
        logger.info("Install with: pip install WeasyPrint")
        error_msg = "WeasyPrint is not installed. Please install it with: pip install WeasyPrint"
        fallback_path = _generate_fallback_pdf(project, estimate)
        return fallback_path, False, error_msg
    
    except Exception as e:
        error_msg = str(e)
        logger.error(f"PDF generation failed: {e}")
        
        # Check for missing system library errors (common on macOS)
        user_error_msg = None
        if "libgobject" in error_msg.lower() or "dlopen" in error_msg.lower():
            import platform
            system = platform.system()
            
            if system == "Darwin":  # macOS
                install_cmd = "brew install cairo pango gdk-pixbuf libffi"
                user_error_msg = (
                    "PDF generation requires system libraries that are not installed.\n\n"
                    f"Please run this command in your terminal:\n{install_cmd}\n\n"
                    "Then restart your Django application."
                )
                logger.error(
                    "WeasyPrint requires system libraries. Install them with:\n"
                    f"  {install_cmd}\n"
                    "Then restart your application."
                )
            elif system == "Linux":
                install_cmd = "sudo apt-get install python3-cffi python3-brotli libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b libpango-1.0-0 libgdk-pixbuf2.0-0"
                user_error_msg = (
                    "PDF generation requires system libraries that are not installed.\n\n"
                    f"Please run this command:\n{install_cmd}\n\n"
                    "(or equivalent for your distribution)"
                )
                logger.error(
                    "WeasyPrint requires system libraries. Install them with:\n"
                    f"  {install_cmd}\n"
                    "(or equivalent for your distribution)"
                )
            else:
                user_error_msg = (
                    "PDF generation requires system libraries (Cairo, Pango, etc.) "
                    "that are not installed. Please install them for your operating system."
                )
                logger.error(
                    "WeasyPrint requires system libraries. Please install Cairo, Pango, "
                    "and related dependencies for your operating system."
                )
        else:
            user_error_msg = f"PDF generation failed: {error_msg}"
        
        fallback_path = _generate_fallback_pdf(project, estimate)
        return fallback_path, False, user_error_msg


def _generate_fallback_pdf(project: Project, estimate: Estimate) -> Path:
    """Generate a simple text file if PDF generation fails."""
    output_dir = Path(settings.MEDIA_ROOT) / "quotations"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = int(timezone.now().timestamp())
    filename = f"quote_{project.code}_{estimate.id}_{timestamp}.txt"
    output_path = output_dir / filename
    
    # Generate simple text quote
    content = f"""
QUOTATION
================================================================================

Project: {project.name}
Code: {project.code}
Client: {project.client.name if hasattr(project, 'client') else 'N/A'}
Date: {timezone.now().strftime('%Y-%m-%d')}

================================================================================
COST BREAKDOWN
================================================================================

"""
    
    for item in estimate.items.all():
        content += f"{item.category.upper():20} {item.total_cost:>15,.2f} AED\n"
        content += f"  {item.description}\n\n"
    
    # Calculate breakdown from estimate fields
    margin = float(estimate.sell_price - estimate.direct_cost - estimate.overheads - estimate.contingency)
    content += f"""
================================================================================
SUMMARY
================================================================================

Direct Cost:          {float(estimate.direct_cost):>15,.2f} AED
Overhead:             {float(estimate.overheads):>15,.2f} AED
Contingency:          {float(estimate.contingency):>15,.2f} AED
Margin:               {margin:>15,.2f} AED
--------------------------------------------------------------------------------
Sell Price:           {float(estimate.sell_price):>15,.2f} AED
VAT (5%):             {float(estimate.vat_5pct):>15,.2f} AED
================================================================================
GRAND TOTAL:          {float(estimate.grand_total):>15,.2f} AED
================================================================================

Valid for: 30 days

"""
    # Get company info from settings
    quote_context = getattr(settings, 'QUOTE_TEMPLATE_CONTEXT', {})
    company_name = quote_context.get('company_name', 'SteelQuote')
    company_trn = quote_context.get('trn', 'TRN000000')
    content += f"""
{company_name}
TRN: {company_trn}
"""
    
    output_path.write_text(content, encoding='utf-8')
    
    logger.warning(f"Generated fallback text quote: {output_path}")
    
    return output_path

