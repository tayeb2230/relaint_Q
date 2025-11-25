"""Celery tasks for document parsing and automated estimation."""
from __future__ import annotations

import logging
from decimal import Decimal

from celery import shared_task
from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)


def _parse_rfq_files_internal(project_id: int) -> dict:
    """
    Internal function to parse RFQ files (called by both Celery task and direct call).
    
    Args:
        project_id: Project ID
        
    Returns:
        dict with status and extracted data
    """
    try:
        from steelquote.rfq.models import Project, RFQFile
        from .parsers import parse_file
        from .llm_extractor import extract_project_data
        
        project = Project.objects.get(pk=project_id)
        rfq = project.rfqs.first()
        
        if not rfq:
            return {"status": "no_rfq", "project_id": project_id}
        
        # Get all files - process pending first, but also allow re-parsing completed files
        rfq_files = rfq.files.filter(parse_status__in=['pending', 'failed'])
        
        # If no pending/failed files, use completed files (for re-parsing)
        if not rfq_files.exists():
            rfq_files = rfq.files.all()
            
        if not rfq_files.exists():
            # Even if no files, create an estimate with defaults
            logger.warning(f"No files found for project {project_id}, creating estimate with defaults")
            all_extracted_data = [{
                "project_type": "warehouse",
                "tonnage": 500,
                "steel_grade": "S275JR",
                "surface_treatment": "blast_prime",
                "connections_count": 3000,
                "distance_km": 100,
                "surface_area_m2": 4000,
                "site_location": "",
                "notes": ["No RFQ files found. Using default values for estimation."],
                "boq_items": []
            }]
            
            # Trigger estimation directly
            try:
                _generate_estimate_internal(project_id, all_extracted_data)
            except Exception as est_error:
                logger.error(f"Estimation failed: {est_error}")
                import traceback
                logger.error(traceback.format_exc())
            
            return {
                "status": "success",
                "project_id": project_id,
                "files_parsed": 0,
                "extracted_data": all_extracted_data,
                "message": "Created estimate with default values"
            }
        
        # Update project status
        project.status = 'processing'
        project.save()
        
        all_extracted_data = []
        
        for rfq_file in rfq_files:
            try:
                rfq_file.parse_status = 'parsing'
                rfq_file.save()
                
                # Extract text from file
                logger.info(f"Parsing file: {rfq_file.file.name}")
                text_content = parse_file(rfq_file.file.path, rfq_file.file_type)
                
                if not text_content:
                    logger.warning(f"No text extracted from {rfq_file.file.name}")
                    rfq_file.parse_status = 'failed'
                    rfq_file.save()
                    # Don't skip - we'll use fallback data later
                    continue
                
                # Use AI to extract structured data
                structured_data = extract_project_data(text_content)
                
                # Save to database
                rfq_file.parsed_text = structured_data
                rfq_file.parse_status = 'completed'
                rfq_file.parsed_at = timezone.now()
                rfq_file.save()
                
                all_extracted_data.append(structured_data)
                
                logger.info(f"Successfully parsed {rfq_file.file.name}")
                
            except Exception as e:
                logger.error(f"Failed to parse file {rfq_file.id}: {e}")
                rfq_file.parse_status = 'failed'
                rfq_file.save()
                continue
        
        # Even if no text extracted, create estimate with fallback data
        if not all_extracted_data:
            logger.warning("No data extracted, creating estimate with fallback data")
            # Use fallback extraction to create at least some data
            all_extracted_data = [{
                "project_type": "warehouse",
                "tonnage": 500,
                "steel_grade": "S275JR",
                "surface_treatment": "blast_prime",
                "connections_count": 3000,
                "distance_km": 100,
                "surface_area_m2": 4000,
                "site_location": "",
                "notes": ["No text extracted from uploaded files. Using default values."],
                "boq_items": []
            }]
        
        # Trigger estimation (sync if Celery not available)
        try:
            generate_estimate_from_parsed_data.delay(project_id, all_extracted_data)
        except Exception as celery_error:
            logger.warning(f"Celery not available, running estimation synchronously: {celery_error}")
            try:
                result = _generate_estimate_internal(project_id, all_extracted_data)
                logger.info(f"Estimation completed synchronously: {result}")
            except Exception as sync_error:
                logger.error(f"Synchronous estimation failed: {sync_error}")
                import traceback
                logger.error(traceback.format_exc())
        
        return {
            "status": "success",
            "project_id": project_id,
            "files_parsed": len(all_extracted_data),
            "extracted_data": all_extracted_data
        }
        
    except Exception as e:
        logger.error(f"Parse task failed for project {project_id}: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise


@shared_task(bind=True, max_retries=3)
def parse_rfq_files(self, project_id: int) -> dict:
    """
    Celery task wrapper for parsing RFQ files.
    
    Args:
        self: Celery task instance
        project_id: Project ID
        
    Returns:
        dict with status and extracted data
    """
    try:
        return _parse_rfq_files_internal(project_id)
    except Exception as e:
        logger.error(f"Parse task failed for project {project_id}: {e}")
        raise self.retry(exc=e, countdown=60)


def _generate_estimate_internal(project_id: int, parsed_data_list: list[dict]) -> dict:
    """
    Generate cost estimate from parsed RFQ data.
    
    Args:
        project_id: Project ID
        parsed_data_list: List of parsed data from all files
        
    Returns:
        dict with estimate details
    """
    try:
        from steelquote.rfq.models import Project
        from steelquote.estimation.models import Estimate, EstimateItem
        from steelquote.estimation.services.calc import CalcInputs, compute_breakdown
        
        project = Project.objects.select_related('client').get(pk=project_id)
        
        # Aggregate data from all files
        aggregated = _aggregate_parsed_data(parsed_data_list)
        
        logger.info(f"Aggregated data for project {project_id}: {aggregated['tonnage']}t, {aggregated['project_type']}")
        
        # Prepare calculation inputs
        calc_inputs = CalcInputs(
            tonnage_t=Decimal(str(aggregated['tonnage'])),
            surface_area_m2=Decimal(str(aggregated['surface_area_m2'])),
            connections_count=aggregated['connections_count'],
            distance_km=Decimal(str(aggregated['distance_km'])),
            building_type=aggregated['project_type'],
            finish=aggregated['surface_treatment'],
        )
        
        # Calculate costs
        breakdown = compute_breakdown(calc_inputs)
        
        logger.info(f"Breakdown calculated: grand_total={breakdown.get('grand_total')}, items={len(breakdown.get('items', []))}")
        
        # Create estimate
        with transaction.atomic():
            estimate, created = Estimate.objects.update_or_create(
                project=project,
                defaults={
                    'status': 'draft',
                    'version': 1,
                    'tonnage': Decimal(str(breakdown.get('tonnage', aggregated['tonnage']))),
                    'direct_cost': Decimal(str(breakdown['direct_cost'])),
                    'contingency': Decimal(str(breakdown['contingency'])),
                    'overheads': Decimal(str(breakdown['overheads'])),
                    'margin_pct': Decimal(str(breakdown['margin_pct'])),
                    'sell_price': Decimal(str(breakdown['sell_price'])),
                    'vat_5pct': Decimal(str(breakdown['vat_5pct'])),
                    'grand_total': Decimal(str(breakdown['grand_total'])),
                }
            )
            
            # Delete old items if updating
            if not created:
                estimate.items.all().delete()
            
            # Create estimate items
            for item_data in breakdown['items']:
                # Map category names to model choices (breakdown uses lowercase)
                category_map = {
                    'material': 'material',
                    'fabrication': 'fabrication',
                    'connections': 'connections',
                    'surface': 'surface_treatment',
                    'surface_treatment': 'surface_treatment',
                    'erection': 'erection',
                    'logistics': 'logistics',
                    'overhead': 'overhead',
                    'contingency': 'contingency',
                    'margin': 'margin',
                }
                category_name = item_data.get('category', 'material').lower()
                category = category_map.get(category_name, 'material')
                
                try:
                    EstimateItem.objects.create(
                        estimate=estimate,
                        category=category,
                        description=item_data.get('description', category_name),
                        quantity=Decimal(str(item_data.get('qty', 0))),
                        unit=item_data.get('unit', 'lot'),
                        unit_cost=Decimal(str(item_data.get('unit_cost', 0))),
                        total_cost=Decimal(str(item_data.get('total', 0))),
                    )
                except Exception as item_error:
                    logger.error(f"Failed to create estimate item: {item_error}, data: {item_data}")
                    continue
            
            # Update project status
            project.status = 'estimated'
            project.save()
        
        logger.info(f"Created estimate {estimate.id} for project {project_id}: {breakdown['grand_total']:,.2f} AED")
        
        return {
            "status": "success",
            "project_id": project_id,
            "estimate_id": estimate.id,
            "grand_total": breakdown['grand_total'],
        }
        
    except Exception as e:
        logger.error(f"Estimation failed for project {project_id}: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise


@shared_task(bind=True, max_retries=2)
def generate_estimate_from_parsed_data(self, project_id: int, parsed_data_list: list[dict]) -> dict:
    """
    Celery task wrapper for generating estimates.
    
    Args:
        self: Celery task instance
        project_id: Project ID
        parsed_data_list: List of parsed data from all files
        
    Returns:
        dict with estimate details
    """
    try:
        return _generate_estimate_internal(project_id, parsed_data_list)
    except Exception as e:
        logger.error(f"Estimation failed for project {project_id}: {e}")
        raise self.retry(exc=e, countdown=120)


def _aggregate_parsed_data(parsed_data_list: list[dict]) -> dict:
    """Aggregate data from multiple parsed files."""
    aggregated = {
        'project_type': 'warehouse',
        'tonnage': 0,
        'surface_area_m2': 0,
        'connections_count': 0,
        'distance_km': 100,
        'surface_treatment': 'blast_prime',
        'steel_grade': 'S275JR',
        'site_location': '',
        'boq_items': [],
        'notes': [],
    }
    
    has_real_data = False
    
    for data in parsed_data_list:
        # Check if this data has real extracted values (not None)
        data_has_values = False
        
        # Sum tonnage (only if not None)
        if data.get('tonnage') is not None:
            aggregated['tonnage'] += data.get('tonnage', 0)
            data_has_values = True
        
        # Sum surface area (only if not None)
        if data.get('surface_area_m2') is not None:
            aggregated['surface_area_m2'] += data.get('surface_area_m2', 0)
            data_has_values = True
        
        # Sum connections (only if not None)
        if data.get('connections_count') is not None:
            aggregated['connections_count'] += data.get('connections_count', 0)
            data_has_values = True
        
        # Use first project type found (only if not None)
        if data.get('project_type') and aggregated['project_type'] == 'warehouse':
            aggregated['project_type'] = data['project_type']
            data_has_values = True
        
        # Use first surface treatment found (only if not None)
        if data.get('surface_treatment') and aggregated['surface_treatment'] == 'blast_prime':
            aggregated['surface_treatment'] = data['surface_treatment']
            data_has_values = True
        
        # Use first distance found (only if not None)
        if data.get('distance_km') is not None and aggregated['distance_km'] == 100:
            aggregated['distance_km'] = data['distance_km']
            data_has_values = True
        
        # Use first steel grade found
        if data.get('steel_grade') and not aggregated.get('steel_grade'):
            aggregated['steel_grade'] = data['steel_grade']
            data_has_values = True
        
        # Use first site location found
        if data.get('site_location') and not aggregated.get('site_location'):
            aggregated['site_location'] = data['site_location']
            data_has_values = True
        
        # Collect BOQ items
        if data.get('boq_items'):
            aggregated['boq_items'].extend(data['boq_items'])
            data_has_values = True
        
        # Collect notes
        if data.get('notes'):
            aggregated['notes'].extend(data['notes'])
            data_has_values = True
        
        if data_has_values:
            has_real_data = True
    
    # Only provide defaults if NO real data was extracted from any file
    if not has_real_data:
        logger.warning("No data extracted from files, using defaults")
        aggregated['tonnage'] = 500
        aggregated['surface_area_m2'] = 4000
        aggregated['connections_count'] = 3000
        aggregated['notes'].append("No data extracted from uploaded files. Using default values.")
    else:
        # If we have real data but some fields are 0, that's OK - don't replace with defaults
        logger.info(f"Aggregated extracted data: {aggregated['tonnage']}t, {aggregated['connections_count']} connections")
    
    return aggregated


