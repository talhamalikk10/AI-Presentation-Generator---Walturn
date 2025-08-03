#!/usr/bin/env python3
"""
AI Presentation Generator - Demonstration Script

This script demonstrates the key features and capabilities of the AI Presentation Generator,
including multi-agent orchestration, streaming generation, evaluation metrics, and export functionality.
"""

import asyncio
import json
import time
import requests
from typing import Dict, Any
import argparse
from pathlib import Path


class PresentationGeneratorDemo:
    """Demonstration class for the AI Presentation Generator."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.api_base = f"{base_url}/api/v1"
        
    def print_header(self, title: str):
        """Print a formatted header."""
        print("\n" + "="*60)
        print(f" {title}")
        print("="*60)
    
    def print_step(self, step: str):
        """Print a formatted step."""
        print(f"\n🔹 {step}")
    
    def check_health(self) -> bool:
        """Check if the API is healthy."""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            if response.status_code == 200:
                data = response.json()
                print(f"✅ API is healthy - Status: {data['status']}")
                return True
            else:
                print(f"❌ API health check failed - Status: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Cannot connect to API: {e}")
            return False
    
    def create_sample_presentation(self) -> str:
        """Create a sample presentation and return its ID."""
        self.print_step("Creating sample presentation...")
        
        request_data = {
            "topic": "Artificial Intelligence in Modern Healthcare",
            "audience": "Healthcare Professionals and Medical Researchers",
            "duration": 25,
            "slide_count": 12,
            "style": "professional",
            "key_points": [
                "AI-powered diagnostic tools and imaging analysis",
                "Machine learning for drug discovery and development",
                "Predictive analytics for patient outcomes",
                "Ethical considerations and bias in medical AI",
                "Implementation challenges and solutions",
                "Future trends and emerging technologies"
            ],
            "include_charts": True,
            "include_images": True,
            "language": "en"
        }
        
        print(f"📋 Request Details:")
        print(f"   Topic: {request_data['topic']}")
        print(f"   Audience: {request_data['audience']}")
        print(f"   Duration: {request_data['duration']} minutes")
        print(f"   Slides: {request_data['slide_count']}")
        print(f"   Style: {request_data['style']}")
        print(f"   Key Points: {len(request_data['key_points'])} points")
        
        try:
            response = requests.post(
                f"{self.api_base}/presentations",
                json=request_data,
                timeout=30
            )
            
            if response.status_code == 200:
                metadata = response.json()
                presentation_id = metadata["id"]
                print(f"✅ Presentation created successfully!")
                print(f"   ID: {presentation_id}")
                print(f"   Title: {metadata['title']}")
                print(f"   Status: {metadata['status']}")
                return presentation_id
            else:
                print(f"❌ Failed to create presentation: {response.status_code}")
                print(f"   Error: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ Error creating presentation: {e}")
            return None
    
    def monitor_generation_progress(self, presentation_id: str) -> bool:
        """Monitor presentation generation progress."""
        self.print_step("Monitoring generation progress...")
        
        print("📊 Real-time progress monitoring:")
        start_time = time.time()
        
        try:
            # Use Server-Sent Events for real-time updates
            import sseclient
            
            url = f"{self.api_base}/presentations/{presentation_id}/stream"
            response = requests.get(url, stream=True, timeout=300)
            
            if response.status_code != 200:
                print(f"❌ Failed to start streaming: {response.status_code}")
                return False
            
            client = sseclient.SSEClient(response)
            
            for event in client.events():
                if event.data:
                    try:
                        data = json.loads(event.data)
                        progress = data.get('progress', 0) * 100
                        step = data.get('step', 'unknown')
                        message = data.get('message', '')
                        
                        # Create progress bar
                        bar_length = 30
                        filled_length = int(bar_length * data.get('progress', 0))
                        bar = '█' * filled_length + '-' * (bar_length - filled_length)
                        
                        print(f"\r   [{bar}] {progress:.1f}% - {step}: {message}", end='', flush=True)
                        
                        if progress >= 100 or step == 'completed':
                            print()  # New line
                            break
                            
                    except json.JSONDecodeError:
                        continue
            
            generation_time = time.time() - start_time
            print(f"✅ Generation completed in {generation_time:.1f} seconds")
            return True
            
        except ImportError:
            print("⚠️  sseclient not available, falling back to polling...")
            return self._poll_generation_progress(presentation_id, start_time)
        except Exception as e:
            print(f"\n❌ Error monitoring progress: {e}")
            return self._poll_generation_progress(presentation_id, start_time)
    
    def _poll_generation_progress(self, presentation_id: str, start_time: float) -> bool:
        """Fallback polling method for monitoring progress."""
        while True:
            try:
                response = requests.get(f"{self.api_base}/presentations/{presentation_id}/status")
                if response.status_code == 200:
                    status_data = response.json()
                    status = status_data['status']
                    
                    elapsed = time.time() - start_time
                    print(f"\r   Status: {status} (elapsed: {elapsed:.1f}s)", end='', flush=True)
                    
                    if status == 'completed':
                        print("\n✅ Generation completed!")
                        return True
                    elif status == 'failed':
                        print("\n❌ Generation failed!")
                        return False
                    
                    time.sleep(3)
                else:
                    print(f"\n❌ Error checking status: {response.status_code}")
                    return False
                    
            except Exception as e:
                print(f"\n❌ Error polling status: {e}")
                return False
    
    def display_presentation_details(self, presentation_id: str):
        """Display detailed presentation information."""
        self.print_step("Retrieving presentation details...")
        
        try:
            response = requests.get(f"{self.api_base}/presentations/{presentation_id}")
            if response.status_code == 200:
                presentation = response.json()
                
                print("📄 Presentation Overview:")
                metadata = presentation['metadata']
                print(f"   Title: {metadata['title']}")
                print(f"   Status: {metadata['status']}")
                print(f"   Created: {metadata['created_at']}")
                print(f"   Generation Time: {metadata.get('generation_time', 'N/A')} seconds")
                print(f"   Total Slides: {len(presentation['slides'])}")
                
                print("\n📋 Presentation Outline:")
                for i, outline_item in enumerate(presentation['outline'], 1):
                    print(f"   {i}. {outline_item}")
                
                print("\n🎨 Design Theme:")
                design_theme = presentation.get('design_theme', {})
                if 'color_scheme' in design_theme:
                    colors = design_theme['color_scheme']
                    print(f"   Primary Color: {colors.get('primary', 'N/A')}")
                    print(f"   Secondary Color: {colors.get('secondary', 'N/A')}")
                    print(f"   Background: {colors.get('background', 'N/A')}")
                
                print("\n📑 Sample Slides:")
                for i, slide in enumerate(presentation['slides'][:3], 1):
                    print(f"\n   Slide {i}: {slide['title']}")
                    print(f"   Type: {slide['slide_type']}")
                    print(f"   Content: {slide['content'][:100]}...")
                    if slide['bullet_points']:
                        print(f"   Bullet Points: {len(slide['bullet_points'])} items")
                
                if len(presentation['slides']) > 3:
                    print(f"\n   ... and {len(presentation['slides']) - 3} more slides")
                
                return presentation
            else:
                print(f"❌ Failed to retrieve presentation: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ Error retrieving presentation: {e}")
            return None
    
    def evaluate_presentation_quality(self, presentation_id: str):
        """Evaluate presentation quality using AI metrics."""
        self.print_step("Evaluating presentation quality...")
        
        try:
            print("🔍 Running quality evaluation (this may take a moment)...")
            response = requests.post(
                f"{self.api_base}/presentations/{presentation_id}/evaluate",
                timeout=60
            )
            
            if response.status_code == 200:
                metrics = response.json()
                
                print("📊 Quality Evaluation Results:")
                print(f"   Overall Quality: {metrics['overall_quality']:.1%}")
                print(f"   Content Quality (ROUGE-1): {metrics['rouge_1']:.1%}")
                print(f"   Content Quality (ROUGE-2): {metrics['rouge_2']:.1%}")
                print(f"   Content Quality (ROUGE-L): {metrics['rouge_l']:.1%}")
                print(f"   Content Generation (BLEU): {metrics['bleu_score']:.1%}")
                print(f"   Coherence Score: {metrics['coherence_score']:.1%}")
                print(f"   Engagement Score: {metrics['engagement_score']:.1%}")
                print(f"   Visual Appeal: {metrics['visual_appeal']:.1%}")
                
                # Provide feedback
                overall_score = metrics['overall_quality']
                if overall_score >= 0.8:
                    feedback = "🌟 Excellent quality! This presentation is ready for professional use."
                elif overall_score >= 0.6:
                    feedback = "👍 Good quality with room for minor improvements."
                elif overall_score >= 0.4:
                    feedback = "⚠️  Moderate quality. Consider refining content and structure."
                else:
                    feedback = "🔧 Needs improvement in multiple areas for better impact."
                
                print(f"\n💡 Feedback: {feedback}")
                return metrics
            else:
                print(f"❌ Failed to evaluate presentation: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ Error evaluating presentation: {e}")
            return None
    
    def export_presentation(self, presentation_id: str, format: str = "html"):
        """Export presentation in specified format."""
        self.print_step(f"Exporting presentation as {format.upper()}...")
        
        try:
            response = requests.get(
                f"{self.api_base}/presentations/{presentation_id}/export/{format}",
                timeout=30
            )
            
            if response.status_code == 200:
                filename = f"presentation_{presentation_id}.{format}"
                filepath = Path(filename)
                
                with open(filepath, 'wb') as f:
                    f.write(response.content)
                
                print(f"✅ Presentation exported successfully!")
                print(f"   File: {filepath.absolute()}")
                print(f"   Size: {len(response.content)} bytes")
                return str(filepath)
            else:
                print(f"❌ Failed to export presentation: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ Error exporting presentation: {e}")
            return None
    
    def demonstrate_system_metrics(self):
        """Demonstrate system metrics and monitoring."""
        self.print_step("Retrieving system metrics...")
        
        try:
            response = requests.get(f"{self.api_base}/metrics")
            if response.status_code == 200:
                metrics = response.json()
                
                print("📈 System Performance Metrics:")
                print(f"   Total Presentations: {metrics.get('total_presentations', 0)}")
                print(f"   Active Generations: {metrics.get('active_generations', 0)}")
                print(f"   Average Generation Time: {metrics.get('average_generation_time', 0):.1f}s")
                print(f"   System Status: {metrics.get('system_status', 'unknown')}")
                
                return metrics
            else:
                print(f"❌ Failed to retrieve metrics: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ Error retrieving metrics: {e}")
            return None
    
    def run_full_demonstration(self):
        """Run the complete demonstration."""
        self.print_header("AI Presentation Generator - Live Demonstration")
        
        print("🚀 Welcome to the AI Presentation Generator demonstration!")
        print("This demo showcases advanced AI agent orchestration, real-time streaming,")
        print("comprehensive evaluation metrics, and deployment-ready architecture.")
        
        # Step 1: Health Check
        self.print_step("Checking API health...")
        if not self.check_health():
            print("❌ Cannot proceed with demonstration - API is not available")
            return False
        
        # Step 2: Create Presentation
        presentation_id = self.create_sample_presentation()
        if not presentation_id:
            print("❌ Cannot proceed with demonstration - Failed to create presentation")
            return False
        
        # Step 3: Monitor Progress
        if not self.monitor_generation_progress(presentation_id):
            print("❌ Generation failed or timed out")
            return False
        
        # Step 4: Display Details
        presentation = self.display_presentation_details(presentation_id)
        if not presentation:
            return False
        
        # Step 5: Evaluate Quality
        metrics = self.evaluate_presentation_quality(presentation_id)
        
        # Step 6: Export Presentation
        exported_file = self.export_presentation(presentation_id, "html")
        
        # Step 7: System Metrics
        system_metrics = self.demonstrate_system_metrics()
        
        # Summary
        self.print_header("Demonstration Summary")
        print("✅ Successfully demonstrated all key features:")
        print("   🤖 Multi-agent AI orchestration (Research, Content, Design, Flow)")
        print("   📡 Real-time streaming with Server-Sent Events")
        print("   📊 Advanced evaluation metrics (ROUGE, BLEU, custom metrics)")
        print("   📤 Multiple export formats")
        print("   🔧 RESTful API with comprehensive documentation")
        print("   🐳 Docker containerization and deployment readiness")
        print("   📈 Performance monitoring and metrics")
        
        if exported_file:
            print(f"\n📁 Generated presentation saved as: {exported_file}")
            print("   You can open this file in a web browser to view the presentation.")
        
        print(f"\n🌐 API Documentation: {self.base_url}/docs")
        print(f"🎯 Interactive UI: {self.base_url}")
        
        return True


def main():
    """Main demonstration function."""
    parser = argparse.ArgumentParser(description="AI Presentation Generator Demonstration")
    parser.add_argument(
        "--url", 
        default="http://localhost:8000",
        help="Base URL of the API (default: http://localhost:8000)"
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Run a quick demonstration with minimal output"
    )
    
    args = parser.parse_args()
    
    demo = PresentationGeneratorDemo(args.url)
    
    try:
        success = demo.run_full_demonstration()
        if success:
            print("\n🎉 Demonstration completed successfully!")
            exit(0)
        else:
            print("\n❌ Demonstration failed!")
            exit(1)
    except KeyboardInterrupt:
        print("\n\n⏹️  Demonstration interrupted by user")
        exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error during demonstration: {e}")
        exit(1)


if __name__ == "__main__":
    main()
