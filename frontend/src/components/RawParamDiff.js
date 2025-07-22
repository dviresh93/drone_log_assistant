import React, { useState, useEffect, useRef } from 'react';
import './RawParamDiff.css';

const RawParamDiff = ({ rawDiffData, summary }) => {
  const [currentFilter, setCurrentFilter] = useState('all');
  const [isScrolling, setIsScrolling] = useState(false);
  const leftPanelRef = useRef(null);
  const rightPanelRef = useRef(null);

  // Filter data based on current filter
  const getFilteredEntries = () => {
    if (!rawDiffData || !Array.isArray(rawDiffData)) {
      return [];
    }

    let filtered = rawDiffData;
    
    if (currentFilter === 'modified') {
      filtered = rawDiffData.filter(item => item.status === 'modified');
    } else if (currentFilter === 'different') {
      filtered = rawDiffData.filter(item => item.status === 'different');
    } else if (currentFilter === 'unknown') {
      filtered = rawDiffData.filter(item => item.status === 'left-only' || item.status === 'right-only');
    }
    
    return filtered.sort((a, b) => a.name.localeCompare(b.name));
  };

  // Synchronized scrolling
  const syncScroll = (sourceRef, targetRef) => {
    if (isScrolling) return;
    
    setIsScrolling(true);
    if (targetRef.current && sourceRef.current) {
      targetRef.current.scrollTop = sourceRef.current.scrollTop;
    }
    
    setTimeout(() => {
      setIsScrolling(false);
    }, 10);
  };

  const handleLeftScroll = () => {
    syncScroll(leftPanelRef, rightPanelRef);
  };

  const handleRightScroll = () => {
    syncScroll(rightPanelRef, leftPanelRef);
  };

  const createParameterRow = (entry, side) => {
    let rowClass = '';
    let content = '';
    
    if (entry.status === 'same') {
      rowClass = 'row-same';
      const value = entry.current_value !== null ? entry.current_value : entry.production_value;
      content = `${entry.name}: ${value}`;
    } else if (entry.status === 'modified') {
      rowClass = 'row-modified';
      const value = side === 'left' ? entry.current_value : entry.production_value;
      content = `${entry.name}: ${value}`;
    } else if (entry.status === 'different') {
      rowClass = 'row-different';
      const value = side === 'left' ? entry.current_value : entry.production_value;
      content = `${entry.name}: ${value}`;
    } else if (entry.status === 'left-only') {
      if (side === 'left') {
        rowClass = 'row-unknown';
        content = `${entry.name}: ${entry.current_value}`;
      } else {
        rowClass = 'row-missing';
        content = `${entry.name}: (not present)`;
      }
    } else if (entry.status === 'right-only') {
      if (side === 'right') {
        rowClass = 'row-unknown';
        content = `${entry.name}: ${entry.production_value}`;
      } else {
        rowClass = 'row-missing';
        content = `${entry.name}: (not present)`;
      }
    }
    
    return { rowClass, content };
  };

  const filteredEntries = getFilteredEntries();

  if (!rawDiffData || !Array.isArray(rawDiffData)) {
    return <div className="raw-param-diff-error">No parameter diff data available</div>;
  }

  return (
    <div className="raw-param-diff">
      {/* Toolbar */}
      <div className="raw-param-toolbar">
        <div className="file-info">
          <span className="file-label">Current Log vs Production Default</span>
        </div>
        
        <div className="stats">
          <div 
            className={`stat-item filter-all ${currentFilter === 'all' ? 'active' : ''}`}
            onClick={() => setCurrentFilter('all')}
          >
            All: <span>{summary?.total_params || 0}</span>
          </div>
          <div 
            className={`stat-item stat-modified ${currentFilter === 'modified' ? 'active' : ''}`}
            onClick={() => setCurrentFilter('modified')}
          >
            Modified: <span>{summary?.modified || 0}</span>
          </div>
          <div 
            className={`stat-item stat-different ${currentFilter === 'different' ? 'active' : ''}`}
            onClick={() => setCurrentFilter('different')}
          >
            Different: <span>{summary?.different || 0}</span>
          </div>
          <div 
            className={`stat-item stat-unknown ${currentFilter === 'unknown' ? 'active' : ''}`}
            onClick={() => setCurrentFilter('unknown')}
          >
            Unknown: <span>{summary?.unknown || 0}</span>
          </div>
        </div>
      </div>

      {/* Diff Container */}
      <div className="raw-diff-container">
        <div className="file-panel">
          <div className="panel-header">Current Log</div>
          <div 
            className="panel-content sync-scroll" 
            ref={leftPanelRef}
            onScroll={handleLeftScroll}
          >
            {filteredEntries.length === 0 ? (
              <div className="empty-state">No parameters match current filter</div>
            ) : (
              filteredEntries.map((entry, index) => {
                const { rowClass, content } = createParameterRow(entry, 'left');
                return (
                  <div key={`left-${index}`} className={`param-row ${rowClass}`}>
                    {content}
                  </div>
                );
              })
            )}
          </div>
        </div>
        
        <div className="file-panel">
          <div className="panel-header">Production Default</div>
          <div 
            className="panel-content sync-scroll" 
            ref={rightPanelRef}
            onScroll={handleRightScroll}
          >
            {filteredEntries.length === 0 ? (
              <div className="empty-state">No parameters match current filter</div>
            ) : (
              filteredEntries.map((entry, index) => {
                const { rowClass, content } = createParameterRow(entry, 'right');
                return (
                  <div key={`right-${index}`} className={`param-row ${rowClass}`}>
                    {content}
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>

      {/* Legend */}
      <div className="raw-param-legend">
        <div className="legend-item">
          <div className="legend-color row-modified"></div>
          <span>Blue: Same parameter, slightly different values</span>
        </div>
        <div className="legend-item">
          <div className="legend-color row-different"></div>
          <span>Red: Same parameter, very different values</span>
        </div>
        <div className="legend-item">
          <div className="legend-color row-unknown"></div>
          <span>Green: Parameter exists in one file only</span>
        </div>
      </div>
    </div>
  );
};

export default RawParamDiff; 