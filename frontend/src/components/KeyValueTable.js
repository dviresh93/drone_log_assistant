import React, { useState, useEffect } from 'react';
import './KeyValueTable.css';
import RawParamDiff from './RawParamDiff';

const errorStyles = `
  .error-highlight {
    color: #ff5555;
    background-color: rgba(255, 0, 0, 0.1);
    padding: 4px 8px;
    border-radius: 4px;
  }
  
  .error-row {
    background-color: rgba(255, 0, 0, 0.05);
  }
  
  .error-row td {
    color: #ff5555;
  }
`;

const KeyValueTable = ({ data }) => {
  const [openDropdown, setOpenDropdown] = useState(null);
  const valueStatus = data.value_status || {};

  useEffect(() => {
    const style = document.createElement('style');
    style.textContent = errorStyles;
    document.head.appendChild(style);
    
    return () => {
      document.head.removeChild(style);
    };
  }, []);

  const parseParamDiffs = (value) => {
    if (typeof value !== 'string') return null;
    const paramList = value.match(/\{'[^']+': \[[^\]]+\]}/g);
    if (!paramList) return null;

    const params = {};
    paramList.forEach(param => {
      const paramMatch = param.match(/'([^']+)': \[([^\]]+)\]/);
      if (paramMatch) {
        const [, name, values] = paramMatch;
        const [current, defaultVal] = values.split(',').map(v => v.trim());
        params[name] = { current, default: defaultVal };
      }
    });
    return params;
  };

  const formatValue = (value, isOpen) => {
    const paramDiffs = parseParamDiffs(value);
    if (paramDiffs) {
      const paramCount = Object.keys(paramDiffs).length;
      return (
        <>
          <div style={{ color: '#ef4444', backgroundColor: 'rgba(239, 68, 68, 0.1)', padding: '4px 8px', borderRadius: '4px' }}>
            {paramCount} parameters changed
          </div>
          <div className="dropdown-wrapper">
            <div className="expanded-cell-content">
              <div className="table-container">
                <table className="param-diff-table">
                  <thead>
                    <tr>
                      <th>Parameter</th>
                      <th>Current</th>
                      <th>Default</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(paramDiffs).map(([param, values]) => (
                      <tr key={param}>
                        <td>{param}</td>
                        <td>{values.current}</td>
                        <td>{values.default}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </>
      );
    }
  
    // For timestamp-based entries
    if (typeof value === 'string' && value.includes('ts:')) {
      const pairs = value.match(/ts: (\d+\.?\d*), value: ([^,\n]+)/g) || [];
      if (pairs.length > 0) {
        const entries = pairs.map(pair => {
          const [, timestamp, value] = pair.match(/ts: (\d+\.?\d*), value: ([^,\n]+)/);
          return { ts: parseFloat(timestamp), value: parseFloat(value) };
        });

        // Calculate statistics
        const values = entries.map(e => e.value).filter(v => !isNaN(v));
        const minValue = Math.min(...values);
        const maxValue = Math.max(...values);
        const meanValue = values.reduce((a, b) => a + b, 0) / values.length;
        
        const minEntry = entries.find(e => e.value === minValue);
        const maxEntry = entries.find(e => e.value === maxValue);
        
        // Always use error-highlight for timestamp entries with errors
        const hasErrors = pairs.length > 0;

        return (
          <>
            <div className="value-wrapper">
              <div className={hasErrors ? "error-highlight" : ""}>
                {pairs.length} errors Min: {minValue.toFixed(2)} (at {minEntry.ts.toFixed(2)}) 
                Max: {maxValue.toFixed(2)} (at {maxEntry.ts.toFixed(2)}) Mean: {meanValue.toFixed(2)}
              </div>
            </div>
            {isOpen && (
              <div className="expanded-cell-content">
                <div className="scrollable-table-container">
                  <table className="timestamp-table">
                    <thead>
                      <tr>
                        <th>Timestamp</th>
                        <th>Value</th>
                      </tr>
                    </thead>
                    <tbody>
                      {entries.map((entry, index) => (
                        <tr key={index} className="error-row">
                          <td>{entry.ts.toFixed(2)}</td>
                          <td className="error-value">{entry.value.toFixed(2)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </>
        );
      }
    }
  
    // For error messages
    if (Array.isArray(value)) {
      return (
        <>
          <div style={{ color: '#ef4444', backgroundColor: 'rgba(239, 68, 68, 0.1)', padding: '4px 8px', borderRadius: '4px' }}>
            {value.length} errors
          </div>
          <div className="expanded-cell-content">
            <div className="error-container">
              {value.map((msg, index) => (
                <div key={index} className="error-message">
                  <span className="error-bullet">•</span>
                  {msg}
                </div>
              ))}
            </div>
          </div>
        </>
      );
    }
  
    // For single values
    const isFailed = value === false || value === 0 || value <= 0;
    return (
      <div className="value-wrapper single-value">
        <span className={`value ${isFailed ? 'failed' : ''}`}>{String(value)}</span>
      </div>
    );
  };

  const renderRows = (data, valueStatus) => {
    const rows = [];
    
    const traverse = (obj, parentKey = '') => {
      if (!obj || typeof obj !== 'object') {
        console.warn('Invalid data structure:', obj);
        return;
      }

      Object.entries(obj).forEach(([key, value]) => {
        if (key === 'status' || key === 'value_status') return;
        if (typeof value === 'string' && value.includes('logs/param_diff')) return;
        if (key === obj.title) return;
        
        const fullKey = parentKey ? `${parentKey}.${key}` : key;
        const displayKey = fullKey.replace(/^value\./, '');
        const hasRedDot = valueStatus && valueStatus[fullKey] === false;
        
        // Enhanced error detection
        const isError = 
          key === 'Error' || 
          key.startsWith('Error ') || 
          (typeof value === 'string' && value.includes('errors')) ||
          (typeof value === 'string' && value.toLowerCase().includes('error')) ||
          (typeof value === 'string' && value.includes('Min:') && value.includes('Max:') && value.includes('errors'));
        
        const className = isError ? 'error-row' : '';
        
        // Format the value display
        const displayValue = value === undefined ? 'No error details available' : value;
        
        rows.push(
          <tr key={fullKey} className={className}>
            <td className="key-cell">
              <div className="key-content">
                {displayKey}
                {hasRedDot && <span className="status-indicator"></span>}
              </div>
            </td>
            <td 
              className={`value-cell ${openDropdown === fullKey ? 'active' : ''} ${isError ? 'error-cell' : ''}`}
              onClick={() => setOpenDropdown(openDropdown === fullKey ? null : fullKey)}
            >
              <div className="value-cell-wrapper">
                {formatValue(displayValue, openDropdown === fullKey)}
              </div>
            </td>
          </tr>
        );
      });
    };

    // Ensure we have a valid object to traverse
    if (data && typeof data === 'object') {
      traverse(data);
    } else {
      console.warn('Invalid data passed to KeyValueTable:', data);
      rows.push(
        <tr key="error">
          <td className="key-cell">Error</td>
          <td className="value-cell">
            <div className="value-cell-wrapper">
              Invalid data format
            </div>
          </td>
        </tr>
      );
    }
    
    return rows;
  };

  if (!data || Object.keys(data).length === 0) {
    return <div className="no-data">No data available</div>;
  }

  // Check if this is raw parameter diff data
  if (data.value && data.value.param_diff_mode === 'raw') {
    return (
      <RawParamDiff 
        rawDiffData={data.value.raw_diff_data} 
        summary={data.value.summary}
      />
    );
  }

  return (
    <div className="key-value-table">
      <table>
        <thead>
          <tr>
            <th>Key</th>
            <th>Value</th>
          </tr>
        </thead>
        <tbody>
          {renderRows(data.value, valueStatus)}
        </tbody>
      </table>
    </div>
  );
};

export default KeyValueTable;