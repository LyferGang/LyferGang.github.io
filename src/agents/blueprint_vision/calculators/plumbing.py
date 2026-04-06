#!/usr/bin/env python3
"""
Plumbing Trade Calculator

Industry-standard material quantification for plumbing systems.
Includes DWV, water supply, and gas piping calculations.
"""

from typing import Dict, List, Any, Optional
from .base import BaseTradeCalculator, CalculationResult, MaterialItem, LaborTask


class PlumbingCalculator(BaseTradeCalculator):
    """
    Calculator for plumbing material takeoffs.

    Supports:
    - DWV (Drain, Waste, Vent) systems
    - Water supply (hot and cold)
    - Gas piping
    - Fixtures and trim
    """

    TRADE_NAME = "plumbing"
    DEFAULT_WASTE_FACTOR = 1.15  # 15% waste for plumbing

    # Fixture pipe schedules (pipe sizes per fixture type)
    FIXTURE_SCHEDULES = {
        "water_closet": {
            "drain": {"size": "3 inch", "material": "PVC Schedule 40"},
            "vent": {"size": "2 inch", "material": "PVC Schedule 40"},
            "supply_cold": {"size": "1/2 inch", "material": "Copper Type L"},
            "fittings": {"wc_flange": 1, "closet_bolts": 2, "wax_ring": 1},
        },
        "lavatory": {
            "drain": {"size": "1.5 inch", "material": "PVC Schedule 40"},
            "vent": {"size": "1.5 inch", "material": "PVC Schedule 40"},
            "supply_cold": {"size": "1/2 inch", "material": "Copper Type L"},
            "supply_hot": {"size": "1/2 inch", "material": "Copper Type L"},
            "fittings": {"p_trap": 1, "escutcheons": 2, "supply_tubes": 2},
        },
        "kitchen_sink": {
            "drain": {"size": "2 inch", "material": "PVC Schedule 40"},
            "vent": {"size": "2 inch", "material": "PVC Schedule 40"},
            "supply_cold": {"size": "1/2 inch", "material": "Copper Type L"},
            "supply_hot": {"size": "1/2 inch", "material": "Copper Type L"},
            "fittings": {"p_trap": 1, "escutcheons": 2, "supply_tubes": 2},
        },
        "shower": {
            "drain": {"size": "2 inch", "material": "PVC Schedule 40"},
            "vent": {"size": "2 inch", "material": "PVC Schedule 40"},
            "supply_cold": {"size": "1/2 inch", "material": "Copper Type L"},
            "supply_hot": {"size": "1/2 inch", "material": "Copper Type L"},
            "fittings": {"shower_valve": 1, "shower_arm": 1, "escutcheons": 2},
        },
        "bathtub": {
            "drain": {"size": "1.5 inch", "material": "PVC Schedule 40"},
            "vent": {"size": "1.5 inch", "material": "PVC Schedule 40"},
            "supply_cold": {"size": "1/2 inch", "material": "Copper Type L"},
            "supply_hot": {"size": "1/2 inch", "material": "Copper Type L"},
            "fittings": {"tub_spout": 1, "shower_diverter": 1, "drain_waste_overflow": 1},
        },
        "dishwasher": {
            "drain": {"size": "3/4 inch", "material": "PVC Schedule 40"},
            "supply": {"size": "3/8 inch", "material": "Copper Type L"},
            "fittings": {"supply_valve": 1, "drain_hose": 1},
        },
        "clothes_washer": {
            "drain": {"size": "2 inch", "material": "PVC Schedule 40"},
            "supply_cold": {"size": "1/2 inch", "material": "Copper Type L"},
            "supply_hot": {"size": "1/2 inch", "material": "Copper Type L"},
            "fittings": {"supply_valves": 2, "escutcheons": 2, "drain_hose": 1},
        },
        "water_heater": {
            "drain": {"size": "3/4 inch", "material": "PVC Schedule 40"},
            "supply_cold": {"size": "3/4 inch", "material": "Copper Type L"},
            "supply_hot": {"size": "3/4 inch", "material": "Copper Type L"},
            "fittings": {"flex_connectors": 2, "escutcheons": 2, "t_and_p_valve": 1, "drip_pan": 1},
        },
        "floor_drain": {
            "drain": {"size": "3 inch", "material": "PVC Schedule 40"},
            "fittings": {"strainer": 1, "primer_trap": 1},
        },
    }

    # Pipe pricing (rough estimates - should come from config)
    PIPE_PRICING = {
        # PVC Schedule 40 - per foot
        "3 inch PVC Schedule 40": 3.50,
        "2 inch PVC Schedule 40": 2.25,
        "1.5 inch PVC Schedule 40": 1.75,
        "3/4 inch PVC Schedule 40": 1.25,

        # Copper Type L - per foot
        "3/4 inch Copper Type L": 6.50,
        "1/2 inch Copper Type L": 4.50,
        "3/8 inch Copper Type L": 3.50,
    }

    # Fitting pricing
    FITTING_PRICING = {
        # DWV fittings
        "3 inch Sanitary Tee": 8.50,
        "3 inch Wye": 9.50,
        "3 inch 45": 7.50,
        "3 inch 90": 8.00,
        "3 inch Coupling": 4.50,
        "2 inch Sanitary Tee": 5.50,
        "2 inch Wye": 6.50,
        "2 inch 45": 4.50,
        "2 inch 90": 5.00,
        "2 inch Coupling": 3.00,
        "1.5 inch Sanitary Tee": 4.50,
        "1.5 inch Wye": 5.00,
        "1.5 inch P-Trap": 6.50,
        "1.5 inch 90": 3.50,
        "1.5 inch Coupling": 2.50,

        # Copper fittings
        "3/4 inch Copper 90": 3.50,
        "3/4 inch Copper Tee": 5.50,
        "3/4 inch Copper Coupling": 2.50,
        "3/4 inch Ball Valve": 18.50,
        "1/2 inch Copper 90": 2.50,
        "1/2 inch Copper Tee": 3.50,
        "1/2 inch Copper Coupling": 1.50,
        "1/2 inch Ball Valve": 12.50,
    }

    def calculate(
        self,
        sqft: float,
        fixtures: List[Dict[str, Any]],
        dimensions: List[Dict[str, Any]],
        labor_rate: float = 85.0,  # Journeyman plumber rate
        **kwargs
    ) -> CalculationResult:
        """
        Calculate plumbing materials and labor.

        Args:
            sqft: Total square footage
            fixtures: List of detected fixtures
            dimensions: Extracted dimensions
            labor_rate: Hourly journeyman rate
            **kwargs: Additional parameters

        Returns:
            CalculationResult with materials and labor
        """
        materials = []
        labor_tasks = []
        notes = []
        warnings = []

        # Group fixtures by type
        fixture_counts = {}
        for fixture in fixtures:
            ftype = fixture.get("type", "unknown").lower().replace(" ", "_")
            if ftype not in fixture_counts:
                fixture_counts[ftype] = []
            fixture_counts[ftype].append(fixture)

        # Calculate for each fixture type
        for fixture_type, fixture_list in fixture_counts.items():
            if fixture_type in self.FIXTURE_SCHEDULES:
                schedule = self.FIXTURE_SCHEDULES[fixture_type]
                count = len(fixture_list)

                # Add DWV pipe
                self._add_dwv_pipe(materials, schedule, count, sqft, dimensions)

                # Add vent pipe
                self._add_vent_pipe(materials, schedule, count, sqft)

                # Add supply lines
                self._add_supply_lines(materials, schedule, count)

                # Add fixtures and trim
                self._add_fixtures(materials, schedule, count, fixture_type)

                # Add labor
                self._add_fixture_labor(labor_tasks, fixture_type, count, labor_rate)
            else:
                notes.append(f"Unknown fixture type: {fixture_type}, using general estimate")
                self._add_general_fixture_estimate(materials, labor_tasks, fixture_type, len(fixture_list), labor_rate)

        # Add rough-in materials (hangers, fasteners, etc.)
        self._add_rough_in_materials(materials, sqft)

        # Add testing materials
        self._add_testing_materials(materials, fixtures)

        # Add cleanup labor
        labor_tasks.append(LaborTask(
            task="Cleanup and disposal",
            hours_low=0.5 * len(fixtures),
            hours_high=1.0 * len(fixtures),
            skill_level="apprentice",
        ))

        # Calculate confidence based on data quality
        confidence = self._calculate_confidence(fixtures, dimensions)

        return CalculationResult(
            trade_type=self.TRADE_NAME,
            materials=materials,
            labor_tasks=labor_tasks,
            waste_factor=self.DEFAULT_WASTE_FACTOR,
            notes=notes,
            warnings=warnings,
            confidence=confidence,
        )

    def _add_dwv_pipe(
        self,
        materials: List[MaterialItem],
        schedule: Dict,
        count: int,
        sqft: float,
        dimensions: List[Dict[str, Any]]
    ):
        """Add DWV (Drain, Waste, Vent) pipe materials."""
        if "drain" not in schedule:
            return

        drain = schedule["drain"]
        pipe_key = f"{drain['size']} {drain['material']}"

        # Estimate pipe length based on fixture and square footage
        # Typical: 10-15 feet per fixture for rough-in
        length_per_fixture = 12.0  # feet

        # Adjust for room size
        if sqft > 0:
            # Larger rooms = longer pipe runs
            length_per_fixture = min(20.0, 10.0 + (sqft / 500))

        total_length = length_per_fixture * count
        total_with_waste = self.apply_waste_factor(total_length)

        # Add pipe
        unit_cost = self.PIPE_PRICING.get(pipe_key, 3.00)
        materials.append(MaterialItem(
            name=pipe_key,
            quantity=round(total_with_waste, 0),
            unit="ft",
            unit_cost=unit_cost,
            category="pipe",
            description=f"DWV pipe for {count} fixtures",
        ))

        # Add fittings (approximate - 2-3 fittings per fixture)
        fittings_per_fixture = 2.5
        self._add_dwv_fittings(materials, drain["size"], count * fittings_per_fixture)

    def _add_dwv_fittings(self, materials: List[MaterialItem], size: str, count: float):
        """Add DWV fittings for given pipe size."""
        size_map = {
            "3 inch": "3",
            "2 inch": "2",
            "1.5 inch": "1.5",
        }
        prefix = size_map.get(size, "2")

        # Typical fitting mix for DWV
        fittings = {
            f"{prefix} inch Sanitary Tee": count * 0.3,
            f"{prefix} inch Wye": count * 0.25,
            f"{prefix} inch 45": count * 0.2,
            f"{prefix} inch 90": count * 0.15,
            f"{prefix} inch Coupling": count * 0.1,
        }

        for name, qty in fittings.items():
            if qty < 1:
                continue
            unit_cost = self.FITTING_PRICING.get(name, 5.00)
            materials.append(MaterialItem(
                name=name,
                quantity=self.round_up(qty),
                unit="each",
                unit_cost=unit_cost,
                category="fittings",
            ))

    def _add_vent_pipe(self, materials: List[MaterialItem], schedule: Dict, count: int, sqft: float):
        """Add vent pipe materials."""
        if "vent" not in schedule:
            return

        vent = schedule["vent"]
        pipe_key = f"{vent['size']} {vent['material']}"

        # Vent lines are typically shorter than drain lines
        # Estimate 8-12 feet per fixture
        length_per_fixture = 10.0
        total_length = length_per_fixture * count
        total_with_waste = self.apply_waste_factor(total_length)

        # Check if already added (same size as drain)
        existing = [m for m in materials if m.name == pipe_key]
        if existing:
            existing[0].quantity += round(total_with_waste, 0)
        else:
            unit_cost = self.PIPE_PRICING.get(pipe_key, 2.50)
            materials.append(MaterialItem(
                name=pipe_key,
                quantity=round(total_with_waste, 0),
                unit="ft",
                unit_cost=unit_cost,
                category="pipe",
                description=f"Vent pipe for {count} fixtures",
            ))

    def _add_supply_lines(self, materials: List[MaterialItem], schedule: Dict, count: int):
        """Add water supply line materials."""
        supplies = ["supply_cold", "supply_hot"]

        for supply_type in supplies:
            if supply_type not in schedule:
                continue

            supply = schedule[supply_type]
            pipe_key = f"{supply['size']} {supply['material']}"

            # Supply lines: ~20 feet per fixture (home run + branch)
            length_per_fixture = 20.0
            total_length = length_per_fixture * count
            total_with_waste = self.apply_waste_factor(total_length)

            unit_cost = self.PIPE_PRICING.get(pipe_key, 4.50)
            materials.append(MaterialItem(
                name=f"{pipe_key} ({supply_type.split('_')[1]})",
                quantity=round(total_with_waste, 0),
                unit="ft",
                unit_cost=unit_cost,
                category="pipe",
                description=f"Water supply ({supply_type}) for {count} fixtures",
            ))

            # Add copper fittings
            self._add_copper_fittings(materials, supply["size"], count)

    def _add_copper_fittings(self, materials: List[MaterialItem], size: str, count: int):
        """Add copper fittings for supply lines."""
        size_map = {
            "3/4 inch": "3/4",
            "1/2 inch": "1/2",
            "3/8 inch": "3/8",
        }
        prefix = size_map.get(size, "1/2")

        # Typical fitting mix for copper supply
        fittings = {
            f"{prefix} inch Copper 90": count * 2,
            f"{prefix} inch Copper Tee": count * 1,
            f"{prefix} inch Copper Coupling": count * 1,
            f"{prefix} inch Ball Valve": count * 0.5,  # 1 valve per 2 fixtures
        }

        for name, qty in fittings.items():
            if qty < 1:
                continue
            unit_cost = self.FITTING_PRICING.get(name, 5.00)
            materials.append(MaterialItem(
                name=name,
                quantity=self.round_up(qty),
                unit="each",
                unit_cost=unit_cost,
                category="fittings",
            ))

    def _add_fixtures(
        self,
        materials: List[MaterialItem],
        schedule: Dict,
        count: int,
        fixture_type: str
    ):
        """Add fixture-specific materials and trim."""
        if "fittings" not in schedule:
            return

        fittings = schedule["fittings"]

        for item, qty_per_fixture in fittings.items():
            # Convert snake_case to readable name
            name = item.replace("_", " ").title()

            # Estimate cost (these vary widely, use averages)
            cost_map = {
                "Wc Flange": 8.00,
                "Closet Bolts": 3.00,
                "Wax Ring": 4.00,
                "P Trap": 12.00,
                "Escutcheons": 2.00,
                "Supply Tubes": 8.00,
                "Shower Valve": 85.00,
                "Shower Arm": 15.00,
                "Tub Spout": 25.00,
                "Shower Diverter": 45.00,
                "Drain Waste Overflow": 35.00,
                "Supply Valve": 12.00,
                "Drain Hose": 15.00,
                "Supply Valves": 24.00,
                "Flex Connectors": 25.00,
                "T And P Valve": 18.00,
                "Drip Pan": 35.00,
                "Strainer": 15.00,
                "Primer Trap": 45.00,
            }

            unit_cost = cost_map.get(name, 10.00)
            total_qty = qty_per_fixture * count

            materials.append(MaterialItem(
                name=name,
                quantity=total_qty,
                unit="each",
                unit_cost=unit_cost,
                category="fixtures",
                description=f"For {count} {fixture_type}",
            ))

    def _add_fixture_labor(self, labor_tasks: List[LaborTask], fixture_type: str, count: int, labor_rate: float):
        """Add labor tasks for fixture installation."""
        # Labor hours per fixture type
        labor_hours = {
            "water_closet": {"rough_in": (1.5, 2.5), "set": (1.0, 1.5)},
            "lavatory": {"rough_in": (2.0, 3.0), "set": (1.5, 2.0)},
            "kitchen_sink": {"rough_in": (2.0, 3.0), "set": (1.5, 2.0)},
            "shower": {"rough_in": (3.0, 4.0), "set": (2.0, 3.0)},
            "bathtub": {"rough_in": (3.0, 4.0), "set": (2.0, 3.0)},
            "water_heater": {"rough_in": (2.0, 3.0), "set": (1.0, 1.5)},
        }

        if fixture_type in labor_hours:
            hours = labor_hours[fixture_type]

            labor_tasks.append(LaborTask(
                task=f"{fixture_type.replace('_', ' ').title()} rough-in",
                hours_low=hours["rough_in"][0] * count,
                hours_high=hours["rough_in"][1] * count,
                skill_level="journeyman",
            ))

            labor_tasks.append(LaborTask(
                task=f"{fixture_type.replace('_', ' ').title()} set and connect",
                hours_low=hours["set"][0] * count,
                hours_high=hours["set"][1] * count,
                skill_level="journeyman",
            ))
        else:
            # Generic estimate
            labor_tasks.append(LaborTask(
                task=f"{fixture_type} installation",
                hours_low=2.0 * count,
                hours_high=3.0 * count,
                skill_level="journeyman",
            ))

    def _add_rough_in_materials(self, materials: List[MaterialItem], sqft: float):
        """Add general rough-in materials."""
        # Hangers/supports - approximately 1 per 50 sq ft
        hanger_count = max(10, int(sqft / 50))

        materials.append(MaterialItem(
            name="Pipe Hangers/J-Hooks",
            quantity=hanger_count,
            unit="each",
            unit_cost=2.50,
            category="supports",
        ))

        materials.append(MaterialItem(
            name="Pipe Strap (1-hole)",
            quantity=hanger_count * 2,
            unit="each",
            unit_cost=0.50,
            category="supports",
        ))

        # Solvent cement and primer
        materials.append(MaterialItem(
            name="PVC Solvent Cement (16 oz)",
            quantity=max(1, int(sqft / 1000)),
            unit="can",
            unit_cost=12.00,
            category="rough_in",
        ))

        materials.append(MaterialItem(
            name="PVC Primer (16 oz)",
            quantity=max(1, int(sqft / 1000)),
            unit="can",
            unit_cost=10.00,
            category="rough_in",
        ))

        # Solder and flux for copper
        materials.append(MaterialItem(
            name="Lead-free Solder (8 oz)",
            quantity=max(1, int(sqft / 1500)),
            unit="roll",
            unit_cost=18.00,
            category="rough_in",
        ))

        materials.append(MaterialItem(
            name="Flux (4 oz)",
            quantity=max(1, int(sqft / 2000)),
            unit="can",
            unit_cost=8.00,
            category="rough_in",
        ))

        # Teflon tape
        materials.append(MaterialItem(
            name="Teflon Tape",
            quantity=5,
            unit="roll",
            unit_cost=1.50,
            category="rough_in",
        ))

    def _add_testing_materials(self, materials: List[MaterialItem], fixtures: List[Dict]):
        """Add testing and inspection materials."""
        # Test balls/plugs
        materials.append(MaterialItem(
            name="Test Balls (assorted sizes)",
            quantity=3,
            unit="each",
            unit_cost=15.00,
            category="testing",
        ))

        materials.append(MaterialItem(
            name="Test Gauges",
            quantity=1,
            unit="each",
            unit_cost=45.00,
            category="testing",
        ))

    def _add_general_fixture_estimate(
        self,
        materials: List[MaterialItem],
        labor_tasks: List[LaborTask],
        fixture_type: str,
        count: int,
        labor_rate: float
    ):
        """Generic estimate for unknown fixture types."""
        # Generic material allowance
        materials.append(MaterialItem(
            name=f"{fixture_type} rough-in materials (allowance)",
            quantity=count,
            unit="each",
            unit_cost=75.00,
            category="rough_in",
        ))

        # Generic labor
        labor_tasks.append(LaborTask(
            task=f"{fixture_type} installation",
            hours_low=3.0 * count,
            hours_high=4.0 * count,
            skill_level="journeyman",
        ))

    def _calculate_confidence(
        self,
        fixtures: List[Dict],
        dimensions: List[Dict]
    ) -> str:
        """Calculate confidence level based on data quality."""
        if len(fixtures) == 0:
            return "low"

        # High confidence if we have fixtures and some dimensions
        if len(fixtures) >= 1 and len(dimensions) >= 3:
            return "high"

        # Medium confidence with fixtures but few dimensions
        if len(fixtures) >= 1:
            return "medium"

        return "low"
