import React from 'react';
import '../KeyValueTable.css';

const KeyValueTable = ({ data }) => {
  const valueStatus = data.value_status || {};

  const formatTimestampValue = (value) => {
    // Parse all timestamp-value pairs
    const pairs = value.match(/ts: (\d+\.?\d*), value: (\S+)/g);
    if (!pairs) return <div className="value-wrapper">{value}</div>;
  
    const entries = pairs.map(pair => {
      // Remove underscore since we don't use it
      const [timestamp, val] = pair.match(/ts: (\d+\.?\d*), value: (\S+)/).slice(1);
      return { ts: timestamp, value: val };
    });
  
    return (
      <div className="value-wrapper timestamp-container">
        <div className="timestamp-header">
          <span>Timestamp</span>
          <span>Value</span>
        </div>
        {entries.map((entry, index) => (
          <div key={index} className="timestamp-row">
            <span className="ts">{entry.ts}</span>
            <span className="val">{entry.value}</span>
          </div>
        ))}
      </div>
    );
  };

  const formatParamDiffValue = (value) => {
    // Check if this is a param diff message
    if (typeof value === 'string' && value.includes('Flight critical params changed!')) {
      try {
        // Extract everything between the brackets
        const match = value.match(/\[(.*)\]/);
        if (match) {
          const jsonStr = `[${match[1]}]`;
          // Parse the string, replacing single quotes with double quotes
          const paramData = JSON.parse(jsonStr.replace(/'/g, '"'));
          
          return (
            <div className="value-wrapper params-container">
              <div className="param-header">
                <span>Parameter</span>
                <span>Current Value</span>
                <span>Default Value</span>
              </div>
              {paramData.map((param, index) => {
                const [[paramName, values]] = Object.entries(param);
                return (
                  <div key={index} className="param-row">
                    <span className="param-name">{paramName}</span>
                    <span className="param-value">{values[0]}</span>
                    <span className="param-value">{values[1]}</span>
                  </div>
                );
              })}
            </div>
          );
        }
      } catch (e) {
        console.error('Error parsing param diff:', e);
        return <div className="value-wrapper">{value}</div>;
      }
    }
    
    // If it's a timestamp string, use formatTimestampValue
    if (typeof value === 'string' && value.includes('ts:')) {
      return formatTimestampValue(value);
    }
    
    // Default display for other values
    return <div className="value-wrapper">{String(value)}</div>;
  };

  const renderRows = (data, valueStatus) => {
    const rows = [];
    
    const traverse = (obj, parentKey = '') => {
      Object.entries(obj).forEach(([key, value]) => {
        if (key === 'status' || key === 'value_status') return;
        
        const fullKey = parentKey ? `${parentKey}.${key}` : key;
        const displayKey = fullKey.replace(/^value\./, '');
        const hasRedDot = valueStatus && valueStatus[fullKey] === false;
        
        rows.push(
          <tr key={fullKey} className={value === false ? 'needs-attention' : ''}>
            <td>
              {displayKey}
              {hasRedDot && <span className="status-indicator"></span>}
            </td>
            <td>{formatParamDiffValue(value)}</td>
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