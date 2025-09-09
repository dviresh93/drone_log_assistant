#!/usr/bin/env python3
"""
PX4 Expert Chatbot
An intelligent assistant for PX4 autopilot development and configuration.
Combines vector database search with comprehensive PX4 domain knowledge.
Now includes advanced re-ranking and response evaluation.
"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import click
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt
from rich.markdown import Markdown
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
import re

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()  # Load .env file from current directory
except ImportError:
    # If python-dotenv is not installed, continue without it
    pass

try:
    from embedding_generator import EnhancedPX4EmbeddingGenerator
    from openai import OpenAI
    from px4_evaluator import PX4EvaluationPipeline, PX4ContextReranker, PX4ResponseEvaluator
    from mcp_client import MCPClient
    from filesystem_mcp_client import FilesystemMCPClient
except ImportError as e:
    print(f"Missing required packages. Install with:")
    print("pip install openai sentence-transformers python-dotenv")
    sys.exit(1)

class PX4KnowledgeBase:
    """PX4-specific knowledge base with domain expertise."""
    
    def __init__(self):
        self.px4_concepts = {
            "flight_modes": {
                "multicopter": [
                    "Position Mode", "Altitude Mode", "Stabilized Mode", "Acro Mode",
                    "Orbit Mode", "Takeoff Mode", "Land Mode", "Hold Mode", 
                    "Follow Me Mode", "Mission Mode", "Return Mode", "Offboard Mode"
                ],
                "fixed_wing": [
                    "Position Mode", "Altitude Mode", "Stabilized Mode", "Acro Mode",
                    "Manual Mode", "Takeoff Mode", "Land Mode", "Hold Mode",
                    "Mission Mode", "Return Mode", "Offboard Mode"
                ],
                "vtol": [
                    "Mission Mode", "Return Mode", "Land Mode", "Transition modes"
                ]
            },
            "flight_controllers": [
                "Pixhawk 6X", "Pixhawk 6C", "Pixhawk 5X", "Pixhawk 4", "Cube Orange",
                "CUAV V5+", "Holybro Kakute", "ModalAI VOXL", "ARK Electronics"
            ],
            "sensors": {
                "mandatory": ["IMU", "Magnetometer", "Barometer"],
                "optional": ["GPS", "Airspeed", "Distance sensors", "Optical flow", "Camera"],
                "calibration": ["Accelerometer", "Gyroscope", "Magnetometer", "Level horizon"]
            },
            "communication": [
                "MAVLink", "MAVROS", "MAVSDK", "QGroundControl", "Telemetry radios"
            ],
            "development": [
                "PX4 firmware", "Gazebo simulation", "SITL", "HITL", "ROS integration",
                "Offboard control", "Custom modules", "uORB messaging"
            ],
            "safety_features": [
                "Failsafes", "Geofence", "Return-to-Launch", "Land mode", "Kill switch",
                "Battery failsafe", "RC loss failsafe", "Data link loss"
            ]
        }
        
        self.common_issues = {
            "calibration": [
                "Compass calibration failed",
                "Accelerometer calibration issues",
                "Gyroscope drift",
                "Level horizon problems"
            ],
            "flight_issues": [
                "Vehicle won't arm",
                "GPS lock issues",
                "Unstable flight",
                "Altitude hold problems",
                "Position drift"
            ],
            "setup_issues": [
                "Firmware upload failed",
                "Parameter loading issues",
                "Sensor detection problems",
                "ESC calibration"
            ]
        }
        
        self.px4_architecture = {
            "core_modules": [
                "commander", "navigator", "attitude_estimator", "position_estimator",
                "mc_att_control", "mc_pos_control", "fw_att_control", "fw_pos_control",
                "sensors", "mavlink", "ekf2", "land_detector"
            ],
            "flight_stack_layers": {
                "applications": "Flight modes, navigation, mission planning",
                "control": "Attitude and position controllers",
                "estimation": "State estimation (EKF2, complementary filters)",
                "drivers": "Sensor and actuator drivers",
                "platform": "Hardware abstraction layer"
            }
        }

    def get_context_for_topic(self, topic: str) -> str:
        """Get relevant PX4 context for a given topic."""
        topic_lower = topic.lower()
        context_parts = []
        
        # Flight modes context
        if any(mode in topic_lower for mode in ["mode", "flight", "stabilized", "position", "altitude"]):
            context_parts.append("PX4 Flight Modes: " + 
                ", ".join(self.px4_concepts["flight_modes"]["multicopter"]))
        
        # Hardware context
        if any(hw in topic_lower for hw in ["pixhawk", "controller", "hardware", "board"]):
            context_parts.append("Supported Flight Controllers: " + 
                ", ".join(self.px4_concepts["flight_controllers"]))
        
        # Sensor context
        if any(sensor in topic_lower for sensor in ["sensor", "imu", "gps", "compass", "calibrat"]):
            context_parts.append("PX4 Sensors - Mandatory: " + 
                ", ".join(self.px4_concepts["sensors"]["mandatory"]) +
                "; Optional: " + ", ".join(self.px4_concepts["sensors"]["optional"]))
        
        # Safety context
        if any(safety in topic_lower for safety in ["safety", "failsafe", "emergency", "rtl"]):
            context_parts.append("PX4 Safety Features: " + 
                ", ".join(self.px4_concepts["safety_features"]))
        
        # Development context
        if any(dev in topic_lower for dev in ["develop", "code", "module", "ros", "mavlink"]):
            context_parts.append("PX4 Development: " + 
                ", ".join(self.px4_concepts["development"]))
        
        return " | ".join(context_parts) if context_parts else ""

    def identify_question_category(self, question: str) -> str:
        """Identify the category of the user's question."""
        question_lower = question.lower()
        
        if any(word in question_lower for word in ["calibrat", "setup", "config"]):
            return "configuration"
        elif any(word in question_lower for word in ["fly", "flight", "mode", "control"]):
            return "flight_operations"
        elif any(word in question_lower for word in ["sensor", "hardware", "connect"]):
            return "hardware"
        elif any(word in question_lower for word in ["code", "develop", "module", "ros"]):
            return "development"
        elif any(word in question_lower for word in ["error", "problem", "issue", "fail"]):
            return "troubleshooting"
        else:
            return "general"

class ConversationMemory:
    """Manages conversation context and memory."""
    
    def __init__(self, max_history: int = 10):
        self.max_history = max_history
        self.conversation_history = []
        self.current_context = {}
        
    def add_exchange(self, user_input: str, bot_response: str, context: Dict = None):
        """Add a conversation exchange to memory."""
        exchange = {
            "timestamp": datetime.now().isoformat(),
            "user": user_input,
            "bot": bot_response,
            "context": context or {}
        }
        
        self.conversation_history.append(exchange)
        
        # Keep only recent history
        if len(self.conversation_history) > self.max_history:
            self.conversation_history = self.conversation_history[-self.max_history:]
    
    def get_recent_context(self, n_recent: int = 3) -> str:
        """Get context from recent conversation."""
        if not self.conversation_history:
            return ""
        
        recent = self.conversation_history[-n_recent:]
        context_parts = []
        
        for exchange in recent:
            context_parts.append(f"User asked: {exchange['user']}")
            # Include brief bot response context
            bot_summary = exchange['bot'][:200] + "..." if len(exchange['bot']) > 200 else exchange['bot']
            context_parts.append(f"Bot responded about: {bot_summary}")
        
        return " | ".join(context_parts)

class EnhancedPX4ChatBot:
    """Enhanced PX4 expert chatbot with advanced evaluation and re-ranking."""
    
    def __init__(self, px4_path: str = "./PX4_firmware", db_path: str = "./px4_embeddings", 
                 enable_evaluation: bool = True, use_mcp: bool = True):
        self.console = Console()
        self.px4_path = Path(px4_path)
        self.db_path = Path(db_path)
        self.enable_evaluation = enable_evaluation
        
        # Initialize components
        self.knowledge_base = PX4KnowledgeBase()
        self.memory = ConversationMemory()
        
        # Initialize query processing logger
        self.query_logger = logging.getLogger('px4_agent.query_processor')
        
        # Initialize MCP clients
        self.use_mcp = use_mcp
        self.mcp_client = MCPClient() if use_mcp else None
        
        # Initialize filesystem MCP client for enhanced file reading
        self.filesystem_mcp_client = None
        if use_mcp:
            try:
                self.filesystem_mcp_client = FilesystemMCPClient(str(self.px4_path))
                if self.filesystem_mcp_client.is_available():
                    self.console.print("✅ Filesystem MCP client connected", style="green")
                else:
                    self.console.print("⚠️  Filesystem MCP client not available", style="yellow")
                    self.filesystem_mcp_client = None
            except Exception as e:
                self.console.print(f"⚠️  Filesystem MCP client failed to initialize: {e}", style="yellow")
                self.filesystem_mcp_client = None
        
        # Initialize embedding generator
        try:
            self.embedder = EnhancedPX4EmbeddingGenerator(str(self.px4_path), str(self.db_path))
            self.console.print("✅ Vector database connected", style="green")
        except Exception as e:
            self.console.print(f"⚠️  Vector database not available: {e}", style="yellow")
            self.embedder = None
        
        # Initialize OpenAI (load from environment variables)
        self.openai_client = None
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key and api_key != "your_openai_api_key_here":  # Check it's not the placeholder
            try:
                # Support custom model from environment
                self.openai_model = os.getenv("OPENAI_MODEL", "gpt-4")
                self.openai_client = OpenAI(api_key=api_key)
                # Test the connection
                self.openai_client.models.list()
                self.console.print(f"✅ OpenAI API connected (model: {self.openai_model})", style="green")
            except Exception as e:
                self.console.print(f"⚠️  OpenAI API connection failed: {e}", style="yellow")
                self.openai_client = None
        else:
            if api_key == "your_openai_api_key_here":
                self.console.print("⚠️  Please set your actual OpenAI API key in .env file", style="yellow")
            else:
                self.console.print("⚠️  No OpenAI API key found in .env (will use rule-based responses)", style="yellow")
        
        # Initialize evaluation pipeline
        if self.enable_evaluation:
            try:
                self.evaluation_pipeline = PX4EvaluationPipeline(self.openai_client)
                self.console.print("✅ Evaluation pipeline initialized", style="green")
            except Exception as e:
                self.console.print(f"⚠️  Evaluation pipeline not available: {e}", style="yellow")
                self.evaluation_pipeline = None
        else:
            self.evaluation_pipeline = None
        
        # Setup logging
        logging.basicConfig(level=logging.WARNING)  # Reduce noise
    
    def close(self):
        """Clean up resources."""
        if self.filesystem_mcp_client:
            try:
                self.filesystem_mcp_client.close()
            except Exception as e:
                self.console.print(f"⚠️  Error closing filesystem MCP client: {e}", style="yellow")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        
    def search_code_context(self, query: str, max_results: int = 8) -> List[Dict]:
        """
        Enhanced code context search using hybrid approach:
        Step 1: Use existing vector search (unchanged)
        Step 2: Use MCP to read complete files found by vector search
        Step 3: Combine both contexts for richer responses
        """
        # Step 1: Use existing vector DB search (unchanged)
        vector_results = []
        if self.embedder:
            try:
                vector_results = self.embedder.search_similar(query, n_results=max_results)
            except Exception as e:
                self.console.print(f"⚠️  Vector search failed: {e}", style="yellow")
        
        # Step 2: Use MCP filesystem to read complete files found by vector search
        enhanced_results = []
        if self.filesystem_mcp_client and vector_results:
            try:
                for result in vector_results:
                    file_path = result.get('file_path', '')
                    if file_path:
                        # Try to read the complete file content
                        full_content = self.filesystem_mcp_client.read_file(file_path)
                        if full_content:
                            # Create enhanced result with both chunk and full file
                            enhanced_result = {
                                **result,
                                'full_file_content': full_content,
                                'has_full_content': True
                            }
                            enhanced_results.append(enhanced_result)
                        else:
                            # Keep original result if full file reading fails
                            enhanced_results.append(result)
                    else:
                        enhanced_results.append(result)
                
                if enhanced_results:
                    self.console.print(f"✨ Enhanced {len(enhanced_results)} results with full file content", style="dim green")
                    return enhanced_results
                    
            except Exception as e:
                self.console.print(f"⚠️  MCP filesystem enhancement failed: {e}", style="yellow")
        
        # Step 3: Fallback to original vector results if MCP enhancement fails
        if vector_results:
            return vector_results
        
        # Final fallback: Try original MCP client if available
        if self.use_mcp and self.mcp_client:
            try:
                mcp_results = self.mcp_client.get_code_snippets(query, max_results)
                if mcp_results:
                    return mcp_results
            except Exception as e:
                self.console.print(f"⚠️  MCP search failed: {e}", style="yellow")
        
        return []
    
    def generate_response(self, user_input: str, show_evaluation: bool = False) -> Tuple[str, Dict]:
        """Generate an intelligent response with optional evaluation and improvement."""
        import time
        start_time = time.time()
        
        # STEP 1: User query received and categorization
        self.query_logger.info(f"STEP 1: User query received: '{user_input}'")
        category = self.knowledge_base.identify_question_category(user_input)
        self.query_logger.info(f"STEP 1: Question categorized as: {category}")
        
        # STEP 2: Context gathering
        self.query_logger.info("STEP 2: Starting context gathering...")
        
        # Get relevant code context (more results for better re-ranking)
        self.query_logger.info("STEP 2: Searching vector database for relevant code...")
        raw_code_results = self.search_code_context(user_input, max_results=8)
        self.query_logger.info(f"STEP 2: Found {len(raw_code_results)} code results from vector search")
        
        # Get PX4 domain context
        self.query_logger.info("STEP 2: Gathering PX4 domain knowledge...")
        domain_context = self.knowledge_base.get_context_for_topic(user_input)
        self.query_logger.info(f"STEP 2: Domain context gathered: {len(domain_context)} characters")
        
        # Get conversation context
        self.query_logger.info("STEP 2: Retrieving conversation history...")
        conversation_context = self.memory.get_recent_context()
        self.query_logger.info(f"STEP 2: Conversation context: {len(conversation_context)} characters")
        
        # Prepare initial context for response generation
        initial_context = {
            "category": category,
            "code_results": raw_code_results,
            "domain_context": domain_context,
            "conversation_context": conversation_context
        }
        
        # STEP 7: Response generation
        self.query_logger.info("STEP 7: Starting response generation...")
        try:
            if self.openai_client:
                self.query_logger.info("STEP 7: Using AI-powered response generation (OpenAI)")
                initial_response = self._generate_ai_response(user_input, initial_context)
                self.query_logger.info(f"STEP 7: AI response generated, length: {len(initial_response)} characters")
            else:
                self.query_logger.info("STEP 7: Using rule-based response generation")
                initial_response = self._generate_rule_based_response(user_input, initial_context)
                self.query_logger.info(f"STEP 7: Rule-based response generated, length: {len(initial_response)} characters")
        except Exception as e:
            self.query_logger.error(f"STEP 7: Error in response generation: {e}")
            self.console.print(f"⚠️  Error generating initial response: {e}", style="yellow")
            initial_response = self._generate_fallback_response(user_input, category)
            self.query_logger.info(f"STEP 7: Fallback response used, length: {len(initial_response)} characters")
        
        # Ensure we have a valid response
        if not initial_response or initial_response.strip() == "":
            initial_response = self._generate_fallback_response(user_input, category)
        
        # STEP 8: Evaluation and improvement (if enabled)
        if self.evaluation_pipeline and raw_code_results:
            self.query_logger.info("STEP 8: Starting response evaluation and improvement...")
            try:
                with Progress(
                    SpinnerColumn(),
                    TextColumn("[progress.description]{task.description}"),
                    console=self.console,
                    transient=True
                ) as progress:
                    task = progress.add_task("🔍 Evaluating and improving response...", total=None)
                    
                    evaluation_result = self.evaluation_pipeline.process_query(
                        user_input, raw_code_results, initial_response, category,
                        improve_if_needed=True
                    )
                    
                    progress.update(task, completed=True)
                
                # Log original response before improvement
                self.query_logger.info(f"STEP 8: Original response preview: '{initial_response[:100].replace(chr(10), ' ').strip()}{'...' if len(initial_response) > 100 else ''}'")
                
                # Use improved response if available and better
                final_response = evaluation_result.get('improved_response') or initial_response
                if evaluation_result.get('improved_response'):
                    self.query_logger.info("STEP 8: Response improved using AI evaluation")
                    self.query_logger.info(f"STEP 8: Improved response length: {len(final_response)} characters")
                    self.query_logger.info(f"STEP 8: Improved response preview: '{final_response[:100].replace(chr(10), ' ').strip()}{'...' if len(final_response) > 100 else ''}'")
                    self.console.print("✨ Response improved using AI evaluation", style="dim green")
                else:
                    self.query_logger.info("STEP 8: Original response kept (no improvement needed)")
                
                # Log detailed evaluation metrics
                eval_score = evaluation_result.get('evaluation', {})
                if hasattr(eval_score, 'overall_score'):
                    self.query_logger.info(f"STEP 8: Response quality score: {eval_score.overall_score:.3f}")
                    self.query_logger.info(f"STEP 8: Completeness score: {eval_score.completeness_score:.3f}")
                    self.query_logger.info(f"STEP 8: Accuracy score: {eval_score.accuracy_score:.3f}")
                    self.query_logger.info(f"STEP 8: PX4 specificity score: {eval_score.px4_specific_score:.3f}")
                    self.query_logger.info(f"STEP 8: Actionability score: {eval_score.actionability_score:.3f}")
                    self.query_logger.info(f"STEP 8: Safety consideration score: {eval_score.safety_consideration_score:.3f}")
                    self.query_logger.info(f"STEP 8: Query addressed: {eval_score.query_addressed}")
                    if eval_score.feedback:
                        self.query_logger.info(f"STEP 8: Evaluation feedback: {eval_score.feedback}")
                
                # Log recommendation
                recommendation = evaluation_result.get('recommendation', '')
                if recommendation:
                    self.query_logger.info(f"STEP 8: Recommendation: {recommendation}")
                
                # Use re-ranked chunks for final context
                final_context = {
                    **initial_context,
                    "code_results": evaluation_result['reranked_chunks'],
                    "evaluation": evaluation_result['evaluation'],
                    "recommendation": evaluation_result['recommendation']
                }
                
            except Exception as e:
                self.query_logger.error(f"STEP 8: Evaluation pipeline error: {e}")
                self.console.print(f"⚠️  Evaluation pipeline error: {e}", style="yellow")
                final_response = initial_response
                final_context = initial_context
                
        else:
            self.query_logger.info("STEP 8: Evaluation pipeline skipped (disabled or no code results)")
            final_response = initial_response
            final_context = initial_context
        
        # Final safety check
        if not final_response or final_response.strip() == "":
            self.query_logger.warning("STEP 9: Final response was empty, using fallback")
            final_response = self._generate_fallback_response(user_input, category)
        
        # STEP 9: Final response preparation and summary
        processing_time = time.time() - start_time
        self.query_logger.info(f"STEP 9: Query processing completed in {processing_time:.2f} seconds")
        self.query_logger.info(f"STEP 9: Final response length: {len(final_response)} characters")
        self.query_logger.info(f"STEP 9: Total code references used: {len(final_context.get('code_results', []))}")
        
        # Log response summary
        response_summary = final_response[:100].replace('\n', ' ').strip()
        if len(final_response) > 100:
            response_summary += "..."
        self.query_logger.info(f"STEP 9: Response summary: '{response_summary}'")
        
        return final_response, final_context
    
    def _generate_ai_response(self, user_input: str, context: Dict) -> str:
        """Generate AI-powered response using OpenAI (v1.0.0+ format)."""
        try:
            # Build comprehensive prompt
            system_prompt = self._build_system_prompt()
            user_prompt = self._build_user_prompt(user_input, context)
            
            # Use new OpenAI v1.0.0+ API format with configurable model
            model_name = getattr(self, 'openai_model', 'gpt-4')
            response = self.openai_client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=1000,
                temperature=0.7
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            self.console.print(f"⚠️  AI response failed: {e}", style="yellow")
            return self._generate_rule_based_response(user_input, context)
    
    def _build_system_prompt(self) -> str:
        """Build system prompt for the AI."""
        return """You are a PX4 Autopilot Expert Assistant. You have deep knowledge of:

1. PX4 Flight Stack Architecture and Modules
2. Flight Controllers (Pixhawk series, CUAV, Holybro, etc.)
3. Flight Modes (Position, Altitude, Stabilized, Acro, Mission, etc.)
4. Sensor Integration and Calibration
5. MAVLink Protocol and Communication
6. Safety Features and Failsafes
7. PX4 Development (modules, uORB, SITL, etc.)
8. Vehicle Configuration and Tuning
9. Troubleshooting Common Issues

Your responses should be:
- Technically accurate and specific to PX4
- Include relevant code references when available
- Provide step-by-step guidance for configuration/setup
- Reference official PX4 documentation concepts
- Be practical and actionable
- Include safety considerations when relevant

Always consider the user's experience level and provide appropriate detail."""

    def _build_user_prompt(self, user_input: str, context: Dict) -> str:
        """Build user prompt with enhanced context including full file content."""
        prompt_parts = [f"User Question: {user_input}\n"]
        
        # Add domain context
        if context["domain_context"]:
            prompt_parts.append(f"PX4 Domain Context: {context['domain_context']}\n")
        
        # Add enhanced code context (use top results)
        if context["code_results"]:
            prompt_parts.append("Relevant Code Context:")
            for i, result in enumerate(context["code_results"][:3], 1):  # Top 3 results
                metadata = result.get("metadata", {})
                file_path = metadata.get('file_path', result.get('file_path', 'unknown'))
                
                # Check if we have full file content from MCP filesystem
                if result.get('has_full_content') and result.get('full_file_content'):
                    prompt_parts.append(f"{i}. File: {file_path} (FULL FILE CONTENT)")
                    prompt_parts.append(f"   Lines: {metadata.get('start_line', 0)}-{metadata.get('end_line', 0)}")
                    prompt_parts.append(f"   Original Chunk: {result['content'][:200]}...")
                    prompt_parts.append(f"   Full File Content:")
                    # Include full file content but limit to reasonable size
                    full_content = result['full_file_content']
                    if len(full_content) > 2000:
                        full_content = full_content[:2000] + "\n... (truncated for brevity)"
                    prompt_parts.append(f"   {full_content}\n")
                else:
                    # Fallback to original chunk-based approach
                    preview = result["content"][:300] + "..." if len(result["content"]) > 300 else result["content"]
                    prompt_parts.append(f"{i}. File: {file_path}")
                    prompt_parts.append(f"   Lines: {metadata.get('start_line', 0)}-{metadata.get('end_line', 0)}")
                    prompt_parts.append(f"   Content: {preview}\n")
        
        # Add conversation context
        if context["conversation_context"]:
            prompt_parts.append(f"Recent Conversation: {context['conversation_context']}\n")
        
        prompt_parts.append(f"Question Category: {context['category']}")
        
        return "\n".join(prompt_parts)
    
    def _generate_rule_based_response(self, user_input: str, context: Dict) -> str:
        """Generate rule-based response when AI is not available."""
        category = context["category"]
        user_lower = user_input.lower()
        
        # Start building response
        response_parts = []
        
        # Category-specific responses
        if category == "configuration":
            response_parts.append("🔧 **PX4 Configuration Help**\n")
            if "calibrat" in user_lower:
                response_parts.append("For sensor calibration in PX4:")
                response_parts.append("1. Connect to QGroundControl")
                response_parts.append("2. Go to Vehicle Setup > Sensors")
                response_parts.append("3. Follow the calibration wizard for each sensor")
                response_parts.append("4. Mandatory: Compass, Accelerometer, Gyroscope")
        
        elif category == "flight_operations":
            response_parts.append("🚁 **PX4 Flight Operations**\n")
            response_parts.append("Key PX4 flight modes:")
            for mode in self.knowledge_base.px4_concepts["flight_modes"]["multicopter"][:5]:
                response_parts.append(f"• {mode}")
        
        elif category == "hardware":
            response_parts.append("🔌 **PX4 Hardware Information**\n")
            response_parts.append("Supported flight controllers:")
            for fc in self.knowledge_base.px4_concepts["flight_controllers"][:5]:
                response_parts.append(f"• {fc}")
        
        elif category == "development":
            response_parts.append("💻 **PX4 Development**\n")
            response_parts.append("Core PX4 modules:")
            for module in self.knowledge_base.px4_architecture["core_modules"][:8]:
                response_parts.append(f"• {module}")
        
        elif category == "troubleshooting":
            response_parts.append("🔍 **PX4 Troubleshooting**\n")
            response_parts.append("Common issues and solutions:")
            response_parts.append("• Check QGroundControl console for error messages")
            response_parts.append("• Verify all sensors are properly calibrated")
            response_parts.append("• Ensure firmware version compatibility")
        
        else:
            response_parts.append("**PX4 Autopilot System**\n")
            response_parts.append("PX4 is a professional-grade autopilot system with the following capabilities:")
            response_parts.append("• **Flight Control**: Attitude and position control for multicopters, fixed-wing, and VTOL")
            response_parts.append("• **Navigation**: GPS-based waypoint navigation and mission planning")
            response_parts.append("• **Safety**: Comprehensive failsafe system with geofencing and return-to-launch")
            response_parts.append("• **Development**: Open-source firmware with extensive customization options")
            response_parts.append("• **Hardware**: Support for multiple flight controller platforms")
        
        # Add code context if available
        if context["code_results"]:
            response_parts.append(f"\n📄 **Relevant Code References** ({len(context['code_results'])} found):")
            for i, result in enumerate(context["code_results"][:3], 1):  # Show top 3
                metadata = result["metadata"]
                file_path = metadata.get("file_path", "unknown")
                lines = f"{metadata.get('start_line', 0)}-{metadata.get('end_line', 0)}"
                
                # Show ranking score if available
                score_info = ""
                if hasattr(result, 'ranking_score'):
                    score_info = f" - Score: {result['ranking_score'].final_score:.3f}"
                
                response_parts.append(f"{i}. `{file_path}` (lines {lines}){score_info}")
                
                # Add a brief content preview
                preview = result["content"][:150].replace('\n', ' ').strip()
                if len(result["content"]) > 150:
                    preview += "..."
                response_parts.append(f"   Preview: {preview}")
        
        # Add domain context
        if context["domain_context"]:
            response_parts.append(f"\n💡 **Related PX4 Concepts**: {context['domain_context']}")
        
        return "\n".join(response_parts)
    
    def _generate_fallback_response(self, user_input: str, category: str) -> str:
        """Generate a fallback response with real PX4 expertise."""
        user_lower = user_input.lower()
        
        # Provide real PX4 expertise based on the query
        if "rc loss" in user_lower or "failsafe" in user_lower:
            return """**RC Loss Failsafe in PX4**

RC loss failsafe is triggered when COM_RC_LOSS_T timeout expires (default: 0.5s). The system transitions to RTL mode unless COM_RCL_EXCEPT allows the current flight mode to continue.

**Key Parameters:**
- COM_RC_LOSS_T: RC loss timeout (0.5s default)
- COM_RCL_EXCEPT: Flight modes allowed during RC loss (bit flags)
- RTL_RETURN_ALT: Return altitude for RTL mode

**Implementation:**
The failsafe logic is implemented in Commander::checkForRcLoss(). When RC signal is lost, the system checks if the current flight mode is allowed by COM_RCL_EXCEPT. If not, it transitions to RTL mode.

**Common Settings:**
- COM_RCL_EXCEPT=4: Allow mission mode during RC loss
- COM_RCL_EXCEPT=0: No exceptions, always RTL on RC loss"""
        
        elif "parameter" in user_lower or "com_" in user_lower:
            return """**PX4 Parameter System**

PX4 uses a hierarchical parameter system stored in flash memory. Parameters are organized by prefix:

**Communication Parameters (COM_):**
- COM_RC_LOSS_T: RC loss timeout
- COM_RCL_EXCEPT: RC loss exceptions
- COM_DL_LOSS_T: Data link loss timeout
- COM_ARM_EKF_HGT: EKF height requirement for arming

**Flight Mode Parameters:**
- RTL_RETURN_ALT: Return-to-launch altitude
- RTL_DESCEND_ALT: RTL descent altitude
- RTL_LAND_DELAY: Landing delay in RTL mode

**Safety Parameters:**
- GF_MAX_HOR_DIST: Geofence horizontal distance
- GF_MAX_VER_DIST: Geofence vertical distance
- GF_ACTION: Geofence action (0=Warning, 1=Loiter, 2=Land, 3=RTL)"""
        
        elif "flight mode" in user_lower or "mode" in user_lower:
            modes = self.knowledge_base.px4_concepts["flight_modes"]["multicopter"]
            return f"""**PX4 Flight Modes**

PX4 supports multiple flight modes for different operations:

**Primary Modes:**
{chr(10).join(f"- {mode}" for mode in modes[:6])}

**Mode Transitions:**
- Manual → Stabilized: Basic attitude control
- Stabilized → Position: Position hold with GPS
- Position → Mission: Autonomous mission execution
- Any → RTL: Return-to-launch safety mode

**Mode Selection:**
Flight modes are selected via RC switches or MAVLink commands. The Commander module manages mode transitions and validates mode changes based on vehicle state and safety requirements."""
        
        elif "calibrat" in user_lower or "sensor" in user_lower:
            mandatory = self.knowledge_base.px4_concepts["sensors"]["mandatory"]
            optional = self.knowledge_base.px4_concepts["sensors"]["optional"]
            return f"""**PX4 Sensor Calibration**

PX4 requires proper sensor calibration for safe operation.

**Mandatory Sensors:**
{chr(10).join(f"- {sensor}" for sensor in mandatory)}

**Optional Sensors:**
{chr(10).join(f"- {sensor}" for sensor in optional)}

**Calibration Process:**
1. **Accelerometer**: Level the vehicle and follow QGC wizard
2. **Gyroscope**: Keep vehicle still during calibration
3. **Magnetometer**: Rotate vehicle through all axes
4. **Level Horizon**: Ensure vehicle is perfectly level

**Calibration Checks:**
- Use QGroundControl's sensor setup wizard
- Verify calibration quality indicators
- Check sensor health in QGC console"""
        
        elif "gps" in user_lower or "position" in user_lower:
            return """**PX4 GPS and Positioning**

PX4 uses GPS for position estimation and navigation.

**GPS Integration:**
- EKF2 fuses GPS with IMU data for position estimation
- GPS provides position, velocity, and heading data
- Minimum 6 satellites required for 3D position fix

**Position Estimation:**
- EKF2 maintains position, velocity, and attitude estimates
- GPS loss handled by dead reckoning from IMU
- Position accuracy depends on GPS quality and EKF tuning

**GPS Parameters:**
- EKF2_GPS_P_NOISE: GPS position measurement noise
- EKF2_GPS_V_NOISE: GPS velocity measurement noise
- GPS_1_CONFIG: Primary GPS configuration"""
        
        else:
            # Generic but informative response
            return f"""**PX4 Autopilot System**

I can provide detailed information about PX4 autopilot topics including:

**Core Systems:**
- Flight modes and navigation
- Sensor calibration and fusion
- Safety features and failsafes
- Parameter configuration

**Development:**
- Firmware architecture and modules
- Custom module development
- Simulation and testing
- ROS integration

**Hardware:**
- Supported flight controllers
- Sensor requirements
- Wiring and connections

For specific questions about "{user_input}", please ask about particular PX4 parameters, flight modes, or implementation details."""
    
    def _display_evaluation_details(self, evaluation_result: Dict):
        """Display detailed evaluation information."""
        evaluation = evaluation_result['evaluation']
        
        # Create evaluation table
        eval_table = Table(title="🔍 Response Evaluation Details", show_header=True)
        eval_table.add_column("Metric", style="cyan")
        eval_table.add_column("Score", justify="right", style="white")
        eval_table.add_column("Status", justify="center")
        
        def get_status_emoji(score: float) -> str:
            if score >= 0.8:
                return "🟢"
            elif score >= 0.6:
                return "🟡"
            else:
                return "🔴"
        
        eval_table.add_row("Overall Score", f"{evaluation.overall_score:.3f}", get_status_emoji(evaluation.overall_score))
        eval_table.add_row("Query Addressed", "Yes" if evaluation.query_addressed else "No", "✅" if evaluation.query_addressed else "❌")
        eval_table.add_row("Completeness", f"{evaluation.completeness_score:.3f}", get_status_emoji(evaluation.completeness_score))
        eval_table.add_row("Accuracy", f"{evaluation.accuracy_score:.3f}", get_status_emoji(evaluation.accuracy_score))
        eval_table.add_row("PX4 Specificity", f"{evaluation.px4_specific_score:.3f}", get_status_emoji(evaluation.px4_specific_score))
        eval_table.add_row("Actionability", f"{evaluation.actionability_score:.3f}", get_status_emoji(evaluation.actionability_score))
        eval_table.add_row("Safety Considerations", f"{evaluation.safety_consideration_score:.3f}", get_status_emoji(evaluation.safety_consideration_score))
        
        self.console.print(eval_table)
        
        # Show feedback
        if evaluation.feedback:
            self.console.print(f"\n💬 **Feedback**: {evaluation.feedback}", style="dim")
        
        # Show recommendation
        recommendation = evaluation_result.get('recommendation', '')
        if recommendation:
            self.console.print(f"🎯 **Recommendation**: {recommendation}", style="bold")
    
    def display_response(self, response: str, context: Dict, show_evaluation: bool = False):
        """Display the response with nice formatting."""
        # Handle None response
        if response is None:
            response = "⚠️ No response generated. Please try rephrasing your question."
        
        # Ensure response is a string
        response = str(response)
        
        # Create a panel with the response
        panel_title = "🚁 PX4 Expert Assistant"
        if context.get('evaluation'):
            score = context['evaluation'].overall_score
            panel_title += f" (Quality: {score:.2f})"
        
        panel = Panel(
            Markdown(response),
            title=panel_title,
            title_align="left",
            border_style="blue",
            padding=(1, 2)
        )
        
        self.console.print(panel)
        
        # Show code context summary
        if context.get("code_results"):
            reranked = len([r for r in context["code_results"] if hasattr(r, 'ranking_score')])
            total = len(context["code_results"])
            if reranked > 0:
                self.console.print(f"\n💡 Found {total} code references ({reranked} re-ranked for relevance)", style="dim")
            else:
                self.console.print(f"\n💡 Found {total} relevant code references", style="dim")
        
        # Show evaluation details if requested
        if show_evaluation and context.get('evaluation'):
            self.console.print()  # Add spacing
            self._display_evaluation_details(context)
    
    def interactive_chat(self):
        """Start interactive chat session."""
        self.console.print(Panel.fit(
            "🚁 PX4 Expert Assistant with Advanced Evaluation\n\n"
            "I'm here to help with PX4 autopilot questions!\n"
            "Ask me about flight controllers, configuration, flight modes,\n"
            "development, troubleshooting, and more.\n\n"
            "✨ Features: Smart re-ranking, response evaluation, and AI improvements\n\n"
            "Type 'help' for commands or 'quit' to exit.",
            title="Welcome",
            border_style="green"
        ))
        
        while True:
            try:
                # Get user input
                user_input = Prompt.ask("\n[bold blue]You[/bold blue]", default="").strip()
                
                if not user_input:
                    continue
                
                # Handle special commands
                if user_input.lower() in ['quit', 'exit', 'bye']:
                    self.console.print("👋 Goodbye! Happy flying with PX4!", style="green")
                    break
                
                if user_input.lower() in ['help', '?']:
                    self._show_help()
                    continue
                
                if user_input.lower() == 'stats':
                    self._show_stats()
                    continue
                
                if user_input.lower() == 'clear':
                    self.memory = ConversationMemory()  # Reset memory
                    self.console.clear()
                    self.console.print("🧹 Conversation history cleared", style="green")
                    continue
                
                if user_input.lower() == 'eval':
                    self.console.print("🔍 Evaluation mode enabled for next response", style="cyan")
                    user_input = Prompt.ask("[bold blue]Your question[/bold blue]", default="").strip()
                    if not user_input:
                        continue
                    show_eval = True
                else:
                    show_eval = False
                
                # Generate and display response
                self.console.print("\n[dim]Thinking...[/dim]")
                response, context = self.generate_response(user_input, show_evaluation=show_eval)
                
                # Add to memory
                self.memory.add_exchange(user_input, response, context)
                
                # Display response
                self.display_response(response, context, show_evaluation=show_eval)
                
            except KeyboardInterrupt:
                self.console.print("\n👋 Goodbye! Happy flying with PX4!", style="green")
                break
            except Exception as e:
                self.console.print(f"❌ Error: {e}", style="red")
    
    def _show_help(self):
        """Show help information."""
        help_table = Table(title="PX4 Assistant Commands")
        help_table.add_column("Command", style="cyan")
        help_table.add_column("Description", style="white")
        
        help_table.add_row("help, ?", "Show this help message")
        help_table.add_row("eval", "Enable evaluation mode for next response")
        help_table.add_row("stats", "Show database and performance statistics")
        help_table.add_row("clear", "Clear conversation history")
        help_table.add_row("quit, exit", "Exit the assistant")
        
        self.console.print(help_table)
        
        self.console.print("\n💡 **Example Questions:**")
        examples = [
            "How do I calibrate the compass on Pixhawk?",
            "What's the difference between Position and Altitude mode?",
            "How to configure failsafes in PX4?",
            "Show me the attitude control code",
            "How to set up SITL simulation?",
            "What sensors are required for PX4?"
        ]
        
        for example in examples:
            self.console.print(f"• {example}", style="dim")
    
    def _show_stats(self):
        """Show database and system statistics."""
        if self.embedder:
            try:
                stats = self.embedder.get_comprehensive_stats()
                
                stats_table = Table(title="📊 PX4 Knowledge Base Statistics")
                stats_table.add_column("Metric", style="cyan")
                stats_table.add_column("Value", style="white")
                
                stats_table.add_row("Total Code Chunks", f"{stats.get('total_chunks', 0):,}")
                stats_table.add_row("Files Processed", f"{stats.get('files_processed', 0):,}")
                stats_table.add_row("Database Size", f"{stats.get('db_size_mb', 0):.1f} MB")
                stats_table.add_row("Conversation Exchanges", f"{len(self.memory.conversation_history)}")
                stats_table.add_row("AI Mode", "Enabled" if self.openai_client else "Rule-based")
                stats_table.add_row("Evaluation Pipeline", "Enabled" if self.evaluation_pipeline else "Disabled")
                
                # Add evaluation metrics if available
                if self.evaluation_pipeline:
                    perf_metrics = self.evaluation_pipeline.get_performance_metrics()
                    stats_table.add_row("Queries Evaluated", f"{perf_metrics.get('queries_processed', 0)}")
                    stats_table.add_row("Responses Improved", f"{perf_metrics.get('improvements_made', 0)}")
                    stats_table.add_row("Improvement Rate", f"{perf_metrics.get('improvement_rate', 0):.1%}")
                
                self.console.print(stats_table)
                
                # Language distribution
                if 'language_distribution' in stats:
                    self.console.print("\n📝 **Code Languages:**")
                    for lang, count in sorted(stats['language_distribution'].items(), 
                                            key=lambda x: x[1], reverse=True)[:5]:
                        percentage = (count / stats['total_chunks']) * 100
                        self.console.print(f"• {lang.upper()}: {count:,} chunks ({percentage:.1f}%)")
                
            except Exception as e:
                self.console.print(f"❌ Could not get stats: {e}", style="red")
        else:
            self.console.print("⚠️  Vector database not available", style="yellow")

# CLI Interface
@click.command()
@click.option('--px4-path', default='./PX4_firmware', help='Path to PX4 firmware directory')
@click.option('--db-path', default='./px4_embeddings', help='Path to embeddings database')
@click.option('--question', '-q', help='Ask a single question and exit')
@click.option('--show-eval', is_flag=True, help='Show evaluation details for single questions')
@click.option('--no-eval', is_flag=True, help='Disable evaluation pipeline')
def main(px4_path, db_path, question, show_eval, no_eval):
    """🚁 Enhanced PX4 Expert Assistant - Your intelligent PX4 autopilot companion with advanced evaluation
    
    Configuration:
    - Set OPENAI_API_KEY in .env file for AI-powered responses
    - Set LOG_LEVEL in .env file to control logging (DEBUG, INFO, WARNING, ERROR)
    - Set OPENAI_MODEL in .env file to use different OpenAI models (default: gpt-4)
    """
    
    # Setup logging from environment with file output
    log_level = os.getenv('LOG_LEVEL', 'WARNING').upper()
    
    # Create logs directory if it doesn't exist
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    
    # Configure logging with both file and console output
    logging.basicConfig(
        level=getattr(logging, log_level, logging.WARNING),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/px4_agent.log'),
            logging.StreamHandler()  # Keep console output too
        ]
    )
    
    # Initialize chatbot (API key will be loaded from .env automatically)
    chatbot = EnhancedPX4ChatBot(px4_path, db_path, enable_evaluation=not no_eval)
    
    if question:
        # Single question mode
        console = Console()
        console.print(f"\n[bold blue]Question:[/bold blue] {question}")
        response, context = chatbot.generate_response(question, show_evaluation=show_eval)
        chatbot.display_response(response, context, show_evaluation=show_eval)
    else:
        # Interactive mode
        chatbot.interactive_chat()

if __name__ == '__main__':
    main() 