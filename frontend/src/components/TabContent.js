import React, { useEffect } from 'react';
import { getDisplayLabel } from '../config/appConfig';

const TabContent = ({ 
  selectedContent, 
  displayOrderMapping, 
  analyzeDisplayOrderMapping,
  activeMainTab 
}) => {
  // Debug logging to verify props
  useEffect(() => {
    console.log('TabContent props:', {
      activeMainTab,
      hasSelectedContent: !!selectedContent,
      contentKeys: selectedContent ? Object.keys(selectedContent).slice(0, 3) : []
    });
  }, [selectedContent, activeMainTab]);

  // Choose the appropriate mapping based on active tab
  const currentMapping = activeMainTab === 'healthCheck' 
    ? displayOrderMapping 
    : analyzeDisplayOrderMapping;
  
  // Function to get display name for a backend key
  const getDisplayName = (backendKey) => {
    // Check if this is a backend key that needs translation
    if (backendKey && backendKey.startsWith('disp_')) {
      return currentMapping[backendKey] || 
        backendKey.replace('disp_', '').replace(/_/g, ' ');
    }
    return backendKey;
  };

  // If no content is selected
  if (!selectedContent) return <div>Select an item to view details</div>;

  return (
    <div className="tab-content">
      <table className="key-value-table">
        <thead>
          <tr>
            <th>Key</th>
            <th>Value</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(selectedContent).map(([key, value]) => (
            <tr key={key}>
              <td>{getDisplayName(key)}</td>
              <td>{typeof value === 'object' ? JSON.stringify(value) : value}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

export default TabContent; 