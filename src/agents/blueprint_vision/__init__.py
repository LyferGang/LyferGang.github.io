"""
Botwave Blueprint Vision Agent - Enterprise Grade

AI-powered blueprint reading and takeoff generation for trade contractors.
Supports multi-provider AI with intelligent failover.

Usage:
    from src.agents.blueprint_vision import BlueprintVisionAgent

    agent = BlueprintVisionAgent()
    result = await agent.analyze_blueprint(
        image_data=blueprint_bytes,
        trade_type="plumbing",
        tenant_id="t_abc123"
    )
"""

from .vision_agent import BlueprintVisionAgent
from .model_router import ModelRouter, VisionProvider
from .preprocessors import BlueprintPreprocessor
from .calculators import get_trade_calculator
from .exporters import PDFReportGenerator

__version__ = "1.0.0"
__all__ = [
    "BlueprintVisionAgent",
    "ModelRouter",
    "VisionProvider",
    "BlueprintPreprocessor",
    "get_trade_calculator",
    "PDFReportGenerator",
]
