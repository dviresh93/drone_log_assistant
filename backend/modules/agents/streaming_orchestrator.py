"""
Streaming Agent Orchestrator - Autonomous agent coordination with real-time updates.
This replaces the manual API-driven approach with true autonomous orchestration.
"""

import logging
import uuid
import json
import threading
import time
from typing import Dict, Any, Optional, List, Generator
from datetime import datetime
from queue import Queue, Empty
from dataclasses import dataclass, asdict
from enum import Enum

from .agent_orchestrator import AgentOrchestrator
from .summary_agent import SummaryAgent
from .chat_agent import ChatAgent
from .base_agent import AgentStatus

class OrchestrationStatus(Enum):
    """Status of the orchestration process"""
    INITIALIZING = "initializing"
    PROCESSING_COMPLETE = "processing_complete"
    AGENTS_STARTING = "agents_starting"
    SUMMARY_GENERATING = "summary_generating"
    SUMMARY_COMPLETE = "summary_complete"
    CHAT_READY = "chat_ready"
    COMPLETED = "completed"
    ERROR = "error"

@dataclass
class OrchestrationUpdate:
    """Data structure for orchestration updates"""
    timestamp: str
    status: OrchestrationStatus
    message: str
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            "timestamp": self.timestamp,
            "status": self.status.value,
            "message": self.message,
            "data": self.data,
            "error": self.error
        }

class StreamingOrchestrator:
    """
    Autonomous agent orchestrator with real-time streaming capabilities.
    Automatically triggers agents when processing completes and provides
    real-time updates to the frontend.
    """
    
    def __init__(self, base_log_parser_module=None):
        """
        Initialize the streaming orchestrator.
        
        Args:
            base_log_parser_module: Base log parser module for context
        """
        self.logger = logging.getLogger(__name__)
        self.base_log_parser_module = base_log_parser_module
        
        # Orchestration state
        self._orchestrations: Dict[str, Dict[str, Any]] = {}
        self._update_queues: Dict[str, Queue] = {}
        self._orchestration_threads: Dict[str, threading.Thread] = {}
        
        # Thread safety
        self._lock = threading.Lock()
        
        self.logger.info("StreamingOrchestrator initialized")
    
    def start_orchestration(self, flight_id: str, processed_results: Dict[str, Any], 
                          base_log_parser_module: Any) -> str:
        """
        Start autonomous orchestration for a flight.
        
        Args:
            flight_id: Unique identifier for the flight
            processed_results: Results from log processing
            base_log_parser_module: Base log parser module
            
        Returns:
            str: Orchestration ID for tracking
        """
        orchestration_id = f"orch_{flight_id}_{int(time.time() * 1000)}"
        
        with self._lock:
            # Initialize orchestration state
            self._orchestrations[orchestration_id] = {
                "flight_id": flight_id,
                "processed_results": processed_results,
                "base_log_parser_module": base_log_parser_module,
                "status": OrchestrationStatus.INITIALIZING,
                "created_at": datetime.now().isoformat(),
                "orchestrator": None,
                "summary_result": None,
                "error": None
            }
            
            # Create update queue for this orchestration
            self._update_queues[orchestration_id] = Queue()
            
            # Start orchestration thread
            thread = threading.Thread(
                target=self._run_orchestration,
                args=(orchestration_id,),
                daemon=True
            )
            self._orchestration_threads[orchestration_id] = thread
            thread.start()
        
        self.logger.info(f"Started orchestration {orchestration_id} for flight {flight_id}")
        return orchestration_id
    
    def _run_orchestration(self, orchestration_id: str):
        """
        Run the orchestration process in a separate thread.
        
        Args:
            orchestration_id: Unique identifier for this orchestration
        """
        try:
            self.logger.info(f"Running orchestration {orchestration_id}")
            
            # Get orchestration data
            orch_data = self._orchestrations[orchestration_id]
            flight_id = orch_data["flight_id"]
            processed_results = orch_data["processed_results"]
            base_log_parser_module = orch_data["base_log_parser_module"]
            
            # Send initial update
            self._send_update(orchestration_id, OrchestrationUpdate(
                timestamp=datetime.now().isoformat(),
                status=OrchestrationStatus.PROCESSING_COMPLETE,
                message=f"Log processing completed for flight {flight_id}. Starting agent orchestration...",
                data={"flight_id": flight_id, "results_count": len(processed_results) if isinstance(processed_results, list) else 1}
            ))
            
            # Initialize the agent orchestrator
            self._send_update(orchestration_id, OrchestrationUpdate(
                timestamp=datetime.now().isoformat(),
                status=OrchestrationStatus.AGENTS_STARTING,
                message="Initializing AI agents...",
                data={"stage": "initialization"}
            ))
            
            orchestrator = AgentOrchestrator(base_log_parser_module)
            self._orchestrations[orchestration_id]["orchestrator"] = orchestrator
            
            #@TODO: this can be simplifed, does not need to be so complex
            # Inject processed results into orchestrator
            orchestrator.inject_processed_results(processed_results)
            
            # Initialize agents
            if not orchestrator.initialize_agents(flight_id):
                raise Exception("Failed to initialize agents")
            
            # Start the processing pipeline
            self._send_update(orchestration_id, OrchestrationUpdate(
                timestamp=datetime.now().isoformat(),
                status=OrchestrationStatus.SUMMARY_GENERATING,
                message="Starting AI summary generation...",
                data={"stage": "summary_generation"}
            ))
            
            # Start agents with processed results
            start_result = orchestrator.start_processing(
                flight_id=flight_id,
                report_type="concise" # don
            )
            
            if start_result.get("status") != "success":
                raise Exception(f"Failed to start agents: {start_result.get('message')}")
            
            # Monitor summary generation
            self._monitor_summary_generation(orchestration_id, orchestrator)
            
            # Wait for summary completion
            summary_completed = orchestrator.wait_for_summary(timeout=180)  # 3 minutes
            
            if summary_completed:
                summary_result = orchestrator.get_summary_result()
                self._orchestrations[orchestration_id]["summary_result"] = summary_result
                
                self._send_update(orchestration_id, OrchestrationUpdate(
                    timestamp=datetime.now().isoformat(),
                    status=OrchestrationStatus.SUMMARY_COMPLETE,
                    message="AI summary generation completed successfully!",
                    data={"summary_available": True, "summary_result": summary_result}
                ))
                
                # Chat agent is now ready
                self._send_update(orchestration_id, OrchestrationUpdate(
                    timestamp=datetime.now().isoformat(),
                    status=OrchestrationStatus.CHAT_READY,
                    message="Chat agent is ready for questions!",
                    data={"chat_ready": True, "context_available": True}
                ))
            else:
                self.logger.warning(f"Summary generation timed out for orchestration {orchestration_id}")
                self._send_update(orchestration_id, OrchestrationUpdate(
                    timestamp=datetime.now().isoformat(),
                    status=OrchestrationStatus.CHAT_READY,
                    message="Chat agent is ready (summary generation timed out)",
                    data={"chat_ready": True, "context_available": False}
                ))
            
            # Mark orchestration as completed
            self._orchestrations[orchestration_id]["status"] = OrchestrationStatus.COMPLETED
            self._send_update(orchestration_id, OrchestrationUpdate(
                timestamp=datetime.now().isoformat(),
                status=OrchestrationStatus.COMPLETED,
                message="Orchestration completed successfully! All agents are ready.",
                data={"orchestration_complete": True}
            ))
            
        except Exception as e:
            self.logger.error(f"Error in orchestration {orchestration_id}: {str(e)}", exc_info=True)
            
            # Update error state
            self._orchestrations[orchestration_id]["status"] = OrchestrationStatus.ERROR
            self._orchestrations[orchestration_id]["error"] = str(e)
            
            self._send_update(orchestration_id, OrchestrationUpdate(
                timestamp=datetime.now().isoformat(),
                status=OrchestrationStatus.ERROR,
                message=f"Orchestration failed: {str(e)}",
                error=str(e)
            ))
    
    def _monitor_summary_generation(self, orchestration_id: str, orchestrator: AgentOrchestrator):
        """
        Monitor summary generation progress and send updates.
        
        Args:
            orchestration_id: Unique identifier for this orchestration
            orchestrator: The agent orchestrator instance
        """
        try:
            # Send periodic updates during summary generation
            start_time = time.time()
            
            while not orchestrator.is_summary_ready():
                elapsed = time.time() - start_time
                
                if elapsed > 180:  # 3 minutes timeout
                    break
                
                # Send progress update every 10 seconds
                if int(elapsed) % 10 == 0:
                    self._send_update(orchestration_id, OrchestrationUpdate(
                        timestamp=datetime.now().isoformat(),
                        status=OrchestrationStatus.SUMMARY_GENERATING,
                        message=f"Generating AI summary... ({int(elapsed)}s elapsed)",
                        data={"elapsed_seconds": int(elapsed), "stage": "summary_generation"}
                    ))
                
                time.sleep(1)
                
        except Exception as e:
            self.logger.error(f"Error monitoring summary generation: {str(e)}", exc_info=True)
    
    def _send_update(self, orchestration_id: str, update: OrchestrationUpdate):
        """
        Send an update to the orchestration's update queue.
        
        Args:
            orchestration_id: Unique identifier for this orchestration
            update: The update to send
        """
        try:
            if orchestration_id in self._update_queues:
                self._update_queues[orchestration_id].put(update)
                self.logger.info(f"Sent update for {orchestration_id}: {update.status.value} - {update.message}")
        except Exception as e:
            self.logger.error(f"Error sending update: {str(e)}", exc_info=True)
    
    def get_orchestration_stream(self, orchestration_id: str) -> Generator[Dict[str, Any], None, None]:
        """
        Get a stream of updates for an orchestration.
        
        Args:
            orchestration_id: Unique identifier for this orchestration
            
        Yields:
            Dict containing update information
        """
        if orchestration_id not in self._update_queues:
            yield {
                "error": True,
                "message": f"Orchestration {orchestration_id} not found"
            }
            return
        
        update_queue = self._update_queues[orchestration_id]
        last_update_time = time.time()
        
        try:
            while True:
                try:
                    # Get update with timeout
                    update = update_queue.get(timeout=1.0)
                    yield update.to_dict()
                    last_update_time = time.time()
                    
                    # If orchestration is complete or error, stop streaming
                    if update.status in [OrchestrationStatus.COMPLETED, OrchestrationStatus.ERROR]:
                        break
                        
                except Empty:
                    # Send keepalive every 30 seconds
                    if time.time() - last_update_time > 30:
                        yield {
                            "timestamp": datetime.now().isoformat(),
                            "status": "keepalive",
                            "message": "Connection alive"
                        }
                        last_update_time = time.time()
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error in orchestration stream: {str(e)}", exc_info=True)
            yield {
                "error": True,
                "message": f"Stream error: {str(e)}"
            }
        finally:
            # Clean up
            self._cleanup_orchestration(orchestration_id)
    
    def _cleanup_orchestration(self, orchestration_id: str):
        """
        Clean up orchestration resources.
        
        Args:
            orchestration_id: Unique identifier for this orchestration
        """
        try:
            with self._lock:
                # Clean up update queue
                if orchestration_id in self._update_queues:
                    del self._update_queues[orchestration_id]
                
                # Clean up thread reference
                if orchestration_id in self._orchestration_threads:
                    del self._orchestration_threads[orchestration_id]
                
                # Keep orchestration data for later retrieval
                # Don't delete from self._orchestrations
            
            self.logger.info(f"Cleaned up orchestration {orchestration_id}")
            
        except Exception as e:
            self.logger.error(f"Error cleaning up orchestration: {str(e)}", exc_info=True)
    
    def get_orchestration_status(self, orchestration_id: str) -> Optional[Dict[str, Any]]:
        """
        Get the current status of an orchestration.
        
        Args:
            orchestration_id: Unique identifier for this orchestration
            
        Returns:
            Dict containing orchestration status or None if not found
        """
        return self._orchestrations.get(orchestration_id)
    
    def process_chat_message(self, orchestration_id: str, message: str) -> Dict[str, Any]:
        """
        Process a chat message through the orchestrated chat agent.
        
        Args:
            orchestration_id: Unique identifier for this orchestration
            message: User message to process
            
        Returns:
            Dict containing chat response
        """
        try:
            orch_data = self._orchestrations.get(orchestration_id)
            if not orch_data:
                self.logger.warning(f"[ORCHESTRATION_CHAT] Orchestration {orchestration_id} not found")
                return {
                    "status": "error",
                    "message": "Orchestration not found",
                    "response": "I couldn't find your session. Please try uploading your file again.",
                    "context_available": False,
                    "has_summary_context": False
                }
            
            orchestrator = orch_data.get("orchestrator")
            summary_result = orch_data.get("summary_result")
            
            if not orchestrator:
                self.logger.warning(f"[ORCHESTRATION_CHAT] Orchestrator not initialized for {orchestration_id}")
                return {
                    "status": "error",
                    "message": "Orchestrator not initialized",
                    "response": "The AI system is not ready yet. Please wait a moment and try again.",
                    "context_available": False,
                    "has_summary_context": False
                }
            
            # Log context availability
            has_summary = summary_result is not None
            self.logger.info(f"[ORCHESTRATION_CHAT] Processing message for {orchestration_id}, summary available: {has_summary}")
            
            # Process message through orchestrator
            response = orchestrator.process_chat_message(message, orch_data["flight_id"])
            
            # Enhance response with context information
            response["context_available"] = True
            response["has_summary_context"] = has_summary
            response["orchestration_id"] = orchestration_id
            response["flight_id"] = orch_data["flight_id"]
            
            if has_summary:
                response["summary_available"] = True
                # Don't include full summary in response to avoid bloat, but indicate it's available
                response["summary_type"] = summary_result.get("data", {}).get("report_type", "unknown") if isinstance(summary_result, dict) else "unknown"
            
            self.logger.info(f"[ORCHESTRATION_CHAT] Response generated with summary context: {has_summary}")
            return response
            
        except Exception as e:
            self.logger.error(f"[ORCHESTRATION_CHAT] Error processing chat message: {str(e)}", exc_info=True)
            return {
                "status": "error",
                "message": str(e),
                "response": "I encountered an error processing your message. Please try again.",
                "context_available": False,
                "has_summary_context": False,
                "error_details": str(e)
            }
    
    def process_chat_message_stream(self, orchestration_id: str, message: str):
        """
        Process a chat message through the orchestrated chat agent with streaming response.
        
        Args:
            orchestration_id: Unique identifier for this orchestration
            message: User message to process
            
        Yields:
            Dict containing streaming response chunks
        """
        try:
            orch_data = self._orchestrations.get(orchestration_id)
            if not orch_data:
                self.logger.warning(f"[ORCHESTRATION_CHAT_STREAM] Orchestration {orchestration_id} not found")
                yield {
                    "error": True,
                    "message": "Orchestration not found",
                    "chunk": "I couldn't find your session. Please try uploading your file again."
                }
                return
            
            orchestrator = orch_data.get("orchestrator")
            summary_result = orch_data.get("summary_result")
            
            if not orchestrator:
                self.logger.warning(f"[ORCHESTRATION_CHAT_STREAM] Orchestrator not initialized for {orchestration_id}")
                yield {
                    "error": True,
                    "message": "Orchestrator not initialized",
                    "chunk": "The AI system is not ready yet. Please wait a moment and try again."
                }
                return
            
            # Log context availability
            has_summary = summary_result is not None
            self.logger.info(f"[ORCHESTRATION_CHAT_STREAM] Processing streaming message for {orchestration_id}, summary available: {has_summary}")
            
            # Stream the response through orchestrator
            for chunk_data in orchestrator.process_chat_message_stream(message, orch_data["flight_id"]):
                # Enhance chunk with context information
                chunk_data["context_available"] = True
                chunk_data["has_summary_context"] = has_summary
                chunk_data["orchestration_id"] = orchestration_id
                chunk_data["flight_id"] = orch_data["flight_id"]
                
                if has_summary:
                    chunk_data["summary_available"] = True
                    chunk_data["summary_type"] = summary_result.get("data", {}).get("report_type", "unknown") if isinstance(summary_result, dict) else "unknown"
                
                yield chunk_data
            
            self.logger.info(f"[ORCHESTRATION_CHAT_STREAM] Streaming response completed for {orchestration_id}")
            
        except Exception as e:
            self.logger.error(f"[ORCHESTRATION_CHAT_STREAM] Error processing streaming chat message: {str(e)}", exc_info=True)
            yield {
                "error": True,
                "message": str(e),
                "chunk": "I encountered an error processing your message. Please try again.",
                "context_available": False,
                "has_summary_context": False,
                "error_details": str(e)
            }
    
    def get_orchestration_summary(self, orchestration_id: str) -> Optional[Dict[str, Any]]:
        """
        Get the summary result for an orchestration.
        
        Args:
            orchestration_id: Unique identifier for this orchestration
            
        Returns:
            Summary result or None if not available
        """
        try:
            orch_data = self._orchestrations.get(orchestration_id)
            if not orch_data:
                return None
            
            return orch_data.get("summary_result")
            
        except Exception as e:
            self.logger.error(f"Error getting orchestration summary: {str(e)}", exc_info=True)
            return None
    
    def get_orchestration_by_flight_id(self, flight_id: str) -> Optional[str]:
        """
        Find orchestration ID by flight ID.
        
        Args:
            flight_id: Flight identifier
            
        Returns:
            Orchestration ID or None if not found
        """
        try:
            for orch_id, orch_data in self._orchestrations.items():
                if orch_data.get("flight_id") == flight_id:
                    return orch_id
            return None
            
        except Exception as e:
            self.logger.error(f"Error finding orchestration by flight ID: {str(e)}", exc_info=True)
            return None
    
    def list_active_orchestrations(self) -> List[Dict[str, Any]]:
        """
        List all active orchestrations.
        
        Returns:
            List of orchestration information
        """
        with self._lock:
            return [
                {
                    "orchestration_id": orch_id,
                    "flight_id": data["flight_id"],
                    "status": data["status"].value if isinstance(data["status"], OrchestrationStatus) else str(data["status"]),
                    "created_at": data["created_at"]
                }
                for orch_id, data in self._orchestrations.items()
            ]
    
    def create_chat_only_orchestration(self, flight_id: str) -> str:
        """
        Create a chat-only orchestration for flights without file upload.
        
        Args:
            flight_id: Unique identifier for the flight
            
        Returns:
            str: Orchestration ID for tracking
        """
        orchestration_id = f"chat_orch_{flight_id}_{int(time.time() * 1000)}"
        
        with self._lock:
            # Initialize minimal orchestration state for chat-only
            self._orchestrations[orchestration_id] = {
                "flight_id": flight_id,
                "processed_results": None,
                "base_log_parser_module": None,
                "status": OrchestrationStatus.CHAT_READY,
                "created_at": datetime.now().isoformat(),
                "orchestrator": None,
                "summary_result": None,
                "error": None,
                "chat_only": True
            }
            
            # Create update queue for this orchestration
            self._update_queues[orchestration_id] = Queue()
            
            # Initialize a basic orchestrator for chat-only mode
            try:
                orchestrator = AgentOrchestrator(None)  # No base log parser module
                orchestrator.initialize_agents(flight_id)
                self._orchestrations[orchestration_id]["orchestrator"] = orchestrator
                
                self.logger.info(f"Created chat-only orchestration {orchestration_id} for flight {flight_id}")
                
            except Exception as e:
                self.logger.error(f"Failed to initialize chat-only orchestration: {str(e)}", exc_info=True)
                self._orchestrations[orchestration_id]["status"] = OrchestrationStatus.ERROR
                self._orchestrations[orchestration_id]["error"] = str(e)
        
        return orchestration_id 