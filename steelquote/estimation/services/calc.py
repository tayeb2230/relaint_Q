"""Cost calculation engine for steel fabrication projects.

Pure, testable functions for computing project costs.
All pricing logic must come from this module - never from LLM!
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal


# Aliases for backward compatibility
EstimationInput = None  # Stub for existing code
EstimationResult = None  # Stub for existing code


def calculate_estimate(*args, **kwargs):
    """Stub for backward compatibility - use compute_breakdown instead."""
    raise NotImplementedError("Use compute_breakdown() instead")


@dataclass
class CalcInputs:
    """Input parameters for cost calculation."""

    tonnage_t: Decimal
    surface_area_m2: Decimal
    connections_count: int
    distance_km: Decimal
    building_type: Literal["warehouse", "mezzanine", "facade", "truss", "misc"]
    finish: Literal["blast_prime", "galvanized", "intumescent", "none"]
    steel_price_per_ton: Decimal = Decimal("3200.0")
    labor_shop_rate: Decimal = Decimal("45.0")
    labor_site_rate: Decimal = Decimal("65.0")
    crane_rate: Decimal = Decimal("350.0")
    truck_rate_per_km: Decimal = Decimal("8.5")


def compute_material_cost(tonnage: Decimal, steel_price: Decimal) -> Decimal:
    """Calculate raw steel material cost."""
    return tonnage * steel_price


def compute_fabrication_cost(
    tonnage: Decimal,
    building_type: str,
    labor_rate: Decimal,
) -> Decimal:
    """Calculate fabrication labor cost."""
    # Base hours per ton by building type
    hours_per_ton_map = {
        "warehouse": Decimal("35.0"),
        "mezzanine": Decimal("40.0"),
        "facade": Decimal("45.0"),
        "truss": Decimal("50.0"),
        "misc": Decimal("40.0"),
    }
    
    base_hours = hours_per_ton_map.get(building_type, Decimal("35.0"))
    total_hours = tonnage * base_hours
    
    return total_hours * labor_rate


def compute_connections_cost(
    connections_count: int,
    labor_rate: Decimal,
) -> Decimal:
    """Calculate cost for bolted/welded connections."""
    hours_per_connection = Decimal("0.5")
    total_hours = Decimal(connections_count) * hours_per_connection
    return total_hours * labor_rate


def compute_surface_treatment_cost(
    surface_area_m2: Decimal,
    finish: str,
) -> Decimal:
    """Calculate surface treatment cost based on finish type."""
    cost_per_m2_map = {
        "blast_prime": Decimal("45.0"),
        "galvanized": Decimal("120.0"),
        "intumescent": Decimal("180.0"),
        "none": Decimal("0.0"),
    }
    
    cost_per_m2 = cost_per_m2_map.get(finish, Decimal("0.0"))
    return surface_area_m2 * cost_per_m2


def compute_erection_cost(
    tonnage: Decimal,
    building_type: str,
    site_labor_rate: Decimal,
    crane_rate: Decimal,
) -> Decimal:
    """Calculate on-site erection cost."""
    # Site hours per ton varies by type
    site_hours_map = {
        "warehouse": Decimal("8.0"),
        "mezzanine": Decimal("10.0"),
        "facade": Decimal("12.0"),
        "truss": Decimal("15.0"),
        "misc": Decimal("10.0"),
    }
    
    site_hours_per_ton = site_hours_map.get(building_type, Decimal("8.0"))
    total_hours = tonnage * site_hours_per_ton
    
    # Crane time (assume 30% of erection time)
    crane_hours = total_hours * Decimal("0.3")
    
    labor_cost = total_hours * site_labor_rate
    crane_cost = crane_hours * crane_rate
    
    return labor_cost + crane_cost


def compute_logistics_cost(
    tonnage: Decimal,
    distance_km: Decimal,
    truck_rate: Decimal,
) -> Decimal:
    """Calculate transportation cost."""
    truck_capacity = Decimal("20.0")  # tons
    num_trips = (tonnage / truck_capacity).quantize(Decimal("1"))
    if num_trips < 1:
        num_trips = Decimal("1")
    
    # Round trip
    total_distance = distance_km * Decimal("2.0")
    
    return num_trips * total_distance * truck_rate


def compute_breakdown(inputs: CalcInputs) -> dict:
    """
    Compute complete cost breakdown for a steel fabrication project.
    
    Returns dict with line items and totals in AED.
    """
    items = []
    
    # 1. Material
    material_cost = compute_material_cost(inputs.tonnage_t, inputs.steel_price_per_ton)
    items.append({
        "category": "material",
        "description": f"Steel - {inputs.tonnage_t}t",
        "qty": float(inputs.tonnage_t),
        "unit": "ton",
        "unit_cost": float(inputs.steel_price_per_ton),
        "total": float(material_cost),
    })
    
    # 2. Fabrication + Connections
    fab_cost = compute_fabrication_cost(
        inputs.tonnage_t, inputs.building_type, inputs.labor_shop_rate
    )
    connections_cost = compute_connections_cost(
        inputs.connections_count, inputs.labor_shop_rate
    )
    fabrication_total = fab_cost + connections_cost
    
    items.append({
        "category": "fabrication",
        "description": f"Fabrication & Connections ({inputs.connections_count} connections)",
        "qty": float(inputs.tonnage_t),
        "unit": "ton",
        "unit_cost": float(fabrication_total / inputs.tonnage_t) if inputs.tonnage_t > 0 else 0.0,
        "total": float(fabrication_total),
    })
    
    # 3. Surface Treatment
    surface_cost = compute_surface_treatment_cost(inputs.surface_area_m2, inputs.finish)
    if surface_cost > 0:
        items.append({
            "category": "surface",
            "description": f"Surface Treatment - {inputs.finish.replace('_', ' ').title()}",
            "qty": float(inputs.surface_area_m2),
            "unit": "m²",
            "unit_cost": float(surface_cost / inputs.surface_area_m2) if inputs.surface_area_m2 > 0 else 0.0,
            "total": float(surface_cost),
        })
    
    # 4. Erection
    erection_cost = compute_erection_cost(
        inputs.tonnage_t, inputs.building_type, inputs.labor_site_rate, inputs.crane_rate
    )
    items.append({
        "category": "erection",
        "description": "Site Erection & Crane",
        "qty": float(inputs.tonnage_t),
        "unit": "ton",
        "unit_cost": float(erection_cost / inputs.tonnage_t) if inputs.tonnage_t > 0 else 0.0,
        "total": float(erection_cost),
    })
    
    # 5. Logistics
    logistics_cost = compute_logistics_cost(
        inputs.tonnage_t, inputs.distance_km, inputs.truck_rate_per_km
    )
    items.append({
        "category": "logistics",
        "description": f"Transportation ({inputs.distance_km}km)",
        "qty": float(inputs.distance_km),
        "unit": "km",
        "unit_cost": float(logistics_cost / inputs.distance_km) if inputs.distance_km > 0 else 0,
        "total": float(logistics_cost),
    })
    
    # Direct cost
    direct_cost = material_cost + fabrication_total + surface_cost + erection_cost + logistics_cost
    
    # Overhead (12%)
    overhead_pct = Decimal("12.0")
    overheads = direct_cost * (overhead_pct / Decimal("100.0"))
    
    items.append({
        "category": "overhead",
        "description": "Overhead (12%)",
        "qty": 1,
        "unit": "ls",
        "unit_cost": float(overheads),
        "total": float(overheads),
    })
    
    # Contingency (5%)
    contingency_pct = Decimal("5.0")
    contingency = (direct_cost + overheads) * (contingency_pct / Decimal("100.0"))
    
    items.append({
        "category": "contingency",
        "description": "Contingency (5%)",
        "qty": 1,
        "unit": "ls",
        "unit_cost": float(contingency),
        "total": float(contingency),
    })
    
    # Subtotal before margin
    subtotal = direct_cost + overheads + contingency
    
    # Margin (10%)
    margin_pct = Decimal("10.0")
    margin = subtotal * (margin_pct / Decimal("100.0"))
    
    items.append({
        "category": "margin",
        "description": "Margin (10%)",
        "qty": 1,
        "unit": "ls",
        "unit_cost": float(margin),
        "total": float(margin),
    })
    
    # Sell price
    sell_price = subtotal + margin
    
    # VAT 5%
    vat = sell_price * Decimal("0.05")
    
    # Grand total
    grand_total = sell_price + vat
    
    return {
        "items": items,
        "direct_cost": float(direct_cost),
        "contingency": float(contingency),
        "overheads": float(overheads),
        "margin": float(margin),
        "margin_pct": float(margin_pct),
        "sell_price": float(sell_price),
        "vat_5pct": float(vat),
        "grand_total": float(grand_total),
        "tonnage": float(inputs.tonnage_t),
    }
