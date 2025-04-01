import React, { useState, useEffect } from 'react';
import './App.css';
import KeyValueTable from './components/KeyValueTable';
import Loader from './components/Loader';
import TimestampSidebar from './components/TimestampSidebar/TimestampSidebar';
import ResizableGridLayout from './components/ResizableGridLayout';
import AISummary, { summaryCache } from './components/AISummary';
import LandingPage from './components/LandingPage';

// Helper functions
const formatInterval = (interval) => {
  if (!Array.isArray(interval)) return 'Invalid interval';
  const [start, end] = interval;
  return `${start.toFixed(2)}s → ${end.toFixed(2)}s`;
};

// Keep only the exported version, removing the duplicate declaration
export const formatIntervalList = (intervals) => {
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
  const [isSidebarOpen] = useState(true);
  const [isFileUploaded, setIsFileUploaded] = useState(false);
  const [loading, setLoading] = useState(false);
  const [isBatchMode, setIsBatchMode] = useState(false);
  const timestamps = results.find(result => result.key === "Timestamps")?.value || {};
  const [isRightSidebarOpen, setIsRightSidebarOpen] = useState(true);
  const [isAIAssistSelected, setIsAIAssistSelected] = useState(false);
  const [activeTab, setActiveTab] = useState('diagnose'); // Default to 'diagnose' tab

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
      if (isBatchMode) {
        const batchResults = [{
          key: 'Batch processing Complete!',
          value: {
            status: true,
            value: {
              'Batch processing complete': 'Please download the results'
            }
          }
        }];
        setResults(batchResults);
      } else {
        setResults(data);
      }
      setIsFileUploaded(true);
      setSelectedContentKey(null);
      setIsAIAssistSelected(true);
      
      // Clear the summary cache when a new file is uploaded
      summaryCache.data = null;
      summaryCache.timestamp = null;
      summaryCache.modelInfo = null;
      summaryCache.logFile = null;
      summaryCache.reportType = null;
    } catch (error) {
      console.error('Error uploading files:', error);
      alert('Error processing files. Please try again.');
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
    setIsAIAssistSelected(false);
  };

  const handleTabChange = (tabName) => {
    setActiveTab(tabName);
    // Reset selected content when switching tabs
    setSelectedContentKey(null);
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

  useEffect(() => {
    const style = document.createElement('style');
    style.textContent = `
      /* Layout adjustments */
      .App {
        display: grid;
        grid-template-rows: 60px 1fr 396px;
        grid-template-columns: 21% 58% 21%;
        grid-template-areas:
          "top top top"
          "left center right"
          "bottom bottom bottom";
        height: 100vh;
        width: 100vw;
        overflow: hidden;
        margin: 0;
        padding: 0;
      }
      
      .top-section {
        grid-area: top;
        position: relative !important;
        width: 100% !important;
      }
      
      .sidebar {
        grid-area: left;
        position: relative !important;
        width: 100% !important;
        height: 100% !important;
        top: auto !important;
        left: auto !important;
      }
      
      .content {
        grid-area: center;
        position: relative !important;
        margin-right: 0 !important;
        width: 100% !important;
        height: 100% !important;
      }
      
      .timestamp-sidebar {
        grid-area: right;
        position: relative !important;
        width: 100% !important;
        height: 100% !important;
        top: auto !important;
        right: 0 !important;
      }
      
      .ai-summary-wrapper {
        grid-area: bottom;
        position: relative !important;
        width: 100% !important;
        height: 100% !important;
        padding: 0 !important;
        margin: 0 !important;
        overflow: hidden !important;
      }
      
      .ai-summary-container {
        height: 100% !important;
        padding-top: 0 !important;
        margin-top: 0 !important;
        overflow-y: auto !important;
        max-height: 100% !important;
      }
      
      /* Fix for the main content layout */
      .main-content {
        display: contents !important;
        margin-top: 0 !important;
        height: auto !important;
      }

      .ai-assist-button {
        background-color: #000000;
        color: #00ff00;
        border: 1px solid #00ff00;
        padding: 12px 15px;
        margin-top: 20px;
        margin-bottom: 10px;
        text-align: left;
        width: 100%;
        border-radius: 6px;
        cursor: pointer;
        font-weight: bold;
        letter-spacing: 1px;
        transition: all 0.3s ease;
        position: relative;
        overflow: hidden;
        box-shadow: 0 0 5px rgba(0, 255, 0, 0.3);
        display: flex;
        align-items: center;
      }

      .ai-assist-button::before {
        content: "🤖";
        margin-right: 8px;
        font-size: 16px;
      }

      .ai-assist-button:hover {
        background-color: #111111;
        box-shadow: 0 0 10px rgba(0, 255, 0, 0.7);
        transform: translateY(-1px);
      }

      .ai-assist-button.active {
        background-color: #003300;
        color: #00ff00;
        text-shadow: 0 0 5px rgba(0, 255, 0, 0.7);
        border: 1px solid #00ff00;
        box-shadow: 
          0 0 15px rgba(0, 255, 0, 0.7),
          inset 0 0 10px rgba(0, 255, 0, 0.3);
      }

      @keyframes pulse-glow {
        0% { box-shadow: 0 0 5px rgba(0, 255, 0, 0.7); }
        50% { box-shadow: 0 0 15px rgba(0, 255, 0, 0.9); }
        100% { box-shadow: 0 0 5px rgba(0, 255, 0, 0.7); }
      }

      .ai-assist-button.active {
        animation: pulse-glow 2s infinite;
      }

      /* Styles for AISummary when displayed in center */
      .ai-summary-container.in-center {
        height: 100% !important;
        overflow-y: auto;
        padding: 15px;
        margin: 0;
        border-radius: 8px;
      }

      /* Add batch mode styles */
      .ai-assist-button.batch-mode {
        background-color: #002200;
        border-width: 2px;
        font-size: 16px;
        padding: 14px 15px;
        margin-top: 30px;
        position: relative;
      }
      
      .ai-assist-button.batch-mode::before {
        content: "🤖🔄";
        margin-right: 8px;
      }
      
      .ai-assist-button.batch-mode::after {
        content: "Batch Analysis";
        position: absolute;
        top: -20px;
        left: 0;
        font-size: 12px;
        color: #00ff00;
        font-weight: normal;
        letter-spacing: normal;
      }
    `;
    document.head.appendChild(style);
    
    return () => {
      document.head.removeChild(style);
    };
  }, []);

  useEffect(() => {
    // When batch mode is enabled and processing is complete (results are available)
    if (isBatchMode && results.length > 0 && !loading) {
      // Set AI Assist to be selected
      setIsAIAssistSelected(true);
    }
  }, [isBatchMode, results, loading]); // Dependencies to watch

  return (
    <div className="App">
      {loading && <Loader />}
      <ResizableGridLayout isAIAssistSelected={isAIAssistSelected}>
        <div slot="top" className="top-section">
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
        </div>
        
        <div slot="left" className={`sidebar ${isSidebarOpen ? 'open' : 'closed'}`}>
          <div className="sidebar-content">
            {/* Conditionally render buttons based on active tab */}
            {isSidebarOpen && filteredResults.length > 0 && activeTab === 'diagnose' && filteredResults.map((item) => (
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
            
            {/* Analyze tab buttons */}
            {isSidebarOpen && activeTab === 'analyze' && (
              <>
                <button 
                  onClick={() => handleButtonClick('accel_spikes')}
                  className={`${selectedContentKey === 'accel_spikes' ? 'active' : ''}`}
                >
                  Accel Spikes
                </button>
                <button 
                  onClick={() => handleButtonClick('rc_loss')}
                  className={`${selectedContentKey === 'rc_loss' ? 'active' : ''}`}
                >
                  RC Loss
                </button>
                <button 
                  onClick={() => handleButtonClick('motor_imbalance')}
                  className={`${selectedContentKey === 'motor_imbalance' ? 'active' : ''}`}
                >
                  Motor Imbalance
                </button>
                <button 
                  onClick={() => handleButtonClick('vibration_analysis')}
                  className={`${selectedContentKey === 'vibration_analysis' ? 'active' : ''}`}
                >
                  Vibration Analysis
                </button>
                <button 
                  onClick={() => handleButtonClick('gps_glitches')}
                  className={`${selectedContentKey === 'gps_glitches' ? 'active' : ''}`}
                >
                  GPS Glitches
                </button>
              </>
            )}
            
            {/* AI Assist button - keep this outside the conditional rendering to show in all tabs */}
            {isSidebarOpen && isFileUploaded && (
              <button
                onClick={() => {
                  setSelectedContentKey(null);
                  setIsAIAssistSelected(true);
                }}
                className={`ai-assist-button ${isAIAssistSelected ? 'active' : ''} ${isBatchMode ? 'batch-mode' : ''}`}
              >
                AI Assist {isBatchMode && '(Batch Mode)'}
              </button>
            )}
          </div>
        </div>
        
        <div slot="center" className="content">
          {!isFileUploaded ? (
            <LandingPage />
          ) : (
            <>
              {/* Add tab navigation at the top of the center section */}
              <div className="center-tabs">
                <button 
                  className={`center-tab-button ${activeTab === 'diagnose' ? 'active' : ''}`}
                  onClick={() => handleTabChange('diagnose')}
                >
                  Diagnose
                </button>
                <button 
                  className={`center-tab-button ${activeTab === 'analyze' ? 'active' : ''}`}
                  onClick={() => handleTabChange('analyze')}
                >
                  Analyze
                </button>
              </div>
              
              {/* Content area */}
              <div className="center-content">
                {isAIAssistSelected ? (
                  <div className="ai-analysis-wrapper">
                    <AISummary autoGenerate={true} />
                  </div>
                ) : isBatchMode ? (
                  results.length > 0 && (
                    <KeyValueTable 
                      data={results[0].value}
                    />
                  )
                ) : (
                  selectedContentKey && (
                    activeTab === 'diagnose' ? (
                      <KeyValueTable 
                        data={filteredResults.find(item => item.key === selectedContentKey)?.value} 
                      />
                    ) : (
                      <div className="analysis-content">
                        <h2>{selectedContentKey?.replace(/_/g, ' ')}</h2>
                        <p>Analysis content for {selectedContentKey} will be displayed here.</p>
                      </div>
                    )
                  )
                )}
              </div>
            </>
          )}
        </div>
        
        <div slot="right" className="right-sidebar">
          {isFileUploaded && !isBatchMode && (
            <TimestampSidebar 
              timestamps={timestamps}
              isOpen={isRightSidebarOpen}
              onToggle={() => setIsRightSidebarOpen(!isRightSidebarOpen)}
            />
          )}
        </div>
      </ResizableGridLayout>
    </div>
  );
}

export default App;