"""
FastAPI main application for AI Presentation Generator.
"""
import asyncio
import uuid
from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse as FastAPIStreamingResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from ..core.config import settings, validate_api_keys
from ..models.presentation import (
    PresentationRequest, 
    Presentation, 
    PresentationMetadata, 
    PresentationStatus,
    StreamingResponse,
    EvaluationMetrics
)
from ..agents.workflow import presentation_workflow
from ..services.presentation_service import PresentationService
from ..services.evaluation_service import EvaluationService
from ..utils.logging import setup_logging


# Global services
presentation_service: Optional[PresentationService] = None
evaluation_service: Optional[EvaluationService] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    global presentation_service, evaluation_service
    
    # Startup
    setup_logging()
    validate_api_keys()
    
    # Initialize services
    presentation_service = PresentationService()
    evaluation_service = EvaluationService()
    
    # Initialize database
    await presentation_service.initialize()
    
    print(f"🚀 {settings.app_name} v{settings.app_version} started successfully!")
    
    yield
    
    # Shutdown
    if presentation_service:
        await presentation_service.cleanup()
    print("👋 Application shutdown complete")


# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-powered presentation generator with multi-agent orchestration",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="frontend"), name="static")


def get_presentation_service() -> PresentationService:
    """Dependency to get presentation service."""
    if presentation_service is None:
        raise HTTPException(status_code=500, detail="Presentation service not initialized")
    return presentation_service


def get_evaluation_service() -> EvaluationService:
    """Dependency to get evaluation service."""
    if evaluation_service is None:
        raise HTTPException(status_code=500, detail="Evaluation service not initialized")
    return evaluation_service


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "docs": "/docs",
        "health": "/health"
    }


# Frontend route
@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    """Serve the frontend application."""
    try:
        with open("frontend/index.html", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return HTMLResponse("""
        <html>
            <head><title>AI Presentation Generator</title></head>
            <body>
                <h1>AI Presentation Generator</h1>
                <p>Frontend not found. Please check the frontend directory.</p>
                <p><a href="/docs">Go to API Documentation</a></p>
            </body>
        </html>
        """)

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": "2025-07-31T17:50:00Z",
        "version": settings.app_version
    }


@app.post(f"{settings.api_prefix}/presentations", response_model=PresentationMetadata)
async def create_presentation(
    request: PresentationRequest,
    background_tasks: BackgroundTasks,
    service: PresentationService = Depends(get_presentation_service)
):
    """Create a new presentation."""
    try:
        # Generate unique presentation ID
        presentation_id = str(uuid.uuid4())
        
        # Create presentation metadata
        metadata = await service.create_presentation_metadata(presentation_id, request)
        
        # Start background generation
        background_tasks.add_task(
            service.generate_presentation_background,
            presentation_id,
            request
        )
        
        return metadata
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create presentation: {str(e)}")


@app.get(f"{settings.api_prefix}/presentations/{{presentation_id}}", response_model=Presentation)
async def get_presentation(
    presentation_id: str,
    service: PresentationService = Depends(get_presentation_service)
):
    """Get a presentation by ID."""
    try:
        presentation = await service.get_presentation(presentation_id)
        if not presentation:
            raise HTTPException(status_code=404, detail="Presentation not found")
        return presentation
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get presentation: {str(e)}")


@app.get(f"{settings.api_prefix}/presentations/{{presentation_id}}/status")
async def get_presentation_status(
    presentation_id: str,
    service: PresentationService = Depends(get_presentation_service)
):
    """Get presentation generation status."""
    try:
        status = await service.get_presentation_status(presentation_id)
        if not status:
            raise HTTPException(status_code=404, detail="Presentation not found")
        return status
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")


@app.get(f"{settings.api_prefix}/presentations/{{presentation_id}}/stream")
async def stream_presentation_generation(
    presentation_id: str,
    service: PresentationService = Depends(get_presentation_service)
):
    """Stream presentation generation progress."""
    try:
        # Check if presentation exists
        metadata = await service.get_presentation_metadata(presentation_id)
        if not metadata:
            raise HTTPException(status_code=404, detail="Presentation not found")
        
        # Create streaming response
        async def generate_stream():
            async for update in service.stream_presentation_generation(presentation_id):
                yield f"data: {update.json()}\n\n"
        
        return FastAPIStreamingResponse(
            generate_stream(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Content-Type": "text/event-stream"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to stream: {str(e)}")


@app.post(f"{settings.api_prefix}/presentations/{{presentation_id}}/regenerate")
async def regenerate_presentation(
    presentation_id: str,
    background_tasks: BackgroundTasks,
    service: PresentationService = Depends(get_presentation_service)
):
    """Regenerate a presentation."""
    try:
        # Get existing presentation
        presentation = await service.get_presentation(presentation_id)
        if not presentation:
            raise HTTPException(status_code=404, detail="Presentation not found")
        
        # Start regeneration
        background_tasks.add_task(
            service.regenerate_presentation_background,
            presentation_id
        )
        
        return {"message": "Regeneration started", "presentation_id": presentation_id}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to regenerate: {str(e)}")


@app.get(f"{settings.api_prefix}/presentations", response_model=List[PresentationMetadata])
async def list_presentations(
    skip: int = 0,
    limit: int = 10,
    service: PresentationService = Depends(get_presentation_service)
):
    """List all presentations."""
    try:
        presentations = await service.list_presentations(skip=skip, limit=limit)
        return presentations
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list presentations: {str(e)}")


@app.delete(f"{settings.api_prefix}/presentations/{{presentation_id}}")
async def delete_presentation(
    presentation_id: str,
    service: PresentationService = Depends(get_presentation_service)
):
    """Delete a presentation."""
    try:
        success = await service.delete_presentation(presentation_id)
        if not success:
            raise HTTPException(status_code=404, detail="Presentation not found")
        
        return {"message": "Presentation deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete presentation: {str(e)}")


@app.post(f"{settings.api_prefix}/presentations/{{presentation_id}}/evaluate", response_model=EvaluationMetrics)
async def evaluate_presentation(
    presentation_id: str,
    service: PresentationService = Depends(get_presentation_service),
    eval_service: EvaluationService = Depends(get_evaluation_service)
):
    """Evaluate presentation quality using various metrics."""
    try:
        # Get presentation
        presentation = await service.get_presentation(presentation_id)
        if not presentation:
            raise HTTPException(status_code=404, detail="Presentation not found")
        
        # Evaluate presentation
        metrics = await eval_service.evaluate_presentation(presentation)
        
        # Update presentation with metrics
        await service.update_presentation_metrics(presentation_id, metrics)
        
        return metrics
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to evaluate presentation: {str(e)}")


@app.get(f"{settings.api_prefix}/presentations/{{presentation_id}}/export/{{format}}")
async def export_presentation(
    presentation_id: str,
    format: str,
    service: PresentationService = Depends(get_presentation_service)
):
    """Export presentation in various formats."""
    try:
        if format not in settings.supported_formats_list:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported format. Supported: {', '.join(settings.supported_formats_list)}"
            )
        
        # Get presentation
        presentation = await service.get_presentation(presentation_id)
        if not presentation:
            raise HTTPException(status_code=404, detail="Presentation not found")
        
        # Export presentation
        exported_data = await service.export_presentation(presentation, format)
        
        return FastAPIStreamingResponse(
            exported_data["content"],
            media_type=exported_data["media_type"],
            headers={
                "Content-Disposition": f"attachment; filename={exported_data['filename']}"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to export presentation: {str(e)}")


@app.get(f"{settings.api_prefix}/templates")
async def list_templates():
    """List available presentation templates."""
    return {
        "templates": [
            {
                "id": "professional",
                "name": "Professional",
                "description": "Clean, business-focused design",
                "preview": "/static/templates/professional.png"
            },
            {
                "id": "creative",
                "name": "Creative",
                "description": "Vibrant, engaging design",
                "preview": "/static/templates/creative.png"
            },
            {
                "id": "academic",
                "name": "Academic",
                "description": "Scholarly, research-focused design",
                "preview": "/static/templates/academic.png"
            }
        ]
    }


@app.get(f"{settings.api_prefix}/metrics")
async def get_system_metrics():
    """Get system performance metrics."""
    return {
        "total_presentations": await presentation_service.get_total_presentations() if presentation_service else 0,
        "active_generations": await presentation_service.get_active_generations() if presentation_service else 0,
        "average_generation_time": await presentation_service.get_average_generation_time() if presentation_service else 0,
        "system_status": "healthy"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug
    )
