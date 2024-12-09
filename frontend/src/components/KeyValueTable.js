import React from 'react';
import '../KeyValueTable.css';

const renderRows = (data, valueStatus) => {
  const rows = [];

  const traverse = (obj, parentKey = '') => {
    Object.entries(obj).forEach(([key, value]) => {
      if (key === 'status' || key === 'value_status') return; // Skip rows with the key 'status' or 'value_status'
      const fullKey = parentKey ? `${parentKey}.${key}` : key;
      const displayKey = fullKey.replace(/^value\./, ''); // Remove 'value.' prefix
      if (typeof value === 'object' && value !== null) {
        traverse(value, fullKey);
      } else {
        const hasRedDot = valueStatus && valueStatus[fullKey] === false;
        // KeyValueTable.js
        // Only change this part in the renderRows function where the table cell is rendered:
        rows.push(
          <tr key={fullKey} className={value === false ? 'needs-attention' : ''}>
            <td>
              {displayKey}
              {hasRedDot && <span className="status-indicator"></span>}
            </td>
            <td>
              <div className="value-wrapper">
                {String(value)}
              </div>
            </td>
          </tr>
        );
      }
    });
  };

  traverse(data);
  return rows;
};

const KeyValueTable = ({ data }) => {
  const valueStatus = data.value_status || {};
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