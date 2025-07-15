import React, { useState, useEffect, useMemo } from 'react';
import './App.css';
import Loader from './components/Loader';
import TimestampSidebar from './components/TimestampSidebar/TimestampSidebar';
import ResizableGridLayout from './components/ResizableGridLayout';
import AISummary, { summaryCache } from './components/AISummary';
import LandingPage from './components/LandingPage';
import HealthCheckTab from './components/HealthCheckTab';
import AnalyzeTab from './components/AnalyzeTab';
import { getContentKeysForTab } from './config/appConfig';
import { useTabData } from './hooks/useTabData';
import Sidebar from './components/Sidebar';
import ChatInterface from './components/ChatInterface';
// Debug components temporarily disabled

// Generic download function
const handleDownloadFile = async (endpoint, defaultFilename) => {
  try {
    const response = await fetch(endpoint);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.error || `Failed to download from ${endpoint}`);
    }
    
    const contentDisposition = response.headers.get('Content-Disposition');
    let filename = defaultFilename;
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
    console.error(`Error downloading from ${endpoint}:`, error);
    alert(`Failed to download: ${error.message}`);
  }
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
  const [hasShownAIAssist, setHasShownAIAssist] = useState(false);
  const [userHasInteracted, setUserHasInteracted] = useState(false);
  // Removed viewMode state - no longer needed
  const [flightId, setFlightId] = useState('');
  const [summary, setSummary] = useState('');
  const [isChatOpen, setIsChatOpen] = useState(false);
  const [processingState, setProcessingState] = useState('idle'); // idle, uploading, processing, completed
  const [aiSummaryState, setAiSummaryState] = useState('idle'); // idle, generating, completed, failed
  
  // Fix: getFilteredButtonsForTab is already the array, not a function
  const { getFilteredButtonsForTab: filteredButtons } = useTabData(
    activeMainTab,
    results,
    isFileUploaded
  );

  const handleFileUpload = async (event) => {
    if (!event.target.files || event.target.files.length === 0) return;
    
    const formData = new FormData();
    console.log('[App] Starting file upload process');
    console.log('[App] Starting file upload for:', fileName);
    
    setLoading(true);
    setProcessingState('uploading');
    setAiSummaryState('idle');
    setIsAIAssistSelected(false);
    setHasShownAIAssist(false);
    setUserHasInteracted(false);
  
    try {
      if (isBatchMode) {
        const files = Array.from(event.target.files).filter(file => 
          file.name.toLowerCase().endsWith('.ulg')
        );
        
        if (files.length === 0) {
          alert('No .ulg files found in the selected directory');
          setLoading(false);
          setProcessingState('idle');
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
  
      setProcessingState('processing');
      
      console.log('[App] Sending request to backend');
      const response = await fetch('/upload', {
        method: 'POST',
        body: formData,
        signal: AbortSignal.timeout(300000), // 5 minute timeout for complex processing
      });

      if (!response.ok) throw new Error('Network response was not ok.');

      console.log('[App] Processing response from backend');
      const data = await response.json();
      
      // Extract orchestration metadata if present
      let orchestrationMetadata = null;
      let processedResults = data;
      
      if (Array.isArray(data)) {
        const metadataIndex = data.findIndex(item => item.key === '_orchestration_metadata');
        if (metadataIndex !== -1) {
          orchestrationMetadata = data[metadataIndex].value;
          processedResults = data.filter(item => item.key !== '_orchestration_metadata');
        }
      }
      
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
        setResults(processedResults);
      }
      
      console.log('[App] Setting processing state to completed');
      setProcessingState('completed');
      console.log('[App] AI summary will be triggered automatically');
      setAiSummaryState('idle'); // Will be updated by AISummary component
      setIsFileUploaded(true);
      setSelectedContentKey('Validate FW version');
      
      // Stop the main loader since processing is complete and AI is ready for user interaction
      setLoading(false);
      
      // Use flight ID from orchestration metadata if available, otherwise generate one
      let newFlightId;
      if (orchestrationMetadata && orchestrationMetadata.flight_id) {
        newFlightId = orchestrationMetadata.flight_id;
        console.log('Using orchestration flight ID:', newFlightId);
      } else {
        const timestamp = Date.now();
        const randomId = Math.random().toString(36).substr(2, 9);
        newFlightId = `flight-${timestamp}-${randomId}`;
        console.log('Generated flight ID:', newFlightId);
      }
      setFlightId(newFlightId);
      
      // Clear the summary cache when a new file is uploaded
      summaryCache.data = null;
      summaryCache.timestamp = null;
      summaryCache.reportType = null;
    } catch (error) {
      console.error('[App] Error uploading file:', error);
      alert('Error processing files. Please try again.');
      setProcessingState('idle');
      setAiSummaryState('idle');
      setLoading(false);
    }
  };

  const handleDownload = () => handleDownloadFile('/download_param_diff', 'param_diff.txt');
  const handleDownloadAppLog = () => handleDownloadFile('/download_app_log', 'ulog_parser_app_report');
  const handleDownloadBatchLog = () => handleDownloadFile('/download_batch_log', 'batch_log.txt');

  const handleButtonClick = (contentKey) => {
    console.log('App - handleButtonClick called with:', contentKey);
    console.log('App - isAIAssistSelected before:', isAIAssistSelected);
    
    // Always set the selected content key
    setSelectedContentKey(contentKey);
    
    // Mark that user has interacted
    setUserHasInteracted(true);
    
    // Turn off AI Assist when a button is clicked
    if (isAIAssistSelected) {
      console.log('App - Turning off AI Assist due to button click');
      setIsAIAssistSelected(false);
    }
    
    // Remember the last key for this tab
    if (activeMainTab === 'healthCheck') {
      setLastHealthCheckKey(contentKey);
    } else if (activeMainTab === 'analyze') {
      setLastAnalyzeKey(contentKey);
    }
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
    const firmwareResult = results.find(item => item.key === "Validate FW version");
    if (firmwareResult && firmwareResult.value) {
      const fwData = firmwareResult.value;
      return fwData.fw_version || "Unknown";
    }
    return "";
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
    // Auto-show AI Assist immediately when processing completes
    // Only if user hasn't manually interacted with the interface
    if (isFileUploaded && results.length > 0 && !hasShownAIAssist && processingState === 'completed' && !userHasInteracted) {
      console.log('[App] Auto-showing AI Summary after processing completed');
      setIsAIAssistSelected(true);
      setActiveMainTab('healthCheck');
      setHasShownAIAssist(true);
    }
  }, [isFileUploaded, results, hasShownAIAssist, processingState, userHasInteracted]);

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

  const handleAIAssistClick = () => {
    console.log('[App] AI Assist button clicked');
    console.log('[App] isAIAssistSelected before:', isAIAssistSelected);
    setIsAIAssistSelected(true);
    setHasShownAIAssist(true);
  };

  // Callback to update AI summary state from AISummary component
  const handleAISummaryStateChange = (newState) => {
    console.log('[App] AI Summary state changed to:', newState);
    console.log('[App] AI Summary callback:', newState);
    setAiSummaryState(newState);
    
    // Stop the main loader when AI analysis completes, fails, or goes idle
    // Keep loader running when AI is generating
    if (newState === 'completed' || newState === 'failed' || newState === 'idle') {
      console.log('[App] Stopping main loader because AI analysis state:', newState);
      setLoading(false);
    } else if (newState === 'generating') {
      console.log('[App] Keeping loader running - AI is generating');
      // Don't stop loading here - loader will show "AI analyzing data" message
    }
  };

  // Removed unused handleChatClick function

  useEffect(() => {
    // Debug logging for Sidebar data
    console.log('Sidebar data:', {
      results,
      contentKeys: results.map(r => r.key),
      nullKeys: results.filter(r => r.key === null || r.key === undefined).length,
      timestamps
    });
  }, [results, timestamps]);

  // Add this right before rendering the Sidebar component
  console.log('App.js - filteredButtons:', {
    count: filteredButtons?.length || 0,
    nullCount: filteredButtons?.filter(item => item.key === null || item.key === undefined).length || 0,
    activeMainTab
  });

  useEffect(() => {
    console.log('[App] isAIAssistSelected changed:', isAIAssistSelected);
  }, [isAIAssistSelected]);
  // Removed viewMode useEffect - no longer needed
  useEffect(() => {
    console.log('[App] flightId changed:', flightId);
  }, [flightId]);

  // Safety timeout to prevent stuck loaders
  useEffect(() => {
    if (aiSummaryState === 'generating') {
      console.log('[App] AI summary generating, setting safety timeout');
      const timeout = setTimeout(() => {
        console.log('[App] Safety timeout: AI summary took too long, forcing completion');
        setAiSummaryState('failed');
        setLoading(false);
      }, 60000); // 60 seconds timeout
      
      return () => {
        console.log('[App] Clearing AI summary safety timeout');
        clearTimeout(timeout);
      };
    }
  }, [aiSummaryState]);

  // Centralized loader state management
  const shouldShowLoader = useMemo(() => {
    const shouldShow = loading || 
           processingState === 'uploading' || 
           processingState === 'processing' || 
           (aiSummaryState === 'generating' && processingState === 'completed' && !isAIAssistSelected);
    
    console.log('[App] Loader state check:', { loading, processingState, aiSummaryState, isAIAssistSelected, shouldShow });
    
    return shouldShow;
  }, [loading, processingState, aiSummaryState, isAIAssistSelected]);

  // Helper function to get loader message based on state
  const getLoaderMessage = () => {
    if (processingState === 'uploading') {
      return {
        message: 'Uploading file...',
        subMessage: 'Please wait while your file is being uploaded'
      };
    } else if (processingState === 'processing') {
      return {
        message: 'Processing log file...',
        subMessage: 'This may take 1-2 minutes for complex analysis. Please be patient.'
      };
    } else if (aiSummaryState === 'generating' && processingState === 'completed') {
      return {
        message: 'AI analyzing data...',
        subMessage: 'Generating intelligent insights from your flight data'
      };
    }
    return {
      message: 'Loading...',
      subMessage: null
    };
  };

  return (
    <div className="App">
      {shouldShowLoader && <Loader {...getLoaderMessage()} />}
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
          {console.log('Rendering Sidebar with:', results)}
          <Sidebar
            isOpen={isSidebarOpen}
            isFileUploaded={isFileUploaded}
            items={filteredButtons}
            selectedKey={selectedContentKey}
            onItemClick={handleButtonClick}
            activeTab={activeMainTab}
            isAIAssistSelected={isAIAssistSelected}
            onAIAssistClick={handleAIAssistClick}
          />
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
                  <div className="ai-analysis-panel">
                    {console.log('[App] Rendering AISummary component, isAIAssistSelected:', isAIAssistSelected)}
                    <AISummary
                      results={results}
                      timestamps={timestamps}
                      isAIAssistSelected={isAIAssistSelected}
                      setIsAIAssistSelected={setIsAIAssistSelected}
                      processingState={processingState}
                      aiSummaryState={aiSummaryState}
                      onAISummaryStateChange={handleAISummaryStateChange}
                    />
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
      </ResizableGridLayout>

      {/* Floating Chat Button and Window */}
      <button
        className="floating-chat-button"
        onClick={() => {
          console.log('[FloatingChat] Open button clicked');
          setIsChatOpen(true);
        }}
        style={{
          position: 'fixed',
          bottom: 24,
          right: 24,
          zIndex: 1000,
          background: '#222',
          color: '#4ade80',
          border: '1px solid #4ade80',
          borderRadius: 24,
          padding: '12px 18px',
          fontWeight: 'bold',
          fontSize: 18,
          cursor: 'pointer',
          boxShadow: '0 2px 12px rgba(0,0,0,0.2)'
        }}
      >
        💬 Chat
      </button>
      {isChatOpen && (
        <div
          className="floating-chat-window"
          style={{
            position: 'fixed',
            bottom: 80,
            right: 24,
            width: 400,
            height: 520,
            background: '#181818',
            border: '1.5px solid #333',
            borderRadius: 14,
            zIndex: 1100,
            boxShadow: '0 8px 32px rgba(0,0,0,0.45)',
            display: 'flex',
            flexDirection: 'column',
            padding: 0,
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'flex-end', padding: 8 }}>
            <button
              onClick={() => {
                console.log('[FloatingChat] Close button clicked');
                setIsChatOpen(false);
              }}
              style={{ background: 'none', border: 'none', color: '#aaa', fontSize: 22, cursor: 'pointer' }}
            >
              ×
            </button>
          </div>
          <div style={{ flex: 1, minHeight: 0, padding: '0 8px 8px 8px' }}>
            {console.log('[FloatingChat] Rendering ChatInterface', { flightId, summary })}
            <ChatInterface flightId={flightId} summary={summary} />
          </div>
        </div>
      )}

      {/* Add this button somewhere in your JSX for testing */}
      <button 
        onClick={() => {
          console.log('🧪 Test button clicked');
          fetch('/get_ai_summary_status')
            .then(r => r.json())
            .then(data => console.log('🧪 Direct API test:', data))
            .catch(err => console.error('🧪 Direct API error:', err));
        }}
        style={{ position: 'fixed', top: '10px', right: '10px', zIndex: 9999 }}
      >
        Test API
      </button>
      
      {/* Debug Panel temporarily disabled */}
    </div>
  );
}

export default App;