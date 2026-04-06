#!/usr/bin/env python3
"""
Blueprint Vision Agent - Enterprise Grade

Main orchestrator for AI-powered blueprint analysis.
Handles multi-channel input, AI processing, trade calculations, and output generation.
"""

import asyncio
import base64
import json
import logging
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, BinaryIO, Union

from .model_router import ModelRouter, VisionProvider, ProviderUnavailableError
from .preprocessors import BlueprintPreprocessor, ProcessedImage
from .calculators import get_trade_calculator, CalculationResult
from .exporters import PDFReportGenerator

logger = logging.getLogger("botwave.vision_agent")


@dataclass
class AnalysisJob:
    """Represents a blueprint analysis job."""
    job_id: str
    tenant_id: str
    trade_type: str
    status: str = "pending"  # pending, processing, complete, failed
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    input_filename: str = ""
    result: Optional[Dict] = None
    error_message: Optional[str] = None
    metadata: Dict = field(default_factory=dict)


@dataclass
class AnalysisResult:
    """Complete analysis result."""
    job_id: str
    trade_type: str
    project_info: Dict[str, Any]
    materials: List[Dict]
    labor_tasks: List[Dict]
    costs: Dict[str, float]
    confidence: str
    warnings: List[str]
    notes: List[str]
    ai_analysis: str
    ocr_text: Optional[str] = None
    scale_detected: Optional[str] = None
    processing_time: float = 0.0


class BlueprintVisionAgent:
    """
    Enterprise-grade blueprint analysis agent.

    Features:
    - Multi-provider AI with failover
    - Trade-specific material calculations
    - Professional PDF report generation
    - Async job processing
    - Tenant isolation

    Usage:
        agent = BlueprintVisionAgent()

        # Submit analysis job
        job_id = await agent.submit_analysis(
            image_data=blueprint_bytes,
            trade_type="plumbing",
            tenant_id="t_abc123"
        )

        # Get results
        result = await agent.get_result(job_id)
    """

    # Trade-specific system prompts
    TRADE_PROMPTS = {
        "plumbing": """You are an expert plumbing estimator analyzing construction blueprints.

Analyze this blueprint and extract:
1. Room dimensions and ceiling heights
2. Plumbing fixtures (water closets, lavatories, sinks, showers, tubs)
3. Water heater locations
4. Pipe routes and lengths
5. Vent stack locations

Provide specific counts and locations for all fixtures.

Respond in JSON format with:
- rooms: list of rooms with dimensions
- fixtures: list of fixtures with type, count, location
- dimensions: extracted dimension callouts
- notes: any clarifications needed""",

        "electrical": """You are an expert electrical estimator analyzing construction blueprints.

Analyze this blueprint and extract:
1. Room dimensions and ceiling heights
2. Lighting fixture locations and types
3. Receptacle outlet locations
4. Switch locations
5. Panel location
6. Circuit routing

Provide specific counts and locations for all electrical devices.

Respond in JSON format with:
- rooms: list of rooms with dimensions
- fixtures: list of electrical devices with type, count, location
- dimensions: extracted dimension callouts
- notes: any clarifications needed""",

        "hvac": """You are an HVAC estimator analyzing construction blueprints.

Analyze this blueprint and extract:
1. Room dimensions and ceiling heights
2. Ductwork routing
3. Equipment locations (furnace, AC, air handler)
4. Vent locations
5. Thermostat locations

Provide specific information for HVAC system design.

Respond in JSON format with:
- rooms: list of rooms with dimensions and ceiling heights
- fixtures: list of HVAC components
- square_footage: total conditioned area
- notes: any clarifications needed""",

        "roofing": """You are a roofing estimator analyzing construction plans.

Analyze this blueprint and extract:
1. Roof dimensions and square footage
2. Roof pitch/slope
3. Eaves and ridge lengths
4. Roof penetrations (vents, chimneys, skylights)
5. Valley locations

Provide measurements for roofing material calculation.

Respond in JSON format with:
- roof_area: estimated roof surface area
- pitch: detected roof pitch
- eaves_length: total eaves linear footage
- fixtures: list of roof penetrations
- dimensions: extracted measurements
- notes: any clarifications needed""",

        "general": """You are a construction estimator analyzing blueprints.

Analyze this blueprint and extract:
1. Room dimensions and layout
2. Wall locations and lengths
3. Ceiling heights
4. Floor areas
5. Special features or notes

Provide information for general construction estimation.

Respond in JSON format with:
- rooms: list of rooms with dimensions
- total_square_footage: calculated area
- fixtures: any special features detected
- dimensions: extracted measurements
- notes: any clarifications needed""",
    }

    def __init__(
        self,
        model_router: Optional[ModelRouter] = None,
        preprocessor: Optional[BlueprintPreprocessor] = None,
        output_dir: Optional[Path] = None,
    ):
        """
        Initialize the Blueprint Vision Agent.

        Args:
            model_router: Custom model router (uses default if None)
            preprocessor: Custom preprocessor (uses default if None)
            output_dir: Directory for output files
        """
        self.model_router = model_router or ModelRouter()
        self.preprocessor = preprocessor or BlueprintPreprocessor()
        self.output_dir = output_dir or Path("/tmp/blueprint_analyses")
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # In-memory job store (replace with Redis/DB in production)
        self._jobs: Dict[str, AnalysisJob] = {}

        logger.info("BlueprintVisionAgent initialized")

    async def analyze_blueprint(
        self,
        image_data: bytes,
        trade_type: str,
        tenant_id: str,
        filename: str = "blueprint.jpg",
        preferred_provider: Optional[VisionProvider] = None,
    ) -> AnalysisResult:
        """
        Analyze a blueprint image synchronously.

        For async processing, use submit_analysis() instead.

        Args:
            image_data: Raw image bytes
            trade_type: plumbing, electrical, hvac, roofing, general
            tenant_id: Tenant identifier
            filename: Original filename
            preferred_provider: Specific AI provider to use

        Returns:
            AnalysisResult with materials and calculations
        """
        job_id = await self.submit_analysis(
            image_data=image_data,
            trade_type=trade_type,
            tenant_id=tenant_id,
            filename=filename,
        )

        # Process immediately (blocking)
        await self._process_job(job_id, image_data, preferred_provider)

        # Get result
        return await self.get_result(job_id)

    async def submit_analysis(
        self,
        image_data: bytes,
        trade_type: str,
        tenant_id: str,
        filename: str = "blueprint.jpg",
        metadata: Optional[Dict] = None,
    ) -> str:
        """
        Submit a blueprint for async analysis.

        Args:
            image_data: Raw image bytes
            trade_type: Trade type
            tenant_id: Tenant identifier
            filename: Original filename
            metadata: Additional job metadata

        Returns:
            Job ID for tracking
        """
        job_id = f"bp_{uuid.uuid4().hex[:12]}"

        job = AnalysisJob(
            job_id=job_id,
            tenant_id=tenant_id,
            trade_type=trade_type,
            input_filename=filename,
            metadata=metadata or {},
        )

        self._jobs[job_id] = job

        # Save image for processing
        job_dir = self.output_dir / job_id
        job_dir.mkdir(exist_ok=True)

        image_path = job_dir / "input"
        if filename.lower().endswith('.pdf'):
            image_path = image_path.with_suffix('.pdf')
        else:
            image_path = image_path.with_suffix('.jpg')

        image_path.write_bytes(image_data)

        logger.info(f"Job {job_id} submitted for {trade_type} analysis")

        return job_id

    async def process_job(
        self,
        job_id: str,
        preferred_provider: Optional[VisionProvider] = None,
    ) -> AnalysisResult:
        """
        Process a submitted job.

        Args:
            job_id: Job identifier
            preferred_provider: Specific AI provider

        Returns:
            AnalysisResult
        """
        job = self._jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        # Load image
        job_dir = self.output_dir / job_id
        image_files = list(job_dir.glob("input.*"))
        if not image_files:
            raise ValueError(f"No input image found for job {job_id}")

        image_data = image_files[0].read_bytes()

        # Process
        await self._process_job(job_id, image_data, preferred_provider)

        return await self.get_result(job_id)

    async def _process_job(
        self,
        job_id: str,
        image_data: bytes,
        preferred_provider: Optional[VisionProvider],
    ):
        """Internal processing logic."""
        job = self._jobs[job_id]
        job.status = "processing"
        job.started_at = datetime.utcnow()

        start_time = time.time()

        try:
            # Step 1: Preprocess image
            logger.info(f"Job {job_id}: Preprocessing image...")
            processed = await self.preprocessor.process(
                image_data=image_data,
                filename=job.input_filename,
                extract_ocr=True,
                detect_scale=True,
            )

            # Step 2: AI Vision Analysis
            logger.info(f"Job {job_id}: Running AI analysis...")
            system_prompt = self.TRADE_PROMPTS.get(
                job.trade_type,
                self.TRADE_PROMPTS["general"]
            )

            ai_result = await self.model_router.vision_analyze(
                image_b64=processed.base64,
                prompt="Analyze this construction blueprint and provide structured output.",
                system_prompt=system_prompt,
                preferred_provider=preferred_provider,
            )

            # Step 3: Parse AI response
            logger.info(f"Job {job_id}: Parsing results...")
            parsed = self._parse_ai_response(ai_result["content"])

            # Step 4: Trade-specific calculations
            logger.info(f"Job {job_id}: Calculating materials...")
            calculator = get_trade_calculator(job.trade_type)

            calc_result = calculator.calculate(
                sqft=parsed.get("square_footage", parsed.get("total_square_footage", 1000)),
                fixtures=parsed.get("fixtures", []),
                dimensions=processed.dimensions or parsed.get("dimensions", []),
                labor_rate=75.0,  # Should come from tenant config
            )

            # Step 5: Build result
            processing_time = time.time() - start_time

            result = AnalysisResult(
                job_id=job_id,
                trade_type=job.trade_type,
                project_info={
                    "filename": job.input_filename,
                    "square_footage": parsed.get("square_footage", parsed.get("total_square_footage", 1000)),
                    "rooms": parsed.get("rooms", []),
                    "scale_detected": processed.scale_detected,
                },
                materials=[m.__dict__ for m in calc_result.materials],
                labor_tasks=[l.__dict__ for l in calc_result.labor_tasks],
                costs={
                    "materials": calc_result.material_cost,
                    "labor_low": calc_result.labor_cost_low,
                    "labor_high": calc_result.labor_cost_high,
                    "total_low": calc_result.total_cost_low,
                    "total_high": calc_result.total_cost_high,
                },
                confidence=calc_result.confidence,
                warnings=calc_result.warnings,
                notes=calc_result.notes + [f"AI provider: {ai_result.get('provider', 'unknown')}"],
                ai_analysis=ai_result["content"],
                ocr_text=processed.ocr_text,
                scale_detected=processed.scale_detected,
                processing_time=processing_time,
            )

            # Save result
            job.result = result.__dict__
            job.status = "complete"
            job.completed_at = datetime.utcnow()

            logger.info(f"Job {job_id} completed in {processing_time:.1f}s")

        except Exception as e:
            logger.error(f"Job {job_id} failed: {e}")
            job.status = "failed"
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
            raise

    def _parse_ai_response(self, content: str) -> Dict:
        """Parse JSON from AI response."""
        # Try to extract JSON from markdown code blocks
        if "```json" in content:
            json_str = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            json_str = content.split("```")[1].split("```")[0].strip()
        else:
            json_str = content

        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            # Return empty structure if parsing fails
            logger.warning("Failed to parse AI response as JSON")
            return {
                "rooms": [],
                "fixtures": [],
                "dimensions": [],
                "square_footage": 1000,
            }

    async def get_result(self, job_id: str) -> AnalysisResult:
        """
        Get analysis result for a job.

        Args:
            job_id: Job identifier

        Returns:
            AnalysisResult

        Raises:
            ValueError: If job not found
            RuntimeError: If job failed
        """
        job = self._jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        if job.status == "failed":
            raise RuntimeError(f"Job {job_id} failed: {job.error_message}")

        if job.status != "complete":
            raise RuntimeError(f"Job {job_id} not complete (status: {job.status})")

        return AnalysisResult(**job.result)

    async def get_job_status(self, job_id: str) -> Dict:
        """Get current job status."""
        job = self._jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        return {
            "job_id": job.job_id,
            "status": job.status,
            "created_at": job.created_at.isoformat(),
            "started_at": job.started_at.isoformat() if job.started_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            "error": job.error_message,
        }

    def generate_pdf_report(
        self,
        result: AnalysisResult,
        tenant_name: str = "",
        output_path: Optional[Path] = None,
    ) -> Path:
        """
        Generate professional PDF report.

        Args:
            result: Analysis result
            tenant_name: Company name for report
            output_path: Custom output path

        Returns:
            Path to generated PDF
        """
        if output_path is None:
            output_path = self.output_dir / result.job_id / "report.pdf"

        generator = PDFReportGenerator()
        generator.generate(
            result=result,
            tenant_name=tenant_name,
            output_path=output_path,
        )

        return output_path

    def get_supported_trades(self) -> List[str]:
        """Get list of supported trade types."""
        return list(self.TRADE_PROMPTS.keys())

    def get_health_status(self) -> Dict:
        """Get AI provider health status."""
        return self.model_router.get_health_status()
