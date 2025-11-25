from __future__ import annotations

from decimal import Decimal

import pytest

from steelquote.estimation.services.calc import EstimationInput, ItemInput, RateCard, calculate_estimate


@pytest.fixture()
def base_rules() -> dict[str, dict | float]:
    return {
        "material.waste_pct": 0.03,
        "fabrication.base_hours_per_ton": {"warehouse": 12, "default": 12},
        "surface.finish_rates": {"blast_prime": 18.5, "galvanized": 35, "default": 20},
        "connections.shop_hours_per_connection": 0.3,
        "connections.bolt_cost": 12.5,
        "erection.crew_hours_per_ton": 3.5,
        "erection.crane_hours_per_ton": 1.1,
        "erection.site_factor": 1.15,
        "logistics.tonnes_per_trip": 30,
        "logistics.loading_cost": 250,
    }


@pytest.fixture()
def rate_card() -> RateCard:
    return RateCard(
        labor_shop_rate=Decimal("45"),
        labor_site_rate=Decimal("55"),
        crane_rate_per_hour=Decimal("350"),
        truck_rate_per_km=Decimal("6.5"),
    )


@pytest.fixture()
def base_items() -> list[ItemInput]:
    return [
        ItemInput(
            code="B001",
            description="Primary frames",
            weight_kg=Decimal("300000"),
            surface_area_m2=Decimal("15000"),
            grade="S275",
            finish="blast_prime",
            connection_count=800,
            quantity=Decimal("50"),
            unit="ton",
        ),
        ItemInput(
            code="B002",
            description="Secondary steel",
            weight_kg=Decimal("200000"),
            surface_area_m2=Decimal("12000"),
            grade="S275",
            finish="galvanized",
            connection_count=600,
            quantity=Decimal("30"),
            unit="ton",
        ),
    ]


def test_calc_engine_scenario(base_rules, rate_card, base_items):
    input_data = EstimationInput(
        project_sector="warehouse",
        tonnage=Decimal("500"),
        distance_km=Decimal("120"),
        rules=base_rules,
        rates=rate_card,
        unit_costs={"S275": Decimal("3.8"), "default": Decimal("4.0")},
        margin_pct=Decimal("12"),
        overhead_pct=Decimal("7"),
        contingency_pct=Decimal("5"),
        complexity_factor=Decimal("1.0"),
        site_factor=Decimal("1.15"),
        items=base_items,
    )
    result = calculate_estimate(input_data)

    assert result.grand_total == pytest.approx(Decimal("4360289.54"), rel=0.01)
    assert result.vat == pytest.approx(Decimal("207632.84"), rel=0.01)
    assert result.subtotal == pytest.approx(Decimal("3310472.50"), rel=0.01)


def test_galvanized_rate_applies(base_rules, rate_card):
    items = [
        ItemInput(
            code="G001",
            description="Galv test",
            weight_kg=Decimal("10000"),
            surface_area_m2=Decimal("500"),
            grade="S275",
            finish="galvanized",
            connection_count=10,
            quantity=Decimal("1"),
            unit="ton",
        )
    ]
    input_galv = EstimationInput(
        project_sector="warehouse",
        tonnage=Decimal("10"),
        distance_km=Decimal("10"),
        rules=base_rules,
        rates=rate_card,
        unit_costs={"S275": Decimal("3.8")},
        margin_pct=Decimal("10"),
        overhead_pct=Decimal("5"),
        contingency_pct=Decimal("5"),
        complexity_factor=Decimal("1"),
        site_factor=Decimal("1"),
        items=items,
    )
    result = calculate_estimate(input_galv)

    surface_line = next(line for line in result.items if line.category == "surface_treatment")
    assert surface_line.unit_cost == Decimal("35.00")
    # Ensure blast prime default would be lower than galvanization cost
    base_rules["surface.finish_rates"]["blast_prime"] = 15
    items[0].finish = "blast_prime"
    result_paint = calculate_estimate(input_galv)
    paint_surface = next(line for line in result_paint.items if line.category == "surface_treatment")
    assert paint_surface.total < surface_line.total
