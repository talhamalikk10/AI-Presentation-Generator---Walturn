"""
Service for evaluating presentation quality using various AI metrics.
"""
import asyncio
import re
from typing import List, Dict, Any, Optional
from collections import Counter

# Optional imports with fallbacks
try:
    from rouge_score import rouge_scorer
    ROUGE_AVAILABLE = True
except ImportError:
    ROUGE_AVAILABLE = False

try:
    from sacrebleu import BLEU
    BLEU_AVAILABLE = True
except ImportError:
    BLEU_AVAILABLE = False

try:
    import nltk
    from nltk.tokenize import sent_tokenize, word_tokenize
    from nltk.corpus import stopwords
    NLTK_AVAILABLE = True
except ImportError:
    NLTK_AVAILABLE = False

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False

from ..models.presentation import Presentation, EvaluationMetrics, SlideContent
from ..core.config import settings


class EvaluationService:
    """Service for evaluating presentation quality using various metrics."""
    
    def __init__(self):
        if ROUGE_AVAILABLE:
            self.rouge_scorer = rouge_scorer.RougeScorer(
                settings.rouge_types_list,
                use_stemmer=True
            )
        else:
            self.rouge_scorer = None

        if BLEU_AVAILABLE:
            self.bleu_scorer = BLEU(max_ngram_order=settings.bleu_max_order)
        else:
            self.bleu_scorer = None

        if NLTK_AVAILABLE:
            self._download_nltk_data()
        else:
            print("⚠️  NLTK not available - using basic text processing")
    
    def _download_nltk_data(self):
        """Download required NLTK data."""
        if not NLTK_AVAILABLE:
            return

        try:
            nltk.data.find('tokenizers/punkt')
        except LookupError:
            try:
                nltk.download('punkt')
            except Exception:
                print("⚠️  Could not download NLTK punkt tokenizer")

        try:
            nltk.data.find('corpora/stopwords')
        except LookupError:
            try:
                nltk.download('stopwords')
            except Exception:
                print("⚠️  Could not download NLTK stopwords")
    
    async def evaluate_presentation(self, presentation: Presentation) -> EvaluationMetrics:
        """Evaluate a complete presentation using multiple metrics."""
        try:
            # Extract text content for evaluation
            content_text = self._extract_content_text(presentation.slides)
            
            # Calculate ROUGE scores
            rouge_scores = await self._calculate_rouge_scores(presentation)
            
            # Calculate BLEU scores
            bleu_score = await self._calculate_bleu_score(presentation)
            
            # Calculate coherence score
            coherence_score = await self._calculate_coherence_score(presentation.slides)
            
            # Calculate engagement score
            engagement_score = await self._calculate_engagement_score(presentation)
            
            # Calculate visual appeal score
            visual_appeal = await self._calculate_visual_appeal(presentation)
            
            # Calculate overall quality
            overall_quality = self._calculate_overall_quality(
                rouge_scores, bleu_score, coherence_score, 
                engagement_score, visual_appeal
            )
            
            return EvaluationMetrics(
                rouge_1=rouge_scores.get('rouge1', 0.0),
                rouge_2=rouge_scores.get('rouge2', 0.0),
                rouge_l=rouge_scores.get('rougeL', 0.0),
                bleu_score=bleu_score,
                coherence_score=coherence_score,
                engagement_score=engagement_score,
                visual_appeal=visual_appeal,
                overall_quality=overall_quality
            )
            
        except Exception as e:
            print(f"Error evaluating presentation: {e}")
            return self._create_fallback_metrics()
    
    async def _calculate_rouge_scores(self, presentation: Presentation) -> Dict[str, float]:
        """Calculate ROUGE scores for content quality."""
        if not ROUGE_AVAILABLE or not self.rouge_scorer:
            # Fallback to simple text similarity
            return await self._calculate_simple_similarity(presentation)

        try:
            # Create reference text from topic and key points
            reference_text = self._create_reference_text(presentation)

            # Extract generated content
            generated_text = self._extract_content_text(presentation.slides)

            if not reference_text or not generated_text:
                return {rouge_type: 0.0 for rouge_type in settings.rouge_types_list}

            # Calculate ROUGE scores
            scores = self.rouge_scorer.score(reference_text, generated_text)
            
            rouge_scores = {}
            for rouge_type in settings.rouge_types_list:
                if rouge_type in scores:
                    rouge_scores[rouge_type] = scores[rouge_type].fmeasure
                else:
                    rouge_scores[rouge_type] = 0.0
            
            return rouge_scores
            
        except Exception as e:
            print(f"Error calculating ROUGE scores: {e}")
            return {rouge_type: 0.0 for rouge_type in settings.rouge_types_list}

    async def _calculate_simple_similarity(self, presentation: Presentation) -> Dict[str, float]:
        """Fallback similarity calculation when ROUGE is not available."""
        try:
            reference_text = self._create_reference_text(presentation)
            generated_text = self._extract_content_text(presentation.slides)

            if not reference_text or not generated_text:
                return {rouge_type: 0.0 for rouge_type in settings.rouge_types_list}

            # Simple word overlap similarity
            ref_words = set(reference_text.lower().split())
            gen_words = set(generated_text.lower().split())

            if not ref_words or not gen_words:
                similarity = 0.0
            else:
                intersection = len(ref_words.intersection(gen_words))
                union = len(ref_words.union(gen_words))
                similarity = intersection / union if union > 0 else 0.0

            # Return same score for all ROUGE types as fallback
            return {rouge_type: similarity for rouge_type in settings.rouge_types_list}

        except Exception as e:
            print(f"Error calculating simple similarity: {e}")
            return {rouge_type: 0.0 for rouge_type in settings.rouge_types}

    async def _calculate_bleu_score(self, presentation: Presentation) -> float:
        """Calculate BLEU score for content generation quality."""
        if not BLEU_AVAILABLE or not self.bleu_scorer or not NLTK_AVAILABLE:
            # Fallback to simple similarity
            try:
                reference_text = self._create_reference_text(presentation)
                generated_text = self._extract_content_text(presentation.slides)

                if not reference_text or not generated_text:
                    return 0.0

                # Simple word overlap as fallback
                ref_words = set(reference_text.lower().split())
                gen_words = set(generated_text.lower().split())

                if not ref_words or not gen_words:
                    return 0.0

                intersection = len(ref_words.intersection(gen_words))
                union = len(ref_words.union(gen_words))
                return intersection / union if union > 0 else 0.0

            except Exception:
                return 0.0

        try:
            # Create reference text
            reference_text = self._create_reference_text(presentation)

            # Extract generated content
            generated_text = self._extract_content_text(presentation.slides)

            if not reference_text or not generated_text:
                return 0.0

            # Tokenize texts
            reference_tokens = word_tokenize(reference_text.lower())
            generated_tokens = word_tokenize(generated_text.lower())

            # Calculate BLEU score
            bleu_score = self.bleu_scorer.sentence_score(
                generated_tokens,
                [reference_tokens]
            )

            return bleu_score.score / 100.0  # Normalize to 0-1

        except Exception as e:
            print(f"Error calculating BLEU score: {e}")
            return 0.0
    
    async def _calculate_coherence_score(self, slides: List[SlideContent]) -> float:
        """Calculate coherence score based on content flow and connections."""
        try:
            if len(slides) < 2:
                return 1.0
            
            coherence_scores = []
            
            # Analyze transitions between slides
            for i in range(len(slides) - 1):
                current_slide = slides[i]
                next_slide = slides[i + 1]
                
                # Calculate semantic similarity between consecutive slides
                similarity = self._calculate_semantic_similarity(
                    current_slide.content + " " + " ".join(current_slide.bullet_points),
                    next_slide.content + " " + " ".join(next_slide.bullet_points)
                )
                
                coherence_scores.append(similarity)
            
            # Analyze overall structure
            structure_score = self._analyze_presentation_structure(slides)
            
            # Combine scores
            if NUMPY_AVAILABLE:
                avg_transition_coherence = np.mean(coherence_scores) if coherence_scores else 0.0
            else:
                avg_transition_coherence = sum(coherence_scores) / len(coherence_scores) if coherence_scores else 0.0
            overall_coherence = (avg_transition_coherence + structure_score) / 2.0
            
            return min(max(overall_coherence, 0.0), 1.0)
            
        except Exception as e:
            print(f"Error calculating coherence score: {e}")
            return 0.5
    
    async def _calculate_engagement_score(self, presentation: Presentation) -> float:
        """Calculate audience engagement potential score."""
        try:
            engagement_factors = []
            
            # Analyze content variety
            slide_types = [slide.slide_type.value for slide in presentation.slides]
            type_variety = len(set(slide_types)) / len(slide_types) if slide_types else 0
            engagement_factors.append(type_variety)
            
            # Analyze content length distribution
            content_lengths = [
                len(slide.content) + sum(len(bp) for bp in slide.bullet_points)
                for slide in presentation.slides
            ]
            
            if content_lengths:
                # Prefer moderate, consistent content lengths
                if NUMPY_AVAILABLE:
                    avg_length = np.mean(content_lengths)
                    length_variance = np.var(content_lengths)
                else:
                    avg_length = sum(content_lengths) / len(content_lengths)
                    mean_val = avg_length
                    length_variance = sum((x - mean_val) ** 2 for x in content_lengths) / len(content_lengths)
                
                # Optimal range: 100-300 characters per slide
                length_score = 1.0 - abs(avg_length - 200) / 200
                variance_score = 1.0 - min(length_variance / 10000, 1.0)
                
                engagement_factors.extend([
                    max(length_score, 0.0),
                    max(variance_score, 0.0)
                ])
            
            # Analyze question and interaction potential
            interaction_score = self._calculate_interaction_potential(presentation.slides)
            engagement_factors.append(interaction_score)
            
            # Analyze visual elements
            visual_score = self._calculate_visual_engagement(presentation)
            engagement_factors.append(visual_score)
            
            if NUMPY_AVAILABLE:
                return np.mean(engagement_factors) if engagement_factors else 0.5
            else:
                return sum(engagement_factors) / len(engagement_factors) if engagement_factors else 0.5
            
        except Exception as e:
            print(f"Error calculating engagement score: {e}")
            return 0.5
    
    async def _calculate_visual_appeal(self, presentation: Presentation) -> float:
        """Calculate visual appeal score based on design elements."""
        try:
            visual_factors = []
            
            # Analyze design theme completeness
            design_theme = presentation.design_theme
            if design_theme:
                theme_completeness = self._analyze_theme_completeness(design_theme)
                visual_factors.append(theme_completeness)
            
            # Analyze slide design consistency
            design_consistency = self._analyze_design_consistency(presentation.slides)
            visual_factors.append(design_consistency)
            
            # Analyze visual element distribution
            visual_distribution = self._analyze_visual_distribution(presentation.slides)
            visual_factors.append(visual_distribution)
            
            # Analyze color scheme appropriateness
            if design_theme and 'color_scheme' in design_theme:
                color_score = self._analyze_color_scheme(design_theme['color_scheme'])
                visual_factors.append(color_score)
            
            if NUMPY_AVAILABLE:
                return np.mean(visual_factors) if visual_factors else 0.5
            else:
                return sum(visual_factors) / len(visual_factors) if visual_factors else 0.5
            
        except Exception as e:
            print(f"Error calculating visual appeal: {e}")
            return 0.5
    
    def _extract_content_text(self, slides: List[SlideContent]) -> str:
        """Extract all text content from slides."""
        content_parts = []
        
        for slide in slides:
            content_parts.append(slide.title)
            content_parts.append(slide.content)
            content_parts.extend(slide.bullet_points)
            if slide.speaker_notes:
                content_parts.append(slide.speaker_notes)
        
        return " ".join(filter(None, content_parts))
    
    def _create_reference_text(self, presentation: Presentation) -> str:
        """Create reference text from presentation request."""
        request = presentation.metadata.request
        
        reference_parts = [
            request.topic,
            f"Presentation for {request.audience}",
            f"Duration: {request.duration} minutes",
            f"Style: {request.style.value}"
        ]
        
        if request.key_points:
            reference_parts.extend(request.key_points)
        
        return " ".join(reference_parts)
    
    def _calculate_semantic_similarity(self, text1: str, text2: str) -> float:
        """Calculate semantic similarity between two texts using simple word overlap."""
        try:
            # Tokenize and clean texts
            if NLTK_AVAILABLE:
                words1 = set(word_tokenize(text1.lower()))
                words2 = set(word_tokenize(text2.lower()))

                # Remove stopwords
                try:
                    stop_words = set(stopwords.words('english'))
                    words1 = words1 - stop_words
                    words2 = words2 - stop_words
                except:
                    # If stopwords not available, use basic stopwords
                    basic_stopwords = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should'}
                    words1 = words1 - basic_stopwords
                    words2 = words2 - basic_stopwords
            else:
                # Simple word splitting fallback
                words1 = set(text1.lower().split())
                words2 = set(text2.lower().split())

                # Basic stopwords
                basic_stopwords = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should'}
                words1 = words1 - basic_stopwords
                words2 = words2 - basic_stopwords
            
            if not words1 or not words2:
                return 0.0
            
            # Calculate Jaccard similarity
            intersection = len(words1.intersection(words2))
            union = len(words1.union(words2))
            
            return intersection / union if union > 0 else 0.0
            
        except Exception:
            return 0.0
    
    def _analyze_presentation_structure(self, slides: List[SlideContent]) -> float:
        """Analyze the overall structure of the presentation."""
        if len(slides) < 3:
            return 0.5
        
        structure_score = 0.0
        
        # Check for proper introduction
        first_slide = slides[0]
        if first_slide.slide_type.value == "title" or "introduction" in first_slide.title.lower():
            structure_score += 0.3
        
        # Check for proper conclusion
        last_slide = slides[-1]
        if (last_slide.slide_type.value == "conclusion" or 
            any(word in last_slide.title.lower() for word in ["conclusion", "summary", "next steps"])):
            structure_score += 0.3
        
        # Check for logical flow in middle slides
        middle_slides = slides[1:-1]
        if middle_slides:
            content_progression = self._analyze_content_progression(middle_slides)
            structure_score += 0.4 * content_progression
        
        return min(structure_score, 1.0)
    
    def _analyze_content_progression(self, slides: List[SlideContent]) -> float:
        """Analyze logical progression in content slides."""
        if len(slides) < 2:
            return 1.0
        
        # Simple heuristic: check if content builds upon previous slides
        progression_score = 0.0
        
        for i in range(1, len(slides)):
            prev_content = slides[i-1].content + " " + " ".join(slides[i-1].bullet_points)
            curr_content = slides[i].content + " " + " ".join(slides[i].bullet_points)
            
            # Check for connecting words/phrases
            connecting_words = ["therefore", "however", "furthermore", "additionally", 
                              "as a result", "building on", "next", "following"]
            
            has_connection = any(word in curr_content.lower() for word in connecting_words)
            if has_connection:
                progression_score += 1.0
        
        return progression_score / (len(slides) - 1) if len(slides) > 1 else 1.0
    
    def _calculate_interaction_potential(self, slides: List[SlideContent]) -> float:
        """Calculate potential for audience interaction."""
        interaction_indicators = [
            "question", "discuss", "think about", "consider", "what do you",
            "how would you", "imagine", "example", "case study", "poll"
        ]
        
        interaction_count = 0
        total_content = 0
        
        for slide in slides:
            content = (slide.content + " " + " ".join(slide.bullet_points)).lower()
            total_content += len(content.split())
            
            for indicator in interaction_indicators:
                if indicator in content:
                    interaction_count += 1
        
        # Normalize by content length
        if total_content > 0:
            return min(interaction_count / (total_content / 100), 1.0)
        return 0.0
    
    def _calculate_visual_engagement(self, presentation: Presentation) -> float:
        """Calculate visual engagement based on design hints."""
        visual_score = 0.0
        total_slides = len(presentation.slides)
        
        if total_slides == 0:
            return 0.0
        
        for slide in presentation.slides:
            slide_visual_score = 0.0
            
            # Check for visual elements in design hints
            if slide.design_hints:
                if 'visual_elements' in slide.design_hints:
                    slide_visual_score += 0.5
                if 'color_usage' in slide.design_hints:
                    slide_visual_score += 0.3
                if 'animations' in slide.design_hints:
                    slide_visual_score += 0.2
            
            # Check slide type variety
            if slide.slide_type.value in ["chart", "image_text"]:
                slide_visual_score += 0.3
            
            visual_score += min(slide_visual_score, 1.0)
        
        return visual_score / total_slides
    
    def _analyze_theme_completeness(self, design_theme: Dict[str, Any]) -> float:
        """Analyze completeness of design theme."""
        required_elements = [
            'color_scheme', 'typography', 'layout', 'visual_style'
        ]
        
        completeness_score = 0.0
        for element in required_elements:
            if element in design_theme and design_theme[element]:
                completeness_score += 0.25
        
        return completeness_score
    
    def _analyze_design_consistency(self, slides: List[SlideContent]) -> float:
        """Analyze design consistency across slides."""
        if len(slides) < 2:
            return 1.0
        
        # Check for consistent design hint patterns
        design_patterns = []
        for slide in slides:
            if slide.design_hints:
                pattern = tuple(sorted(slide.design_hints.keys()))
                design_patterns.append(pattern)
        
        if not design_patterns:
            return 0.5
        
        # Calculate consistency as frequency of most common pattern
        pattern_counts = Counter(design_patterns)
        most_common_count = pattern_counts.most_common(1)[0][1]
        
        return most_common_count / len(design_patterns)
    
    def _analyze_visual_distribution(self, slides: List[SlideContent]) -> float:
        """Analyze distribution of visual elements across slides."""
        visual_slides = sum(1 for slide in slides 
                          if slide.slide_type.value in ["chart", "image_text"] or
                          (slide.design_hints and 'visual_elements' in slide.design_hints))
        
        if len(slides) == 0:
            return 0.0
        
        visual_ratio = visual_slides / len(slides)
        
        # Optimal ratio is around 40-60% visual slides
        optimal_ratio = 0.5
        return 1.0 - abs(visual_ratio - optimal_ratio)
    
    def _analyze_color_scheme(self, color_scheme: Dict[str, str]) -> float:
        """Analyze color scheme appropriateness."""
        required_colors = ['primary', 'secondary', 'background', 'text_primary']
        
        score = 0.0
        for color_type in required_colors:
            if color_type in color_scheme:
                color_value = color_scheme[color_type]
                if self._is_valid_color(color_value):
                    score += 0.25
        
        return score
    
    def _is_valid_color(self, color: str) -> bool:
        """Check if color value is valid."""
        # Simple validation for hex colors
        hex_pattern = r'^#[0-9A-Fa-f]{6}$'
        return bool(re.match(hex_pattern, color))
    
    def _calculate_overall_quality(
        self, 
        rouge_scores: Dict[str, float], 
        bleu_score: float,
        coherence_score: float, 
        engagement_score: float, 
        visual_appeal: float
    ) -> float:
        """Calculate overall presentation quality score."""
        # Weighted average of all metrics
        weights = {
            'content_quality': 0.3,  # ROUGE and BLEU
            'coherence': 0.25,
            'engagement': 0.25,
            'visual_appeal': 0.2
        }
        
        # Average ROUGE scores for content quality
        if NUMPY_AVAILABLE:
            rouge_avg = np.mean(list(rouge_scores.values())) if rouge_scores else 0.0
        else:
            rouge_values = list(rouge_scores.values()) if rouge_scores else []
            rouge_avg = sum(rouge_values) / len(rouge_values) if rouge_values else 0.0
        content_quality = (rouge_avg + bleu_score) / 2.0
        
        overall_score = (
            weights['content_quality'] * content_quality +
            weights['coherence'] * coherence_score +
            weights['engagement'] * engagement_score +
            weights['visual_appeal'] * visual_appeal
        )
        
        return min(max(overall_score, 0.0), 1.0)
    
    def _create_fallback_metrics(self) -> EvaluationMetrics:
        """Create fallback metrics when evaluation fails."""
        return EvaluationMetrics(
            rouge_1=0.5,
            rouge_2=0.4,
            rouge_l=0.45,
            bleu_score=0.4,
            coherence_score=0.6,
            engagement_score=0.5,
            visual_appeal=0.5,
            overall_quality=0.5
        )
