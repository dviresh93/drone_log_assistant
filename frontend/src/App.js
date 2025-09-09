import React, { useState, useEffect } from 'react';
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
import websocketService from './services/websocketService';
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
  
  const setIsFileUploadedWithLog = (newValue) => {
    setIsFileUploaded(newValue);
  };
  const [loading, setLoading] = useState(false);
  
  const setLoadingWithLog = (newValue) => {
    setLoading(newValue);
  };
  const [isBatchMode, setIsBatchMode] = useState(false);
  
  // Fix: Add array check before using .find()
  const timestamps = Array.isArray(results) 
    ? (results.find(result => result.key === "Timestamps")?.value || {})
    : {};
    
  const [isRightSidebarOpen, setIsRightSidebarOpen] = useState(true);

  const [activeMainTab, setActiveMainTab] = useState('aiSummary');
  const [lastHealthCheckKey, setLastHealthCheckKey] = useState('Validate FW version');
  const [lastAnalyzeKey, setLastAnalyzeKey] = useState('accel_spikes');


  const [flightId, setFlightId] = useState('');
  const [summary, setSummary] = useState('');
  const [isChatOpen, setIsChatOpen] = useState(false);
  const [isChatExpanded, setIsChatExpanded] = useState(false); // Add expand state for chat window
  
  // Simplified state management - no more polling complexity!
  const [aiSummaryState, setAiSummaryState] = useState('idle'); // idle, generating, completed, failed
  const [error, setError] = useState(null);
  
  // Fix: getFilteredButtonsForTab is already the array, not a function
  const { getFilteredButtonsForTab: filteredButtons } = useTabData(
    activeMainTab,
    results,
    isFileUploaded
  );

  // WebSocket cleanup effect
  useEffect(() => {
    return () => {
      // Cleanup WebSocket connection on unmount
      websocketService.disconnect();
    };
  }, []);

  // Add keyboard shortcut for chat expand/collapse
  useEffect(() => {
    const handleKeyDown = (e) => {
      // Ctrl/Cmd + E to toggle expanded chat
      if ((e.ctrlKey || e.metaKey) && e.key === 'e') {
        e.preventDefault();
        setIsChatExpanded(!isChatExpanded);
      }
      // Escape to close expanded chat
      if (e.key === 'Escape' && isChatExpanded) {
        setIsChatExpanded(false);
      }
    };

    if (isChatOpen) {
      document.addEventListener('keydown', handleKeyDown);
      return () => document.removeEventListener('keydown', handleKeyDown);
    }
  }, [isChatOpen, isChatExpanded]);

  const handleFileUpload = async (event) => {
    if (!event.target.files || event.target.files.length === 0) return;
    
    const formData = new FormData();
    
    // Disconnect any existing WebSocket connection
    websocketService.disconnect();
    
    // Reset states for orchestrator approach
    setLoadingWithLog(true);
    setAiSummaryState('idle');


    setError(null);
    setResults([]);
    setIsFileUploaded(false);
    setSelectedContentKey(null);
  
    try {
      if (isBatchMode) {
        const files = Array.from(event.target.files).filter(file => 
          file.name.toLowerCase().endsWith('.ulg')
        );
        
        if (files.length === 0) {
          alert('No .ulg files found in the selected directory');
          setLoadingWithLog(false);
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
      
        const response = await fetch('http://localhost:5000/upload', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) throw new Error(`Upload failed: ${response.status}`);

      const result = await response.json();
      
      // Orchestrator-based response handling
      if (result.upload_status === 'success' && result.flight_id) {
        
        // Set flight ID for WebSocket connection
        setFlightId(result.flight_id);
        
        // Connect to WebSocket for real-time updates
        websocketService.connect(
          result.flight_id,
          handleWebSocketMessage,
          handleWebSocketError
        );
        
        // Clear the summary cache when a new file is uploaded
        summaryCache.data = null;
        summaryCache.timestamp = null;
        summaryCache.reportType = null;
        
      } else {
        throw new Error(result.error || 'Upload failed');
      }
      
    } catch (error) {
      console.error('[App] ❌ Error processing file:', error);
      alert('Error processing files. Please try again.');
      setLoading(false);
      setError(error.message);
    }
  };

  // Unified polling function for orchestrator status updates
  const pollForUpdates = async (flight_id, pollCount = 0) => {
    if (!flight_id) {
      console.error('[App] pollForUpdates called with empty flight_id');
      setError('Cannot poll for updates - no flight ID available');
      setLoadingWithLog(false);
      return;
    }
    
    try {
      const response = await fetch(`http://localhost:5000/api/orchestration/${flight_id}/status`);
      if (!response.ok) {
        throw new Error(`Status check failed: ${response.status}`);
      }
      
      const status = await response.json();
      
      // Update processing state
      if (status.processing?.status === 'completed' && status.results) {
        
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
          setResults(status.results);
        }
        
        setIsFileUploadedWithLog(true);
        setSelectedContentKey('Validate FW version');
        setLoadingWithLog(false);
        
        // Set AI Summary as default tab
        setTimeout(() => {
          setActiveMainTab('aiSummary');
        }, 500);
      }
      
      // Update AI summary state
      if (status.summary?.status === 'generating') {
        setAiSummaryState('generating');
      } else if (status.summary?.status === 'completed') {
        setAiSummaryState('completed');
      } else if (status.summary?.status === 'error') {
        setAiSummaryState('failed');
      }
      
      // Continue polling only for file processing
      const isProcessing = status.processing?.status === 'processing';
      
      if (isProcessing) {
        // Add timeout protection - stop polling after 3 minutes (90 polls * 2 seconds)
        if (pollCount >= 90) {
          console.warn('[App] Polling timeout reached, stopping poll');
          setError('Processing timeout - please try again');
          setLoadingWithLog(false);
          return;
        }
        
        setTimeout(() => pollForUpdates(flight_id, pollCount + 1), 2000);
      }
      
    } catch (error) {
      console.error('[App] ❌ Error polling status:', error);
      setError(`Status polling failed: ${error.message}`);
      setLoading(false);
    }
  };

  // WebSocket-based status handling
  const handleWebSocketMessage = (data) => {
    if (data.type === 'processing') {
      const { status, message } = data.data;
      
      if (status === 'processing') {
        // Update loading message
        setLoadingWithLog(true);
        // You could update a loading message state here
      } else if (status === 'completed') {
        // Processing complete - fetch results
        const wsStatus = websocketService.getConnectionStatus();
        fetchResultsFromBackend(wsStatus.flightId);
      }
    } else if (data.type === 'summary') {
      const { status, message, summary_result } = data.data;
      
      if (status === 'generating') {
        setAiSummaryState('generating');
      } else if (status === 'completed') {
        setAiSummaryState('completed');
        // Store the completed summary if provided
        if (summary_result) {
          setSummary(summary_result);
        }
      }
    } else if (data.type === 'summary_stream') {
      const { status, partial_content, progress } = data.data;
      
      // Update AI summary state with streaming content
      if (status === 'streaming') {
        setAiSummaryState('streaming');
        // Store the partial content for real-time display
        setSummary({ 
          streaming: true, 
          partial_content,
          data: { summary: partial_content }
        });
      } else if (status === 'completed') {
        setAiSummaryState('completed');
        // Store the final content
        setSummary({ 
          streaming: false, 
          partial_content,
          data: { summary: partial_content }
        });
      }
    }
  };

  const handleWebSocketError = (error) => {
    console.error('[App] WebSocket error:', error);
    if (error.message.includes('polling fallback')) {
      // Fallback to polling
      if (flightId) {
        pollForUpdates(flightId);
      } else {
        console.error('[App] Cannot fallback to polling - no flight ID available');
        setError('WebSocket connection failed and no flight ID available for polling');
      }
    }
  };

  const fetchResultsFromBackend = async (currentFlightId = null) => {
    const useFlightId = currentFlightId || flightId;
    
    if (!useFlightId) {
      console.error('[App] No flight ID available for fetchResultsFromBackend');
      return;
    }
    
    try {
      const response = await fetch(`http://localhost:5000/api/orchestration/${useFlightId}/status`);
      if (response.ok) {
        const status = await response.json();
        
        if (status.results) {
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
            setResults(status.results);
          }
          
          setIsFileUploadedWithLog(true);
          setSelectedContentKey('Validate FW version');
          setLoadingWithLog(false);
          

        }
      }
    } catch (error) {
      console.error('[App] Error fetching results:', error);
      setError(`Failed to fetch results: ${error.message}`);
      setLoading(false);
    }
  };

  const handleDownload = () => handleDownloadFile('http://localhost:5000/download_param_diff', 'param_diff.txt');
  const handleDownloadAppLog = () => handleDownloadFile('http://localhost:5000/download_app_log', 'ulog_parser_app_report');
  const handleDownloadBatchLog = () => handleDownloadFile('http://localhost:5000/download_batch_log', 'batch_log.txt');

  const handleButtonClick = (contentKey) => {
    
    // Always set the selected content key
    setSelectedContentKey(contentKey);
    

    

    
    // Remember the last key for this tab
    if (activeMainTab === 'healthCheck') {
      setLastHealthCheckKey(contentKey);
    } else if (activeMainTab === 'analyze') {
      setLastAnalyzeKey(contentKey);
    }
  };

  const handleMainTabChange = (tabName) => {
    
    setActiveMainTab(tabName);
    
    // For AI Summary tab, don't change selected content key as it's independent
    if (tabName === 'aiSummary') {
      return;
    }
    
    // Get the allowed keys for the tab we're switching to
    const allowedKeys = getContentKeysForTab(tabName);
    
    // Restore the last selected content key for the tab we're switching to
    if (tabName === 'healthCheck') {
      // Ensure the key is valid for this tab
      if (allowedKeys.includes(lastHealthCheckKey)) {
        setSelectedContentKey(lastHealthCheckKey);
      } else {
        setSelectedContentKey(allowedKeys[0] || null);
      }
    } else if (tabName === 'analyze') {
      // Ensure the key is valid for this tab
      if (allowedKeys.includes(lastAnalyzeKey)) {
        setSelectedContentKey(lastAnalyzeKey);
      } else {
        setSelectedContentKey(allowedKeys[0] || null);
      }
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

  // Fix the sortedResults calculation
  const sortedResults = Array.isArray(results) ? [...results].sort((a, b) => {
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
  }) : [];

  const filteredResults = sortedResults.filter(item => 
    item.value !== null && 
    item.key !== "Timestamps" &&
    !item.key?.startsWith("_orchestration") &&
    !item.key?.startsWith("_metadata")
  );

  // Also fix the getFirmwareVersion function
  const getFirmwareVersion = () => {
    if (!Array.isArray(results)) return "";
    
    const firmwareResult = results.find(item => item.key === "Validate FW version");
    if (firmwareResult && firmwareResult.value) {
      const fwData = firmwareResult.value;
      
      // The backend returns: { value_status: true, value: { "v1.4.0, altax": "No action Needed" }, status: true }
      // We need to access the nested 'value' object
      if (fwData.value && typeof fwData.value === 'object') {
        const fwVersionKey = Object.keys(fwData.value)[0];
        if (fwVersionKey) {
          return fwVersionKey; // This will be "v1.4.0, altax"
        }
      }
    }
    return "";
  };

  // Auto-show logic is now handled directly in handleFileUpload - much simpler!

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



  // Callback to update AI summary state from AISummary component
  const handleAISummaryStateChange = (newState) => {
    setAiSummaryState(newState);
    // Note: Main loader is now controlled only by main processing state
    // AI processing happens in background without affecting main loader
  };

  useEffect(() => {
    // Debug logging for Sidebar data
  }, [results, timestamps]);

  // Add this right before rendering the Sidebar component


  
  useEffect(() => {
  }, [flightId]);

  // Safety timeout to prevent stuck loaders (keep existing)
  useEffect(() => {
    if (aiSummaryState === 'generating') {
      const timeout = setTimeout(() => {
        setAiSummaryState('failed');
        setLoadingWithLog(false);
      }, 60000); // 60 seconds timeout
      
      return () => {
        clearTimeout(timeout);
      };
    }
  }, [aiSummaryState]);

  // Simplified loader state management
  const shouldShowLoader = loading;

  // Simple loader message
  const getLoaderMessage = () => {
    return {
      message: 'Processing flight log...',
      subMessage: 'Analyzing your flight data. This may take 1-2 minutes.'
    };
  };

  return (
    <div className="App">
      {shouldShowLoader && <Loader {...getLoaderMessage()} />}
      
      {/* Error Display */}
      {error && (
        <div className="error-banner" style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          background: '#ff4444',
          color: 'white',
          padding: '10px',
          textAlign: 'center',
          zIndex: 9999
        }}>
          {error}
          <button 
            onClick={() => setError(null)}
            style={{ marginLeft: '10px', background: 'transparent', border: '1px solid white', color: 'white' }}
          >
            ×
          </button>
        </div>
      )}
      
      <ResizableGridLayout>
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
          <Sidebar
            isOpen={isSidebarOpen}
            isFileUploaded={isFileUploaded}
            items={filteredButtons}
            selectedKey={selectedContentKey}
            onItemClick={handleButtonClick}
            activeTab={activeMainTab}
          />
        </div>
        
        <div slot="center" className="content">
          {!isFileUploaded ? (
            error ? (
              <div className="error-status">
                <h3>Processing Failed</h3>
                <p>{error}</p>
                <button onClick={() => {
                  setError(null);
                  setIsFileUploaded(false);
                }}>
                  Try Again
                </button>
              </div>
            ) : (
              <LandingPage />
            )
          ) : (
            <>
              {/* Add tab navigation at the top of the center section */}
              <div className="center-tabs">
                <button 
                  className={`center-tab-button ${activeMainTab === 'aiSummary' ? 'active' : ''}`}
                  onClick={() => handleMainTabChange('aiSummary')}
                >
                  AI Summary
                </button>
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
                {activeMainTab === 'aiSummary' ? (
                  <div className="ai-analysis-panel">
                    <AISummary
                      results={results}
                      timestamps={timestamps}
                      aiSummaryState={aiSummaryState}
                      onAISummaryStateChange={handleAISummaryStateChange}
                      flightId={flightId}
                      streamedSummary={summary}
                    />
                  </div>
                ) : activeMainTab === 'healthCheck' ? (
                  <HealthCheckTab 
                    results={filteredButtons} 
                    selectedContentKey={selectedContentKey}
                    setSelectedContentKey={setSelectedContentKey}
                    timestamps={timestamps}
                    isRightSidebarOpen={isRightSidebarOpen}
                    setIsRightSidebarOpen={setIsRightSidebarOpen}
                  />
                ) : (
                  <AnalyzeTab
                    results={filteredButtons}
                    selectedContentKey={selectedContentKey}
                    setSelectedContentKey={setSelectedContentKey}
                    timestamps={timestamps}
                    isRightSidebarOpen={isRightSidebarOpen}
                    setIsRightSidebarOpen={setIsRightSidebarOpen}
                    activeMainTab={activeMainTab}
                    setActiveMainTab={setActiveMainTab}
                    summaryCache={summaryCache}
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

      {/* Floating Chat Button and Window - Only show after processing completes */}
      {isFileUploaded && flightId && (
        <button
          className="floating-chat-button"
          onClick={() => {
            setIsChatOpen(true);
          }}
        >
          💬 Chat
        </button>
      )}
      {isChatOpen && (
        <div
          className={`floating-chat-window ${isChatExpanded ? 'expanded' : ''}`}
        >
          {/* Floating minimize button for expanded state */}
          {isChatExpanded && (
            <button
              onClick={() => setIsChatExpanded(false)}
              style={{ 
                position: 'fixed',
                top: '90px',
                right: '30px',
                background: 'rgba(74, 222, 128, 0.9)', 
                border: '2px solid rgba(74, 222, 128, 1)', 
                color: '#000', 
                fontSize: '14px', 
                cursor: 'pointer',
                padding: '8px 12px',
                borderRadius: '20px',
                transition: 'all 0.2s ease',
                fontWeight: 'bold',
                boxShadow: '0 4px 16px rgba(74, 222, 128, 0.4)',
                zIndex: 1002,
                minWidth: '100px'
              }}
              title="Minimize chat (Esc)"
              onMouseEnter={(e) => {
                e.target.style.background = 'rgba(74, 222, 128, 1)';
                e.target.style.transform = 'translateY(-2px)';
                e.target.style.boxShadow = '0 6px 20px rgba(74, 222, 128, 0.6)';
              }}
              onMouseLeave={(e) => {
                e.target.style.background = 'rgba(74, 222, 128, 0.9)';
                e.target.style.transform = 'translateY(0)';
                e.target.style.boxShadow = '0 4px 16px rgba(74, 222, 128, 0.4)';
              }}
            >
              ⤢
            </button>
          )}
          <div style={{ 
            display: 'flex', 
            justifyContent: 'space-between', 
            alignItems: 'center', 
            padding: '8px 12px', 
            borderBottom: '1px solid #333', 
            background: 'transparent',
            position: isChatExpanded ? 'sticky' : 'static',
            top: isChatExpanded ? '0' : 'auto',
            zIndex: isChatExpanded ? '1001' : 'auto',
            backdropFilter: isChatExpanded ? 'blur(10px)' : 'none'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <h3 style={{ margin: 0, color: '#4ade80', fontSize: '16px' }}>
                Flight Analysis Assistant
              </h3>
              <div style={{ display: 'flex', alignItems: 'center', gap: '5px', fontSize: '12px', color: '#10b981' }}>
                <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#10b981' }}></div>
                AI Ready
              </div>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              {isChatExpanded ? (
                <button
                  onClick={() => setIsChatExpanded(false)}
                  style={{ 
                    background: 'rgba(255, 255, 255, 0.1)', 
                    border: '1px solid rgba(255, 255, 255, 0.2)', 
                    color: '#aaa', 
                    fontSize: '14px', 
                    cursor: 'pointer',
                    padding: '8px 12px',
                    borderRadius: '8px',
                    transition: 'all 0.2s ease'
                  }}
                  title="Minimize chat (Esc)"
                  onMouseEnter={(e) => {
                    e.target.style.background = 'rgba(74, 222, 128, 0.1)';
                    e.target.style.borderColor = 'rgba(74, 222, 128, 0.3)';
                    e.target.style.color = '#4ade80';
                  }}
                  onMouseLeave={(e) => {
                    e.target.style.background = 'rgba(255, 255, 255, 0.1)';
                    e.target.style.borderColor = 'rgba(255, 255, 255, 0.2)';
                    e.target.style.color = '#aaa';
                  }}
                >
                  ⤢
                </button>
              ) : (
                <button
                  onClick={() => setIsChatExpanded(true)}
                  style={{ 
                    background: 'rgba(255, 255, 255, 0.1)', 
                    border: '1px solid rgba(255, 255, 255, 0.2)', 
                    color: '#aaa', 
                    fontSize: '14px', 
                    cursor: 'pointer',
                    padding: '8px 12px',
                    borderRadius: '8px',
                    transition: 'all 0.2s ease'
                  }}
                  title="Expand chat (Ctrl+E)"
                  onMouseEnter={(e) => {
                    e.target.style.background = 'rgba(74, 222, 128, 0.1)';
                    e.target.style.borderColor = 'rgba(74, 222, 128, 0.3)';
                    e.target.style.color = '#4ade80';
                  }}
                  onMouseLeave={(e) => {
                    e.target.style.background = 'rgba(255, 255, 255, 0.1)';
                    e.target.style.borderColor = 'rgba(255, 255, 255, 0.2)';
                    e.target.style.color = '#aaa';
                  }}
                >
                  ⤡
                </button>
              )}
              <button
                onClick={() => {
                  setIsChatOpen(false);
                  setIsChatExpanded(false); // Reset expand state when closing
                }}
                style={{ 
                  background: 'rgba(255, 59, 48, 0.1)', 
                  border: '1px solid rgba(255, 59, 48, 0.3)', 
                  color: '#ff3b30', 
                  fontSize: '18px', 
                  cursor: 'pointer',
                  padding: '6px 8px',
                  borderRadius: '6px',
                  transition: 'all 0.2s ease',
                  fontWeight: 'bold'
                }}
                title="Close chat"
                onMouseEnter={(e) => {
                  e.target.style.background = 'rgba(255, 59, 48, 0.2)';
                  e.target.style.borderColor = 'rgba(255, 59, 48, 0.5)';
                }}
                onMouseLeave={(e) => {
                  e.target.style.background = 'rgba(255, 59, 48, 0.1)';
                  e.target.style.borderColor = 'rgba(255, 59, 48, 0.3)';
                }}
              >
                ×
              </button>
            </div>
          </div>
          <div style={{ flex: 1, minHeight: 0, padding: '0 8px 8px 8px' }}>
            <ChatInterface 
              flightId={flightId} 
              summary={summary} 
              isExpanded={isChatExpanded}
              onExpandToggle={() => setIsChatExpanded(!isChatExpanded)}
            />
          </div>
        </div>
      )}


    </div>
  );
}

export default App;