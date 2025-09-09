/**
 * Centralized logging service for the application
 * Logs to both console and backend log files
 */

class LoggingService {
  constructor() {
    this.sessionId = this.generateSessionId();
    this.componentLogs = {};
  }

  generateSessionId() {
    return `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  async log(component, level, message, data = null) {
    const timestamp = new Date().toISOString();
    const logEntry = {
      timestamp,
      sessionId: this.sessionId,
      component,
      level,
      message,
      data
    };

    // Log to console with component-specific styling
    const consoleMessage = `[${timestamp}] ${component}: ${message}`;
    switch (level) {
      case 'error':
        console.error(consoleMessage, data || '');
        break;
      case 'warn':
        console.warn(consoleMessage, data || '');
        break;
      case 'debug':
        console.debug(consoleMessage, data || '');
        break;
      default:
        console.log(consoleMessage, data || '');
    }

    // Store locally for component tracking
    if (!this.componentLogs[component]) {
      this.componentLogs[component] = [];
    }
    this.componentLogs[component].push(logEntry);

    // Send to backend (don't wait for response to avoid blocking)
    this.sendToBackend(logEntry).catch(err => {
      console.warn('Failed to send log to backend:', err.message);
    });
  }

  async sendToBackend(logEntry) {
    try {
      await fetch('/api/frontend_log', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(logEntry)
      });
    } catch (err) {
      // Silently fail - we don't want logging to break the app
    }
  }

  // Convenience methods for different log levels
  info(component, message, data) {
    return this.log(component, 'info', message, data);
  }

  warn(component, message, data) {
    return this.log(component, 'warn', message, data);
  }

  error(component, message, data) {
    return this.log(component, 'error', message, data);
  }

  debug(component, message, data) {
    return this.log(component, 'debug', message, data);
  }

  // Get logs for a specific component
  getComponentLogs(component) {
    return this.componentLogs[component] || [];
  }

  // Get all logs
  getAllLogs() {
    return this.componentLogs;
  }

  // Clear logs for a component
  clearComponentLogs(component) {
    this.componentLogs[component] = [];
  }

  // Clear all logs
  clearAllLogs() {
    this.componentLogs = {};
  }
}

// Create singleton instance
const loggingService = new LoggingService();

export default loggingService;