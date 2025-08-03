"""
Test suite for the AI Presentation Generator API.
"""
import pytest
import asyncio
from httpx import AsyncClient
from fastapi.testclient import TestClient

from src.api.main import app
from src.models.presentation import PresentationRequest, PresentationStyle


class TestPresentationAPI:
    """Test cases for presentation API endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        return TestClient(app)
    
    @pytest.fixture
    def sample_request(self):
        """Sample presentation request for testing."""
        return {
            "topic": "Machine Learning in Healthcare",
            "audience": "Medical Professionals",
            "duration": 20,
            "slide_count": 8,
            "style": "professional",
            "key_points": [
                "AI applications in diagnosis",
                "Predictive analytics for patient care",
                "Ethical considerations"
            ],
            "include_charts": True,
            "include_images": True,
            "language": "en"
        }
    
    def test_root_endpoint(self, client):
        """Test root endpoint returns basic info."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data
        assert "status" in data
    
    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_create_presentation(self, client, sample_request):
        """Test creating a new presentation."""
        response = client.post("/api/v1/presentations", json=sample_request)
        assert response.status_code == 200
        
        data = response.json()
        assert "id" in data
        assert data["title"] == "Presentation: Machine Learning in Healthcare"
        assert data["status"] == "pending"
    
    def test_create_presentation_invalid_data(self, client):
        """Test creating presentation with invalid data."""
        invalid_request = {
            "topic": "",  # Empty topic
            "audience": "Test Audience",
            "duration": 200  # Too long
        }
        
        response = client.post("/api/v1/presentations", json=invalid_request)
        assert response.status_code == 422  # Validation error
    
    def test_get_presentation_not_found(self, client):
        """Test getting non-existent presentation."""
        response = client.get("/api/v1/presentations/nonexistent-id")
        assert response.status_code == 404
    
    def test_list_presentations(self, client):
        """Test listing presentations."""
        response = client.get("/api/v1/presentations")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)
    
    def test_list_presentations_with_pagination(self, client):
        """Test listing presentations with pagination."""
        response = client.get("/api/v1/presentations?skip=0&limit=5")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)
        assert len(data) <= 5
    
    def test_get_templates(self, client):
        """Test getting available templates."""
        response = client.get("/api/v1/templates")
        assert response.status_code == 200
        
        data = response.json()
        assert "templates" in data
        assert isinstance(data["templates"], list)
    
    def test_get_metrics(self, client):
        """Test getting system metrics."""
        response = client.get("/api/v1/metrics")
        assert response.status_code == 200
        
        data = response.json()
        assert "total_presentations" in data
        assert "system_status" in data


class TestPresentationModels:
    """Test cases for presentation data models."""
    
    def test_presentation_request_validation(self):
        """Test presentation request validation."""
        # Valid request
        valid_request = PresentationRequest(
            topic="Test Topic",
            audience="Test Audience",
            duration=15,
            style=PresentationStyle.PROFESSIONAL
        )
        assert valid_request.topic == "Test Topic"
        assert valid_request.duration == 15
        assert valid_request.style == PresentationStyle.PROFESSIONAL
    
    def test_presentation_request_defaults(self):
        """Test presentation request default values."""
        request = PresentationRequest(
            topic="Test Topic",
            audience="Test Audience"
        )
        assert request.duration == 15
        assert request.style == PresentationStyle.PROFESSIONAL
        assert request.include_charts is True
        assert request.include_images is True
        assert request.language == "en"
    
    def test_presentation_request_invalid_duration(self):
        """Test presentation request with invalid duration."""
        with pytest.raises(ValueError):
            PresentationRequest(
                topic="Test Topic",
                audience="Test Audience",
                duration=200  # Too long
            )


@pytest.mark.asyncio
class TestAsyncAPI:
    """Test cases for async API functionality."""
    
    async def test_async_client(self):
        """Test async client functionality."""
        async with AsyncClient(app=app, base_url="http://test") as ac:
            response = await ac.get("/health")
            assert response.status_code == 200


class TestAgentWorkflow:
    """Test cases for agent workflow functionality."""
    
    def test_agent_initialization(self):
        """Test agent initialization."""
        from src.agents.content_agent import ContentAgent
        from src.agents.research_agent import ResearchAgent
        from src.agents.design_agent import DesignAgent
        from src.agents.flow_agent import FlowAgent
        
        # Test agent creation
        content_agent = ContentAgent()
        assert content_agent.name == "content_agent"
        
        research_agent = ResearchAgent()
        assert research_agent.name == "research_agent"
        
        design_agent = DesignAgent()
        assert design_agent.name == "design_agent"
        
        flow_agent = FlowAgent()
        assert flow_agent.name == "flow_agent"
    
    def test_agent_state_validation(self):
        """Test agent state validation."""
        from src.agents.content_agent import ContentAgent
        from src.models.presentation import AgentState, PresentationRequest
        
        agent = ContentAgent()
        
        # Valid state
        valid_state = AgentState(
            presentation_id="test-id",
            request=PresentationRequest(
                topic="Test Topic",
                audience="Test Audience"
            )
        )
        assert agent.validate_state(valid_state) is True
        
        # Invalid state (missing request)
        invalid_state = AgentState(
            presentation_id="test-id",
            request=None
        )
        assert agent.validate_state(invalid_state) is False


class TestEvaluationService:
    """Test cases for evaluation service."""
    
    def test_evaluation_service_initialization(self):
        """Test evaluation service initialization."""
        from src.services.evaluation_service import EvaluationService
        
        service = EvaluationService()
        assert service.rouge_scorer is not None
        assert service.bleu_scorer is not None
    
    def test_metric_calculation(self):
        """Test individual metric calculations."""
        from src.services.evaluation_service import EvaluationService
        
        service = EvaluationService()
        
        # Test semantic similarity calculation
        similarity = service._calculate_semantic_similarity(
            "Machine learning is transforming healthcare",
            "AI is revolutionizing medical care"
        )
        assert 0.0 <= similarity <= 1.0
    
    def test_fallback_metrics(self):
        """Test fallback metrics creation."""
        from src.services.evaluation_service import EvaluationService
        
        service = EvaluationService()
        metrics = service._create_fallback_metrics()
        
        assert 0.0 <= metrics.rouge_1 <= 1.0
        assert 0.0 <= metrics.rouge_2 <= 1.0
        assert 0.0 <= metrics.rouge_l <= 1.0
        assert 0.0 <= metrics.bleu_score <= 1.0
        assert 0.0 <= metrics.coherence_score <= 1.0
        assert 0.0 <= metrics.engagement_score <= 1.0
        assert 0.0 <= metrics.visual_appeal <= 1.0
        assert 0.0 <= metrics.overall_quality <= 1.0


class TestUtilities:
    """Test cases for utility functions."""
    
    def test_logging_setup(self):
        """Test logging configuration."""
        from src.utils.logging import setup_logging, get_logger
        
        setup_logging("DEBUG")
        logger = get_logger("test")
        assert logger is not None
    
    def test_agent_logger(self):
        """Test agent-specific logger."""
        from src.utils.logging import get_agent_logger
        
        logger = get_agent_logger("test_agent")
        assert logger.agent_name == "test_agent"
    
    def test_config_validation(self):
        """Test configuration validation."""
        from src.core.config import get_llm_config
        
        # Test with default provider
        config = get_llm_config("openai")
        assert "temperature" in config
        assert "max_tokens" in config
        
        # Test with invalid provider
        with pytest.raises(ValueError):
            get_llm_config("invalid_provider")


# Fixtures for integration tests
@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_llm_response():
    """Mock LLM response for testing."""
    return {
        "content": "This is a test response from the LLM",
        "usage": {
            "prompt_tokens": 100,
            "completion_tokens": 50,
            "total_tokens": 150
        }
    }


# Performance tests
class TestPerformance:
    """Performance test cases."""
    
    def test_api_response_time(self, client):
        """Test API response time is reasonable."""
        import time
        
        start_time = time.time()
        response = client.get("/health")
        end_time = time.time()
        
        assert response.status_code == 200
        assert (end_time - start_time) < 1.0  # Should respond within 1 second
    
    def test_concurrent_requests(self, client):
        """Test handling of concurrent requests."""
        import concurrent.futures
        import threading
        
        def make_request():
            return client.get("/health")
        
        # Test with 10 concurrent requests
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(make_request) for _ in range(10)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # All requests should succeed
        assert all(result.status_code == 200 for result in results)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
