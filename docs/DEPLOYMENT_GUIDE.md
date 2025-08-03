# AI Presentation Generator - Deployment Guide

## Overview

This guide covers deploying the AI Presentation Generator in various environments, from local development to production cloud deployments.

## Prerequisites

- Docker and Docker Compose
- Python 3.11+ (for local development)
- API keys for LLM providers (OpenAI, Anthropic, or Google)
- At least 4GB RAM and 2 CPU cores recommended

## Quick Start with Docker

### 1. Clone and Setup

```bash
git clone <repository-url>
cd ai-presentation-generator
cp .env.example .env
```

### 2. Configure Environment

Edit `.env` file with your API keys:

```bash
# Required: At least one LLM provider
OPENAI_API_KEY=your_openai_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
GOOGLE_API_KEY=your_google_api_key_here

# Application settings
DEFAULT_LLM_PROVIDER=openai
DEBUG=False
LOG_LEVEL=INFO

# Security (change in production)
SECRET_KEY=your_secure_secret_key_here
```

### 3. Deploy with Docker Compose

```bash
# Full deployment with monitoring
docker-compose up -d

# Minimal deployment (app only)
docker-compose up -d app
```

### 4. Verify Deployment

```bash
# Check health
curl http://localhost:8000/health

# View logs
docker-compose logs -f app

# Access web interface
open http://localhost:8000
```

## Local Development Setup

### 1. Python Environment

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Environment Configuration

```bash
cp .env.example .env
# Edit .env with your settings
```

### 3. Initialize Database

```bash
# Create directories
mkdir -p data/vector_db logs

# Run database migrations (if using Alembic)
alembic upgrade head
```

### 4. Start Development Server

```bash
# Start with auto-reload
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# Or use the development script
python -m src.api.main
```

## Production Deployment

### Cloud Platforms

#### AWS Deployment

1. **ECS with Fargate**

```yaml
# ecs-task-definition.json
{
  "family": "ai-presentation-generator",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "1024",
  "memory": "2048",
  "executionRoleArn": "arn:aws:iam::account:role/ecsTaskExecutionRole",
  "containerDefinitions": [
    {
      "name": "app",
      "image": "your-registry/ai-presentation-generator:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "DATABASE_URL",
          "value": "postgresql://user:pass@rds-endpoint/db"
        }
      ],
      "secrets": [
        {
          "name": "OPENAI_API_KEY",
          "valueFrom": "arn:aws:secretsmanager:region:account:secret:openai-key"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/ai-presentation-generator",
          "awslogs-region": "us-west-2",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

2. **Application Load Balancer**

```bash
# Create ALB
aws elbv2 create-load-balancer \
  --name ai-presentation-alb \
  --subnets subnet-12345 subnet-67890 \
  --security-groups sg-12345

# Create target group
aws elbv2 create-target-group \
  --name ai-presentation-targets \
  --protocol HTTP \
  --port 8000 \
  --vpc-id vpc-12345 \
  --health-check-path /health
```

#### Google Cloud Platform

1. **Cloud Run Deployment**

```yaml
# cloudrun.yaml
apiVersion: serving.knative.dev/v1
kind: Service
metadata:
  name: ai-presentation-generator
  annotations:
    run.googleapis.com/ingress: all
spec:
  template:
    metadata:
      annotations:
        autoscaling.knative.dev/maxScale: "10"
        run.googleapis.com/cpu-throttling: "false"
    spec:
      containerConcurrency: 10
      containers:
      - image: gcr.io/project-id/ai-presentation-generator
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          value: "postgresql://user:pass@/db?host=/cloudsql/project:region:instance"
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: openai-key
              key: api-key
        resources:
          limits:
            cpu: "2"
            memory: "4Gi"
```

```bash
# Deploy to Cloud Run
gcloud run deploy ai-presentation-generator \
  --image gcr.io/project-id/ai-presentation-generator \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated
```

#### Azure Container Instances

```yaml
# azure-container-group.yaml
apiVersion: 2019-12-01
location: eastus
name: ai-presentation-generator
properties:
  containers:
  - name: app
    properties:
      image: your-registry/ai-presentation-generator:latest
      ports:
      - port: 8000
        protocol: TCP
      environmentVariables:
      - name: DATABASE_URL
        value: postgresql://user:pass@server.postgres.database.azure.com/db
      - name: OPENAI_API_KEY
        secureValue: your-api-key
      resources:
        requests:
          cpu: 1
          memoryInGB: 2
  osType: Linux
  ipAddress:
    type: Public
    ports:
    - protocol: TCP
      port: 8000
```

### Kubernetes Deployment

1. **Deployment Manifest**

```yaml
# k8s-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-presentation-generator
spec:
  replicas: 3
  selector:
    matchLabels:
      app: ai-presentation-generator
  template:
    metadata:
      labels:
        app: ai-presentation-generator
    spec:
      containers:
      - name: app
        image: your-registry/ai-presentation-generator:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-secret
              key: url
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: llm-secrets
              key: openai-key
        resources:
          requests:
            cpu: 500m
            memory: 1Gi
          limits:
            cpu: 1
            memory: 2Gi
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: ai-presentation-service
spec:
  selector:
    app: ai-presentation-generator
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: LoadBalancer
```

2. **Deploy to Kubernetes**

```bash
# Create secrets
kubectl create secret generic llm-secrets \
  --from-literal=openai-key=your-key \
  --from-literal=anthropic-key=your-key

kubectl create secret generic db-secret \
  --from-literal=url=postgresql://user:pass@host/db

# Deploy application
kubectl apply -f k8s-deployment.yaml

# Check status
kubectl get pods -l app=ai-presentation-generator
kubectl get service ai-presentation-service
```

## Database Configuration

### SQLite (Development)

```bash
DATABASE_URL=sqlite:///./data/presentations.db
```

### PostgreSQL (Production)

```bash
# Install PostgreSQL dependencies
pip install psycopg2-binary

# Configure connection
DATABASE_URL=postgresql://user:password@host:5432/database
```

### Database Migrations

```bash
# Initialize Alembic (if not done)
alembic init alembic

# Create migration
alembic revision --autogenerate -m "Initial migration"

# Apply migrations
alembic upgrade head
```

## Monitoring and Observability

### Prometheus Metrics

The application exposes metrics at `/metrics`:

```bash
# Scrape metrics
curl http://localhost:8000/metrics
```

### Grafana Dashboard

Import the provided dashboard configuration:

```json
{
  "dashboard": {
    "title": "AI Presentation Generator",
    "panels": [
      {
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total[5m])"
          }
        ]
      },
      {
        "title": "Generation Time",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(presentation_generation_duration_seconds_bucket[5m]))"
          }
        ]
      }
    ]
  }
}
```

### Logging

Configure structured logging:

```bash
# Set log level
LOG_LEVEL=INFO

# Enable JSON logging for production
DEBUG=False

# Log aggregation with ELK stack
docker run -d \
  --name elasticsearch \
  -p 9200:9200 \
  -e "discovery.type=single-node" \
  elasticsearch:7.14.0

docker run -d \
  --name kibana \
  -p 5601:5601 \
  --link elasticsearch:elasticsearch \
  kibana:7.14.0
```

## Security Considerations

### API Security

1. **Rate Limiting**

```nginx
# Nginx rate limiting
limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;

location /api/ {
    limit_req zone=api burst=20 nodelay;
}
```

2. **CORS Configuration**

```python
# Configure CORS for production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)
```

3. **HTTPS/TLS**

```nginx
# SSL configuration
server {
    listen 443 ssl http2;
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
}
```

### Environment Security

```bash
# Use secrets management
export OPENAI_API_KEY=$(aws secretsmanager get-secret-value \
  --secret-id openai-api-key \
  --query SecretString --output text)

# Restrict file permissions
chmod 600 .env
chown app:app .env
```

## Performance Optimization

### Caching

```bash
# Enable Redis caching
REDIS_URL=redis://localhost:6379/0
ENABLE_CACHING=True
CACHE_TTL=3600
```

### Database Optimization

```sql
-- Create indexes for better performance
CREATE INDEX idx_presentations_status ON presentations(status);
CREATE INDEX idx_presentations_created_at ON presentations(created_at);
```

### Load Balancing

```yaml
# HAProxy configuration
global
    daemon

defaults
    mode http
    timeout connect 5000ms
    timeout client 50000ms
    timeout server 50000ms

frontend ai_presentation_frontend
    bind *:80
    default_backend ai_presentation_backend

backend ai_presentation_backend
    balance roundrobin
    server app1 app1:8000 check
    server app2 app2:8000 check
    server app3 app3:8000 check
```

## Troubleshooting

### Common Issues

1. **Memory Issues**

```bash
# Increase container memory
docker run -m 4g your-image

# Monitor memory usage
docker stats
```

2. **API Key Issues**

```bash
# Verify API keys
curl -H "Authorization: Bearer $OPENAI_API_KEY" \
  https://api.openai.com/v1/models

# Check environment variables
docker exec container env | grep API_KEY
```

3. **Database Connection Issues**

```bash
# Test database connection
python -c "
import sqlalchemy
engine = sqlalchemy.create_engine('$DATABASE_URL')
print(engine.execute('SELECT 1').scalar())
"
```

### Health Checks

```bash
# Application health
curl -f http://localhost:8000/health || exit 1

# Database health
curl -f http://localhost:8000/api/v1/presentations?limit=1 || exit 1

# LLM provider health
curl -f http://localhost:8000/api/v1/metrics || exit 1
```

## Backup and Recovery

### Database Backup

```bash
# PostgreSQL backup
pg_dump $DATABASE_URL > backup.sql

# Restore
psql $DATABASE_URL < backup.sql
```

### Application Data

```bash
# Backup vector database
tar -czf vector_db_backup.tar.gz data/vector_db/

# Backup logs
tar -czf logs_backup.tar.gz logs/
```

## Scaling Considerations

- **Horizontal Scaling**: Use load balancers and multiple instances
- **Database Scaling**: Consider read replicas for PostgreSQL
- **Caching**: Implement Redis for session and response caching
- **CDN**: Use CloudFront or similar for static assets
- **Auto-scaling**: Configure based on CPU/memory metrics

For production deployments, consider implementing CI/CD pipelines, automated testing, and infrastructure as code using tools like Terraform or CloudFormation.
