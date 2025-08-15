"""
Simple Session Manager - Replaces complex LangGraph orchestrator
Handles flight session state with basic dictionary storage
"""

import time
import json
import threading
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor


class SimpleSessionManager:
    """
    Simple session manager for flight processing state.
    Replaces the complex LangGraph orchestrator with straightforward session tracking.
    """
    
    def __init__(self, websocket_emitter=None):
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self.executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="session")
        self._lock = threading.Lock()
        self.websocket_emitter = websocket_emitter  # Function to emit WebSocket events
        self.logger = logging.getLogger(__name__)
    
    def create_session(self, flight_id: str) -> str:
        """Create a new session for flight processing"""
        with self._lock:
            self.sessions[flight_id] = {
                'flight_id': flight_id,
                'status': 'created',
                'created_at': datetime.now().isoformat(),
                'processing_status': 'idle',
                'processing_results': None,
                'summary_status': 'idle', 
                'summary_result': None,
                'chat_ready': False,
                'error': None
            }
        return flight_id
    
    def start_processing(self, flight_id: str, file_path: str, processor_instance: Any) -> bool:
        """Start background processing for a flight"""
        if flight_id not in self.sessions:
            return False
        
        # Update status
        self._update_session(flight_id, {
            'processing_status': 'processing',
            'processing_started_at': datetime.now().isoformat()
        })
        
        # Submit to background processing
        future = self.executor.submit(self._process_flight, flight_id, file_path, processor_instance)
        future.add_done_callback(lambda f: self._handle_processing_complete(flight_id, f))
        
        return True
    
    def _process_flight(self, flight_id: str, file_path: str, processor_instance: Any):
        """Background processing task"""
        try:
            # Run the actual processing
            processing_results, base_log_parser_module = processor_instance.get_results()
            
            # Update session with results
            self._update_session(flight_id, {
                'processing_status': 'completed',
                'processing_completed_at': datetime.now().isoformat(),
                'processing_results': processing_results,
                'base_log_parser_module': base_log_parser_module,
                'chat_ready': True
            })
            
            # Auto-start summary generation in background thread
            summary_future = self.executor.submit(self._generate_summary_async, flight_id, processing_results, base_log_parser_module)
            
        except Exception as e:
            self._update_session(flight_id, {
                'processing_status': 'error',
                'error': str(e),
                'processing_completed_at': datetime.now().isoformat()
            })
            raise
    
    def _generate_summary_async(self, flight_id: str, processing_results: Any, base_log_parser_module: Any):
        """Generate summary in background"""
        try:
            self._update_session(flight_id, {
                'summary_status': 'generating',
                'summary_started_at': datetime.now().isoformat()
            })
            
            # Import and use existing SummaryAgent
            try:
                from modules.agents.summary_agent import SummaryAgent
            except ImportError as e:
                # Try alternative import paths
                try:
                    import sys
                    import os
                    sys.path.append(os.path.dirname(os.path.dirname(__file__)))
                    from agents.summary_agent import SummaryAgent
                except ImportError as e2:
                    print(f"[SimpleSessionManager] Error importing SummaryAgent: {e2}")
                    raise
            
            # Create a streaming callback for WebSocket updates
            def streaming_callback(partial_content, progress_info=None):
                """Stream partial AI summary content via WebSocket"""
                if self.websocket_emitter:
                    # Check if this is a completion event
                    if progress_info and progress_info.get('completed'):
                        self.websocket_emitter(flight_id, 'summary_stream', {
                            'status': 'completed',
                            'partial_content': partial_content,
                            'progress': progress_info,
                            'message': 'AI summary generation completed!'
                        })
                        # Also emit final summary event for compatibility
                        self.websocket_emitter(flight_id, 'summary', {
                            'status': 'completed',
                            'message': 'AI summary generation completed!',
                            'summary_result': {'data': {'summary': partial_content}}
                        })
                    else:
                        # Regular streaming update
                        self.websocket_emitter(flight_id, 'summary_stream', {
                            'status': 'streaming',
                            'partial_content': partial_content,
                            'progress': progress_info or {},
                            'message': 'Generating AI summary...'
                        })
            
            summary_agent = SummaryAgent(
                agent_id=f"summary_{flight_id}",
                base_log_parser_module=base_log_parser_module,
                streaming_callback=streaming_callback
            )
            
            if processing_results:
                summary_agent.processed_results = processing_results
            
            # Add timeout for summary generation with proper thread coordination
            import threading
            import concurrent.futures
            
            # Use a flag to coordinate between timeout and LLM call
            timeout_occurred = threading.Event()
            
            def timeout_handler():
                timeout_occurred.set()
                raise TimeoutError("Summary generation timeout")
            
            # Set a 120-second timeout (matching LLM timeout)
            timer = threading.Timer(120.0, timeout_handler)
            timer.start()
            
            try:
                # Check if timeout occurred before starting LLM call
                if timeout_occurred.is_set():
                    raise TimeoutError("Summary generation timeout")
                
                summary_result = summary_agent.run(
                    log_file_path=None,
                    report_type="concise"
                )
                
                # Check if timeout occurred during LLM call
                if timeout_occurred.is_set():
                    raise TimeoutError("Summary generation timeout")
                    
                timer.cancel()  # Cancel timeout if successful
            except Exception as e:
                timer.cancel()  # Cancel timeout
                print(f"[SimpleSessionManager] SummaryAgent.run() failed for flight {flight_id}: {e}")
                raise
            
            self._update_session(flight_id, {
                'summary_status': 'completed',
                'summary_result': summary_result,
                'summary_completed_at': datetime.now().isoformat()
            })
            
            # Emit final completion event via WebSocket
            if self.websocket_emitter:
                self.websocket_emitter(flight_id, 'summary', {
                    'status': 'completed',
                    'message': 'AI summary generation completed!',
                    'summary_result': summary_result
                })
            
        except Exception as e:
            self._update_session(flight_id, {
                'summary_status': 'error',
                'summary_error': str(e),
                'summary_completed_at': datetime.now().isoformat()
            })
    
    async def process_chat_message(self, flight_id: str, message: str) -> Dict[str, Any]:
        """Process chat message using existing ChatAgent with streaming"""
        session = self.sessions.get(flight_id)
        if not session:
            return {
                'status': 'error',
                'message': f'No session found for flight {flight_id}',
                'response': f"I don't have context for flight {flight_id}. Please upload and process a flight log first."
            }
        
        chat_agent = None
        try:
            # Import and use existing ChatAgent
            try:
                from modules.agents.chat_agent import ChatAgent
            except ImportError as e:
                # Try alternative import paths
                try:
                    import sys
                    import os
                    sys.path.append(os.path.dirname(os.path.dirname(__file__)))
                    from agents.chat_agent import ChatAgent
                except ImportError as e2:
                    print(f"[SimpleSessionManager] Error importing ChatAgent: {e2}")
                    raise
        
            chat_agent = ChatAgent(agent_id=f"chat_{flight_id}")
            
            # Inject context
            if session.get('base_log_parser_module'):
                chat_agent.base_log_parser_module = session['base_log_parser_module']
            if session.get('processing_results'):
                chat_agent.processed_results = session['processing_results']
            if session.get('summary_result'):
                chat_agent.summary_context = session['summary_result']
            
            # Use the new streaming method and collect all chunks
            full_response = ""
            async for chunk_data in chat_agent.process_message_stream(message, flight_id):
                if chunk_data.get('chunk'):
                    full_response += chunk_data['chunk']
                if chunk_data.get('complete', False):
                    break
            
            return {
                'status': 'success',
                'message': 'Chat processed successfully',
                'response': full_response,
                'flight_id': flight_id
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'message': f'Chat processing failed: {str(e)}',
                'response': 'I encountered an error processing your message.'
            }
        finally:
            # Clean up chat agent resources
            if chat_agent:
                try:
                    await chat_agent.cleanup()
                except Exception as cleanup_error:
                    print(f"[SimpleSessionManager] Error during chat agent cleanup: {cleanup_error}")
    
    def get_unified_status(self, flight_id: str) -> Dict[str, Any]:
        """Get comprehensive status for a flight"""
        session = self.sessions.get(flight_id)
        if not session:
            return {'status': 'not_found', 'exists': False}
        
        return {
            'status': self._determine_overall_status(session),
            'exists': True,
            'flight_id': flight_id,
            'created_at': session.get('created_at'),
            'processing': {
                'status': session.get('processing_status', 'idle'),
                'started_at': session.get('processing_started_at'),
                'completed_at': session.get('processing_completed_at'),
                'has_results': bool(session.get('processing_results'))
            },
            'summary': {
                'status': session.get('summary_status', 'idle'),
                'started_at': session.get('summary_started_at'),
                'completed_at': session.get('summary_completed_at'),
                'available': bool(session.get('summary_result')),
                'result': session.get('summary_result')
            },
            'chat': {
                'ready': session.get('chat_ready', False)
            },
            'results': session.get('processing_results') if session.get('processing_status') == 'completed' else None,
            'errors': {
                'has_errors': bool(session.get('error')),
                'general_error': session.get('error')
            }
        }
    
    def get_summary_status(self, flight_id: str) -> Dict[str, Any]:
        """Get summary status for a flight"""
        session = self.sessions.get(flight_id)
        if not session:
            return {'status': 'not_found'}
        
        return {
            'status': session.get('summary_status', 'idle'),
            'processing_status': session.get('processing_status', 'idle'), 
            'summary_status': session.get('summary_status', 'idle'),
            'has_summary': bool(session.get('summary_result')),
            'summary_result': session.get('summary_result'),
            'started_at': session.get('summary_started_at'),
            'completed_at': session.get('summary_completed_at'),
            'error': session.get('summary_error'),
            'flight_id': flight_id
        }
    
    def get_session_status(self, flight_id: str) -> Dict[str, Any]:
        """Get basic session status"""
        session = self.sessions.get(flight_id)
        if not session:
            return {'status': 'not_found'}
        
        return {
            'status': 'ready' if session.get('processing_status') == 'completed' else 'processing',
            'flight_id': flight_id,
            'has_summary': bool(session.get('summary_result')),
            'created_at': session.get('created_at')
        }
    
    def get_orchestrator_stats(self) -> Dict[str, Any]:
        """Get stats about active sessions"""
        return {
            'stats': {
                'active_sessions': len(self.sessions),
                'sessions_created': len(self.sessions)
            },
            'sessions': [
                {
                    'flight_id': fid,
                    'stored_flight_id': data.get('flight_id'),
                    'processing_status': data.get('processing_status'),
                    'summary_status': data.get('summary_status'),
                    'chat_ready': data.get('chat_ready'),
                    'created_at': data.get('created_at')
                }
                for fid, data in self.sessions.items()
            ]
        }
    
    def request_summary(self, flight_id: str) -> Dict[str, Any]:
        """Request summary generation (fallback if auto-trigger failed)"""
        session = self.sessions.get(flight_id)
        if not session:
            return {'status': 'error', 'message': 'Session not found'}
        
        if session.get('summary_result'):
            return {'status': 'completed', 'summary_result': session['summary_result']}
        
        if session.get('summary_status') == 'generating':
            return {'status': 'generating', 'message': 'Summary generation in progress'}
        
        if session.get('processing_status') != 'completed':
            return {'status': 'error', 'message': 'Processing must be completed first'}
        
        # Trigger summary generation
        self._generate_summary_async(
            flight_id, 
            session.get('processing_results'),
            session.get('base_log_parser_module')
        )
        
        return {'status': 'generating', 'message': 'Summary generation started'}
    
    def _update_session(self, flight_id: str, updates: Dict[str, Any]):
        """Thread-safe session updates with WebSocket emission"""
        with self._lock:
            if flight_id in self.sessions:
                self.sessions[flight_id].update(updates)
                self.sessions[flight_id]['last_updated'] = datetime.now().isoformat()
                
                # Emit WebSocket event if emitter is available
                if self.websocket_emitter:
                    try:
                        # Determine event type based on updates
                        if 'processing_status' in updates:
                            if updates['processing_status'] == 'processing':
                                self.websocket_emitter(flight_id, 'processing', {
                                    'status': 'processing',
                                    'message': 'Processing flight data...'
                                })
                            elif updates['processing_status'] == 'completed':
                                self.websocket_emitter(flight_id, 'processing', {
                                    'status': 'completed',
                                    'message': 'Processing complete!'
                                })
                        
                        if 'summary_status' in updates:
                            if updates['summary_status'] == 'generating':
                                self.websocket_emitter(flight_id, 'summary', {
                                    'status': 'generating',
                                    'message': 'Generating AI summary...'
                                })
                            elif updates['summary_status'] == 'completed':
                                self.websocket_emitter(flight_id, 'summary', {
                                    'status': 'completed',
                                    'message': 'Summary complete!'
                                })
                    except Exception as e:
                        # Log error but don't fail the update
                        pass
    
    def _determine_overall_status(self, session: Dict[str, Any]) -> str:
        """Determine overall session status"""
        if session.get('error'):
            return 'error'
        elif session.get('processing_status') == 'processing':
            return 'processing'
        elif session.get('summary_status') == 'generating':
            return 'generating_summary'
        elif session.get('processing_status') == 'completed' and session.get('summary_result'):
            return 'ready'
        elif session.get('processing_status') == 'completed':
            return 'processed'
        else:
            return 'initializing'
    
    def _handle_processing_complete(self, flight_id: str, future):
        """Handle completion of background processing"""
        try:
            future.result()  # This will raise exception if processing failed
        except Exception as e:
            self._update_session(flight_id, {
                'processing_status': 'error',
                'error': f'Processing failed: {str(e)}',
                'processing_completed_at': datetime.now().isoformat()
            })
    
    def shutdown(self):
        """Cleanup resources with proper timeout handling"""
        self.logger.info("Shutting down SimpleSessionManager...")
        
        try:
            # Cancel any pending tasks
            if hasattr(self, 'executor') and self.executor:
                # Shutdown with timeout to prevent hanging
                self.logger.info("Shutting down thread pool executor...")
                self.executor.shutdown(wait=True, timeout=30)
                self.logger.info("Thread pool executor shut down successfully")
            
            # Clear sessions
            with self._lock:
                session_count = len(self.sessions)
                self.sessions.clear()
                self.logger.info(f"Cleared {session_count} active sessions")
            
            self.logger.info("SimpleSessionManager shutdown complete")
            
        except Exception as e:
            self.logger.error(f"Error during SimpleSessionManager shutdown: {e}")
            # Force shutdown even if there are errors
            if hasattr(self, 'executor') and self.executor:
                try:
                    self.executor.shutdown(wait=False)
                except:
                    pass