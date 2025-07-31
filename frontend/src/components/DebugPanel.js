import React, { useEffect, useState } from 'react';

const DebugPanel = ({ 
  loading, 
  processingState, 
  aiSummaryState, 
  shouldShowLoader,
  results 
}) => {
  const [isVisible, setIsVisible] = useState(false);
  const [logs, setLogs] = useState([]);

  // Monitor state changes
  useEffect(() => {
    const timestamp = new Date().toISOString();
    const logEntry = `[${timestamp}] States: loading=${loading}, processing=${processingState}, aiSummary=${aiSummaryState}, shouldShow=${shouldShowLoader}`;
    
    setLogs(prev => [...prev.slice(-10), logEntry]); // Keep last 10 logs
  }, [loading, processingState, aiSummaryState, shouldShowLoader]);

  // Auto-show debug panel when there are issues
  useEffect(() => {
    if (window.location.search.includes('debug=true')) {
      setIsVisible(true);
    }
  }, []);

  if (!isVisible) {
    return (
      <button
        onClick={() => setIsVisible(true)}
        style={{
          position: 'fixed',
          bottom: '100px',
          right: '10px',
          zIndex: 9999,
          background: '#333',
          color: '#00ff00',
          border: '1px solid #555',
          padding: '5px 10px',
          fontSize: '12px',
          borderRadius: '3px',
          cursor: 'pointer'
        }}
      >
        Debug
      </button>
    );
  }

  return (
    <div style={{
      position: 'fixed',
      bottom: '10px',
      right: '10px',
      width: '400px',
      background: '#1a1a1a',
      color: '#00ff00',
      border: '1px solid #333',
      borderRadius: '5px',
      padding: '10px',
      fontSize: '12px',
      fontFamily: 'monospace',
      zIndex: 9999,
      maxHeight: '300px',
      overflow: 'auto'
    }}>
      <div style={{ 
        display: 'flex', 
        justifyContent: 'space-between', 
        alignItems: 'center', 
        marginBottom: '10px' 
      }}>
        <h4 style={{ margin: 0, color: '#ffffff' }}>Debug Panel</h4>
        <button
          onClick={() => setIsVisible(false)}
          style={{
            background: 'none',
            border: 'none',
            color: '#aaa',
            fontSize: '16px',
            cursor: 'pointer'
          }}
        >
          ×
        </button>
      </div>
      
      <div style={{ marginBottom: '10px' }}>
        <strong>Current State:</strong>
        <div>Loading: <span style={{ color: loading ? '#ff0000' : '#00ff00' }}>{loading.toString()}</span></div>
        <div>Processing: <span style={{ color: processingState === 'completed' ? '#00ff00' : '#ffff00' }}>{processingState}</span></div>
        <div>AI Summary: <span style={{ color: aiSummaryState === 'completed' ? '#00ff00' : '#ffff00' }}>{aiSummaryState}</span></div>
        <div>Show Loader: <span style={{ color: shouldShowLoader ? '#ff0000' : '#00ff00' }}>{shouldShowLoader.toString()}</span></div>
        <div>Results: <span style={{ color: results?.length > 0 ? '#00ff00' : '#ffff00' }}>{results?.length || 0}</span></div>
      </div>
      
      <div style={{ marginBottom: '10px' }}>
        <strong>Action Buttons:</strong>
        <div style={{ display: 'flex', gap: '5px', marginTop: '5px' }}>
          <button
            onClick={() => {
              console.log('🧪 Current state:', {
                loading,
                processingState,
                aiSummaryState,
                shouldShowLoader,
                resultCount: results?.length || 0
              });
            }}
            style={{
              background: '#333',
              color: '#00ff00',
              border: '1px solid #555',
              padding: '3px 6px',
              fontSize: '10px',
              borderRadius: '2px',
              cursor: 'pointer'
            }}
          >
            Log State
          </button>
          <button
            onClick={() => {
              if (window.stateFlowDebugger) {
                window.stateFlowDebugger.printSummary();
              }
            }}
            style={{
              background: '#333',
              color: '#00ff00',
              border: '1px solid #555',
              padding: '3px 6px',
              fontSize: '10px',
              borderRadius: '2px',
              cursor: 'pointer'
            }}
          >
            Debug Summary
          </button>
          <button
            onClick={() => {
              // Note: This would need a flightId in a real scenario
              const testFlightId = 'test-flight-id';
              fetch(`http://localhost:5000/api/summary/${testFlightId}/status`)
                .then(r => r.json())
                .then(data => console.log('🧪 AI Status:', data))
                .catch(err => console.error('🧪 AI Status Error:', err));
            }}
            style={{
              background: '#333',
              color: '#00ff00',
              border: '1px solid #555',
              padding: '3px 6px',
              fontSize: '10px',
              borderRadius: '2px',
              cursor: 'pointer'
            }}
          >
            Test AI API
          </button>
        </div>
      </div>
      
      <div>
        <strong>State Log:</strong>
        <div style={{ 
          background: '#000', 
          padding: '5px', 
          borderRadius: '3px', 
          maxHeight: '100px', 
          overflow: 'auto',
          fontSize: '10px'
        }}>
          {logs.map((log, i) => (
            <div key={i}>{log}</div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default DebugPanel;