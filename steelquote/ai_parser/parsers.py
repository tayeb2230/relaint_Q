"""Document parsers for extracting text from various file types."""
from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def extract_text_from_pdf(file_path: str | Path) -> str:
    """
    Extract text content from PDF file.
    
    Uses pdfminer.six for text extraction. Falls back to OCR using OpenAI Vision API
    for scanned PDFs or images.
    """
    try:
        from pdfminer.high_level import extract_text
        
        text = extract_text(str(file_path))
        
        if not text or len(text.strip()) < 50:
            logger.warning(f"PDF {file_path} appears to be empty or scanned, trying OCR")
            # Try OCR with OpenAI Vision API
            return extract_text_with_ocr(file_path)
        
        logger.info(f"Extracted {len(text)} characters from PDF")
        return text
        
    except ImportError:
        logger.error("pdfminer.six not installed - run: pip install pdfminer.six")
        return extract_text_with_ocr(file_path)
    except Exception as e:
        logger.error(f"Failed to extract text from PDF: {e}, trying OCR")
        return extract_text_with_ocr(file_path)


def extract_text_with_ocr(file_path: str | Path, is_image: bool = False) -> str:
    """
    Extract text from scanned PDFs or images using OpenAI Vision API (OCR).
    
    Args:
        file_path: Path to PDF or image file
        is_image: Whether the file is an image (True) or PDF (False)
        
    Returns:
        Extracted text content
    """
    try:
        from django.conf import settings
        from openai import OpenAI
        import base64
        from pathlib import Path
        
        api_key = settings.OPENAI_API_KEY
        if not api_key:
            logger.warning("OpenAI API key not configured, OCR unavailable")
            return ""
        
        client = OpenAI(api_key=api_key)
        file_path = Path(file_path)
        
        # Convert PDF pages to images if needed, or use image directly
        if is_image or file_path.suffix.lower() in ['.png', '.jpg', '.jpeg', '.gif', '.webp']:
            # Read image file
            with open(file_path, 'rb') as image_file:
                image_data = base64.b64encode(image_file.read()).decode('utf-8')
            
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": """You are analyzing a structural steel fabrication drawing or document. Extract ALL visible information including:

1. Text labels, annotations, and notes
2. Dimensions (lengths, widths, heights in mm or m)
3. Material specifications (steel grades like S275, S355, S460)
4. Quantities (beam counts, plate quantities, tonnage in tons/tonnes)
5. Bill of Quantities (BOQ) tables with item codes, descriptions, quantities, units
6. Project information (project name, code, client, location)
7. Surface treatment requirements (galvanized, blast prime, intumescent paint)
8. Connection details and specifications
9. Any tables with measurements, quantities, or material lists

Return ALL text content exactly as it appears, preserving tables and structure. Focus especially on:
- Tonnage or total weight (look for "tons", "tonnes", "MT", "t")
- Steel member quantities and sizes
- Surface treatment specifications
- Distance or logistics information
- Any numerical data that could be used for cost estimation"""
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/{file_path.suffix[1:]};base64,{image_data}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=4000
            )
            
            text = response.choices[0].message.content
            logger.info(f"OCR extracted {len(text)} characters from image")
            return text
        else:
            # For PDFs, convert pages to images and use OCR
            try:
                from pdf2image import convert_from_path
                import tempfile
                import os
                
                # Convert PDF pages to images
                logger.info(f"Converting PDF pages to images for OCR: {file_path}")
                images = convert_from_path(str(file_path), dpi=200, first_page=1, last_page=5)  # Process first 5 pages
                
                all_text = []
                for i, image in enumerate(images):
                    # Save image to temporary file
                    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp_file:
                        image.save(tmp_file.name, 'PNG')
                        tmp_path = tmp_file.name
                    
                    try:
                        # Read image and convert to base64
                        with open(tmp_path, 'rb') as img_file:
                            image_data = base64.b64encode(img_file.read()).decode('utf-8')
                        
                        # Use OpenAI Vision API for OCR with specialized prompt for technical drawings
                        ocr_prompt = """You are analyzing a structural steel fabrication drawing. Extract ALL visible information including:

1. Text labels and annotations
2. Dimensions (lengths, widths, heights)
3. Material specifications (steel grades like S275, S355, S460)
4. Quantities (beam counts, plate quantities, tonnage)
5. Drawing notes and specifications
6. Bill of Quantities (BOQ) if present
7. Project information (project name, code, location)
8. Any tables with measurements or quantities

Return ALL text content exactly as it appears, preserving tables and structure. Focus on extracting:
- Tonnage or weight information
- Steel member quantities and dimensions
- Surface treatment specifications
- Connection details
- Any numerical data that could be used for cost estimation"""
                        
                        response = client.chat.completions.create(
                            model="gpt-4o",
                            messages=[
                                {
                                    "role": "user",
                                    "content": [
                                        {
                                            "type": "text",
                                            "text": ocr_prompt
                                        },
                                        {
                                            "type": "image_url",
                                            "image_url": {
                                                "url": f"data:image/png;base64,{image_data}"
                                            }
                                        }
                                    ]
                                }
                            ],
                            max_tokens=4000
                        )
                        
                        page_text = response.choices[0].message.content
                        all_text.append(f"\n=== Page {i+1} ===\n{page_text}")
                        logger.info(f"OCR extracted {len(page_text)} characters from PDF page {i+1}")
                        
                    finally:
                        # Clean up temporary file
                        if os.path.exists(tmp_path):
                            os.unlink(tmp_path)
                
                combined_text = "\n".join(all_text)
                logger.info(f"OCR extracted total {len(combined_text)} characters from {len(images)} PDF pages")
                return combined_text
                
            except ImportError:
                logger.warning("pdf2image not installed. Install with: pip install pdf2image. Also requires poppler-utils system package.")
                return ""
            except Exception as pdf_error:
                logger.error(f"PDF OCR failed: {pdf_error}")
                return ""
            
    except Exception as e:
        logger.error(f"OCR extraction failed: {e}")
        return ""


def extract_text_from_excel(file_path: str | Path) -> str:
    """
    Extract text content from Excel file.
    
    Uses openpyxl to read cells and convert to text.
    """
    try:
        import openpyxl
        
        workbook = openpyxl.load_workbook(str(file_path), read_only=True)
        text_parts = []
        
        for sheet in workbook.worksheets:
            text_parts.append(f"\n=== Sheet: {sheet.title} ===\n")
            
            for row in sheet.iter_rows(values_only=True):
                row_text = " | ".join(str(cell) if cell is not None else "" for cell in row)
                if row_text.strip():
                    text_parts.append(row_text)
        
        workbook.close()
        
        text = "\n".join(text_parts)
        logger.info(f"Extracted {len(text)} characters from Excel")
        
        return text
        
    except ImportError:
        logger.error("openpyxl not installed - run: pip install openpyxl")
        return ""
    except Exception as e:
        logger.error(f"Failed to extract text from Excel: {e}")
        return ""


def parse_file(file_path: str | Path, file_type: str) -> str:
    """
    Parse file and extract text content based on file type.
    
    Args:
        file_path: Path to the file
        file_type: Type of file (pdf, xlsx, dwg, etc.)
        
    Returns:
        Extracted text content
    """
    file_path = Path(file_path)
    
    if not file_path.exists():
        logger.error(f"File not found: {file_path}")
        return ""
    
    logger.info(f"Parsing {file_type} file: {file_path.name}")
    
    if file_type == "pdf":
        return extract_text_from_pdf(file_path)
    
    elif file_type in ["xlsx", "excel"]:
        return extract_text_from_excel(file_path)
    
    elif file_type == "dwg":
        # DWG parsing would require specialized libraries
        # For now, return placeholder
        logger.warning("DWG parsing not yet implemented")
        return f"DWG file: {file_path.name}\n[DWG parsing requires specialized tools]"
    
    elif file_type == "ifc":
        # IFC parsing would require ifcopenshell
        logger.warning("IFC parsing not yet implemented")
        return f"IFC file: {file_path.name}\n[IFC parsing requires ifcopenshell]"
    
    else:
        logger.warning(f"Unknown file type: {file_type}")
        return ""


