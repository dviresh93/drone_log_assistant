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
  // Removed unused isCheckingStatus state
  // Removed unused hasInitialized state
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


  // Simplified AI summary fetch function without streaming
  const fetchAISummary = async (type = reportType, forceRefresh = false) => {
    log.info('🚀 Fetching AI summary', { type, forceRefresh });

    // Check cache first (unless force refresh)
    if (!forceRefresh && summaryCache.data && summaryCache.reportType === type) {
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
    
    setLoading(true);
    setIsWaitingForAI(true);
    setError(null);
    setSummary(null);
    
    // Notify main app that AI analysis is starting
    if (onAISummaryStateChange) {
      onAISummaryStateChange('generating');
    }
    
    try {
      log.info(`⏳ Starting AI summary request for ${type}`);
      
      // Use simple fetch without streaming
      const response = await fetch(`/get_ai_summary_stream?report_type=${type}`, {
        signal: abortController.signal
      });
      
      if (!response.ok) {
        throw new Error(`Server error: ${response.status}`);
      }
      
      // Read the complete response
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let result = '';
      
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        result += decoder.decode(value, { stream: true });
      }
      
      // Parse the final result from the last SSE event
      const lines = result.split('\n');
      let finalData = null;
      
      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6));
            if (data.final) {
              finalData = data.final;
              break;
            }
          } catch (e) {
            // Continue parsing other lines
          }
        }
      }
      
      if (finalData) {
        setSummary(finalData);
        updateCache(finalData, type);
        setLoading(false);
        setIsWaitingForAI(false);
        
        if (onAISummaryStateChange) {
          onAISummaryStateChange('completed');
        }
        
        log.info('✅ AI summary completed');
      } else {
        throw new Error('No final data received from server');
      }
      
    } catch (err) {
      if (err.name === 'AbortError') {
        log.debug('AI summary request cancelled');
        setIsWaitingForAI(false);
        
        if (onAISummaryStateChange) {
          onAISummaryStateChange('idle');
        }
        
        return;
      }
      
      log.error('❌ AI summary fetch error', err.message);
      setError(`Error: ${err.message}`);
      setLoading(false);
      setIsWaitingForAI(false);
      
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
    // Force refresh when generate button is clicked
    fetchAISummary(reportType, true);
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
          fetchAISummary(reportType, false);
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

  // Removed unused checkAISummaryStatus function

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

    return (
      <div className="single-log-analysis enhanced">
        <FinalReport />
      </div>
    );
  };
  
  // Detect what type of data we received
  const isBatchAnalysis = summary && (
    summary.total_files !== undefined && 
    summary.log_summaries !== undefined
  );

  // Debug logging to understand current state
  log.info('Render state check:', {
    isWaitingForAI,
    processingState,
    hasSummary: !!summary,
    loading,
    error: !!error,
    resultsLength: results?.length || 0
  });
  
  // Show "Generate AI Summary" button when auto-trigger fails or as manual retry
  if (isWaitingForAI && processingState === 'completed' && !summary && !loading) {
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
  
  // Show loading state when actively generating
  if (loading && !summary) {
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
            <div className="ai-progress-dots">
              <div className="progress-dot active"></div>
              <div className="progress-dot active"></div>
              <div className="progress-dot"></div>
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
  if (loading) {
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
    log.info('Rendering summary component, summary available:', !!summary);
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
                <span className="raw-data-indicator">Complete</span>
              </summary>
              <div className="raw-data-container">
                <pre className="raw-data-content">
                  {JSON.stringify(summary, null, 2)}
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