import React, { useState } from 'react';
import { createPortal } from 'react-dom';

const KeyValueTable = ({ data }) => {
  const valueStatus = data.value_status || {};
  const [openDropdown, setOpenDropdown] = useState(null);
  const [dropdownPosition, setDropdownPosition] = useState(null);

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

  const getValueCount = (value) => {
    if (typeof value === 'string' && value.includes('ts:')) {
      const pairs = value.match(/ts: (\d+\.?\d*), value: ([^,\n]+)/g) || [];
      return pairs.length;
    }
    return typeof value === 'boolean' || typeof value === 'number' ? 1 : 0;
  };

  const formatValue = (value, isOpen) => {
    // For parameter diffs
    const paramDiffs = parseParamDiffs(value);
    if (paramDiffs) {
      const paramCount = Object.keys(paramDiffs).length;
      return (
        <>
          <div className="value-wrapper">
            <div>{paramCount} parameters changed</div>
          </div>
          {isOpen && (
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
          )}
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

        // Determine if this is an error state
        const hasErrors = pairs.length > 0;  // or whatever your error condition is

        return (
          <>
            <div className="value-wrapper">
              <div style={{ color: '#ef4444', backgroundColor: 'rgba(239, 68, 68, 0.1)', padding: '4px 8px', borderRadius: '4px' }}>
                {pairs.length} errors Min: {minValue.toFixed(2)} (at {minEntry.ts.toFixed(2)}) 
                Max: {maxValue.toFixed(2)} (at {maxEntry.ts.toFixed(2)}) Mean: {meanValue.toFixed(2)}
              </div>
            </div>
            {isOpen && (
              <div className="dropdown-wrapper">
                <div className="expanded-cell-content">
                  <div style={{ maxHeight: '400px', overflow: 'auto' }}>
                    <table className="timestamp-table">
                      <thead>
                        <tr>
                          <th>Timestamp</th>
                          <th>Value</th>
                        </tr>
                      </thead>
                      <tbody>
                        {entries.map((entry, index) => {
                          const rowHasError = entry.value <= 0; // or whatever your error condition is
                          return (
                            <tr 
                              key={index} 
                              style={rowHasError ? {
                                backgroundColor: 'rgba(239, 68, 68, 0.1)',
                                color: '#ef4444'
                              } : {}}
                            >
                              <td>{entry.ts.toFixed(2)}</td>
                              <td style={rowHasError ? { color: '#ef4444' } : {}}>
                                {entry.value.toFixed(2)}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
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
          <div className="value-wrapper">
            <div>Click to view errors</div>
          </div>
          {isOpen && (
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
          )}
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
      Object.entries(obj).forEach(([key, value]) => {
        if (key === 'status' || key === 'value_status') return;
        if (typeof value === 'string' && value.includes('logs/param_diff')) return;
        
        const fullKey = parentKey ? `${parentKey}.${key}` : key;
        const displayKey = fullKey.replace(/^value\./, '');
        const hasRedDot = valueStatus && valueStatus[fullKey] === false;
        const valueCount = getValueCount(value);
        
        rows.push(
          <tr key={fullKey}>
            <td className="key-cell">
              <div className="key-content">
                {displayKey}
                {hasRedDot && <span className="status-indicator"></span>}
              </div>
            </td>
            <td 
              className={`value-cell ${openDropdown === fullKey ? 'active' : ''}`}
              onClick={(e) => {
                const rect = e.currentTarget.getBoundingClientRect();
                if (openDropdown === fullKey) {
                  setDropdownPosition(null);
                  setOpenDropdown(null);
                } else {
                  setDropdownPosition({
                    top: rect.bottom + window.scrollY,
                    left: rect.left,
                    width: rect.width
                  });
                  setOpenDropdown(fullKey);
                }
              }}
            >
              <div className="value-cell-wrapper">
                {formatValue(value, openDropdown === fullKey)}
              </div>
            </td>
          </tr>
        );
      });
    };

    traverse(data);
    return rows;
  };

  return (
    <table className="key-value-table">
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
  );
};

export default KeyValueTable;