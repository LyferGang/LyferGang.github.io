#!/usr/bin/env python3
"""
Base Trade Calculator

Abstract base class for all trade calculators.
Provides common functionality for material quantification and cost calculation.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from decimal import Decimal, ROUND_UP


@dataclass
class MaterialItem:
    """A single material item in a takeoff."""
    name: str
    quantity: float
    unit: str
    unit_cost: float = 0.0
    category: str = "general"
    description: str = ""
    part_number: str = ""
    supplier: str = ""

    @property
    def total_cost(self) -> float:
        return self.quantity * self.unit_cost


@dataclass
class LaborTask:
    """A labor task with time estimates."""
    task: str
    hours_low: float
    hours_high: float
    skill_level: str = "journeyman"  # apprentice, journeyman, master
    description: str = ""
    prerequisites: List[str] = field(default_factory=list)

    @property
    def hours_avg(self) -> float:
        return (self.hours_low + self.hours_high) / 2


@dataclass
class CalculationResult:
    """Result of a trade calculation."""
    trade_type: str
    materials: List[MaterialItem] = field(default_factory=list)
    labor_tasks: List[LaborTask] = field(default_factory=list)
    waste_factor: float = 1.15
    notes: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    confidence: str = "medium"  # low, medium, high

    # Cost breakdown
    material_cost: float = 0.0
    labor_cost_low: float = 0.0
    labor_cost_high: float = 0.0
    total_cost_low: float = 0.0
    total_cost_high: float = 0.0

    def __post_init__(self):
        if self.materials:
            self._calculate_costs()

    def _calculate_costs(self):
        """Calculate total costs."""
        # Materials with waste factor
        self.material_cost = sum(m.total_cost for m in self.materials) * self.waste_factor

        # Labor
        self.labor_cost_low = sum(t.hours_low for t in self.labor_tasks)
        self.labor_cost_high = sum(t.hours_high for t in self.labor_tasks)

        # Totals
        self.total_cost_low = self.material_cost + self.labor_cost_low
        self.total_cost_high = self.material_cost + self.labor_cost_high

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "trade_type": self.trade_type,
            "materials": [
                {
                    "name": m.name,
                    "quantity": round(m.quantity, 2),
                    "unit": m.unit,
                    "unit_cost": round(m.unit_cost, 2),
                    "total_cost": round(m.total_cost, 2),
                    "category": m.category,
                }
                for m in self.materials
            ],
            "labor_tasks": [
                {
                    "task": t.task,
                    "hours_low": t.hours_low,
                    "hours_high": t.hours_high,
                    "skill_level": t.skill_level,
                }
                for t in self.labor_tasks
            ],
            "costs": {
                "materials": round(self.material_cost, 2),
                "labor_low": round(self.labor_cost_low, 2),
                "labor_high": round(self.labor_cost_high, 2),
                "total_low": round(self.total_cost_low, 2),
                "total_high": round(self.total_cost_high, 2),
            },
            "waste_factor": self.waste_factor,
            "confidence": self.confidence,
            "notes": self.notes,
            "warnings": self.warnings,
        }


class BaseTradeCalculator(ABC):
    """
    Abstract base class for trade-specific calculators.

    All trade calculators must implement:
    - calculate_materials: Convert blueprint data to material list
    - calculate_labor: Estimate labor hours
    - get_waste_factor: Trade-specific waste factor
    """

    TRADE_NAME: str = ""
    DEFAULT_WASTE_FACTOR: float = 1.15

    # Standard material categories
    CATEGORIES = [
        "pipe",
        "fittings",
        "fixtures",
        "wire",
        "conduit",
        "fasteners",
        "supports",
        "insulation",
        "rough_in",
        "finish",
        "testing",
    ]

    def __init__(self):
        if not self.TRADE_NAME:
            raise ValueError(f"{self.__class__.__name__} must define TRADE_NAME")

    @abstractmethod
    def calculate(
        self,
        sqft: float,
        fixtures: List[Dict[str, Any]],
        dimensions: List[Dict[str, Any]],
        labor_rate: float = 75.0,
        **kwargs
    ) -> CalculationResult:
        """
        Main calculation method.

        Args:
            sqft: Total square footage
            fixtures: List of fixtures/systems detected
            dimensions: List of extracted dimensions
            labor_rate: Hourly labor rate
            **kwargs: Trade-specific parameters

        Returns:
            CalculationResult with materials and labor
        """
        pass

    def apply_waste_factor(self, quantity: float, factor: Optional[float] = None) -> float:
        """Apply waste factor to quantity."""
        factor = factor or self.DEFAULT_WASTE_FACTOR
        return float(Decimal(str(quantity)) * Decimal(str(factor)).quantize(Decimal('0.01'), rounding=ROUND_UP))

    def round_up(self, value: float, precision: int = 2) -> float:
        """Round up to precision."""
        multiplier = 10 ** precision
        return float(int(value * multiplier + 0.9999)) / multiplier

    def standard_lengths(self, total_feet: float, available_lengths: List[float] = None) -> Dict[float, int]:
        """
        Calculate optimal pipe/wire lengths.

        Args:
            total_feet: Total footage needed
            available_lengths: List of standard lengths (e.g., [10, 20])

        Returns:
            Dict of {length: count}
        """
        if available_lengths is None:
            available_lengths = [10, 20]  # Common pipe lengths

        # Sort by length descending
        available_lengths = sorted(available_lengths, reverse=True)

        result = {}
        remaining = total_feet

        for length in available_lengths:
            if remaining >= length:
                count = int(remaining // length)
                if count > 0:
                    result[length] = count
                    remaining -= count * length

        # Handle remainder
        if remaining > 0:
            smallest = available_lengths[-1]
            result[smallest] = result.get(smallest, 0) + 1

        return result
