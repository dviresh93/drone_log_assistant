#!/usr/bin/env python3
"""
PX4 Evaluator & Re-ranker System
Advanced evaluation and re-ranking for improved response quality and relevance.
"""

import os
import re
import json
import math
import logging
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Set
from dataclasses import dataclass, asdict
from datetime import datetime
import numpy as np
from collections import Counter

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()  # Load .env file from current directory
except ImportError:
    # If python-dotenv is not installed, continue without it
    pass

try:
    from sentence_transformers import SentenceTransformer, util
    from openai import OpenAI
except ImportError as e:
    print(f"Missing required packages. Install with:")
    print("pip install sentence-transformers openai python-dotenv")
    exit(1)

@dataclass
class RankingScore:
    """Comprehensive scoring for a retrieved chunk."""
    semantic_score: float
    keyword_score: float
    context_score: float
    px4_relevance_score: float
    recency_score: float
    complexity_match_score: float
    final_score: float
    explanation: str

@dataclass
class EvaluationResult:
    """Result of response evaluation."""
    query_addressed: bool
    completeness_score: float
    accuracy_score: float
    px4_specific_score: float
    actionability_score: float
    safety_consideration_score: float
    overall_score: float
    feedback: str
    suggested_improvements: List[str]

class PX4ContextReranker:
    """Advanced re-ranking system for retrieved PX4 code chunks."""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model = SentenceTransformer(model_name)
        self.logger = logging.getLogger(__name__)
        
        # PX4-specific knowledge for relevance scoring
        self.px4_keywords = {
            "flight_control": ["attitude", "position", "control", "pid", "setpoint", "rate", "angle"],
            "sensors": ["imu", "gps", "magnetometer", "barometer", "accelerometer", "gyroscope"],
            "navigation": ["mission", "waypoint", "navigation", "path", "trajectory", "route"],
            "safety": ["failsafe", "emergency", "rtl", "land", "geofence", "safety"],
            "communication": ["mavlink", "telemetry", "radio", "link", "protocol"],
            "hardware": ["pixhawk", "flight_controller", "board", "driver", "interface"],
            "modes": ["manual", "stabilized", "altitude", "position", "mission", "return"],
            "estimation": ["ekf", "filter", "estimation", "fusion", "kalman"],
            "actuators": ["motor", "servo", "pwm", "esc", "output"],
            "development": ["module", "app", "uorb", "parameter", "topic", "subscriber"]
        }
        
        # File type importance weights
        self.file_importance = {
            ".cpp": 1.0,    # Core implementation
            ".c": 1.0,      # Core implementation  
            ".h": 0.8,      # Headers
            ".hpp": 0.8,    # C++ headers
            ".py": 0.7,     # Python scripts
            ".md": 0.6,     # Documentation
            ".cmake": 0.5,  # Build files
            ".xml": 0.4,    # Configuration
            ".json": 0.4,   # Configuration
        }
        
        # Module importance weights (higher = more core functionality)
        self.module_importance = {
            "commander": 1.0,
            "navigator": 1.0,
            "mc_att_control": 0.9,
            "mc_pos_control": 0.9,
            "fw_att_control": 0.9,
            "fw_pos_control": 0.9,
            "sensors": 0.9,
            "ekf2": 0.9,
            "mavlink": 0.8,
            "land_detector": 0.7,
            "flight_mode_manager": 0.8,
            "drivers": 0.6,
            "platforms": 0.5,
            "test": 0.3,
            "tools": 0.3
        }

    def rerank_contexts(self, query: str, retrieved_chunks: List[Dict], 
                       query_category: str = "general", max_chunks: int = 5) -> List[Dict]:
        """Re-rank retrieved chunks based on multiple relevance factors."""
        
        if not retrieved_chunks:
            return []
        
        self.logger.info(f"Re-ranking {len(retrieved_chunks)} chunks for query: '{query}'")
        
        # Generate query embedding for semantic similarity
        query_embedding = self.model.encode(query)
        
        # Score each chunk
        scored_chunks = []
        for chunk in retrieved_chunks:
            score = self._calculate_comprehensive_score(
                query, query_embedding, chunk, query_category
            )
            chunk['ranking_score'] = score
            scored_chunks.append(chunk)
        
        # Sort by final score (descending)
        scored_chunks.sort(key=lambda x: x['ranking_score'].final_score, reverse=True)
        
        # Return top chunks
        top_chunks = scored_chunks[:max_chunks]
        
        self.logger.info(f"Re-ranking complete. Top chunk score: {top_chunks[0]['ranking_score'].final_score:.3f}")
        
        return top_chunks

    def _calculate_comprehensive_score(self, query: str, query_embedding: np.ndarray, 
                                     chunk: Dict, query_category: str) -> RankingScore:
        """Calculate comprehensive relevance score for a chunk."""
        
        metadata = chunk.get('metadata', {})
        content = chunk.get('content', '')
        
        # 1. Semantic similarity score (base from vector DB)
        chunk_embedding = self.model.encode(content)
        semantic_score = float(util.cos_sim(query_embedding, chunk_embedding)[0][0])
        
        # 2. Keyword matching score
        keyword_score = self._calculate_keyword_score(query, content, query_category)
        
        # 3. Context relevance score
        context_score = self._calculate_context_score(metadata, query_category)
        
        # 4. PX4-specific relevance score
        px4_relevance_score = self._calculate_px4_relevance_score(content, metadata, query)
        
        # 5. Recency/importance score
        recency_score = self._calculate_recency_score(metadata)
        
        # 6. Complexity matching score
        complexity_match_score = self._calculate_complexity_match_score(metadata, query_category)
        
        # Weighted combination
        weights = {
            'semantic': 0.3,
            'keyword': 0.25,
            'context': 0.2,
            'px4_relevance': 0.15,
            'recency': 0.05,
            'complexity': 0.05
        }
        
        final_score = (
            weights['semantic'] * semantic_score +
            weights['keyword'] * keyword_score +
            weights['context'] * context_score +
            weights['px4_relevance'] * px4_relevance_score +
            weights['recency'] * recency_score +
            weights['complexity'] * complexity_match_score
        )
        
        # Generate explanation
        explanation = self._generate_score_explanation(
            semantic_score, keyword_score, context_score, 
            px4_relevance_score, final_score, metadata
        )
        
        return RankingScore(
            semantic_score=semantic_score,
            keyword_score=keyword_score,
            context_score=context_score,
            px4_relevance_score=px4_relevance_score,
            recency_score=recency_score,
            complexity_match_score=complexity_match_score,
            final_score=final_score,
            explanation=explanation
        )

    def _calculate_keyword_score(self, query: str, content: str, category: str) -> float:
        """Calculate keyword matching score."""
        query_words = set(query.lower().split())
        content_words = set(content.lower().split())
        
        # Basic keyword overlap
        overlap = len(query_words.intersection(content_words))
        basic_score = overlap / len(query_words) if query_words else 0
        
        # Category-specific keyword matching
        category_keywords = self.px4_keywords.get(category, [])
        category_matches = sum(1 for kw in category_keywords if kw in content.lower())
        category_score = category_matches / len(category_keywords) if category_keywords else 0
        
        # Combine scores
        return min(1.0, 0.7 * basic_score + 0.3 * category_score)

    def _calculate_context_score(self, metadata: Dict, category: str) -> float:
        """Calculate contextual relevance score."""
        score = 0.5  # Base score
        
        # File type relevance
        file_path = metadata.get('file_path', '')
        file_ext = Path(file_path).suffix.lower()
        score *= self.file_importance.get(file_ext, 0.3)
        
        # Module relevance
        for module, weight in self.module_importance.items():
            if module in file_path.lower():
                score *= weight
                break
        
        # Chunk type relevance
        chunk_type = metadata.get('chunk_type', '')
        type_weights = {
            'function': 1.0,
            'class': 0.9,
            'header': 0.7,
            'config': 0.6,
            'documentation': 0.8
        }
        score *= type_weights.get(chunk_type, 0.5)
        
        return min(1.0, score)

    def _calculate_px4_relevance_score(self, content: str, metadata: Dict, query: str) -> float:
        """Calculate PX4-specific relevance score."""
        score = 0.0
        content_lower = content.lower()
        query_lower = query.lower()
        
        # Check for PX4-specific patterns
        px4_patterns = [
            r'\buorb\b', r'\bmavlink\b', r'\bpx4\b', r'\bpixhawk\b',
            r'\bekf2\b', r'\bcommander\b', r'\bnavigator\b',
            r'\battitude.*control\b', r'\bposition.*control\b',
            r'\bflight.*mode\b', r'\bfailsafe\b', r'\brtl\b'
        ]
        
        pattern_matches = sum(1 for pattern in px4_patterns 
                            if re.search(pattern, content_lower))
        score += pattern_matches / len(px4_patterns)
        
        # Function name relevance
        functions = metadata.get('functions', '')
        if isinstance(functions, str) and functions:
            function_list = [f.strip() for f in functions.split(',')]
            relevant_functions = sum(1 for func in function_list 
                                   if any(kw in func.lower() for kw in query_lower.split()))
            score += relevant_functions / max(len(function_list), 1) * 0.3
        
        # PX4 module identification
        px4_module = metadata.get('px4_module', '')
        if px4_module and px4_module != 'unknown':
            score += 0.2
        
        return min(1.0, score)

    def _calculate_recency_score(self, metadata: Dict) -> float:
        """Calculate recency/freshness score."""
        # For now, assume all code is equally recent
        # In the future, could use git commit dates
        return 0.5

    def _calculate_complexity_match_score(self, metadata: Dict, category: str) -> float:
        """Calculate complexity matching score."""
        complexity = metadata.get('complexity', 5)
        
        # Different categories prefer different complexity levels
        category_complexity_prefs = {
            'configuration': (1, 5),    # Simple configs preferred
            'troubleshooting': (3, 8),  # Medium complexity
            'development': (5, 15),     # Can handle complex code
            'hardware': (2, 6),         # Usually simpler
            'flight_operations': (3, 10) # Variable complexity
        }
        
        pref_min, pref_max = category_complexity_prefs.get(category, (1, 20))
        
        if pref_min <= complexity <= pref_max:
            return 1.0
        elif complexity < pref_min:
            return 0.7  # Too simple
        else:
            # Gradually decrease for overly complex
            return max(0.3, 1.0 - (complexity - pref_max) / 20)

    def _generate_score_explanation(self, semantic: float, keyword: float, 
                                  context: float, px4_rel: float, 
                                  final: float, metadata: Dict) -> str:
        """Generate human-readable explanation of scoring."""
        explanations = []
        
        if semantic > 0.7:
            explanations.append("High semantic similarity")
        elif semantic > 0.4:
            explanations.append("Moderate semantic similarity")
        else:
            explanations.append("Low semantic similarity")
        
        if keyword > 0.6:
            explanations.append("strong keyword matches")
        elif keyword > 0.3:
            explanations.append("some keyword matches")
        
        if px4_rel > 0.6:
            explanations.append("highly PX4-specific")
        elif px4_rel > 0.3:
            explanations.append("PX4-related")
        
        file_path = metadata.get('file_path', '')
        if any(core in file_path for core in ['commander', 'navigator', 'control']):
            explanations.append("core PX4 module")
        
        return f"Score {final:.3f}: " + ", ".join(explanations)

class PX4ResponseEvaluator:
    """Evaluates generated responses for quality, accuracy, and completeness."""
    
    def __init__(self, openai_client: Optional[OpenAI] = None):
        self.openai_client = openai_client
        self.logger = logging.getLogger(__name__)
        
        # PX4-specific evaluation criteria
        self.px4_safety_keywords = [
            "safety", "failsafe", "emergency", "caution", "warning", "risk",
            "test", "verify", "check", "validate", "confirm"
        ]
        
        self.px4_actionable_patterns = [
            r'step \d+', r'first.*then', r'navigate to', r'connect to',
            r'run.*command', r'execute', r'configure', r'set.*parameter'
        ]

    def evaluate_response(self, query: str, response: str, context_chunks: List[Dict],
                         query_category: str = "general") -> EvaluationResult:
        """Comprehensively evaluate a generated response."""
        
        self.logger.info(f"Evaluating response for query: '{query[:50]}...'")
        
        # 1. Check if query is addressed
        query_addressed = self._check_query_addressed(query, response)
        
        # 2. Evaluate completeness
        completeness_score = self._evaluate_completeness(query, response, context_chunks)
        
        # 3. Evaluate accuracy (based on context)
        accuracy_score = self._evaluate_accuracy(response, context_chunks)
        
        # 4. Evaluate PX4-specific quality
        px4_specific_score = self._evaluate_px4_specificity(response, query_category)
        
        # 5. Evaluate actionability
        actionability_score = self._evaluate_actionability(response, query_category)
        
        # 6. Evaluate safety considerations
        safety_score = self._evaluate_safety_considerations(response, query)
        
        # Calculate overall score
        weights = {
            'addressed': 0.25,
            'completeness': 0.20,
            'accuracy': 0.20,
            'px4_specific': 0.15,
            'actionability': 0.10,
            'safety': 0.10
        }
        
        overall_score = (
            weights['addressed'] * (1.0 if query_addressed else 0.0) +
            weights['completeness'] * completeness_score +
            weights['accuracy'] * accuracy_score +
            weights['px4_specific'] * px4_specific_score +
            weights['actionability'] * actionability_score +
            weights['safety'] * safety_score
        )
        
        # Generate feedback and suggestions
        feedback, suggestions = self._generate_feedback(
            query_addressed, completeness_score, accuracy_score,
            px4_specific_score, actionability_score, safety_score, query_category
        )
        
        return EvaluationResult(
            query_addressed=query_addressed,
            completeness_score=completeness_score,
            accuracy_score=accuracy_score,
            px4_specific_score=px4_specific_score,
            actionability_score=actionability_score,
            safety_consideration_score=safety_score,
            overall_score=overall_score,
            feedback=feedback,
            suggested_improvements=suggestions
        )

    def _check_query_addressed(self, query: str, response: str) -> bool:
        """Check if the response addresses the main query."""
        query_keywords = set(re.findall(r'\w+', query.lower()))
        response_keywords = set(re.findall(r'\w+', response.lower()))
        
        # Remove common stop words
        stop_words = {'the', 'is', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'how', 'what', 'when', 'where', 'why'}
        query_keywords -= stop_words
        
        if not query_keywords:
            return True
        
        # Check keyword overlap
        overlap = len(query_keywords.intersection(response_keywords))
        coverage = overlap / len(query_keywords)
        
        return coverage >= 0.5  # At least 50% of query keywords should be addressed

    def _evaluate_completeness(self, query: str, response: str, context_chunks: List[Dict]) -> float:
        """Evaluate how complete the response is."""
        score = 0.0
        
        # Length-based completeness (responses that are too short are likely incomplete)
        if len(response) > 100:
            score += 0.3
        elif len(response) > 50:
            score += 0.15
        
        # Check if response includes code references when context is available
        if context_chunks and "code" in response.lower():
            score += 0.3
        
        # Check for structured response (lists, steps, etc.)
        if any(pattern in response for pattern in ['1.', '•', '-', 'Step']):
            score += 0.2
        
        # Check for explanatory content
        explanatory_keywords = ['because', 'since', 'reason', 'explain', 'due to', 'purpose']
        if any(kw in response.lower() for kw in explanatory_keywords):
            score += 0.2
        
        return min(1.0, score)

    def _evaluate_accuracy(self, response: str, context_chunks: List[Dict]) -> float:
        """Evaluate accuracy based on context consistency."""
        if not context_chunks:
            return 0.5  # Neutral score when no context available
        
        score = 0.5  # Base score
        
        # Check for contradiction indicators
        contradiction_words = ['however', 'but', 'although', 'incorrect', 'wrong', 'not']
        contradiction_count = sum(1 for word in contradiction_words if word in response.lower())
        
        # Moderate contradictions might be explanatory, too many suggest confusion
        if contradiction_count > 3:
            score -= 0.2
        
        # Check if response mentions specific PX4 components from context
        context_entities = set()
        for chunk in context_chunks:
            metadata = chunk.get('metadata', {})
            if metadata.get('functions'):
                context_entities.update(metadata['functions'].split(', '))
            if metadata.get('px4_module'):
                context_entities.add(metadata['px4_module'].split(':')[0])
        
        # Reward mentioning context entities
        mentioned_entities = sum(1 for entity in context_entities 
                               if entity.lower() in response.lower())
        if context_entities:
            score += 0.3 * (mentioned_entities / len(context_entities))
        
        return min(1.0, score)

    def _evaluate_px4_specificity(self, response: str, query_category: str) -> float:
        """Evaluate PX4-specific quality of the response."""
        score = 0.0
        response_lower = response.lower()
        
        # Check for PX4-specific terminology
        px4_terms = [
            'px4', 'pixhawk', 'qgroundcontrol', 'mavlink', 'uorb',
            'ekf2', 'commander', 'navigator', 'flight mode', 'failsafe'
        ]
        term_matches = sum(1 for term in px4_terms if term in response_lower)
        score += min(0.4, term_matches / len(px4_terms) * 2)
        
        # Check for specific PX4 concepts based on category
        category_concepts = {
            'configuration': ['qgroundcontrol', 'parameter', 'calibration', 'setup'],
            'flight_operations': ['flight mode', 'position', 'altitude', 'stabilized'],
            'hardware': ['pixhawk', 'flight controller', 'sensor', 'connection'],
            'development': ['module', 'uorb', 'topic', 'subscriber', 'publisher'],
            'troubleshooting': ['error', 'check', 'verify', 'log', 'debug']
        }
        
        relevant_concepts = category_concepts.get(query_category, [])
        if relevant_concepts:
            concept_matches = sum(1 for concept in relevant_concepts 
                                if concept in response_lower)
            score += min(0.3, concept_matches / len(relevant_concepts))
        
        # Check for code/file references
        if any(ext in response for ext in ['.cpp', '.c', '.h', '.py']):
            score += 0.2
        
        # Check for specific commands or procedures
        if any(cmd in response_lower for cmd in ['make', 'cmake', 'python', 'ros']):
            score += 0.1
        
        return min(1.0, score)

    def _evaluate_actionability(self, response: str, query_category: str) -> float:
        """Evaluate how actionable the response is."""
        score = 0.0
        
        # Check for actionable patterns
        for pattern in self.px4_actionable_patterns:
            if re.search(pattern, response.lower()):
                score += 0.2
        
        # Check for numbered steps or bullet points
        if re.search(r'\d+\.\s', response) or '•' in response or re.search(r'^\s*-\s', response, re.MULTILINE):
            score += 0.3
        
        # Check for specific commands or file references
        if any(indicator in response for indicator in ['`', 'command', 'file:', 'path:']):
            score += 0.2
        
        # Check for clear instructions
        instruction_words = ['first', 'then', 'next', 'finally', 'open', 'navigate', 'click', 'select']
        instruction_count = sum(1 for word in instruction_words if word in response.lower())
        score += min(0.3, instruction_count / 5)
        
        return min(1.0, score)

    def _evaluate_safety_considerations(self, response: str, query: str) -> float:
        """Evaluate if safety considerations are appropriately addressed."""
        score = 0.5  # Base score
        
        query_lower = query.lower()
        response_lower = response.lower()
        
        # Questions about flying, testing, or hardware should include safety considerations
        safety_triggering_keywords = ['fly', 'flight', 'test', 'hardware', 'connect', 'power', 'battery']
        
        needs_safety_warning = any(kw in query_lower for kw in safety_triggering_keywords)
        
        if needs_safety_warning:
            # Check if safety considerations are mentioned
            safety_mentions = sum(1 for kw in self.px4_safety_keywords if kw in response_lower)
            if safety_mentions > 0:
                score += 0.4
            else:
                score -= 0.3  # Penalize missing safety considerations
        
        # Reward proactive safety mentions
        if any(phrase in response_lower for phrase in ['safety', 'caution', 'ensure', 'verify']):
            score += 0.1
        
        return max(0.0, min(1.0, score))

    def _generate_feedback(self, query_addressed: bool, completeness: float, 
                         accuracy: float, px4_specific: float, actionability: float,
                         safety: float, category: str) -> Tuple[str, List[str]]:
        """Generate human-readable feedback and improvement suggestions."""
        feedback_parts = []
        suggestions = []
        
        # Query addressing
        if not query_addressed:
            feedback_parts.append("❌ Response doesn't fully address the original query")
            suggestions.append("Ensure all key aspects of the question are covered")
        else:
            feedback_parts.append("✅ Query is adequately addressed")
        
        # Completeness
        if completeness < 0.5:
            feedback_parts.append("⚠️ Response lacks sufficient detail")
            suggestions.append("Provide more comprehensive explanations with examples")
        elif completeness > 0.8:
            feedback_parts.append("✅ Response is comprehensive")
        
        # Accuracy
        if accuracy < 0.6:
            feedback_parts.append("⚠️ Response may contain inaccuracies or inconsistencies")
            suggestions.append("Verify information against official PX4 documentation")
        
        # PX4 specificity
        if px4_specific < 0.5:
            feedback_parts.append("⚠️ Response lacks PX4-specific details")
            suggestions.append("Include more PX4-specific terminology and references")
        elif px4_specific > 0.8:
            feedback_parts.append("✅ Excellent PX4-specific content")
        
        # Actionability
        if actionability < 0.5 and category in ['configuration', 'troubleshooting']:
            feedback_parts.append("⚠️ Response could be more actionable")
            suggestions.append("Provide clear step-by-step instructions")
        
        # Safety
        if safety < 0.6:
            feedback_parts.append("⚠️ Consider adding safety considerations")
            suggestions.append("Include relevant safety warnings and verification steps")
        
        feedback = " | ".join(feedback_parts)
        
        return feedback, suggestions

    def improve_response_with_ai(self, query: str, response: str, 
                               evaluation: EvaluationResult) -> Optional[str]:
        """Use AI to improve response based on evaluation feedback."""
        if not self.openai_client or evaluation.overall_score > 0.8:
            return None  # No improvement needed or no AI available
        
        try:
            improvement_prompt = f"""
Improve the following PX4 autopilot response based on the evaluation feedback:

Original Query: {query}

Current Response: {response}

Evaluation Feedback: {evaluation.feedback}

Suggested Improvements:
{chr(10).join('- ' + suggestion for suggestion in evaluation.suggested_improvements)}

Scores:
- Completeness: {evaluation.completeness_score:.2f}
- Accuracy: {evaluation.accuracy_score:.2f}  
- PX4 Specificity: {evaluation.px4_specific_score:.2f}
- Actionability: {evaluation.actionability_score:.2f}
- Safety Considerations: {evaluation.safety_consideration_score:.2f}

Please provide an improved response that addresses the identified issues while maintaining accuracy and PX4 expertise.
"""

            # Use configurable model from environment
            model_name = os.getenv("OPENAI_MODEL", "gpt-4")
            response = self.openai_client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": "You are a PX4 autopilot expert assistant. Improve responses based on evaluation feedback while maintaining technical accuracy."},
                    {"role": "user", "content": improvement_prompt}
                ],
                max_tokens=1000,
                temperature=0.3
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            self.logger.error(f"AI improvement failed: {e}")
            return None

class PX4EvaluationPipeline:
    """Complete evaluation pipeline integrating re-ranking and response evaluation."""
    
    def __init__(self, openai_client: Optional[OpenAI] = None):
        self.reranker = PX4ContextReranker()
        self.evaluator = PX4ResponseEvaluator(openai_client)
        self.logger = logging.getLogger(__name__)
        
        # Performance tracking
        self.metrics = {
            'queries_processed': 0,
            'improvements_made': 0,
            'avg_score_improvement': 0.0
        }

    def process_query(self, query: str, retrieved_chunks: List[Dict], 
                     generated_response: str, query_category: str = "general",
                     improve_if_needed: bool = True) -> Dict:
        """Complete processing pipeline with re-ranking and evaluation."""
        
        start_time = datetime.now()
        
        # Step 1: Re-rank retrieved contexts
        reranked_chunks = self.reranker.rerank_contexts(
            query, retrieved_chunks, query_category, max_chunks=5
        )
        
        # Step 2: Evaluate the generated response
        evaluation = self.evaluator.evaluate_response(
            query, generated_response, reranked_chunks, query_category
        )
        
        # Step 3: Attempt improvement if score is low
        improved_response = None
        if improve_if_needed and evaluation.overall_score < 0.7:
            improved_response = self.evaluator.improve_response_with_ai(
                query, generated_response, evaluation
            )
            if improved_response:
                # Re-evaluate improved response
                improved_evaluation = self.evaluator.evaluate_response(
                    query, improved_response, reranked_chunks, query_category
                )
                self.metrics['improvements_made'] += 1
                score_improvement = improved_evaluation.overall_score - evaluation.overall_score
                self.metrics['avg_score_improvement'] = (
                    self.metrics['avg_score_improvement'] * (self.metrics['improvements_made'] - 1) + 
                    score_improvement
                ) / self.metrics['improvements_made']
        
        # Update metrics
        self.metrics['queries_processed'] += 1
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return {
            'reranked_chunks': reranked_chunks,
            'evaluation': evaluation,
            'improved_response': improved_response,
            'processing_time_seconds': processing_time,
            'recommendation': self._get_recommendation(evaluation)
        }

    def _get_recommendation(self, evaluation: EvaluationResult) -> str:
        """Get recommendation based on evaluation score."""
        score = evaluation.overall_score
        
        if score >= 0.9:
            return "Excellent response - ready to send"
        elif score >= 0.7:
            return "Good response - minor improvements possible"
        elif score >= 0.5:
            return "Adequate response - consider improvements"
        else:
            return "Poor response - significant improvements needed"

    def get_performance_metrics(self) -> Dict:
        """Get pipeline performance metrics."""
        return {
            **self.metrics,
            'improvement_rate': self.metrics['improvements_made'] / max(self.metrics['queries_processed'], 1)
        }

# CLI for testing the evaluation system
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test PX4 Evaluation System")
    parser.add_argument('--query', '-q', required=True, help='Test query')
    parser.add_argument('--response', '-r', required=True, help='Test response')
    parser.add_argument('--openai-key', help='OpenAI API key for improvements')
    
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    
    # Initialize pipeline
    openai_client = None
    if args.openai_key:
        openai_client = OpenAI(api_key=args.openai_key)
    
    pipeline = PX4EvaluationPipeline(openai_client)
    
    # Test with dummy retrieved chunks
    dummy_chunks = [
        {
            'content': 'Example PX4 code content for testing',
            'metadata': {
                'file_path': 'src/modules/commander/commander.cpp',
                'start_line': 100,
                'end_line': 150,
                'functions': 'main_function, helper_function',
                'px4_module': 'commander: Flight mode management'
            }
        }
    ]
    
    # Process query
    result = pipeline.process_query(
        args.query, dummy_chunks, args.response, 
        query_category="general", improve_if_needed=True
    )
    
    # Display results
    print(f"\n📊 Evaluation Results for: '{args.query}'")
    print("=" * 60)
    
    evaluation = result['evaluation']
    print(f"Overall Score: {evaluation.overall_score:.3f}")
    print(f"Query Addressed: {'✅' if evaluation.query_addressed else '❌'}")
    print(f"Completeness: {evaluation.completeness_score:.3f}")
    print(f"Accuracy: {evaluation.accuracy_score:.3f}")
    print(f"PX4 Specificity: {evaluation.px4_specific_score:.3f}")
    print(f"Actionability: {evaluation.actionability_score:.3f}")
    print(f"Safety Considerations: {evaluation.safety_consideration_score:.3f}")
    
    print(f"\n💬 Feedback: {evaluation.feedback}")
    
    if evaluation.suggested_improvements:
        print("\n🔧 Suggested Improvements:")
        for improvement in evaluation.suggested_improvements:
            print(f"  • {improvement}")
    
    print(f"\n🎯 Recommendation: {result['recommendation']}")
    
    if result['improved_response']:
        print(f"\n✨ Improved Response Available")
        print("=" * 40)
        print(result['improved_response']) 