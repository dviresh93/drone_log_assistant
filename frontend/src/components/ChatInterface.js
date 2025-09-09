import React, { useState, useEffect, useRef, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import './ChatInterface.css';
import modelStatusService from '../services/modelStatusService';

// Clean implementation without hardcoded responses, properly handling API errors
const ChatInterface = ({ flightId, summary, onClose, isExpanded, onExpandToggle }) => {
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const [modelStatus, setModelStatus] = useState({ ready: true, loading: false, error: false });  // Will be updated by service
  // Removed unused pendingTasks state
  // Simplified chat without polling
  // Removed unused regenerating state
  // Removed isExpanded state - now controlled by parent
  
  // Chat history fetch removed - endpoint not implemented in backend
  // Chat starts fresh for each session

  // Add keyboard shortcut for expanding/collapsing chat
  useEffect(() => {
    const handleKeyDown = (e) => {
      // Ctrl/Cmd + E to toggle expanded mode
      if ((e.ctrlKey || e.metaKey) && e.key === 'e') {
        e.preventDefault();
        onExpandToggle && onExpandToggle();
      }
      // Escape to close expanded mode
      if (e.key === 'Escape' && isExpanded) {
        onExpandToggle && onExpandToggle();
      }
    };

    if (isExpanded) {
      document.addEventListener('keydown', handleKeyDown);
      return () => document.removeEventListener('keydown', handleKeyDown);
    }
  }, [isExpanded, onExpandToggle]);

  // Chat history removed - starts fresh each session
  
  // Scroll to bottom whenever messages change
  useEffect(() => {
    scrollToBottom();
  }, [messages]);
  
  // OPTIMIZATION: Use shared model status service instead of individual polling
  useEffect(() => {
    
    const unsubscribe = modelStatusService.subscribe((status) => {
      setModelStatus(status);
    });
    
    // Cleanup subscription on unmount
    return () => {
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
    
    setLoading(true);
    const userMessage = { 
      role: 'user', 
      content: message, 
      timestamp: new Date().toISOString(),
      id: Date.now()
    };
    
    setMessages(prev => [...prev, userMessage]);
    
    try {
      // Try streaming first, fallback to regular response
      await tryStreamingResponse(message);
      
    } catch (error) {
      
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
    
    try {
      const endpoint = `http://localhost:5000/api/chat/${flightId}/message/stream`;
      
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
              
              
              // Handle different types of chunks
              if (data.chunk) {
                const chunkText = data.chunk;
                const status = data.status;
                
                // Check if this is a status message or actual content
                if (status && ['processing', 'context_prep', 'consulting_tools', 'preparing_context', 'querying_expert', 'tools_complete', 'tools_partial', 'tools_failed', 'low_confidence', 'mcp_unavailable', 'fallback'].includes(status)) {
                  // This is a status message - show it temporarily
                  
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
                  accumulatedContent += chunkText;
                  
                  // Update the streaming message with accumulated content
                  setMessages(prev => prev.map(msg => 
                    msg.id === streamingMessage.id 
                      ? { ...msg, content: accumulatedContent, isStatus: false }
                      : msg
                  ));
                } else {
                  // Default: treat as content (often final complete response)
                  // For status 'success' or other final states, use the full chunk as the complete response
                  if (status === 'success' || data.complete) {
                    // Final complete message - use chunk directly
                    setMessages(prev => prev.map(msg => 
                      msg.id === streamingMessage.id 
                        ? { ...msg, content: chunkText, isStatus: false }
                        : msg
                    ));
                  } else {
                    // Incremental content - accumulate it
                    accumulatedContent += chunkText;
                    setMessages(prev => prev.map(msg => 
                      msg.id === streamingMessage.id 
                        ? { ...msg, content: accumulatedContent, isStatus: false }
                        : msg
                    ));
                  }
                }
              }
              
              // Check if streaming is complete
              if (data.complete) {
                break;
              }
            } catch (parseError) {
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
      // Fallback to regular response
      await tryRegularResponse(message);
    }
  };
  
  const tryRegularResponse = async (message) => {
    
    try {
      // OPTIMIZATION: Use primary endpoint only with proper error handling
      const endpoint = `http://localhost:5000/api/chat/${flightId}/message`;
      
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
      
      
      if (response.ok) {
        const data = await response.json();
        
        // Handle different response formats
        let responseContent = '';
        if (data.response) {
          responseContent = data.response;
        } else if (data.message) {
          responseContent = data.message;
        } else if (data.content) {
          responseContent = data.content;
        } else if (data.result) {
          responseContent = data.result;
        } else {
          responseContent = JSON.stringify(data, null, 2);
        }
        
        
        const assistantMessage = {
          role: 'assistant',
          content: responseContent,
          timestamp: new Date().toISOString(),
          id: Date.now() + 1
        };
        
        setMessages(prev => {
          const newMessages = [...prev, assistantMessage];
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
      throw error;
    }
  };
  
  // Regenerate function removed for simplicity
  
  // Polling logic removed for simplicity
  
  const handleSubmit = (e) => {
    if (e) e.preventDefault();
    
    if (!inputText.trim() || loading || !modelStatus.ready) {
      return;
    }
    
    sendMessage(inputText.trim());
    setInputText('');
  };
  
  // Removed unused regenerateResponse function
  
  // Cleanup effect removed since no polling
  
  return (
    <div className={`chat-interface ${isExpanded ? 'expanded' : ''}`}>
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
                  message.role === 'user' || message.sender === 'user' ? (
                    message.content
                  ) : (
                    <ReactMarkdown
                      components={{
                        p: ({ children }) => <p style={{ margin: '8px 0', lineHeight: '1.6' }}>{children}</p>,
                        li: ({ children, index, ...props }) => {
                          // Debug log for list items
                          console.log('List item:', children, props);
                          return <li style={{ margin: '6px 0', lineHeight: '1.6', display: 'list-item' }}>{children}</li>;
                        },
                        ol: ({ children, ...props }) => {
                          console.log('Ordered list:', children, props);
                          return <ol style={{ margin: '12px 0', paddingLeft: '24px', listStyleType: 'decimal', listStylePosition: 'outside' }}>{children}</ol>;
                        },
                        ul: ({ children }) => <ul style={{ margin: '12px 0', paddingLeft: '24px', listStyleType: 'disc' }}>{children}</ul>
                      }}
                    >
                      {message.content}
                    </ReactMarkdown>
                  )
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
