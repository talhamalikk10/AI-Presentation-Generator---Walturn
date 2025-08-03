"""
Design agent for creating visual layouts and design themes.
"""
import json
from typing import Dict, Any, List
from langchain.schema import HumanMessage, SystemMessage

from .base_agent import BaseAgent
from ..models.presentation import AgentState, PresentationStyle


class DesignAgent(BaseAgent):
    """Agent responsible for creating visual design and layout recommendations."""
    
    def __init__(self, llm_provider: str = None):
        super().__init__("design_agent", llm_provider)
    
    def get_system_prompt(self) -> str:
        """Get the system prompt for design tasks."""
        return """You are an expert presentation designer with deep knowledge of visual communication, 
        typography, color theory, and layout principles. Your role is to create visually appealing 
        and effective presentation designs.
        
        Key responsibilities:
        1. Design cohesive visual themes and color schemes
        2. Create layout recommendations for different slide types
        3. Suggest typography and visual hierarchy
        4. Recommend visual elements and graphics
        5. Ensure accessibility and readability
        6. Adapt designs to match presentation style and audience
        
        Design principles to follow:
        - Maintain visual consistency throughout the presentation
        - Use whitespace effectively for clarity
        - Create clear visual hierarchy
        - Choose colors that enhance readability and mood
        - Select appropriate fonts for the audience and context
        - Ensure designs support rather than distract from content
        
        Always respond with structured JSON containing design specifications."""
    
    async def execute(self, state: AgentState) -> AgentState:
        """Generate design theme and layout recommendations."""
        try:
            # Generate overall design theme
            design_theme = await self._create_design_theme(state)
            state.design_theme = design_theme
            
            # Update slide design hints based on theme
            await self._enhance_slide_designs(state)
            
            return state
            
        except Exception as e:
            return await self.handle_error(state, e)
    
    async def _create_design_theme(self, state: AgentState) -> Dict[str, Any]:
        """Create a comprehensive design theme for the presentation."""
        request = state.request
        
        prompt = f"""
        Create a comprehensive design theme for a presentation on "{request.topic}" 
        for {request.audience} in {request.style.value} style.
        
        Consider:
        - Topic: {request.topic}
        - Audience: {request.audience}
        - Style: {request.style.value}
        - Duration: {request.duration} minutes
        - Include charts: {request.include_charts}
        - Include images: {request.include_images}
        
        Generate a JSON design theme with:
        {{
            "color_scheme": {{
                "primary": "#hex_color",
                "secondary": "#hex_color",
                "accent": "#hex_color",
                "background": "#hex_color",
                "text_primary": "#hex_color",
                "text_secondary": "#hex_color"
            }},
            "typography": {{
                "heading_font": "font_name",
                "body_font": "font_name",
                "heading_size": "size_range",
                "body_size": "size_range",
                "line_height": "value"
            }},
            "layout": {{
                "slide_ratio": "16:9 or 4:3",
                "margins": "margin_size",
                "content_width": "percentage",
                "grid_system": "description"
            }},
            "visual_style": {{
                "overall_mood": "description",
                "visual_weight": "light/medium/heavy",
                "decoration_level": "minimal/moderate/rich",
                "imagery_style": "photographic/illustrated/abstract"
            }},
            "slide_templates": {{
                "title_slide": {{"layout": "description", "elements": ["element1", "element2"]}},
                "content_slide": {{"layout": "description", "elements": ["element1", "element2"]}},
                "chart_slide": {{"layout": "description", "elements": ["element1", "element2"]}},
                "conclusion_slide": {{"layout": "description", "elements": ["element1", "element2"]}}
            }}
        }}
        
        Ensure the design:
        - Reflects the presentation topic and audience
        - Matches the specified style (professional/creative/academic/casual/corporate)
        - Is accessible and readable
        - Creates appropriate visual hierarchy
        - Supports the content rather than overwhelming it
        """
        
        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=prompt)
        ]
        
        cache_key = f"design_theme_{hash(str(request))}" if self.cache else None
        response = await self._generate_response(messages, cache_key)
        
        try:
            theme = json.loads(response)
            return theme
        except json.JSONDecodeError:
            return self._create_fallback_theme(request.style)
    
    async def _enhance_slide_designs(self, state: AgentState) -> None:
        """Enhance individual slide designs based on the overall theme."""
        for i, slide in enumerate(state.slides):
            enhanced_hints = await self._create_slide_design(slide, state.design_theme, i)
            slide.design_hints.update(enhanced_hints)
    
    async def _create_slide_design(self, slide, theme: Dict[str, Any], slide_index: int) -> Dict[str, Any]:
        """Create specific design recommendations for a single slide."""
        prompt = f"""
        Create specific design recommendations for this slide:
        
        Slide Title: "{slide.title}"
        Slide Type: {slide.slide_type.value}
        Content: "{slide.content[:200]}..."
        Bullet Points: {len(slide.bullet_points)} points
        
        Overall Theme:
        - Primary Color: {theme.get('color_scheme', {}).get('primary', '#000000')}
        - Style: {theme.get('visual_style', {}).get('overall_mood', 'professional')}
        - Layout System: {theme.get('layout', {}).get('grid_system', 'standard')}
        
        Generate JSON with specific design recommendations:
        {{
            "layout_type": "layout_name",
            "content_placement": {{
                "title_position": "top/center/custom",
                "content_area": "percentage_of_slide",
                "visual_area": "percentage_of_slide"
            }},
            "visual_elements": [
                {{"type": "element_type", "position": "location", "purpose": "why_needed"}},
            ],
            "color_usage": {{
                "background": "color_or_gradient",
                "title_color": "color",
                "content_color": "color",
                "accent_areas": ["area1", "area2"]
            }},
            "typography_specific": {{
                "title_treatment": "bold/italic/normal",
                "content_hierarchy": "description",
                "emphasis_style": "color/size/weight"
            }},
            "spacing": {{
                "title_margin": "value",
                "content_spacing": "value",
                "element_padding": "value"
            }},
            "animations": [
                {{"element": "what_animates", "type": "animation_type", "timing": "when"}},
            ]
        }}
        
        Consider:
        - Slide position in presentation (slide {slide_index + 1})
        - Content density and readability
        - Visual balance and hierarchy
        - Audience attention and engagement
        """
        
        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=prompt)
        ]
        
        response = await self._generate_response(messages)
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return self._create_fallback_slide_design(slide.slide_type.value)
    
    def _create_fallback_theme(self, style: PresentationStyle) -> Dict[str, Any]:
        """Create a fallback design theme based on presentation style."""
        themes = {
            PresentationStyle.PROFESSIONAL: {
                "color_scheme": {
                    "primary": "#2E3B4E",
                    "secondary": "#4A90A4",
                    "accent": "#F39C12",
                    "background": "#FFFFFF",
                    "text_primary": "#2C3E50",
                    "text_secondary": "#7F8C8D"
                },
                "typography": {
                    "heading_font": "Arial",
                    "body_font": "Arial",
                    "heading_size": "32-44pt",
                    "body_size": "18-24pt",
                    "line_height": "1.4"
                }
            },
            PresentationStyle.CREATIVE: {
                "color_scheme": {
                    "primary": "#E74C3C",
                    "secondary": "#9B59B6",
                    "accent": "#F1C40F",
                    "background": "#FFFFFF",
                    "text_primary": "#2C3E50",
                    "text_secondary": "#7F8C8D"
                },
                "typography": {
                    "heading_font": "Helvetica",
                    "body_font": "Helvetica",
                    "heading_size": "36-48pt",
                    "body_size": "20-26pt",
                    "line_height": "1.5"
                }
            },
            PresentationStyle.ACADEMIC: {
                "color_scheme": {
                    "primary": "#34495E",
                    "secondary": "#3498DB",
                    "accent": "#E67E22",
                    "background": "#FFFFFF",
                    "text_primary": "#2C3E50",
                    "text_secondary": "#7F8C8D"
                },
                "typography": {
                    "heading_font": "Times New Roman",
                    "body_font": "Times New Roman",
                    "heading_size": "30-42pt",
                    "body_size": "16-22pt",
                    "line_height": "1.6"
                }
            }
        }
        
        base_theme = themes.get(style, themes[PresentationStyle.PROFESSIONAL])
        
        # Add common elements
        base_theme.update({
            "layout": {
                "slide_ratio": "16:9",
                "margins": "5%",
                "content_width": "90%",
                "grid_system": "12-column grid"
            },
            "visual_style": {
                "overall_mood": style.value,
                "visual_weight": "medium",
                "decoration_level": "moderate",
                "imagery_style": "photographic"
            },
            "slide_templates": {
                "title_slide": {"layout": "centered", "elements": ["title", "subtitle", "logo"]},
                "content_slide": {"layout": "header-content", "elements": ["title", "content", "visual"]},
                "chart_slide": {"layout": "title-chart", "elements": ["title", "chart", "caption"]},
                "conclusion_slide": {"layout": "centered", "elements": ["title", "summary", "cta"]}
            }
        })
        
        return base_theme
    
    def _create_fallback_slide_design(self, slide_type: str) -> Dict[str, Any]:
        """Create fallback slide design recommendations."""
        return {
            "layout_type": f"{slide_type}_layout",
            "content_placement": {
                "title_position": "top",
                "content_area": "70%",
                "visual_area": "30%"
            },
            "visual_elements": [
                {"type": "background", "position": "full", "purpose": "visual_foundation"}
            ],
            "color_usage": {
                "background": "white",
                "title_color": "dark_blue",
                "content_color": "dark_gray",
                "accent_areas": ["title_underline"]
            },
            "typography_specific": {
                "title_treatment": "bold",
                "content_hierarchy": "clear_levels",
                "emphasis_style": "color"
            },
            "spacing": {
                "title_margin": "20px",
                "content_spacing": "15px",
                "element_padding": "10px"
            },
            "animations": []
        }
    
    def validate_state(self, state: AgentState) -> bool:
        """Validate that the state contains required information."""
        return (
            state.request is not None and
            len(state.slides) > 0
        )
