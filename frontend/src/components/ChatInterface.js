import React, { useState, useEffect, useRef, useCallback } from 'react';
import './ChatInterface.css';
import modelStatusService from '../services/modelStatusService';

// Clean implementation without hardcoded responses, properly handling API errors
const ChatInterface = ({ flightId, summary, onClose }) => {
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const [modelStatus, setModelStatus] = useState({ ready: true, loading: false, error: false });  // Will be updated by service
  // Removed unused pendingTasks state
  // Simplified chat without polling
  // Removed unused regenerating state
  const [isExpanded, setIsExpanded] = useState(false); // New state for expanded view
  
  const fetchChatHistory = useCallback(async () => {
    try {
      // Use flight_id for chat API
              const response = await fetch(`http://localhost:5000/api/chat/${flightId}/history`);
      
      if (response.ok) {
        const data = await response.json();
        if (data.messages && Array.isArray(data.messages)) {
          setMessages(data.messages);
        } else {
        }
      } else {
        console.warn('[ChatInterface] 📚 Chat history fetch failed:', response.status, response.statusText);
      }
    } catch (error) {
      console.error("[ChatInterface] 📚 Error fetching chat history:", error);
    }
  }, [flightId]);

  // Add keyboard shortcut for expanding/collapsing chat
  useEffect(() => {
    const handleKeyDown = (e) => {
      // Ctrl/Cmd + E to toggle expanded mode
      if ((e.ctrlKey || e.metaKey) && e.key === 'e') {
        e.preventDefault();
        setIsExpanded(!isExpanded);
      }
      // Escape to close expanded mode
      if (e.key === 'Escape' && isExpanded) {
        setIsExpanded(false);
      }
    };

    if (isExpanded) {
      document.addEventListener('keydown', handleKeyDown);
      return () => document.removeEventListener('keydown', handleKeyDown);
    }
  }, [isExpanded]);

  // Fetch existing chat history when component mounts
  useEffect(() => {
    if (flightId) {
      fetchChatHistory();
    }
  }, [flightId, fetchChatHistory]);
  
  // Scroll to bottom whenever messages change
  useEffect(() => {
    scrollToBottom();
  }, [messages]);
  
  // OPTIMIZATION: Use shared model status service instead of individual polling
  useEffect(() => {
    console.log('[ChatInterface] Subscribing to model status service');
    
    const unsubscribe = modelStatusService.subscribe((status) => {
      console.log('[ChatInterface] Model status updated:', status);
      setModelStatus(status);
    });
    
    // Cleanup subscription on unmount
    return () => {
      console.log('[ChatInterface] Unsubscribing from model status service');
      unsubscribe();
    };
  }, []);
  
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };
  
  const handleInputChange = (e) => {
    setInputText(e.target.value);
  };
  
  const sendMessage = async (message) => {
    console.log('[ChatInterface] sendMessage called with:', message);
    console.log('[ChatInterface] Flight ID:', flightId);
    
    setLoading(true);
    const userMessage = { 
      role: 'user', 
      content: message, 
      timestamp: new Date().toISOString(),
      id: Date.now()
    };
    
    console.log('[ChatInterface] Adding user message to state:', userMessage);
    setMessages(prev => [...prev, userMessage]);
    
    try {
      // Try streaming first, fallback to regular response
      await tryStreamingResponse(message);
      
    } catch (error) {
      console.error('[ChatInterface] Error in sendMessage:', error);
      
      const errorMessage = {
        role: 'assistant',
        content: 'I encountered an error processing your message. Please try again.',
        timestamp: new Date().toISOString(),
        id: Date.now() + 1,
        isError: true
      };
      
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };
  
  const tryStreamingResponse = async (message) => {
    console.log('[ChatInterface] 🔄 Attempting streaming response for:', message.substring(0, 50) + '...');
    
    try {
      const endpoint = `http://localhost:5000/api/chat/${flightId}/message/stream`;
      console.log(`[ChatInterface] 🔄 Using streaming endpoint: ${endpoint}`);
      
      const requestBody = { 
        message,
        flight_id: flightId || 'default'
      };
      
      const response = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestBody),
      });
      
      if (!response.ok) {
        throw new Error(`Streaming failed: ${response.status}`);
      }
      
      if (!response.body) {
        throw new Error('No response body for streaming');
      }
      
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      
      // Create initial streaming message
      const streamingMessage = {
        role: 'assistant',
        content: '',
        timestamp: new Date().toISOString(),
        id: Date.now() + 1,
        isStreaming: true
      };
      
      setMessages(prev => [...prev, streamingMessage]);
      
      let accumulatedContent = '';
      let buffer = '';
      let isProcessingStatus = false;
      
      while (true) {
        const { done, value } = await reader.read();
        
        if (done) {
          console.log('[ChatInterface] 🔄 Streaming completed');
          break;
        }
        
        const chunk = decoder.decode(value, { stream: true });
        buffer += chunk;
        
        // Process complete SSE messages (lines ending with \n\n)
        const lines = buffer.split('\n');
        buffer = lines.pop() || ''; // Keep incomplete line in buffer
        
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const jsonStr = line.substring(6); // Remove 'data: ' prefix
              const data = JSON.parse(jsonStr);
              
              console.log('[ChatInterface] 🔄 Received SSE data:', data);
              
              // Handle different types of chunks
              if (data.chunk) {
                const chunkText = data.chunk;
                const status = data.status;
                
                // Check if this is a status message or actual content
                if (status && ['processing', 'context_prep', 'consulting_tools', 'preparing_context', 'querying_expert', 'tools_complete', 'tools_partial', 'tools_failed', 'low_confidence', 'mcp_unavailable', 'fallback'].includes(status)) {
                  // This is a status message - show it temporarily
                  console.log('[ChatInterface] 🔄 Status message:', chunkText);
                  
                  // Update the streaming message with status
                  setMessages(prev => prev.map(msg => 
                    msg.id === streamingMessage.id 
                      ? { ...msg, content: chunkText, isStatus: true }
                      : msg
                  ));
                  
                  // Don't accumulate status messages in the final content
                  isProcessingStatus = true;
                } else if (status === 'streaming' || status === 'direct_technical' || status === 'partial_technical') {
                  // This is actual content - accumulate it
                  console.log('[ChatInterface] 🔄 Content chunk:', chunkText);
                  accumulatedContent += chunkText;
                  isProcessingStatus = false;
                  
                  // Update the streaming message with accumulated content
                  setMessages(prev => prev.map(msg => 
                    msg.id === streamingMessage.id 
                      ? { ...msg, content: accumulatedContent, isStatus: false }
                      : msg
                  ));
                } else {
                  // Default: treat as content
                  console.log('[ChatInterface] 🔄 Default content chunk:', chunkText);
                  accumulatedContent += chunkText;
                  isProcessingStatus = false;
                  
                  // Update the streaming message with accumulated content
                  setMessages(prev => prev.map(msg => 
                    msg.id === streamingMessage.id 
                      ? { ...msg, content: accumulatedContent, isStatus: false }
                      : msg
                  ));
                }
              }
              
              // Check if streaming is complete
              if (data.complete) {
                console.log('[ChatInterface] 🔄 Streaming marked as complete');
                break;
              }
            } catch (parseError) {
              console.warn('[ChatInterface] 🔄 Failed to parse SSE data:', line, parseError);
              // Continue processing other lines
            }
          }
        }
      }
      
      // Mark streaming as complete and ensure final content is set
      setMessages(prev => prev.map(msg => 
        msg.id === streamingMessage.id 
          ? { 
              ...msg, 
              isStreaming: false, 
              isStatus: false,
              content: accumulatedContent || msg.content // Use accumulated content or fallback to current content
            }
          : msg
      ));
      
    } catch (streamingError) {
      console.warn('[ChatInterface] 🔄 Streaming failed, falling back to regular response:', streamingError);
      // Fallback to regular response
      await tryRegularResponse(message);
    }
  };
  
  const tryRegularResponse = async (message) => {
    console.log('[ChatInterface] 💬 Sending message:', {
      message: message.substring(0, 100) + (message.length > 100 ? '...' : ''),
      flightId,
      messageLength: message.length
    });
    
    try {
      // OPTIMIZATION: Use primary endpoint only with proper error handling
      const endpoint = `http://localhost:5000/api/chat/${flightId}/message`;
      console.log(`[ChatInterface] 💬 Using primary endpoint: ${endpoint}`);
      
      const requestBody = { 
        message,
        flight_id: flightId || 'default'
      };
      console.log(`[ChatInterface] 💬 Request body:`, requestBody);
      
      const response = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestBody),
      });
      
      console.log(`[ChatInterface] 💬 Response status:`, response.status, response.statusText);
      
      if (response.ok) {
        const data = await response.json();
        console.log('[ChatInterface] 💬 Chat response data:', data);
        console.log('[ChatInterface] 💬 Response data keys:', Object.keys(data));
        
        // Handle different response formats
        let responseContent = '';
        if (data.response) {
          responseContent = data.response;
          console.log('[ChatInterface] 💬 Using data.response');
        } else if (data.message) {
          responseContent = data.message;
          console.log('[ChatInterface] 💬 Using data.message');
        } else if (data.content) {
          responseContent = data.content;
          console.log('[ChatInterface] 💬 Using data.content');
        } else if (data.result) {
          responseContent = data.result;
          console.log('[ChatInterface] 💬 Using data.result');
        } else {
          console.warn('[ChatInterface] 💬 Unexpected response format:', data);
          responseContent = JSON.stringify(data, null, 2);
        }
        
        console.log('[ChatInterface] 💬 Final response content length:', responseContent.length);
        
        const assistantMessage = {
          role: 'assistant',
          content: responseContent,
          timestamp: new Date().toISOString(),
          id: Date.now() + 1
        };
        
        console.log('[ChatInterface] Adding assistant message:', assistantMessage);
        setMessages(prev => {
          const newMessages = [...prev, assistantMessage];
          console.log('[ChatInterface] Updated messages array:', newMessages);
          return newMessages;
        });
      } else {
        // OPTIMIZATION: Improved error handling with specific error messages
        let errorMessage = 'Chat service unavailable';
        
        if (response.status === 404) {
          errorMessage = 'Flight session not found. Please try uploading your log file again.';
        } else if (response.status === 500) {
          errorMessage = 'Internal server error. Please try again later.';
        } else if (response.status === 400) {
          errorMessage = 'Invalid request. Please check your message and try again.';
        } else {
          errorMessage = `Chat service error (${response.status}). Please try again.`;
        }
        
        throw new Error(errorMessage);
      }
      
    } catch (error) {
      console.error('[ChatInterface] Regular chat error:', error);
      throw error;
    }
  };
  
  // Regenerate function removed for simplicity
  
  // Polling logic removed for simplicity
  
  const handleSubmit = (e) => {
    if (e) e.preventDefault();
    console.log('[ChatInterface] Submit triggered');
    console.log('[ChatInterface] Input text:', inputText);
    console.log('[ChatInterface] Loading state:', loading);
    console.log('[ChatInterface] Model status:', modelStatus);
    
    if (!inputText.trim() || loading || !modelStatus.ready) {
      console.log('[ChatInterface] Submit blocked - no text, loading, or model not ready');
      return;
    }
    
    console.log('[ChatInterface] Sending message:', inputText.trim());
    sendMessage(inputText.trim());
    setInputText('');
  };
  
  // Removed unused regenerateResponse function
  
  // Cleanup effect removed since no polling
  
  return (
    <div className={`chat-interface ${isExpanded ? 'expanded' : ''}`}>
      <div className="chat-header">
        <div className="header-left">
          <h3>Flight Analysis Assistant</h3>
          <div className="chat-status">
            <div className="status-dot"></div>
            AI Ready
          </div>
        </div>
        <div className="chat-controls">
          <button 
            className="expand-button" 
            onClick={() => setIsExpanded(!isExpanded)}
            title={isExpanded ? 'Collapse chat' : 'Expand chat'}
          >
            {isExpanded ? '⤢' : '⤡'}
          </button>
          {onClose && (
            <button className="close-chat-button" onClick={onClose}>
              ×
            </button>
          )}
        </div>
      </div>
      <div className="chat-messages">
        {messages.length === 0 && (
          <div className="welcome-message">
            <h3>Welcome to the Flight Log Chat!</h3>
            <p>I can help you analyze and understand your flight data. Ask me anything about your flight log.</p>
            <p>Try questions like:</p>
            <ul>
              <li>What issues were detected in my flight?</li>
              <li>What might be causing my GPS signal interference?</li>
              <li>How can I improve my drone's performance?</li>
              <li>Explain the battery usage during this flight</li>
              <li>What was the maximum altitude reached?</li>
            </ul>
          </div>
        )}
        
        {messages.map((message, index) => {
          console.log('[ChatInterface] Rendering message:', message);
          return (
            <div 
              key={message.id || index} 
              className={`message ${message.role === 'user' || message.sender === 'user' ? 'user-message' : 'assistant-message'} ${message.isStreaming ? 'streaming' : ''} ${message.isStatus ? 'status-message' : ''}`}
            >
              <div className="message-content">
                {message.isStatus ? (
                  <div className="status-content">
                    <span className="status-icon">⏳</span>
                    {message.content}
                  </div>
                ) : (
                  message.content
                )}
                {message.isStreaming && !message.isStatus && <span className="streaming-indicator">▋</span>}
              </div>
              <div className="message-timestamp">
                {message.timestamp ? new Date(message.timestamp).toLocaleTimeString() : new Date().toLocaleTimeString()}
              </div>
            </div>
          );
        })}
        
        {loading && (
          <div className="message assistant-message">
            <div className="message-content typing-indicator">
              <span></span>
              <span></span>
              <span></span>
            </div>
          </div>
        )}
        
        <div ref={messagesEndRef} />
      </div>
      
      {!modelStatus.ready && (
        <div className="model-loading-banner">
          <div className="loading-spinner"></div>
          <p>
            {modelStatus.loading 
              ? "AI model is still loading. Some features will be available once loading completes."
              : modelStatus.error 
                ? "AI model encountered an error. Please try again later."
                : "AI model is not available."
            }
          </p>
        </div>
      )}
      
      <div className="chat-input">
        <textarea
          value={inputText}
          onChange={handleInputChange}
          placeholder={modelStatus.ready ? "Ask a question about your flight data..." : "AI model is loading..."}
          disabled={!modelStatus.ready || loading}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault();
              handleSubmit(e);
            }
          }}
          rows="3"
          className="chat-textarea"
        />
        <button 
          type="submit" 
          disabled={!modelStatus.ready || loading || !inputText.trim()}
          className="send-button"
        >
          {loading ? 'Sending...' : 'Send'}
        </button>
      </div>
    </div>
  );
};

export default ChatInterface; 
