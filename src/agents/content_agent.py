"""
Content generation agent for creating slide content and narratives.
"""
import json
from typing import List, Dict, Any
from langchain.schema import HumanMessage, SystemMessage

from .base_agent import BaseAgent
from ..models.presentation import AgentState, SlideContent, SlideType


class ContentAgent(BaseAgent):
    """Agent responsible for generating slide content and narratives."""
    
    def __init__(self, llm_provider: str = None):
        super().__init__("content_agent", llm_provider)
    
    def get_system_prompt(self) -> str:
        """Get the system prompt for content generation."""
        return """You are an expert content creator specializing in presentation development. 
        Your role is to generate engaging, informative, and well-structured content for presentations.
        
        Key responsibilities:
        1. Create compelling slide titles and content
        2. Generate relevant bullet points and key messages
        3. Write speaker notes that enhance the presentation
        4. Ensure content flows logically and maintains audience engagement
        5. Adapt content style to match the target audience and presentation style
        
        Guidelines:
        - Keep slide content concise and impactful
        - Use clear, jargon-free language unless technical terms are necessary
        - Include actionable insights and takeaways
        - Maintain consistency in tone and style throughout
        - Consider visual elements when structuring content
        
        Always respond with valid JSON containing the slide content structure."""
    
    async def execute(self, state: AgentState) -> AgentState:
        """Generate content for all slides in the presentation."""
        try:
            # Generate outline if not already present
            if not state.outline:
                state.outline = await self._generate_outline(state)
            
            # Generate slides based on outline
            slides = await self._generate_slides(state)
            state.slides.extend(slides)
            
            return state
            
        except Exception as e:
            return await self.handle_error(state, e)
    
    async def _generate_outline(self, state: AgentState) -> List[str]:
        """Generate presentation outline based on the request."""
        request = state.request
        
        # Calculate slide count if not specified
        slide_count = request.slide_count or self._calculate_slide_count(request.duration)
        
        prompt = f"""
        Create a detailed outline for a {request.duration}-minute presentation on "{request.topic}" 
        for {request.audience}. The presentation should have {slide_count} slides.
        
        Style: {request.style.value}
        Key points to cover: {', '.join(request.key_points) if request.key_points else 'None specified'}
        Include charts: {request.include_charts}
        Include images: {request.include_images}
        
        Return a JSON array of slide titles that form a logical flow:
        ["Title 1", "Title 2", "Title 3", ...]
        
        Ensure the outline:
        - Starts with an engaging introduction
        - Covers all key points logically
        - Includes supporting evidence/examples
        - Ends with a strong conclusion and call-to-action
        """
        
        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=prompt)
        ]
        
        cache_key = f"outline_{hash(str(request))}" if self.cache else None
        response = await self._generate_response(messages, cache_key)
        
        try:
            outline = json.loads(response)
            return outline if isinstance(outline, list) else []
        except json.JSONDecodeError:
            # Fallback to basic outline
            return self._create_fallback_outline(request, slide_count)
    
    async def _generate_slides(self, state: AgentState) -> List[SlideContent]:
        """Generate detailed content for each slide."""
        slides = []
        request = state.request
        
        for i, slide_title in enumerate(state.outline):
            slide_type = self._determine_slide_type(i, len(state.outline), slide_title)
            
            prompt = f"""
            Create detailed content for slide {i+1} of {len(state.outline)} in a presentation about "{request.topic}".
            
            Slide title: "{slide_title}"
            Slide type: {slide_type.value}
            Target audience: {request.audience}
            Presentation style: {request.style.value}
            Duration per slide: ~{request.duration / len(state.outline):.1f} minutes
            
            Generate content in this JSON format:
            {{
                "title": "Slide title",
                "content": "Main slide content (2-3 sentences max)",
                "bullet_points": ["Point 1", "Point 2", "Point 3"],
                "speaker_notes": "Detailed speaker notes with talking points",
                "design_hints": {{
                    "layout": "suggested layout",
                    "visual_elements": ["element1", "element2"],
                    "color_emphasis": "areas to emphasize"
                }}
            }}
            
            Content guidelines:
            - Keep slide content concise and visually scannable
            - Include 3-5 bullet points maximum
            - Write comprehensive speaker notes (100-150 words)
            - Suggest relevant visual elements
            - Ensure content supports the overall presentation flow
            """
            
            messages = [
                SystemMessage(content=self.get_system_prompt()),
                HumanMessage(content=prompt)
            ]
            
            cache_key = f"slide_{state.presentation_id}_{i}" if self.cache else None
            response = await self._generate_response(messages, cache_key)
            
            try:
                slide_data = json.loads(response)
                slide = SlideContent(
                    title=slide_data.get("title", slide_title),
                    content=slide_data.get("content", ""),
                    bullet_points=slide_data.get("bullet_points", []),
                    speaker_notes=slide_data.get("speaker_notes", ""),
                    slide_type=slide_type,
                    design_hints=slide_data.get("design_hints", {})
                )
                slides.append(slide)
                
            except json.JSONDecodeError:
                # Fallback slide
                slide = SlideContent(
                    title=slide_title,
                    content=f"Content for {slide_title}",
                    bullet_points=[f"Key point about {slide_title}"],
                    speaker_notes=f"Speaker notes for {slide_title}",
                    slide_type=slide_type
                )
                slides.append(slide)
        
        return slides
    
    def _calculate_slide_count(self, duration: int) -> int:
        """Calculate optimal slide count based on presentation duration."""
        # Rule of thumb: 1-2 minutes per slide
        base_count = max(3, min(duration // 2, 25))
        return base_count
    
    def _determine_slide_type(self, index: int, total: int, title: str) -> SlideType:
        """Determine the appropriate slide type based on position and title."""
        title_lower = title.lower()
        
        if index == 0:
            return SlideType.TITLE
        elif index == total - 1:
            return SlideType.CONCLUSION
        elif any(word in title_lower for word in ["chart", "graph", "data", "statistics"]):
            return SlideType.CHART
        elif any(word in title_lower for word in ["quote", "testimonial", "feedback"]):
            return SlideType.QUOTE
        elif any(word in title_lower for word in ["image", "visual", "example"]):
            return SlideType.IMAGE_TEXT
        else:
            return SlideType.CONTENT
    
    def _create_fallback_outline(self, request, slide_count: int) -> List[str]:
        """Create a basic outline as fallback."""
        outline = [f"Introduction to {request.topic}"]
        
        # Add content slides
        for i in range(2, slide_count):
            outline.append(f"Key Aspect {i-1} of {request.topic}")
        
        outline.append(f"Conclusion and Next Steps")
        return outline
    
    def validate_state(self, state: AgentState) -> bool:
        """Validate that the state contains required information."""
        return (
            state.request is not None and
            state.request.topic is not None and
            state.request.audience is not None
        )
