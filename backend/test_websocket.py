#!/usr/bin/env python3
"""
Minimal WebSocket test server
"""

from flask import Flask, request
from flask_socketio import SocketIO, emit, join_room, leave_room
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*", logger=True, engineio_logger=True)

@app.route('/health')
def health():
    return {'status': 'ok', 'message': 'WebSocket server is running'}

@socketio.on('connect')
def handle_connect():
    logger.info(f"Client connected: {request.sid}")
    emit('connected', {'status': 'connected', 'sid': request.sid})

@socketio.on('disconnect')
def handle_disconnect():
    logger.info(f"Client disconnected: {request.sid}")

@socketio.on('join_flight')
def handle_join_flight(data):
    flight_id = data.get('flight_id')
    if flight_id:
        join_room(flight_id)
        logger.info(f"Client {request.sid} joined flight room: {flight_id}")
        emit('joined_flight', {'flight_id': flight_id, 'status': 'joined'}, room=flight_id)
    else:
        logger.error(f"Invalid flight_id in join request: {data}")
        emit('error', {'message': 'Invalid flight_id'})

if __name__ == '__main__':
    logger.info("Starting minimal WebSocket test server on port 5001")
    socketio.run(app, host='0.0.0.0', port=5001, debug=False, allow_unsafe_werkzeug=True) 