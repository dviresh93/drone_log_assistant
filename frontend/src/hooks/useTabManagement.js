import { useState, useEffect } from 'react';

export const useTabManagement = (initialTab, initialContentKeys) => {
  const [activeTab, setActiveTab] = useState(initialTab);
  const [selectedContentKey, setSelectedContentKey] = useState(
    initialContentKeys?.[initialTab] || null
  );
  const [lastTabKeys, setLastTabKeys] = useState(initialContentKeys || {});

  // Ensure content key updates are handled properly
  const handleTabChange = (tabName) => {
    console.log('Changing tab to:', tabName);
    setActiveTab(tabName);
    
    // Restore the last selected content key for the tab
    if (lastTabKeys[tabName]) {
      console.log('Restoring content key:', lastTabKeys[tabName]);
      setSelectedContentKey(lastTabKeys[tabName]);
    }
  };

  const handleContentKeyChange = (contentKey) => {
    console.log('Changing content key to:', contentKey);
    if (contentKey !== selectedContentKey) {
      setSelectedContentKey(contentKey);
      
      // Update the last selected key for current tab
      setLastTabKeys(prev => ({
        ...prev,
        [activeTab]: contentKey
      }));
    }
  };

  // Debugging effect to track state changes
  useEffect(() => {
    console.log('Tab management state:', {
      activeTab,
      selectedContentKey,
      lastTabKeys
    });
  }, [activeTab, selectedContentKey, lastTabKeys]);

  return {
    activeTab,
    selectedContentKey,
    lastTabKeys,
    handleTabChange,
    handleContentKeyChange
  };
};
