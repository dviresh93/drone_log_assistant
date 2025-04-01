import React from 'react';
import TabContainer from './TabContainer';
import { ANALYZE_CONTENT_KEYS } from '../constants/tabMappings';

const AnalyzeTab = ({ results, selectedContentKey, setSelectedContentKey }) => {
  return (
    <TabContainer
      contentKeyMapping={ANALYZE_CONTENT_KEYS}
      results={results}
      selectedContentKey={selectedContentKey}
      setSelectedContentKey={setSelectedContentKey}
    />
  );
};

export default AnalyzeTab; 