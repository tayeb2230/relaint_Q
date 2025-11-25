"""LLM and parsing service adapters."""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from django.conf import settings

logger = logging.getLogger(__name__)


class LLMAdapter(ABC):
    """Abstract base class for LLM service adapters."""
    
    @abstractmethod
    def parse_document(self, file_path: str, file_type: str) -> Dict[str, Any]:
        """Parse a document and extract structured data."""
        pass
    
    @abstractmethod
    def generate_text(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Generate text using the LLM."""
        pass
    
    @abstractmethod
    def extract_entities(self, text: str, entity_types: List[str]) -> Dict[str, List[str]]:
        """Extract named entities from text."""
        pass


class OpenAIAdapter(LLMAdapter):
    """OpenAI GPT adapter for document parsing and text generation."""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or getattr(settings, 'OPENAI_API_KEY', '')
        if not self.api_key:
            logger.warning("OpenAI API key not configured")
        else:
            try:
                from openai import OpenAI
                self.client = OpenAI(api_key=self.api_key)
            except ImportError:
                logger.error("openai package not installed")
                self.client = None
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI client: {e}")
                self.client = None
    
    def parse_document(self, file_path: str, file_type: str) -> Dict[str, Any]:
        """Parse document using OpenAI's document analysis capabilities."""
        if not self.api_key or not self.client:
            return {"error": "OpenAI API key not configured", "summary": "stubbed parse"}
        
        try:
            logger.info(f"Parsing {file_type} document with OpenAI: {file_path}")
            # For now, return metadata indicating OpenAI is available
            # Actual parsing is done in ai_parser/llm_extractor.py
            return {
                "summary": f"OpenAI ready for {file_type} document parsing",
                "entities": [],
                "metadata": {"file_type": file_type, "parsed_by": "openai", "api_available": True}
            }
        except Exception as e:
            logger.error(f"OpenAI parsing failed: {e}")
            return {"error": str(e), "summary": "parsing failed"}
    
    def generate_text(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Generate text using OpenAI GPT."""
        if not self.api_key or not self.client:
            return "OpenAI API key not configured"
        
        try:
            logger.info(f"Generating text with prompt: {prompt[:100]}...")
            
            messages = [{"role": "user", "content": prompt}]
            
            if context:
                system_context = f"Context: {str(context)}"
                messages.insert(0, {"role": "system", "content": system_context})
            
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0.7,
                max_tokens=2000
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"OpenAI text generation failed: {e}")
            return f"Generation failed: {e}"
    
    def extract_entities(self, text: str, entity_types: List[str]) -> Dict[str, List[str]]:
        """Extract entities using OpenAI."""
        if not self.api_key or not self.client:
            return {"error": "OpenAI API key not configured"}
        
        try:
            logger.info(f"Extracting entities from text: {text[:100]}...")
            
            entity_list = ", ".join(entity_types)
            prompt = f"""Extract the following entity types from this text: {entity_list}

Text:
{text[:4000]}

Return a JSON object with each entity type as a key and a list of extracted values as the value.
Example: {{"{entity_types[0] if entity_types else 'entity'}": ["value1", "value2"]}}"""
            
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are an expert at extracting structured information. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=2000,
                response_format={"type": "json_object"}
            )
            
            import json
            result = json.loads(response.choices[0].message.content)
            return result
            
        except Exception as e:
            logger.error(f"OpenAI entity extraction failed: {e}")
            return {"error": str(e)}


class AnthropicAdapter(LLMAdapter):
    """Anthropic Claude adapter for document parsing and text generation."""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or getattr(settings, 'ANTHROPIC_API_KEY', '')
        if not self.api_key:
            logger.warning("Anthropic API key not configured")
    
    def parse_document(self, file_path: str, file_type: str) -> Dict[str, Any]:
        """Parse document using Anthropic Claude."""
        if not self.api_key:
            return {"error": "Anthropic API key not configured", "summary": "stubbed parse"}
        
        try:
            # TODO: Implement actual Anthropic document parsing
            logger.info(f"Parsing {file_type} document with Claude: {file_path}")
            return {
                "summary": f"Claude parsed {file_type} document",
                "entities": [],
                "metadata": {"file_type": file_type, "parsed_by": "anthropic"}
            }
        except Exception as e:
            logger.error(f"Anthropic parsing failed: {e}")
            return {"error": str(e), "summary": "parsing failed"}
    
    def generate_text(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Generate text using Anthropic Claude."""
        if not self.api_key:
            return "Anthropic API key not configured"
        
        try:
            # TODO: Implement actual Anthropic text generation
            logger.info(f"Generating text with Claude: {prompt[:100]}...")
            return f"Claude generated text for: {prompt[:50]}..."
        except Exception as e:
            logger.error(f"Anthropic text generation failed: {e}")
            return f"Generation failed: {e}"
    
    def extract_entities(self, text: str, entity_types: List[str]) -> Dict[str, List[str]]:
        """Extract entities using Anthropic Claude."""
        if not self.api_key:
            return {"error": "Anthropic API key not configured"}
        
        try:
            # TODO: Implement actual entity extraction
            logger.info(f"Extracting entities with Claude from text: {text[:100]}...")
            return {entity_type: [] for entity_type in entity_types}
        except Exception as e:
            logger.error(f"Anthropic entity extraction failed: {e}")
            return {"error": str(e)}


class DocumentParserAdapter(ABC):
    """Abstract base class for document parsing adapters."""
    
    @abstractmethod
    def parse_pdf(self, file_path: str) -> Dict[str, Any]:
        """Parse PDF documents."""
        pass
    
    @abstractmethod
    def parse_cad(self, file_path: str) -> Dict[str, Any]:
        """Parse CAD documents (DWG, IFC)."""
        pass
    
    @abstractmethod
    def parse_spreadsheet(self, file_path: str) -> Dict[str, Any]:
        """Parse spreadsheet documents."""
        pass


class PyMuPDFAdapter(DocumentParserAdapter):
    """PyMuPDF adapter for PDF parsing."""
    
    def parse_pdf(self, file_path: str) -> Dict[str, Any]:
        """Parse PDF using PyMuPDF."""
        try:
            # TODO: Implement actual PyMuPDF parsing
            logger.info(f"Parsing PDF with PyMuPDF: {file_path}")
            return {
                "text": "Extracted PDF text content",
                "pages": 1,
                "metadata": {"parser": "pymupdf"}
            }
        except Exception as e:
            logger.error(f"PyMuPDF parsing failed: {e}")
            return {"error": str(e)}
    
    def parse_cad(self, file_path: str) -> Dict[str, Any]:
        """CAD parsing not supported by PyMuPDF."""
        return {"error": "CAD parsing not supported by PyMuPDF"}
    
    def parse_spreadsheet(self, file_path: str) -> Dict[str, Any]:
        """Spreadsheet parsing not supported by PyMuPDF."""
        return {"error": "Spreadsheet parsing not supported by PyMuPDF"}


class CADParserAdapter(DocumentParserAdapter):
    """CAD parsing adapter for DWG and IFC files."""
    
    def parse_pdf(self, file_path: str) -> Dict[str, Any]:
        """PDF parsing not supported by CAD parser."""
        return {"error": "PDF parsing not supported by CAD parser"}
    
    def parse_cad(self, file_path: str) -> Dict[str, Any]:
        """Parse CAD files."""
        try:
            # TODO: Implement actual CAD parsing
            logger.info(f"Parsing CAD file: {file_path}")
            return {
                "entities": [],
                "metadata": {"parser": "cad_parser"},
                "summary": "CAD file parsed"
            }
        except Exception as e:
            logger.error(f"CAD parsing failed: {e}")
            return {"error": str(e)}
    
    def parse_spreadsheet(self, file_path: str) -> Dict[str, Any]:
        """Spreadsheet parsing not supported by CAD parser."""
        return {"error": "Spreadsheet parsing not supported by CAD parser"}


class AdapterFactory:
    """Factory for creating LLM and parsing adapters."""
    
    @staticmethod
    def get_llm_adapter(provider: str = "openai") -> LLMAdapter:
        """Get LLM adapter based on provider."""
        if provider.lower() == "openai":
            return OpenAIAdapter()
        elif provider.lower() == "anthropic":
            return AnthropicAdapter()
        else:
            logger.warning(f"Unknown LLM provider: {provider}, falling back to OpenAI")
            return OpenAIAdapter()
    
    @staticmethod
    def get_document_parser(file_type: str) -> DocumentParserAdapter:
        """Get document parser based on file type."""
        if file_type.lower() == "pdf":
            return PyMuPDFAdapter()
        elif file_type.lower() in ["dwg", "ifc"]:
            return CADParserAdapter()
        else:
            logger.warning(f"Unknown file type: {file_type}, falling back to PyMuPDF")
            return PyMuPDFAdapter()
