import React from 'react';
import TabContainer from './TabContainer';
import { HEALTHCHECK_TABS, HEALTHCHECK_CONTENT_KEYS } from '../constants/tabMappings';
import './HealthCheckTab.css';

const HealthCheckTab = ({ results, selectedContentKey, setSelectedContentKey }) => {
  return (
    <TabContainer
      tabs={HEALTHCHECK_TABS}
      activeTabId="firmware"
      contentKeyMapping={HEALTHCHECK_CONTENT_KEYS}
      results={results}
      selectedContentKey={selectedContentKey}
      setSelectedContentKey={setSelectedContentKey}
    />
  );
};

export default HealthCheckTab; 