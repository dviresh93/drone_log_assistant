import React, { useState, useEffect, useCallback, useRef } from 'react';
import './ChatInterface.css';

// Clean implementation without hardcoded responses, properly handling API errors
const ChatInterface = React.memo(({ flightId, isVisible }) => {
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [apiAvailable, setApiAvailable] = useState(true);
  const messagesEndRef = useRef(null);
  
  // Fetch chat history when flightId changes
  const fetchChatHistory = useCallback(async () => {
    if (!flightId) return;
    
    try {
      setLoading(true);
      const response = await fetch(`/api/chat/${flightId}/history`);
      
      if (response.ok) {
        const data = await response.json();
        setMessages(data.messages || []);
        setApiAvailable(true);
      } else {
        console.log(`Chat API endpoint not available: ${response.status}`);
        setApiAvailable(false);
        
        // Minimal fallback with a simple welcome message
        setMessages([{
          id: 'system-welcome',
          role: 'system',
          content: 'Welcome to the drone log assistant! How can I help you analyze this flight log?',
          timestamp: new Date().toISOString()
        }]);
      }
    } catch (error) {
      console.error("Error fetching chat history:", error);
      setApiAvailable(false);
      setMessages([{
        id: 'system-welcome',
        role: 'system',
        content: 'Welcome to the drone log assistant! How can I help you analyze this flight log?',
        timestamp: new Date().toISOString()
      }]);
    } finally {
      setLoading(false);
    }
  }, [flightId]);
  
  // Load chat history when component mounts or flightId changes
  useEffect(() => {
    if (isVisible) {
      fetchChatHistory();
    }
  }, [fetchChatHistory, isVisible]);
  
  // Scroll to bottom when messages change
  useEffect(() => {
    if (messagesEndRef.current && isVisible) {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isVisible]);
  
  // Handle Enter key press correctly
  const handleKeyDown = useCallback((e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (inputMessage.trim() && !loading) {
        handleSendMessage();
      }
    }
  }, [inputMessage, loading]);
  
  // Send message to backend
  const handleSendMessage = useCallback(() => {
    if (!inputMessage.trim() || loading) return;
    
    const userMessage = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: inputMessage,
      timestamp: new Date().toISOString()
    };
    
    // Add user message immediately
    setMessages(prevMessages => [...prevMessages, userMessage]);
    
    // Store message before clearing input
    const messageToSend = inputMessage;
    setInputMessage('');
    setLoading(true);
    
    // Send to backend API
    (async () => {
      try {
        if (!apiAvailable) {
          // If API is known to be unavailable, don't attempt the call
          throw new Error("Chat API is not available");
        }
        
        const response = await fetch(`/api/chat/${flightId}/message`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ 
            message: messageToSend,
            flight_id: flightId
          })
        });
        
        if (!response.ok) {
          setApiAvailable(false);
          throw new Error(`Server responded with status: ${response.status}`);
        }
        
        const data = await response.json();
        setApiAvailable(true);
        
        // Add response from backend
        const assistantMessage = {
          id: `assistant-${Date.now()}`,
          role: 'assistant',
          content: data.response || "Sorry, I couldn't generate a response.",
          timestamp: new Date().toISOString()
        };
        
        setMessages(prevMessages => [...prevMessages, assistantMessage]);
      } catch (error) {
        console.error("Error sending message:", error);
        
        // Generate a friendly response when API is unavailable
        const errorMessage = {
          id: `assistant-${Date.now()}`,
          role: 'assistant',
          content: "I'm sorry, I'm unable to process your request right now. The chat service appears to be offline. Your flight data analysis is still available in the Summary tab.",
          timestamp: new Date().toISOString()
        };
        
        setMessages(prevMessages => [...prevMessages, errorMessage]);
      } finally {
        setLoading(false);
      }
    })();
  }, [flightId, inputMessage, loading, apiAvailable]);
  
  // Format timestamp helper
  const formatTime = useCallback((timestamp) => {
    try {
      return new Date(timestamp).toLocaleTimeString([], { 
        hour: '2-digit', 
        minute: '2-digit', 
        second: '2-digit' 
      });
    } catch (e) {
      return '';
    }
  }, []);
  
  // Don't render when not visible
  if (!isVisible) {
    return null;
  }
  
  return (
    <div className="chat-interface">
      {!apiAvailable && (
        <div className="api-status-banner">
          Chat service is currently offline. Some features may be limited.
        </div>
      )}
      <div className="chat-messages">
        {messages.length === 0 ? (
          <div className="empty-chat-message">
            No messages yet. Ask a question about your flight data!
          </div>
        ) : (
          messages.map(msg => (
            <div 
              key={msg.id || `msg-${msg.timestamp}`} 
              className={`message ${msg.role}`}
            >
              <div className="message-content">{msg.content}</div>
              <div className="message-timestamp">{formatTime(msg.timestamp)}</div>
            </div>
          ))
        )}
        {loading && (
          <div className="message assistant loading">
            <div className="typing-indicator">
              <span></span><span></span><span></span>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>
      
      <div className="chat-input-container">
        <textarea
          className="chat-input"
          value={inputMessage}
          onChange={(e) => setInputMessage(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask a question about your flight data..."
          disabled={loading}
        />
        <button 
          className="send-button"
          onClick={handleSendMessage}
          disabled={!inputMessage.trim() || loading}
        >
          {loading ? '...' : 'Send'}
        </button>
      </div>
    </div>
  );
});

export default ChatInterface; 
