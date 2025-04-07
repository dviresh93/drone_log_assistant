import React from 'react';
import './TabContainer.css';
import KeyValueTable from './KeyValueTable';
import { getDisplayNameForContentKey } from '../config/appConfig';

const TabContainer = ({ 
  tabType,
  contentKeyMapping, 
  results, 
  selectedContentKey, 
  setSelectedContentKey,
  timestamps,
  isRightSidebarOpen,
  setIsRightSidebarOpen
}) => {
  // Find the relevant data based on selectedContentKey
  const selectedData = selectedContentKey ? 
    results.find(item => item.key === selectedContentKey)?.value :
    null;
  
  return (
    <div className="tab-container">
      <div className="tab-content">
        {selectedData ? (
          <>
            <h2 className="content-header">
              {getDisplayNameForContentKey(tabType, selectedContentKey)}
            </h2>
            <KeyValueTable 
              data={selectedData} 
              timestamps={timestamps} 
              showTimestamps={isRightSidebarOpen}
              onToggleTimestamps={() => setIsRightSidebarOpen(!isRightSidebarOpen)}
            />
          </>
        ) : (
          <div className="no-data-message">Select an item from the sidebar to view details</div>
        )}
      </div>
    </div>
  );
};

export default TabContainer; 