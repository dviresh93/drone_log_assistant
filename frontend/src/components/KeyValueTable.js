import React from 'react';
import '../KeyValueTable.css';

const KeyValueTable = ({ data }) => {
  const valueStatus = data.value_status || {};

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

  const formatValue = (value) => {
    // For parameter diffs
    const paramDiffs = parseParamDiffs(value);
    if (paramDiffs) {
      const paramCount = Object.keys(paramDiffs).length;
      return (
        <div className="value-wrapper">
          <div>{paramCount} parameters changed</div>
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
      );
    }

    // For timestamp-based entries
    if (typeof value === 'string' && value.includes('ts:')) {
      const pairs = value.match(/ts: (\d+\.?\d*), value: ([^,\n]+)/g) || [];
      if (pairs.length > 0) {
        const entries = pairs.map(pair => {
          const [, timestamp, value] = pair.match(/ts: (\d+\.?\d*), value: ([^,\n]+)/);
          return { ts: timestamp, value };
        });

        return (
          <div className="value-wrapper timestamp-container">
            <div className="timestamp-header">
              <span>Timestamp</span>
              <span>Value</span>
            </div>
            {entries.map((entry, index) => {
              const numValue = parseFloat(entry.value);
              const isFailed = entry.value === 'false' || entry.value === '0' || 
                             (!isNaN(numValue) && numValue <= 0);
              return (
                <div key={index} className={`timestamp-row ${isFailed ? 'failed-row' : ''}`}>
                  <span className="ts">{entry.ts}</span>
                  <span className="val">{entry.value}</span>
                </div>
              );
            })}
          </div>
        );
      }
    }

    // For error messages
    if (typeof value === 'string') {
      // eslint-disable-next-line no-useless-escape
      const messages = value.split(/,(?![^\(]*\))/).map(msg => msg.trim());
      return (
        <div className="value-wrapper error-container">
          {messages.map((msg, index) => (
            <div key={index} className="error-message">
              <span className="error-bullet">•</span>
              {msg}
            </div>
          ))}
        </div>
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
            <td className="value-cell">
              <div className="value-cell-wrapper">
                {valueCount > 0 && (
                  <div className="error-count" title="Number of errors">
                    {valueCount} {valueCount === 1 ? 'error' : 'errors'}
                  </div>
                )}
                {formatValue(value)}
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