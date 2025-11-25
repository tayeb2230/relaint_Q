"""Quotation background tasks."""
from __future__ import annotations

import logging

from celery import shared_task

from steelquote.common.adapters import AdapterFactory
from .models import Quote
from .services import generate_quote_revision

logger = logging.getLogger(__name__)


@shared_task
def generate_quote_pdf(quote_id: int) -> str:
    quote = Quote.objects.get(pk=quote_id)
    revision = generate_quote_revision(quote)
    logger.info("Generated quote PDF %s", revision.pk)
    return revision.pdf_file.url


@shared_task
def draft_quote_narrative(quote_id: int) -> dict[str, str]:
    quote = Quote.objects.get(pk=quote_id)
    
    try:
        # Get LLM adapter for enhanced narrative generation
        llm_adapter = AdapterFactory.get_llm_adapter()
        
        # Create context for LLM
        context = {
            "project_name": quote.estimate.project.name,
            "project_sector": quote.estimate.project.sector,
            "client_name": quote.estimate.project.client.name,
            "estimate_total": float(quote.estimate.total_cost),
            "margin_pct": float(quote.margin_pct),
            "language": quote.language
        }
        
        # Generate enhanced narrative using LLM
        prompt = f"""
        Generate a professional quotation narrative for a steel construction project:
        Project: {context['project_name']}
        Sector: {context['project_sector']}
        Client: {context['client_name']}
        Language: {context['language']}
        
        Please provide:
        1. A clear scope description
        2. Detailed inclusions list
        3. Clear exclusions list
        4. Professional tone appropriate for the construction industry
        """
        
        enhanced_narrative = llm_adapter.generate_text(prompt, context)
        
        # Parse the LLM response and structure it
        if "error" not in enhanced_narrative:
            # TODO: Parse the LLM response into structured format
            narrative = {
                "scope": f"Fabrication and erection of {quote.estimate.project.name} structural steel.",
                "inclusions": [
                    "Supply of structural steel members",
                    "Surface preparation and coating as specified", 
                    "Erection with certified rigging crew",
                ],
                "exclusions": [
                    "Civil foundation works",
                    "Temporary power or utilities",
                    "Authority approvals",
                ],
                "llm_enhanced": True,
                "llm_response": enhanced_narrative
            }
        else:
            # Fallback to default narrative
            narrative = {
                "scope": f"Fabrication and erection of {quote.estimate.project.name} structural steel.",
                "inclusions": [
                    "Supply of structural steel members",
                    "Surface preparation and coating as specified",
                    "Erection with certified rigging crew",
                ],
                "exclusions": [
                    "Civil foundation works", 
                    "Temporary power or utilities",
                    "Authority approvals",
                ],
                "llm_enhanced": False,
                "llm_error": enhanced_narrative
            }
        
        logger.info("Drafted narrative for quote %s (LLM enhanced: %s)", 
                   quote_id, narrative.get("llm_enhanced", False))
        return narrative
        
    except Exception as e:
        logger.error("Failed to generate enhanced narrative for quote %s: %s", quote_id, str(e))
        # Fallback to basic narrative
        narrative = {
            "scope": f"Fabrication and erection of {quote.estimate.project.name} structural steel.",
            "inclusions": [
                "Supply of structural steel members",
                "Surface preparation and coating as specified",
                "Erection with certified rigging crew",
            ],
            "exclusions": [
                "Civil foundation works",
                "Temporary power or utilities", 
                "Authority approvals",
            ],
            "llm_enhanced": False,
            "error": str(e)
        }
        return narrative
