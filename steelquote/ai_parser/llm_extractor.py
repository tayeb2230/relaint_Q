"""LLM-powered data extraction from RFQ documents."""
from __future__ import annotations

import json
import logging
from typing import Any

from django.conf import settings

logger = logging.getLogger(__name__)


def extract_project_data(text_content: str) -> dict[str, Any]:
    """
    Extract structured project data from document text using OpenAI.
    
    Args:
        text_content: Raw text extracted from PDF/Excel
        
    Returns:
        Structured dict with project specifications
    """
    try:
        from openai import OpenAI
        
        api_key = settings.OPENAI_API_KEY
        
        if not api_key:
            logger.warning("OpenAI API key not configured, using fallback parser")
            return _fallback_extraction(text_content)
        
        client = OpenAI(api_key=api_key)
        
        system_prompt = """You are a steel fabrication expert analyzing RFQ documents and technical drawings.

Extract structured data from the document and return ONLY valid JSON with these exact fields:

{
  "project_type": "warehouse|mezzanine|facade|truss|misc",
  "tonnage": <number>,
  "steel_grade": "S275JR|S355|S460|other",
  "surface_treatment": "blast_prime|galvanized|intumescent|none",
  "connections_count": <number>,
  "distance_km": <number>,
  "surface_area_m2": <number>,
  "site_location": "text",
  "notes": ["note1", "note2"],
  "boq_items": [
    {"code": "B01", "description": "IPE beams", "quantity": 120, "unit": "t"}
  ]
}

CRITICAL RULES:
1. Extract ACTUAL values from the document - do NOT use defaults unless absolutely necessary
2. Look carefully for tonnage/weight in tons, tonnes, or MT
3. Count connections from drawings or BOQ tables if available
4. Extract surface treatment from specifications (galvanized, HDG, blast prime, intumescent)
5. Extract steel grade from material specifications (S275, S355, S460, etc.)
6. Calculate distance_km from site location or logistics information
7. Extract BOQ items from tables with codes, descriptions, quantities, and units
8. If a value truly cannot be found, use null for numbers or empty string for text - do NOT guess
9. Return ONLY the JSON object, no explanations
"""

        user_prompt = f"""Extract project data from this RFQ document or technical drawing:

{text_content[:12000]}

IMPORTANT: 
- Extract ONLY actual values found in the document
- Look for tonnage in: "tons", "tonnes", "MT", "t", "total weight", "steel weight"
- Count connections from BOQ items or drawing annotations
- Extract steel grade from material specs or notes
- Extract surface treatment from finish specifications
- If values are NOT in the document, use null for numbers instead of guessing
- Extract BOQ items from any tables with item codes, descriptions, and quantities
- Return ONLY the JSON object with extracted values"""

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1,
            max_tokens=2000,
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        data = json.loads(content)
        
        # Validate and sanitize
        data = _validate_extracted_data(data)
        
        logger.info(f"Successfully extracted project data: {data.get('project_type', 'unknown')}, {data.get('tonnage', 0)}t")
        
        return data
        
    except Exception as e:
        logger.error(f"OpenAI extraction failed: {e}")
        return _fallback_extraction(text_content)


def _validate_extracted_data(data: dict) -> dict:
    """Validate and ensure proper types for extracted data. Only use defaults if value is null/None."""
    # Only convert to float/int if value exists and is not null
    tonnage = data.get("tonnage")
    if tonnage is None:
        tonnage = None  # Keep as None - will be handled by aggregation
    else:
        try:
            tonnage = float(tonnage)
        except (ValueError, TypeError):
            tonnage = None
    
    connections_count = data.get("connections_count")
    if connections_count is None:
        connections_count = None
    else:
        try:
            connections_count = int(connections_count)
        except (ValueError, TypeError):
            connections_count = None
    
    distance_km = data.get("distance_km")
    if distance_km is None:
        distance_km = None
    else:
        try:
            distance_km = float(distance_km)
        except (ValueError, TypeError):
            distance_km = None
    
    surface_area_m2 = data.get("surface_area_m2")
    if surface_area_m2 is None:
        surface_area_m2 = None
    else:
        try:
            surface_area_m2 = float(surface_area_m2)
        except (ValueError, TypeError):
            surface_area_m2 = None
    
    validated = {
        "project_type": data.get("project_type"),
        "tonnage": tonnage,
        "steel_grade": data.get("steel_grade"),
        "surface_treatment": data.get("surface_treatment"),
        "connections_count": connections_count,
        "distance_km": distance_km,
        "surface_area_m2": surface_area_m2,
        "site_location": data.get("site_location", ""),
        "notes": data.get("notes", []),
        "boq_items": data.get("boq_items", []),
    }
    
    # Validate project_type format (only if provided)
    valid_types = ["warehouse", "mezzanine", "facade", "truss", "misc"]
    if validated["project_type"] and validated["project_type"] not in valid_types:
        validated["project_type"] = None  # Invalid value, set to None
    
    # Validate surface_treatment format (only if provided)
    valid_finishes = ["blast_prime", "galvanized", "intumescent", "none"]
    if validated["surface_treatment"] and validated["surface_treatment"] not in valid_finishes:
        validated["surface_treatment"] = None  # Invalid value, set to None
    
    return validated


def _fallback_extraction(text: str) -> dict:
    """Basic keyword-based extraction when AI is unavailable."""
    import re
    
    data = {
        "project_type": "warehouse",
        "tonnage": 500,
        "steel_grade": "S275JR",
        "surface_treatment": "blast_prime",
        "connections_count": 3000,
        "distance_km": 100,
        "surface_area_m2": 4000,
        "site_location": "",
        "notes": ["Extracted using fallback parser - accuracy may be limited"],
        "boq_items": [],
    }
    
    # Try to extract tonnage
    tonnage_patterns = [
        r'(\d+(?:\.\d+)?)\s*(?:tons?|tonnes?|MT|t\b)',
        r'total\s*(?:weight|tonnage)[:\s]+(\d+(?:\.\d+)?)',
    ]
    for pattern in tonnage_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            data['tonnage'] = float(match.group(1))
            break
    
    # Try to extract steel grade
    if 'S355' in text.upper() or '355' in text:
        data['steel_grade'] = 'S355'
    elif 'S460' in text.upper() or '460' in text:
        data['steel_grade'] = 'S460'
    
    # Try to extract surface treatment
    text_lower = text.lower()
    if 'galvaniz' in text_lower or 'hdg' in text_lower:
        data['surface_treatment'] = 'galvanized'
    elif 'intumescent' in text_lower or 'fire protect' in text_lower:
        data['surface_treatment'] = 'intumescent'
    elif 'no paint' in text_lower or 'unpainted' in text_lower:
        data['surface_treatment'] = 'none'
    
    # Try to extract building type
    if 'mezzanine' in text_lower:
        data['project_type'] = 'mezzanine'
    elif 'facade' in text_lower or 'cladding' in text_lower:
        data['project_type'] = 'facade'
    elif 'truss' in text_lower or 'roof' in text_lower:
        data['project_type'] = 'truss'
    
    logger.warning("Used fallback extraction - results may be inaccurate")
    
    return data


