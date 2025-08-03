#!/usr/bin/env python3
"""
AI Presentation Generator - Quick Start Script

This script provides a simple way to start the application with proper configuration.
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path


def check_requirements():
    """Check if required dependencies are installed."""
    try:
        import uvicorn
        import fastapi
        import langchain
        import langgraph
        print("✅ All required dependencies are installed")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Please install requirements: pip install -r requirements.txt")
        return False


def check_environment():
    """Check if environment is properly configured."""
    required_vars = ["OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GOOGLE_API_KEY"]
    has_any_key = any(os.getenv(var) for var in required_vars)
    
    if not has_any_key:
        print("⚠️  Warning: No LLM API keys found in environment")
        print("Please set at least one of: OPENAI_API_KEY, ANTHROPIC_API_KEY, GOOGLE_API_KEY")
        print("Or copy .env.example to .env and configure your keys")
        return False
    
    print("✅ Environment configuration looks good")
    return True


def setup_directories():
    """Create necessary directories."""
    directories = ["data", "data/vector_db", "logs"]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
    
    print("✅ Directories created")


def run_tests():
    """Run the test suite."""
    print("🧪 Running tests...")
    try:
        result = subprocess.run([
            sys.executable, "-m", "pytest", 
            "tests/", "-v", "--tb=short"
        ], check=True)
        print("✅ All tests passed!")
        return True
    except subprocess.CalledProcessError:
        print("❌ Some tests failed")
        return False
    except FileNotFoundError:
        print("⚠️  pytest not found, skipping tests")
        return True


def start_application(host="0.0.0.0", port=8000, reload=False):
    """Start the FastAPI application."""
    print(f"🚀 Starting AI Presentation Generator on {host}:{port}")
    
    cmd = [
        sys.executable, "-m", "uvicorn",
        "src.api.main:app",
        "--host", host,
        "--port", str(port)
    ]
    
    if reload:
        cmd.append("--reload")
    
    try:
        subprocess.run(cmd, check=True)
    except KeyboardInterrupt:
        print("\n👋 Application stopped by user")
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to start application: {e}")
        sys.exit(1)


def run_demo():
    """Run the demonstration script."""
    print("🎬 Running demonstration...")
    try:
        subprocess.run([sys.executable, "demo.py"], check=True)
    except subprocess.CalledProcessError:
        print("❌ Demo failed")
        sys.exit(1)
    except FileNotFoundError:
        print("❌ demo.py not found")
        sys.exit(1)


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description="AI Presentation Generator - Quick Start")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload for development")
    parser.add_argument("--test", action="store_true", help="Run tests before starting")
    parser.add_argument("--demo", action="store_true", help="Run demonstration instead of starting server")
    parser.add_argument("--skip-checks", action="store_true", help="Skip environment checks")
    
    args = parser.parse_args()
    
    print("🎯 AI Presentation Generator - Quick Start")
    print("=" * 50)
    
    # Setup
    setup_directories()
    
    # Checks
    if not args.skip_checks:
        if not check_requirements():
            sys.exit(1)
        
        if not check_environment():
            response = input("Continue anyway? (y/N): ")
            if response.lower() != 'y':
                sys.exit(1)
    
    # Run tests if requested
    if args.test:
        if not run_tests():
            response = input("Tests failed. Continue anyway? (y/N): ")
            if response.lower() != 'y':
                sys.exit(1)
    
    # Run demo or start server
    if args.demo:
        run_demo()
    else:
        start_application(args.host, args.port, args.reload)


if __name__ == "__main__":
    main()
