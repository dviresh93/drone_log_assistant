import React from 'react';

const BatchModeToggle = ({ isBatchMode, onToggle }) => {
  return (
    <label className="toggle-switch">
      <input
        type="checkbox"
        checked={isBatchMode}
        onChange={onToggle}
      />
      <span className="toggle-slider"></span>
    </label>
  );
};

export default BatchModeToggle; 