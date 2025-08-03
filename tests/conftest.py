"""
Pytest configuration and shared fixtures.
"""
import pytest
import asyncio
import tempfile
import os
from unittest.mock import Mock, AsyncMock
from pathlib import Path

# Set test environment variables
os.environ["TESTING"] = "true"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["VECTOR_DB_PATH"] = tempfile.mkdtemp()
os.environ["OPENAI_API_KEY"] = "test-key"
os.environ["DEBUG"] = "true"


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    yield loop
    loop.close()


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def mock_llm():
    """Mock LLM for testing."""
    mock = AsyncMock()
    mock.agenerate.return_value.generations = [[Mock(text="Test response")]]
    return mock


@pytest.fixture
def mock_embeddings():
    """Mock embeddings for testing."""
    mock = Mock()
    mock.embed_documents.return_value = [[0.1, 0.2, 0.3] for _ in range(5)]
    mock.embed_query.return_value = [0.1, 0.2, 0.3]
    return mock


@pytest.fixture
def sample_presentation_data():
    """Sample presentation data for testing."""
    return {
        "metadata": {
            "id": "test-presentation-id",
            "title": "Test Presentation",
            "status": "completed",
            "request": {
                "topic": "Test Topic",
                "audience": "Test Audience",
                "duration": 15,
                "style": "professional"
            }
        },
        "slides": [
            {
                "title": "Introduction",
                "content": "Welcome to our presentation",
                "bullet_points": ["Point 1", "Point 2"],
                "speaker_notes": "Introduction notes",
                "slide_type": "title"
            },
            {
                "title": "Main Content",
                "content": "This is the main content",
                "bullet_points": ["Key point 1", "Key point 2", "Key point 3"],
                "speaker_notes": "Main content notes",
                "slide_type": "content"
            }
        ],
        "outline": ["Introduction", "Main Content", "Conclusion"],
        "design_theme": {
            "color_scheme": {
                "primary": "#2E3B4E",
                "secondary": "#4A90A4",
                "background": "#FFFFFF"
            }
        }
    }


@pytest.fixture
def mock_vector_store():
    """Mock vector store for testing."""
    mock = Mock()
    mock.similarity_search.return_value = [
        Mock(page_content="Test document 1"),
        Mock(page_content="Test document 2")
    ]
    mock.add_texts.return_value = None
    mock.persist.return_value = None
    return mock


@pytest.fixture(autouse=True)
def setup_test_environment(monkeypatch):
    """Setup test environment variables."""
    monkeypatch.setenv("TESTING", "true")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("ENABLE_CACHING", "false")


@pytest.fixture
def mock_presentation_service():
    """Mock presentation service for testing."""
    service = Mock()
    service.create_presentation_metadata = AsyncMock()
    service.get_presentation = AsyncMock()
    service.list_presentations = AsyncMock(return_value=[])
    service.delete_presentation = AsyncMock(return_value=True)
    return service


@pytest.fixture
def mock_evaluation_service():
    """Mock evaluation service for testing."""
    service = Mock()
    service.evaluate_presentation = AsyncMock()
    return service


# Pytest configuration
def pytest_configure(config):
    """Configure pytest."""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "unit: marks tests as unit tests"
    )


def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers."""
    for item in items:
        # Add unit test marker by default
        if not any(marker.name in ["integration", "slow"] for marker in item.iter_markers()):
            item.add_marker(pytest.mark.unit)


# Custom assertions
def assert_valid_presentation_metadata(metadata):
    """Assert that presentation metadata is valid."""
    assert "id" in metadata
    assert "title" in metadata
    assert "status" in metadata
    assert "request" in metadata
    assert "created_at" in metadata


def assert_valid_slide_content(slide):
    """Assert that slide content is valid."""
    assert "title" in slide
    assert "content" in slide
    assert "bullet_points" in slide
    assert "speaker_notes" in slide
    assert "slide_type" in slide


def assert_valid_evaluation_metrics(metrics):
    """Assert that evaluation metrics are valid."""
    required_metrics = [
        "rouge_1", "rouge_2", "rouge_l", "bleu_score",
        "coherence_score", "engagement_score", "visual_appeal", "overall_quality"
    ]
    
    for metric in required_metrics:
        assert metric in metrics
        assert 0.0 <= metrics[metric] <= 1.0


# Add custom assertions to pytest namespace
pytest.assert_valid_presentation_metadata = assert_valid_presentation_metadata
pytest.assert_valid_slide_content = assert_valid_slide_content
pytest.assert_valid_evaluation_metrics = assert_valid_evaluation_metrics
