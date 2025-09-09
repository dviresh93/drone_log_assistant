import React from 'react';
import TabContent from './TabContent';

const MainContent = ({
  activeMainTab,
  selectedContentKey,
  results,
  displayOrderMapping,
  analyzeDisplayOrderMapping,
  handleTabChange
}) => {
  // Get the content based on selectedContentKey
  const selectedContent = selectedContentKey ? 
    results.find(item => item.key === selectedContentKey)?.value : null;
  
  return (
    <div className="main-content">
      {/* Remove duplicate tab buttons - they're already in App.js */}
      
      {/* Only display the appropriate key-value pairs for the selected content */}
      {selectedContent ? (
        <TabContent
          selectedContent={selectedContent}
          displayOrderMapping={displayOrderMapping}
          analyzeDisplayOrderMapping={analyzeDisplayOrderMapping}
          activeMainTab={activeMainTab}
        />
      ) : (
        <div>Select an item from the sidebar to view details</div>
      )}
    </div>
  );
};

export default MainContent;