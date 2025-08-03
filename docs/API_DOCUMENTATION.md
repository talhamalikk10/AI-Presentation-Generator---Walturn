# AI Presentation Generator - API Documentation

## Overview

The AI Presentation Generator provides a comprehensive RESTful API for creating, managing, and evaluating AI-generated presentations. The API supports real-time streaming, advanced evaluation metrics, and multiple export formats.

## Base URL

```
http://localhost:8000/api/v1
```

## Authentication

Currently, the API does not require authentication. In production, implement appropriate authentication mechanisms.

## Endpoints

### Health Check

#### GET /health
Check the health status of the API.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-07-31T17:50:00Z",
  "version": "1.0.0"
}
```

### Presentations

#### POST /api/v1/presentations
Create a new presentation.

**Request Body:**
```json
{
  "topic": "Machine Learning in Healthcare",
  "audience": "Medical Professionals",
  "duration": 20,
  "slide_count": 10,
  "style": "professional",
  "key_points": [
    "AI applications in diagnosis",
    "Predictive analytics for patient care",
    "Ethical considerations"
  ],
  "include_charts": true,
  "include_images": true,
  "language": "en"
}
```

**Response:**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "Presentation: Machine Learning in Healthcare",
  "status": "pending",
  "created_at": "2025-07-31T17:50:00Z",
  "updated_at": "2025-07-31T17:50:00Z",
  "request": {
    "topic": "Machine Learning in Healthcare",
    "audience": "Medical Professionals",
    "duration": 20,
    "style": "professional"
  }
}
```

#### GET /api/v1/presentations/{presentation_id}
Get a specific presentation by ID.

**Response:**
```json
{
  "metadata": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "title": "Presentation: Machine Learning in Healthcare",
    "status": "completed",
    "created_at": "2025-07-31T17:50:00Z",
    "generation_time": 45.2,
    "quality_scores": {
      "overall_quality": 0.85,
      "coherence_score": 0.82,
      "engagement_score": 0.78
    }
  },
  "slides": [
    {
      "title": "Introduction to ML in Healthcare",
      "content": "Machine learning is transforming healthcare...",
      "bullet_points": [
        "Improved diagnostic accuracy",
        "Personalized treatment plans",
        "Predictive analytics"
      ],
      "speaker_notes": "Start with a compelling statistic...",
      "slide_type": "title",
      "design_hints": {
        "layout": "title_slide",
        "visual_elements": ["background_image", "logo"]
      }
    }
  ],
  "outline": [
    "Introduction to ML in Healthcare",
    "Current Applications",
    "Future Opportunities",
    "Conclusion"
  ],
  "design_theme": {
    "color_scheme": {
      "primary": "#2E3B4E",
      "secondary": "#4A90A4",
      "accent": "#F39C12",
      "background": "#FFFFFF"
    },
    "typography": {
      "heading_font": "Arial",
      "body_font": "Arial"
    }
  }
}
```

#### GET /api/v1/presentations/{presentation_id}/status
Get the generation status of a presentation.

**Response:**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "generating",
  "created_at": "2025-07-31T17:50:00Z",
  "updated_at": "2025-07-31T17:50:30Z",
  "generation_time": null,
  "slides_count": 0,
  "has_errors": false
}
```

#### GET /api/v1/presentations/{presentation_id}/stream
Stream real-time generation progress (Server-Sent Events).

**Response Stream:**
```
data: {"presentation_id": "550e8400-e29b-41d4-a716-446655440000", "step": "research", "progress": 0.25, "message": "Research completed successfully", "timestamp": "2025-07-31T17:50:30Z"}

data: {"presentation_id": "550e8400-e29b-41d4-a716-446655440000", "step": "content", "progress": 0.6, "message": "Generated 8 slides successfully", "timestamp": "2025-07-31T17:50:45Z"}

data: {"presentation_id": "550e8400-e29b-41d4-a716-446655440000", "step": "completed", "progress": 1.0, "message": "Presentation generation completed!", "timestamp": "2025-07-31T17:51:00Z"}
```

#### GET /api/v1/presentations
List all presentations with pagination.

**Query Parameters:**
- `skip` (int): Number of presentations to skip (default: 0)
- `limit` (int): Maximum number of presentations to return (default: 10)

**Response:**
```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "title": "Presentation: Machine Learning in Healthcare",
    "status": "completed",
    "created_at": "2025-07-31T17:50:00Z",
    "request": {
      "topic": "Machine Learning in Healthcare",
      "audience": "Medical Professionals"
    }
  }
]
```

#### DELETE /api/v1/presentations/{presentation_id}
Delete a presentation.

**Response:**
```json
{
  "message": "Presentation deleted successfully"
}
```

### Evaluation

#### POST /api/v1/presentations/{presentation_id}/evaluate
Evaluate presentation quality using AI metrics.

**Response:**
```json
{
  "rouge_1": 0.75,
  "rouge_2": 0.68,
  "rouge_l": 0.72,
  "bleu_score": 0.65,
  "coherence_score": 0.82,
  "engagement_score": 0.78,
  "visual_appeal": 0.85,
  "overall_quality": 0.79
}
```

### Export

#### GET /api/v1/presentations/{presentation_id}/export/{format}
Export presentation in various formats.

**Supported Formats:**
- `html`: HTML presentation
- `json`: JSON data
- `pptx`: PowerPoint (future)
- `pdf`: PDF (future)

**Response:**
File download with appropriate content-type and filename.

### Templates

#### GET /api/v1/templates
Get available presentation templates.

**Response:**
```json
{
  "templates": [
    {
      "id": "professional",
      "name": "Professional",
      "description": "Clean, business-focused design",
      "preview": "/static/templates/professional.png"
    },
    {
      "id": "creative",
      "name": "Creative",
      "description": "Vibrant, engaging design",
      "preview": "/static/templates/creative.png"
    }
  ]
}
```

### System Metrics

#### GET /api/v1/metrics
Get system performance metrics.

**Response:**
```json
{
  "total_presentations": 150,
  "active_generations": 3,
  "average_generation_time": 42.5,
  "system_status": "healthy"
}
```

## Data Models

### PresentationRequest

```json
{
  "topic": "string (required)",
  "audience": "string (required)",
  "duration": "integer (5-120, default: 15)",
  "slide_count": "integer (3-50, optional)",
  "style": "enum (professional|creative|academic|casual|corporate, default: professional)",
  "key_points": "array of strings (optional)",
  "include_charts": "boolean (default: true)",
  "include_images": "boolean (default: true)",
  "language": "string (default: 'en')"
}
```

### SlideContent

```json
{
  "title": "string",
  "content": "string",
  "bullet_points": "array of strings",
  "speaker_notes": "string",
  "slide_type": "enum (title|content|bullet_points|image_text|chart|quote|conclusion)",
  "design_hints": "object"
}
```

### EvaluationMetrics

```json
{
  "rouge_1": "float (0.0-1.0)",
  "rouge_2": "float (0.0-1.0)",
  "rouge_l": "float (0.0-1.0)",
  "bleu_score": "float (0.0-1.0)",
  "coherence_score": "float (0.0-1.0)",
  "engagement_score": "float (0.0-1.0)",
  "visual_appeal": "float (0.0-1.0)",
  "overall_quality": "float (0.0-1.0)"
}
```

## Error Handling

The API uses standard HTTP status codes:

- `200`: Success
- `201`: Created
- `400`: Bad Request
- `404`: Not Found
- `422`: Validation Error
- `500`: Internal Server Error

Error responses include detailed information:

```json
{
  "detail": "Error description",
  "error_type": "ValidationError",
  "timestamp": "2025-07-31T17:50:00Z"
}
```

## Rate Limiting

- API endpoints: 10 requests per second per IP
- Static files: 30 requests per second per IP
- Burst allowance: 20 requests

## WebSocket Support

The streaming endpoint (`/api/v1/presentations/{id}/stream`) supports WebSocket connections for real-time updates.

## Examples

### Creating a Presentation with cURL

```bash
curl -X POST "http://localhost:8000/api/v1/presentations" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "AI in Education",
    "audience": "Educators",
    "duration": 15,
    "style": "academic",
    "key_points": ["Personalized learning", "Automated grading", "Student analytics"]
  }'
```

### Streaming Progress with JavaScript

```javascript
const eventSource = new EventSource('/api/v1/presentations/123/stream');

eventSource.onmessage = function(event) {
  const data = JSON.parse(event.data);
  console.log(`Progress: ${data.progress * 100}% - ${data.message}`);
};

eventSource.onerror = function(event) {
  console.error('Stream error:', event);
  eventSource.close();
};
```

### Python Client Example

```python
import requests
import json

# Create presentation
response = requests.post(
    'http://localhost:8000/api/v1/presentations',
    json={
        'topic': 'Climate Change Solutions',
        'audience': 'Policy Makers',
        'duration': 30,
        'style': 'professional'
    }
)

presentation_id = response.json()['id']

# Poll for completion
import time
while True:
    status = requests.get(f'http://localhost:8000/api/v1/presentations/{presentation_id}/status')
    if status.json()['status'] == 'completed':
        break
    time.sleep(5)

# Get final presentation
presentation = requests.get(f'http://localhost:8000/api/v1/presentations/{presentation_id}')
print(json.dumps(presentation.json(), indent=2))
```

## Interactive Documentation

Visit `http://localhost:8000/docs` for interactive API documentation with Swagger UI, or `http://localhost:8000/redoc` for ReDoc documentation.
