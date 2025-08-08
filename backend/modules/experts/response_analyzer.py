"""
Response Completeness Analyzer for intelligent conversational retries.

This module uses LLM to analyze if expert responses fully address user queries
and generates intelligent follow-up questions when responses are incomplete.
"""

import json
import logging
import re
import asyncio
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from ..llm.ollama_client import OllamaClient


@dataclass
class ResponseCompleteness:
    """Result of response completeness analysis."""
    complete: bool
    missing_aspects: List[str]
    partial_info: str
    confidence: float


class LLMResponseAnalyzer:
    """Uses LLM to intelligently analyze response completeness and generate follow-up questions."""
    
    def __init__(self, llm_client: Optional[OllamaClient] = None):
        """
        Initialize the LLM response analyzer.
        
        Args:
            llm_client: LLM client for analysis (creates default if None)
        """
        self.llm_client = llm_client or OllamaClient(instance_name="analysis")
        self.logger = logging.getLogger(__name__)
        
    async def analyze_completeness(self, expert_response: str, user_query: str) -> ResponseCompleteness:
        """
        Use LLM to analyze if expert response fully addresses user query.
        
        Args:
            expert_response: The response from the expert
            user_query: The original user query
            
        Returns:
            ResponseCompleteness with analysis results
        """
        analysis_prompt = f"""
        Analyze if this expert response fully addresses the user's query.
        
        User Query: "{user_query}"
        Expert Response: "{expert_response}"
        
        Evaluate the response and return a JSON object with:
        1. "complete": boolean - does the response fully answer the user's question?
        2. "missing_aspects": array of strings - what specific aspects are missing or unclear?
        3. "partial_info": string - what useful information was provided (even if incomplete)?
        4. "confidence": float 0-1 - how confident are you in this analysis?
        
        Focus on aviation/PX4 domain knowledge. Be specific about what's missing.
        """
        
        try:
            loop = asyncio.get_running_loop()
            analysis_text = await loop.run_in_executor(
                None,
                lambda: self.llm_client.generate(
                    prompt=analysis_prompt,
                    temperature=0.3,
                    max_tokens=300
                )
            )
            
            return self.parse_analysis(analysis_text)
            
        except Exception as e:
            self.logger.error(f"Error analyzing response completeness: {str(e)}")
            # Fallback to basic analysis
            return self._fallback_analysis(expert_response, user_query)
    
    async def generate_follow_up_questions(self, partial_response: str, user_query: str) -> List[str]:
        """
        Use LLM to generate intelligent follow-up questions.
        
        Args:
            partial_response: The incomplete response from the expert
            user_query: The original user query
            
        Returns:
            List of specific clarifying questions
        """
        questions_prompt = f"""
        The user asked: "{user_query}"
        The expert provided: "{partial_response}"
        
        This response is incomplete. Generate 2-3 specific clarifying questions that would help 
        get a more complete answer from the expert. Focus on:
        - Missing technical details about PX4 parameters, modes, or implementation
        - Unclear aspects that need clarification
        - Additional context that would improve the response
        - Specific aviation/flight data domain questions
        
        Return only the questions as a JSON array of strings.
        Make questions specific and actionable for the expert.
        """
        
        try:
            loop = asyncio.get_running_loop()
            questions_text = await loop.run_in_executor(
                None,
                lambda: self.llm_client.generate(
                    prompt=questions_prompt,
                    temperature=0.5,
                    max_tokens=200
                )
            )
            
            return self.parse_questions(questions_text)
            
        except Exception as e:
            self.logger.error(f"Error generating follow-up questions: {str(e)}")
            # Fallback to generic questions
            return self._fallback_questions(user_query)
    
    def parse_analysis(self, llm_analysis: str) -> ResponseCompleteness:
        """Parse LLM analysis response into structured format."""
        try:
            # Try to extract JSON from the response
            json_match = re.search(r'\{.*\}', llm_analysis, re.DOTALL)
            if json_match:
                analysis_json = json.loads(json_match.group())
            else:
                # Try to parse the entire response as JSON
                analysis_json = json.loads(llm_analysis)
            
            return ResponseCompleteness(
                complete=analysis_json.get('complete', False),
                missing_aspects=analysis_json.get('missing_aspects', []),
                partial_info=analysis_json.get('partial_info', ''),
                confidence=analysis_json.get('confidence', 0.5)
            )
            
        except (json.JSONDecodeError, KeyError) as e:
            self.logger.warning(f"Failed to parse LLM analysis: {str(e)}")
            return self._fallback_analysis("", "")
    
    def parse_questions(self, llm_questions: str) -> List[str]:
        """Parse LLM questions response into list format."""
        try:
            # Try to extract JSON array from the response
            json_match = re.search(r'\[.*\]', llm_questions, re.DOTALL)
            if json_match:
                questions_json = json.loads(json_match.group())
            else:
                # Try to parse the entire response as JSON
                questions_json = json.loads(llm_questions)
            
            if isinstance(questions_json, list):
                return [str(q) for q in questions_json if q]
            else:
                return []
                
        except (json.JSONDecodeError, TypeError) as e:
            self.logger.warning(f"Failed to parse LLM questions: {str(e)}")
            return self._fallback_questions("")
    
    def _fallback_analysis(self, expert_response: str, user_query: str) -> ResponseCompleteness:
        """Fallback analysis when LLM fails."""
        # Simple rule-based fallback
        response_lower = expert_response.lower()
        query_lower = user_query.lower()
        
        # Check for placeholder responses
        placeholder_phrases = [
            "i can help with px4", "common topics include", "placeholder response"
        ]
        
        is_placeholder = any(phrase in response_lower for phrase in placeholder_phrases)
        
        # Check for technical content
        technical_terms = ["parameter", "mode", "failsafe", "com_", "rtl", "mission"]
        has_technical_content = any(term in response_lower for term in technical_terms)
        
        # Simple completeness check
        complete = not is_placeholder and has_technical_content and len(expert_response) > 50
        
        return ResponseCompleteness(
            complete=complete,
            missing_aspects=["technical_details"] if not has_technical_content else [],
            partial_info=expert_response if not is_placeholder else "",
            confidence=0.6 if complete else 0.3
        )
    
    def _fallback_questions(self, user_query: str) -> List[str]:
        """Fallback questions when LLM fails."""
        return [
            f"Can you provide more specific technical details about {user_query}?",
            f"What PX4 parameters or modes are relevant to {user_query}?",
            f"Could you explain the implementation details for {user_query}?"
        ] 