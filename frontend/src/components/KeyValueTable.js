import React from 'react';
import './KeyValueTable.css';

function KeyValueTable({ data }) {
  console.log("KeyValueTable data:", data);

  const handleDownload = async (filePath) => {
    try {
      console.log('Attempting to download file:', filePath);
      const response = await fetch('/download_param_diff');
      
      if (!response.ok) {
        const errorData = await response.json();
        console.error('Download failed:', errorData);
        throw new Error(errorData.error || 'Download failed');
      }
      
      const blob = await response.blob();
      console.log('Received blob:', blob);
      
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filePath.split('/').pop();
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (error) {
      console.error('Error during download:', error);
      alert(`Failed to download the parameter difference file: ${error.message}`);
    }
  };

  const renderValue = (key, value) => {
    console.log("Rendering key:", key, "value:", value);

    // If the value is an object and has a "value" property (nested structure)
    if (value && typeof value === 'object' && 'value' in value) {
      return renderValue(key, value.value);
    }

    // If the value is an object (for nested parameters)
    if (typeof value === 'object' && value !== null) {
      return Object.entries(value).map(([subKey, subValue]) => (
        <div key={`${key}-${subKey}`} className="table-row">
          <div className="table-cell key">{subKey}</div>
          <div className="table-cell value">
            {subKey === "Download Report" ? (
              <button 
                onClick={() => handleDownload(subValue)} 
                className="download-button"
              >
                Download Parameter Report
              </button>
            ) : (
              String(subValue)
            )}
          </div>
        </div>
      ));
    }
    
    // For non-object values
    return (
      <div key={key} className="table-row">
        <div className="table-cell key">{key}</div>
        <div className="table-cell value">{String(value)}</div>
      </div>
    );
  };

  return (
    <div className="key-value-table">
      {Object.entries(data).map(([key, value]) => renderValue(key, value))}
    </div>
  );
}

export default KeyValueTable;
