/**
 * WebSocket Service for real-time communication
 * Handles connection, events, and fallback to polling
 */
import { io } from 'socket.io-client';

class WebSocketService {
    constructor() {
        this.socket = null;
        this.isConnected = false;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 1000; // Start with 1 second
        this.eventHandlers = new Map();
        this.flightId = null;
        this.fallbackPolling = null;
    }

    /**
     * Connect to WebSocket for a specific flight
     * @param {string} flightId - The flight ID to connect to
     * @param {Function} onMessage - Callback for received messages
     * @param {Function} onError - Callback for errors
     */
    connect(flightId, onMessage, onError) {
        this.flightId = flightId;
        this.onMessage = onMessage;
        this.onError = onError;

        const serverUrl = `http://localhost:5000`;
        console.log(`[WS] Connecting to ${serverUrl} for flight ${flightId}`);

        try {
            this.socket = io(serverUrl, {
                autoConnect: true,
                reconnection: true,
                reconnectionAttempts: this.maxReconnectAttempts,
                reconnectionDelay: this.reconnectDelay
            });
            this.setupEventHandlers();
        } catch (error) {
            console.error(`[WS] Connection error:`, error);
            this.handleConnectionError(error);
        }
    }

    /**
     * Setup Socket.IO event handlers
     */
    setupEventHandlers() {
        this.socket.on('connect', () => {
            console.log(`[WS] Connected successfully`);
            this.isConnected = true;
            this.reconnectAttempts = 0;
            this.reconnectDelay = 1000;

            // Join the flight room
            this.socket.emit('join_flight', { flight_id: this.flightId });
        });

        this.socket.on('joined_flight', (data) => {
            console.log(`[WS] Joined flight room:`, data);
        });

        this.socket.on('processing', (data) => {
            console.log(`[WS] Processing event received:`, data);
            if (this.onMessage) {
                this.onMessage(data);
            }
        });

        this.socket.on('summary', (data) => {
            console.log(`[WS] Summary event received:`, data);
            if (this.onMessage) {
                this.onMessage(data);
            }
        });

        this.socket.on('summary_stream', (data) => {
            console.log(`[WS] Summary streaming event received:`, data);
            if (this.onMessage) {
                this.onMessage(data);
            }
        });

        this.socket.on('disconnect', (reason) => {
            console.log(`[WS] Connection closed: ${reason}`);
            this.isConnected = false;
            this.handleDisconnection({ reason });
        });

        this.socket.on('connect_error', (error) => {
            console.error(`[WS] Connection error:`, error);
            this.handleConnectionError(error);
        });

        this.socket.on('error', (error) => {
            console.error(`[WS] Socket error:`, error);
            if (this.onError) {
                this.onError(error);
            }
        });
    }

    /**
     * Handle connection errors
     */
    handleConnectionError(error) {
        console.warn(`[WS] WebSocket unavailable, falling back to polling`);
        this.startFallbackPolling();
    }

    /**
     * Handle disconnection
     */
    handleDisconnection(event) {
        if (event.reason === 'io server disconnect') {
            // Server disconnected, manual reconnection needed
            console.log(`[WS] Server disconnected, manual reconnection needed`);
            this.attemptReconnect();
        } else {
            // Client disconnected or other reasons - Socket.IO will auto-reconnect
            console.log(`[WS] Disconnected: ${event.reason}`);
        }
    }

    /**
     * Attempt to reconnect with exponential backoff
     */
    attemptReconnect() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.warn(`[WS] Max reconnection attempts reached, falling back to polling`);
            this.startFallbackPolling();
            return;
        }

        this.reconnectAttempts++;
        const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1);
        
        console.log(`[WS] Attempting reconnection in ${delay}ms (attempt ${this.reconnectAttempts})`);
        
        setTimeout(() => {
            if (!this.isConnected) {
                this.connect(this.flightId, this.onMessage, this.onError);
            }
        }, delay);
    }

    /**
     * Start fallback polling
     */
    startFallbackPolling() {
        if (this.fallbackPolling) {
            return; // Already polling
        }

        console.log(`[WS] Starting fallback polling for flight ${this.flightId}`);
        
        // Import the existing polling function
        // This will be handled by the App.js component
        if (this.onError) {
            this.onError(new Error('WebSocket unavailable, using polling fallback'));
        }
    }

    /**
     * Disconnect from Socket.IO
     */
    disconnect() {
        if (this.socket) {
            console.log(`[WS] Disconnecting from flight ${this.flightId}`);
            
            // Leave the flight room
            if (this.isConnected) {
                this.socket.emit('leave_flight', { flight_id: this.flightId });
            }
            
            this.socket.disconnect();
            this.socket = null;
            this.isConnected = false;
            this.flightId = null;
        }
    }

    /**
     * Send a message to the server
     */
    send(event, data) {
        if (this.socket && this.isConnected) {
            this.socket.emit(event, data);
            console.log(`[WS] Sent ${event}:`, data);
        } else {
            console.warn(`[WS] Cannot send message - not connected`);
        }
    }

    /**
     * Get connection status
     */
    getConnectionStatus() {
        return {
            connected: this.isConnected,
            flightId: this.flightId,
            reconnectAttempts: this.reconnectAttempts
        };
    }
}

// Create singleton instance
const websocketService = new WebSocketService();

export default websocketService; 