import React from 'react';
import { getDisplayNameForContentKey } from '../config/appConfig';

const Sidebar = ({ 
  isOpen, 
  isFileUploaded, 
  items, 
  selectedKey, 
  onItemClick, 
  activeTab,
  isAIAssistSelected,
  onAIAssistClick
}) => {
  
  if (!isOpen || !isFileUploaded) return null;
  
  // Filter out any items with null keys before rendering
  const validItems = items.filter(item => item && item.key !== null && item.key !== undefined);
  
  console.log(`Sidebar render [${activeTab}]:`, {
    itemCount: validItems?.length || 0,
    items: validItems?.map(item => item?.key) || [],
    activeTab,
    selectedKey
  });
  
  return (
    <div className="sidebar-content">
      {validItems.map((item) => (
        <button
          key={item.key}
          onClick={() => onItemClick(item.key)}
          className={`
            ${item.value.status ? 'status-success' : 'status-error'}
            ${selectedKey === item.key ? 'active' : ''}
          `}
        >
          {(() => {
            try {
              return getDisplayNameForContentKey(activeTab, item.key);
            } catch (error) {
              console.error('Error in getDisplayNameForContentKey:', {
                error: error.message,
                activeTab,
                key: item.key
              });
              return `Error: ${item.key}`;
            }
          })()}
        </button>
      ))}
      
      {isFileUploaded && (
        <button
          onClick={onAIAssistClick}
          className={`ai-assist-button ${isAIAssistSelected ? 'active' : ''}`}
          aria-label="Open AI Summary"
          title="AI Summary"
        >
          AI Summary
        </button>
      )}
    </div>
  );
};

// Remove React.memo to ensure proper re-rendering when tab changes
export default Sidebar;
