import React, { useState, useEffect, useRef } from 'react';
import './AISummary.css';
import loggingService from '../services/loggingService';

// Export a consistent cache object that both components can use
export const summaryCache = {
  data: null,
  timestamp: null,
  reportType: null
};

const AISummary = ({ 
  results, 
  timestamps, 
  isAIAssistSelected,
  setIsAIAssistSelected,
  processingState,
  aiSummaryState,
  onAISummaryStateChange
}) => {
  // Safe helper function to handle undefined values
  const safeNumber = (value, defaultValue = 0) => {
    return (value !== undefined && value !== null && !isNaN(value)) ? Number(value) : defaultValue;
  };

  const safeString = (value, defaultValue = "Unknown") => {
    return (value !== undefined && value !== null && value !== "") ? String(value) : defaultValue;
  };

  const [summary, setSummary] = useState(summaryCache.data);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [reportType, setReportType] = useState(summaryCache.reportType || 'concise');
  const [modelInfo, setModelInfo] = useState(null);
  const [isWaitingForAI, setIsWaitingForAI] = useState(false);
  const abortControllerRef = useRef(null);
  const [isCheckingStatus, setIsCheckingStatus] = useState(false);
  const [hasInitialized, setHasInitialized] = useState(false);
  const [isStreamingActive, setIsStreamingActive] = useState(false);
  const hasNotifiedParent = useRef(false);

  // Simple helper function to update cache
  const updateCache = (newSummary, newReportType) => {
    summaryCache.data = newSummary;
    summaryCache.reportType = newReportType;
    summaryCache.timestamp = Date.now();
  };

  const fetchModelInfo = async () => {
    try {
      const response = await fetch('/get_model_info');
      const data = await response.json();
      setModelInfo(data);
    } catch (err) {
      console.error('Error fetching model info:', err);
      setModelInfo({ display_name: 'AI Model', provider: 'Unknown' });
    }
  };

  // Use centralized logging service
  const log = {
    info: (message, data) => loggingService.info('AISummary', message, data),
    warn: (message, data) => loggingService.warn('AISummary', message, data),
    error: (message, data) => loggingService.error('AISummary', message, data),
    debug: (message, data) => loggingService.debug('AISummary', message, data)
  };


  // Real-time streaming AI summary fetch function (based on working commit)
  const fetchAISummaryStream = async (type = reportType, forceRefresh = false) => {
    console.log('🚀 fetchAISummaryStream called with type:', type, 'forceRefresh:', forceRefresh);
    log.info('🚀 Fetching streaming AI summary', { type, forceRefresh });

    // Check cache first (unless force refresh)
    if (!forceRefresh && summaryCache.data && summaryCache.reportType === type) {
      console.log('📋 Using cached data, skipping streaming request');
      log.info('✅ Using cached data');
      setSummary(summaryCache.data);
      setReportType(summaryCache.reportType);
      setIsWaitingForAI(false);
      return;
    }

    // Cancel any existing request
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    
    const abortController = new AbortController();
    abortControllerRef.current = abortController;
    
    // Set loading states for both manual and auto-trigger
    if (forceRefresh) {
      setLoading(true);
      setIsWaitingForAI(true);
      setError(null);
      setSummary(null);
      
      // Notify main app that AI analysis is starting
      if (onAISummaryStateChange) {
        onAISummaryStateChange('generating');
      }
    } else {
      // For auto-trigger, states should already be set, but ensure they're correct
      setLoading(true);
      setIsWaitingForAI(true);
    }
    
    try {
      log.info(`⏳ Starting real-time streaming for ${type} summary`);
      // For streaming, we'll try two approaches:
      // 1. First try relative URL (works with Docker proxy)
      // 2. If needed, can fall back to direct backend URL
      console.log('🔧 Environment REACT_APP_API_URL:', process.env.REACT_APP_API_URL);
      console.log('🔧 Current hostname:', window.location.hostname);
      
      // Use relative URL by default - this should work with Docker proxy
      let streamUrl = `/get_ai_summary_stream?report_type=${type}`;
      console.log('🌐 Making streaming request to:', streamUrl);
      
      const response = await fetch(streamUrl, {
        signal: abortController.signal
      });
      
      console.log('📡 Response received:', response.status, response.headers.get('content-type'));
      if (!response.ok) {
        throw new Error(`Server error: ${response.status}`);
      }
      
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      let streamingText = '';
      let hasReceivedData = false;
      console.log('🔄 Starting to read stream...');
      
      // Set a timeout to detect if streaming isn't working
      const streamTimeout = setTimeout(() => {
        if (!hasReceivedData) {
          console.log('⚠️ No streaming data received, might be buffering issue');
          // Could implement fallback to polling here if needed
        }
      }, 5000);
      
      while (true) {
        const { done, value } = await reader.read();
        
        if (done) {
          console.log('🏁 Stream ended');
          clearTimeout(streamTimeout);
          break;
        }
        
        const chunk = decoder.decode(value, { stream: true });
        console.log('📥 Raw chunk received (length=' + chunk.length + '):', JSON.stringify(chunk));
        buffer += chunk;
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';
        console.log('📝 Split into', lines.length, 'lines, buffer remaining (length=' + buffer.length + '):', JSON.stringify(buffer));
        
        for (let i = 0; i < lines.length; i++) {
          const line = lines[i];
          console.log(`📋 Line ${i+1}/${lines.length} (length=${line.length}):`, JSON.stringify(line));
          
          if (line.startsWith('data: ')) {
            console.log('✅ Found SSE data line!');
            try {
              const jsonStr = line.slice(6);
              console.log('📝 Extracting JSON (length=' + jsonStr.length + '):', JSON.stringify(jsonStr));
              const data = JSON.parse(jsonStr);
              console.log('🎯 Successfully parsed data:', data);
              
              if (data.error) {
                console.log('❌ Error in stream:', data.error);
                setError(data.error === true ? data.message : data.error);
                setLoading(false);
                setIsWaitingForAI(false);
                
                if (onAISummaryStateChange) {
                  onAISummaryStateChange('failed');
                }
                return;
              }
              
              if (data.chunk) {
                console.log('📦 CHUNK RECEIVED! Content:', JSON.stringify(data.chunk));
                hasReceivedData = true;
                clearTimeout(streamTimeout);
                streamingText += data.chunk;
                console.log('📈 Total streaming text length now:', streamingText.length);
                
                // Hide spinner as soon as first chunk arrives
                console.log('⏹️ FORCING SPINNER OFF - first chunk received, current loading:', loading);
                setLoading(false);
                setIsWaitingForAI(false);
                
                if (onAISummaryStateChange) {
                  onAISummaryStateChange('streaming');
                }
                
                // Update UI with streaming text (could show partial content)
                const newSummary = {
                  streaming: true,
                  partial_content: streamingText,
                  log_filename: "Generating...",
                  drone_type: "Analyzing...",
                  firmware_version: "Processing...",
                  flight_duration: 0,
                  flight_summary: streamingText,
                  _timestamp: Date.now() // Force React to see this as a new object
                };
                console.log('🔄 Setting new summary:', newSummary);
                setSummary(prevSummary => {
                  console.log('🔄 setSummary callback - prev:', prevSummary, 'new:', newSummary);
                  return newSummary;
                });
                console.log('✅ Summary state updated');
              } else {
                console.log('⚠️ No chunk property in data:', data);
              }
              
              if (data.final) {
                console.log('🏁 Final result received:', data.final);
                // Final processed result
                setSummary(data.final);
                updateCache(data.final, type);
                setLoading(false);
                setIsWaitingForAI(false);
                
                if (onAISummaryStateChange) {
                  onAISummaryStateChange('completed');
                }
                
                log.info('✅ Streaming summary completed');
                return;
              }
            } catch (parseError) {
              console.error('❌ JSON parse error:', parseError, 'Line:', line);
              log.warn('Failed to parse streaming data', parseError);
            }
          } else if (line.trim()) {
            console.log('📋 Non-data line:', line);
          }
        }
      }
    } catch (err) {
      if (err.name === 'AbortError') {
        log.debug('Streaming request cancelled');
        setIsWaitingForAI(false);
        
        // Notify main app that AI analysis was cancelled
        if (onAISummaryStateChange) {
          onAISummaryStateChange('idle');
        }
        
        return;
      }
      log.error('❌ Streaming fetch error', err.message);
      setError(`Error: ${err.message}`);
      setLoading(false);
      setIsWaitingForAI(false);
      
      // Notify main app that AI analysis failed
      if (onAISummaryStateChange) {
        onAISummaryStateChange('failed');
      }
    }
  };


  const handleReportTypeChange = (e) => {
    const newType = e.target.value;
    log.info('Report type changed', { from: reportType, to: newType });
    setReportType(newType);
    // Don't auto-trigger, let user click Generate button
  };

  const handleGenerateClick = () => {
    log.info('Generate button clicked', { reportType });
    
    // Cancel any existing request before starting new one
    if (abortControllerRef.current) {
      log.info('Cancelling previous request due to generate button click');
      abortControllerRef.current.abort();
    }
    
    // Clear current summary to show loading state immediately
    setSummary(null);
    setError(null);
    setIsWaitingForAI(false); // Reset waiting state
    // Force refresh when generate button is clicked - use streaming
    fetchAISummaryStream(reportType, true);
  };

  // Fetch model info when component mounts
  useEffect(() => {
    log.info('🔄 AISummary component MOUNTED');
    fetchModelInfo();
    
    return () => {
      log.info('🔥 AISummary component UNMOUNTED');
    };
  }, []);

  // Reset initialization flag when results change (new file uploaded)
  useEffect(() => {
    log.info('Results changed - resetting hasNotifiedParent flag');
    setHasInitialized(false);
    hasNotifiedParent.current = false; // Reset notification flag for new file
  }, [results]);

  // Auto-fetch AI summary with infinite loop prevention
  useEffect(() => {
    if (results && results.length > 0 && processingState === 'completed') {
      log.info('Results available and processing completed');
      log.info('hasNotifiedParent.current:', hasNotifiedParent.current);
      
      // Only notify parent and trigger actions once per file upload
      if (!hasNotifiedParent.current) {
        // Check if we have cached data for current report type
        if (summaryCache.data && summaryCache.reportType === reportType) {
          log.info('Using cached summary');
          setSummary(summaryCache.data);
          setReportType(summaryCache.reportType);
          setIsWaitingForAI(false);
          
          // Notify main app that AI analysis is completed (using cached data)
          if (onAISummaryStateChange) {
            log.info('Notifying main app: AI analysis completed (cached)');
            onAISummaryStateChange('completed');
          }
        } else {
          log.info('No cache found - auto-starting AI generation');
          
          // Set states immediately to show loading UI
          setIsWaitingForAI(true);
          setLoading(true);
          setError(null);
          setSummary(null);
          
          // Notify main app that AI analysis is starting
          if (onAISummaryStateChange) {
            log.info('Notifying main app: AI analysis starting (auto-trigger)');
            onAISummaryStateChange('generating');
          }
          
          // Auto-trigger the AI generation
          fetchAISummaryStream(reportType, false);
        }
        
        // Mark that we've notified the parent for this processing cycle
        log.info('Setting hasNotifiedParent = true');
        hasNotifiedParent.current = true;
      } else {
        log.info('Skipping auto-trigger - hasNotifiedParent is already true');
      }
    } else if (results && results.length > 0 && processingState !== 'completed') {
      log.info('Results available but processing not completed yet', { processingState });
      setIsWaitingForAI(false);
      
      // Only notify if we haven't already for this cycle
      if (!hasNotifiedParent.current && onAISummaryStateChange) {
        log.info('Notifying main app: AI analysis idle');
        onAISummaryStateChange('idle');
        hasNotifiedParent.current = true;
      }
    }
  }, [results, processingState]); // Simplified dependencies

  // Check AI summary status - now only used for manual generation
  const checkAISummaryStatus = async () => {
    // Prevent multiple simultaneous status checks
    if (isCheckingStatus) {
      log.info('Status check already in progress, skipping');
      return;
    }

    try {
      setIsCheckingStatus(true);
      log.info('Checking AI summary status via API');
      const response = await fetch('/get_ai_summary_status');
      const statusData = await response.json();
      
      log.info('AI summary status check result:', statusData);
      
      if (statusData.status === 'completed' && statusData.result) {
        log.info('AI summary already completed, using result');
        setSummary(statusData.result);
        updateCache(statusData.result, reportType);
        setIsWaitingForAI(false);
        
        if (onAISummaryStateChange) {
          onAISummaryStateChange('completed');
        }
      } else {
        log.info('AI summary not ready, starting streaming fetch');
        fetchAISummaryStream(reportType, true);
      }
    } catch (error) {
      log.error('Error checking AI summary status:', error);
      fetchAISummaryStream(reportType, true);
    } finally {
      setIsCheckingStatus(false);
    }
  };

  // Cleanup: Cancel any pending requests on unmount
  useEffect(() => {
    return () => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
    };
  }, []);

  // For BatchLogAnalysis data
  const BatchSummaryDisplay = ({ summary }) => {
    if (!summary || !summary.log_summaries) return null;
    
    return (
      <div className="batch-summary-section">
        <div className="batch-overview-card">
          <h3>Batch Analysis Overview</h3>
          <div className="batch-metrics">
            <div className="metric">
              <span className="metric-label">Total Logs</span>
              <span className="metric-value">{safeNumber(summary.total_files)}</span>
            </div>
            <div className="metric">
              <span className="metric-label">Pass Rate</span>
              <span className="metric-value">{(safeNumber(summary.pass_rate) * 100).toFixed(1)}%</span>
            </div>
            <div className="metric">
              <span className="metric-label">Fail Rate</span>
              <span className="metric-value">{(safeNumber(summary.fail_rate) * 100).toFixed(1)}%</span>
            </div>
            <div className="metric">
              <span className="metric-label">Invalid Rate</span>
              <span className="metric-value">{(safeNumber(summary.invalid_rate) * 100).toFixed(1)}%</span>
            </div>
          </div>
        </div>
        
        <div className="analysis-grid">
          <div className="analysis-card issues-card">
            <h3>Common Issues</h3>
            <ul className="common-issues">
              {summary.common_issues && Array.isArray(summary.common_issues) && summary.common_issues.map((issue, i) => (
                <li key={i} className="issue-item">
                  <div className="issue-content">{safeString(issue)}</div>
                </li>
              ))}
            </ul>
          </div>
          
          <div className="analysis-card recommendations-card">
            <h3>Recommendations</h3>
            <ul className="recommendations-list">
              {summary.recommendations && Array.isArray(summary.recommendations) && summary.recommendations.map((rec, i) => (
                <li key={i} className="recommendation-item">
                  <div className="recommendation-content">{safeString(rec)}</div>
                </li>
              ))}
            </ul>
          </div>
        </div>
        
        <div className="log-details-section">
          <h3>Log Details</h3>
          <div className="log-details">
            {Array.isArray(summary.log_summaries) && summary.log_summaries.map((log, i) => (
              <div key={i} className="log-summary-card">
                <div className="log-header">
                  <span className="log-filename">{safeString(log?.filename)}</span>
                  <span className={`status-badge ${safeString(log?.status, 'unknown').toLowerCase()}`}>
                    {safeString(log?.status)}
                  </span>
                </div>
                
                {log?.issues && Array.isArray(log.issues) && log.issues.length > 0 && (
                  <div className="log-issues">
                    <h4>Issues:</h4>
                    <ul>
                      {log.issues.map((issue, i) => (
                        <li key={i}>{safeString(issue)}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  };
  
  // For SingleLogAnalysis data
  const SingleLogDisplay = ({ summary }) => {
    if (!summary) return null;
    
    // For the final, non-streaming report
    const FinalReport = () => (
      <>
        <div className="flight-overview-card">
          <div className="card-header">
            <h3>Flight Overview</h3>
            <div className="flight-status-indicator">
              {summary.issues && summary.issues.length > 0 ? (
                <span className="status-badge warning">Issues Found</span>
              ) : (
                <span className="status-badge pass">Clean Flight</span>
              )}
            </div>
          </div>
          <div className="info-grid">
            <div className="info-item">
              <span className="info-label">Drone Type</span>
              <span className="info-value">{safeString(summary.drone_type)}</span>
            </div>
            <div className="info-item">
              <span className="info-label">Firmware</span>
              <span className="info-value">{safeString(summary.firmware_version)}</span>
            </div>
            <div className="info-item">
              <span className="info-label">Flight Duration</span>
              <span className="info-value">
                {safeNumber(summary.flight_duration) > 0 ? 
                 `${safeNumber(summary.flight_duration).toFixed(1)}s` : "Unknown"}
              </span>
            </div>
            <div className="info-item">
              <span className="info-label">Log File</span>
              <span className="info-value file-name">{safeString(summary.log_filename)}</span>
            </div>
          </div>
          {summary.flight_pattern && (
            <div className="flight-metrics-section">
              <h4>Flight Metrics</h4>
              <div className="metrics-grid">
                <div className="metric-item">
                  <span className="metric-value">{safeNumber(summary.flight_pattern.hover_duration).toFixed(1)}s</span>
                  <span className="metric-label">Hover Time</span>
                </div>
                <div className="metric-item">
                  <span className="metric-value">{safeNumber(summary.flight_pattern.motion_duration).toFixed(1)}s</span>
                  <span className="metric-label">Motion Time</span>
                </div>
                <div className="metric-item">
                  <span className="metric-value">{safeNumber(summary.flight_pattern.hover_count)}</span>
                  <span className="metric-label">Hover Events</span>
                </div>
                <div className="metric-item">
                  <span className="metric-value">{safeNumber(summary.flight_pattern.motion_count)}</span>
                  <span className="metric-label">Motion Events</span>
                </div>
              </div>
            </div>
          )}
        </div>
  
        <div className="ai-analysis-card">
          <div className="card-header">
            <h3>AI Analysis</h3>
            <div className="analysis-badge">
              <span className="badge-text">{reportType.charAt(0).toUpperCase() + reportType.slice(1)} Report</span>
            </div>
          </div>
          <div className="analysis-content">
            <div className="summary-text">
              {safeString(summary.flight_summary, "No summary available")}
            </div>
            
            {summary.issues && summary.issues.length > 0 && (
              <div className="issues-section">
                <h4>Issues Detected ({summary.issues.length})</h4>
                <div className="issues-grid">
                  {summary.issues.map((issue, i) => (
                    <div key={i} className={`issue-card severity-${safeString(issue?.severity, 'unknown').toLowerCase()}`}>
                      <div className="issue-header">
                        <span className="issue-type">{safeString(issue?.issue_type)}</span>
                        <span className="severity-badge">{safeString(issue?.severity)}</span>
                      </div>
                      <div className="issue-description">{safeString(issue?.description)}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}
            
            {(!summary.issues || summary.issues.length === 0) && (
              <div className="no-issues-section">
                <div className="success-icon">✓</div>
                <p>No issues detected in this flight log</p>
              </div>
            )}
          </div>
        </div>
      </>
    );

    // Enhanced streaming view
    const StreamingView = () => (
      <>
        <div className="flight-overview-card streaming">
          <div className="card-header">
            <h3>Flight Overview</h3>
            <div className="streaming-pulse">Analyzing...</div>
          </div>
          <div className="info-grid">
            <div className="info-item">
              <span className="info-label">Drone Type</span>
              <span className="info-value">{safeString(summary.drone_type, 'Detecting...')}</span>
            </div>
            <div className="info-item">
              <span className="info-label">Firmware</span>
              <span className="info-value">{safeString(summary.firmware_version, 'Reading...')}</span>
            </div>
            <div className="info-item">
              <span className="info-label">Flight Duration</span>
              <span className="info-value">Processing...</span>
            </div>
            <div className="info-item">
              <span className="info-label">Log File</span>
              <span className="info-value file-name">{safeString(summary.log_filename, 'Loading...')}</span>
            </div>
          </div>
        </div>
        
        <div className="ai-analysis-card streaming">
          <div className="card-header">
            <h3>AI Analysis</h3>
            <div className="streaming-indicator-header">
              <span className="typing-dots">●●●</span>
              <span>AI is writing...</span>
            </div>
          </div>
          <div className="streaming-content">
            <div className="streaming-text-container">
              <p className="streaming-text">{summary.partial_content || "Initializing analysis..."}</p>
            </div>
          </div>
        </div>
      </>
    );
    
    return (
      <div className="single-log-analysis enhanced">
        {summary.streaming ? <StreamingView /> : <FinalReport />}
      </div>
    );
  };
  
  // Detect what type of data we received
  const isBatchAnalysis = summary && (
    summary.total_files !== undefined && 
    summary.log_summaries !== undefined
  );

  // Force show streaming content if we have streaming data, regardless of loading state
  const isStreaming = summary?.streaming && summary?.partial_content?.length > 0;
  
  // Debug logging to understand current state
  log.info('Render state check:', {
    isWaitingForAI,
    processingState,
    isStreaming,
    hasSummary: !!summary,
    summaryStreaming: summary?.streaming,
    partialContentLength: summary?.partial_content?.length || 0,
    loading,
    error: !!error,
    resultsLength: results?.length || 0
  });
  
  // Debug the isStreaming calculation
  if (summary) {
    log.info('Summary exists - checking isStreaming calculation:', {
      'summary.streaming': summary.streaming,
      'summary.partial_content?.length': summary.partial_content?.length,
      'isStreaming': isStreaming
    });
  }
  
  // Priority: Show streaming content if available
  if (isStreaming && summary) {
    log.info('Showing streaming content - taking priority over loading screen');
    return (
      <div className="ai-analysis-content">
        <div className="ai-summary-content">
          <div className="summary-view">
            <SingleLogDisplay summary={summary} />
          </div>
        </div>
      </div>
    );
  }
  
  // Show "Generate AI Summary" button when auto-trigger fails or as manual retry
  if (isWaitingForAI && processingState === 'completed' && !isStreaming && !summary && !loading) {
    console.log('[AISummary] Showing manual Generate button as fallback');
    return (
      <div className="ai-analysis-content">
        <div className="ai-summary-ready">
          <div className="ready-content">
            <h3>🤖 AI Analysis Ready</h3>
            <p>Your flight data has been processed and is ready for AI analysis.</p>
            <p className="model-info">
              Ready to analyze with {modelInfo?.display_name || 'AI Model'}
            </p>
            
            <div className="generate-section">
              <div className="report-type-selector">
                <label>Report Type:</label>
                <select 
                  value={reportType} 
                  onChange={handleReportTypeChange}
                  className="report-type-dropdown"
                >
                  <option value="concise">Concise</option>
                  <option value="detailed">Detailed</option>
                  <option value="summary">Summary</option>
                </select>
              </div>
              
              <button 
                className="generate-button large" 
                onClick={handleGenerateClick}
              >
                🚀 Generate AI Summary
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }
  
  // Show loading state when actively generating (but not when streaming)
  if (loading && !isStreaming && !summary) {
    return (
      <div className="ai-analysis-content">
        <div className="ai-summary-loading">
          <div className="modern-spinner">
            <div className="spinner-ring"></div>
            <div className="spinner-ring"></div>
            <div className="spinner-ring"></div>
          </div>
          <div className="loading-content">
            <p className="loading-text">
              🤖 AI analyzing data...
            </p>
            <p className="loading-subtext">
              {modelInfo?.display_name || 'AI Model'} is processing your flight data
            </p>
            <div className="ai-progress-steps">
              <div className="step-item active">📊 Reading flight data</div>
              <div className="step-item active">🔍 Analyzing patterns</div>
              <div className="step-item">📝 Generating insights</div>
            </div>
            <div className="loading-progress">
              <div className="progress-bar"></div>
            </div>
          </div>
        </div>
      </div>
    );
  }
  
  // Render different states
  if (loading && !isStreaming) {
    return (
      <div className="ai-analysis-content">
        <div className="ai-summary-loading">
          <div className="modern-spinner">
            <div className="spinner-ring"></div>
            <div className="spinner-ring"></div>
            <div className="spinner-ring"></div>
          </div>
          <div className="loading-content">
            <p className="loading-text">
              Analyzing with {modelInfo?.display_name || 'AI Model'}
            </p>
            <p className="loading-subtext">
              {modelInfo?.provider && `Powered by ${modelInfo.provider}`}
            </p>
            <div className="loading-progress">
              <div className="progress-bar"></div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (!results || results.length === 0) {
    return (
      <div className="ai-analysis-content">
        <div className="ai-summary-waiting">
          <h3>Upload a log file to generate AI analysis</h3>
          <p>Select a .ulg file or folder to get started</p>
          {modelInfo && (
            <p className="model-info">Ready to analyze with {modelInfo.display_name}</p>
          )}
        </div>
      </div>
    );
  }

  if (error && !summary) {
    return (
      <div className="ai-analysis-content">
        <div className="ai-summary-failed">
          <div className="failure-message">
            <h3>AI Summary</h3>
            <p>{error}</p>
          </div>
          <button onClick={handleGenerateClick} className="generate-button">
            Try Again
          </button>
        </div>
      </div>
    );
  }

  if (summary) {
    log.info('Rendering summary component, isStreaming:', isStreaming, 'summary.streaming:', summary.streaming);
    return (
      <div className="ai-analysis-content">
        <div className="ai-summary-content">
          <div className="summary-header">
            <div className="summary-controls">
              <div className="report-type-selector">
                <select 
                  value={reportType} 
                  onChange={handleReportTypeChange}
                  className="report-type-dropdown"
                  disabled={loading}
                >
                  <option value="concise">Concise</option>
                  <option value="detailed">Detailed</option>
                  <option value="summary">Summary</option>
                </select>
              </div>
              <button 
                className="generate-button" 
                onClick={handleGenerateClick}
                disabled={loading}
              >
                {loading ? 'Generating...' : 'Generate'}
              </button>
            </div>
          </div>
          <div className="summary-view">
            {isBatchAnalysis ? (
              <BatchSummaryDisplay summary={summary} />
            ) : (
              <SingleLogDisplay summary={summary} />
            )}
            <details className="raw-data-section">
              <summary>
                <span className="raw-data-title">View Raw Data</span>
                <span className="raw-data-indicator">{summary?.streaming ? 'Streaming...' : 'Complete'}</span>
              </summary>
              <div className="raw-data-container">
                <pre className="raw-data-content">
                  {summary?.streaming 
                    ? `// AI Analysis in Progress
// Streaming content as it arrives:

{
  "status": "streaming",
  "partial_content": "${summary.partial_content || ''}",
  "content_length": ${(summary.partial_content || '').length},
  "timestamp": "${new Date().toISOString()}"
}`
                    : JSON.stringify(summary, null, 2)
                  }
                </pre>
              </div>
            </details>
          </div>
        </div>
      </div>
    );
  }

  // Default fallback - show debug info if we reach here
  log.warn('Reached fallback render - no conditions matched');
  return (
    <div className="ai-analysis-content">
      <div className="ai-summary-debug">
        <h3>Debug: AI Summary State</h3>
        <pre>{JSON.stringify({
          isWaitingForAI,
          processingState,
          isStreaming,
          hasSummary: !!summary,
          loading,
          error: error?.toString(),
          resultsCount: results?.length || 0
        }, null, 2)}</pre>
        <button onClick={handleGenerateClick} className="generate-button">
          Manual Generate
        </button>
      </div>
    </div>
  );
};

export default AISummary;