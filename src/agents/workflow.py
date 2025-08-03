"""
LangGraph workflow for orchestrating presentation generation agents.
"""
import asyncio
from typing import Dict, Any, List, Optional
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from .base_agent import BaseAgent
from .content_agent import ContentAgent
from .research_agent import ResearchAgent
from .design_agent import DesignAgent
from .flow_agent import FlowAgent
from ..models.presentation import AgentState, PresentationRequest, StreamingResponse
from ..core.config import settings


class PresentationWorkflow:
    """LangGraph workflow for orchestrating presentation generation."""
    
    def __init__(self):
        self.agents = self._initialize_agents()
        self.checkpointer = MemorySaver()
        self.graph = self._build_graph()
        self.streaming_callbacks = []
    
    def _initialize_agents(self) -> Dict[str, BaseAgent]:
        """Initialize all agents for the workflow."""
        return {
            "research": ResearchAgent(),
            "content": ContentAgent(),
            "design": DesignAgent(),
            "flow": FlowAgent()
        }
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow."""
        # Create the state graph
        workflow = StateGraph(AgentState)
        
        # Add nodes for each agent
        workflow.add_node("research", self._research_node)
        workflow.add_node("content", self._content_node)
        workflow.add_node("design", self._design_node)
        workflow.add_node("flow", self._flow_node)
        workflow.add_node("finalize", self._finalize_node)
        
        # Define the workflow edges
        workflow.set_entry_point("research")
        
        # Sequential flow with conditional branching
        workflow.add_edge("research", "content")
        workflow.add_edge("content", "design")
        workflow.add_edge("design", "flow")
        workflow.add_edge("flow", "finalize")
        workflow.add_edge("finalize", END)
        
        # Compile the graph
        return workflow.compile(checkpointer=self.checkpointer)
    
    async def _research_node(self, state: AgentState) -> AgentState:
        """Execute research agent."""
        await self._emit_progress(state.presentation_id, "research", 0.1, "Researching topic and gathering information...")
        
        try:
            state = await self.agents["research"].execute(state)
            await self._emit_progress(state.presentation_id, "research", 0.25, "Research completed successfully")
            return state
        except Exception as e:
            state.errors.append(f"Research failed: {str(e)}")
            await self._emit_progress(state.presentation_id, "research", 0.25, f"Research completed with warnings: {str(e)}")
            return state
    
    async def _content_node(self, state: AgentState) -> AgentState:
        """Execute content generation agent."""
        await self._emit_progress(state.presentation_id, "content", 0.3, "Generating presentation outline and content...")
        
        try:
            state = await self.agents["content"].execute(state)
            await self._emit_progress(state.presentation_id, "content", 0.6, f"Generated {len(state.slides)} slides successfully")
            return state
        except Exception as e:
            state.errors.append(f"Content generation failed: {str(e)}")
            await self._emit_progress(state.presentation_id, "content", 0.6, f"Content generation completed with errors: {str(e)}")
            return state
    
    async def _design_node(self, state: AgentState) -> AgentState:
        """Execute design agent."""
        await self._emit_progress(state.presentation_id, "design", 0.65, "Creating visual design and layout...")
        
        try:
            state = await self.agents["design"].execute(state)
            await self._emit_progress(state.presentation_id, "design", 0.8, "Design theme and layouts created")
            return state
        except Exception as e:
            state.errors.append(f"Design generation failed: {str(e)}")
            await self._emit_progress(state.presentation_id, "design", 0.8, f"Design completed with warnings: {str(e)}")
            return state
    
    async def _flow_node(self, state: AgentState) -> AgentState:
        """Execute flow optimization agent."""
        await self._emit_progress(state.presentation_id, "flow", 0.85, "Optimizing presentation flow and structure...")
        
        try:
            state = await self.agents["flow"].execute(state)
            await self._emit_progress(state.presentation_id, "flow", 0.95, "Flow optimization completed")
            return state
        except Exception as e:
            state.errors.append(f"Flow optimization failed: {str(e)}")
            await self._emit_progress(state.presentation_id, "flow", 0.95, f"Flow optimization completed with warnings: {str(e)}")
            return state
    
    async def _finalize_node(self, state: AgentState) -> AgentState:
        """Finalize the presentation generation."""
        await self._emit_progress(state.presentation_id, "finalize", 0.98, "Finalizing presentation...")
        
        # Perform final validation and cleanup
        state = await self._validate_final_presentation(state)
        
        await self._emit_progress(state.presentation_id, "finalize", 1.0, "Presentation generation completed!")
        return state
    
    async def _validate_final_presentation(self, state: AgentState) -> AgentState:
        """Perform final validation of the generated presentation."""
        validation_errors = []
        
        # Check if we have slides
        if not state.slides:
            validation_errors.append("No slides were generated")
        
        # Check if we have a design theme
        if not state.design_theme:
            validation_errors.append("No design theme was created")
        
        # Check slide content quality
        for i, slide in enumerate(state.slides):
            if not slide.title.strip():
                validation_errors.append(f"Slide {i+1} has no title")
            if not slide.content.strip() and not slide.bullet_points:
                validation_errors.append(f"Slide {i+1} has no content")
        
        # Add validation errors to state
        state.errors.extend(validation_errors)
        
        return state
    
    async def generate_presentation(self, request: PresentationRequest, presentation_id: str) -> AgentState:
        """Generate a complete presentation using the workflow."""
        # Create initial state
        initial_state = AgentState(
            presentation_id=presentation_id,
            request=request,
            current_step="start"
        )
        
        # Configure the workflow for this run
        config = {
            "configurable": {
                "thread_id": presentation_id,
                "checkpoint_ns": "presentation_generation"
            }
        }
        
        try:
            # Execute the workflow
            final_state = await self.graph.ainvoke(initial_state, config=config)
            return final_state
            
        except Exception as e:
            # Handle workflow-level errors
            initial_state.errors.append(f"Workflow execution failed: {str(e)}")
            await self._emit_progress(presentation_id, "error", 0.0, f"Generation failed: {str(e)}")
            return initial_state
    
    async def generate_presentation_stream(self, request: PresentationRequest, presentation_id: str):
        """Generate a presentation with streaming updates."""
        # Create initial state
        initial_state = AgentState(
            presentation_id=presentation_id,
            request=request,
            current_step="start"
        )
        
        # Configure the workflow for this run
        config = {
            "configurable": {
                "thread_id": presentation_id,
                "checkpoint_ns": "presentation_generation"
            }
        }
        
        try:
            # Stream the workflow execution
            async for event in self.graph.astream(initial_state, config=config):
                # Emit the current state
                if event and isinstance(event, dict):
                    for node_name, node_state in event.items():
                        if isinstance(node_state, AgentState):
                            yield StreamingResponse(
                                presentation_id=presentation_id,
                                step=node_name,
                                progress=self._calculate_progress(node_name),
                                message=f"Completed {node_name} step",
                                data={
                                    "slides_count": len(node_state.slides),
                                    "errors_count": len(node_state.errors),
                                    "completed_agents": node_state.completed_agents
                                }
                            )
            
        except Exception as e:
            yield StreamingResponse(
                presentation_id=presentation_id,
                step="error",
                progress=0.0,
                message=f"Generation failed: {str(e)}"
            )
    
    def _calculate_progress(self, node_name: str) -> float:
        """Calculate progress based on current node."""
        progress_map = {
            "research": 0.25,
            "content": 0.6,
            "design": 0.8,
            "flow": 0.95,
            "finalize": 1.0
        }
        return progress_map.get(node_name, 0.0)
    
    async def _emit_progress(self, presentation_id: str, step: str, progress: float, message: str):
        """Emit progress updates to registered callbacks."""
        response = StreamingResponse(
            presentation_id=presentation_id,
            step=step,
            progress=progress,
            message=message
        )
        
        # Call all registered streaming callbacks
        for callback in self.streaming_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(response)
                else:
                    callback(response)
            except Exception as e:
                print(f"Error in streaming callback: {e}")
    
    def add_streaming_callback(self, callback):
        """Add a callback for streaming updates."""
        self.streaming_callbacks.append(callback)
    
    def remove_streaming_callback(self, callback):
        """Remove a streaming callback."""
        if callback in self.streaming_callbacks:
            self.streaming_callbacks.remove(callback)
    
    async def get_workflow_state(self, presentation_id: str) -> Optional[AgentState]:
        """Get the current state of a workflow run."""
        config = {
            "configurable": {
                "thread_id": presentation_id,
                "checkpoint_ns": "presentation_generation"
            }
        }
        
        try:
            # Get the latest checkpoint
            checkpoint = await self.graph.aget_state(config)
            if checkpoint and checkpoint.values:
                return checkpoint.values
        except Exception as e:
            print(f"Error getting workflow state: {e}")
        
        return None
    
    async def resume_workflow(self, presentation_id: str) -> Optional[AgentState]:
        """Resume a paused or failed workflow."""
        config = {
            "configurable": {
                "thread_id": presentation_id,
                "checkpoint_ns": "presentation_generation"
            }
        }
        
        try:
            # Resume from the last checkpoint
            final_state = await self.graph.ainvoke(None, config=config)
            return final_state
        except Exception as e:
            print(f"Error resuming workflow: {e}")
            return None


# Global workflow instance
presentation_workflow = PresentationWorkflow()
