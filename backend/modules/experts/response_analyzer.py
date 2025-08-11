"""
Response Completeness Analyzer for intelligent expert consultation.

This module provides LLM-based analysis of expert responses to determine
completeness and generate contextually relevant follow-up questions.
"""

import json
import re
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from datetime import datetime

from ..llm.ollama_client import OllamaClient


@dataclass
class ResponseCompleteness:
    """Data class for response completeness analysis results."""
    complete: bool
    missing_aspects: List[str]
    partial_info: str
    confidence: float
    follow_up_questions: List[str]
    analysis_reasoning: str


class LLMResponseAnalyzer:
    """
    LLM-based response analyzer for determining completeness and generating follow-up questions.
    
    Uses Ollama LLM to analyze expert responses and determine if they fully address
    the user's query, identifying missing aspects and generating relevant follow-up questions.
    """
    
    def __init__(self, llm_client: Optional[OllamaClient] = None):
        """
        Initialize the response analyzer.
        
        Args:
            llm_client: Ollama LLM client for analysis. If None, creates a new one.
        """
        self.llm_client = llm_client or OllamaClient()
        self.logger = self._setup_logger()
    
    def _setup_logger(self):
        """Setup logger for the analyzer."""
        import logging
        logger = logging.getLogger(__name__)
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger
    
    async def analyze_completeness(self, expert_response: str, user_query: str, context: Dict[str, Any] = None) -> ResponseCompleteness:
        """
        Analyze the completeness of an expert response using LLM.
        
        Args:
            expert_response: The expert's response text
            user_query: The original user query
            context: Optional context about the flight or query
            
        Returns:
            ResponseCompleteness object with analysis results
        """
        try:
            self.logger.info(f"[RESPONSE_ANALYZER] Analyzing completeness for query: {user_query[:50]}...")
            
            # Build analysis prompt
            analysis_prompt = self._build_analysis_prompt(expert_response, user_query, context)
            
            # Get LLM analysis
            llm_analysis = await self._get_llm_analysis(analysis_prompt)
            
            # Parse the analysis
            completeness_result = self._parse_analysis(llm_analysis)
            
            # Generate follow-up questions if needed
            if not completeness_result.complete:
                follow_up_prompt = self._build_follow_up_prompt(
                    expert_response, user_query, completeness_result.missing_aspects, context
                )
                llm_questions = await self._get_llm_analysis(follow_up_prompt)
                completeness_result.follow_up_questions = self._parse_questions(llm_questions)
            else:
                completeness_result.follow_up_questions = []
            
            self.logger.info(f"[RESPONSE_ANALYZER] Analysis complete - Complete: {completeness_result.complete}, Confidence: {completeness_result.confidence}")
            
            return completeness_result
            
        except Exception as e:
            self.logger.error(f"[RESPONSE_ANALYZER] Error analyzing completeness: {e}")
            # Return default incomplete result
            return ResponseCompleteness(
                complete=False,
                missing_aspects=["analysis_failed"],
                partial_info=expert_response,
                confidence=0.0,
                follow_up_questions=["Could you please rephrase your question?"],
                analysis_reasoning=f"Analysis failed: {str(e)}"
            )
    
    def _build_analysis_prompt(self, expert_response: str, user_query: str, context: Dict[str, Any] = None) -> str:
        """
        Build the LLM prompt for response completeness analysis.
        
        Args:
            expert_response: The expert's response
            user_query: The user's original query
            context: Optional context
            
        Returns:
            Formatted analysis prompt
        """
        context_str = ""
        if context:
            context_str = f"\nContext: {json.dumps(context, indent=2)}"
        
        return f"""
You are an expert aviation analyst evaluating the completeness of technical responses.

User Query: {user_query}

Expert Response: {expert_response}{context_str}

Analyze if the expert response COMPLETELY addresses the user's query. Consider:

1. **Technical Accuracy**: Does the response provide accurate technical information?
2. **Completeness**: Does it answer all aspects of the user's question?
3. **Relevance**: Is the response directly relevant to the query?
4. **Detail Level**: Is the level of detail appropriate for the query?

Respond in JSON format:
{{
    "complete": true/false,
    "confidence": 0.0-1.0,
    "missing_aspects": ["aspect1", "aspect2"],
    "partial_info": "summary of what was provided",
    "reasoning": "detailed explanation of why complete/incomplete"
}}

Focus on aviation/PX4 technical queries. Be strict about completeness - if any aspect is missing, mark as incomplete.
"""
    
    def _build_follow_up_prompt(self, expert_response: str, user_query: str, missing_aspects: List[str], context: Dict[str, Any] = None) -> str:
        """
        Build the LLM prompt for generating follow-up questions.
        
        Args:
            expert_response: The expert's response
            user_query: The user's original query
            missing_aspects: List of missing aspects
            context: Optional context
            
        Returns:
            Formatted follow-up prompt
        """
        context_str = ""
        if context:
            context_str = f"\nContext: {json.dumps(context, indent=2)}"
        
        return f"""
You are an expert aviation analyst generating follow-up questions for incomplete responses.

User Query: {user_query}

Expert Response: {expert_response}

Missing Aspects: {', '.join(missing_aspects)}{context_str}

Generate 2-3 specific, actionable follow-up questions that would help complete the user's query.
Focus on aviation/PX4 technical details and be specific to the missing aspects.

Respond in JSON format:
{{
    "questions": [
        "Specific question about missing aspect 1",
        "Specific question about missing aspect 2",
        "General clarification question if needed"
    ]
}}

Make questions specific, technical, and actionable for aviation users.
"""
    
    async def _get_llm_analysis(self, prompt: str) -> str:
        """
        Get LLM analysis for the given prompt.
        
        Args:
            prompt: The analysis prompt
            
        Returns:
            LLM response text
        """
        try:
            # Use the Ollama client to get analysis - run in executor since generate_response is sync
            import asyncio
            loop = asyncio.get_running_loop()
            response = await loop.run_in_executor(
                None, 
                lambda: self.llm_client.generate_response(
                    prompt=prompt,
                    temperature=0.3,  # Lower temperature for more consistent analysis
                    max_tokens=500,
                    timeout=30
                )
            )
            
            if not response or response.startswith("Error"):
                raise Exception(f"LLM analysis failed: {response}")
            
            return response.strip()
            
        except Exception as e:
            self.logger.error(f"[RESPONSE_ANALYZER] LLM analysis failed: {e}")
            raise
    
    def _parse_analysis(self, llm_analysis: str) -> ResponseCompleteness:
        """
        Parse the LLM analysis response into a ResponseCompleteness object.
        
        Args:
            llm_analysis: The LLM analysis response
            
        Returns:
            Parsed ResponseCompleteness object
        """
        try:
            # Try to extract JSON from the response
            json_match = re.search(r'\{.*\}', llm_analysis, re.DOTALL)
            if json_match:
                analysis_json = json.loads(json_match.group())
            else:
                # Fallback parsing
                analysis_json = self._fallback_parse_analysis(llm_analysis)
            
            return ResponseCompleteness(
                complete=analysis_json.get('complete', False),
                missing_aspects=analysis_json.get('missing_aspects', []),
                partial_info=analysis_json.get('partial_info', ''),
                confidence=float(analysis_json.get('confidence', 0.0)),
                follow_up_questions=[],  # Will be populated later
                analysis_reasoning=analysis_json.get('reasoning', '')
            )
            
        except Exception as e:
            self.logger.error(f"[RESPONSE_ANALYZER] Error parsing analysis: {e}")
            # Return default incomplete result
            return ResponseCompleteness(
                complete=False,
                missing_aspects=["parsing_failed"],
                partial_info="",
                confidence=0.0,
                follow_up_questions=[],
                analysis_reasoning=f"Parsing failed: {str(e)}"
            )
    
    def _fallback_parse_analysis(self, llm_analysis: str) -> Dict[str, Any]:
        """
        Fallback parsing when JSON extraction fails.
        
        Args:
            llm_analysis: The LLM analysis response
            
        Returns:
            Parsed analysis dictionary
        """
        # Simple keyword-based parsing
        analysis_lower = llm_analysis.lower()
        
        complete = any(word in analysis_lower for word in ['complete', 'fully', 'comprehensive'])
        confidence = 0.8 if complete else 0.3
        
        missing_aspects = []
        if 'missing' in analysis_lower or 'incomplete' in analysis_lower:
            missing_aspects = ['technical_details', 'context']
        
        return {
            'complete': complete,
            'confidence': confidence,
            'missing_aspects': missing_aspects,
            'partial_info': 'Analysis parsing failed',
            'reasoning': llm_analysis[:200] + '...' if len(llm_analysis) > 200 else llm_analysis
        }
    
    def _parse_questions(self, llm_questions: str) -> List[str]:
        """
        Parse follow-up questions from LLM response.
        
        Args:
            llm_questions: The LLM questions response
            
        Returns:
            List of parsed questions
        """
        try:
            # Try to extract JSON from the response
            json_match = re.search(r'\{.*\}', llm_questions, re.DOTALL)
            if json_match:
                questions_json = json.loads(json_match.group())
                return questions_json.get('questions', [])
            else:
                # Fallback: extract questions using regex
                questions = re.findall(r'["\']([^"\']*\?)["\']', llm_questions)
                if not questions:
                    # Last resort: split by newlines and look for question marks
                    lines = llm_questions.split('\n')
                    questions = [line.strip() for line in lines if '?' in line and line.strip()]
                
                return questions[:3]  # Limit to 3 questions
                
        except Exception as e:
            self.logger.error(f"[RESPONSE_ANALYZER] Error parsing questions: {e}")
            return ["Could you please provide more details about your question?"]
    
    async def generate_follow_up_questions(self, partial_response: str, user_query: str, missing_aspects: List[str] = None) -> List[str]:
        """
        Generate follow-up questions for partial responses.
        
        Args:
            partial_response: The partial expert response
            user_query: The original user query
            missing_aspects: Optional list of missing aspects
            
        Returns:
            List of follow-up questions
        """
        try:
            if not missing_aspects:
                missing_aspects = ["technical_details", "context"]
            
            follow_up_prompt = self._build_follow_up_prompt(
                partial_response, user_query, missing_aspects
            )
            
            llm_questions = await self._get_llm_analysis(follow_up_prompt)
            return self._parse_questions(llm_questions)
            
        except Exception as e:
            self.logger.error(f"[RESPONSE_ANALYZER] Error generating follow-up questions: {e}")
            return ["Could you please rephrase your question or provide more context?"] 