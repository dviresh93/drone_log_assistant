import React, { useState, useEffect, useRef, useCallback } from 'react';
import './ChatInterface.css';

// Clean implementation without hardcoded responses, properly handling API errors
const ChatInterface = ({ flightId, summary, onClose }) => {
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const [modelReady, setModelReady] = useState(true);  // Optimistically assume it's ready
  // Removed unused pendingTasks state
  // Simplified chat without polling
  const [regenerating, setRegenerating] = useState(false);
  
  const fetchChatHistory = useCallback(async () => {
    try {
      const response = await fetch(`/api/chat/${flightId}/history`);
      if (response.ok) {
        const data = await response.json();
        if (data.messages && Array.isArray(data.messages)) {
          setMessages(data.messages);
        }
      }
    } catch (error) {
      console.error("Error fetching chat history:", error);
    }
  }, [flightId]);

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
  
  // Add this effect to check model status
  useEffect(() => {
    const checkModelStatus = async () => {
      try {
        const response = await fetch('/model_status');
        if (response.ok) {
          const data = await response.json();
          setModelReady(data.status === 'ready');
          
          // If model is still loading, check again in 10 seconds
          if (data.status !== 'ready') {
            setTimeout(checkModelStatus, 10000);
          }
        }
      } catch (error) {
        console.error('Error checking model status:', error);
      }
    };
    
    checkModelStatus();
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
      // Try streaming first, then fall back to regular chat
      const streamingSuccess = await tryStreamingResponse(message);
      if (!streamingSuccess) {
        await tryRegularResponse(message);
      }
      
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
    try {
      console.log('[ChatInterface] Trying streaming response...');
      
      const streamEndpoint = `/api/chat/${flightId}/stream`;
      
      const response = await fetch(streamEndpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ message }),
      });
      
      if (!response.ok) {
        console.log('[ChatInterface] Streaming endpoint failed:', response.status);
        return false;
      }
      
      console.log('[ChatInterface] Streaming response started');
      
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      
      let streamingMessage = {
        role: 'assistant',
        content: '',
        timestamp: new Date().toISOString(),
        id: Date.now() + 1,
        isStreaming: true
      };
      
      // Add the streaming message to state
      setMessages(prev => [...prev, streamingMessage]);
      
      let buffer = '';
      let messageIndex = -1;
      
      while (true) {
        const { done, value } = await reader.read();
        
        if (done) {
          console.log('[ChatInterface] Streaming completed');
          break;
        }
        
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';
        
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6));
              console.log('[ChatInterface] Received streaming data:', data);
              
              if (data.error) {
                console.error('[ChatInterface] Streaming error:', data.message);
                return false;
              }
              
              if (data.chunk) {
                // Update the streaming message content
                setMessages(prev => {
                  const newMessages = [...prev];
                  if (messageIndex === -1) {
                    messageIndex = newMessages.length - 1;
                  }
                  
                  if (newMessages[messageIndex]) {
                    newMessages[messageIndex] = {
                      ...newMessages[messageIndex],
                      content: newMessages[messageIndex].content + data.chunk,
                      isStreaming: !data.complete
                    };
                  }
                  
                  return newMessages;
                });
              }
              
              if (data.complete || data.type === 'complete') {
                console.log('[ChatInterface] Streaming response completed');
                // Mark message as complete
                setMessages(prev => {
                  const newMessages = [...prev];
                  if (messageIndex !== -1 && newMessages[messageIndex]) {
                    newMessages[messageIndex] = {
                      ...newMessages[messageIndex],
                      isStreaming: false
                    };
                  }
                  return newMessages;
                });
                break;
              }
              
            } catch (parseError) {
              console.error('[ChatInterface] Error parsing streaming data:', parseError);
            }
          }
        }
      }
      
      return true;
      
    } catch (error) {
      console.error('[ChatInterface] Streaming error:', error);
      return false;
    }
  };
  
  const tryRegularResponse = async (message) => {
    try {
      // Try multiple possible endpoints
      const endpoints = [
        `/api/chat/${flightId}/message`,
        `/chat/${flightId}`,
        `/chat`,
        `/api/chat`
      ];
      
      let response = null;
      let lastError = null;
      
      for (const endpoint of endpoints) {
        try {
          console.log(`[ChatInterface] Trying endpoint: ${endpoint}`);
          
          response = await fetch(endpoint, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify({ 
              message,
              user_input: message,
              flight_id: flightId || 'default'
            }),
          });
          
          if (response.ok) {
            console.log(`[ChatInterface] Success with endpoint: ${endpoint}`);
            break;
          } else {
            response = null;
          }
        } catch (error) {
          lastError = error;
          response = null;
        }
      }
      
      if (response && response.ok) {
        const data = await response.json();
        console.log('[ChatInterface] Chat response data:', data);
        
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
          responseContent = 'I received your message but got an unexpected response format.';
        }
        
        const assistantMessage = {
          role: 'assistant',
          content: responseContent,
          timestamp: new Date().toISOString(),
          id: Date.now() + 1
        };
        
        setMessages(prev => [...prev, assistantMessage]);
      } else {
        throw new Error(lastError?.message || 'All chat endpoints failed');
      }
      
    } catch (error) {
      console.error('[ChatInterface] Regular chat error:', error);
      throw error;
    }
  };
  
  // Regenerate function removed for simplicity
  
  // Polling logic removed for simplicity
  
  const handleSubmit = (e) => {
    e.preventDefault();
    console.log('[ChatInterface] Form submitted');
    console.log('[ChatInterface] Input text:', inputText);
    console.log('[ChatInterface] Loading state:', loading);
    console.log('[ChatInterface] Model ready:', modelReady);
    
    if (!inputText.trim() || loading) {
      console.log('[ChatInterface] Submit blocked - no text or loading');
      return;
    }
    
    console.log('[ChatInterface] Sending message:', inputText.trim());
    sendMessage(inputText.trim());
    setInputText('');
  };
  
  // Removed unused regenerateResponse function
  
  // Cleanup effect removed since no polling
  
  return (
    <div className="chat-interface">
      <div className="chat-header">
        <h3>Flight Log Chat</h3>
        {onClose && (
          <button className="close-chat-button" onClick={onClose}>
            ×
          </button>
        )}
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
        
        {messages.map((message, index) => (
          <div 
            key={message.id || index} 
            className={`message ${message.role === 'user' || message.sender === 'user' ? 'user-message' : 'assistant-message'} ${message.isStreaming ? 'streaming' : ''}`}
          >
            <div className={`message-content ${message.isStreaming ? 'streaming' : ''}`}>
              {message.content}
            </div>
            <div className="message-timestamp">
              {message.timestamp ? new Date(message.timestamp).toLocaleTimeString() : new Date().toLocaleTimeString()}
              {message.isStreaming && <span className="streaming-indicator"> ● streaming</span>}
            </div>
          </div>
        ))}
        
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
      
      {!modelReady && (
        <div className="model-loading-banner">
          <div className="loading-spinner"></div>
          <p>AI model is still loading. Some features will be available once loading completes.</p>
        </div>
      )}
      
      <form className="chat-input-form" onSubmit={handleSubmit}>
        <input
          type="text"
          value={inputText}
          onChange={handleInputChange}
          placeholder={modelReady ? "Ask a question about your flight data..." : "AI model is loading..."}
          disabled={!modelReady || loading}
          className="chat-input"
        />
        <button 
          type="submit" 
          disabled={!modelReady || loading || !inputText.trim()} 
          className="chat-send-button"
        >
          {loading ? "Sending..." : "Send"}
        </button>
      </form>
    </div>
  );
};

export default ChatInterface; 
