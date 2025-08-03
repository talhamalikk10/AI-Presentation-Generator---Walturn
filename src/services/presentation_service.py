"""
Service for managing presentation generation and storage.
"""
import asyncio
import json
import time
from datetime import datetime
from typing import List, Optional, Dict, Any, AsyncGenerator
from sqlalchemy import create_engine, Column, String, DateTime, Text, Float, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

from ..core.config import settings
from ..models.presentation import (
    PresentationRequest, 
    Presentation, 
    PresentationMetadata, 
    PresentationStatus,
    StreamingResponse,
    EvaluationMetrics,
    AgentState
)
from ..agents.workflow import presentation_workflow


Base = declarative_base()


class PresentationDB(Base):
    """Database model for presentations."""
    __tablename__ = "presentations"
    
    id = Column(String, primary_key=True)
    title = Column(String, nullable=False)
    status = Column(String, nullable=False)
    request_data = Column(Text, nullable=False)
    slides_data = Column(Text, nullable=True)
    design_theme = Column(Text, nullable=True)
    outline = Column(Text, nullable=True)
    research_data = Column(Text, nullable=True)
    quality_scores = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    generation_time = Column(Float, nullable=True)
    error_messages = Column(Text, nullable=True)


class PresentationService:
    """Service for managing presentation generation and storage."""
    
    def __init__(self):
        self.engine = None
        self.session_factory = None
        self.active_generations: Dict[str, asyncio.Task] = {}
        self.streaming_clients: Dict[str, List] = {}
    
    async def initialize(self):
        """Initialize the database and service."""
        # Create database engine
        if settings.database_url.startswith("sqlite"):
            # For SQLite, use synchronous engine
            self.engine = create_engine(settings.database_url)
            self.session_factory = sessionmaker(bind=self.engine)
        else:
            # For other databases, use async engine
            self.engine = create_async_engine(settings.database_url)
            self.session_factory = sessionmaker(
                bind=self.engine, 
                class_=AsyncSession,
                expire_on_commit=False
            )
        
        # Create tables
        Base.metadata.create_all(bind=self.engine)
    
    async def cleanup(self):
        """Cleanup resources."""
        # Cancel active generations
        for task in self.active_generations.values():
            if not task.done():
                task.cancel()
        
        # Wait for tasks to complete
        if self.active_generations:
            await asyncio.gather(*self.active_generations.values(), return_exceptions=True)
        
        # Close database connections
        if self.engine:
            try:
                if hasattr(self.engine, 'dispose'):
                    # SQLAlchemy dispose is not async
                    self.engine.dispose()
            except Exception as e:
                print(f"Warning: Error during engine cleanup: {e}")
    
    async def create_presentation_metadata(
        self, 
        presentation_id: str, 
        request: PresentationRequest
    ) -> PresentationMetadata:
        """Create presentation metadata and store in database."""
        metadata = PresentationMetadata(
            id=presentation_id,
            title=f"Presentation: {request.topic}",
            request=request,
            status=PresentationStatus.PENDING
        )
        
        # Store in database
        await self._store_presentation_metadata(metadata)
        
        return metadata
    
    async def generate_presentation_background(
        self, 
        presentation_id: str, 
        request: PresentationRequest
    ):
        """Generate presentation in background."""
        start_time = time.time()
        
        try:
            # Update status to generating
            await self._update_presentation_status(presentation_id, PresentationStatus.GENERATING)
            
            # Generate presentation using workflow
            final_state = await presentation_workflow.generate_presentation(request, presentation_id)
            
            # Calculate generation time
            generation_time = time.time() - start_time
            
            # Create presentation object
            presentation = Presentation(
                metadata=PresentationMetadata(
                    id=presentation_id,
                    title=f"Presentation: {request.topic}",
                    request=request,
                    status=PresentationStatus.COMPLETED,
                    generation_time=generation_time,
                    quality_scores=final_state.quality_scores
                ),
                slides=final_state.slides,
                outline=final_state.outline,
                design_theme=final_state.design_theme
            )
            
            # Store completed presentation
            await self._store_presentation(presentation)
            
            # Notify streaming clients
            await self._notify_completion(presentation_id, presentation)
            
        except Exception as e:
            # Handle generation errors
            await self._handle_generation_error(presentation_id, str(e))
        
        finally:
            # Remove from active generations
            if presentation_id in self.active_generations:
                del self.active_generations[presentation_id]
    
    async def regenerate_presentation_background(self, presentation_id: str):
        """Regenerate an existing presentation."""
        # Get existing presentation
        presentation = await self.get_presentation(presentation_id)
        if not presentation:
            return
        
        # Start regeneration with original request
        await self.generate_presentation_background(
            presentation_id, 
            presentation.metadata.request
        )
    
    async def get_presentation(self, presentation_id: str) -> Optional[Presentation]:
        """Get a presentation by ID."""
        try:
            with self.session_factory() as session:
                db_presentation = session.query(PresentationDB).filter(
                    PresentationDB.id == presentation_id
                ).first()
                
                if not db_presentation:
                    return None
                
                return self._db_to_presentation(db_presentation)
                
        except Exception as e:
            print(f"Error getting presentation {presentation_id}: {e}")
            return None
    
    async def get_presentation_metadata(self, presentation_id: str) -> Optional[PresentationMetadata]:
        """Get presentation metadata by ID."""
        presentation = await self.get_presentation(presentation_id)
        return presentation.metadata if presentation else None
    
    async def get_presentation_status(self, presentation_id: str) -> Optional[Dict[str, Any]]:
        """Get presentation status."""
        try:
            with self.session_factory() as session:
                db_presentation = session.query(PresentationDB).filter(
                    PresentationDB.id == presentation_id
                ).first()
                
                if not db_presentation:
                    return None
                
                return {
                    "id": db_presentation.id,
                    "status": db_presentation.status,
                    "created_at": db_presentation.created_at,
                    "updated_at": db_presentation.updated_at,
                    "generation_time": db_presentation.generation_time,
                    "slides_count": len(json.loads(db_presentation.slides_data or "[]")),
                    "has_errors": bool(db_presentation.error_messages)
                }
                
        except Exception as e:
            print(f"Error getting status for {presentation_id}: {e}")
            return None
    
    async def list_presentations(self, skip: int = 0, limit: int = 10) -> List[PresentationMetadata]:
        """List presentations with pagination."""
        try:
            with self.session_factory() as session:
                db_presentations = session.query(PresentationDB).offset(skip).limit(limit).all()
                
                presentations = []
                for db_pres in db_presentations:
                    request_data = json.loads(db_pres.request_data)
                    quality_scores = json.loads(db_pres.quality_scores or "{}")
                    
                    metadata = PresentationMetadata(
                        id=db_pres.id,
                        title=db_pres.title,
                        created_at=db_pres.created_at,
                        updated_at=db_pres.updated_at,
                        status=PresentationStatus(db_pres.status),
                        request=PresentationRequest(**request_data),
                        generation_time=db_pres.generation_time,
                        quality_scores=quality_scores
                    )
                    presentations.append(metadata)
                
                return presentations
                
        except Exception as e:
            print(f"Error listing presentations: {e}")
            return []
    
    async def delete_presentation(self, presentation_id: str) -> bool:
        """Delete a presentation."""
        try:
            with self.session_factory() as session:
                db_presentation = session.query(PresentationDB).filter(
                    PresentationDB.id == presentation_id
                ).first()
                
                if not db_presentation:
                    return False
                
                session.delete(db_presentation)
                session.commit()
                return True
                
        except Exception as e:
            print(f"Error deleting presentation {presentation_id}: {e}")
            return False
    
    async def update_presentation_metrics(
        self, 
        presentation_id: str, 
        metrics: EvaluationMetrics
    ):
        """Update presentation quality metrics."""
        try:
            with self.session_factory() as session:
                db_presentation = session.query(PresentationDB).filter(
                    PresentationDB.id == presentation_id
                ).first()
                
                if db_presentation:
                    db_presentation.quality_scores = metrics.json()
                    db_presentation.updated_at = datetime.utcnow()
                    session.commit()
                    
        except Exception as e:
            print(f"Error updating metrics for {presentation_id}: {e}")
    
    async def stream_presentation_generation(
        self, 
        presentation_id: str
    ) -> AsyncGenerator[StreamingResponse, None]:
        """Stream presentation generation progress."""
        # Add client to streaming list
        if presentation_id not in self.streaming_clients:
            self.streaming_clients[presentation_id] = []
        
        client_queue = asyncio.Queue()
        self.streaming_clients[presentation_id].append(client_queue)
        
        try:
            # Send initial status
            status = await self.get_presentation_status(presentation_id)
            if status:
                yield StreamingResponse(
                    presentation_id=presentation_id,
                    step=status["status"],
                    progress=0.0 if status["status"] == "pending" else 1.0,
                    message=f"Status: {status['status']}"
                )
            
            # Stream updates
            while True:
                try:
                    update = await asyncio.wait_for(client_queue.get(), timeout=1.0)
                    yield update
                    
                    # Break if completed or failed
                    if update.progress >= 1.0 or update.step == "error":
                        break
                        
                except asyncio.TimeoutError:
                    # Send heartbeat
                    yield StreamingResponse(
                        presentation_id=presentation_id,
                        step="heartbeat",
                        progress=0.0,
                        message="Connection active"
                    )
                    
        finally:
            # Remove client from streaming list
            if (presentation_id in self.streaming_clients and 
                client_queue in self.streaming_clients[presentation_id]):
                self.streaming_clients[presentation_id].remove(client_queue)
    
    async def export_presentation(
        self, 
        presentation: Presentation, 
        format: str
    ) -> Dict[str, Any]:
        """Export presentation in specified format."""
        # This is a simplified implementation
        # In practice, you'd use libraries like python-pptx, reportlab, etc.
        
        if format == "json":
            content = presentation.json().encode()
            return {
                "content": [content],
                "media_type": "application/json",
                "filename": f"{presentation.metadata.id}.json"
            }
        elif format == "html":
            html_content = self._generate_html_presentation(presentation)
            return {
                "content": [html_content.encode()],
                "media_type": "text/html",
                "filename": f"{presentation.metadata.id}.html"
            }
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    def _generate_html_presentation(self, presentation: Presentation) -> str:
        """Generate HTML representation of presentation."""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{presentation.metadata.title}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                .slide {{ page-break-after: always; margin-bottom: 40px; }}
                .slide-title {{ font-size: 24px; font-weight: bold; margin-bottom: 20px; }}
                .slide-content {{ font-size: 16px; line-height: 1.6; }}
                .bullet-points {{ margin: 20px 0; }}
                .bullet-points li {{ margin: 10px 0; }}
            </style>
        </head>
        <body>
            <h1>{presentation.metadata.title}</h1>
            <p>Generated on: {presentation.metadata.created_at}</p>
            <hr>
        """
        
        for i, slide in enumerate(presentation.slides):
            html += f"""
            <div class="slide">
                <div class="slide-title">{slide.title}</div>
                <div class="slide-content">{slide.content}</div>
                {f'<ul class="bullet-points">{"".join(f"<li>{point}</li>" for point in slide.bullet_points)}</ul>' if slide.bullet_points else ''}
            </div>
            """
        
        html += "</body></html>"
        return html
    
    # Helper methods
    async def _store_presentation_metadata(self, metadata: PresentationMetadata):
        """Store presentation metadata in database."""
        try:
            with self.session_factory() as session:
                db_presentation = PresentationDB(
                    id=metadata.id,
                    title=metadata.title,
                    status=metadata.status.value,
                    request_data=metadata.request.json(),
                    created_at=metadata.created_at,
                    updated_at=metadata.updated_at
                )
                session.add(db_presentation)
                session.commit()
                
        except Exception as e:
            print(f"Error storing metadata: {e}")
    
    async def _store_presentation(self, presentation: Presentation):
        """Store complete presentation in database."""
        try:
            with self.session_factory() as session:
                db_presentation = session.query(PresentationDB).filter(
                    PresentationDB.id == presentation.metadata.id
                ).first()
                
                if db_presentation:
                    # Update existing
                    db_presentation.status = presentation.metadata.status.value
                    db_presentation.slides_data = json.dumps([slide.dict() for slide in presentation.slides])
                    db_presentation.design_theme = json.dumps(presentation.design_theme)
                    db_presentation.outline = json.dumps(presentation.outline)
                    db_presentation.quality_scores = json.dumps(presentation.metadata.quality_scores)
                    db_presentation.generation_time = presentation.metadata.generation_time
                    db_presentation.updated_at = datetime.utcnow()
                    session.commit()
                    
        except Exception as e:
            print(f"Error storing presentation: {e}")
    
    async def _update_presentation_status(self, presentation_id: str, status: PresentationStatus):
        """Update presentation status."""
        try:
            with self.session_factory() as session:
                db_presentation = session.query(PresentationDB).filter(
                    PresentationDB.id == presentation_id
                ).first()
                
                if db_presentation:
                    db_presentation.status = status.value
                    db_presentation.updated_at = datetime.utcnow()
                    session.commit()
                    
        except Exception as e:
            print(f"Error updating status: {e}")
    
    def _db_to_presentation(self, db_presentation: PresentationDB) -> Presentation:
        """Convert database model to presentation object."""
        from ..models.presentation import SlideContent
        
        request_data = json.loads(db_presentation.request_data)
        slides_data = json.loads(db_presentation.slides_data or "[]")
        design_theme = json.loads(db_presentation.design_theme or "{}")
        outline = json.loads(db_presentation.outline or "[]")
        quality_scores = json.loads(db_presentation.quality_scores or "{}")
        
        slides = [SlideContent(**slide_data) for slide_data in slides_data]
        
        metadata = PresentationMetadata(
            id=db_presentation.id,
            title=db_presentation.title,
            created_at=db_presentation.created_at,
            updated_at=db_presentation.updated_at,
            status=PresentationStatus(db_presentation.status),
            request=PresentationRequest(**request_data),
            generation_time=db_presentation.generation_time,
            quality_scores=quality_scores
        )
        
        return Presentation(
            metadata=metadata,
            slides=slides,
            outline=outline,
            design_theme=design_theme
        )
    
    async def _handle_generation_error(self, presentation_id: str, error: str):
        """Handle presentation generation errors."""
        try:
            with self.session_factory() as session:
                db_presentation = session.query(PresentationDB).filter(
                    PresentationDB.id == presentation_id
                ).first()
                
                if db_presentation:
                    db_presentation.status = PresentationStatus.FAILED.value
                    db_presentation.error_messages = error
                    db_presentation.updated_at = datetime.utcnow()
                    session.commit()
                    
        except Exception as e:
            print(f"Error handling generation error: {e}")
    
    async def _notify_completion(self, presentation_id: str, presentation: Presentation):
        """Notify streaming clients of completion."""
        if presentation_id in self.streaming_clients:
            completion_update = StreamingResponse(
                presentation_id=presentation_id,
                step="completed",
                progress=1.0,
                message="Presentation generation completed!",
                data={
                    "slides_count": len(presentation.slides),
                    "generation_time": presentation.metadata.generation_time
                }
            )
            
            for client_queue in self.streaming_clients[presentation_id]:
                try:
                    await client_queue.put(completion_update)
                except Exception as e:
                    print(f"Error notifying client: {e}")
    
    # System metrics methods
    async def get_total_presentations(self) -> int:
        """Get total number of presentations."""
        try:
            with self.session_factory() as session:
                return session.query(PresentationDB).count()
        except Exception:
            return 0
    
    async def get_active_generations(self) -> int:
        """Get number of active generations."""
        return len(self.active_generations)
    
    async def get_average_generation_time(self) -> float:
        """Get average generation time."""
        try:
            with self.session_factory() as session:
                result = session.query(PresentationDB.generation_time).filter(
                    PresentationDB.generation_time.isnot(None)
                ).all()
                
                if result:
                    times = [r[0] for r in result]
                    return sum(times) / len(times)
                return 0.0
        except Exception:
            return 0.0
