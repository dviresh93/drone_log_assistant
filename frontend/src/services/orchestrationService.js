/**
 * OrchestrationService - Frontend service for streaming orchestration updates
 * This service handles real-time updates from the autonomous agent orchestrator
 */

class OrchestrationService {
    constructor() {
        this.baseUrl = process.env.REACT_APP_API_URL || 'http://localhost:5000';
        this.eventSource = null;
        this.orchestrationId = null;
        this.listeners = new Map();
        this.isConnected = false;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 2000;
        this.currentFlightId = null; // Added for unified chat context
    }

    /**
     * Start listening to orchestration updates
     * @param {string} orchestrationId - The orchestration ID to listen to
     * @param {Object} callbacks - Callback functions for different events
     * @param {string} flightId - Optional flight ID for chat operations
     */
    startListening(orchestrationId, callbacks = {}, flightId = null) {
        console.log(`[OrchestrationService] Starting to listen to orchestration: ${orchestrationId}`);
        
        this.orchestrationId = orchestrationId;
        this.listeners = new Map(Object.entries(callbacks));
        
        // Set flight ID for chat operations
        if (flightId) {
            this.setCurrentFlightId(flightId);
        }
        
        // Close existing connection if any
        this.disconnect();
        
        // Start streaming
        this.connect();
    }

    /**
     * Connect to the orchestration stream
     */
    connect() {
        if (!this.orchestrationId) {
            console.error('[OrchestrationService] No orchestration ID provided');
            return;
        }

        const streamUrl = `http://localhost:5000/api/orchestration/${this.orchestrationId}/stream`;
        console.log(`[OrchestrationService] Connecting to stream: ${streamUrl}`);

        try {
            this.eventSource = new EventSource(streamUrl);
            
            this.eventSource.onopen = (event) => {
                console.log('[OrchestrationService] Stream connected');
                this.isConnected = true;
                this.reconnectAttempts = 0;
                this.emit('connected', { orchestrationId: this.orchestrationId });
            };

            this.eventSource.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    console.log('[OrchestrationService] Received update:', data);
                    
                    // Handle different types of updates
                    if (data.error) {
                        this.emit('error', data);
                    } else if (data.type === 'connection') {
                        this.emit('connection', data);
                    } else if (data.status) {
                        this.handleStatusUpdate(data);
                    } else {
                        this.emit('update', data);
                    }
                } catch (error) {
                    console.error('[OrchestrationService] Error parsing message:', error);
                    this.emit('error', { message: 'Failed to parse server message' });
                }
            };

            this.eventSource.onerror = (event) => {
                console.error('[OrchestrationService] Stream error:', event);
                this.isConnected = false;
                
                if (this.eventSource.readyState === EventSource.CLOSED) {
                    this.emit('disconnected', { reason: 'Stream closed' });
                    this.attemptReconnect();
                } else {
                    this.emit('error', { message: 'Stream connection error' });
                }
            };

        } catch (error) {
            console.error('[OrchestrationService] Failed to create EventSource:', error);
            this.emit('error', { message: 'Failed to connect to stream' });
        }
    }

    /**
     * Handle status updates from the orchestration
     * @param {Object} data - The status update data
     */
    handleStatusUpdate(data) {
        const { status, message, data: updateData } = data;
        
        console.log(`[OrchestrationService] Status update: ${status} - ${message}`);
        
        // Emit specific status events
        switch (status) {
            case 'processing_complete':
                this.emit('processingComplete', { message, data: updateData });
                break;
            case 'agents_starting':
                this.emit('agentsStarting', { message, data: updateData });
                break;
            case 'summary_generating':
                this.emit('summaryGenerating', { message, data: updateData });
                break;
            case 'summary_complete':
                this.emit('summaryComplete', { message, data: updateData });
                break;
            case 'chat_ready':
                this.emit('chatReady', { message, data: updateData });
                break;
            case 'completed':
                this.emit('orchestrationComplete', { message, data: updateData });
                break;
            case 'error':
                this.emit('orchestrationError', { message, error: data.error });
                break;
            default:
                this.emit('statusUpdate', data);
        }
        
        // Always emit general update
        this.emit('update', data);
    }

    /**
     * Attempt to reconnect to the stream
     */
    attemptReconnect() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.error('[OrchestrationService] Max reconnection attempts reached');
            this.emit('maxReconnectAttemptsReached', { attempts: this.reconnectAttempts });
            return;
        }

        this.reconnectAttempts++;
        console.log(`[OrchestrationService] Attempting to reconnect (${this.reconnectAttempts}/${this.maxReconnectAttempts})`);
        
        setTimeout(() => {
            this.connect();
        }, this.reconnectDelay * this.reconnectAttempts);
    }

    /**
     * Send a chat message through the unified chat system
     * This will automatically use orchestration context when available
     * @param {string} message - The message to send
     * @param {string} flightId - The flight ID (optional if orchestration is active)
     * @returns {Promise} - Promise that resolves with the response
     */
    async sendChatMessage(message, flightId = null) {
        // Use flight ID from orchestration data if available
        const targetFlightId = flightId || this.extractFlightIdFromOrchestration();
        
        if (!targetFlightId) {
            throw new Error('No flight ID available for chat');
        }

        const chatUrl = `http://localhost:5000/api/chat/${targetFlightId}/message`;
        
        try {
            console.log(`[OrchestrationService] Sending chat message to unified endpoint: ${message.substring(0, 100)}...`);
            
            const response = await fetch(chatUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ message })
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            console.log('[OrchestrationService] Chat response received:', data);
            
            // Log context information
            if (data.has_summary_context) {
                console.log('[OrchestrationService] Chat response includes AI summary context');
            } else {
                console.warn('[OrchestrationService] Chat response does not include AI summary context');
            }
            
            return data;
        } catch (error) {
            console.error('[OrchestrationService] Error sending chat message:', error);
            throw error;
        }
    }

    /**
     * Send a chat message through the orchestration system (deprecated - use sendChatMessage)
     * @param {string} message - The message to send
     * @returns {Promise} - Promise that resolves with the response
     */
    async sendOrchestrationChatMessage(message) {
        console.warn('[OrchestrationService] sendOrchestrationChatMessage is deprecated, use sendChatMessage instead');
        return this.sendChatMessage(message);
    }

    /**
     * Extract flight ID from current orchestration data
     * @returns {string|null} - Flight ID or null if not available
     */
    extractFlightIdFromOrchestration() {
        // This would need to be set when orchestration starts
        return this.currentFlightId || null;
    }

    /**
     * Set the current flight ID for chat operations
     * @param {string} flightId - The flight ID to use for chat
     */
    setCurrentFlightId(flightId) {
        this.currentFlightId = flightId;
        console.log(`[OrchestrationService] Set current flight ID: ${flightId}`);
    }

    /**
     * Get list of active orchestrations
     * @returns {Promise} - Promise that resolves with orchestrations list
     */
    async getOrchestrations() {
        try {
            const response = await fetch(`http://localhost:5000/api/orchestrations`);
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            return data.orchestrations || [];
        } catch (error) {
            console.error('[OrchestrationService] Error getting orchestrations:', error);
            throw error;
        }
    }

    /**
     * Emit an event to registered listeners
     * @param {string} event - The event name
     * @param {Object} data - The event data
     */
    emit(event, data) {
        if (this.listeners.has(event)) {
            const callback = this.listeners.get(event);
            try {
                callback(data);
            } catch (error) {
                console.error(`[OrchestrationService] Error in ${event} callback:`, error);
            }
        }
    }

    /**
     * Register a callback for an event
     * @param {string} event - The event name
     * @param {Function} callback - The callback function
     */
    on(event, callback) {
        this.listeners.set(event, callback);
    }

    /**
     * Remove a callback for an event
     * @param {string} event - The event name
     */
    off(event) {
        this.listeners.delete(event);
    }

    /**
     * Disconnect from the stream
     */
    disconnect() {
        if (this.eventSource) {
            console.log('[OrchestrationService] Disconnecting from stream');
            this.eventSource.close();
            this.eventSource = null;
            this.isConnected = false;
        }
    }

    /**
     * Get connection status
     * @returns {boolean} - True if connected, false otherwise
     */
    isConnectedToStream() {
        return this.isConnected && this.eventSource && this.eventSource.readyState === EventSource.OPEN;
    }

    /**
     * Get current orchestration ID
     * @returns {string|null} - The current orchestration ID or null
     */
    getCurrentOrchestrationId() {
        return this.orchestrationId;
    }
}

// Export singleton instance
const orchestrationService = new OrchestrationService();
export default orchestrationService; 