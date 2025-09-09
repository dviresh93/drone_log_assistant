"""
Session Data Manager

Enhanced session manager with Log Expert integration for automatic
flight data embedding when BaseLogParserModule is processed.
"""

import aiohttp
import json
import logging
import asyncio
from typing import Dict, Any, Optional
from datetime import datetime

class SessionDataManager:
    """Enhanced session manager with Log Expert integration"""
    
    def __init__(self, log_expert_url: str = "http://log-agent:8080"):
        self.log_expert_url = log_expert_url
        self.logger = logging.getLogger(__name__)
        
        # Track sessions that have been processed
        self.processed_sessions = set()
    
    async def store_processed_module(self, session_id: str, module) -> bool:
        """
        Store module in session and notify Log Expert
        
        This should be called after ULog processing is complete
        
        Args:
            session_id: Unique session identifier
            module: BaseLogParserModule instance with flight data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Store in existing session manager
            from modules.simple_session_manager import session_manager
            session_manager.sessions[session_id]['log_module'] = module
            
            # Mark as processed
            self.processed_sessions.add(session_id)
            
            # Notify Log Expert to embed the data
            success = await self._notify_log_expert(session_id, module)
            
            if success:
                self.logger.info(f"[SESSION_DATA] Stored and embedded module for session {session_id}")
            else:
                self.logger.warning(f"[SESSION_DATA] Failed to embed module for session {session_id}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"[SESSION_DATA] Failed to store module: {e}")
            return False
    
    async def _notify_log_expert(self, session_id: str, module) -> bool:
        """
        Notify Log Expert about new session data
        
        Args:
            session_id: Session ID
            module: BaseLogParserModule instance
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Prepare module data for transmission
            module_data = self._serialize_module_data(module)
            
            # Send module data to log expert for embedding
            async with aiohttp.ClientSession() as session:
                payload = {
                    "session_id": session_id,
                    "action": "store_module",
                    "module_data": module_data
                }
                
                async with session.post(
                    f"{self.log_expert_url}/session/{session_id}/store",
                    json=payload,
                    timeout=30
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        if result.get("success", False):
                            self.logger.info(f"[SESSION_DATA] Log expert notified for session {session_id}")
                            return True
                        else:
                            self.logger.warning(f"[SESSION_DATA] Log expert returned error: {result.get('error', 'Unknown error')}")
                            return False
                    else:
                        self.logger.warning(f"[SESSION_DATA] Log expert notification failed: {response.status}")
                        return False
                        
        except Exception as e:
            self.logger.error(f"[SESSION_DATA] Failed to notify log expert: {e}")
            return False
    
    def _serialize_module_data(self, module) -> Dict[str, Any]:
        """
        Serialize module data for transmission to log expert
        
        Args:
            module: BaseLogParserModule instance
            
        Returns:
            Serialized module data
        """
        try:
            # Extract key attributes from module
            module_data = {}
            
            # Get all attributes that are not methods
            for attr_name in dir(module):
                if attr_name.startswith('_'):
                    continue
                
                attr_value = getattr(module, attr_name)
                if not callable(attr_value):
                    # Convert to JSON-serializable format
                    if isinstance(attr_value, (list, tuple, dict, str, int, float, bool)):
                        module_data[attr_name] = attr_value
                    elif attr_value is None:
                        module_data[attr_name] = None
                    else:
                        # Convert other types to string representation
                        module_data[attr_name] = str(attr_value)
            
            return module_data
            
        except Exception as e:
            self.logger.error(f"[SESSION_DATA] Failed to serialize module data: {e}")
            return {}
    
    def get_module_for_session(self, session_id: str):
        """Retrieve module for specific session"""
        try:
            from modules.simple_session_manager import session_manager
            session = session_manager.get_session(session_id)
            return session.get('log_module') if session else None
        except Exception as e:
            self.logger.error(f"[SESSION_DATA] Failed to get module for session {session_id}: {e}")
            return None
    
    def is_session_processed(self, session_id: str) -> bool:
        """Check if session has been processed and embedded"""
        return session_id in self.processed_sessions
    
    async def clear_session(self, session_id: str) -> bool:
        """
        Clear session data from both local storage and log expert
        
        Args:
            session_id: Session ID to clear
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Clear from local session manager
            from modules.simple_session_manager import session_manager
            if session_id in session_manager.sessions:
                if 'log_module' in session_manager.sessions[session_id]:
                    del session_manager.sessions[session_id]['log_module']
            
            # Remove from processed sessions
            self.processed_sessions.discard(session_id)
            
            # Notify log expert to clear session
            async with aiohttp.ClientSession() as session:
                async with session.delete(
                    f"{self.log_expert_url}/session/{session_id}",
                    timeout=10
                ) as response:
                    if response.status == 200:
                        self.logger.info(f"[SESSION_DATA] Cleared session {session_id}")
                        return True
                    else:
                        self.logger.warning(f"[SESSION_DATA] Failed to clear session {session_id} from log expert")
                        return False
                        
        except Exception as e:
            self.logger.error(f"[SESSION_DATA] Failed to clear session {session_id}: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get session data manager statistics"""
        return {
            "processed_sessions_count": len(self.processed_sessions),
            "processed_sessions": list(self.processed_sessions),
            "log_expert_url": self.log_expert_url
        }

# Global instance
session_data_manager = SessionDataManager() 