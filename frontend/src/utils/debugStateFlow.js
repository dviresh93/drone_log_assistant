/**
 * Frontend State Flow Debugger
 * 
 * This utility helps debug the state management issues with the loader and AI summary.
 * It can be imported and used in the React app to monitor state changes.
 */

import React from 'react';

class StateFlowDebugger {
  constructor() {
    this.logs = [];
    this.maxLogs = 100;
    this.isEnabled = process.env.NODE_ENV === 'development';
    this.stateHistory = [];
    this.networkCalls = [];
    
    if (this.isEnabled) {
      this.setupNetworkMonitoring();
      this.setupConsoleMonitoring();
    }
  }

  log(component, event, data = {}) {
    if (!this.isEnabled) return;
    
    const logEntry = {
      timestamp: new Date().toISOString(),
      component,
      event,
      data,
      stack: new Error().stack
    };
    
    this.logs.push(logEntry);
    
    // Keep only the last N logs
    if (this.logs.length > this.maxLogs) {
      this.logs = this.logs.slice(-this.maxLogs);
    }
    
    // Console output with color coding
    const styles = {
      App: 'color: #00ff00; font-weight: bold;',
      AISummary: 'color: #0088ff; font-weight: bold;',
      Network: 'color: #ff8800; font-weight: bold;',
      State: 'color: #ff0088; font-weight: bold;'
    };
    
    console.log(
      `%c[${component}] ${event}`,
      styles[component] || 'color: #888;',
      data
    );
  }

  trackStateChange(component, stateName, oldValue, newValue) {
    if (!this.isEnabled) return;
    
    const stateEntry = {
      timestamp: new Date().toISOString(),
      component,
      stateName,
      oldValue,
      newValue,
      changed: oldValue !== newValue
    };
    
    this.stateHistory.push(stateEntry);
    
    if (stateEntry.changed) {
      this.log('State', `${component}.${stateName} changed`, {
        from: oldValue,
        to: newValue
      });
    }
  }

  trackNetworkCall(url, method, status, duration, data = {}) {
    if (!this.isEnabled) return;
    
    const networkEntry = {
      timestamp: new Date().toISOString(),
      url,
      method,
      status,
      duration,
      data
    };
    
    this.networkCalls.push(networkEntry);
    
    this.log('Network', `${method} ${url} - ${status}`, {
      duration: `${duration}ms`,
      ...data
    });
  }

  setupNetworkMonitoring() {
    const originalFetch = window.fetch;
    
    window.fetch = async (...args) => {
      const startTime = Date.now();
      const url = args[0];
      const options = args[1] || {};
      const method = options.method || 'GET';
      
      try {
        const response = await originalFetch(...args);
        const endTime = Date.now();
        
        this.trackNetworkCall(url, method, response.status, endTime - startTime, {
          ok: response.ok,
          headers: Object.fromEntries(response.headers.entries())
        });
        
        return response;
      } catch (error) {
        const endTime = Date.now();
        this.trackNetworkCall(url, method, 'ERROR', endTime - startTime, {
          error: error.message
        });
        throw error;
      }
    };
  }

  setupConsoleMonitoring() {
    const originalConsole = {
      log: console.log,
      error: console.error,
      warn: console.warn
    };
    
    // Monitor specific console patterns
    console.log = (...args) => {
      originalConsole.log(...args);
      
      const message = args.join(' ');
      
      // Track specific App.js logs
      if (message.includes('[App]')) {
        this.log('App', 'Console Log', { message });
      }
      
      // Track AISummary logs
      if (message.includes('AISummary')) {
        this.log('AISummary', 'Console Log', { message });
      }
    };
  }

  // Methods to inspect the current state
  getRecentLogs(count = 20) {
    return this.logs.slice(-count);
  }

  getStateHistory(component = null) {
    if (component) {
      return this.stateHistory.filter(entry => entry.component === component);
    }
    return this.stateHistory;
  }

  getNetworkCalls() {
    return this.networkCalls;
  }

  // Method to detect common issues
  detectIssues() {
    const issues = [];
    
    // Check for stuck loading states
    const loadingStates = this.stateHistory.filter(
      entry => entry.stateName === 'loading' && entry.newValue === true
    );
    const loadingCleared = this.stateHistory.filter(
      entry => entry.stateName === 'loading' && entry.newValue === false
    );
    
    if (loadingStates.length > loadingCleared.length) {
      issues.push({
        type: 'stuck_loading',
        message: 'Loading state may be stuck - more setLoading(true) than setLoading(false)',
        data: { loadingStates: loadingStates.length, loadingCleared: loadingCleared.length }
      });
    }
    
    // Check for AI summary state issues
    const aiSummaryStates = this.stateHistory.filter(
      entry => entry.stateName === 'aiSummaryState'
    );
    const lastAIState = aiSummaryStates[aiSummaryStates.length - 1];
    
    if (lastAIState && lastAIState.newValue === 'generating') {
      const timeSinceGenerating = Date.now() - new Date(lastAIState.timestamp).getTime();
      if (timeSinceGenerating > 30000) { // 30 seconds
        issues.push({
          type: 'ai_summary_stuck',
          message: 'AI summary has been in generating state for too long',
          data: { duration: timeSinceGenerating, state: lastAIState.newValue }
        });
      }
    }
    
    // Check for failed network calls
    const failedCalls = this.networkCalls.filter(
      call => call.status === 'ERROR' || call.status >= 400
    );
    
    if (failedCalls.length > 0) {
      issues.push({
        type: 'network_failures',
        message: 'Network requests are failing',
        data: { failedCalls: failedCalls.length, calls: failedCalls }
      });
    }
    
    return issues;
  }

  // Method to export debug data
  exportDebugData() {
    return {
      timestamp: new Date().toISOString(),
      logs: this.logs,
      stateHistory: this.stateHistory,
      networkCalls: this.networkCalls,
      issues: this.detectIssues(),
      browserInfo: {
        userAgent: navigator.userAgent,
        url: window.location.href,
        reactDevtools: !!window.__REACT_DEVTOOLS_GLOBAL_HOOK__
      }
    };
  }

  // Method to clear all debug data
  clear() {
    this.logs = [];
    this.stateHistory = [];
    this.networkCalls = [];
  }

  // Method to print current state summary
  printSummary() {
    if (!this.isEnabled) {
      console.log('Debug mode is disabled');
      return;
    }
    
    console.group('🔍 State Flow Debug Summary');
    
    console.log('Recent Logs:', this.getRecentLogs(10));
    console.log('State Changes:', this.getStateHistory().slice(-10));
    console.log('Network Calls:', this.getNetworkCalls().slice(-5));
    
    const issues = this.detectIssues();
    if (issues.length > 0) {
      console.group('⚠️ Issues Detected');
      issues.forEach(issue => {
        console.warn(`${issue.type}: ${issue.message}`, issue.data);
      });
      console.groupEnd();
    } else {
      console.log('✅ No issues detected');
    }
    
    console.groupEnd();
  }
}

// Create singleton instance
const debugger = new StateFlowDebugger();

// Make it available globally for debugging
if (typeof window !== 'undefined') {
  window.stateFlowDebugger = debugger;
}

export default debugger;

// Helper React hook for tracking state changes
export function useStateDebugger(component, stateName, stateValue) {
  const prevValue = React.useRef(stateValue);
  
  React.useEffect(() => {
    if (prevValue.current !== stateValue) {
      debugger.trackStateChange(component, stateName, prevValue.current, stateValue);
      prevValue.current = stateValue;
    }
  }, [component, stateName, stateValue]);
}

// Helper functions for common debug scenarios
export const debugHelpers = {
  // Call this when a file upload starts
  logFileUploadStart: (fileName) => {
    debugger.log('App', 'File Upload Started', { fileName });
  },
  
  // Call this when processing completes
  logProcessingComplete: (results) => {
    debugger.log('App', 'Processing Complete', { resultCount: results.length });
  },
  
  // Call this when AI summary state changes
  logAISummaryStateChange: (oldState, newState) => {
    debugger.log('AISummary', 'State Changed', { from: oldState, to: newState });
  },
  
  // Call this when the handleAISummaryStateChange function is called
  logAISummaryCallback: (state) => {
    debugger.log('App', 'AI Summary Callback', { state });
  },
  
  // Call this to check if loader should be showing
  checkLoaderState: (loading, processingState, aiSummaryState) => {
    debugger.log('App', 'Loader State Check', {
      loading,
      processingState,
      aiSummaryState,
      shouldShow: loading || processingState === 'processing' || aiSummaryState === 'generating'
    });
  }
};