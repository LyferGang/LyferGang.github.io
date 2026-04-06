#!/usr/bin/env python3
"""
Blueprint Vision Agent API Server

FastAPI server for blueprint analysis endpoints.
Provides RESTful API for uploading blueprints and retrieving takeoff results.
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks, Form
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
import uvicorn

from .vision_agent import BlueprintVisionAgent, AnalysisResult
from .model_router import VisionProvider

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("botwave.api")

# Global agent instance
agent: Optional[BlueprintVisionAgent] = None


class AnalysisRequest(BaseModel):
    """Request model for blueprint analysis."""
    trade_type: str = Field(..., description="Trade type: plumbing, electrical, hvac, roofing, general")
    tenant_id: str = Field(..., description="Tenant identifier")
    project_name: Optional[str] = Field(None, description="Optional project name")
    preferred_provider: Optional[str] = Field(None, description="Preferred AI provider")


class AnalysisResponse(BaseModel):
    """Response model for analysis submission."""
    job_id: str
    status: str
    message: str


class AnalysisStatusResponse(BaseModel):
    """Response model for job status."""
    job_id: str
    status: str
    created_at: str
    started_at: Optional[str]
    completed_at: Optional[str]
    error: Optional[str]


class AnalysisResultResponse(BaseModel):
    """Response model for analysis results."""
    job_id: str
    trade_type: str
    status: str
    project_info: dict
    materials: list
    labor_tasks: list
    costs: dict
    confidence: str
    processing_time: float
    warnings: list
    notes: list


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan."""
    global agent
    logger.info("Starting Blueprint Vision Agent API...")
    agent = BlueprintVisionAgent()
    yield
    logger.info("Shutting down...")


# Create FastAPI app
app = FastAPI(
    title="Botwave Blueprint Vision API",
    description="AI-powered blueprint analysis for construction takeoffs",
    version="1.0.0",
    lifespan=lifespan,
)


@app.post("/analyze", response_model=AnalysisResponse)
async def submit_analysis(
    background_tasks: BackgroundTasks,
    trade_type: str = Form(...),
    tenant_id: str = Form(...),
    project_name: Optional[str] = Form(None),
    preferred_provider: Optional[str] = Form(None),
    file: UploadFile = File(...),
):
    """
    Submit a blueprint for analysis.

    - **trade_type**: One of plumbing, electrical, hvac, roofing, general
    - **tenant_id**: Your tenant identifier
    - **project_name**: Optional project name
    - **file**: Blueprint image or PDF
    - **preferred_provider**: Optional AI provider preference
    """
    if agent is None:
        raise HTTPException(status_code=503, detail="Service unavailable")

    # Validate trade type
    supported = agent.get_supported_trades()
    if trade_type not in supported:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid trade_type. Supported: {', '.join(supported)}"
        )

    # Validate file
    allowed_types = ['image/jpeg', 'image/png', 'image/tiff', 'application/pdf']
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(allowed_types)}"
        )

    try:
        # Read file
        contents = await file.read()

        # Parse preferred provider
        provider = None
        if preferred_provider:
            try:
                provider = VisionProvider(preferred_provider.lower())
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid provider. Use: ollama, openrouter, groq, github, anthropic"
                )

        # Submit job
        job_id = await agent.submit_analysis(
            image_data=contents,
            trade_type=trade_type,
            tenant_id=tenant_id,
            filename=file.filename,
            metadata={"project_name": project_name},
        )

        # Process in background
        background_tasks.add_task(agent.process_job, job_id, provider)

        return AnalysisResponse(
            job_id=job_id,
            status="processing",
            message="Analysis started. Check status endpoint for progress.",
        )

    except Exception as e:
        logger.error(f"Analysis submission failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/status/{job_id}", response_model=AnalysisStatusResponse)
async def get_status(job_id: str):
    """Get the status of an analysis job."""
    if agent is None:
        raise HTTPException(status_code=503, detail="Service unavailable")

    try:
        status = await agent.get_job_status(job_id)
        return AnalysisStatusResponse(**status)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.get("/result/{job_id}", response_model=AnalysisResultResponse)
async def get_result(job_id: str):
    """Get the complete results of an analysis job."""
    if agent is None:
        raise HTTPException(status_code=503, detail="Service unavailable")

    try:
        result = await agent.get_result(job_id)
        return AnalysisResultResponse(
            job_id=result.job_id,
            trade_type=result.trade_type,
            status="complete",
            project_info=result.project_info,
            materials=result.materials,
            labor_tasks=result.labor_tasks,
            costs=result.costs,
            confidence=result.confidence,
            processing_time=result.processing_time,
            warnings=result.warnings,
            notes=result.notes,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/report/{job_id}")
async def get_report(job_id: str, tenant_name: Optional[str] = None):
    """Download the PDF report for a completed analysis."""
    if agent is None:
        raise HTTPException(status_code=503, detail="Service unavailable")

    try:
        result = await agent.get_result(job_id)
        output_path = Path(f"/tmp/blueprint_analyses/{job_id}/report.pdf")
        agent.generate_pdf_report(result, tenant_name or "", output_path)

        if not output_path.exists():
            raise HTTPException(status_code=500, detail="Failed to generate report")

        return FileResponse(
            path=output_path,
            filename=f"blueprint_report_{job_id}.pdf",
            media_type="application/pdf",
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    if agent is None:
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "message": "Agent not initialized"}
        )

    health = agent.get_health_status()
    return {
        "status": "healthy",
        "providers": health,
    }


@app.get("/trades")
async def get_trades():
    """Get list of supported trade types."""
    if agent is None:
        raise HTTPException(status_code=503, detail="Service unavailable")

    return {
        "trades": agent.get_supported_trades(),
    }


def start_server(host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """Start the API server."""
    uvicorn.run(
        "src.agents.blueprint_vision.api_server:app",
        host=host,
        port=port,
        reload=reload,
    )


if __name__ == "__main__":
    start_server()
