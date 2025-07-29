"""
Streamlined LangGraph Orchestrator - Replaces complex StreamingOrchestrator
Simple stateful workflow for managing Summary, Chat, and RAG agents
"""

import asyncio
import logging
import time
from typing import Dict, Any, Optional, List, TypedDict, Literal, Union
from datetime import datetime
import threading
from concurrent.futures import ThreadPoolExecutor

from langgraph.graph import StateGraph, END
from langgraph.graph.message import AnyMessage

# Import existing agents
from ..agents.summary_agent import SummaryAgent
from ..agents.chat_agent import ChatAgent

# Import RAG components
from ..embeddings.embedding_service import EmbeddingService
from ..embeddings.vector_store import VectorStore

logger = logging.getLogger(__name__)

class WorkflowState(TypedDict):
    """Enhanced state for orchestrator-driven workflow with comprehensive tracking"""
    # Core identifiers - simplified to use only flight_id
    flight_id: str
    created_at: str
    last_updated: str
    
    # Processing state
    processing_status: str  # "idle", "processing", "completed", "error"
    processing_started_at: Optional[str]
    processing_completed_at: Optional[str] 
    processing_duration: Optional[float]
    processed_results: Optional[Dict[str, Any]]
    processing_error: Optional[str]
    base_log_parser_module: Optional[Any]
    
    # Summary state
    summary_status: str  # "idle", "generating", "completed", "error"
    summary_started_at: Optional[str]
    summary_completed_at: Optional[str]
    summary_duration: Optional[float]
    summary_result: Optional[Dict[str, Any]]
    summary_error: Optional[str]
    
    # Chat state
    chat_ready: bool
    chat_context_available: bool
    chat_completed: Optional[bool]  # Critical: Track if chat processing is completed to prevent recursion
    user_query: Optional[str]
    chat_context: List[Dict[str, Any]]
    code_context: List[Dict[str, Any]]  # For RAG functionality
    response: Optional[str]
    
    # Workflow control
    query_type: Optional[str]  # "processing", "summary", "chat", "code_search"
    error: Optional[str]  # Overall error state

def summary_node(state: WorkflowState) -> WorkflowState:
    """
    Node for running summary generation using existing SummaryAgent
    """
    try:
        logger.info(f"Running summary node for flight {state['flight_id']}")
        
        # Create and run summary agent
        summary_agent = SummaryAgent(
            agent_id=f"summary_{state['flight_id']}",
            base_log_parser_module=state['base_log_parser_module']
        )
        
        # Inject processed results if available
        if state.get('processed_results'):
            summary_agent.processed_results = state['processed_results']
        
        # Run summary generation
        summary_result = summary_agent.run(
            log_file_path=None,  # Using processed_results instead
            report_type="concise"
        )
        
        state['summary_result'] = summary_result
        logger.info("Summary generation completed successfully")
        
    except Exception as e:
        logger.error(f"Error in summary node: {str(e)}", exc_info=True)
        state['error'] = f"Summary generation failed: {str(e)}"
    
    return state

def chat_node(state: WorkflowState) -> WorkflowState:
    """
    Node for handling chat interactions using existing ChatAgent
    """
    try:
        logger.info(f"[CHAT_NODE_DEBUG] Running chat node for query: {state.get('user_query', 'No query')}")
        logger.info(f"[CHAT_NODE_DEBUG] Entry state: chat_completed={state.get('chat_completed')}, response_exists={bool(state.get('response'))}")
        
        # Check if chat is already completed to prevent recursion
        if state.get('chat_completed', False):
            logger.info("Chat already completed, returning existing response")
            return state
        
        if not state.get('user_query'):
            state['response'] = "No query provided"
            state['chat_completed'] = True
            return state
        
        # Create chat agent with summary context
        chat_agent = ChatAgent(
            agent_id=f"chat_{state['flight_id']}",
            summary_agent=None  # We'll pass summary result directly
        )
        
        # Inject context data with debugging
        logger.info(f"[CHAT_DEBUG] State context check:")
        logger.info(f"[CHAT_DEBUG] - has base_log_parser_module: {bool(state.get('base_log_parser_module'))}")
        logger.info(f"[CHAT_DEBUG] - has processed_results: {bool(state.get('processed_results'))}")
        logger.info(f"[CHAT_DEBUG] - processing_status: {state.get('processing_status')}")
        
        if state.get('base_log_parser_module'):
            chat_agent.base_log_parser_module = state['base_log_parser_module']
            logger.info(f"[CHAT_DEBUG] Injected base_log_parser_module into ChatAgent")
        else:
            logger.warning(f"[CHAT_DEBUG] No base_log_parser_module in state to inject")
        
        if state.get('processed_results'):
            chat_agent.processed_results = state['processed_results']
            logger.info(f"[CHAT_DEBUG] Injected processed_results into ChatAgent")
        else:
            logger.warning(f"[CHAT_DEBUG] No processed_results in state to inject")
        
        # Inject pre-generated summary context to avoid duplicate LLM calls
        if state.get('summary_result'):
            chat_agent.summary_context = state['summary_result']
            logger.info(f"[CHAT_DEBUG] Injected pre-generated summary context into ChatAgent")
        
        # Build context for chat (including code context from RAG)
        context = {
            'summary_result': state.get('summary_result'),
            'flight_id': state['flight_id'],
            'processed_results': state.get('processed_results'),
            'code_context': state.get('code_context', [])  # Add RAG code context
        }
        
        # Process the chat message
        logger.info(f"[CHAT_DEBUG] Calling chat_agent.process_message with query: {state['user_query'][:100]}...")
        response = chat_agent.process_message(
            user_message=state['user_query'],
            flight_id=state['flight_id']
        )
        
        # Debug the response from ChatAgent
        logger.info(f"[CHAT_DEBUG] ChatAgent response type: {type(response)}")
        logger.info(f"[CHAT_DEBUG] ChatAgent response keys: {list(response.keys()) if isinstance(response, dict) else 'N/A'}")
        if isinstance(response, dict):
            logger.info(f"[CHAT_DEBUG] Response status: {response.get('status')}")
            logger.info(f"[CHAT_DEBUG] Response text length: {len(response.get('response', '')) if response.get('response') else 0}")
            logger.info(f"[CHAT_DEBUG] Response preview: {response.get('response', '')[:100]}...")
        
        # Extract the response text from the chat agent result
        if isinstance(response, dict) and 'response' in response:
            state['response'] = response['response']
            state['chat_completed'] = True  # Mark chat as completed to prevent recursion
            logger.info(f"[CHAT_DEBUG] Successfully extracted response, length: {len(response['response'])}")
            logger.info(f"[CHAT_DEBUG] Set chat_completed = True in state")
            logger.info(f"Chat processing completed successfully: {response.get('status', 'unknown')}")
        else:
            state['response'] = str(response)
            state['chat_completed'] = True  # Mark chat as completed to prevent recursion
            logger.warning(f"[CHAT_DEBUG] Unexpected response format from chat agent: {type(response)}")
            logger.warning(f"[CHAT_DEBUG] Raw response: {str(response)[:200]}...")
            logger.info(f"[CHAT_DEBUG] Set chat_completed = True in state")
        
        logger.info(f"[CHAT_DEBUG] Returning state with chat_completed = {state.get('chat_completed')}")
        logger.info("Chat processing completed successfully")
        
    except Exception as e:
        logger.error(f"Error in chat node: {str(e)}", exc_info=True)
        state['error'] = f"Chat processing failed: {str(e)}"
        state['response'] = "I apologize, but I encountered an error processing your request."
    
    return state

def code_search_node(state: WorkflowState) -> WorkflowState:
    """
    Node for searching PX4 code using RAG functionality
    """
    try:
        logger.info(f"Running code search node for query: {state.get('user_query', 'No query')}")
        
        if not state.get('user_query'):
            state['code_context'] = []
            return state
        
        # Initialize RAG components (with fallback for testing)
        try:
            embedding_service = EmbeddingService()
            vector_store = VectorStore()
            
            # Search for relevant code
            results = vector_store.search_by_text(
                collection_name='px4_source_code',
                query_text=state['user_query'],
                embedding_service=embedding_service,
                limit=5
            )
            
            # Format results for context
            code_context = []
            for result in results:
                code_context.append({
                    'score': result.get('score', 0.0),
                    'file_path': result.get('metadata', {}).get('file_path', 'unknown'),
                    'function_name': result.get('metadata', {}).get('function_name', 'unknown'),
                    'content': result.get('content', ''),
                    'line_range': result.get('metadata', {}).get('line_range', 'unknown')
                })
            
            state['code_context'] = code_context
            logger.info(f"Found {len(code_context)} relevant code snippets")
            
        except Exception as e:
            logger.warning(f"RAG search failed, continuing without code context: {str(e)}")
            state['code_context'] = []
    
    except Exception as e:
        logger.error(f"Error in code search node: {str(e)}", exc_info=True)
        state['code_context'] = []
    
    return state

def contains_code_keywords(query: str) -> bool:
    """
    Check if a query contains code-related keywords that should trigger RAG search
    """
    if not query:
        return False
    
    query_lower = query.lower()
    
    # PX4-specific keywords
    px4_keywords = [
        'px4', 'autopilot', 'mavlink', 'uorb', 'parameter', 'sensor', 'actuator',
        'flight', 'control', 'controller', 'attitude', 'position', 'navigation',
        'gps', 'imu', 'gyro', 'accel', 'mag', 'baro', 'airspeed', 'ekf',
        'mission', 'waypoint', 'landing', 'takeoff', 'failsafe', 'commander'
    ]
    
    # General code keywords  
    code_keywords = [
        'function', 'class', 'method', 'algorithm', 'implementation', 'code',
        'how does', 'how to', 'what is', 'explain', 'show me', 'find',
        'handle', 'process', 'calculate', 'initialize', 'update', 'configure'
    ]
    
    all_keywords = px4_keywords + code_keywords
    
    return any(keyword in query_lower for keyword in all_keywords)

def route_query(state: WorkflowState) -> Literal["summary_node", "code_search_node", "chat_node", "__end__"]:
    """
    Router function to determine next node based on current state
    """
    logger.info(f"[ROUTE_DEBUG] Current state keys: {list(state.keys())}")
    logger.info(f"[ROUTE_DEBUG] user_query: {state.get('user_query', 'None')}")
    logger.info(f"[ROUTE_DEBUG] chat_completed: {state.get('chat_completed', 'None')}")
    logger.info(f"[ROUTE_DEBUG] response: {len(state.get('response', '') or '') if state.get('response') else 'None'}")
    
    # If there's an error, end the workflow
    if state.get('error'):
        logger.info("[ROUTE_DEBUG] Error detected, ending workflow")
        return "__end__"
    
    # If no summary exists yet, generate one first
    if not state.get('summary_result'):
        logger.info("[ROUTE_DEBUG] No summary available, routing to summary node")
        return "summary_node"
    
    # If there's a user query, check if it needs code search first
    if state.get('user_query'):
        query = state['user_query']
        
        # Check if chat has already been completed for this query
        if state.get('chat_completed'):
            logger.info(f"[ROUTE_DEBUG] Chat completed for query: {query[:50]}..., ending workflow")
            return "__end__"
        
        # Check if this is a code-related query and we haven't searched yet
        if contains_code_keywords(query) and not state.get('code_context'):
            logger.info(f"[ROUTE_DEBUG] Code-related query detected, routing to code search: {query[:50]}...")
            return "code_search_node"
        else:
            logger.info(f"[ROUTE_DEBUG] User query detected, routing to chat node: {query[:50]}...")
            return "chat_node"
    
    # If summary is complete but no query, end workflow
    logger.info("[ROUTE_DEBUG] Summary complete and no user query, ending workflow")
    return "__end__"

class LangGraphOrchestrator:
    """
    Orchestrator-driven workflow manager with comprehensive state tracking and logging.
    Manages processing, summary generation, and chat functionality.
    """
    
    def __init__(self):
        """Initialize the LangGraph orchestrator with enhanced logging"""
        self.logger = logging.getLogger(__name__)
        
        # Build the workflow graph
        self.workflow = self._build_workflow()
        
        # Session management with enhanced state tracking - now using flight_id as key
        self._sessions: Dict[str, Dict[str, Any]] = {}
        
        # Thread pool for async operations
        self._executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="orchestrator")
        
        # Session cleanup configuration
        self._cleanup_interval = 300  # 5 minutes
        self._session_timeout = 3600  # 1 hour
        self._cleanup_task = None
        self._start_cleanup_task()
        
        # Performance tracking
        self.stats = {
            'sessions_created': 0,
            'processing_requests': 0,
            'summary_requests': 0,
            'chat_requests': 0,
            'errors': 0,
            'average_processing_time': 0.0,
            'average_summary_time': 0.0
        }
        
        # OPTIMIZATION: Add persistent summary cache to avoid regenerating summaries
        self._summary_cache = {}  # key: content_hash, value: summary_result
        self._summary_cache_timestamps = {}  # Track cache creation times
        self._summary_cache_ttl = 7200  # 2 hours TTL for summary cache
    
    def shutdown(self):
        """
        Shutdown the orchestrator and clean up resources.
        """
        self.logger.info("Shutting down orchestrator...")
        try:
            # Shutdown the thread pool gracefully
            self._executor.shutdown(wait=True, timeout=30)
            self.logger.info("Thread pool shutdown completed")
            
            # Note: cleanup task is a daemon thread and will exit automatically
            self.logger.info("Session cleanup task will exit automatically (daemon thread)")
            
        except Exception as e:
            self.logger.error(f"Error during shutdown: {e}", exc_info=True)
    
    def _calculate_processing_progress(self, state: Dict[str, Any]) -> int:
        """Calculate processing progress percentage (0-100)"""
        processing_status = state.get('processing_status', 'idle')
        
        if processing_status == 'idle':
            return 0
        elif processing_status == 'processing':
            # Estimate progress based on elapsed time
            started_at = state.get('processing_started_at')
            if started_at:
                try:
                    from datetime import datetime
                    start_time = datetime.fromisoformat(started_at)
                    elapsed = (datetime.now() - start_time).total_seconds()
                    # Assume average processing time of 25 seconds
                    progress = min(95, int((elapsed / 25) * 100))
                    return progress
                except:
                    return 50  # Fallback to 50% if time calculation fails
            return 20
        elif processing_status == 'completed':
            return 100
        elif processing_status == 'error':
            return 0
        else:
            return 0
    
    def _estimate_processing_remaining(self, state: Dict[str, Any]) -> Optional[int]:
        """Estimate remaining processing time in seconds"""
        processing_status = state.get('processing_status', 'idle')
        
        if processing_status != 'processing':
            return None
            
        started_at = state.get('processing_started_at')
        if started_at:
            try:
                from datetime import datetime
                start_time = datetime.fromisoformat(started_at)
                elapsed = (datetime.now() - start_time).total_seconds()
                # Assume average processing time of 25 seconds
                remaining = max(0, 25 - int(elapsed))
                return remaining if remaining > 0 else None
            except:
                return 15  # Fallback estimate
        return 20
    
    def _calculate_summary_progress(self, state: Dict[str, Any]) -> int:
        """Calculate summary generation progress percentage (0-100)"""
        summary_status = state.get('summary_status', 'idle')
        
        if summary_status == 'idle':
            return 0
        elif summary_status == 'generating':
            # Estimate progress based on elapsed time
            started_at = state.get('summary_started_at')
            if started_at:
                try:
                    from datetime import datetime
                    start_time = datetime.fromisoformat(started_at)
                    elapsed = (datetime.now() - start_time).total_seconds()
                    # Assume average summary time of 15 seconds
                    progress = min(95, int((elapsed / 15) * 100))
                    return progress
                except:
                    return 50  # Fallback to 50% if time calculation fails
            return 20
        elif summary_status == 'completed':
            return 100
        elif summary_status == 'error':
            return 0
        else:
            return 0
    
    def _estimate_summary_remaining(self, state: Dict[str, Any]) -> Optional[int]:
        """Estimate remaining summary generation time in seconds"""
        summary_status = state.get('summary_status', 'idle')
        
        if summary_status != 'generating':
            return None
            
        started_at = state.get('summary_started_at')
        if started_at:
            try:
                from datetime import datetime
                start_time = datetime.fromisoformat(started_at)
                elapsed = (datetime.now() - start_time).total_seconds()
                # Assume average summary time of 15 seconds
                remaining = max(0, 15 - int(elapsed))
                return remaining if remaining > 0 else None
            except:
                return 10  # Fallback estimate
        return 15
    
    def _start_cleanup_task(self):
        """Start the background session cleanup task"""
        def cleanup_worker():
            while True:
                try:
                    time.sleep(self._cleanup_interval)
                    self._cleanup_expired_sessions()
                except Exception as e:
                    self.logger.error(f"Error in cleanup task: {e}", exc_info=True)
        
        self._cleanup_task = threading.Thread(target=cleanup_worker, daemon=True, name="session-cleanup")
        self._cleanup_task.start()
        self.logger.info(f"[ORCHESTRATOR] Started session cleanup task (interval: {self._cleanup_interval}s, timeout: {self._session_timeout}s)")
    
    def _cleanup_expired_sessions(self):
        """Clean up expired sessions automatically"""
        current_time = datetime.now()
        expired_sessions = []
        
        for flight_id, session_data in self._sessions.items():
            try:
                created_at_str = session_data.get('created_at')
                if created_at_str:
                    created_at = datetime.fromisoformat(created_at_str)
                    age_seconds = (current_time - created_at).total_seconds()
                    
                    # Check if session has expired
                    if age_seconds > self._session_timeout:
                        expired_sessions.append(flight_id)
                        
            except Exception as e:
                self.logger.error(f"Error checking session {flight_id} age: {e}")
                # If we can't determine age, consider it for cleanup after longer period
                expired_sessions.append(flight_id)
        
        # Clean up expired sessions
        for flight_id in expired_sessions:
            try:
                session_data = self._sessions.get(flight_id, {})
                state = session_data.get('state', {})
                stored_flight_id = state.get('flight_id', 'unknown')
                age_str = f"{(current_time - datetime.fromisoformat(session_data.get('created_at', current_time.isoformat()))).total_seconds():.0f}s"
                
                del self._sessions[flight_id]
                self.logger.info(f"[ORCHESTRATOR] Cleaned up expired session {flight_id} (flight: {stored_flight_id}, age: {age_str})")
                
            except Exception as e:
                self.logger.error(f"Error cleaning up session {flight_id}: {e}")
        
        if expired_sessions:
            self.logger.info(f"[ORCHESTRATOR] Session cleanup completed: {len(expired_sessions)} sessions removed, {len(self._sessions)} active")
        
        self.logger.info("[ORCHESTRATOR] LangGraphOrchestrator initialized with enhanced state management")
    
    def _generate_content_hash(self, processed_results: Dict[str, Any]) -> str:
        """
        Generate a hash from processed results to use as cache key.
        
        Args:
            processed_results: The processed results data
            
        Returns:
            str: Hash string for cache key
        """
        try:
            import hashlib
            import json
            
            # Convert processed results to a stable string representation
            content_str = json.dumps(processed_results, sort_keys=True, default=str)
            return hashlib.md5(content_str.encode()).hexdigest()
        except Exception as e:
            self.logger.warning(f"Error generating content hash: {e}")
            return f"fallback_{int(time.time())}"
    
    def _get_cached_summary(self, content_hash: str) -> Optional[Dict[str, Any]]:
        """
        Get cached summary if available and not expired.
        
        Args:
            content_hash: Hash of the content
            
        Returns:
            Cached summary result or None
        """
        try:
            if content_hash not in self._summary_cache:
                return None
            
            # Check if cache entry has expired
            cache_time = self._summary_cache_timestamps.get(content_hash, 0)
            if time.time() - cache_time > self._summary_cache_ttl:
                # Clean up expired entry
                del self._summary_cache[content_hash]
                del self._summary_cache_timestamps[content_hash]
                return None
            
            self.logger.info(f"[OPTIMIZATION] Found cached summary for content hash: {content_hash[:8]}...")
            return self._summary_cache[content_hash]
            
        except Exception as e:
            self.logger.warning(f"Error retrieving cached summary: {e}")
            return None
    
    def _store_cached_summary(self, content_hash: str, summary_result: Dict[str, Any]):
        """
        Store summary result in cache.
        
        Args:
            content_hash: Hash of the content
            summary_result: Summary result to cache
        """
        try:
            self._summary_cache[content_hash] = summary_result
            self._summary_cache_timestamps[content_hash] = time.time()
            self.logger.info(f"[OPTIMIZATION] Cached summary for content hash: {content_hash[:8]}...")
        except Exception as e:
            self.logger.warning(f"Error storing cached summary: {e}")
    
    def _log_state_transition(self, flight_id: str, field: str, old_value: Any, new_value: Any, 
                             duration: Optional[float] = None, context: str = ""):
        """
        Log state transitions with structured format for debugging
        
        Args:
            flight_id: Flight identifier (session key)
            field: State field that changed
            old_value: Previous value
            new_value: New value
            duration: Operation duration in seconds
            context: Additional context information
        """
        duration_str = f" | {duration:.2f}s" if duration is not None else ""
        context_str = f" | {context}" if context else ""
        
        self.logger.info(
            f"[ORCHESTRATOR] {flight_id} | {field}: {old_value} → {new_value}{duration_str}{context_str}"
        )
    
    def _update_state(self, flight_id: str, updates: Dict[str, Any], context: str = ""):
        """
        Update session state with logging and timestamp management
        
        Args:
            flight_id: Flight identifier (session key)
            updates: Dictionary of state updates
            context: Context for logging
        """
        if flight_id not in self._sessions:
            self.logger.error(f"[ORCHESTRATOR] {flight_id} | State update failed: session not found")
            return
        
        current_state = self._sessions[flight_id]['state']
        timestamp = datetime.now().isoformat()
        
        # Log each state change
        for field, new_value in updates.items():
            old_value = current_state.get(field, None)
            if old_value != new_value:
                self._log_state_transition(flight_id, field, old_value, new_value, context=context)
        
        # Apply updates
        current_state.update(updates)
        current_state['last_updated'] = timestamp
        
        # Update session
        self._sessions[flight_id]['state'] = current_state
        self._sessions[flight_id]['last_updated'] = timestamp
    
    def _create_initial_state(self, flight_id: str, 
                             processed_results: Optional[Dict[str, Any]] = None,
                             base_log_parser_module: Optional[Any] = None) -> WorkflowState:
        """
        Create initial state for a new session with proper defaults - simplified to use flight_id only
        """
        timestamp = datetime.now().isoformat()
        
        return WorkflowState(
            # Core identifiers - simplified to use only flight_id
            flight_id=flight_id,
            created_at=timestamp,
            last_updated=timestamp,
            
            # Processing state
            processing_status="idle",
            processing_started_at=None,
            processing_completed_at=None,
            processing_duration=None,
            processed_results=processed_results,
            processing_error=None,
            base_log_parser_module=base_log_parser_module,
            
            # Summary state  
            summary_status="idle",
            summary_started_at=None,
            summary_completed_at=None,
            summary_duration=None,
            summary_result=None,
            summary_error=None,
            
            # Chat state
            chat_ready=False,
            chat_context_available=bool(processed_results),
            chat_completed=None,  # Initialize as None - will be set to True when chat is completed
            user_query=None,
            chat_context=[],
            code_context=[],
            response=None,
            
            # Workflow control
            query_type=None,
            error=None
        )
    
    def get_session_state(self, flight_id: str) -> Optional[Dict[str, Any]]:
        """
        Get complete session state for debugging and status checking
        
        Args:
            flight_id: Flight identifier (now serving as session key)
            
        Returns:
            Complete session state or None if not found
        """
        if flight_id not in self._sessions:
            self.logger.warning(f"[ORCHESTRATOR] {flight_id} | State request: session not found")
            return None
        
        session_data = self._sessions[flight_id]
        state = session_data['state']
        
        # Add session metadata
        return {
            'session_metadata': {
                'flight_id': flight_id,
                'created_at': session_data.get('created_at'),
                'last_updated': session_data.get('last_updated')
            },
            'state': state,
            'debug_info': {
                'processing_ready': state.get('processing_status') in ['idle', 'completed'],
                'summary_ready': state.get('summary_status') in ['idle', 'completed'],
                'chat_available': state.get('chat_ready', False),
                'has_errors': bool(state.get('error') or state.get('processing_error') or state.get('summary_error'))
            }
        }
    
    def get_orchestrator_stats(self) -> Dict[str, Any]:
        """Get orchestrator performance statistics"""
        return {
            'stats': self.stats.copy(),
            'active_sessions': len(self._sessions),
            'sessions': [
                {
                    'flight_id': fid,
                    'stored_flight_id': data['state'].get('flight_id'),
                    'processing_status': data['state'].get('processing_status'),
                    'summary_status': data['state'].get('summary_status'),
                    'chat_ready': data['state'].get('chat_ready'),
                    'created_at': data.get('created_at')
                }
                for fid, data in self._sessions.items()
            ]
        }
    
    def _build_workflow(self) -> StateGraph:
        """Build the LangGraph workflow"""
        workflow = StateGraph(WorkflowState)
        
        # Add nodes
        workflow.add_node("summary_node", summary_node)
        workflow.add_node("code_search_node", code_search_node)
        workflow.add_node("chat_node", chat_node)
        
        # Add routing logic
        workflow.add_conditional_edges(
            "summary_node",
            route_query,
            {
                "summary_node": "summary_node",  # In case of retry
                "code_search_node": "code_search_node",
                "chat_node": "chat_node",
                "__end__": END
            }
        )
        
        workflow.add_conditional_edges(
            "code_search_node",
            route_query,
            {
                "summary_node": "summary_node",
                "code_search_node": "code_search_node",
                "chat_node": "chat_node",
                "__end__": END
            }
        )
        
        workflow.add_conditional_edges(
            "chat_node", 
            route_query,
            {
                "summary_node": "summary_node",
                "code_search_node": "code_search_node",
                "chat_node": "chat_node", 
                "__end__": END
            }
        )
        
        # Set entry point
        workflow.set_entry_point("summary_node")
        
        return workflow.compile()
    
    def create_session(self, flight_id: str) -> str:
        """
        Create a new orchestration session for a flight.
        This is called when upload starts, before processing begins.
        Now uses flight_id directly as the session key.
        
        Args:
            flight_id: Unique identifier for the flight (serves as the session key)
            
        Returns:
            str: flight_id (which serves as the session key)
        """
        try:
            # Create initial state using flight_id directly
            initial_state = self._create_initial_state(flight_id)
            
            # Store session using flight_id as key
            self._sessions[flight_id] = {
                'flight_id': flight_id,
                'state': initial_state,
                'created_at': datetime.now().isoformat(),
                'last_updated': datetime.now().isoformat()
            }
            
            # Update stats
            self.stats['sessions_created'] += 1
            
            self.logger.info(f"[ORCHESTRATOR] {flight_id} | Session created using flight_id as key")
            self._log_state_transition(flight_id, "session", "none", "created", context="new session")
            
            return flight_id
            
        except Exception as e:
            self.stats['errors'] += 1
            self.logger.error(f"[ORCHESTRATOR] Error creating session for flight {flight_id}: {str(e)}", exc_info=True)
            raise
    
    def start_processing(self, flight_id: str, file_path: Union[str, List[str]], processor_instance: Any) -> bool:
        """
        Start processing for a session using the provided processor instance.
        This will be called from the upload endpoint.
        
        Args:
            flight_id: Flight identifier (session key)
            file_path: Path to uploaded file(s) - can be string or list
            processor_instance: ProcessUlogCallback instance already configured
            
        Returns:
            bool: True if processing started successfully
        """
        if flight_id not in self._sessions:
            self.logger.error(f"[ORCHESTRATOR] {flight_id} | Processing start failed: session not found")
            return False
        
        try:
            start_time = time.time()
            self.stats['processing_requests'] += 1
            
            # Log the processing start with file info
            file_info = f"{len(file_path)} files" if isinstance(file_path, list) else f"file: {file_path}"
            
            # Update state to processing
            self._update_state(flight_id, {
                'processing_status': 'processing',
                'processing_started_at': datetime.now().isoformat(),
                'base_log_parser_module': processor_instance
            }, context=f"processing started for {file_info}")
            
            self.logger.info(f"[ORCHESTRATOR] {flight_id} | Starting processing for {file_info}")
            
            # Run processing using the provided processor instance
            processing_results, base_log_parser_module = processor_instance.get_results()
            
            # Calculate duration
            processing_duration = time.time() - start_time
            
            # Update state with results
            self._update_state(flight_id, {
                'processing_status': 'completed',
                'processing_completed_at': datetime.now().isoformat(),
                'processing_duration': processing_duration,
                'processed_results': processing_results,
                'base_log_parser_module': base_log_parser_module,  # Store the actual parser
                'chat_ready': True,
                'chat_context_available': True
            }, context=f"processing completed in {processing_duration:.2f}s")
            
            # Update performance stats
            self.stats['average_processing_time'] = (
                (self.stats['average_processing_time'] * (self.stats['processing_requests'] - 1) + processing_duration)
                / self.stats['processing_requests']
            )
            
            # Store processed data for debugging
            with open('results.txt', 'w') as file:
                file.write(str(processing_results))
            
            self.logger.info(f"[ORCHESTRATOR] {flight_id} | Processing completed successfully in {processing_duration:.2f}s")
            
            # Auto-trigger summary generation
            self._auto_start_summary(flight_id)
            
            return True
            
        except Exception as e:
            processing_duration = time.time() - start_time if 'start_time' in locals() else 0
            error_msg = f"Processing failed after {processing_duration:.2f}s: {str(e)}"
            
            self._update_state(flight_id, {
                'processing_status': 'error',
                'processing_error': error_msg,
                'processing_completed_at': datetime.now().isoformat(),
                'processing_duration': processing_duration,
                'error': error_msg
            }, context="processing error")
            
            self.stats['errors'] += 1
            self.logger.error(f"[ORCHESTRATOR] {flight_id} | Processing error: {str(e)}", exc_info=True)
            return False
    
    def _auto_start_summary(self, flight_id: str):
        """
        Automatically start summary generation after processing completes.
        Runs in background without blocking.
        """
        try:
            self.logger.info(f"[ORCHESTRATOR] {flight_id} | Auto-starting async summary generation")
            
            # Update state to generating immediately
            self._update_state(flight_id, {
                'summary_status': 'generating',
                'summary_started_at': datetime.now().isoformat()
            }, context="auto-summary started")
            
            # Submit summary generation to thread pool for async execution
            future = self._executor.submit(self._generate_summary_async_wrapper, flight_id)
            
            # Optional: Add callback to handle completion (don't wait for it)
            future.add_done_callback(lambda f: self._handle_summary_completion(flight_id, f))
            
            self.logger.info(f"[ORCHESTRATOR] {flight_id} | Summary generation submitted to thread pool")
            
        except Exception as e:
            error_msg = f"Auto-summary failed: {str(e)}"
            self._update_state(flight_id, {
                'summary_status': 'error',
                'summary_error': error_msg
            }, context="auto-summary error")
            
            self.logger.error(f"[ORCHESTRATOR] {flight_id} | Auto-summary error: {str(e)}", exc_info=True)
    
    def _generate_summary_async_wrapper(self, flight_id: str):
        """
        Wrapper for running summary generation in thread pool.
        This runs the existing sync summary generation in a separate thread.
        """
        try:
            self.logger.info(f"[ORCHESTRATOR] {flight_id} | Running summary generation in background thread")
            return self._generate_summary_sync(flight_id)
        except Exception as e:
            self.logger.error(f"[ORCHESTRATOR] {flight_id} | Background summary generation failed: {str(e)}", exc_info=True)
            raise
    
    def _handle_summary_completion(self, flight_id: str, future):
        """
        Handle completion of async summary generation.
        Called when the background summary task completes.
        """
        try:
            # Check if the task completed successfully or failed
            result = future.result()  # This will raise an exception if the task failed
            self.logger.info(f"[ORCHESTRATOR] {flight_id} | Background summary generation completed successfully")
        except Exception as e:
            # Update state with error if the background task failed
            error_msg = f"Background summary generation failed: {str(e)}"
            self._update_state(flight_id, {
                'summary_status': 'error',
                'summary_error': error_msg,
                'summary_completed_at': datetime.now().isoformat()
            }, context="background summary error")
            
            self.logger.error(f"[ORCHESTRATOR] {flight_id} | {error_msg}", exc_info=True)
    
    def _generate_summary_sync(self, flight_id: str):
        """
        Generate summary synchronously using the existing SummaryAgent.
        Uses caching to avoid regenerating identical summaries.
        """
        try:
            start_time = time.time()
            session_data = self._sessions[flight_id]
            state = session_data['state']
            
            self.logger.info(f"[ORCHESTRATOR] {flight_id} | Starting summary generation")
            
            # OPTIMIZATION: Check cache first
            processed_results = state.get('processed_results')
            content_hash = None
            cached_summary = None
            
            if processed_results:
                content_hash = self._generate_content_hash(processed_results)
                cached_summary = self._get_cached_summary(content_hash)
                
                if cached_summary:
                    self.logger.info(f"[OPTIMIZATION] Using cached summary for flight {flight_id}")
                    summary_duration = time.time() - start_time
                    
                    # Update state with cached results
                    self._update_state(flight_id, {
                        'summary_status': 'completed',
                        'summary_completed_at': datetime.now().isoformat(),
                        'summary_duration': summary_duration,
                        'summary_result': cached_summary
                    }, context=f"summary retrieved from cache in {summary_duration:.2f}s")
                    
                    return
            
            # Generate new summary if not cached
            self.logger.info(f"[ORCHESTRATOR] {flight_id} | Generating new summary (not in cache)")
            
            # Create and run summary agent
            summary_agent = SummaryAgent(
                agent_id=f"summary_{state['flight_id']}",
                base_log_parser_module=state['base_log_parser_module']
            )
            
            # Inject processed results
            if processed_results:
                summary_agent.processed_results = processed_results
            
            # Generate summary
            summary_result = summary_agent.run(
                log_file_path=None,  # Using processed_results instead
                report_type="concise"
            )
            
            # Calculate duration
            summary_duration = time.time() - start_time
            
            # OPTIMIZATION: Store in cache
            if content_hash and summary_result:
                self._store_cached_summary(content_hash, summary_result)
            
            # Update state with results
            self._update_state(flight_id, {
                'summary_status': 'completed',
                'summary_completed_at': datetime.now().isoformat(),
                'summary_duration': summary_duration,
                'summary_result': summary_result
            }, context=f"summary completed in {summary_duration:.2f}s")
            
            # Update stats
            self.stats['summary_requests'] += 1
            self.stats['average_summary_time'] = (
                (self.stats['average_summary_time'] * (self.stats['summary_requests'] - 1) + summary_duration)
                / self.stats['summary_requests']
            )
            
        except Exception as e:
            summary_duration = time.time() - start_time if 'start_time' in locals() else 0
            error_msg = f"Summary generation failed after {summary_duration:.2f}s: {str(e)}"
            
            self._update_state(flight_id, {
                'summary_status': 'error',
                'summary_completed_at': datetime.now().isoformat(),
                'summary_duration': summary_duration,
                'summary_error': error_msg
            }, context="summary generation error")
            
            self.stats['errors'] += 1
            self.logger.error(f"[ORCHESTRATOR] {flight_id} | Summary generation error: {str(e)}", exc_info=True)
    
    def request_summary(self, flight_id: str) -> Dict[str, Any]:
        """
        Request summary generation for a flight.
        Called by API endpoints to trigger summary generation.
        
        Args:
            flight_id: Flight identifier
            
        Returns:
            Dict containing status and summary result
        """
        if flight_id not in self._sessions:
            self.logger.warning(f"[ORCHESTRATOR] {flight_id} | Summary request: session not found")
            return {
                'status': 'error',
                'message': 'Session not found',
                'summary_result': None
            }
        
        try:
            session_data = self._sessions[flight_id]
            current_state = session_data['state']
            
            # Check if summary already exists
            if current_state.get('summary_result'):
                self.logger.info(f"[ORCHESTRATOR] {flight_id} | Summary already available")
                return {
                    'status': 'completed',
                    'message': 'Summary already available',
                    'summary_result': current_state['summary_result']
                }
            
            # Check if summary is already being generated
            if current_state.get('summary_status') == 'generating':
                self.logger.info(f"[ORCHESTRATOR] {flight_id} | Summary generation already in progress")
                return {
                    'status': 'generating',
                    'message': 'Summary generation in progress',
                    'summary_result': None
                }
            
            # Check if processing is complete
            if current_state.get('processing_status') != 'completed':
                self.logger.warning(f"[ORCHESTRATOR] {flight_id} | Summary requested but processing not complete")
                return {
                    'status': 'error',
                    'message': 'Processing must be completed before summary generation',
                    'summary_result': None
                }
            
            # Start async summary generation
            self._update_state(flight_id, {
                'summary_status': 'generating',
                'summary_started_at': datetime.now().isoformat(),
                'query_type': 'summary'
            }, context="manual summary request")
            
            # Submit summary generation to thread pool for async execution (same as auto-start)
            future = self._executor.submit(self._generate_summary_async_wrapper, flight_id)
            future.add_done_callback(lambda f: self._handle_summary_completion(flight_id, f))
            
            self.logger.info(f"[ORCHESTRATOR] {flight_id} | Manual summary generation submitted to thread pool")
            
            # Return immediately - client should poll for status
            return {
                'status': 'generating',
                'message': 'Summary generation started - poll status endpoint for completion',
                'summary_result': None
            }
            
        except Exception as e:
            self.stats['errors'] += 1
            error_msg = f"Summary request failed: {str(e)}"
            
            self._update_state(flight_id, {
                'summary_status': 'error',
                'summary_error': error_msg
            }, context="summary request error")
            
            self.logger.error(f"[ORCHESTRATOR] {flight_id} | {error_msg}", exc_info=True)
            return {
                'status': 'error',
                'message': error_msg,
                'summary_result': None
            }
    
    def get_summary_status(self, flight_id: str) -> Dict[str, Any]:
        """
        Get the current status of summary generation for a flight.
        Used by frontend to show spinner/results.
        
        Args:
            flight_id: Flight identifier
            
        Returns:
            Dict containing status information
        """
        if flight_id not in self._sessions:
            self.logger.warning(f"[ORCHESTRATOR] {flight_id} | Summary status request: session not found")
            return {'status': 'not_found'}
        
        try:
            session_data = self._sessions[flight_id]
            current_state = session_data['state']
            
            summary_status = current_state.get('summary_status', 'idle')
            processing_status = current_state.get('processing_status', 'idle')
            
            # Determine overall status
            if processing_status != 'completed':
                status = 'waiting_for_processing'
            elif summary_status == 'generating':
                status = 'generating'
            elif summary_status == 'completed':
                status = 'completed'
            elif summary_status == 'error':
                status = 'error'
            else:
                status = 'ready'
            
            result = {
                'status': status,
                'processing_status': processing_status,
                'summary_status': summary_status,
                'has_summary': bool(current_state.get('summary_result')),
                'summary_result': current_state.get('summary_result'),
                'summary_started_at': current_state.get('summary_started_at'),
                'summary_duration': current_state.get('summary_duration'),
                'error': current_state.get('summary_error') or current_state.get('error'),
                'flight_id': current_state.get('flight_id')
            }
            
            self.logger.debug(f"[ORCHESTRATOR] {flight_id} | Summary status: {status}")
            return result
            
        except Exception as e:
            self.stats['errors'] += 1
            self.logger.error(f"[ORCHESTRATOR] {flight_id} | Error getting summary status: {str(e)}", exc_info=True)
            return {'status': 'error', 'error': str(e)}
    
    def process_chat_message(self, flight_id: str, message: str) -> Dict[str, Any]:
        """
        Process a chat message for an existing flight with comprehensive logging.
        
        Args:
            flight_id: Flight identifier
            message: User message
            
        Returns:
            Dict containing response and status
        """
        if flight_id not in self._sessions:
            self.logger.warning(f"[ORCHESTRATOR] {flight_id} | Chat request: session not found")
            return {
                'status': 'error',
                'message': 'Session not found',
                'response': None
            }
        
        try:
            start_time = time.time()
            session_data = self._sessions[flight_id]
            current_state = session_data['state']
            
            # Check if processing is complete
            if current_state.get('processing_status') != 'completed':
                self.logger.warning(f"[ORCHESTRATOR] {flight_id} | Chat request before processing complete")
                return {
                    'status': 'error',
                    'message': 'Processing must be completed before chat is available',
                    'response': None
                }
            
            # Log the chat request
            message_preview = message[:50] + "..." if len(message) > 50 else message
            self.logger.info(f"[ORCHESTRATOR] {flight_id} | Processing chat message: {message_preview}")
            
            # Update state with new query - CRITICAL: Reset chat_completed to allow new chat processing
            self._update_state(flight_id, {
                'user_query': message,
                'query_type': 'chat',
                'response': None,
                'error': None,
                'chat_completed': None  # Reset this flag to allow new chat processing
            }, context="chat message received")
            
            # Prepare state for workflow
            workflow_state = self._sessions[flight_id]['state'].copy()
            
            # Run workflow with error handling - Add debugging to track invocations
            try:
                self.logger.info(f"[WORKFLOW_DEBUG] {flight_id} | Starting workflow invocation for message: {message[:50]}...")
                self.logger.info(f"[WORKFLOW_DEBUG] {flight_id} | Workflow state before invoke: chat_completed={workflow_state.get('chat_completed')}")
                result = self.workflow.invoke(workflow_state)
                self.logger.info(f"[WORKFLOW_DEBUG] {flight_id} | Workflow completed successfully")
                self.logger.info(f"[WORKFLOW_DEBUG] {flight_id} | Workflow state after invoke: chat_completed={result.get('chat_completed')}")
            except Exception as workflow_error:
                self.logger.error(f"[ORCHESTRATOR] {flight_id} | Workflow execution failed: {str(workflow_error)}", exc_info=True)
                result = workflow_state.copy()
                result['error'] = f"Workflow failed: {str(workflow_error)}"
                result['response'] = "I apologize, but I encountered an error processing your request."
            
            # Calculate processing time
            processing_time = time.time() - start_time
            
            # Update session with results and duration - CRITICAL: Save chat_completed flag
            self._update_state(flight_id, {
                'user_query': result.get('user_query'),
                'response': result.get('response'),
                'code_context': result.get('code_context', []),
                'error': result.get('error'),
                'chat_completed': result.get('chat_completed')  # CRITICAL: Persist the completion flag
            }, context=f"chat completed in {processing_time:.2f}s")
            
            # Update stats
            self.stats['chat_requests'] += 1
            if result.get('error'):
                self.stats['errors'] += 1
            
            # Prepare response
            response_status = 'error' if result.get('error') else 'success'
            response_message = result.get('error') or 'Chat processed successfully'
            final_response = result.get('response')
            
            # Debug final response
            self.logger.info(f"[CHAT_DEBUG] Final response being returned to API:")
            self.logger.info(f"[CHAT_DEBUG] - status: {response_status}")
            self.logger.info(f"[CHAT_DEBUG] - response length: {len(final_response) if final_response else 0}")
            self.logger.info(f"[CHAT_DEBUG] - response preview: {final_response[:100] if final_response else 'None'}...")
            
            self.logger.info(
                f"[ORCHESTRATOR] {flight_id} | Chat {response_status}: {processing_time:.2f}s | "
                f"Code context: {len(result.get('code_context', []))} items"
            )
            
            return {
                'status': response_status,
                'message': response_message,
                'response': final_response,
                'flight_id': flight_id,
                'processing_time': processing_time,
                'code_context_count': len(result.get('code_context', []))
            }
            
        except Exception as e:
            processing_time = time.time() - start_time if 'start_time' in locals() else 0
            error_msg = f"Chat processing failed after {processing_time:.2f}s: {str(e)}"
            
            self._update_state(flight_id, {
                'error': error_msg,
                'response': "I apologize, but I encountered an error processing your request."
            }, context="chat processing error")
            
            self.stats['errors'] += 1
            self.logger.error(f"[ORCHESTRATOR] {flight_id} | {error_msg}", exc_info=True)
            
            return {
                'status': 'error',
                'message': error_msg,
                'response': "I apologize, but I encountered an error processing your request.",
                'processing_time': processing_time
            }
    
    def get_summary_result(self, flight_id: str) -> Optional[Dict[str, Any]]:
        """Get summary result for a flight"""
        if flight_id not in self._sessions:
            return None
        
        return self._sessions[flight_id]['state'].get('summary_result')
    
    def get_unified_status(self, flight_id: str) -> Dict[str, Any]:
        """
        Get comprehensive status information for a flight.
        This is the primary endpoint for frontend polling.
        
        Args:
            flight_id: Flight identifier
            
        Returns:
            Dict containing all status information
        """
        if flight_id not in self._sessions:
            self.logger.warning(f"[ORCHESTRATOR] {flight_id} | Unified status request: session not found")
            return {
                'status': 'not_found',
                'message': 'Session not found',
                'exists': False
            }
        
        try:
            session_data = self._sessions[flight_id]
            state = session_data['state']
            
            # Processing status details
            processing_status = state.get('processing_status', 'idle')
            processing_ready = processing_status in ['idle', 'completed']
            processing_error = state.get('processing_error')
            
            # Summary status details  
            summary_status = state.get('summary_status', 'idle')
            summary_ready = summary_status in ['idle', 'completed'] and processing_status == 'completed'
            summary_available = bool(state.get('summary_result'))
            summary_error = state.get('summary_error')
            
            # Chat availability
            chat_ready = bool(state.get('chat_ready', False)) and processing_status == 'completed'
            
            # Overall status determination
            if processing_error or summary_error or state.get('error'):
                overall_status = 'error'
            elif processing_status == 'processing':
                overall_status = 'processing'
            elif summary_status == 'generating':
                overall_status = 'generating_summary'
            elif processing_status == 'completed' and summary_available:
                overall_status = 'ready'
            elif processing_status == 'completed':
                overall_status = 'processed'
            else:
                overall_status = 'initializing'
            
            result = {
                # Overall session info
                'status': overall_status,
                'exists': True,
                'flight_id': flight_id,
                'created_at': session_data.get('created_at'),
                'last_updated': state.get('last_updated'),
                
                # Processing status with progress
                'processing': {
                    'status': processing_status,
                    'ready': processing_ready,
                    'started_at': state.get('processing_started_at'),
                    'completed_at': state.get('processing_completed_at'),
                    'duration': state.get('processing_duration'),
                    'error': processing_error,
                    'has_results': bool(state.get('processed_results')),
                    'progress': self._calculate_processing_progress(state),
                    'estimated_remaining': self._estimate_processing_remaining(state)
                },
                
                # Summary status with progress
                'summary': {
                    'status': summary_status,
                    'ready': summary_ready,
                    'available': summary_available,
                    'started_at': state.get('summary_started_at'),
                    'completed_at': state.get('summary_completed_at'),
                    'duration': state.get('summary_duration'),
                    'error': summary_error,
                    'result': state.get('summary_result'),
                    'progress': self._calculate_summary_progress(state),
                    'estimated_remaining': self._estimate_summary_remaining(state)
                },
                
                # Chat status
                'chat': {
                    'ready': chat_ready,
                    'context_available': bool(state.get('chat_context_available', False))
                },
                
                # Error information
                'errors': {
                    'has_errors': bool(processing_error or summary_error or state.get('error')),
                    'processing_error': processing_error,
                    'summary_error': summary_error,
                    'general_error': state.get('error')
                },
                
                # Results (if available)
                'results': state.get('processed_results') if processing_status == 'completed' else None,
                
                # Debug information
                'debug': {
                    'query_type': state.get('query_type'),
                    'last_query': state.get('user_query'),
                    'code_context_items': len(state.get('code_context', [])),
                    'workflow_state_keys': list(state.keys())
                }
            }
            
            self.logger.debug(f"[ORCHESTRATOR] {flight_id} | Unified status: {overall_status}")
            return result
            
        except Exception as e:
            self.stats['errors'] += 1
            self.logger.error(f"[ORCHESTRATOR] {flight_id} | Error getting unified status: {str(e)}", exc_info=True)
            return {
                'status': 'error',
                'exists': True,
                'error': str(e),
                'message': f'Error retrieving status: {str(e)}'
            }
    
    def get_session_status(self, flight_id: str) -> Dict[str, Any]:
        """Legacy method - redirects to unified status for backward compatibility"""
        unified = self.get_unified_status(flight_id)
        
        if not unified.get('exists', False):
            return {'status': 'not_found'}
        
        # Convert to legacy format
        return {
            'status': 'error' if unified.get('errors', {}).get('has_errors') else 'ready',
            'flight_id': unified.get('flight_id'),
            'has_summary': unified.get('summary', {}).get('available', False),
            'error': (
                unified.get('errors', {}).get('general_error') or 
                unified.get('errors', {}).get('processing_error') or
                unified.get('errors', {}).get('summary_error')
            ),
            'created_at': unified.get('created_at')
        }
    
    def cleanup_session(self, flight_id: str) -> bool:
        """Clean up a session with proper logging"""
        if flight_id in self._sessions:
            session_data = self._sessions[flight_id]
            stored_flight_id = session_data['state'].get('flight_id', 'unknown')
            
            del self._sessions[flight_id]
            
            self.logger.info(f"[ORCHESTRATOR] {flight_id} | Session cleaned up for flight {stored_flight_id}")
            self._log_state_transition(flight_id, "session", "active", "deleted", context="cleanup")
            return True
        
        self.logger.warning(f"[ORCHESTRATOR] {flight_id} | Cleanup requested for non-existent session")
        return False