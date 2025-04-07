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
  
  return (
    <div className="sidebar-content">
      {items.map((item) => (
        <button
          key={item.key}
          onClick={() => onItemClick(item.key)}
          className={`
            ${item.value.status ? 'status-success' : 'status-error'}
            ${selectedKey === item.key ? 'active' : ''}
          `}
        >
          {getDisplayNameForContentKey(activeTab, item.key)}
        </button>
      ))}
      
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
