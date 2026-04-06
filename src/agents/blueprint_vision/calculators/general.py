#!/usr/bin/env python3
"""
General Contractor Calculator

Basic material quantification for general construction projects.
Covers common materials across multiple trades.
"""

from typing import Dict, List, Any
from .base import BaseTradeCalculator, CalculationResult, MaterialItem, LaborTask


class GeneralContractorCalculator(BaseTradeCalculator):
    """
    Calculator for general construction material takeoffs.

    Provides basic estimates for:
    - Framing lumber
    - Drywall
    - Insulation
    - Flooring
    - Paint
    """

    TRADE_NAME = "general"
    DEFAULT_WASTE_FACTOR = 1.10

    def calculate(
        self,
        sqft: float,
        fixtures: List[Dict[str, Any]],
        dimensions: List[Dict[str, Any]],
        labor_rate: float = 55.0,
        **kwargs
    ) -> CalculationResult:
        """
        Calculate general construction materials and labor.

        Args:
            sqft: Total square footage
            fixtures: Rooms, walls, etc.
            dimensions: Room dimensions
            labor_rate: Hourly general labor rate
            **kwargs: Additional parameters

        Returns:
            CalculationResult with materials and labor
        """
        materials = []
        labor_tasks = []
        notes = []
        warnings = []

        # Get ceiling height
        ceiling_height = kwargs.get("ceiling_height", 9)

        # Framing lumber
        self._add_framing(materials, sqft, fixtures, ceiling_height)

        # Drywall
        self._add_drywall(materials, sqft, ceiling_height)

        # Insulation
        self._add_insulation(materials, sqft, ceiling_height)

        # Flooring (general allowance)
        self._add_flooring(materials, sqft)

        # Paint
        self._add_paint(materials, sqft, ceiling_height)

        # Labor
        self._calculate_labor(labor_tasks, sqft, labor_rate)

        confidence = "medium"  # General estimates have higher variance

        return CalculationResult(
            trade_type=self.TRADE_NAME,
            materials=materials,
            labor_tasks=labor_tasks,
            waste_factor=self.DEFAULT_WASTE_FACTOR,
            notes=notes,
            warnings=warnings,
            confidence=confidence,
        )

    def _add_framing(
        self,
        materials: List[MaterialItem],
        sqft: float,
        fixtures: List[Dict],
        ceiling_height: float
    ):
        """Add framing lumber."""
        # Count walls from fixtures (assuming fixtures = rooms)
        room_count = len(fixtures) if fixtures else max(4, int(sqft / 300))

        # Linear feet of wall (estimate)
        wall_lf = room_count * 40  # Approximate 40 ft per room

        # Studs (16" OC)
        studs_needed = wall_lf * 12 / 16
        studs_with_waste = self.apply_waste_factor(studs_needed)

        materials.append(MaterialItem(
            name="2x4 Studs (8 ft)",
            quantity=self.round_up(studs_with_waste),
            unit="each",
            unit_cost=4.50,
            category="rough_in",
            description="Wall framing",
        ))

        # Top and bottom plates
        plates_lf = wall_lf * 2  # Top and bottom
        plates_with_waste = self.apply_waste_factor(plates_lf / 8)  # 8 ft lengths

        materials.append(MaterialItem(
            name="2x4 Plates",
            quantity=self.round_up(plates_with_waste),
            unit="each",
            unit_cost=4.50,
            category="rough_in",
        ))

    def _add_drywall(self, materials: List[MaterialItem], sqft: float, ceiling_height: float):
        """Add drywall materials."""
        # Calculate wall area
        room_count = max(4, int(sqft / 300))
        wall_lf = room_count * 40
        wall_area = wall_lf * ceiling_height

        # Total surface area (walls + ceiling)
        total_area = wall_area + sqft

        # 4x8 sheets
        sheets_needed = total_area / 32
        sheets_with_waste = self.apply_waste_factor(sheets_needed)

        materials.append(MaterialItem(
            name="Drywall (1/2\", 4x8 sheets)",
            quantity=self.round_up(sheets_with_waste),
            unit="sheet",
            unit_cost=12.50,
            category="finish",
        ))

        # Joint compound
        materials.append(MaterialItem(
            name="Joint Compound (5 gallon)",
            quantity=self.round_up(sheets_with_waste / 25),  # 25 sheets per bucket
            unit="bucket",
            unit_cost=18.50,
            category="finish",
        ))

        # Drywall tape
        materials.append(MaterialItem(
            name="Drywall Tape (250 ft roll)",
            quantity=self.round_up(sheets_with_waste / 15),
            unit="roll",
            unit_cost=6.50,
            category="finish",
        ))

        # Screws
        materials.append(MaterialItem(
            name="Drywall Screws (1 lb box)",
            quantity=self.round_up(sheets_with_waste / 10),
            unit="box",
            unit_cost=8.50,
            category="finish",
        ))

    def _add_insulation(self, materials: List[MaterialItem], sqft: float, ceiling_height: float):
        """Add insulation materials."""
        # Wall insulation
        room_count = max(4, int(sqft / 300))
        wall_lf = room_count * 40
        wall_area = wall_lf * ceiling_height

        # R-13 batts (3.5" walls)
        batt_sqft = wall_area
        batts_needed = batt_sqft / 40  # 40 sq ft per batt

        materials.append(MaterialItem(
            name="R-13 Fiberglass Insulation (batts)",
            quantity=self.round_up(batts_needed),
            unit="bag",
            unit_cost=45.00,
            category="insulation",
        ))

        # Ceiling insulation
        ceiling_batts = sqft / 40

        materials.append(MaterialItem(
            name="R-30 Fiberglass Insulation (ceiling)",
            quantity=self.round_up(ceiling_batts),
            unit="bag",
            unit_cost=55.00,
            category="insulation",
        ))

    def _add_flooring(self, materials: List[MaterialItem], sqft: float):
        """Add general flooring allowance."""
        # General allowance for flooring materials
        materials.append(MaterialItem(
            name="Flooring Material Allowance",
            quantity=self.apply_waste_factor(sqft),
            unit="sq ft",
            unit_cost=4.50,
            category="finish",
            description="Flooring material (type to be specified)",
        ))

        # Underlayment
        materials.append(MaterialItem(
            name="Floor Underlayment",
            quantity=self.apply_waste_factor(sqft / 400),  # Rolls
            unit="roll",
            unit_cost=65.00,
            category="rough_in",
        ))

    def _add_paint(self, materials: List[MaterialItem], sqft: float, ceiling_height: float):
        """Add paint materials."""
        # Calculate paintable area
        room_count = max(4, int(sqft / 300))
        wall_lf = room_count * 40
        wall_area = wall_lf * ceiling_height
        ceiling_area = sqft
        total_paint_area = wall_area + ceiling_area

        # Paint coverage: 350 sq ft per gallon
        gallons_needed = total_paint_area / 350
        gallons_with_waste = self.apply_waste_factor(gallons_needed)

        materials.append(MaterialItem(
            name="Interior Paint (gallon)",
            quantity=self.round_up(gallons_with_waste),
            unit="gallon",
            unit_cost=35.00,
            category="finish",
        ))

        # Primer
        primer_gallons = self.apply_waste_factor(gallons_needed * 0.5)
        materials.append(MaterialItem(
            name="Primer (gallon)",
            quantity=self.round_up(primer_gallons),
            unit="gallon",
            unit_cost=28.50,
            category="finish",
        ))

        # Supplies
        materials.append(MaterialItem(
            name="Paint Supplies (brushes, rollers, tape)",
            quantity=1,
            unit="lot",
            unit_cost=85.00,
            category="finish",
        ))

    def _calculate_labor(self, labor_tasks: List[LaborTask], sqft: float, labor_rate: float):
        """Calculate general construction labor."""
        # Framing
        labor_tasks.append(LaborTask(
            task="Wall framing",
            hours_low=sqft / 100,
            hours_high=sqft / 75,
            skill_level="journeyman",
        ))

        # Drywall
        labor_tasks.append(LaborTask(
            task="Drywall installation and finishing",
            hours_low=sqft / 75,
            hours_high=sqft / 50,
            skill_level="journeyman",
        ))

        # Insulation
        labor_tasks.append(LaborTask(
            task="Insulation installation",
            hours_low=sqft / 150,
            hours_high=sqft / 100,
            skill_level="apprentice",
        ))

        # Flooring
        labor_tasks.append(LaborTask(
            task="Flooring installation",
            hours_low=sqft / 80,
            hours_high=sqft / 60,
            skill_level="journeyman",
        ))

        # Painting
        labor_tasks.append(LaborTask(
            task="Painting",
            hours_low=sqft / 125,
            hours_high=sqft / 100,
            skill_level="apprentice",
        ))

        # Cleanup
        labor_tasks.append(LaborTask(
            task="Cleanup and debris removal",
            hours_low=4,
            hours_high=8,
            skill_level="apprentice",
        ))
