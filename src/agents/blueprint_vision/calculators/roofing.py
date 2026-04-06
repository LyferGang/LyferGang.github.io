#!/usr/bin/env python3
"""
Roofing Trade Calculator

Industry-standard material quantification for roofing systems.
Includes pitch calculations, waste factors, and bundle counts.
"""

from typing import Dict, List, Any, Optional
import math
from .base import BaseTradeCalculator, CalculationResult, MaterialItem, LaborTask


class RoofingCalculator(BaseTradeCalculator):
    """
    Calculator for roofing material takeoffs.

    Supports:
    - Shingle roofing (asphalt, architectural)
    - Metal roofing
    - Tile roofing
    - Flat roofing (TPO, EPDM)
    """

    TRADE_NAME = "roofing"

    # Waste factors by roofing type
    WASTE_FACTORS = {
        "shingle": 1.10,      # 10% waste
        "architectural": 1.12,  # 12% waste (more cuts)
        "metal": 1.05,        # 5% waste
        "tile": 1.15,         # 15% waste
        "flat": 1.10,         # 10% waste
    }

    # Pitch factors (converts footprint to surface area)
    PITCH_FACTORS = {
        "flat": 1.0,          # 0/12
        "low": 1.03,          # 3/12
        "medium": 1.12,       # 6/12
        "steep": 1.25,        # 9/12
        "very_steep": 1.41,   # 12/12
    }

    # Material pricing (per square = 100 sq ft)
    MATERIAL_PRICING = {
        "3-tab_shingles": 85.00,
        "architectural_shingles": 120.00,
        "metal": 350.00,
        "tile": 450.00,
        "tpo": 180.00,
    }

    def calculate(
        self,
        sqft: float,  # Footprint, not surface area
        fixtures: List[Dict[str, Any]],
        dimensions: List[Dict[str, Any]],
        labor_rate: float = 65.0,
        **kwargs
    ) -> CalculationResult:
        """
        Calculate roofing materials and labor.

        Args:
            sqft: Building footprint square footage
            fixtures: Roof features (vents, skylights, etc.)
            dimensions: Pitch information
            labor_rate: Hourly roofing labor rate
            **kwargs: roof_type, pitch, etc.

        Returns:
            CalculationResult with materials and labor
        """
        materials = []
        labor_tasks = []
        notes = []
        warnings = []

        # Get parameters
        roof_type = kwargs.get("roof_type", "architectural_shingles")
        pitch = kwargs.get("pitch", "medium")
        eaves_length = kwargs.get("eaves_length", 0)

        # Calculate roof surface area
        pitch_factor = self.PITCH_FACTORS.get(pitch, 1.12)
        roof_surface_sqft = sqft * pitch_factor

        # Convert to roofing squares (100 sq ft per square)
        squares = math.ceil(roof_surface_sqft / 100)
        notes.append(f"Roof surface area: {roof_surface_sqft:.0f} sq ft ({squares} squares)")

        # Get waste factor
        waste_factor = self.WASTE_FACTORS.get(roof_type, 1.10)

        # Main roofing material
        self._add_roofing_material(materials, roof_type, squares, waste_factor)

        # Underlayment
        self._add_underlayment(materials, squares)

        # Drip edge
        if eaves_length > 0:
            self._add_drip_edge(materials, eaves_length)

        # Flashing and valleys
        self._add_flashing(materials, fixtures)

        # Ventilation
        self._add_ventilation(materials, sqft, fixtures)

        # Fasteners
        self._add_fasteners(materials, roof_type, squares)

        # Labor
        self._calculate_labor(labor_tasks, squares, roof_type, pitch, labor_rate)

        # Warnings
        if squares > 50:
            notes.append("Large roof - consider crew size and staging")

        confidence = "high" if eaves_length > 0 else "medium"

        return CalculationResult(
            trade_type=self.TRADE_NAME,
            materials=materials,
            labor_tasks=labor_tasks,
            waste_factor=waste_factor,
            notes=notes,
            warnings=warnings,
            confidence=confidence,
        )

    def _add_roofing_material(
        self,
        materials: List[MaterialItem],
        roof_type: str,
        squares: int,
        waste_factor: float
    ):
        """Add main roofing material."""
        if "shingle" in roof_type or roof_type == "3-tab":
            # Shingles sold by bundle (3 bundles = 1 square)
            bundles = squares * 3
            bundles_with_waste = self.apply_waste_factor(bundles, waste_factor)

            material_name = "Architectural Shingles" if "arch" in roof_type else "3-Tab Shingles"
            unit_cost = 35.00 if "arch" in roof_type else 28.50

            materials.append(MaterialItem(
                name=material_name,
                quantity=self.round_up(bundles_with_waste),
                unit="bundle",
                unit_cost=unit_cost,
                category="fixtures",
                description=f"For {squares} squares",
            ))

        elif roof_type == "metal":
            # Metal panels (typical 3 ft width, coverage varies)
            panels = squares * 10  # Rough estimate
            panels_with_waste = self.apply_waste_factor(panels, waste_factor)

            materials.append(MaterialItem(
                name="Standing Seam Metal Panels",
                quantity=self.round_up(panels_with_waste),
                unit="panel",
                unit_cost=45.00,
                category="fixtures",
            ))

        elif roof_type == "tile":
            # Concrete/clay tiles
            tiles_per_square = 90  # Approximate
            total_tiles = squares * tiles_per_square
            tiles_with_waste = self.apply_waste_factor(total_tiles, waste_factor)

            materials.append(MaterialItem(
                name="Concrete Roof Tiles",
                quantity=self.round_up(tiles_with_waste),
                unit="each",
                unit_cost=3.50,
                category="fixtures",
            ))

        elif roof_type == "flat":
            # TPO or EPDM membrane
            membrane_sqft = squares * 100
            membrane_with_waste = self.apply_waste_factor(membrane_sqft, waste_factor)

            materials.append(MaterialItem(
                name="TPO Roofing Membrane",
                quantity=self.round_up(membrane_with_waste / 100),
                unit="square",
                unit_cost=180.00,
                category="fixtures",
            ))

    def _add_underlayment(self, materials: List[MaterialItem], squares: int):
        """Add underlayment materials."""
        # Synthetic underlayment (1 roll = 10 squares)
        rolls = max(1, squares / 10)

        materials.append(MaterialItem(
            name="Synthetic Underlayment",
            quantity=self.round_up(rolls),
            unit="roll",
            unit_cost=85.00,
            category="rough_in",
            description="Waterproof barrier layer",
        ))

        # Ice and water shield (eaves and valleys)
        shield_rolls = max(1, squares / 20)
        materials.append(MaterialItem(
            name="Ice & Water Shield",
            quantity=self.round_up(shield_rolls),
            unit="roll",
            unit_cost=125.00,
            category="rough_in",
        ))

    def _add_drip_edge(self, materials: List[MaterialItem], eaves_length: float):
        """Add drip edge flashing."""
        # Drip edge comes in 10 ft lengths
        lengths_needed = eaves_length / 10

        materials.append(MaterialItem(
            name="Drip Edge (white/brown)",
            quantity=self.round_up(lengths_needed * 1.1),  # 10% waste
            unit="length",
            unit_cost=8.50,
            category="fittings",
        ))

    def _add_flashing(self, materials: List[MaterialItem], fixtures: List[Dict]):
        """Add flashing materials."""
        # Count penetrations
        penetrations = len([f for f in fixtures if f.get("type") in ["vent", "pipe", "chimney"]])

        # Pipe flashing (boots)
        if penetrations > 0:
            materials.append(MaterialItem(
                name="Pipe Flashing Boots",
                quantity=penetrations,
                unit="each",
                unit_cost=12.00,
                category="fittings",
            ))

        # Valley flashing (estimate based on fixtures)
        valleys = max(2, len(fixtures) // 3)
        materials.append(MaterialItem(
            name="Valley Flashing (preformed)",
            quantity=valleys * 10,  # 10 ft per valley
            unit="ft",
            unit_cost=4.50,
            category="fittings",
        ))

    def _add_ventilation(self, materials: List[MaterialItem], sqft: float, fixtures: List[Dict]):
        """Add ventilation materials."""
        # Ridge vents (1 per 300 sq ft)
        ridge_vent_length = max(20, sqft / 300)

        materials.append(MaterialItem(
            name="Ridge Vent",
            quantity=self.round_up(ridge_vent_length / 4),  # 4 ft sections
            unit="section",
            unit_cost=18.50,
            category="fixtures",
        ))

        # Soffit vents (if intake needed)
        soffit_vents = max(4, int(sqft / 300))
        materials.append(MaterialItem(
            name="Soffit Vents",
            quantity=soffit_vents,
            unit="each",
            unit_cost=8.50,
            category="fixtures",
        ))

        # Bathroom vents
        bath_vents = len([f for f in fixtures if "bath" in f.get("type", "").lower()])
        if bath_vents > 0:
            materials.append(MaterialItem(
                name="Bathroom Exhaust Vents",
                quantity=bath_vents,
                unit="each",
                unit_cost=35.00,
                category="fixtures",
            ))

    def _add_fasteners(self, materials: List[MaterialItem], roof_type: str, squares: int):
        """Add fasteners and accessories."""
        if "shingle" in roof_type:
            # Nails (approximately 4 lbs per square)
            nail_lbs = squares * 4
            materials.append(MaterialItem(
                name="Roofing Nails (1.25\")",
                quantity=self.round_up(nail_lbs / 5),  # 5 lb boxes
                unit="box",
                unit_cost=18.50,
                category="rough_in",
            ))
        elif roof_type == "metal":
            # Metal roofing screws
            screw_count = squares * 75  # Approximate
            materials.append(MaterialItem(
                name="Metal Roofing Screws (with neoprene washers)",
                quantity=self.round_up(screw_count / 100),  # Boxes of 100
                unit="box",
                unit_cost=15.00,
                category="rough_in",
            ))

        # Sealant/caulk
        materials.append(MaterialItem(
            name="Roofing Sealant (polyurethane)",
            quantity=2,
            unit="tube",
            unit_cost=8.50,
            category="rough_in",
        ))

    def _calculate_labor(
        self,
        labor_tasks: List[LaborTask],
        squares: int,
        roof_type: str,
        pitch: str,
        labor_rate: float
    ):
        """Calculate labor hours."""
        # Base labor per square
        base_hours_per_square = {
            "shingle": 2.5,
            "architectural_shingles": 3.0,
            "metal": 4.0,
            "tile": 6.0,
            "flat": 2.0,
        }.get(roof_type, 3.0)

        # Pitch multiplier
        pitch_multiplier = {
            "flat": 1.0,
            "low": 1.1,
            "medium": 1.25,
            "steep": 1.5,
            "very_steep": 2.0,
        }.get(pitch, 1.25)

        # Calculate total hours
        base_hours = squares * base_hours_per_square * pitch_multiplier

        # Tear-off (if applicable)
        labor_tasks.append(LaborTask(
            task="Remove existing roofing",
            hours_low=squares * 1.0,
            hours_high=squares * 1.5,
            skill_level="journeyman",
        ))

        # Installation
        labor_tasks.append(LaborTask(
            task="Install new roofing",
            hours_low=base_hours * 0.85,
            hours_high=base_hours * 1.15,
            skill_level="journeyman",
        ))

        # Flashing and detail work
        labor_tasks.append(LaborTask(
            task="Install flashing and detail work",
            hours_low=squares * 0.5,
            hours_high=squares * 0.75,
            skill_level="journeyman",
        ))

        # Cleanup
        labor_tasks.append(LaborTask(
            task="Cleanup and debris removal",
            hours_low=2,
            hours_high=4,
            skill_level="apprentice",
        ))
