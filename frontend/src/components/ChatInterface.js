import React, { useState, useEffect, useRef } from 'react';
import './ChatInterface.css';

// Clean implementation without hardcoded responses, properly handling API errors
const ChatInterface = ({ flightId, summary }) => {
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);
  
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
  
  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!inputText.trim()) return;
    
    // Add user message to the UI immediately
    const userMessage = {
      id: Date.now().toString(),
      content: inputText,
      sender: 'user',
      timestamp: new Date().toISOString()
    };
    
    setMessages(prev => [...prev, userMessage]);
    setInputText('');
    setLoading(true);
    
    try {
      // Send message to the backend
      const response = await fetch(`/api/chat/${flightId}/message`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ message: inputText })
      });
      
      if (response.ok) {
        const data = await response.json();
        
        // Add AI response to the UI
        if (data.response) {
          const aiMessage = {
            id: (Date.now() + 1).toString(),
            content: data.response,
            sender: 'assistant',
            timestamp: new Date().toISOString()
          };
          
          setMessages(prev => [...prev, aiMessage]);
        }
      } else {
        // Handle error
        console.error("Error sending message:", response.statusText);
        setMessages(prev => [...prev, {
          id: (Date.now() + 1).toString(),
          content: "Sorry, there was an error processing your message. Please try again.",
          sender: 'assistant',
          timestamp: new Date().toISOString()
        }]);
      }
    } catch (error) {
      console.error("Error sending message:", error);
      setMessages(prev => [...prev, {
        id: (Date.now() + 1).toString(),
        content: "Sorry, there was an error connecting to the server. Please try again later.",
        sender: 'assistant',
        timestamp: new Date().toISOString()
      }]);
    } finally {
      setLoading(false);
    }
  };
  
  return (
    <div className="chat-interface">
      <div className="chat-messages">
        {messages.length === 0 && (
          <div className="welcome-message">
            <p>Welcome to the analysis chat! You can ask questions about your flight data.</p>
            <p>Try questions like:</p>
            <ul>
              <li>What issues were detected in my flight?</li>
              <li>What might be causing my GPS signal interference?</li>
              <li>How can I improve my drone's performance?</li>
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
      
      <form className="chat-input-form" onSubmit={handleSubmit}>
        <input
          type="text"
          value={inputText}
          onChange={handleInputChange}
          placeholder="Ask a question about your flight data..."
          disabled={loading}
          className="chat-input"
        />
        <button 
          type="submit" 
          disabled={loading || !inputText.trim()} 
          className="chat-send-button"
        >
          Send
        </button>
      </form>
    </div>
  );
};

export default ChatInterface; 
