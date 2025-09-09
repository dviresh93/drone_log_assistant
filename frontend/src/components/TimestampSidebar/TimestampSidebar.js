import React, { useState } from 'react';
import './TimestampSidebar.css';

const TimestampSidebar = ({ timestamps, isOpen, onToggle, isFileUploaded }) => {
  // Start expanded by default to show all sections
  const [isContentExpanded, setIsContentExpanded] = useState(true);
  const [activeSections, setActiveSections] = useState({
    hover: true, // Show all sections by default
    movement: true,
    fastforward: true
  });

  // Skip the rest of the rendering if no file is uploaded
  if (!isFileUploaded) {
    return <div className="empty-sidebar"></div>;
  }

  const toggleContent = () => {
    setIsContentExpanded(!isContentExpanded);
  };

  const toggleSection = (section) => {
    setActiveSections(prev => ({
      hover: section === 'hover' ? !prev.hover : false,
      movement: section === 'movement' ? !prev.movement : false,
      fastforward: section === 'fastforward' ? !prev.fastforward : false
    }));
  };

  // Calculate summary statistics for a timestamp array
  const calculateStats = (intervals) => {
    if (!Array.isArray(intervals) || intervals.length === 0) {
      return { min: 0, max: 0, avg: 0, count: 0 };
    }

    const durations = intervals.map(interval => interval[1] - interval[0]);
    const min = Math.min(...durations);
    const max = Math.max(...durations);
    const avg = durations.reduce((sum, val) => sum + val, 0) / durations.length;

    return {
      min: min.toFixed(2),
      max: max.toFixed(2),
      avg: avg.toFixed(2),
      count: intervals.length
    };
  };

  // Stats for each section
  const hoverStats = calculateStats(timestamps.hover);
  const movementStats = calculateStats(timestamps.movement);
  const fastforwardStats = calculateStats(timestamps.fastforward);

  // Calculate total intervals
  const totalIntervals = 
    (Array.isArray(timestamps.hover) ? timestamps.hover.length : 0) +
    (Array.isArray(timestamps.movement) ? timestamps.movement.length : 0) +
    (Array.isArray(timestamps.fastforward) ? timestamps.fastforward.length : 0);

  return (
    <div className={`timestamp-sidebar ${!isOpen ? 'closed' : ''}`}>
      <div className="sidebar-content">
        <button 
          className={`main-category-button ${isContentExpanded ? 'expanded' : ''}`}
          onClick={toggleContent}
        >
          <div className="main-category-header">
            <span className="main-category-label">Motion Timestamps</span>
            <span className="total-interval-count">
              {totalIntervals} intervals
            </span>
            <span className="expand-icon">{isContentExpanded ? '▼' : '▶'}</span>
          </div>
          {!isContentExpanded && (
            <div className="expand-hint">Click to expand</div>
          )}
        </button>

        {isContentExpanded && (
          <div className="timestamp-categories">
            {/* Hover Section */}
            <div className="timestamp-category">
              <button 
                className={`category-button ${activeSections.hover ? 'active' : ''}`}
                onClick={() => toggleSection('hover')}
              >
                <div className="category-header">
                  <span className="category-label">Hover</span>
                  <span className="interval-count">
                    {hoverStats.count} intervals
                  </span>
                </div>
              </button>
              
              {activeSections.hover && (
                <div className="category-content">
                  {/* Summary statistics */}
                  <div className="summary-stats">
                    <div className="stat-item">
                      <span className="stat-label">Min Duration:</span> 
                      <span className="stat-value">{hoverStats.min}s</span>
                    </div>
                    <div className="stat-item">
                      <span className="stat-label">Max Duration:</span> 
                      <span className="stat-value">{hoverStats.max}s</span>
                    </div>
                    <div className="stat-item">
                      <span className="stat-label">Average Duration:</span> 
                      <span className="stat-value">{hoverStats.avg}s</span>
                    </div>
                  </div>
                  
                  {/* Timestamp intervals */}
                  <div className="interval-list">
                    {Array.isArray(timestamps.hover) && timestamps.hover.map((interval, index) => (
                      <div key={index} className="timestamp-interval">
                        <span className="interval-number">{index + 1}.</span>
                        <div className="interval-details">
                          <div className="timestamp-value">{interval[0].toFixed(2)}s</div>
                          <div className="timestamp-arrow">→</div>
                          <div className="timestamp-value">{interval[1].toFixed(2)}s</div>
                        </div>
                        <span className="interval-duration">
                          ({(interval[1] - interval[0]).toFixed(2)}s)
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Movement Section */}
            <div className="timestamp-category">
              <button 
                className={`category-button ${activeSections.movement ? 'active' : ''}`}
                onClick={() => toggleSection('movement')}
              >
                <div className="category-header">
                  <span className="category-label">Movement</span>
                  <span className="interval-count">
                    {movementStats.count} intervals
                  </span>
                </div>
              </button>
              
              {activeSections.movement && (
                <div className="category-content">
                  {/* Summary statistics */}
                  <div className="summary-stats">
                    <div className="stat-item">
                      <span className="stat-label">Min Duration:</span> 
                      <span className="stat-value">{movementStats.min}s</span>
                    </div>
                    <div className="stat-item">
                      <span className="stat-label">Max Duration:</span> 
                      <span className="stat-value">{movementStats.max}s</span>
                    </div>
                    <div className="stat-item">
                      <span className="stat-label">Average Duration:</span> 
                      <span className="stat-value">{movementStats.avg}s</span>
                    </div>
                  </div>
                  
                  {/* Timestamp intervals */}
                  <div className="interval-list">
                    {Array.isArray(timestamps.movement) && timestamps.movement.map((interval, index) => (
                      <div key={index} className="timestamp-interval">
                        <span className="interval-number">{index + 1}.</span>
                        <div className="interval-details">
                          <div className="timestamp-value">{interval[0].toFixed(2)}s</div>
                          <div className="timestamp-arrow">→</div>
                          <div className="timestamp-value">{interval[1].toFixed(2)}s</div>
                        </div>
                        <span className="interval-duration">
                          ({(interval[1] - interval[0]).toFixed(2)}s)
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Fastforward Section */}
            <div className="timestamp-category">
              <button 
                className={`category-button ${activeSections.fastforward ? 'active' : ''}`}
                onClick={() => toggleSection('fastforward')}
              >
                <div className="category-header">
                  <span className="category-label">Fastforward</span>
                  <span className="interval-count">
                    {fastforwardStats.count} intervals
                  </span>
                </div>
              </button>
              
              {activeSections.fastforward && (
                <div className="category-content">
                  {/* Summary statistics */}
                  <div className="summary-stats">
                    <div className="stat-item">
                      <span className="stat-label">Min Duration:</span> 
                      <span className="stat-value">{fastforwardStats.min}s</span>
                    </div>
                    <div className="stat-item">
                      <span className="stat-label">Max Duration:</span> 
                      <span className="stat-value">{fastforwardStats.max}s</span>
                    </div>
                    <div className="stat-item">
                      <span className="stat-label">Average Duration:</span> 
                      <span className="stat-value">{fastforwardStats.avg}s</span>
                    </div>
                  </div>
                  
                  {/* Timestamp intervals */}
                  <div className="interval-list">
                    {Array.isArray(timestamps.fastforward) && timestamps.fastforward.map((interval, index) => (
                      <div key={index} className="timestamp-interval">
                        <span className="interval-number">{index + 1}.</span>
                        <div className="interval-details">
                          <div className="timestamp-value">{interval[0].toFixed(2)}s</div>
                          <div className="timestamp-arrow">→</div>
                          <div className="timestamp-value">{interval[1].toFixed(2)}s</div>
                        </div>
                        <span className="interval-duration">
                          ({(interval[1] - interval[0]).toFixed(2)}s)
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default TimestampSidebar;