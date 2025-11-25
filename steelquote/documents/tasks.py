"""Document background tasks."""
from __future__ import annotations

import logging

from celery import shared_task

from steelquote.common.adapters import AdapterFactory
from .models import Document
from .views import _embed

logger = logging.getLogger(__name__)


@shared_task
def vectorize_document(document_id: int) -> str:
    document = Document.objects.get(pk=document_id)
    
    try:
        # Generate embedding using the existing _embed function
        document.embedding = _embed(document.content).tolist()
        
        # Use LLM adapter to enhance document metadata
        llm_adapter = AdapterFactory.get_llm_adapter()
        
        # Extract entities and enhance metadata
        entities = llm_adapter.extract_entities(
            document.content, 
            ["steel_grade", "dimensions", "quantities", "specifications"]
        )
        
        # Update document metadata with extracted information
        if "error" not in entities:
            document.metadata.update({
                "entities": entities,
                "enhanced_by": "llm_adapter"
            })
        
        document.save(update_fields=["embedding", "metadata", "updated_at"])
        logger.info("Document %s vectorized and enhanced", document_id)
        return "vectorized"
        
    except Exception as e:
        logger.error("Failed to vectorize document %s: %s", document_id, str(e))
        # Fallback to basic embedding without LLM enhancement
        document.embedding = _embed(document.content).tolist()
        document.save(update_fields=["embedding", "updated_at"])
        return "vectorized_without_enhancement"
