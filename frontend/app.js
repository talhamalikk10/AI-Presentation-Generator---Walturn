/**
 * AI Presentation Generator - Frontend Application
 */

class PresentationGenerator {
    constructor() {
        this.apiBase = '/api/v1';
        this.currentPresentationId = null;
        this.eventSource = null;
        this.startTime = null;
        
        this.initializeEventListeners();
        this.loadPresentations();
    }
    
    initializeEventListeners() {
        // Form submission
        document.getElementById('presentationForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.generatePresentation();
        });
        
        // Button event listeners
        document.getElementById('refreshBtn').addEventListener('click', () => {
            this.loadPresentations();
        });
        
        document.getElementById('viewPresentationBtn').addEventListener('click', () => {
            this.viewPresentation(this.currentPresentationId);
        });
        
        document.getElementById('evaluateBtn').addEventListener('click', () => {
            this.evaluatePresentation(this.currentPresentationId);
        });
        
        document.getElementById('exportBtn').addEventListener('click', () => {
            this.exportPresentation(this.currentPresentationId, 'html');
        });
        
        document.getElementById('modalExportBtn').addEventListener('click', () => {
            this.exportPresentation(this.currentPresentationId, 'json');
        });
    }
    
    async generatePresentation() {
        try {
            // Get form data
            const formData = this.getFormData();
            
            // Validate form
            if (!this.validateForm(formData)) {
                return;
            }
            
            // Show progress
            this.showProgress();
            this.startTime = Date.now();
            
            // Create presentation
            const response = await fetch(`${this.apiBase}/presentations`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(formData)
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const metadata = await response.json();
            this.currentPresentationId = metadata.id;
            
            // Start streaming progress
            this.streamProgress(metadata.id);
            
        } catch (error) {
            console.error('Error generating presentation:', error);
            this.showError('Failed to generate presentation: ' + error.message);
            this.hideProgress();
        }
    }
    
    getFormData() {
        const keyPointsText = document.getElementById('keyPoints').value.trim();
        const keyPoints = keyPointsText ? keyPointsText.split('\n').filter(point => point.trim()) : [];
        
        return {
            topic: document.getElementById('topic').value.trim(),
            audience: document.getElementById('audience').value.trim(),
            duration: parseInt(document.getElementById('duration').value) || 15,
            slide_count: parseInt(document.getElementById('slideCount').value) || null,
            style: document.getElementById('style').value,
            key_points: keyPoints,
            include_charts: document.getElementById('includeCharts').checked,
            include_images: document.getElementById('includeImages').checked,
            language: 'en'
        };
    }
    
    validateForm(formData) {
        if (!formData.topic) {
            this.showError('Please enter a topic for your presentation.');
            return false;
        }
        
        if (!formData.audience) {
            this.showError('Please specify your target audience.');
            return false;
        }
        
        if (formData.duration < 5 || formData.duration > 120) {
            this.showError('Duration must be between 5 and 120 minutes.');
            return false;
        }
        
        return true;
    }
    
    streamProgress(presentationId) {
        // Close existing connection
        if (this.eventSource) {
            this.eventSource.close();
        }
        
        // Start new event source
        this.eventSource = new EventSource(`${this.apiBase}/presentations/${presentationId}/stream`);
        
        this.eventSource.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                this.updateProgress(data);
            } catch (error) {
                console.error('Error parsing stream data:', error);
            }
        };
        
        this.eventSource.onerror = (error) => {
            console.error('Stream error:', error);
            this.eventSource.close();
            
            // Fallback to polling
            setTimeout(() => {
                this.pollProgress(presentationId);
            }, 2000);
        };
    }
    
    async pollProgress(presentationId) {
        try {
            const response = await fetch(`${this.apiBase}/presentations/${presentationId}/status`);
            const status = await response.json();
            
            if (status.status === 'completed') {
                this.onGenerationComplete(presentationId);
            } else if (status.status === 'failed') {
                this.showError('Presentation generation failed.');
                this.hideProgress();
            } else {
                // Continue polling
                setTimeout(() => {
                    this.pollProgress(presentationId);
                }, 3000);
            }
        } catch (error) {
            console.error('Error polling progress:', error);
            this.hideProgress();
        }
    }
    
    updateProgress(data) {
        const progressBar = document.getElementById('progressBar');
        const progressMessage = document.getElementById('progressMessage');
        
        // Update progress bar
        const percentage = Math.round(data.progress * 100);
        progressBar.style.width = `${percentage}%`;
        progressBar.textContent = `${percentage}%`;
        
        // Update message
        progressMessage.innerHTML = `
            <span class="loading-spinner"></span> ${data.message}
        `;
        
        // Add log entry
        this.addLogEntry(data.step, data.message);
        
        // Check if completed
        if (data.progress >= 1.0 || data.step === 'completed') {
            this.onGenerationComplete(data.presentation_id);
        }
    }
    
    addLogEntry(level, message) {
        const logContainer = document.getElementById('logContainer');
        const timestamp = new Date().toLocaleTimeString();
        
        const logEntry = document.createElement('div');
        logEntry.className = 'log-entry';
        logEntry.innerHTML = `
            <span class="log-timestamp">[${timestamp}]</span>
            <span class="log-level-${level.toLowerCase()}">[${level.toUpperCase()}]</span>
            ${message}
        `;
        
        logContainer.appendChild(logEntry);
        logContainer.scrollTop = logContainer.scrollHeight;
    }
    
    async onGenerationComplete(presentationId) {
        try {
            // Close event source
            if (this.eventSource) {
                this.eventSource.close();
                this.eventSource = null;
            }
            
            // Get presentation details
            const response = await fetch(`${this.apiBase}/presentations/${presentationId}`);
            const presentation = await response.json();
            
            // Calculate generation time
            const generationTime = this.startTime ? (Date.now() - this.startTime) / 1000 : 0;
            
            // Show results
            this.showResults(presentation, generationTime);
            
            // Refresh presentations list
            this.loadPresentations();
            
        } catch (error) {
            console.error('Error loading completed presentation:', error);
            this.showError('Failed to load completed presentation.');
        }
    }
    
    showResults(presentation, generationTime) {
        const resultsContainer = document.getElementById('resultsContainer');
        const progressContainer = document.getElementById('progressContainer');
        const summaryDiv = document.getElementById('presentationSummary');
        
        // Hide progress, show results
        progressContainer.style.display = 'none';
        resultsContainer.style.display = 'block';
        
        // Create summary
        summaryDiv.innerHTML = `
            <div class="row">
                <div class="col-md-6">
                    <h6>Presentation Details</h6>
                    <ul class="list-unstyled">
                        <li><strong>Title:</strong> ${presentation.metadata.title}</li>
                        <li><strong>Slides:</strong> ${presentation.slides.length}</li>
                        <li><strong>Generation Time:</strong> ${generationTime.toFixed(1)}s</li>
                        <li><strong>Status:</strong> <span class="badge bg-success">Completed</span></li>
                    </ul>
                </div>
                <div class="col-md-6">
                    <h6>Quality Scores</h6>
                    <div id="qualityScores">
                        ${this.renderQualityScores(presentation.metadata.quality_scores)}
                    </div>
                </div>
            </div>
        `;
    }
    
    renderQualityScores(scores) {
        if (!scores || Object.keys(scores).length === 0) {
            return '<p class="text-muted">No quality scores available</p>';
        }
        
        return Object.entries(scores)
            .map(([key, value]) => `
                <div class="d-flex justify-content-between">
                    <span>${this.formatMetricName(key)}:</span>
                    <span class="fw-bold">${(value * 100).toFixed(1)}%</span>
                </div>
            `).join('');
    }
    
    formatMetricName(key) {
        return key.replace(/_/g, ' ')
                 .replace(/\b\w/g, l => l.toUpperCase());
    }
    
    async loadPresentations() {
        try {
            const response = await fetch(`${this.apiBase}/presentations`);
            const presentations = await response.json();
            
            this.renderPresentationsList(presentations);
            
        } catch (error) {
            console.error('Error loading presentations:', error);
            document.getElementById('presentationsList').innerHTML = `
                <div class="alert alert-danger">
                    Failed to load presentations: ${error.message}
                </div>
            `;
        }
    }
    
    renderPresentationsList(presentations) {
        const listContainer = document.getElementById('presentationsList');
        
        if (presentations.length === 0) {
            listContainer.innerHTML = `
                <div class="text-center text-muted">
                    <i class="fas fa-inbox fa-3x mb-3"></i>
                    <p>No presentations yet. Create your first one above!</p>
                </div>
            `;
            return;
        }
        
        listContainer.innerHTML = presentations.map(presentation => `
            <div class="card mb-3">
                <div class="card-body">
                    <div class="row align-items-center">
                        <div class="col-md-8">
                            <h5 class="card-title">${presentation.title}</h5>
                            <p class="card-text text-muted">
                                <small>
                                    Created: ${new Date(presentation.created_at).toLocaleString()} | 
                                    Duration: ${presentation.request.duration} min | 
                                    Audience: ${presentation.request.audience}
                                </small>
                            </p>
                        </div>
                        <div class="col-md-2 text-center">
                            <span class="badge status-badge ${this.getStatusClass(presentation.status)}">
                                ${presentation.status}
                            </span>
                        </div>
                        <div class="col-md-2 text-end">
                            <div class="btn-group">
                                <button class="btn btn-sm btn-outline-primary" 
                                        onclick="app.viewPresentation('${presentation.id}')">
                                    <i class="fas fa-eye"></i>
                                </button>
                                <button class="btn btn-sm btn-outline-info" 
                                        onclick="app.evaluatePresentation('${presentation.id}')">
                                    <i class="fas fa-chart-bar"></i>
                                </button>
                                <button class="btn btn-sm btn-outline-danger" 
                                        onclick="app.deletePresentation('${presentation.id}')">
                                    <i class="fas fa-trash"></i>
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `).join('');
    }
    
    getStatusClass(status) {
        const statusClasses = {
            'completed': 'bg-success',
            'generating': 'bg-warning',
            'pending': 'bg-secondary',
            'failed': 'bg-danger'
        };
        return statusClasses[status] || 'bg-secondary';
    }
    
    async viewPresentation(presentationId) {
        try {
            const response = await fetch(`${this.apiBase}/presentations/${presentationId}`);
            const presentation = await response.json();
            
            this.renderPresentationModal(presentation);
            
            const modal = new bootstrap.Modal(document.getElementById('presentationModal'));
            modal.show();
            
        } catch (error) {
            console.error('Error viewing presentation:', error);
            this.showError('Failed to load presentation details.');
        }
    }
    
    renderPresentationModal(presentation) {
        const contentDiv = document.getElementById('presentationContent');
        
        contentDiv.innerHTML = `
            <div class="mb-4">
                <h4>${presentation.metadata.title}</h4>
                <div class="row">
                    <div class="col-md-6">
                        <p><strong>Topic:</strong> ${presentation.metadata.request.topic}</p>
                        <p><strong>Audience:</strong> ${presentation.metadata.request.audience}</p>
                        <p><strong>Duration:</strong> ${presentation.metadata.request.duration} minutes</p>
                    </div>
                    <div class="col-md-6">
                        <p><strong>Style:</strong> ${presentation.metadata.request.style}</p>
                        <p><strong>Slides:</strong> ${presentation.slides.length}</p>
                        <p><strong>Created:</strong> ${new Date(presentation.metadata.created_at).toLocaleString()}</p>
                    </div>
                </div>
            </div>
            
            <div class="mb-4">
                <h5>Presentation Outline</h5>
                <ol>
                    ${presentation.outline.map(item => `<li>${item}</li>`).join('')}
                </ol>
            </div>
            
            <div>
                <h5>Slides Preview</h5>
                ${presentation.slides.map((slide, index) => `
                    <div class="slide-preview">
                        <div class="slide-title">Slide ${index + 1}: ${slide.title}</div>
                        <div class="slide-content">${slide.content}</div>
                        ${slide.bullet_points.length > 0 ? `
                            <ul class="bullet-points">
                                ${slide.bullet_points.map(point => `<li>${point}</li>`).join('')}
                            </ul>
                        ` : ''}
                        ${slide.speaker_notes ? `
                            <div class="mt-2">
                                <small class="text-muted">
                                    <strong>Speaker Notes:</strong> ${slide.speaker_notes}
                                </small>
                            </div>
                        ` : ''}
                    </div>
                `).join('')}
            </div>
        `;
        
        // Store current presentation ID for export
        this.currentPresentationId = presentation.metadata.id;
    }
    
    async evaluatePresentation(presentationId) {
        try {
            const modal = new bootstrap.Modal(document.getElementById('evaluationModal'));
            modal.show();
            
            // Start evaluation
            const response = await fetch(`${this.apiBase}/presentations/${presentationId}/evaluate`, {
                method: 'POST'
            });
            
            const metrics = await response.json();
            this.renderEvaluationResults(metrics);
            
        } catch (error) {
            console.error('Error evaluating presentation:', error);
            document.getElementById('evaluationContent').innerHTML = `
                <div class="alert alert-danger">
                    Failed to evaluate presentation: ${error.message}
                </div>
            `;
        }
    }
    
    renderEvaluationResults(metrics) {
        const contentDiv = document.getElementById('evaluationContent');
        
        contentDiv.innerHTML = `
            <div class="row">
                <div class="col-md-6">
                    <div class="metrics-card">
                        <h6>Content Quality</h6>
                        <div class="metric-item">
                            <span>ROUGE-1:</span>
                            <span class="metric-value">${(metrics.rouge_1 * 100).toFixed(1)}%</span>
                        </div>
                        <div class="metric-item">
                            <span>ROUGE-2:</span>
                            <span class="metric-value">${(metrics.rouge_2 * 100).toFixed(1)}%</span>
                        </div>
                        <div class="metric-item">
                            <span>ROUGE-L:</span>
                            <span class="metric-value">${(metrics.rouge_l * 100).toFixed(1)}%</span>
                        </div>
                        <div class="metric-item">
                            <span>BLEU Score:</span>
                            <span class="metric-value">${(metrics.bleu_score * 100).toFixed(1)}%</span>
                        </div>
                    </div>
                </div>
                <div class="col-md-6">
                    <div class="metrics-card">
                        <h6>Presentation Quality</h6>
                        <div class="metric-item">
                            <span>Coherence:</span>
                            <span class="metric-value">${(metrics.coherence_score * 100).toFixed(1)}%</span>
                        </div>
                        <div class="metric-item">
                            <span>Engagement:</span>
                            <span class="metric-value">${(metrics.engagement_score * 100).toFixed(1)}%</span>
                        </div>
                        <div class="metric-item">
                            <span>Visual Appeal:</span>
                            <span class="metric-value">${(metrics.visual_appeal * 100).toFixed(1)}%</span>
                        </div>
                        <div class="metric-item">
                            <span><strong>Overall Quality:</strong></span>
                            <span class="metric-value text-primary">${(metrics.overall_quality * 100).toFixed(1)}%</span>
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="mt-3">
                <h6>Evaluation Summary</h6>
                <p class="text-muted">
                    This presentation scored ${(metrics.overall_quality * 100).toFixed(1)}% overall quality.
                    ${this.getQualityFeedback(metrics.overall_quality)}
                </p>
            </div>
        `;
    }
    
    getQualityFeedback(score) {
        if (score >= 0.8) {
            return "Excellent quality with strong content, flow, and visual appeal.";
        } else if (score >= 0.6) {
            return "Good quality with room for improvement in some areas.";
        } else if (score >= 0.4) {
            return "Moderate quality. Consider refining content and structure.";
        } else {
            return "Needs improvement in multiple areas for better impact.";
        }
    }
    
    async exportPresentation(presentationId, format) {
        try {
            const response = await fetch(`${this.apiBase}/presentations/${presentationId}/export/${format}`);
            
            if (!response.ok) {
                throw new Error(`Export failed: ${response.status}`);
            }
            
            // Create download link
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `presentation_${presentationId}.${format}`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
            
        } catch (error) {
            console.error('Error exporting presentation:', error);
            this.showError('Failed to export presentation: ' + error.message);
        }
    }
    
    async deletePresentation(presentationId) {
        if (!confirm('Are you sure you want to delete this presentation?')) {
            return;
        }
        
        try {
            const response = await fetch(`${this.apiBase}/presentations/${presentationId}`, {
                method: 'DELETE'
            });
            
            if (!response.ok) {
                throw new Error(`Delete failed: ${response.status}`);
            }
            
            // Refresh list
            this.loadPresentations();
            
        } catch (error) {
            console.error('Error deleting presentation:', error);
            this.showError('Failed to delete presentation: ' + error.message);
        }
    }
    
    showProgress() {
        document.getElementById('progressContainer').style.display = 'block';
        document.getElementById('resultsContainer').style.display = 'none';
        
        // Reset progress
        const progressBar = document.getElementById('progressBar');
        progressBar.style.width = '0%';
        progressBar.textContent = '0%';
        
        // Clear log
        document.getElementById('logContainer').innerHTML = `
            <div class="log-entry">
                <span class="log-timestamp">[${new Date().toLocaleTimeString()}]</span>
                <span class="log-level-info">[INFO]</span>
                Starting presentation generation...
            </div>
        `;
    }
    
    hideProgress() {
        document.getElementById('progressContainer').style.display = 'none';
    }
    
    showError(message) {
        // Create toast or alert
        const alertDiv = document.createElement('div');
        alertDiv.className = 'alert alert-danger alert-dismissible fade show position-fixed';
        alertDiv.style.cssText = 'top: 20px; right: 20px; z-index: 9999; max-width: 400px;';
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.body.appendChild(alertDiv);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.parentNode.removeChild(alertDiv);
            }
        }, 5000);
    }
}

// Initialize the application
const app = new PresentationGenerator();
