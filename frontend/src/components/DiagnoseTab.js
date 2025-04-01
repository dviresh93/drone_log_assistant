import React from 'react';
import TabContainer from './TabContainer';
import { DIAGNOSE_TABS, DIAGNOSE_CONTENT_KEYS } from '../constants/tabMappings';

const DiagnoseTab = ({ results, selectedContentKey, setSelectedContentKey }) => {
  return (
    <TabContainer
      tabs={DIAGNOSE_TABS}
      activeTabId="firmware"
      contentKeyMapping={DIAGNOSE_CONTENT_KEYS}
      results={results}
      selectedContentKey={selectedContentKey}
      setSelectedContentKey={setSelectedContentKey}
    />
  );
};

export default DiagnoseTab;