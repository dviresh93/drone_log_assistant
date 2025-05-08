import logging
import json
import os
import time
from typing import Dict, List, Optional, Union, Tuple
from datetime import datetime

from modules.llm.summarize_ai_agent import SummarizeUlogAgent

logger = logging.getLogger(__name__)

class ChatHandler:
    def __init__(self, base_log_parser_module=None):
        """
        Initialize the ChatHandler for the AI chat feature.
        
        Args:
            base_log_parser_module: The base log parser module used for accessing flight data
        """
        self.base_log_parser_module = base_log_parser_module
        self.chat_history_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "chat_history")
        
        # Create chat history directory if it doesn't exist
        if not os.path.exists(self.chat_history_dir):
            os.makedirs(self.chat_history_dir)
        
        # Initialize LLM agent if base module is provided
        if self.base_log_parser_module:
            from modules.llm.summarize_ai_agent import SummarizeUlogAgent
            self.llm_agent = SummarizeUlogAgent(self.base_log_parser_module)
        else:
            self.llm_agent = None
    
    def get_chat_history(self, flight_id: str, page: int = 1, limit: int = 50) -> Tuple[List[Dict], bool]:
        """
        Get chat history for a specific flight with pagination.
        
        Args:
            flight_id: Unique identifier for the flight
            page: Page number to retrieve (1-based)
            limit: Maximum number of messages per page
            
        Returns:
            Tuple containing (list of chat messages, boolean indicating if more history exists)
        """
        try:
            chat_file = self._get_chat_file_path(flight_id)
            
            if not os.path.exists(chat_file):
                logger.info(f"No chat history found for flight {flight_id}")
                return [], False
                
            with open(chat_file, 'r') as f:
                chat_data = json.load(f)
                messages = chat_data.get('messages', [])
                
                # Calculate pagination
                total_messages = len(messages)
                start_idx = max(0, total_messages - (page * limit))
                end_idx = max(0, total_messages - ((page - 1) * limit))
                
                # Return the messages for the requested page in reverse order
                page_messages = messages[start_idx:end_idx]
                # Reverse back to chronological order
                page_messages.reverse()
                
                # Check if there are more messages that can be loaded
                has_more = start_idx > 0
                
                return page_messages, has_more
                
        except Exception as e:
            logger.error(f"Error retrieving chat history for flight {flight_id}: {str(e)}")
            return [], False
    
    def add_message(self, flight_id: str, message: str) -> Dict:
        """
        Add a user message and generate an AI response.
        
        Args:
            flight_id: Unique identifier for the flight
            message: User message content
            
        Returns:
            Dict with the AI response
        """
        try:
            # Load existing chat history
            chat_history, _ = self.get_chat_history(flight_id, page=1, limit=1000)
            
            # Add user message to history
            timestamp = datetime.now().isoformat()
            user_message = {
                "id": f"user-{int(time.time() * 1000)}",
                "sender": "user",
                "content": message,
                "timestamp": timestamp
            }
            
            # Generate AI response
            ai_response = self._generate_ai_response(flight_id, message, chat_history)
            
            # Add AI response
            assistant_message = {
                "id": f"assistant-{int(time.time() * 1000)}",
                "sender": "assistant",
                "content": ai_response,
                "timestamp": datetime.now().isoformat()
            }
            
            # Add both messages to history and save
            full_history = self._get_full_history(flight_id)
            full_history.append(user_message)
            full_history.append(assistant_message)
            
            # Save updated chat history
            self._save_chat_history(flight_id, full_history)
            
            return {"response": ai_response}
            
        except Exception as e:
            logger.error(f"Error processing chat message for flight {flight_id}: {str(e)}", exc_info=True)
            return {"error": str(e), "response": "Sorry, I encountered an error processing your message."}
    
    def _generate_ai_response(self, flight_id: str, message: str, chat_history: List[Dict]) -> str:
        """
        Generate an AI response based on the user message and chat history.
        
        Args:
            flight_id: Unique identifier for the flight
            message: User message content
            chat_history: List of previous chat messages
            
        Returns:
            AI response text
        """
        try:
            # Format previous messages for context
            formatted_history = self._format_chat_history_for_prompt(chat_history)
            
            # Get log summary for context
            log_summary = self._get_log_summary_for_context()
            
            # Create prompt for the AI
            prompt = f"""
            You are an expert flight log analysis assistant for drone or aircraft logs.
            
            Here's a summary of the flight data being discussed:
            {log_summary}
            
            Previous conversation:
            {formatted_history}
            
            The user's current question is: {message}
            
            Provide a helpful, accurate and concise response based on the flight data.
            Always be factual and refer to specific data points when available.
            If you're unsure about something, acknowledge that you don't have enough information rather than making something up.
            """
            
            # Call the LLM for a response
            llm_agent = self._get_llm_agent()
            
            # Use the improved LLM call method
            response = llm_agent._improved_llm_call(prompt)
            
            if not response:
                return "I'm sorry, I couldn't generate a response at this time. Please try again."
                
            return response
            
        except Exception as e:
            logger.error(f"Error generating AI response: {str(e)}", exc_info=True)
            return "I'm sorry, I encountered an error while processing your question. Please try again later."
    
    def _get_log_summary_for_context(self) -> str:
        """
        Get a brief summary of the current log file for context.
        
        Returns:
            Brief summary of the log data
        """
        try:
            # Try to get a summary from the base module
            if self.base_log_parser_module:
                # Extract key metrics if available
                summary_parts = []
                
                if hasattr(self.base_log_parser_module, 'flight_time_sec'):
                    flight_time = self.base_log_parser_module.flight_time_sec
                    summary_parts.append(f"Flight duration: {flight_time} seconds")
                
                if hasattr(self.base_log_parser_module, 'drone_type'):
                    drone_type = self.base_log_parser_module.drone_type
                    summary_parts.append(f"Drone type: {drone_type}")
                
                if hasattr(self.base_log_parser_module, 'firmware_version'):
                    firmware = self.base_log_parser_module.firmware_version
                    summary_parts.append(f"Firmware version: {firmware}")
                
                # Get any issues detected
                issues = []
                if hasattr(self.base_log_parser_module, 'get_all_issues'):
                    issues = self.base_log_parser_module.get_all_issues()
                
                if issues:
                    summary_parts.append("Issues detected:")
                    for issue in issues[:5]:  # Limit to first 5 issues
                        summary_parts.append(f"- {issue}")
                    
                    if len(issues) > 5:
                        summary_parts.append(f"- Plus {len(issues) - 5} more issues")
                
                if summary_parts:
                    return "\n".join(summary_parts)
            
            # Fallback if we can't get specific info
            return "The current flight log is being analyzed. Specific details are not available."
            
        except Exception as e:
            logger.error(f"Error creating log summary for context: {str(e)}")
            return "Flight log data available but details could not be extracted."
    
    def _format_chat_history_for_prompt(self, chat_history: List[Dict]) -> str:
        """
        Format chat history into a string for the AI prompt.
        
        Args:
            chat_history: List of chat messages
            
        Returns:
            Formatted chat history string
        """
        # Limit to the last 10 messages to avoid context length issues
        recent_history = chat_history[-10:] if len(chat_history) > 10 else chat_history
        
        formatted = ""
        for msg in recent_history:
            role = "User" if msg["sender"] == "user" else "Assistant"
            formatted += f"{role}: {msg['content']}\n\n"
            
        return formatted
    
    def _get_chat_file_path(self, flight_id: str) -> str:
        """
        Get the file path for storing chat history.
        
        Args:
            flight_id: Unique identifier for the flight
            
        Returns:
            Path to the chat history file
        """
        # Sanitize flight_id to ensure it's safe for filenames
        safe_id = "".join(c for c in flight_id if c.isalnum() or c in "-_")
        return os.path.join(self.chat_history_dir, f"chat_{safe_id}.json")
    
    def _get_full_history(self, flight_id: str) -> List[Dict]:
        """
        Get the complete chat history without pagination.
        
        Args:
            flight_id: Unique identifier for the flight
            
        Returns:
            Complete list of chat messages
        """
        chat_file = self._get_chat_file_path(flight_id)
        
        if not os.path.exists(chat_file):
            return []
            
        with open(chat_file, 'r') as f:
            chat_data = json.load(f)
            return chat_data.get('messages', [])
    
    def _save_chat_history(self, flight_id: str, messages: List[Dict]) -> None:
        """
        Save chat history to disk.
        
        Args:
            flight_id: Unique identifier for the flight
            messages: List of chat messages to save
        """
        try:
            chat_file = self._get_chat_file_path(flight_id)
            
            chat_data = {
                "flight_id": flight_id,
                "messages": messages,
                "last_updated": datetime.now().isoformat()
            }
            
            with open(chat_file, 'w') as f:
                json.dump(chat_data, f, indent=2)
                
            logger.info(f"Saved chat history for flight {flight_id}")
            
        except Exception as e:
            logger.error(f"Error saving chat history for flight {flight_id}: {str(e)}", exc_info=True)
    
    def _get_llm_agent(self):
        """
        Get or create the LLM agent instance.
        
        Returns:
            SummarizeUlogAgent instance
        """
        if not self.llm_agent and self.base_log_parser_module:
            from modules.llm.summarize_ai_agent import SummarizeUlogAgent
            self.llm_agent = SummarizeUlogAgent(self.base_log_parser_module)
        
        if not self.llm_agent:
            raise ValueError("LLM agent not initialized. Missing base_log_parser_module.")
        
        return self.llm_agent