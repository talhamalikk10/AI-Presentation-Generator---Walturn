"""
Base agent class for the presentation generation system.
"""
import asyncio
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from langchain.schema import BaseMessage
from langchain.chat_models.base import BaseChatModel
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI

from ..core.config import settings, get_llm_config
from ..models.presentation import AgentState


class BaseAgent(ABC):
    """Base class for all presentation generation agents."""
    
    def __init__(self, name: str, llm_provider: Optional[str] = None):
        self.name = name
        self.llm_provider = llm_provider or settings.default_llm_provider
        self.llm = self._initialize_llm()
        self.cache = {} if settings.enable_caching else None
    
    def _initialize_llm(self) -> BaseChatModel:
        """Initialize the LLM based on the provider."""
        config = get_llm_config(self.llm_provider)
        
        if self.llm_provider == "openai":
            return ChatOpenAI(
                api_key=config["api_key"],
                model=config["model"],
                temperature=config["temperature"],
                max_tokens=config["max_tokens"],
            )
        elif self.llm_provider == "anthropic":
            return ChatAnthropic(
                api_key=config["api_key"],
                model=config["model"],
                temperature=config["temperature"],
                max_tokens=config["max_tokens"],
            )
        elif self.llm_provider == "google":
            return ChatGoogleGenerativeAI(
                api_key=config["api_key"],
                model=config["model"],
                temperature=config["temperature"],
                max_output_tokens=config["max_tokens"],
            )
        else:
            raise ValueError(f"Unsupported LLM provider: {self.llm_provider}")
    
    async def _get_cached_response(self, cache_key: str) -> Optional[str]:
        """Get cached response if caching is enabled."""
        if self.cache is not None and cache_key in self.cache:
            return self.cache[cache_key]
        return None
    
    async def _cache_response(self, cache_key: str, response: str) -> None:
        """Cache response if caching is enabled."""
        if self.cache is not None:
            self.cache[cache_key] = response
    
    async def _generate_response(self, messages: List[BaseMessage], cache_key: Optional[str] = None) -> str:
        """Generate response from LLM with optional caching."""
        if cache_key:
            cached = await self._get_cached_response(cache_key)
            if cached:
                return cached
        
        try:
            response = await self.llm.agenerate([messages])
            result = response.generations[0][0].text
            
            if cache_key:
                await self._cache_response(cache_key, result)
            
            return result
        except Exception as e:
            raise RuntimeError(f"LLM generation failed for {self.name}: {str(e)}")
    
    @abstractmethod
    async def execute(self, state: AgentState) -> AgentState:
        """Execute the agent's main functionality."""
        pass
    
    @abstractmethod
    def get_system_prompt(self) -> str:
        """Get the system prompt for this agent."""
        pass
    
    def validate_state(self, state: AgentState) -> bool:
        """Validate that the state contains required information for this agent."""
        return True
    
    async def handle_error(self, state: AgentState, error: Exception) -> AgentState:
        """Handle errors that occur during agent execution."""
        error_msg = f"Error in {self.name}: {str(error)}"
        state.errors.append(error_msg)
        return state


class AgentOrchestrator:
    """Orchestrates the execution of multiple agents."""
    
    def __init__(self):
        self.agents: Dict[str, BaseAgent] = {}
        self.execution_order: List[str] = []
    
    def register_agent(self, agent: BaseAgent, position: Optional[int] = None) -> None:
        """Register an agent with the orchestrator."""
        self.agents[agent.name] = agent
        
        if position is not None:
            self.execution_order.insert(position, agent.name)
        else:
            self.execution_order.append(agent.name)
    
    async def execute_workflow(self, initial_state: AgentState) -> AgentState:
        """Execute all agents in the defined order."""
        state = initial_state
        
        for agent_name in self.execution_order:
            if agent_name in state.completed_agents:
                continue
                
            agent = self.agents[agent_name]
            
            try:
                if not agent.validate_state(state):
                    raise ValueError(f"Invalid state for agent {agent_name}")
                
                state.current_step = agent_name
                state = await agent.execute(state)
                state.completed_agents.append(agent_name)
                
            except Exception as e:
                state = await agent.handle_error(state, e)
                # Continue with next agent even if one fails
                continue
        
        return state
    
    async def execute_parallel(self, state: AgentState, agent_names: List[str]) -> AgentState:
        """Execute multiple agents in parallel."""
        tasks = []
        
        for agent_name in agent_names:
            if agent_name in self.agents and agent_name not in state.completed_agents:
                agent = self.agents[agent_name]
                if agent.validate_state(state):
                    tasks.append(agent.execute(state.copy()))
        
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Merge results back into the main state
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    agent_name = agent_names[i]
                    await self.agents[agent_name].handle_error(state, result)
                else:
                    # Merge successful results
                    state = self._merge_states(state, result)
        
        return state
    
    def _merge_states(self, main_state: AgentState, partial_state: AgentState) -> AgentState:
        """Merge partial state results into the main state."""
        # This is a simplified merge - in practice, you might need more sophisticated merging logic
        main_state.slides.extend(partial_state.slides)
        main_state.outline.extend(partial_state.outline)
        main_state.design_theme.update(partial_state.design_theme)
        main_state.research_data.update(partial_state.research_data)
        main_state.quality_scores.update(partial_state.quality_scores)
        main_state.errors.extend(partial_state.errors)
        main_state.completed_agents.extend(partial_state.completed_agents)
        
        return main_state
