import React, { useState, useEffect } from 'react';

const AIAnalysisPanel = ({ children, initialSize, minSize, maxSize, onResize }) => {
  const [mode, setMode] = useState('normal'); // normal, minimized, fullscreen
  const [currentSize, setCurrentSize] = useState(initialSize);
  const [previousSize, setPreviousSize] = useState(initialSize);

  useEffect(() => {
    let newSize;
    switch(mode) {
      case 'minimized':
        newSize = 40;
        break;
      case 'fullscreen':
        newSize = window.innerHeight - 60;
        break;
      default:
        newSize = previousSize;
    }
    setCurrentSize(newSize);
    onResize(newSize);
  }, [mode, previousSize, onResize]);

  const handleModeChange = (newMode) => {
    if (mode !== newMode) {
      setPreviousSize(currentSize);
      setMode(newMode);
    }
  };

  return (
    <div className={`ai-analysis-panel ${mode}`}>
      <div className="ai-panel-header">
        <div className="ai-panel-title">AI Analysis</div>
        <div className="panel-controls">
          <button 
            className={`panel-control-button ${mode === 'minimized' ? 'active' : ''}`}
            onClick={() => handleModeChange('minimized')}
            title="Minimize"
          >
            <span className="icon">_</span>
          </button>
          <button 
            className={`panel-control-button ${mode === 'normal' ? 'active' : ''}`}
            onClick={() => handleModeChange('normal')}
            title="Normal"
          >
            <span className="icon">□</span>
          </button>
          <button 
            className={`panel-control-button ${mode === 'fullscreen' ? 'active' : ''}`}
            onClick={() => handleModeChange('fullscreen')}
            title="Full Screen"
          >
            <span className="icon">▢</span>
          </button>
        </div>
      </div>
      <div className="ai-panel-content">
        {children}
      </div>
    </div>
  );
};

export default AIAnalysisPanel; 