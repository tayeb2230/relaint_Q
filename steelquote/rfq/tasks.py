"""RFQ background tasks."""
from __future__ import annotations

import logging
from datetime import datetime

from celery import shared_task
from django.db import transaction

from steelquote.common.adapters import AdapterFactory
from .models import RFQ, RFQFile

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def parse_rfq_file(self, rfq_file_id: int) -> dict[str, str]:
    """Parse RFQ files for metadata and text content."""
    rfq_file = RFQFile.objects.get(pk=rfq_file_id)
    logger.info("Parsing RFQ file %s", rfq_file_id)
    
    try:
        # Get appropriate document parser based on file type
        document_parser = AdapterFactory.get_document_parser(rfq_file.file_type)
        
        # Parse the document
        if rfq_file.file_type == RFQFile.FileType.PDF:
            parse_result = document_parser.parse_pdf(str(rfq_file.file.path))
        elif rfq_file.file_type in {RFQFile.FileType.DWG, RFQFile.FileType.IFC}:
            parse_result = document_parser.parse_cad(str(rfq_file.file.path))
        else:
            parse_result = {"summary": "stubbed generic parse", "error": "Unsupported file type"}
        
        # Get LLM adapter for enhanced processing
        llm_adapter = AdapterFactory.get_llm_adapter()
        
        # Use LLM to enhance the parsed content
        if "error" not in parse_result:
            enhanced_result = llm_adapter.parse_document(str(rfq_file.file.path), rfq_file.file_type)
            parse_result.update(enhanced_result)
        
        rfq_file.parsed_text = parse_result
        rfq_file.parse_status = "completed"
        rfq_file.parsed_at = datetime.utcnow()
        rfq_file.save(update_fields=["parsed_text", "parse_status", "parsed_at", "updated_at"])
        
        logger.info("Successfully parsed RFQ file %s", rfq_file_id)
        return {"status": rfq_file.parse_status}
        
    except Exception as e:
        logger.error("Failed to parse RFQ file %s: %s", rfq_file_id, str(e))
        rfq_file.parse_status = "failed"
        rfq_file.parsed_text = {"error": str(e), "summary": "parsing failed"}
        rfq_file.save(update_fields=["parsed_text", "parse_status", "updated_at"])
        return {"status": "failed", "error": str(e)}


@shared_task
def generate_missing_info_checklist(rfq_id: int) -> dict[str, list[str]]:
    rfq = RFQ.objects.get(pk=rfq_id)
    checklist = [
        "Confirm structural steel grade",
        "Confirm surface finish requirements",
        "Confirm erection access windows",
    ]
    rfq.checklist = {"items": checklist}
    rfq.status = RFQ.Status.READY
    rfq.save(update_fields=["checklist", "status", "updated_at"])
    logger.info("RFQ %s checklist generated", rfq_id)
    return {"checklist": checklist}


@shared_task
def orchestrate_rfq_parsing(rfq_id: int) -> str:
    rfq = RFQ.objects.select_related("project").get(pk=rfq_id)
    rfq.status = RFQ.Status.PARSING
    rfq.save(update_fields=["status", "updated_at"])
    for rfq_file in rfq.files.all():
        parse_rfq_file.delay(rfq_file.pk)
    generate_missing_info_checklist.delay(rfq.pk)
    return "rfq-parse-dispatched"
