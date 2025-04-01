import React from 'react';
import './TabContainer.css';
import KeyValueTable from './KeyValueTable';

const TabContainer = ({ 
  contentKeyMapping, 
  results, 
  selectedContentKey, 
  setSelectedContentKey 
}) => {
  // Find the relevant data based on selectedContentKey
  const selectedData = selectedContentKey ? 
    results.find(item => item.key === selectedContentKey)?.value :
    null;
  
  return (
    <div className="tab-container">
      <div className="tab-content">
        {selectedData ? 
          <KeyValueTable data={selectedData} /> : 
          <div className="no-data-message">No data available</div>
        }
      </div>
    </div>
  );
};

export default TabContainer; 