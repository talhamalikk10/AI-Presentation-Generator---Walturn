"""
Research agent for retrieving relevant information using RAG.
"""
import json
import asyncio
from typing import List, Dict, Any, Optional
from langchain.schema import HumanMessage, SystemMessage
from langchain_openai import OpenAIEmbeddings
try:
    from langchain_chroma import Chroma
except ImportError:
    from langchain_community.vectorstores import Chroma
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import WebBaseLoader

from .base_agent import BaseAgent
from ..models.presentation import AgentState
from ..core.config import settings


class ResearchAgent(BaseAgent):
    """Agent responsible for researching and retrieving relevant information."""
    
    def __init__(self, llm_provider: str = None):
        super().__init__("research_agent", llm_provider)
        self.embeddings = OpenAIEmbeddings(api_key=settings.openai_api_key)
        self.vector_store = None
        self._initialize_vector_store()
    
    def _initialize_vector_store(self):
        """Initialize the vector store for RAG."""
        try:
            # Try to load existing vector store
            self.vector_store = Chroma(
                persist_directory=settings.vector_db_path,
                embedding_function=self.embeddings
            )
        except Exception:
            # Create new vector store if none exists
            self.vector_store = Chroma(
                persist_directory=settings.vector_db_path,
                embedding_function=self.embeddings
            )
    
    def get_system_prompt(self) -> str:
        """Get the system prompt for research tasks."""
        return """You are an expert research assistant specializing in gathering and synthesizing 
        information for presentations. Your role is to find relevant, accurate, and up-to-date 
        information that supports presentation content.
        
        Key responsibilities:
        1. Research topics thoroughly using available knowledge sources
        2. Identify key facts, statistics, and supporting evidence
        3. Find relevant examples, case studies, and real-world applications
        4. Synthesize information into presentation-ready insights
        5. Ensure information accuracy and credibility
        
        Guidelines:
        - Prioritize recent and authoritative sources
        - Focus on information that directly supports the presentation topic
        - Provide context and explanations for complex concepts
        - Include quantitative data and statistics when available
        - Suggest visual representations for data and concepts
        
        Always respond with structured JSON containing research findings."""
    
    async def execute(self, state: AgentState) -> AgentState:
        """Research relevant information for the presentation."""
        try:
            # Research main topic
            topic_research = await self._research_topic(state.request.topic)
            
            # Research key points if specified
            key_points_research = {}
            if state.request.key_points:
                for point in state.request.key_points:
                    key_points_research[point] = await self._research_topic(point)
            
            # Research audience-specific information
            audience_research = await self._research_audience_context(
                state.request.topic, 
                state.request.audience
            )
            
            # Store research data in state
            state.research_data = {
                "topic_research": topic_research,
                "key_points_research": key_points_research,
                "audience_research": audience_research,
                "supporting_data": await self._find_supporting_data(state.request.topic),
                "visual_suggestions": await self._suggest_visuals(state.request.topic)
            }
            
            return state
            
        except Exception as e:
            return await self.handle_error(state, e)
    
    async def _research_topic(self, topic: str) -> Dict[str, Any]:
        """Research a specific topic using RAG."""
        # Search vector store for relevant information
        relevant_docs = await self._search_vector_store(topic)
        
        # Generate research summary
        research_prompt = f"""
        Based on the following information about "{topic}", provide a comprehensive research summary:
        
        {self._format_documents(relevant_docs)}
        
        Generate a JSON response with:
        {{
            "key_facts": ["fact1", "fact2", "fact3"],
            "statistics": [
                {{"metric": "metric name", "value": "value", "source": "source"}},
            ],
            "examples": ["example1", "example2"],
            "trends": ["trend1", "trend2"],
            "challenges": ["challenge1", "challenge2"],
            "opportunities": ["opportunity1", "opportunity2"]
        }}
        
        Focus on information that would be valuable for a presentation audience.
        """
        
        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=research_prompt)
        ]
        
        cache_key = f"research_{hash(topic)}" if self.cache else None
        response = await self._generate_response(messages, cache_key)
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return self._create_fallback_research(topic)
    
    async def _research_audience_context(self, topic: str, audience: str) -> Dict[str, Any]:
        """Research audience-specific context and preferences."""
        prompt = f"""
        Research how to present "{topic}" effectively to "{audience}".
        
        Consider:
        - What does this audience care about most?
        - What level of technical detail is appropriate?
        - What examples and analogies would resonate?
        - What are their main concerns or interests?
        - What presentation style works best for this audience?
        
        Generate a JSON response with:
        {{
            "audience_interests": ["interest1", "interest2"],
            "technical_level": "beginner/intermediate/advanced",
            "preferred_examples": ["example type1", "example type2"],
            "key_concerns": ["concern1", "concern2"],
            "communication_style": "formal/casual/technical",
            "attention_span": "short/medium/long",
            "decision_factors": ["factor1", "factor2"]
        }}
        """
        
        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=prompt)
        ]
        
        cache_key = f"audience_{hash(topic + audience)}" if self.cache else None
        response = await self._generate_response(messages, cache_key)
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return self._create_fallback_audience_research(audience)
    
    async def _find_supporting_data(self, topic: str) -> Dict[str, Any]:
        """Find supporting data and statistics for the topic."""
        # This would typically integrate with external APIs or databases
        # For now, we'll use the LLM to suggest relevant data points
        
        prompt = f"""
        Suggest relevant data points, statistics, and metrics that would support a presentation on "{topic}".
        
        Generate a JSON response with:
        {{
            "key_metrics": [
                {{"name": "metric name", "typical_value": "value range", "importance": "why it matters"}},
            ],
            "industry_benchmarks": [
                {{"category": "category", "benchmark": "value", "context": "explanation"}},
            ],
            "data_sources": ["source1", "source2", "source3"],
            "visualization_types": ["chart type1", "chart type2"]
        }}
        """
        
        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=prompt)
        ]
        
        response = await self._generate_response(messages)
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {"key_metrics": [], "industry_benchmarks": [], "data_sources": [], "visualization_types": []}
    
    async def _suggest_visuals(self, topic: str) -> List[Dict[str, str]]:
        """Suggest visual elements that would enhance the presentation."""
        prompt = f"""
        Suggest visual elements that would enhance a presentation on "{topic}".
        
        Generate a JSON array of visual suggestions:
        [
            {{"type": "chart/image/diagram/infographic", "description": "what to show", "purpose": "why it helps"}},
        ]
        
        Include a variety of visual types that would make the presentation more engaging.
        """
        
        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=prompt)
        ]
        
        response = await self._generate_response(messages)
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return []
    
    async def _search_vector_store(self, query: str, k: int = 5) -> List[str]:
        """Search the vector store for relevant documents."""
        try:
            if self.vector_store._collection.count() == 0:
                # If vector store is empty, return empty results
                return []
            
            results = self.vector_store.similarity_search(query, k=k)
            return [doc.page_content for doc in results]
        except Exception:
            return []
    
    def _format_documents(self, docs: List[str]) -> str:
        """Format documents for inclusion in prompts."""
        if not docs:
            return "No specific documents found. Please use your general knowledge."
        
        formatted = "\n\n".join([f"Document {i+1}:\n{doc}" for i, doc in enumerate(docs)])
        return formatted[:4000]  # Limit to avoid token limits
    
    def _create_fallback_research(self, topic: str) -> Dict[str, Any]:
        """Create fallback research data when LLM fails."""
        return {
            "key_facts": [f"Key information about {topic}"],
            "statistics": [],
            "examples": [f"Example related to {topic}"],
            "trends": [f"Current trends in {topic}"],
            "challenges": [f"Common challenges in {topic}"],
            "opportunities": [f"Opportunities in {topic}"]
        }
    
    def _create_fallback_audience_research(self, audience: str) -> Dict[str, Any]:
        """Create fallback audience research data."""
        return {
            "audience_interests": ["General business interests"],
            "technical_level": "intermediate",
            "preferred_examples": ["Real-world case studies"],
            "key_concerns": ["ROI", "Implementation"],
            "communication_style": "professional",
            "attention_span": "medium",
            "decision_factors": ["Cost", "Benefits", "Risk"]
        }
    
    async def add_documents_to_vector_store(self, documents: List[str], metadata: List[Dict] = None):
        """Add documents to the vector store for future retrieval."""
        try:
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200
            )
            
            texts = []
            metadatas = []
            
            for i, doc in enumerate(documents):
                chunks = text_splitter.split_text(doc)
                texts.extend(chunks)
                
                doc_metadata = metadata[i] if metadata and i < len(metadata) else {}
                metadatas.extend([doc_metadata] * len(chunks))
            
            self.vector_store.add_texts(texts, metadatas=metadatas)
            self.vector_store.persist()
            
        except Exception as e:
            print(f"Error adding documents to vector store: {e}")
    
    def validate_state(self, state: AgentState) -> bool:
        """Validate that the state contains required information."""
        return state.request is not None and state.request.topic is not None
