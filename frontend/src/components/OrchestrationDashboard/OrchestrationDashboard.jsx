import React, { useState, useEffect, useRef } from 'react';
import orchestrationService from '../../services/orchestrationService';
import './OrchestrationDashboard.css';

const OrchestrationDashboard = ({ orchestrationData }) => {
    const [orchestrationStatus, setOrchestrationStatus] = useState('initializing');
    const [statusMessage, setStatusMessage] = useState('Starting orchestration...');
    const [summaryResult, setSummaryResult] = useState(null);
    const [chatMessages, setChatMessages] = useState([]);
    const [chatInput, setChatInput] = useState('');
    const [isChatReady, setIsChatReady] = useState(false);
    const [isConnected, setIsConnected] = useState(false);
    const [progress, setProgress] = useState(0);
    const [error, setError] = useState(null);
    const [isSendingMessage, setIsSendingMessage] = useState(false);
    
    const chatContainerRef = useRef(null);
    const orchestrationIdRef = useRef(null);

    useEffect(() => {
        if (orchestrationData && orchestrationData.orchestration_id) {
            orchestrationIdRef.current = orchestrationData.orchestration_id;
            
            // Set the flight ID for unified chat system
            if (orchestrationData.flight_id) {
                orchestrationService.setCurrentFlightId(orchestrationData.flight_id);
            }
            
            startOrchestrationStream(orchestrationData.orchestration_id);
        }

        return () => {
            orchestrationService.disconnect();
        };
    }, [orchestrationData]);

    const startOrchestrationStream = (orchestrationId) => {
        console.log('[OrchestrationDashboard] Starting orchestration stream:', orchestrationId);
        
        const callbacks = {
            connected: handleConnected,
            processingComplete: handleProcessingComplete,
            agentsStarting: handleAgentsStarting,
            summaryGenerating: handleSummaryGenerating,
            summaryComplete: handleSummaryComplete,
            chatReady: handleChatReady,
            orchestrationComplete: handleOrchestrationComplete,
            orchestrationError: handleOrchestrationError,
            error: handleError,
            disconnected: handleDisconnected,
            update: handleUpdate
        };

        orchestrationService.startListening(orchestrationId, callbacks);
    };

    const handleConnected = (data) => {
        console.log('[OrchestrationDashboard] Connected to stream:', data);
        setIsConnected(true);
        setError(null);
    };

    const handleProcessingComplete = (data) => {
        setOrchestrationStatus('processing_complete');
        setStatusMessage(data.message);
        setProgress(20);
    };

    const handleAgentsStarting = (data) => {
        setOrchestrationStatus('agents_starting');
        setStatusMessage(data.message);
        setProgress(40);
    };

    const handleSummaryGenerating = (data) => {
        setOrchestrationStatus('summary_generating');
        setStatusMessage(data.message);
        setProgress(60);
    };

    const handleSummaryComplete = (data) => {
        setOrchestrationStatus('summary_complete');
        setStatusMessage(data.message);
        setProgress(80);
        
        if (data.data && data.data.summary_result) {
            setSummaryResult(data.data.summary_result);
        }
    };

    const handleChatReady = (data) => {
        setOrchestrationStatus('chat_ready');
        setStatusMessage(data.message);
        setProgress(90);
        setIsChatReady(true);
        
        // Add a welcome message to chat
        setChatMessages([{
            role: 'assistant',
            content: "Hi! I'm ready to help you analyze your flight data. What would you like to know?",
            timestamp: new Date().toISOString()
        }]);
    };

    const handleOrchestrationComplete = (data) => {
        setOrchestrationStatus('completed');
        setStatusMessage(data.message);
        setProgress(100);
    };

    const handleOrchestrationError = (data) => {
        setOrchestrationStatus('error');
        setStatusMessage(data.message);
        setError(data.error || data.message);
    };

    const handleError = (data) => {
        console.error('[OrchestrationDashboard] Error:', data);
        setError(data.message || 'An error occurred');
    };

    const handleDisconnected = (data) => {
        console.log('[OrchestrationDashboard] Disconnected:', data);
        setIsConnected(false);
    };

    const handleUpdate = (data) => {
        console.log('[OrchestrationDashboard] General update:', data);
    };

    const sendChatMessage = async () => {
        if (!chatInput.trim() || !isChatReady || isSendingMessage) return;

        const userMessage = {
            role: 'user',
            content: chatInput.trim(),
            timestamp: new Date().toISOString()
        };

        setChatMessages(prev => [...prev, userMessage]);
        setChatInput('');
        setIsSendingMessage(true);

        try {
            // Use unified chat system - it will automatically use orchestration context
            const response = await orchestrationService.sendChatMessage(userMessage.content);
            
            const assistantMessage = {
                role: 'assistant',
                content: response.response || response.message || 'I received your message but couldn\'t generate a response.',
                timestamp: new Date().toISOString(),
                hasContext: response.has_summary_context || false,
                contextSource: response.context_source || 'unknown'
            };

            setChatMessages(prev => [...prev, assistantMessage]);
            
            // Log context information
            if (response.has_summary_context) {
                console.log('[OrchestrationDashboard] Chat response includes AI summary context');
            } else {
                console.warn('[OrchestrationDashboard] Chat response does not include AI summary context');
            }
            
        } catch (error) {
            console.error('[OrchestrationDashboard] Error sending message:', error);
            
            const errorMessage = {
                role: 'assistant',
                content: 'I encountered an error processing your message. Please try again.',
                timestamp: new Date().toISOString(),
                isError: true
            };

            setChatMessages(prev => [...prev, errorMessage]);
        } finally {
            setIsSendingMessage(false);
        }
    };

    const handleKeyPress = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendChatMessage();
        }
    };

    useEffect(() => {
        if (chatContainerRef.current) {
            chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
        }
    }, [chatMessages]);

    const getStatusColor = () => {
        switch (orchestrationStatus) {
            case 'completed': return '#4CAF50';
            case 'error': return '#F44336';
            case 'chat_ready': return '#2196F3';
            case 'summary_generating': return '#FF9800';
            default: return '#9E9E9E';
        }
    };

    return (
        <div className="orchestration-dashboard">
            <div className="orchestration-header">
                <h2>Autonomous Agent Orchestration</h2>
                <div className="connection-status">
                    <span className={`status-indicator ${isConnected ? 'connected' : 'disconnected'}`}>
                        {isConnected ? '🟢 Connected' : '🔴 Disconnected'}
                    </span>
                </div>
            </div>

            {error && (
                <div className="error-banner">
                    <span className="error-icon">⚠️</span>
                    <span>{error}</span>
                </div>
            )}

            <div className="orchestration-status">
                <div className="status-header">
                    <h3>Orchestration Status</h3>
                    <span className="status-badge" style={{ backgroundColor: getStatusColor() }}>
                        {orchestrationStatus.replace('_', ' ').toUpperCase()}
                    </span>
                </div>
                
                <div className="progress-container">
                    <div className="progress-bar">
                        <div 
                            className="progress-fill" 
                            style={{ width: `${progress}%`, backgroundColor: getStatusColor() }}
                        />
                    </div>
                    <span className="progress-text">{progress}%</span>
                </div>
                
                <p className="status-message">{statusMessage}</p>
            </div>

            {summaryResult && (
                <div className="summary-section">
                    <h3>AI Summary</h3>
                    <div className="summary-content">
                        <pre>{JSON.stringify(summaryResult, null, 2)}</pre>
                    </div>
                </div>
            )}

            <div className="chat-section">
                <h3>Chat with AI Assistant</h3>
                
                {summaryResult && (
                    <div className="context-indicator">
                        <span className="context-badge">✅ AI Summary Context Available</span>
                    </div>
                )}
                
                <div className="chat-container" ref={chatContainerRef}>
                    {chatMessages.map((message, index) => (
                        <div key={index} className={`chat-message ${message.role}`}>
                            <div className="message-header">
                                <span className="message-role">
                                    {message.role === 'user' ? '👤 You' : '🤖 AI Assistant'}
                                </span>
                                <div className="message-meta">
                                    <span className="message-timestamp">
                                        {new Date(message.timestamp).toLocaleTimeString()}
                                    </span>
                                    {message.hasContext && (
                                        <span className="context-indicator-small">
                                            📊 Context: {message.contextSource}
                                        </span>
                                    )}
                                </div>
                            </div>
                            <div className={`message-content ${message.isError ? 'error' : ''}`}>
                                {message.content}
                            </div>
                        </div>
                    ))}
                    
                    {isSendingMessage && (
                        <div className="chat-message assistant">
                            <div className="message-header">
                                <span className="message-role">🤖 AI Assistant</span>
                            </div>
                            <div className="message-content typing">
                                <span className="typing-indicator">Thinking...</span>
                            </div>
                        </div>
                    )}
                </div>

                <div className="chat-input-container">
                    <textarea
                        value={chatInput}
                        onChange={(e) => setChatInput(e.target.value)}
                        onKeyPress={handleKeyPress}
                        placeholder={isChatReady ? "Ask me anything about your flight data..." : "Please wait for the AI to be ready..."}
                        disabled={!isChatReady || isSendingMessage}
                        rows="3"
                        className="chat-input"
                    />
                    <button
                        onClick={sendChatMessage}
                        disabled={!isChatReady || !chatInput.trim() || isSendingMessage}
                        className="send-button"
                    >
                        {isSendingMessage ? '⏳' : '📤'} Send
                    </button>
                </div>
            </div>
        </div>
    );
};

export default OrchestrationDashboard; 