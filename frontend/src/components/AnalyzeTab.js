import React from 'react';
import TabContainer from './TabContainer';
import { ANALYZE_CONTENT_KEYS } from '../constants/tabMappings';

const AnalyzeTab = ({ 
  results, 
  selectedContentKey, 
  setSelectedContentKey,
  timestamps,
  isRightSidebarOpen,
  setIsRightSidebarOpen,
  isFileUploaded,
  setIsAIAssistSelected,
  activeMainTab,
  setActiveMainTab,
  summaryCache
}) => {
  return (
    <TabContainer
      tabType="analyze"
      contentKeyMapping={ANALYZE_CONTENT_KEYS}
      results={results}
      selectedContentKey={selectedContentKey}
      setSelectedContentKey={setSelectedContentKey}
      timestamps={timestamps}
      isRightSidebarOpen={isRightSidebarOpen}
      setIsRightSidebarOpen={setIsRightSidebarOpen}
      isFileUploaded={isFileUploaded}
      setIsAIAssistSelected={setIsAIAssistSelected}
      activeMainTab={activeMainTab}
      setActiveMainTab={setActiveMainTab}
      summaryCache={summaryCache}
    />
  );
};

export default AnalyzeTab; 