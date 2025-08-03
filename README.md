# 🎯 AI Presentation Generator

A sophisticated multi-agent AI system that automatically generates professional presentations using advanced language models and intelligent workflow orchestration.

## 🌟 Features

- **🤖 Multi-Agent Architecture**: 4 specialized AI agents working in harmony
- **🔄 Real-time Streaming**: Watch your presentation being created live
- **📊 Quality Evaluation**: ROUGE, BLEU, and custom metrics for content quality
- **🎨 Professional Design**: Automated styling and visual consistency
- **📱 Modern Web Interface**: Responsive, user-friendly frontend
- **🔌 Multiple AI Providers**: Support for OpenAI, Anthropic, and Google models
- **📈 RAG Integration**: Enhanced content quality with retrieval-augmented generation
- **🚀 Production Ready**: Docker support and comprehensive API documentation

## 🏗️ Architecture

### Multi-Agent System
1. **Research Agent**: Gathers relevant information using RAG
2. **Content Agent**: Creates structured, engaging slide content
3. **Design Agent**: Applies professional styling and layouts
4. **Flow Agent**: Ensures logical progression and narrative coherence

### Technology Stack
- **Backend**: Python 3.9+, FastAPI, LangChain, LangGraph
- **AI/ML**: OpenAI GPT, Anthropic Claude, Google Gemini
- **Database**: ChromaDB (Vector), SQLite (Metadata)
- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5
- **Deployment**: Docker, Docker Compose

## 🚀 Quick Start

### Prerequisites
- Python 3.9 or higher
- OpenAI API key (or other supported AI provider)
- Git

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/ai-presentation-generator.git
cd ai-presentation-generator
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your API keys
```

5. **Start the application**
```bash
python run.py
```

6. **Access the application**
- Frontend: http://localhost:8000/static/index.html
- API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

## 🔧 Configuration

### Environment Variables

```env
# API Keys
OPENAI_API_KEY=your_openai_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
GOOGLE_API_KEY=your_google_api_key_here

# AI Model Configuration
DEFAULT_LLM_PROVIDER=openai
DEFAULT_MODEL=gpt-3.5-turbo
TEMPERATURE=0.7
MAX_TOKENS=4000

# Application Settings
API_HOST=0.0.0.0
API_PORT=8000
DEBUG=True
LOG_LEVEL=INFO

# Database
DATABASE_URL=sqlite:///./presentations.db
VECTOR_DB_PATH=./data/vector_db
```

### Supported AI Providers

- **OpenAI**: GPT-3.5-turbo, GPT-4
- **Anthropic**: Claude-3-sonnet
- **Google**: Gemini-pro
- **Mock**: For testing without API costs

## 📖 Usage

### Web Interface

1. Navigate to `http://localhost:8000/static/index.html`
2. Fill out the presentation form:
   - **Topic**: Your presentation subject
   - **Audience**: Target audience (students, professionals, etc.)
   - **Duration**: Presentation length in minutes
   - **Slide Count**: Number of slides (3-50)
   - **Style**: Presentation style (professional, academic, creative, casual, corporate)
3. Click "Generate Presentation"
4. Watch real-time progress as AI agents work
5. View and download your completed presentation

### API Usage

```python
import requests

# Create presentation
response = requests.post("http://localhost:8000/api/v1/presentations", json={
    "topic": "Machine Learning Fundamentals",
    "audience": "students",
    "duration": 20,
    "slide_count": 8,
    "style": "academic"
})

presentation_id = response.json()["id"]

# Check status
status = requests.get(f"http://localhost:8000/api/v1/presentations/{presentation_id}")
print(status.json())
```

## 🐳 Docker Deployment

### Using Docker Compose

```bash
# Build and start services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Manual Docker Build

```bash
# Build image
docker build -t ai-presentation-generator .

# Run container
docker run -p 8000:8000 --env-file .env ai-presentation-generator
```

## 📊 API Documentation

### Core Endpoints

- `POST /api/v1/presentations` - Create new presentation
- `GET /api/v1/presentations/{id}` - Get presentation details
- `GET /api/v1/presentations/{id}/stream` - Stream generation progress
- `GET /api/v1/presentations/{id}/export` - Export presentation
- `POST /api/v1/presentations/{id}/evaluate` - Evaluate quality metrics

### Response Format

```json
{
  "metadata": {
    "id": "uuid",
    "title": "Presentation Title",
    "status": "completed",
    "created_at": "2025-01-01T00:00:00Z"
  },
  "slides": [
    {
      "title": "Slide Title",
      "content": "Slide content...",
      "slide_type": "title_slide",
      "design_notes": "Design specifications"
    }
  ],
  "quality_metrics": {
    "overall_quality": 0.85,
    "content_quality": 0.88,
    "coherence_score": 0.82
  }
}
```

## 🧪 Testing

### Run Tests
```bash
# Unit tests
python -m pytest tests/

# Integration tests
python test_workflow.py

# API tests
python -m pytest tests/test_api.py
```

### Mock Mode for Testing
Set `DEFAULT_LLM_PROVIDER=mock` in `.env` to test without API costs.

## 📈 Performance Metrics

- **Generation Time**: 2-5 minutes for 10-slide presentation
- **Quality Scores**: Consistently high ROUGE and BLEU scores
- **Scalability**: Async architecture supports concurrent requests
- **Reliability**: Fallback mechanisms for AI provider failures

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request


## 🙏 Acknowledgments

- [LangChain](https://langchain.com/) for the AI framework
- [LangGraph](https://langchain-ai.github.io/langgraph/) for workflow orchestration
- [FastAPI](https://fastapi.tiangolo.com/) for the web framework
- [ChromaDB](https://www.trychroma.com/) for vector storage



---


