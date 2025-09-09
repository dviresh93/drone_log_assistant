import React, { useRef, useEffect, useState, useCallback } from 'react';
import '../Resizable.css';

// Only initialize debug console in development environment and when enabled by config
const ENABLE_DEBUG_CONSOLE = process.env.NODE_ENV === 'development' && false; // Set to true when needed

// Create a global debug console if it doesn't exist and is enabled
if (ENABLE_DEBUG_CONSOLE && !window.resizableDebugConsole) {
  window.resizableDebugConsole = {
    logs: [],
    addLog: function(message, data) {
      const timestamp = new Date().toISOString();
      const logEntry = { timestamp, message, data };
      this.logs.unshift(logEntry);
      
      // Keep logs at a reasonable size
      if (this.logs.length > 1000) {
        this.logs = this.logs.slice(0, 1000);
      }
      
      // Update UI if it exists
      if (this.updateUI) {
        this.updateUI();
      }
      
      // Also log to console
      console.log(`[${timestamp}] ${message}`, data);
    },
    clear: function() {
      this.logs = [];
      if (this.updateUI) {
        this.updateUI();
      }
    }
  };
  
  // Create debug UI
  const createDebugUI = () => {
    // Check if debug UI already exists
    if (document.getElementById('resizable-debug-console')) {
      return;
    }
    
    const debugUI = document.createElement('div');
    debugUI.id = 'resizable-debug-console';
    debugUI.style.position = 'fixed';
    debugUI.style.bottom = '10px';
    debugUI.style.right = '10px';
    debugUI.style.width = '400px';
    debugUI.style.height = '300px';
    debugUI.style.backgroundColor = 'rgba(0, 0, 0, 0.8)';
    debugUI.style.color = '#fff';
    debugUI.style.padding = '10px';
    debugUI.style.borderRadius = '5px';
    debugUI.style.zIndex = '10000';
    debugUI.style.overflow = 'auto';
    debugUI.style.fontFamily = 'monospace';
    debugUI.style.fontSize = '12px';
    
    // Add header with buttons
    const header = document.createElement('div');
    header.style.display = 'flex';
    header.style.justifyContent = 'space-between';
    header.style.marginBottom = '10px';
    
    const title = document.createElement('div');
    title.textContent = 'Resizable Debug Console';
    title.style.fontWeight = 'bold';
    
    const buttonContainer = document.createElement('div');
    
    const clearButton = document.createElement('button');
    clearButton.textContent = 'Clear';
    clearButton.style.marginRight = '5px';
    clearButton.onclick = () => window.resizableDebugConsole.clear();
    
    const downloadButton = document.createElement('button');
    downloadButton.textContent = 'Download';
    downloadButton.onclick = () => {
      const logs = window.resizableDebugConsole.logs.map(
        log => `[${log.timestamp}] ${log.message} ${JSON.stringify(log.data)}`
      ).join('\n');
      
      const blob = new Blob([logs], { type: 'text/plain' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'resizable-debug-logs.txt';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    };
    
    buttonContainer.appendChild(clearButton);
    buttonContainer.appendChild(downloadButton);
    
    header.appendChild(title);
    header.appendChild(buttonContainer);
    
    // Add content area
    const content = document.createElement('div');
    content.id = 'resizable-debug-content';
    
    // Add everything to the UI
    debugUI.appendChild(header);
    debugUI.appendChild(content);
    
    // Add to document
    document.body.appendChild(debugUI);
  };
  
  // Initialize UI only after DOM is loaded
  if (document.readyState === 'complete') {
    createDebugUI();
  } else {
    window.addEventListener('DOMContentLoaded', createDebugUI);
  }
  
  // Update function
  window.resizableDebugConsole.updateUI = function() {
    const contentEl = document.getElementById('resizable-debug-content');
    if (!contentEl) return;
    
    contentEl.innerHTML = this.logs.map(log => 
      `<div><span style="color: #aaa;">[${log.timestamp.split('T')[1].split('.')[0]}]</span> <span style="color: #0f0;">${log.message}</span> <span style="color: #ff0;">${JSON.stringify(log.data)}</span></div>`
    ).join('');
  };
}

// Helper function to log to our debug console
const debugLog = (message, data = {}) => {
  if (ENABLE_DEBUG_CONSOLE && window.resizableDebugConsole) {
    window.resizableDebugConsole.addLog(message, data);
  }
};

const ResizablePanel = ({ 
  direction, 
  initialSize, 
  minSize, 
  maxSize, 
  onResize, 
  children,
  mode = 'normal',
  onModeChange,
  allowFullscreen = false,
  showControls = false
}) => {
  const [size, setSize] = useState(initialSize);
  const [isDragging, setIsDragging] = useState(false);
  const containerRef = useRef(null);
  const isDraggingRef = useRef(false);
  const startPosRef = useRef(0);
  const startSizeRef = useRef(0);
  const overlayRef = useRef(null);

  const applySize = useCallback((newSize) => {
    if (!containerRef.current) return;
    
    if (direction === 'left' || direction === 'right') {
      containerRef.current.style.width = `${newSize}px`;
    } else {
      containerRef.current.style.height = `${newSize}px`;
    }
  }, [direction]);

  const createOverlay = useCallback(() => {
    // Create overlay to capture all mouse events while dragging
    const overlay = document.createElement('div');
    overlay.className = 'resize-overlay';
    overlay.style.position = 'fixed';
    overlay.style.top = '0';
    overlay.style.left = '0';
    overlay.style.right = '0';
    overlay.style.bottom = '0';
    overlay.style.zIndex = '10000';
    overlay.style.cursor = direction === 'left' || direction === 'right' ? 'ew-resize' : 'ns-resize';
    
    document.body.appendChild(overlay);
    overlayRef.current = overlay;
    
    // Disable text selection
    document.body.style.userSelect = 'none';
  }, [direction]);

  const removeOverlay = useCallback(() => {
    if (overlayRef.current && document.body.contains(overlayRef.current)) {
      document.body.removeChild(overlayRef.current);
      overlayRef.current = null;
    }
    
    // Re-enable text selection
    document.body.style.userSelect = '';
  }, []);

  const handleMouseDown = (e) => {
    e.preventDefault();
    
    isDraggingRef.current = true;
    setIsDragging(true);
    startPosRef.current = direction === 'left' || direction === 'right' ? e.clientX : e.clientY;
    startSizeRef.current = size;
    
    containerRef.current?.setAttribute('data-is-dragging', 'true');
    createOverlay();
    
    debugLog('Drag started', { direction, startPos: startPosRef.current, startSize: startSizeRef.current });
  };

  const handleMouseMove = useCallback((e) => {
    if (!isDraggingRef.current) return;
    
    requestAnimationFrame(() => {
      let newSize;
      
      if (direction === 'right') {
        const delta = e.clientX - startPosRef.current;
        newSize = Math.max(minSize, Math.min(maxSize, startSizeRef.current + delta));
      } else if (direction === 'left') {
        const delta = startPosRef.current - e.clientX;
        newSize = Math.max(minSize, Math.min(maxSize, startSizeRef.current + delta));
      } else if (direction === 'bottom') {
        const delta = e.clientY - startPosRef.current;
        newSize = Math.max(minSize, Math.min(maxSize, startSizeRef.current + delta));
      } else if (direction === 'top') {
        const delta = startPosRef.current - e.clientY;
        newSize = Math.max(minSize, Math.min(maxSize, startSizeRef.current + delta));
      }
      
      // Update state and apply changes
      setSize(newSize);
      applySize(newSize);
      onResize(newSize);
    });
  }, [direction, minSize, maxSize, applySize, onResize]);

  const handleMouseUp = useCallback(() => {
    if (!isDraggingRef.current) return;
    
    isDraggingRef.current = false;
    setIsDragging(false);
    
    containerRef.current?.removeAttribute('data-is-dragging');
    removeOverlay();
    
    debugLog('Drag ended', { finalSize: size });
  }, [size, removeOverlay]);

  useEffect(() => {
    document.addEventListener('mousemove', handleMouseMove);
    document.addEventListener('mouseup', handleMouseUp);
    return () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);
      removeOverlay();
    };
  }, [handleMouseMove, handleMouseUp, removeOverlay]);

  // Add control buttons to the panel
  const renderControls = () => {
    // Only render controls if showControls is true
    if (!showControls) return null;
    
    return (
      <div className="panel-controls">
        <button 
          className={`panel-control-button ${mode === 'minimized' ? 'active' : ''}`}
          onClick={() => onModeChange('minimized')}
          title="Minimize"
        >
          <span className="icon">_</span>
        </button>
        <button 
          className={`panel-control-button ${mode === 'normal' ? 'active' : ''}`}
          onClick={() => onModeChange('normal')}
          title="Normal"
        >
          <span className="icon">□</span>
        </button>
        {allowFullscreen && (
          <button 
            className={`panel-control-button ${mode === 'fullscreen' ? 'active' : ''}`}
            onClick={() => onModeChange('fullscreen')}
            title="Full Screen"
          >
            <span className="icon">▢</span>
          </button>
        )}
      </div>
    );
  };

  return (
    <div 
      ref={containerRef}
      className={`resizable-container ${direction} ${mode} ${isDragging ? 'is-dragging' : ''}`}
      style={{
        transform: 'translate3d(0,0,0)',
        width: direction === 'left' || direction === 'right' ? `${size}px` : '100%',
        height: direction === 'top' || direction === 'bottom' ? `${size}px` : '100%'
      }}
    >
      {renderControls()}
      <div className="resizable-content">
        {children}
      </div>
      {mode === 'normal' && (
        <div
          className={`resize-handle resize-handle-${direction}`}
          onMouseDown={handleMouseDown}
        />
      )}
    </div>
  );
};

export default ResizablePanel; 