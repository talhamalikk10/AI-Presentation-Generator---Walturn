"""
Logging configuration for the AI Presentation Generator.
"""
import logging
import sys
import time
from typing import Optional
import structlog
from pathlib import Path

from ..core.config import settings


def setup_logging(log_level: Optional[str] = None) -> None:
    """Setup structured logging for the application."""
    
    # Use provided log level or default from settings
    level = log_level or settings.log_level
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer() if not settings.debug else structlog.dev.ConsoleRenderer()
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper()),
    )
    
    # Set specific logger levels
    logging.getLogger("uvicorn").setLevel(logging.INFO)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    logging.getLogger("anthropic").setLevel(logging.WARNING)
    
    # Create logs directory if it doesn't exist
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    
    # Add file handler for production
    if not settings.debug:
        file_handler = logging.FileHandler(logs_dir / "app.log")
        file_handler.setLevel(logging.INFO)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(file_formatter)
        logging.getLogger().addHandler(file_handler)


def get_logger(name: str) -> structlog.BoundLogger:
    """Get a structured logger instance."""
    return structlog.get_logger(name)


class RequestLogger:
    """Middleware for logging HTTP requests."""
    
    def __init__(self):
        self.logger = get_logger("request")
    
    async def log_request(self, request, call_next):
        """Log incoming HTTP requests."""
        start_time = time.time()
        
        # Log request start
        self.logger.info(
            "Request started",
            method=request.method,
            url=str(request.url),
            client_ip=request.client.host if request.client else None
        )
        
        try:
            response = await call_next(request)
            
            # Log successful response
            duration = time.time() - start_time
            self.logger.info(
                "Request completed",
                method=request.method,
                url=str(request.url),
                status_code=response.status_code,
                duration=f"{duration:.3f}s"
            )
            
            return response
            
        except Exception as e:
            # Log error
            duration = time.time() - start_time
            self.logger.error(
                "Request failed",
                method=request.method,
                url=str(request.url),
                error=str(e),
                duration=f"{duration:.3f}s"
            )
            raise


class AgentLogger:
    """Logger for AI agent operations."""
    
    def __init__(self, agent_name: str):
        self.logger = get_logger(f"agent.{agent_name}")
        self.agent_name = agent_name
    
    def log_start(self, presentation_id: str, context: dict = None):
        """Log agent execution start."""
        self.logger.info(
            "Agent execution started",
            agent=self.agent_name,
            presentation_id=presentation_id,
            context=context or {}
        )
    
    def log_success(self, presentation_id: str, duration: float, result: dict = None):
        """Log successful agent execution."""
        self.logger.info(
            "Agent execution completed",
            agent=self.agent_name,
            presentation_id=presentation_id,
            duration=f"{duration:.3f}s",
            result=result or {}
        )
    
    def log_error(self, presentation_id: str, error: Exception, duration: float = None):
        """Log agent execution error."""
        self.logger.error(
            "Agent execution failed",
            agent=self.agent_name,
            presentation_id=presentation_id,
            error=str(error),
            error_type=type(error).__name__,
            duration=f"{duration:.3f}s" if duration else None
        )
    
    def log_warning(self, presentation_id: str, message: str, context: dict = None):
        """Log agent warning."""
        self.logger.warning(
            message,
            agent=self.agent_name,
            presentation_id=presentation_id,
            context=context or {}
        )


class PerformanceLogger:
    """Logger for performance metrics."""
    
    def __init__(self):
        self.logger = get_logger("performance")
    
    def log_generation_metrics(
        self, 
        presentation_id: str, 
        total_time: float,
        agent_times: dict,
        slide_count: int,
        token_usage: dict = None
    ):
        """Log presentation generation performance metrics."""
        self.logger.info(
            "Generation performance metrics",
            presentation_id=presentation_id,
            total_time=f"{total_time:.3f}s",
            time_per_slide=f"{total_time/slide_count:.3f}s" if slide_count > 0 else "N/A",
            slide_count=slide_count,
            agent_times=agent_times,
            token_usage=token_usage or {}
        )
    
    def log_api_metrics(
        self, 
        endpoint: str, 
        method: str,
        response_time: float,
        status_code: int,
        payload_size: int = None
    ):
        """Log API endpoint performance metrics."""
        self.logger.info(
            "API performance metrics",
            endpoint=endpoint,
            method=method,
            response_time=f"{response_time:.3f}s",
            status_code=status_code,
            payload_size=payload_size
        )
    
    def log_llm_metrics(
        self,
        provider: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        response_time: float,
        cache_hit: bool = False
    ):
        """Log LLM API call metrics."""
        self.logger.info(
            "LLM API metrics",
            provider=provider,
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            response_time=f"{response_time:.3f}s",
            cache_hit=cache_hit
        )


class EvaluationLogger:
    """Logger for evaluation metrics."""
    
    def __init__(self):
        self.logger = get_logger("evaluation")
    
    def log_evaluation_results(
        self,
        presentation_id: str,
        metrics: dict,
        evaluation_time: float
    ):
        """Log evaluation results."""
        self.logger.info(
            "Evaluation completed",
            presentation_id=presentation_id,
            metrics=metrics,
            evaluation_time=f"{evaluation_time:.3f}s"
        )
    
    def log_metric_calculation(
        self,
        presentation_id: str,
        metric_name: str,
        metric_value: float,
        calculation_time: float
    ):
        """Log individual metric calculation."""
        self.logger.debug(
            "Metric calculated",
            presentation_id=presentation_id,
            metric_name=metric_name,
            metric_value=metric_value,
            calculation_time=f"{calculation_time:.3f}s"
        )


# Global logger instances
request_logger = RequestLogger()
performance_logger = PerformanceLogger()
evaluation_logger = EvaluationLogger()


def get_agent_logger(agent_name: str) -> AgentLogger:
    """Get an agent-specific logger."""
    return AgentLogger(agent_name)
