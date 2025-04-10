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
  
  console.log('Sidebar items:', items ? items.map(item => ({
    key: item?.key,
    hasNull: item?.key === null || item?.key === undefined
  })) : 'No items');
  
  return (
    <div className="sidebar-content">
      {items.map((item) => {
        if (item.key === null || item.key === undefined) {
          console.error('NULL KEY detected in Sidebar item:', {
            item,
            activeTab,
            stack: new Error().stack
          });
          return null;
        }
        
        return (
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
        );
      })}
      
      {isFileUploaded && (
        <button
          onClick={onAIAssistClick}
          className={`ai-assist-button ${isAIAssistSelected ? 'active' : ''}`}
        >
          AI Assist
        </button>
      )}
    </div>
  );
};

export default Sidebar;
