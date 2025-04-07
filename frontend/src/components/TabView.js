import React from 'react';
import TabContainer from './TabContainer';

const TabView = ({ 
  tabType, 
  contentKeyMapping, 
  results, 
  selectedContentKey, 
  setSelectedContentKey,
  timestamps,
  isRightSidebarOpen,
  setIsRightSidebarOpen 
}) => {
  return (
    <TabContainer
      contentKeyMapping={contentKeyMapping}
      results={results}
      selectedContentKey={selectedContentKey}
      setSelectedContentKey={setSelectedContentKey}
      timestamps={timestamps}
      isRightSidebarOpen={isRightSidebarOpen}
      setIsRightSidebarOpen={setIsRightSidebarOpen}
    />
  );
};

export default TabView;
