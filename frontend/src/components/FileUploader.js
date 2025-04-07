import React from 'react';

const FileUploader = ({ 
  isBatchMode, 
  setIsBatchMode, 
  handleFileUpload, 
  fileName 
}) => {
  return (
    <div className="upload-group">
      <button 
        onClick={() => {
          if (isBatchMode) {
            document.getElementById('folderInput').click();
          } else {
            document.getElementById('fileInput').click();
          }
        }}
        className="upload-button"
      >
        Upload ULog
      </button>
      
      <label className="toggle-switch">
        <input
          type="checkbox"
          checked={isBatchMode}
          onChange={(e) => setIsBatchMode(e.target.checked)}
        />
        <span className="toggle-slider"></span>
      </label>
      <span className="mode-label">{isBatchMode ? 'Batch' : 'Single'}</span>
      
      <input 
        type="file" 
        id="fileInput" 
        accept=".ulg"
        onChange={handleFileUpload} 
        style={{ display: 'none' }} 
      />
      
      <input 
        type="file"
        id="folderInput"
        onChange={handleFileUpload}
        style={{ display: 'none' }}
        webkitdirectory=""
        directory=""
        multiple
      />
      
      {fileName && (
        <div className="file-info">
          <span className="file-label">File Name:</span>
          <span className="filename-display" title={fileName}>
            {fileName.length > 12 ? 
              `${fileName.slice(0, 8)}...${fileName.slice(-4)}` : 
              fileName}
          </span>
        </div>
      )}
    </div>
  );
};

export default FileUploader;
