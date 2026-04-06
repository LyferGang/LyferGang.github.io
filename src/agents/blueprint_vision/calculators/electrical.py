#!/usr/bin/env python3
"""
Electrical Trade Calculator

Industry-standard material quantification for electrical systems.
Includes load calculations, circuit planning, and NEC compliance.
"""

from typing import Dict, List, Any, Optional
from .base import BaseTradeCalculator, CalculationResult, MaterialItem, LaborTask


class ElectricalCalculator(BaseTradeCalculator):
    """
    Calculator for electrical material takeoffs.

    Supports:
    - Residential load calculations (NEC Article 220)
    - Circuit planning and wire sizing
    - Panel schedules
    - Lighting and receptacle layouts
    """

    TRADE_NAME = "electrical"
    DEFAULT_WASTE_FACTOR = 1.20  # 20% waste for wire

    # NEC Load Calculation Factors
    GENERAL_LIGHTING_LOAD = 3  # VA per sq ft (Table 220.12)
    SMALL_APPLIANCE_CIRCUIT = 1500  # VA per circuit (220.52(A))
    LAUNDRY_CIRCUIT = 1500  # VA (220.52(B))

    # Wire sizing (copper, 75°C terminals)
    WIRE_SIZING = {
        15: {"awg": 14, "ampacity": 15},
        20: {"awg": 12, "ampacity": 20},
        30: {"awg": 10, "ampacity": 30},
        40: {"awg": 8, "ampacity": 40},
        50: {"awg": 6, "ampacity": 55},
    }

    # Pricing per foot (rough estimates)
    WIRE_PRICING = {
        "14 AWG Romex": 0.45,
        "12 AWG Romex": 0.65,
        "10 AWG Romex": 1.10,
        "8 AWG THHN": 2.50,
        "6 AWG THHN": 3.80,
    }

    def calculate(
        self,
        sqft: float,
        fixtures: List[Dict[str, Any]],
        dimensions: List[Dict[str, Any]],
        labor_rate: float = 75.0,
        **kwargs
    ) -> CalculationResult:
        """
        Calculate electrical materials and labor.

        Args:
            sqft: Total square footage
            fixtures: List of fixtures (lights, receptacles, etc.)
            dimensions: Extracted dimensions
            labor_rate: Hourly journeyman rate
            **kwargs: Additional parameters (panel_size, etc.)

        Returns:
            CalculationResult with materials and labor
        """
        materials = []
        labor_tasks = []
        notes = []
        warnings = []

        # Count fixtures by type
        fixture_counts = self._count_fixtures(fixtures)

        # NEC Load Calculation
        load_calc = self._calculate_load(sqft, fixture_counts, kwargs.get("appliances", []))
        notes.append(f"Calculated load: {load_calc['total_va']} VA ({load_calc['total_amperage']:.1f} A at 240V)")

        # Circuit planning
        circuits = self._plan_circuits(sqft, fixture_counts, load_calc)

        # Wire quantities
        self._calculate_wire(materials, circuits, sqft)

        # Devices (receptacles, switches, lights)
        self._calculate_devices(materials, fixture_counts, circuits)

        # Panel and breakers
        self._calculate_panel(materials, circuits, kwargs.get("panel_size", 200))

        # Conduit and boxes
        self._calculate_conduit_and_boxes(materials, circuits, sqft)

        # Labor
        self._calculate_labor(labor_tasks, circuits, sqft, labor_rate)

        # Warnings for high loads
        if load_calc["total_amperage"] > 180:
            warnings.append(f"High electrical load ({load_calc['total_amperage']:.0f}A). Consider service upgrade.")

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

    def _count_fixtures(self, fixtures: List[Dict]) -> Dict[str, int]:
        """Count fixtures by type."""
        counts = {
            "receptacles": 0,
            "switches": 0,
            "lights": 0,
            "fans": 0,
            "appliances": 0,
        }

        for fixture in fixtures:
            ftype = fixture.get("type", "").lower()
            if "receptacle" in ftype or "outlet" in ftype:
                counts["receptacles"] += fixture.get("count", 1)
            elif "switch" in ftype:
                counts["switches"] += fixture.get("count", 1)
            elif "light" in ftype or "fixture" in ftype:
                counts["lights"] += fixture.get("count", 1)
            elif "fan" in ftype:
                counts["fans"] += fixture.get("count", 1)
            elif "appliance" in ftype:
                counts["appliances"] += fixture.get("count", 1)

        return counts

    def _calculate_load(
        self,
        sqft: float,
        fixture_counts: Dict,
        appliances: List[Dict]
    ) -> Dict:
        """Calculate electrical load per NEC Article 220."""

        # General lighting load (3 VA per sq ft)
        lighting_va = sqft * self.GENERAL_LIGHTING_LOAD

        # Small appliance circuits (2 required, 1500 VA each)
        small_appliance_va = 2 * self.SMALL_APPLIANCE_CIRCUIT

        # Laundry circuit (1 required, 1500 VA)
        laundry_va = self.LAUNDRY_CIRCUIT

        # Fixed appliances
        appliance_va = sum(a.get("va", 0) for a in appliances)

        # Total load
        total_va = lighting_va + small_appliance_va + laundry_va + appliance_va

        # Calculate amperage (240V service)
        total_amperage = total_va / 240

        return {
            "lighting_va": lighting_va,
            "small_appliance_va": small_appliance_va,
            "laundry_va": laundry_va,
            "appliance_va": appliance_va,
            "total_va": total_va,
            "total_amperage": total_amperage,
        }

    def _plan_circuits(self, sqft: float, fixture_counts: Dict, load_calc: Dict) -> List[Dict]:
        """Plan circuits based on load and fixtures."""
        circuits = []

        # General lighting circuits (15A, max 1440 VA per circuit)
        lighting_va = load_calc["lighting_va"]
        lighting_circuits = max(1, int(lighting_va / 1440) + 1)

        for i in range(lighting_circuits):
            circuits.append({
                "type": "lighting",
                "amperage": 15,
                "wire_size": "14 AWG",
                "description": f"General lighting {i+1}",
            })

        # Small appliance circuits (20A, 2 required minimum)
        for i in range(2):
            circuits.append({
                "type": "small_appliance",
                "amperage": 20,
                "wire_size": "12 AWG",
                "description": f"Small appliance {i+1}",
            })

        # Laundry circuit (20A)
        circuits.append({
            "type": "laundry",
            "amperage": 20,
            "wire_size": "12 AWG",
            "description": "Laundry",
        }

        # Bathroom circuit (20A, dedicated)
        if fixture_counts.get("receptacles", 0) > 0:
            circuits.append({
                "type": "bathroom",
                "amperage": 20,
                "wire_size": "12 AWG",
                "description": "Bathroom (dedicated)",
            })

        # Receptacle circuits (20A, 1 per 600 sq ft)
        receptacle_circuits = max(1, int(sqft / 600))
        for i in range(receptacle_circuits):
            circuits.append({
                "type": "receptacle",
                "amperage": 20,
                "wire_size": "12 AWG",
                "description": f"General receptacles {i+1}",
            })

        return circuits

    def _calculate_wire(self, materials: List[MaterialItem], circuits: List[Dict], sqft: float):
        """Calculate wire quantities."""
        # Average circuit length (assumes central panel)
        avg_length = max(50, sqft / 20)  # feet per circuit

        # Group by wire size
        wire_counts = {}
        for circuit in circuits:
            size = circuit["wire_size"]
            if size not in wire_counts:
                wire_counts[size] = 0
            wire_counts[size] += 1

        # Calculate total feet per size
        for size, count in wire_counts.items():
            # Each circuit needs hot + neutral (2 conductors)
            total_feet = avg_length * count * 2
            total_with_waste = self.apply_waste_factor(total_feet)

            # Map to pricing key
            pricing_key = f"{size.split()[0]} AWG Romex"
            if "10" in size:
                pricing_key = "10 AWG Romex"
            elif "8" in size or "6" in size:
                pricing_key = f"{size.split()[0]} AWG THHN"

            unit_cost = self.WIRE_PRICING.get(pricing_key, 1.00)

            materials.append(MaterialItem(
                name=f"{size} Wire",
                quantity=round(total_with_waste, 0),
                unit="ft",
                unit_cost=unit_cost,
                category="wire",
                description=f"For {count} circuits",
            ))

    def _calculate_devices(self, materials: List[MaterialItem], fixture_counts: Dict, circuits: List[Dict]):
        """Calculate device quantities."""
        # Receptacles (1 per 12 ft of wall space per NEC)
        receptacle_count = fixture_counts.get("receptacles", max(4, len(circuits) * 6))
        materials.append(MaterialItem(
            name="Duplex Receptacle (15A)",
            quantity=receptacle_count,
            unit="each",
            unit_cost=3.50,
            category="fixtures",
        ))

        materials.append(MaterialItem(
            name="Receptacle Cover Plate",
            quantity=receptacle_count,
            unit="each",
            unit_cost=1.00,
            category="fixtures",
        ))

        # Switches
        switch_count = fixture_counts.get("switches", max(4, receptacle_count // 2))
        materials.append(MaterialItem(
            name="Single Pole Switch",
            quantity=switch_count,
            unit="each",
            unit_cost=2.50,
            category="fixtures",
        ))

        materials.append(MaterialItem(
            name="Switch Cover Plate",
            quantity=switch_count,
            unit="each",
            unit_cost=1.00,
            category="fixtures",
        ))

        # Light fixtures
        light_count = fixture_counts.get("lights", max(4, len(circuits)))
        materials.append(MaterialItem(
            name="Ceiling Box (octagon)",
            quantity=light_count,
            unit="each",
            unit_cost=3.50,
            category="fixtures",
        ))

    def _calculate_panel(self, materials: List[MaterialItem], circuits: List[Dict], panel_size: int):
        """Calculate panel and breaker requirements."""
        # Main panel
        materials.append(MaterialItem(
            name=f"{panel_size}A Main Breaker Panel",
            quantity=1,
            unit="each",
            unit_cost=250.00,
            category="fixtures",
        ))

        # Breakers
        breaker_counts = {}
        for circuit in circuits:
            amp = circuit["amperage"]
            if amp not in breaker_counts:
                breaker_counts[amp] = 0
            breaker_counts[amp] += 1

        for amp, count in breaker_counts.items():
            materials.append(MaterialItem(
                name=f"{amp}A Single Pole Breaker",
                quantity=count,
                unit="each",
                unit_cost=12.00 if amp <= 20 else 25.00,
                category="fixtures",
            ))

    def _calculate_conduit_and_boxes(self, materials: List[MaterialItem], circuits: List[Dict], sqft: float):
        """Calculate conduit and junction boxes."""
        # Device boxes (already counted with devices)
        device_count = len([c for c in circuits if c["type"] in ["receptacle", "lighting"]])

        materials.append(MaterialItem(
            name="Single Gang Device Box",
            quantity=device_count,
            unit="each",
            unit_cost=2.50,
            category="rough_in",
        ))

        # Cable staples (1 per 4-6 feet of cable)
        estimated_cable_length = sqft * 1.5  # Rough estimate
        staple_count = int(estimated_cable_length / 5)
        materials.append(MaterialItem(
            name="Cable Staples (NM)",
            quantity=staple_count,
            unit="each",
            unit_cost=0.10,
            category="supports",
        ))

        # Wire nuts
        materials.append(MaterialItem(
            name="Wire Nuts (assorted)",
            quantity=50,
            unit="each",
            unit_cost=0.15,
            category="rough_in",
        ))

    def _calculate_labor(self, labor_tasks: List[LaborTask], circuits: List[Dict], sqft: float, labor_rate: float):
        """Calculate labor hours."""
        # Rough-in labor (varies by home complexity)
        rough_in_hours = max(8, sqft / 150)
        labor_tasks.append(LaborTask(
            task="Panel installation and rough-in wiring",
            hours_low=rough_in_hours * 0.8,
            hours_high=rough_in_hours * 1.2,
            skill_level="journeyman",
        ))

        # Device installation
        device_count = len(circuits) * 6  # Approximate
        labor_tasks.append(LaborTask(
            task="Device installation (receptacles, switches, fixtures)",
            hours_low=device_count * 0.25,
            hours_high=device_count * 0.4,
            skill_level="journeyman",
        ))

        # Testing and trim out
        labor_tasks.append(LaborTask(
            task="Testing, labeling, and trim out",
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
