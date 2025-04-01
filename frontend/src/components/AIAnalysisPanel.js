import React from 'react';
import AISummary from './AISummary';
import './AIAnalysisPanel.css';

// Completely nullify the refresh trigger to prevent automatic generation
const AIAnalysisPanel = ({ refreshTrigger, mode, onToggle }) => {
  // The key is to NEVER pass the refreshTrigger to AISummary
  // unless it's from the Generate button
  return (
    <div className="ai-analysis-panel">
      <AISummary
        refreshTrigger={0} // Always pass 0 instead of the actual refreshTrigger
        mode={mode}
        onToggle={onToggle}
        displayInCenter={true}
      />
    </div>
  );
};

export default AIAnalysisPanel; 