import React from 'react';
import TabContainer from './TabContainer';
import { HEALTHCHECK_CONTENT_KEYS } from '../constants/tabMappings';

const HealthCheckTab = ({ 
  results, 
  selectedContentKey, 
  setSelectedContentKey,
  timestamps,
  isRightSidebarOpen,
  setIsRightSidebarOpen
}) => {
  return (
    <TabContainer
      tabType="healthCheck"
      contentKeyMapping={HEALTHCHECK_CONTENT_KEYS}
      results={results}
      selectedContentKey={selectedContentKey}
      setSelectedContentKey={setSelectedContentKey}
      timestamps={timestamps}
      isRightSidebarOpen={isRightSidebarOpen}
      setIsRightSidebarOpen={setIsRightSidebarOpen}
    />
  );
};

export default HealthCheckTab; 