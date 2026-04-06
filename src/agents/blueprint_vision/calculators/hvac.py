#!/usr/bin/env python3
"""
HVAC Trade Calculator

Industry-standard material quantification for HVAC systems.
Includes Manual J load calculations and duct design.
"""

from typing import Dict, List, Any, Optional
import math
from .base import BaseTradeCalculator, CalculationResult, MaterialItem, LaborTask


class HVACCalculator(BaseTradeCalculator):
    """
    Calculator for HVAC material takeoffs.

    Supports:
    - Manual J load calculations
    - Ductwork sizing and layout
    - Equipment selection
    - Ventilation requirements
    """

    TRADE_NAME = "hvac"
    DEFAULT_WASTE_FACTOR = 1.10  # 10% waste for ductwork

    # Load calculation factors (simplified Manual J)
    BTU_PER_SQFT = {
        "hot": 40,      # Hot climate (AZ, FL, TX)
        "moderate": 30,  # Moderate climate (CA, NC)
        "cold": 25,     # Cold climate (MN, NY, MA)
    }

    # Duct sizing (square inches per CFM)
    DUCT_SIZING = {
        "flex": 0.10,   # 0.10 sq in per CFM
        "metal": 0.08,  # 0.08 sq in per CFM (more efficient)
    }

    # Standard duct sizes (diameter in inches)
    STANDARD_DUCTS = [
        {"diameter": 6, "area": 28.3},
        {"diameter": 8, "area": 50.3},
        {"diameter": 10, "area": 78.5},
        {"diameter": 12, "area": 113.1},
        {"diameter": 14, "area": 153.9},
    ]

    def calculate(
        self,
        sqft: float,
        fixtures: List[Dict[str, Any]],
        dimensions: List[Dict[str, Any]],
        labor_rate: float = 95.0,
        **kwargs
    ) -> CalculationResult:
        """
        Calculate HVAC materials and labor.

        Args:
            sqft: Total square footage
            fixtures: List of rooms/zones
            dimensions: Ceiling heights and dimensions
            labor_rate: Hourly HVAC technician rate
            **kwargs: climate_zone, num_zones, etc.

        Returns:
            CalculationResult with materials and labor
        """
        materials = []
        labor_tasks = []
        notes = []
        warnings = []

        # Get parameters
        climate_zone = kwargs.get("climate_zone", "moderate")
        ceiling_height = kwargs.get("ceiling_height", 9)
        num_zones = kwargs.get("num_zones", 1)

        # Load calculation (Manual J simplified)
        load_calc = self._calculate_load(sqft, climate_zone, ceiling_height)
        notes.append(f"Calculated load: {load_calc['total_btu']:,} BTU ({load_calc['tons']:.1f} tons)")

        # Equipment selection
        self._select_equipment(materials, load_calc, num_zones)

        # Ductwork calculations
        ductwork = self._calculate_ductwork(sqft, load_calc["cfm"], num_zones)
        self._add_ductwork_materials(materials, ductwork)

        # Registers and grilles
        self._calculate_registers(materials, sqft)

        # Controls and thermostats
        self._calculate_controls(materials, num_zones)

        # Labor
        self._calculate_labor(labor_tasks, sqft, num_zones, labor_rate)

        # Check for sizing issues
        if load_calc["tons"] > 5:
            warnings.append("Large system required. Consider zoning or multiple systems.")

        confidence = "high" if len(fixtures) > 0 else "medium"

        return CalculationResult(
            trade_type=self.TRADE_NAME,
            materials=materials,
            labor_tasks=labor_tasks,
            waste_factor=self.DEFAULT_WASTE_FACTOR,
            notes=notes,
            warnings=warnings,
            confidence=confidence,
        )

    def _calculate_load(
        self,
        sqft: float,
        climate_zone: str,
        ceiling_height: float
    ) -> Dict:
        """
        Calculate HVAC load (simplified Manual J).

        Factors:
        - Square footage
        - Climate zone
        - Ceiling height (volume)
        - Insulation (assumed average)
        """
        btu_per_sqft = self.BTU_PER_SQFT.get(climate_zone, 30)

        # Base load
        base_load = sqft * btu_per_sqft

        # Ceiling height adjustment (standard is 8 ft)
        height_factor = ceiling_height / 8.0
        adjusted_load = base_load * height_factor

        # Latent load (humidity) - roughly 30% of sensible
        total_btu = adjusted_load * 1.3

        # Convert to tons (1 ton = 12,000 BTU)
        tons = math.ceil(total_btu / 12000 * 2) / 2  # Round to nearest 0.5

        # Calculate CFM needed (400 CFM per ton)
        cfm = tons * 400

        return {
            "base_btu": base_load,
            "adjusted_btu": adjusted_load,
            "total_btu": total_btu,
            "tons": tons,
            "cfm": cfm,
        }

    def _select_equipment(self, materials: List[MaterialItem], load_calc: Dict, num_zones: int):
        """Select appropriate HVAC equipment."""
        tons = load_calc["tons"]

        # Split system (condenser + air handler)
        if num_zones == 1:
            # Single system
            materials.append(MaterialItem(
                name=f"Split System Condenser ({tons} ton)",
                quantity=1,
                unit="each",
                unit_cost=1200 * tons,
                category="fixtures",
                description=f"Outdoor unit, {tons} ton capacity",
            ))

            materials.append(MaterialItem(
                name=f"Air Handler ({tons} ton)",
                quantity=1,
                unit="each",
                unit_cost=800 * tons,
                category="fixtures",
                description="Indoor unit with heat strips",
            ))
        else:
            # Multi-zone (mini-split or zoned system)
            tons_per_zone = max(1.5, tons / num_zones)
            for i in range(num_zones):
                materials.append(MaterialItem(
                    name=f"Mini-Split Condenser ({tons_per_zone} ton)",
                    quantity=1,
                    unit="each",
                    unit_cost=1500 * tons_per_zone,
                    category="fixtures",
                    description=f"Zone {i+1}",
                ))

        # Line sets (refrigerant lines)
        line_set_length = 25  # Typical length
        materials.append(MaterialItem(
            name="Copper Line Set (3/8\" x 3/4\")",
            quantity=line_set_length,
            unit="ft",
            unit_cost=12.00,
            category="pipe",
            description="Refrigerant lines",
        ))

        # Electrical disconnect
        materials.append(MaterialItem(
            name="Electrical Disconnect (fused)",
            quantity=1,
            unit="each",
            unit_cost=85.00,
            category="fixtures",
        ))

    def _calculate_ductwork(self, sqft: float, total_cfm: float, num_zones: int) -> Dict:
        """Calculate ductwork requirements."""
        # Main trunk sizing
        trunk_cfm = total_cfm
        trunk_area = trunk_cfm * self.DUCT_SIZING["metal"]

        # Branch ducts (1 per 150 sq ft)
        num_branches = max(4, int(sqft / 150))
        branch_cfm = trunk_cfm / num_branches
        branch_area = branch_cfm * self.DUCT_SIZING["flex"]

        return {
            "trunk_cfm": trunk_cfm,
            "trunk_area": trunk_area,
            "trunk_diameter": self._select_duct_size(trunk_area),
            "num_branches": num_branches,
            "branch_cfm": branch_cfm,
            "branch_area": branch_area,
            "branch_diameter": self._select_duct_size(branch_area),
        }

    def _select_duct_size(self, required_area: float) -> int:
        """Select appropriate standard duct size."""
        for duct in self.STANDARD_DUCTS:
            if duct["area"] >= required_area:
                return duct["diameter"]
        return 14  # Default to largest

    def _add_ductwork_materials(self, materials: List[MaterialItem], ductwork: Dict):
        """Add ductwork materials."""
        # Main trunk (assume 30 ft)
        trunk_length = 30
        materials.append(MaterialItem(
            name=f"{ductwork['trunk_diameter']}\" Metal Trunk Duct",
            quantity=trunk_length,
            unit="ft",
            unit_cost=8.50,
            category="pipe",
            description="Main supply trunk",
        ))

        # Branch ducts (estimate 20 ft per branch)
        branch_length = 20 * ductwork["num_branches"]
        materials.append(MaterialItem(
            name=f"{ductwork['branch_diameter']}\" Flex Duct",
            quantity=self.apply_waste_factor(branch_length),
            unit="ft",
            unit_cost=3.50,
            category="pipe",
            description="Branch runs",
        ))

        # Duct fittings
        materials.append(MaterialItem(
            name="Duct Takeoffs",
            quantity=ductwork["num_branches"],
            unit="each",
            unit_cost=12.00,
            category="fittings",
        ))

        materials.append(MaterialItem(
            name="End Caps",
            quantity=2,
            unit="each",
            unit_cost=8.00,
            category="fittings",
        ))

        # Duct insulation
        total_duct_length = trunk_length + branch_length
        materials.append(MaterialItem(
            name="Duct Insulation (R-6)",
            quantity=self.apply_waste_factor(total_duct_length),
            unit="ft",
            unit_cost=1.50,
            category="insulation",
        ))

        # Duct sealing (mastic, tape)
        materials.append(MaterialItem(
            name="Duct Mastic (gallon)",
            quantity=1,
            unit="each",
            unit_cost=25.00,
            category="rough_in",
        ))

        materials.append(MaterialItem(
            name="Duct Tape (UL181)",
            quantity=3,
            unit="roll",
            unit_cost=8.00,
            category="rough_in",
        ))

    def _calculate_registers(self, materials: List[MaterialItem], sqft: float):
        """Calculate registers and grilles."""
        # Supply registers (1 per 150 sq ft)
        num_supplies = max(4, int(sqft / 150))
        materials.append(MaterialItem(
            name="Supply Register (6\" x 10\")",
            quantity=num_supplies,
            unit="each",
            unit_cost=15.00,
            category="fixtures",
        ))

        # Return grille (1 per 400 sq ft)
        num_returns = max(1, int(sqft / 400))
        materials.append(MaterialItem(
            name="Return Air Grille (20\" x 20\")",
            quantity=num_returns,
            unit="each",
            unit_cost=35.00,
            category="fixtures",
        ))

        # Filter (for each return)
        materials.append(MaterialItem(
            name="Return Air Filter (20\" x 20\" x 1\")",
            quantity=num_returns,
            unit="each",
            unit_cost=12.00,
            category="fixtures",
        ))

    def _calculate_controls(self, materials: List[MaterialItem], num_zones: int):
        """Calculate control materials."""
        # Thermostats (1 per zone)
        materials.append(MaterialItem(
            name="Digital Thermostat",
            quantity=num_zones,
            unit="each",
            unit_cost=85.00,
            category="fixtures",
        ))

        # Zone dampers (if zoned system)
        if num_zones > 1:
            materials.append(MaterialItem(
                name="Motorized Zone Damper",
                quantity=num_zones,
                unit="each",
                unit_cost=125.00,
                category="fixtures",
            ))

            materials.append(MaterialItem(
                name="Zone Control Panel",
                quantity=1,
                unit="each",
                unit_cost=350.00,
                category="fixtures",
            ))

    def _calculate_labor(self, labor_tasks: List[LaborTask], sqft: float, num_zones: int, labor_rate: float):
        """Calculate labor hours."""
        # Equipment installation
        labor_tasks.append(LaborTask(
            task="Condenser and air handler installation",
            hours_low=6,
            hours_high=10,
            skill_level="journeyman",
        ))

        # Ductwork installation
        duct_hours = max(8, sqft / 200)
        labor_tasks.append(LaborTask(
            task="Ductwork installation",
            hours_low=duct_hours * 0.8,
            hours_high=duct_hours * 1.2,
            skill_level="journeyman",
        ))

        # Controls and startup
        labor_tasks.append(LaborTask(
            task="Controls installation and system startup",
            hours_low=4,
            hours_high=6,
            skill_level="journeyman",
        ))

        # Testing and balancing
        labor_tasks.append(LaborTask(
            task="System testing and air balancing",
            hours_low=2,
            hours_high=4,
            skill_level="journeyman",
        ))

        # Cleanup
        labor_tasks.append(LaborTask(
            task="Cleanup and debris removal",
            hours_low=1,
            hours_high=2,
            skill_level="apprentice",
        ))
