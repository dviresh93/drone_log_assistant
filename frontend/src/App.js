import React, { useState } from 'react';
import './App.css';
import KeyValueTable from './components/KeyValueTable';
import Loader from './components/Loader';

// Helper functions
const formatInterval = (interval) => {
  if (!Array.isArray(interval)) return 'Invalid interval';
  const [start, end] = interval;
  return `${start.toFixed(2)}s → ${end.toFixed(2)}s`;
};

const formatIntervalList = (intervals) => {
  if (!Array.isArray(intervals) || intervals.length === 0) return 'No data';
  return intervals.map((interval, index) => (
    <div key={index} className="timestamp-interval">
      <span className="interval-number">{index + 1}.</span>
      <span className="interval-time">{formatInterval(interval)}</span>
      <span className="interval-duration">
        ({(interval[1] - interval[0]).toFixed(2)}s)
      </span>
    </div>
  ));
};





function App() {
  const [results, setResults] = useState([]);
  const [selectedContentKey, setSelectedContentKey] = useState(null);
  const [fileName, setFileName] = useState('');
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const [isFileUploaded, setIsFileUploaded] = useState(false);
  const [loading, setLoading] = useState(false);
  const [isBatchMode, setIsBatchMode] = useState(false);
  const [isTimestampsCollapsed, setIsTimestampsCollapsed] = useState(false);
  const timestamps = results.find(result => result.key === "Timestamps")?.value || {};

  const handleFileUpload = async (event) => {
    if (!event.target.files || event.target.files.length === 0) return;
    
    const formData = new FormData();
    setLoading(true);
  
    try {
      if (isBatchMode) {
        const files = Array.from(event.target.files).filter(file => 
          file.name.toLowerCase().endsWith('.ulg')
        );
        
        if (files.length === 0) {
          alert('No .ulg files found in the selected directory');
          setLoading(false);
          return;
        }
  
        files.forEach((file) => {
          formData.append('customerLog', file);
        });
        
        setFileName(`${files.length} files selected`);
      } else {
        const file = event.target.files[0];
        setFileName(file.name);
        formData.append('customerLog', file);
      }
  
      const response = await fetch('/upload', {
        method: 'POST',
        body: formData,
      });
  
      if (!response.ok) throw new Error('Network response was not ok.');
  
      const data = await response.json();
      setResults(data);
      setIsFileUploaded(true);
      setSelectedContentKey(null);
    } catch (error) {
      console.error('Error uploading files:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = async () => {
    try {
      const response = await fetch('/download_param_diff');
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to download file');
      }
      
      const contentDisposition = response.headers.get('Content-Disposition');
      let filename = 'param_diff.txt';
      if (contentDisposition) {
        const filenameMatch = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
        if (filenameMatch && filenameMatch[1]) {
          filename = filenameMatch[1].replace(/['"]/g, '');
        }
      }
      
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (error) {
      console.error('Error downloading file:', error);
      alert('Failed to download the parameter difference file: ' + error.message);
    }
  };

  const handleDownloadAppLog = async () => {
    try {
      const response = await fetch('/download_app_log');
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to download application log');
      }
      
      const contentDisposition = response.headers.get('Content-Disposition');
      let filename = 'ulog_parser_app_report';
      if (contentDisposition) {
        const filenameMatch = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
        if (filenameMatch && filenameMatch[1]) {
          filename = filenameMatch[1].replace(/['"]/g, '');
        }
      }
      
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (error) {
      console.error('Error downloading application log:', error);
      alert('Failed to download the application log: ' + error.message);
    }
  };

  const handleDownloadBatchLog = async () => {
    try {
      const response = await fetch('/download_batch_log');
      if (!response.ok) throw new Error('Network response was not ok.');
  
      const contentDisposition = response.headers.get('Content-Disposition');
      let filename = 'batch_log.txt';
      if (contentDisposition) {
        const filenameMatch = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
        if (filenameMatch && filenameMatch[1]) {
          filename = filenameMatch[1].replace(/['"]/g, '');
        }
      }
  
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
    } catch (error) {
      console.error('Error downloading batch log:', error);
    }
  };

  const handleButtonClick = (contentKey) => {
    setSelectedContentKey(contentKey);
  };

  const toggleSidebar = () => {
    setIsSidebarOpen(!isSidebarOpen);
  };

  const filteredResults = results.filter(item => 
    item.value !== null && 
    item.key !== "Timestamps"
  );

  const getFirmwareVersion = () => {
    const fwItem = filteredResults.find(item => 
      item.key === 'Validate FW version' && 
      item.value && 
      typeof item.value.value === 'object'
    );
    
    if (fwItem) {
      const version = Object.keys(fwItem.value.value)[0];
      return version;
    }
    return null;
  };

  const renderTimestamps = (timestamps) => {
    return (
      <div className="timestamps-section">
        <div className="timestamps-header">
          <h3>Time Intervals</h3>
        </div>
        <div className="timestamps-content">
          <div className="timestamp-category">
            <div className="category-header">
              <span className="category-label">Hover</span>
              <span className="interval-count">
                {Array.isArray(timestamps.hover) ? timestamps.hover.length : 0} intervals
              </span>
            </div>
            <div className="interval-list">
              {formatIntervalList(timestamps.hover)}
            </div>
          </div>
          
          <div className="timestamp-category">
            <div className="category-header">
              <span className="category-label">Movement</span>
              <span className="interval-count">
                {Array.isArray(timestamps.movement) ? timestamps.movement.length : 0} intervals
              </span>
            </div>
            <div className="interval-list">
              {formatIntervalList(timestamps.movement)}
            </div>
          </div>
          
          <div className="timestamp-category">
            <div className="category-header">
              <span className="category-label">Fastforward</span>
              <span className="interval-count">
                {Array.isArray(timestamps.fastforward) ? timestamps.fastforward.length : 0} intervals
              </span>
            </div>
            <div className="interval-list">
              {formatIntervalList(timestamps.fastforward)}
            </div>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="App">
      <div className="top-section">
        <div className="header-container">
          <div className="action-group">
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
            </div>

            {fileName && (
              <>
                <div className="file-info">
                  <span className="file-label">File Name:</span>
                  <span className="filename-display" title={fileName}>
                    {fileName.slice(0, 8)}...{fileName.slice(-4)}
                  </span>
                </div>

                {getFirmwareVersion() && (
                  <>
                    <div className="header-separator" />
                    <div className="firmware-version">
                      FW Version, Drone Type: <span className="version-text">{getFirmwareVersion()}</span>
                    </div>
                  </>
                )}
              </>
            )}

            {isFileUploaded && (
              <>
                {isBatchMode ? (
                  <button 
                    onClick={handleDownloadBatchLog}
                    className="download-button"
                  >
                    Download Batch Log
                  </button>
                ) : (
                  <>
                    <button 
                      onClick={handleDownload}
                      className="download-button"
                    >
                      Download Param Diff
                    </button>
                    <button 
                      onClick={handleDownloadAppLog}
                      className="download-button"
                    >
                      Download App Log
                    </button>
                  </>
                )}
              </>
            )}
          </div>
        </div>

        {/* Timestamps section */}
        {isFileUploaded && results.some(result => result.key === "Timestamps") && (
          <div className={`timestamps-container ${isTimestampsCollapsed ? 'collapsed' : ''}`}>
            <div className="timestamps-section">
              <div className="timestamps-header">
                <h3>Time Intervals</h3>
                <button 
                  className="timestamps-toggle"
                  onClick={() => setIsTimestampsCollapsed(!isTimestampsCollapsed)}
                  aria-label="Toggle timestamps"
                />
              </div>
              <div className="timestamps-content">
                {Object.entries(timestamps).map(([category, intervals]) => 
                  category !== 'fastforwa2' && ( // Skip fastforwa2 as it seems to be incorrect
                    <div key={category} className="timestamp-category">
                      <div className="category-header">
                        <span className="category-label">
                          {category.charAt(0).toUpperCase() + category.slice(1)}
                        </span>
                        <span className="interval-count">
                          {Array.isArray(intervals) ? intervals.length : 0} intervals
                        </span>
                      </div>
                      <div className="interval-list">
                        {Array.isArray(intervals) && intervals.map((interval, index) => (
                          <div key={index} className="timestamp-interval">
                            <span className="interval-number">{index + 1}.</span>
                            <span className="interval-time">
                              {typeof interval[0] === 'number' && typeof interval[1] === 'number'
                                ? `${interval[0].toFixed(2)}s → ${interval[1].toFixed(2)}s`
                                : 'Invalid interval'
                              }
                            </span>
                            <span className="interval-duration">
                              {typeof interval[0] === 'number' && typeof interval[1] === 'number'
                                ? `(${(interval[1] - interval[0]).toFixed(2)}s)`
                                : ''
                              }
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      <div className={`main-content ${isTimestampsCollapsed ? 'timestamps-collapsed' : ''}`}>
        {loading ? (
          <div className="loader-container">
            <Loader />
          </div>
        ) : (
          isFileUploaded && (
            <>
              <div className={`sidebar ${isSidebarOpen ? 'open' : 'closed'}`}>
                <button className="toggle-button" onClick={toggleSidebar}>
                  <span className="hamburger-icon"></span>
                  <span className="hamburger-icon"></span>
                  <span className="hamburger-icon"></span>
                </button>
                <div className="sidebar-content">
                  {isSidebarOpen && filteredResults.map((item) => (
                    <button
                      key={item.key}
                      onClick={() => handleButtonClick(item.key)}
                      className={`
                        ${item.value.status ? 'status-success' : 'status-error'}
                        ${selectedContentKey === item.key ? 'active' : ''}
                      `}
                    >
                      {item.key.replace(/_/g, ' ')}
                    </button>
                  ))}
                </div>
              </div>
              <div className="content">
                {selectedContentKey && (
                  <KeyValueTable 
                    data={filteredResults.find(item => item.key === selectedContentKey).value} 
                  />
                )}
              </div>
            </>
          )
        )}
      </div>
    </div>
  );
}

export default App;