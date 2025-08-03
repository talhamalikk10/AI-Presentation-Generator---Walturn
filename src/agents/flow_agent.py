"""
Flow agent for optimizing presentation structure and transitions.
"""
import json
from typing import List, Dict, Any, Tuple
from langchain.schema import HumanMessage, SystemMessage

from .base_agent import BaseAgent
from ..models.presentation import AgentState, SlideContent


class FlowAgent(BaseAgent):
    """Agent responsible for optimizing presentation flow and structure."""
    
    def __init__(self, llm_provider: str = None):
        super().__init__("flow_agent", llm_provider)
    
    def get_system_prompt(self) -> str:
        """Get the system prompt for flow optimization."""
        return """You are an expert presentation strategist specializing in narrative flow, 
        audience engagement, and persuasive communication. Your role is to optimize the 
        structure and flow of presentations for maximum impact.
        
        Key responsibilities:
        1. Analyze and optimize presentation structure
        2. Create smooth transitions between slides
        3. Ensure logical progression of ideas
        4. Maximize audience engagement and retention
        5. Adapt flow to presentation goals and audience needs
        6. Suggest timing and pacing recommendations
        
        Flow optimization principles:
        - Start with a compelling hook to grab attention
        - Build logical progression from simple to complex
        - Use the "rule of three" for key messages
        - Create emotional peaks and valleys for engagement
        - End with a strong call-to-action
        - Ensure each slide serves a clear purpose
        - Maintain momentum throughout the presentation
        
        Always respond with structured JSON containing flow recommendations."""
    
    async def execute(self, state: AgentState) -> AgentState:
        """Optimize presentation flow and structure."""
        try:
            # Analyze current flow
            flow_analysis = await self._analyze_current_flow(state)
            
            # Optimize slide order if needed
            optimized_slides = await self._optimize_slide_order(state)
            if optimized_slides:
                state.slides = optimized_slides
            
            # Add transition recommendations
            transitions = await self._create_transitions(state)
            
            # Add timing recommendations
            timing = await self._calculate_timing(state)
            
            # Store flow optimizations in state
            state.research_data["flow_optimization"] = {
                "analysis": flow_analysis,
                "transitions": transitions,
                "timing": timing,
                "engagement_points": await self._identify_engagement_points(state)
            }
            
            return state
            
        except Exception as e:
            return await self.handle_error(state, e)
    
    async def _analyze_current_flow(self, state: AgentState) -> Dict[str, Any]:
        """Analyze the current presentation flow for strengths and weaknesses."""
        slides_summary = []
        for i, slide in enumerate(state.slides):
            slides_summary.append({
                "position": i + 1,
                "title": slide.title,
                "type": slide.slide_type.value,
                "content_length": len(slide.content),
                "bullet_count": len(slide.bullet_points)
            })
        
        prompt = f"""
        Analyze the flow and structure of this presentation on "{state.request.topic}" 
        for {state.request.audience}:
        
        Slides Overview:
        {json.dumps(slides_summary, indent=2)}
        
        Presentation Details:
        - Duration: {state.request.duration} minutes
        - Style: {state.request.style.value}
        - Key Points: {state.request.key_points}
        
        Analyze and provide feedback in JSON format:
        {{
            "overall_structure": {{
                "strength_score": 0.0-1.0,
                "strengths": ["strength1", "strength2"],
                "weaknesses": ["weakness1", "weakness2"],
                "structure_type": "problem-solution/chronological/topical/etc"
            }},
            "narrative_flow": {{
                "coherence_score": 0.0-1.0,
                "logical_progression": "description",
                "story_arc": "description",
                "missing_connections": ["connection1", "connection2"]
            }},
            "audience_engagement": {{
                "engagement_score": 0.0-1.0,
                "attention_peaks": [slide_numbers],
                "potential_dropoffs": [slide_numbers],
                "engagement_techniques": ["technique1", "technique2"]
            }},
            "pacing": {{
                "pacing_score": 0.0-1.0,
                "content_density": "low/medium/high",
                "rhythm_analysis": "description",
                "recommended_adjustments": ["adjustment1", "adjustment2"]
            }},
            "recommendations": [
                {{"priority": "high/medium/low", "action": "description", "rationale": "why"}},
            ]
        }}
        """
        
        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=prompt)
        ]
        
        cache_key = f"flow_analysis_{state.presentation_id}" if self.cache else None
        response = await self._generate_response(messages, cache_key)
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return self._create_fallback_analysis()
    
    async def _optimize_slide_order(self, state: AgentState) -> List[SlideContent]:
        """Optimize the order of slides for better flow."""
        if len(state.slides) <= 3:
            return None  # Too few slides to reorder meaningfully
        
        slides_info = []
        for i, slide in enumerate(state.slides):
            slides_info.append({
                "index": i,
                "title": slide.title,
                "type": slide.slide_type.value,
                "content_preview": slide.content[:100],
                "complexity": self._estimate_complexity(slide)
            })
        
        prompt = f"""
        Analyze the current slide order and suggest optimizations for better flow:
        
        Current Slides:
        {json.dumps(slides_info, indent=2)}
        
        Presentation Context:
        - Topic: {state.request.topic}
        - Audience: {state.request.audience}
        - Duration: {state.request.duration} minutes
        - Style: {state.request.style.value}
        
        Provide optimization recommendations in JSON:
        {{
            "reorder_needed": true/false,
            "rationale": "explanation of why reordering helps",
            "new_order": [0, 2, 1, 3, 4],  // new indices based on current order
            "flow_improvements": [
                {{"change": "description", "benefit": "how it helps"}},
            ],
            "alternative_structures": [
                {{"name": "structure_name", "description": "how it would work"}},
            ]
        }}
        
        Consider:
        - Logical progression from simple to complex
        - Building audience understanding step by step
        - Creating emotional engagement
        - Maintaining attention throughout
        - Strong opening and closing
        """
        
        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=prompt)
        ]
        
        response = await self._generate_response(messages)
        
        try:
            optimization = json.loads(response)
            if optimization.get("reorder_needed") and "new_order" in optimization:
                new_order = optimization["new_order"]
                if len(new_order) == len(state.slides):
                    return [state.slides[i] for i in new_order]
        except json.JSONDecodeError:
            pass
        
        return None
    
    async def _create_transitions(self, state: AgentState) -> List[Dict[str, str]]:
        """Create smooth transitions between slides."""
        transitions = []
        
        for i in range(len(state.slides) - 1):
            current_slide = state.slides[i]
            next_slide = state.slides[i + 1]
            
            prompt = f"""
            Create a smooth transition from slide {i+1} to slide {i+2}:
            
            Current Slide:
            - Title: "{current_slide.title}"
            - Type: {current_slide.slide_type.value}
            - Content: "{current_slide.content[:150]}..."
            
            Next Slide:
            - Title: "{next_slide.title}"
            - Type: {next_slide.slide_type.value}
            - Content: "{next_slide.content[:150]}..."
            
            Generate a JSON transition:
            {{
                "transition_text": "1-2 sentences that bridge the slides",
                "transition_type": "logical/temporal/causal/contrast/example",
                "speaker_cue": "guidance for the presenter",
                "visual_cue": "suggested visual transition if any"
            }}
            
            Make the transition natural and maintain presentation flow.
            """
            
            messages = [
                SystemMessage(content=self.get_system_prompt()),
                HumanMessage(content=prompt)
            ]
            
            response = await self._generate_response(messages)
            
            try:
                transition = json.loads(response)
                transition["from_slide"] = i
                transition["to_slide"] = i + 1
                transitions.append(transition)
            except json.JSONDecodeError:
                # Fallback transition
                transitions.append({
                    "from_slide": i,
                    "to_slide": i + 1,
                    "transition_text": f"Now let's move on to {next_slide.title.lower()}.",
                    "transition_type": "logical",
                    "speaker_cue": "Pause briefly before continuing",
                    "visual_cue": "Smooth slide transition"
                })
        
        return transitions
    
    async def _calculate_timing(self, state: AgentState) -> Dict[str, Any]:
        """Calculate optimal timing for each slide and section."""
        total_duration = state.request.duration * 60  # Convert to seconds
        slides_count = len(state.slides)
        
        # Estimate time per slide based on content complexity
        slide_times = []
        total_complexity = 0
        
        for slide in state.slides:
            complexity = self._estimate_complexity(slide)
            slide_times.append(complexity)
            total_complexity += complexity
        
        # Distribute time proportionally
        timing_breakdown = []
        for i, complexity in enumerate(slide_times):
            proportion = complexity / total_complexity
            slide_time = total_duration * proportion
            
            timing_breakdown.append({
                "slide_number": i + 1,
                "title": state.slides[i].title,
                "estimated_time": round(slide_time),
                "time_range": f"{round(slide_time * 0.8)}-{round(slide_time * 1.2)}",
                "complexity_score": complexity,
                "pacing_notes": self._get_pacing_notes(state.slides[i], slide_time)
            })
        
        return {
            "total_duration": total_duration,
            "slide_breakdown": timing_breakdown,
            "pacing_strategy": self._get_pacing_strategy(state),
            "time_buffers": self._calculate_time_buffers(timing_breakdown),
            "critical_timing_points": self._identify_critical_timing(timing_breakdown)
        }
    
    async def _identify_engagement_points(self, state: AgentState) -> List[Dict[str, Any]]:
        """Identify key points for audience engagement throughout the presentation."""
        engagement_points = []
        
        for i, slide in enumerate(state.slides):
            # Identify natural engagement opportunities
            if i == 0:  # Opening
                engagement_points.append({
                    "slide": i + 1,
                    "type": "opening_hook",
                    "technique": "compelling_question_or_statistic",
                    "timing": "first_30_seconds"
                })
            elif i == len(state.slides) // 3:  # First third
                engagement_points.append({
                    "slide": i + 1,
                    "type": "audience_check",
                    "technique": "interactive_question",
                    "timing": "mid_slide"
                })
            elif i == 2 * len(state.slides) // 3:  # Two thirds
                engagement_points.append({
                    "slide": i + 1,
                    "type": "re_engagement",
                    "technique": "story_or_example",
                    "timing": "slide_opening"
                })
            elif i == len(state.slides) - 1:  # Closing
                engagement_points.append({
                    "slide": i + 1,
                    "type": "call_to_action",
                    "technique": "clear_next_steps",
                    "timing": "slide_conclusion"
                })
        
        return engagement_points
    
    def _estimate_complexity(self, slide: SlideContent) -> float:
        """Estimate the complexity/time requirement of a slide."""
        base_score = 1.0
        
        # Adjust based on content length
        content_length = len(slide.content) + sum(len(bp) for bp in slide.bullet_points)
        if content_length > 500:
            base_score += 0.5
        elif content_length > 200:
            base_score += 0.3
        
        # Adjust based on slide type
        if slide.slide_type.value in ["chart", "image_text"]:
            base_score += 0.4
        elif slide.slide_type.value == "title":
            base_score = 0.5
        elif slide.slide_type.value == "conclusion":
            base_score += 0.2
        
        # Adjust based on bullet points
        if len(slide.bullet_points) > 5:
            base_score += 0.3
        elif len(slide.bullet_points) > 3:
            base_score += 0.2
        
        return min(base_score, 3.0)  # Cap at 3.0
    
    def _get_pacing_notes(self, slide: SlideContent, time_seconds: float) -> str:
        """Get pacing notes for a specific slide."""
        if time_seconds < 60:
            return "Quick pace - focus on key points only"
        elif time_seconds > 180:
            return "Detailed pace - allow for discussion and questions"
        else:
            return "Standard pace - cover all content thoroughly"
    
    def _get_pacing_strategy(self, state: AgentState) -> str:
        """Get overall pacing strategy for the presentation."""
        duration = state.request.duration
        slide_count = len(state.slides)
        
        if duration / slide_count < 1.5:
            return "fast_paced"
        elif duration / slide_count > 3:
            return "detailed_exploration"
        else:
            return "balanced_pacing"
    
    def _calculate_time_buffers(self, timing_breakdown: List[Dict]) -> Dict[str, int]:
        """Calculate time buffers for the presentation."""
        total_estimated = sum(item["estimated_time"] for item in timing_breakdown)
        
        return {
            "opening_buffer": 30,  # 30 seconds for settling in
            "mid_presentation_buffer": 60,  # 1 minute for questions
            "closing_buffer": 120,  # 2 minutes for Q&A
            "total_buffer": 210
        }
    
    def _identify_critical_timing(self, timing_breakdown: List[Dict]) -> List[Dict[str, Any]]:
        """Identify critical timing points in the presentation."""
        critical_points = []
        
        # Find the longest slides (potential bottlenecks)
        max_time = max(item["estimated_time"] for item in timing_breakdown)
        
        for item in timing_breakdown:
            if item["estimated_time"] >= max_time * 0.8:
                critical_points.append({
                    "slide": item["slide_number"],
                    "issue": "potentially_long_slide",
                    "recommendation": "consider_breaking_into_multiple_slides"
                })
        
        return critical_points
    
    def _create_fallback_analysis(self) -> Dict[str, Any]:
        """Create fallback flow analysis."""
        return {
            "overall_structure": {
                "strength_score": 0.7,
                "strengths": ["Clear topic focus"],
                "weaknesses": ["Could improve transitions"],
                "structure_type": "topical"
            },
            "narrative_flow": {
                "coherence_score": 0.7,
                "logical_progression": "Generally logical",
                "story_arc": "Standard presentation arc",
                "missing_connections": []
            },
            "audience_engagement": {
                "engagement_score": 0.6,
                "attention_peaks": [1, -1],
                "potential_dropoffs": [],
                "engagement_techniques": ["Clear structure"]
            },
            "pacing": {
                "pacing_score": 0.7,
                "content_density": "medium",
                "rhythm_analysis": "Consistent pacing",
                "recommended_adjustments": []
            },
            "recommendations": []
        }
    
    def validate_state(self, state: AgentState) -> bool:
        """Validate that the state contains required information."""
        return (
            state.request is not None and
            len(state.slides) > 0
        )
