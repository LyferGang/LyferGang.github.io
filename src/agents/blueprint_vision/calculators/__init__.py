"""
Trade Calculators for Blueprint Vision Agent

Industry-standard material quantification for construction trades.
"""

from .base import BaseTradeCalculator, CalculationResult, MaterialItem, LaborTask
from .plumbing import PlumbingCalculator
from .electrical import ElectricalCalculator
from .hvac import HVACCalculator
from .roofing import RoofingCalculator
from .general import GeneralContractorCalculator

TRADE_CALCULATORS = {
    "plumbing": PlumbingCalculator,
    "electrical": ElectricalCalculator,
    "hvac": HVACCalculator,
    "roofing": RoofingCalculator,
    "general": GeneralContractorCalculator,
}


def get_trade_calculator(trade_type: str) -> BaseTradeCalculator:
    """
    Factory function for trade calculators.

    Args:
        trade_type: One of plumbing, electrical, hvac, roofing, general

    Returns:
        Configured calculator instance

    Raises:
        ValueError: If trade_type is not supported
    """
    calculator_class = TRADE_CALCULATORS.get(trade_type.lower())
    if not calculator_class:
        raise ValueError(
            f"Unknown trade type: {trade_type}. "
            f"Supported: {', '.join(TRADE_CALCULATORS.keys())}"
        )
    return calculator_class()


__all__ = [
    "BaseTradeCalculator",
    "CalculationResult",
    "MaterialItem",
    "LaborTask",
    "PlumbingCalculator",
    "ElectricalCalculator",
    "HVACCalculator",
    "RoofingCalculator",
    "GeneralContractorCalculator",
    "get_trade_calculator",
    "TRADE_CALCULATORS",
]
