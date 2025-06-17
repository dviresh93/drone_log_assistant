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
  
  console.log('Sidebar items:', validItems ? validItems.map(item => ({
    key: item?.key,
    hasNull: item?.key === null || item?.key === undefined
  })) : 'No items');
  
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
        >
          AI Summary
        </button>
      )}
    </div>
  );
};

export default React.memo(Sidebar); // Use memo to prevent unnecessary re-renders
