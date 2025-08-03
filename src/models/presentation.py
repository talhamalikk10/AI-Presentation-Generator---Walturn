"""
Data models for presentation generation.
"""
from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class PresentationStyle(str, Enum):
    """Available presentation styles."""
    PROFESSIONAL = "professional"
    CREATIVE = "creative"
    ACADEMIC = "academic"
    CASUAL = "casual"
    CORPORATE = "corporate"


class SlideType(str, Enum):
    """Types of slides that can be generated."""
    TITLE = "title"
    CONTENT = "content"
    BULLET_POINTS = "bullet_points"
    IMAGE_TEXT = "image_text"
    CHART = "chart"
    QUOTE = "quote"
    CONCLUSION = "conclusion"


class PresentationStatus(str, Enum):
    """Status of presentation generation."""
    PENDING = "pending"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"


class SlideContent(BaseModel):
    """Content for a single slide."""
    title: str = Field(..., description="Slide title")
    content: str = Field(..., description="Main slide content")
    bullet_points: List[str] = Field(default_factory=list, description="Bullet points")
    speaker_notes: str = Field(default="", description="Speaker notes")
    slide_type: SlideType = Field(default=SlideType.CONTENT, description="Type of slide")
    design_hints: Dict[str, Any] = Field(default_factory=dict, description="Design suggestions")


class PresentationRequest(BaseModel):
    """Request model for creating a presentation."""
    topic: str = Field(..., description="Main topic of the presentation")
    audience: str = Field(..., description="Target audience")
    duration: int = Field(default=15, ge=5, le=120, description="Duration in minutes")
    slide_count: Optional[int] = Field(default=None, ge=3, le=50, description="Number of slides")
    style: PresentationStyle = Field(default=PresentationStyle.PROFESSIONAL, description="Presentation style")
    key_points: List[str] = Field(default_factory=list, description="Key points to cover")
    include_charts: bool = Field(default=True, description="Include charts and visualizations")
    include_images: bool = Field(default=True, description="Include image suggestions")
    language: str = Field(default="en", description="Language code")


class PresentationMetadata(BaseModel):
    """Metadata for a presentation."""
    id: str = Field(..., description="Unique presentation ID")
    title: str = Field(..., description="Presentation title")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    status: PresentationStatus = Field(default=PresentationStatus.PENDING)
    request: PresentationRequest = Field(..., description="Original request")
    generation_time: Optional[float] = Field(default=None, description="Generation time in seconds")
    quality_scores: Dict[str, float] = Field(default_factory=dict, description="Quality evaluation scores")


class Presentation(BaseModel):
    """Complete presentation model."""
    metadata: PresentationMetadata = Field(..., description="Presentation metadata")
    slides: List[SlideContent] = Field(default_factory=list, description="List of slides")
    outline: List[str] = Field(default_factory=list, description="Presentation outline")
    design_theme: Dict[str, Any] = Field(default_factory=dict, description="Design theme settings")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class AgentState(BaseModel):
    """State shared between agents in the workflow."""
    presentation_id: str
    request: PresentationRequest
    current_step: str = "start"
    outline: List[str] = Field(default_factory=list)
    slides: List[SlideContent] = Field(default_factory=list)
    design_theme: Dict[str, Any] = Field(default_factory=dict)
    research_data: Dict[str, Any] = Field(default_factory=dict)
    quality_scores: Dict[str, float] = Field(default_factory=dict)
    errors: List[str] = Field(default_factory=list)
    completed_agents: List[str] = Field(default_factory=list)


class StreamingResponse(BaseModel):
    """Streaming response for real-time updates."""
    presentation_id: str
    step: str
    progress: float = Field(ge=0.0, le=1.0)
    message: str
    data: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class EvaluationMetrics(BaseModel):
    """Evaluation metrics for presentation quality."""
    rouge_1: float = Field(ge=0.0, le=1.0, description="ROUGE-1 score")
    rouge_2: float = Field(ge=0.0, le=1.0, description="ROUGE-2 score")
    rouge_l: float = Field(ge=0.0, le=1.0, description="ROUGE-L score")
    bleu_score: float = Field(ge=0.0, le=1.0, description="BLEU score")
    coherence_score: float = Field(ge=0.0, le=1.0, description="Content coherence")
    engagement_score: float = Field(ge=0.0, le=1.0, description="Audience engagement potential")
    visual_appeal: float = Field(ge=0.0, le=1.0, description="Visual design quality")
    overall_quality: float = Field(ge=0.0, le=1.0, description="Overall presentation quality")
