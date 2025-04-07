import React, { useState, useEffect } from 'react';
import './App.css';
import KeyValueTable from './components/KeyValueTable';
import Loader from './components/Loader';
import TimestampSidebar from './components/TimestampSidebar/TimestampSidebar';
import ResizableGridLayout from './components/ResizableGridLayout';
import AISummary, { summaryCache } from './components/AISummary';
import LandingPage from './components/LandingPage';
import HealthCheckTab from './components/HealthCheckTab';
import AnalyzeTab from './components/AnalyzeTab';
import { getMainTabs, getDefaultContentKeyForTab, getContentKeysForTab, getContentCategoriesForTab } from './config/appConfig';
import { ANALYZE_DISPLAY_LABELS } from './constants/tabMappings';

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
  const [activeMainTab, setActiveMainTab] = useState('healthCheck');
  const [lastHealthCheckKey, setLastHealthCheckKey] = useState('Validate FW version');
  const [lastAnalyzeKey, setLastAnalyzeKey] = useState('accel_spikes');

  const handleFileUpload = async (event) => {
    if (!event.target.files || event.target.files.length === 0) return;
    
    const formData = new FormData();
    setLoading(true);
    setIsAIAssistSelected(false);
  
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
      setSelectedContentKey('Validate FW version');
      
      // Clear the summary cache when a new file is uploaded
      summaryCache.data = null;
      summaryCache.timestamp = null;
      summaryCache.modelInfo = null;
      summaryCache.logFile = null;
      summaryCache.reportType = null;
    } catch (error) {
      console.error('Error uploading file:', error);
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
    console.log('App - handleButtonClick called with:', contentKey);
    setSelectedContentKey(contentKey);
    setIsAIAssistSelected(false);
  };

  const handleMainTabChange = (tabName) => {
    console.log('App - handleTabChange called with:', tabName);
    console.log('Current state before change:', { 
      activeMainTab, 
      selectedContentKey,
      lastHealthCheckKey,
      lastAnalyzeKey
    });
    
    setActiveMainTab(tabName);
    
    // Restore the last selected content key for the tab we're switching to
    if (tabName === 'healthCheck') {
      console.log('Restoring lastHealthCheckKey:', lastHealthCheckKey);
      setSelectedContentKey(lastHealthCheckKey);
    } else if (tabName === 'analyze') {
      console.log('Restoring lastAnalyzeKey:', lastAnalyzeKey);
      setSelectedContentKey(lastAnalyzeKey);
    }
  };

  // Map backend display order to frontend keys
  const displayOrderMapping = {
    "disp_check_firmware_status_instance": "Validate FW version",
    "disp_logged_messages_instance": "Validate logged messages",
    "disp_param_diff_instance": "Param Diff check",
    "disp_posvelalt_estimate_instance": "Pos Vel Alt Tracking",
    "disp_ekf_innovations_instance": "EKF Innovations check",
    "disp_sensor_status_instance": "IMU data check (Accel/Gyro/Mag)",
    "disp_gps_status_instance": "GPS data check",
    "disp_battery_status_instance": "Battery health check",
    "disp_actuator_status_instance": "Actuator data check",
    "disp_manual_control_setpoints_instance": "Input RC data check (Manual control setpoints)",
    "disp_cpu_load_instance": "Cpu & RAM usage check"
  };

  // Sort results based on backend display order
  const sortedResults = [...results].sort((a, b) => {
    // Find the position in the display order
    const aIndex = Object.values(displayOrderMapping).indexOf(a.key);
    const bIndex = Object.values(displayOrderMapping).indexOf(b.key);
    
    // If both items are in the display order
    if (aIndex !== -1 && bIndex !== -1) {
      return aIndex - bIndex;
    }
    
    // If only a is in the display order
    if (aIndex !== -1) {
      return -1;
    }
    
    // If only b is in the display order
    if (bIndex !== -1) {
      return 1;
    }
    
    // If neither is in the display order, maintain original order
    return 0;
  });

  const filteredResults = sortedResults.filter(item => 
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

  // Add this function to filter results based on active tab
  const getFilteredButtonsForTab = () => {
    if (!isFileUploaded) {
      return [];
    }

    if (activeMainTab) {
      const contentKeysForTab = getContentKeysForTab(activeMainTab);
      
      // If we're on the healthCheck tab, exclude analyze items
      if (activeMainTab === 'healthCheck') {
        const analyzeKeys = getContentKeysForTab('analyze');
        return filteredResults.filter(item => !analyzeKeys.includes(item.key));
      } 
      // If we're on the analyze tab, only include analyze items
      else if (activeMainTab === 'analyze') {
        return filteredResults.filter(item => contentKeysForTab.includes(item.key));
      }
    }
    
    return [];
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

  useEffect(() => {
    console.log('App - activeMainTab changed:', activeMainTab);
  }, [activeMainTab]);

  useEffect(() => {
    console.log('App - selectedContentKey changed:', selectedContentKey);
  }, [selectedContentKey]);

  // When content key changes, update the appropriate "last" variable
  useEffect(() => {
    if (!selectedContentKey) return;
    
    const healthCheckKeys = getContentKeysForTab('healthCheck');
    const analyzeKeys = getContentKeysForTab('analyze');
    
    if (healthCheckKeys.includes(selectedContentKey)) {
      setLastHealthCheckKey(selectedContentKey);
    } else if (analyzeKeys.includes(selectedContentKey)) {
      setLastAnalyzeKey(selectedContentKey);
    }
  }, [selectedContentKey]);

  // Add this useEffect to automatically show AI Assist when a file is uploaded
  useEffect(() => {
    if (isFileUploaded && !isAIAssistSelected && results.length > 0) {
      // Only auto-show AI Assist on initial file upload
      setIsAIAssistSelected(true);
      setActiveMainTab('healthCheck');
      console.log("Auto-showing AI Assist after file upload");
    }
  }, [isFileUploaded, results]);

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
            {isSidebarOpen && isFileUploaded && getFilteredButtonsForTab().map((item) => (
              <button
                key={item.key}
                onClick={() => handleButtonClick(item.key)}
                className={`
                  ${item.value.status ? 'status-success' : 'status-error'}
                  ${selectedContentKey === item.key ? 'active' : ''}
                `}
              >
                {activeMainTab === 'analyze' ? 
                  // For analyze tab, use friendly names from the mapping
                  (ANALYZE_DISPLAY_LABELS[item.key] || item.key.replace(/_/g, ' ')) : 
                  // For health check tab, use the original key with underscores replaced
                  item.key.replace(/_/g, ' ')
                }
              </button>
            ))}
            
            {/* AI Assist button */}
            {isSidebarOpen && isFileUploaded && (
              <button
                onClick={() => {
                  console.log("AI Assist button clicked");
                  setSelectedContentKey('Validate FW version');
                  setIsAIAssistSelected(!isAIAssistSelected); // Toggle AI Assist
                  setActiveMainTab('healthCheck');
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
                  className={`center-tab-button ${activeMainTab === 'healthCheck' ? 'active' : ''}`}
                  onClick={() => handleMainTabChange('healthCheck')}
                >
                  Health Check
                </button>
                <button 
                  className={`center-tab-button ${activeMainTab === 'analyze' ? 'active' : ''}`}
                  onClick={() => handleMainTabChange('analyze')}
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
                ) : activeMainTab === 'healthCheck' ? (
                  <HealthCheckTab 
                    results={filteredResults} 
                    selectedContentKey={selectedContentKey}
                    setSelectedContentKey={setSelectedContentKey}
                    timestamps={timestamps}
                    isRightSidebarOpen={isRightSidebarOpen}
                    setIsRightSidebarOpen={setIsRightSidebarOpen}
                  />
                ) : (
                  <AnalyzeTab
                    results={filteredResults}
                    selectedContentKey={selectedContentKey}
                    setSelectedContentKey={setSelectedContentKey}
                    timestamps={timestamps}
                    isRightSidebarOpen={isRightSidebarOpen}
                    setIsRightSidebarOpen={setIsRightSidebarOpen}
                  />
                )}
              </div>
            </>
          )}
        </div>
        
        <div slot="right" className={`timestamp-sidebar ${isRightSidebarOpen ? '' : 'closed'} ${!isFileUploaded ? 'hidden' : ''}`}>
          <TimestampSidebar
            timestamps={timestamps}
            isOpen={isRightSidebarOpen}
            onToggle={() => setIsRightSidebarOpen(!isRightSidebarOpen)}
            isFileUploaded={isFileUploaded}
          />
        </div>
        
        <div slot="bottom" className={`ai-summary-wrapper ${isAIAssistSelected ? 'active' : ''}`}>
          <div className={`ai-summary-container ${isAIAssistSelected ? 'in-center' : ''}`}>
            <AISummary
              results={results}
              timestamps={timestamps}
              isAIAssistSelected={isAIAssistSelected}
              setIsAIAssistSelected={setIsAIAssistSelected}
            />
          </div>
        </div>
      </ResizableGridLayout>
    </div>
  );
}

export default App;