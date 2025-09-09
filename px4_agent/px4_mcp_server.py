#!/usr/bin/env python3
"""
PX4 MCP Server
Exposes PX4 chatbot functionality as MCP tools for any chat agent to use.
"""

import os
import sys
import json
import logging
import asyncio
from pathlib import Path
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, asdict
import time

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Import PX4 chatbot components
try:
    from px4_chatbot import EnhancedPX4ChatBot, PX4KnowledgeBase
    from px4_evaluator import PX4EvaluationPipeline
    from embedding_generator import EnhancedPX4EmbeddingGenerator
    from openai import OpenAI
except ImportError as e:
    print(f"Missing required packages. Install with:")
    print("pip install openai sentence-transformers python-dotenv")
    print(f"Actual import error: {e}")
    sys.exit(1)

@dataclass
class PX4QueryResult:
    """Result from PX4 query processing."""
    response: str
    context_chunks: List[Dict]
    evaluation: Optional[Dict] = None
    processing_time: float = 0.0
    query_category: str = "general"
    confidence_score: float = 0.0

class PX4MCPServer:
    """MCP Server that exposes PX4 chatbot functionality."""
    
    def __init__(self, px4_path: str = "./PX4_firmware", 
                 db_path: str = "./px4_embeddings",
                 enable_evaluation: bool = True):
        """
        Initialize the PX4 MCP Server.
        
        Args:
            px4_path: Path to PX4 firmware directory
            db_path: Path to embeddings database
            enable_evaluation: Whether to enable response evaluation
        """
        self.px4_path = Path(px4_path)
        self.db_path = Path(db_path)
        self.enable_evaluation = enable_evaluation
        
        # Initialize components
        self.chatbot = None
        self.evaluator = None
        self.knowledge_base = PX4KnowledgeBase()
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        
        # Initialize the chatbot
        self._initialize_chatbot()
        
    def _initialize_chatbot(self):
        """Initialize the PX4 chatbot components."""
        try:
            self.chatbot = EnhancedPX4ChatBot(
                px4_path=str(self.px4_path),
                db_path=str(self.db_path),
                enable_evaluation=self.enable_evaluation,
                use_mcp=False  # We're the MCP server, don't use MCP client
            )
            
            if self.enable_evaluation:
                self.evaluator = PX4EvaluationPipeline()
                
            self.logger.info("PX4 MCP Server initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize PX4 chatbot: {e}")
            raise
    
    async def process_query(self, query: str, 
                          include_evaluation: bool = False,
                          max_context_chunks: int = 8) -> PX4QueryResult:
        """
        Process a PX4-related query and return comprehensive results.
        
        Args:
            query: The user's question about PX4
            include_evaluation: Whether to include response evaluation
            max_context_chunks: Maximum number of context chunks to return
            
        Returns:
            PX4QueryResult with response and metadata
        """
        start_time = time.time()
        
        try:
            # Generate response using the chatbot
            response, context = self.chatbot.generate_response(
                query, 
                show_evaluation=include_evaluation
            )
            
            # Extract relevant information
            context_chunks = context.get('code_results', [])[:max_context_chunks]
            query_category = context.get('category', 'general')
            
            # Calculate confidence score based on context quality
            confidence_score = self._calculate_confidence_score(context_chunks, query_category)
            
            # Include evaluation if requested
            evaluation = None
            if include_evaluation and self.evaluator:
                evaluation = context.get('evaluation', {})
            
            processing_time = time.time() - start_time
            
            return PX4QueryResult(
                response=response,
                context_chunks=context_chunks,
                evaluation=evaluation,
                processing_time=processing_time,
                query_category=query_category,
                confidence_score=confidence_score
            )
            
        except Exception as e:
            self.logger.error(f"Error processing query: {e}")
            return PX4QueryResult(
                response=f"Error processing query: {str(e)}",
                context_chunks=[],
                processing_time=time.time() - start_time,
                confidence_score=0.0
            )
    
    def _calculate_confidence_score(self, context_chunks: List[Dict], category: str) -> float:
        """Calculate confidence score based on context quality."""
        if not context_chunks:
            return 0.0
        
        # Average semantic similarity scores
        scores = [chunk.get('score', 0.0) for chunk in context_chunks]
        avg_score = sum(scores) / len(scores) if scores else 0.0
        
        # Boost score for specific categories
        category_boost = {
            'flight_operations': 1.1,
            'configuration': 1.05,
            'troubleshooting': 1.1,
            'development': 1.0
        }
        
        boost = category_boost.get(category, 1.0)
        return min(avg_score * boost, 1.0)
    
    async def search_px4_code(self, query: str, max_results: int = 8) -> List[Dict]:
        """
        Search PX4 codebase for relevant code snippets.
        
        Args:
            query: Search query
            max_results: Maximum number of results
            
        Returns:
            List of code snippets with metadata
        """
        try:
            results = self.chatbot.search_code_context(query, max_results)
            return results
        except Exception as e:
            self.logger.error(f"Error searching code: {e}")
            return []
    
    async def get_px4_domain_knowledge(self, topic: str) -> str:
        """
        Get PX4 domain knowledge for a specific topic.
        
        Args:
            topic: The topic to get knowledge for
            
        Returns:
            Domain knowledge text
        """
        try:
            return self.knowledge_base.get_context_for_topic(topic)
        except Exception as e:
            self.logger.error(f"Error getting domain knowledge: {e}")
            return ""
    
    async def categorize_question(self, question: str) -> str:
        """
        Categorize a PX4-related question.
        
        Args:
            question: The question to categorize
            
        Returns:
            Question category
        """
        try:
            return self.knowledge_base.identify_question_category(question)
        except Exception as e:
            self.logger.error(f"Error categorizing question: {e}")
            return "general"
    
    async def get_flight_modes(self, vehicle_type: str = "multicopter") -> List[str]:
        """
        Get available flight modes for a vehicle type.
        
        Args:
            vehicle_type: Type of vehicle (multicopter, fixed_wing, vtol)
            
        Returns:
            List of available flight modes
        """
        try:
            modes = self.knowledge_base.px4_concepts.get("flight_modes", {})
            return modes.get(vehicle_type, [])
        except Exception as e:
            self.logger.error(f"Error getting flight modes: {e}")
            return []
    
    async def get_common_issues(self, category: str = "all") -> List[str]:
        """
        Get common PX4 issues by category.
        
        Args:
            category: Issue category (calibration, flight_issues, etc.)
            
        Returns:
            List of common issues
        """
        try:
            if category == "all":
                all_issues = []
                for cat_issues in self.knowledge_base.common_issues.values():
                    all_issues.extend(cat_issues)
                return all_issues
            else:
                return self.knowledge_base.common_issues.get(category, [])
        except Exception as e:
            self.logger.error(f"Error getting common issues: {e}")
            return []
    
    def close(self):
        """Clean up resources."""
        if self.chatbot:
            self.chatbot.close()

# MCP Tool Definitions
MCP_TOOLS = {
    "px4_query": {
        "description": "Process a PX4-related query and get comprehensive response with context",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The PX4-related question to process"
                },
                "include_evaluation": {
                    "type": "boolean",
                    "description": "Whether to include response evaluation",
                    "default": False
                },
                "max_context_chunks": {
                    "type": "integer",
                    "description": "Maximum number of context chunks to return",
                    "default": 8
                }
            },
            "required": ["query"]
        }
    },
    "px4_code_search": {
        "description": "Search PX4 codebase for relevant code snippets",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query for PX4 code"
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of results",
                    "default": 8
                }
            },
            "required": ["query"]
        }
    },
    "px4_domain_knowledge": {
        "description": "Get PX4 domain knowledge for a specific topic",
        "inputSchema": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "The topic to get knowledge for"
                }
            },
            "required": ["topic"]
        }
    },
    "px4_question_categorize": {
        "description": "Categorize a PX4-related question",
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "The question to categorize"
                }
            },
            "required": ["question"]
        }
    },
    "px4_flight_modes": {
        "description": "Get available flight modes for a vehicle type",
        "inputSchema": {
            "type": "object",
            "properties": {
                "vehicle_type": {
                    "type": "string",
                    "description": "Type of vehicle (multicopter, fixed_wing, vtol)",
                    "default": "multicopter"
                }
            }
        }
    },
    "px4_common_issues": {
        "description": "Get common PX4 issues by category",
        "inputSchema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "Issue category (calibration, flight_issues, etc.)",
                    "default": "all"
                }
            }
        }
    }
}

# MCP Server Implementation
class PX4MCPServerProtocol:
    """MCP Server protocol implementation."""
    
    def __init__(self, server: PX4MCPServer):
        self.server = server
        self.logger = logging.getLogger(__name__)
    
    async def handle_request(self, request: Dict) -> Dict:
        """Handle MCP tool requests."""
        try:
            tool_name = request.get("name")
            arguments = request.get("arguments", {})
            
            if tool_name == "px4_query":
                result = await self.server.process_query(
                    arguments["query"],
                    arguments.get("include_evaluation", False),
                    arguments.get("max_context_chunks", 8)
                )
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": result.response
                        }
                    ],
                    "metadata": asdict(result)
                }
            
            elif tool_name == "px4_code_search":
                results = await self.server.search_px4_code(
                    arguments["query"],
                    arguments.get("max_results", 8)
                )
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(results, indent=2)
                        }
                    ]
                }
            
            elif tool_name == "px4_domain_knowledge":
                knowledge = await self.server.get_px4_domain_knowledge(arguments["topic"])
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": knowledge
                        }
                    ]
                }
            
            elif tool_name == "px4_question_categorize":
                category = await self.server.categorize_question(arguments["question"])
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": category
                        }
                    ]
                }
            
            elif tool_name == "px4_flight_modes":
                modes = await self.server.get_flight_modes(arguments.get("vehicle_type", "multicopter"))
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(modes, indent=2)
                        }
                    ]
                }
            
            elif tool_name == "px4_common_issues":
                issues = await self.server.get_common_issues(arguments.get("category", "all"))
                return {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(issues, indent=2)
                        }
                    ]
                }
            
            else:
                raise ValueError(f"Unknown tool: {tool_name}")
                
        except Exception as e:
            self.logger.error(f"Error handling request: {e}")
            return {
                "content": [
                    {
                        "type": "text",
                        "text": f"Error: {str(e)}"
                    }
                ]
            }

# Main server function
async def main():
    """Main server function."""
    # Initialize the PX4 MCP server
    server = PX4MCPServer()
    protocol = PX4MCPServerProtocol(server)
    
    try:
        # This would integrate with the actual MCP stdio protocol
        # For now, this is a demonstration of the server structure
        print("PX4 MCP Server initialized")
        print("Available tools:")
        for tool_name, tool_def in MCP_TOOLS.items():
            print(f"  - {tool_name}: {tool_def['description']}")
        
        # Keep server running
        while True:
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        print("\nShutting down PX4 MCP Server...")
        server.close()

if __name__ == "__main__":
    asyncio.run(main()) 