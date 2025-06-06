import React, { useState, useEffect, useRef } from 'react';
import './ChatInterface.css';

// Clean implementation without hardcoded responses, properly handling API errors
const ChatInterface = ({ flightId, summary, onClose }) => {
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const [modelReady, setModelReady] = useState(true);  // Optimistically assume it's ready
  const [pendingTasks, setPendingTasks] = useState({});
  const [pollingIntervals, setPollingIntervals] = useState({});
  const [regenerating, setRegenerating] = useState(false);
  
  // Fetch existing chat history when component mounts
  useEffect(() => {
    if (flightId) {
      fetchChatHistory();
    }
  }, [flightId]);
  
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
  
  const fetchChatHistory = async () => {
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
  };
  
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };
  
  const handleInputChange = (e) => {
    setInputText(e.target.value);
  };
  
  const sendMessageAsync = async (message) => {
    setLoading(true);
    setMessages([...messages, { role: 'user', content: message }]);
    
    try {
      // Send the message to the async endpoint
      const response = await fetch(`/api/chat/${flightId}/message/async`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ message }),
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      const taskId = data.task_id;
      
      // Add the task to pending tasks
      setPendingTasks(prev => ({
        ...prev,
        [taskId]: { type: 'message', startTime: new Date() }
      }));
      
      // Start polling for the task status
      startPollingTaskStatus(taskId, 'message');
      
    } catch (error) {
      console.error('Error sending message:', error);
      setMessages([
        ...messages,
        { role: 'user', content: message },
        { role: 'assistant', content: 'Error: Failed to send message. Please try again.' },
      ]);
      setLoading(false);
    }
  };
  
  const regenerateResponseAsync = async () => {
    setRegenerating(true);
    
    try {
      // Send the regenerate request to the async endpoint
      const response = await fetch(`/api/regenerate/${flightId}/async`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      const taskId = data.task_id;
      
      // Add the task to pending tasks
      setPendingTasks(prev => ({
        ...prev,
        [taskId]: { type: 'regenerate', startTime: new Date() }
      }));
      
      // Start polling for the task status
      startPollingTaskStatus(taskId, 'regenerate');
      
    } catch (error) {
      console.error('Error regenerating response:', error);
      setRegenerating(false);
    }
  };
  
  const startPollingTaskStatus = (taskId, type) => {
    // Clear any existing interval for this task
    if (pollingIntervals[taskId]) {
      clearInterval(pollingIntervals[taskId]);
    }
    
    // Create a new interval
    const intervalId = setInterval(async () => {
      try {
        let endpoint;
        if (type === 'message') {
          endpoint = `/api/chat/${flightId}/message/status/${taskId}`;
        } else {
          endpoint = `/api/regenerate/${flightId}/status/${taskId}`;
        }
        
        const response = await fetch(endpoint);
        
        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        // If the task is completed or failed, stop polling
        if (data.status === 'completed' || data.status === 'failed') {
          clearInterval(pollingIntervals[taskId]);
          setPollingIntervals(prev => {
            const newIntervals = { ...prev };
            delete newIntervals[taskId];
            return newIntervals;
          });
          
          // Remove from pending tasks
          setPendingTasks(prev => {
            const newTasks = { ...prev };
            delete newTasks[taskId];
            return newTasks;
          });
          
          // Update UI based on task type
          if (type === 'message') {
            setLoading(false);
            if (data.status === 'completed') {
              setMessages(data.chat_history);
            } else {
              setMessages([
                ...messages,
                { role: 'assistant', content: 'Error: Failed to generate response. Please try again.' },
              ]);
            }
          } else {
            setRegenerating(false);
            if (data.status === 'completed') {
              setMessages(data.chat_history);
            }
          }
        }
      } catch (error) {
        console.error('Error polling task status:', error);
        
        // Stop polling on error
        clearInterval(pollingIntervals[taskId]);
        setPollingIntervals(prev => {
          const newIntervals = { ...prev };
          delete newIntervals[taskId];
          return newIntervals;
        });
        
        // Remove from pending tasks
        setPendingTasks(prev => {
          const newTasks = { ...prev };
          delete newTasks[taskId];
          return newTasks;
        });
        
        // Update UI based on task type
        if (type === 'message') {
          setLoading(false);
          setMessages([
            ...messages,
            { role: 'assistant', content: 'Error: Failed to generate response. Please try again.' },
          ]);
        } else {
          setRegenerating(false);
        }
      }
    }, 1000); // Poll every second
    
    // Save the interval ID
    setPollingIntervals(prev => ({
      ...prev,
      [taskId]: intervalId
    }));
  };
  
  const handleSubmit = (e) => {
    e.preventDefault();
    if (!inputText.trim() || loading) return;
    
    sendMessageAsync(inputText.trim());
    setInputText('');
  };
  
  const regenerateResponse = () => {
    if (regenerating) return;
    regenerateResponseAsync();
  };
  
  // Clean up intervals on component unmount
  useEffect(() => {
    return () => {
      // Clear all polling intervals
      Object.values(pollingIntervals).forEach(intervalId => {
        clearInterval(intervalId);
      });
    };
  }, [pollingIntervals]);
  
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
        
        {messages.map(message => (
          <div 
            key={message.id} 
            className={`message ${message.sender === 'user' ? 'user-message' : 'assistant-message'}`}
          >
            <div className="message-content">
              {message.content}
            </div>
            <div className="message-timestamp">
              {new Date(message.timestamp).toLocaleTimeString()}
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
