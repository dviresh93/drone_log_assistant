import React, { useState, useEffect, useRef } from 'react';
import './AISummary.css';
import loggingService from '../services/loggingService';
import modelStatusService from '../services/modelStatusService';

// Export a consistent cache object that both components can use
export const summaryCache = {
  data: null,
  timestamp: null,
  reportType: null
};

const AISummary = ({ 
  results, 
  timestamps, 
  aiSummaryState,
  onAISummaryStateChange,
  flightId,  // Changed from sessionId to flightId
  streamedSummary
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

  // OPTIMIZATION: Removed separate fetchModelInfo - now using shared model status service

  // Use centralized logging service
  const log = {
    info: (message, data) => loggingService.info('AISummary', message, data),
    warn: (message, data) => loggingService.warn('AISummary', message, data),
    error: (message, data) => loggingService.error('AISummary', message, data),
    debug: (message, data) => loggingService.debug('AISummary', message, data)
  };

  // Enhanced health check display
  const renderHealthCheckStatus = () => {
    if (!results || results.length === 0) return null;
    
    const healthChecks = results.filter(item => 
      item && item.key && 
      !item.key.includes('Timestamps') &&
      !item.key.includes('Batch') &&
      !item.key.includes('_orchestration') &&
      !item.key.includes('_metadata')
    );
    
    if (healthChecks.length === 0) return null;
    
    const passedChecks = healthChecks.filter(item => item.value && item.value.status);
    const failedChecks = healthChecks.filter(item => !item.value || !item.value.status);
    const passed = passedChecks.length;
    const failed = failedChecks.length;
    
    // Get display names for health checks
    const getDisplayName = (key) => {
      const displayNames = {
        'Validate FW version': 'Firmware Version',
        'Validate logged messages': 'Logged Messages',
        'Param Diff check': 'Parameter Diff',
        'Pos Vel Alt Tracking': 'Position Tracking',
        'EKF Innovations check': 'EKF Innovations',
        'IMU data check (Accel/Gyro/Mag)': 'IMU Data',
        'GPS data check': 'GPS Data',
        'Battery health check': 'Battery Health',
        'Actuator data check': 'Actuator Data',
        'Input RC data check (Manual control setpoints)': 'RC Input',
        'Cpu & RAM usage check': 'CPU & RAM'
      };
      return displayNames[key] || key;
    };
    
    return (
      <div className="enhanced-health-status">
        <h4>Health Check Overview</h4>
        <div className="health-summary">
          <span className="passed">✓ {passed} passed</span>
          <span className="failed">✗ {failed} failed</span>
        </div>
        
        {failed > 0 && (
          <div className="health-details">
            <div className="failed-checks">
              <h5>Failed Checks:</h5>
              <ul>
                {failedChecks.map((item, index) => (
                  <li key={index} className="failed-item">
                    {getDisplayName(item.key)}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        )}
        
        {passed > 0 && (
          <div className="health-details">
            <div className="passed-checks">
              <h5>Passed Checks:</h5>
              <ul>
                {passedChecks.map((item, index) => (
                  <li key={index} className="passed-item">
                    {getDisplayName(item.key)}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </div>
    );
  };


  // Updated AI summary fetch function for new polling endpoints
  const fetchAISummary = async (type = reportType, forceRefresh = false) => {
    if (!flightId) {
      console.error('No flightId provided for AI summary');
      setError('No flight ID available for AI summary - please generate manually');
      setLoading(false);
      setIsWaitingForAI(false);
      
      if (onAISummaryStateChange) {
        onAISummaryStateChange('failed');
      }
      return;
    }

    // Check cache first (unless force refresh)
    if (!forceRefresh && summaryCache.data && summaryCache.reportType === type) {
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
      // Step 1: Request summary generation using new endpoint
      const requestResponse = await fetch(`http://localhost:5000/api/summary/${flightId}/request`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ 
          report_type: type 
        }),
        signal: abortController.signal
      });
      
      if (!requestResponse.ok) {
        throw new Error(`Summary request failed: ${requestResponse.status}`);
      }
      
      const requestResult = await requestResponse.json();
      
      // Step 2: Poll for completion using the status endpoint
      const pollForCompletionWithSignal = async () => {
        let attempts = 0;
        const maxAttempts = 60; // 2 minutes with 2-second intervals
        
        while (attempts < maxAttempts) {
          try {
            const statusResponse = await fetch(`http://localhost:5000/api/summary/${flightId}/status`, {
              signal: abortController.signal
            });
            
            if (!statusResponse.ok) {
              throw new Error(`Status check failed: ${statusResponse.status}`);
            }
            
            const status = await statusResponse.json();
            
            if (status.has_summary && status.summary_result) {
              // Success - we have the summary
              setSummary(status.summary_result);
              updateCache(status.summary_result, type);
              setLoading(false);
              setIsWaitingForAI(false);
              
              if (onAISummaryStateChange) {
                onAISummaryStateChange('completed');
              }
              
              return;
              
            } else if (status.status === 'error' || status.status === 'failed') {
              throw new Error(status.error || 'Summary generation failed');
              
            } else if (status.status === 'generating' || status.status === 'pending') {
              // Still generating, continue polling
              
            }
            
            // Wait 2 seconds before next poll
            await new Promise(resolve => setTimeout(resolve, 2000));
            attempts++;
            
          } catch (pollError) {
            if (pollError.name === 'AbortError') {
              return;
            }
            throw pollError;
          }
        }
        
        // If we get here, polling timed out
        throw new Error('Summary generation timed out after 2 minutes');
      };
      
      // Start polling
      await pollForCompletionWithSignal();
      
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

  // OPTIMIZATION: Subscribe to shared model status service
  useEffect(() => {
    log.info('🔄 AISummary component MOUNTED');
    
    const unsubscribe = modelStatusService.subscribe((status) => {
      log.info('Model status updated via shared service:', status);
      setModelInfo(status.modelInfo);
    });
    
    return () => {
      log.info('🔥 AISummary component UNMOUNTED');
      unsubscribe();
    };
  }, []);

  // Check for existing summary status when component mounts
  useEffect(() => {
    if (flightId && !summary && !loading) {
      log.info('🔍 AI Summary page - checking existing status', { flightId });
      
      // Check if there's an ongoing or completed summary
      fetch(`http://localhost:5000/api/summary/${flightId}/status`)
        .then(response => response.json())
        .then(status => {
          log.info('📊 Existing summary status:', status);
          
          if (status.has_summary && status.summary_result) {
            // Summary already completed
            log.info('✅ Found completed summary');
            setSummary(status.summary_result);
            updateCache(status.summary_result, reportType);
            setLoading(false);
            setIsWaitingForAI(false);
            if (onAISummaryStateChange) {
              onAISummaryStateChange('completed');
            }
          } else if (status.summary_status === 'generating') {
            // Summary is still generating
            log.info('⏳ Summary still generating');
            setLoading(true);
            setIsWaitingForAI(true);
            if (onAISummaryStateChange) {
              onAISummaryStateChange('generating');
            }
            // Start polling for completion
            pollForCompletion();
          }
        })
        .catch(error => {
          log.error('Error checking existing summary status:', error);
        });
    }
  }, [flightId]);

  // Helper function for polling completion (extracted for reuse)
  const pollForCompletion = async () => {
    let attempts = 0;
    const maxAttempts = 60; // 2 minutes with 2-second intervals
    
    const poll = async () => {
      if (!flightId || attempts >= maxAttempts) {
        setLoading(false);
        setIsWaitingForAI(false);
        if (attempts >= maxAttempts) {
          setError('Summary generation timeout');
          if (onAISummaryStateChange) {
            onAISummaryStateChange('failed');
          }
        }
        return;
      }
      
      try {
        const statusResponse = await fetch(`http://localhost:5000/api/summary/${flightId}/status`);
        
        if (!statusResponse.ok) {
          throw new Error(`Status check failed: ${statusResponse.status}`);
        }
        
        const status = await statusResponse.json();
        log.info('📊 Summary status check', status);
        
        if (status.has_summary && status.summary_result) {
          // Summary completed
          log.info('✅ Summary generation completed');
          setSummary(status.summary_result);
          updateCache(status.summary_result, reportType);
          setLoading(false);
          setIsWaitingForAI(false);
          
          if (onAISummaryStateChange) {
            onAISummaryStateChange('completed');
          }
          return;
        } else if (status.summary_status === 'error') {
          throw new Error(status.error || 'Summary generation failed');
        } else if (status.summary_status === 'generating') {
          // Still generating, continue polling
          attempts++;
          setTimeout(poll, 2000);
        }
      } catch (error) {
        log.error('Error polling for summary completion:', error);
        setError(`Error: ${error.message}`);
        setLoading(false);
        setIsWaitingForAI(false);
        
        if (onAISummaryStateChange) {
          onAISummaryStateChange('failed');
        }
      }
    };
    
    poll();
  };

  // Reset initialization flag when results change (new file uploaded)
  useEffect(() => {
    hasNotifiedParent.current = false; // Reset notification flag for new file
  }, [results]);

  // Auto-fetch AI summary when results are available (orchestrator-based approach)
  useEffect(() => {
    
    if (results && results.length > 0) {
      
      // Only notify parent and trigger actions once per file upload
      if (!hasNotifiedParent.current) {
        
        // Check if we have cached data for current report type
        if (summaryCache.data && summaryCache.reportType === reportType) {
          setSummary(summaryCache.data);
          setReportType(summaryCache.reportType);
          setIsWaitingForAI(false);
          
          // Notify main app that AI analysis is completed (using cached data)
          if (onAISummaryStateChange) {
            onAISummaryStateChange('completed');
          }
        } else {
          
          // Set states to show waiting/loading UI
          setIsWaitingForAI(true);
          setLoading(false); // Don't show loading yet, orchestrator will handle it
          setError(null);
          setSummary(null);
          
          // Notify main app that AI analysis will start (orchestrator handles auto-trigger)
          if (onAISummaryStateChange) {
            onAISummaryStateChange('idle');
          }
        }
        
        // Mark that we've notified the parent for this processing cycle
        hasNotifiedParent.current = true;
      }
    }
  }, [results]); // Simplified dependencies - only watch results

  // Listen to AI summary state changes from parent's orchestrator polling
  useEffect(() => {
    
    if (aiSummaryState === 'generating') {
      setLoading(true);
      setIsWaitingForAI(true);
      setError(null);
    } else if (aiSummaryState === 'streaming') {
      setLoading(false);  // CRITICAL FIX: Don't show spinner during streaming, show content
      setIsWaitingForAI(true);
      setError(null);
    } else if (aiSummaryState === 'completed') {
      setLoading(false);
      setIsWaitingForAI(false);
      // No need to fetch from orchestrator - streaming already provided the data
    } else if (aiSummaryState === 'failed') {
      setLoading(false);
      setIsWaitingForAI(false);
      setError('AI summary generation failed');
    }
  }, [aiSummaryState, flightId]);

  // CRITICAL FIX: Use streamed summary data from parent
  useEffect(() => {
    if (streamedSummary) {
      
      // Update local summary state with streamed data
      setSummary(streamedSummary);
      
      // If streaming is complete, update waiting state
      if (!streamedSummary.streaming && aiSummaryState === 'completed') {
        setIsWaitingForAI(false);
        setLoading(false);
      }
    }
  }, [streamedSummary, aiSummaryState]);

  // Fetch completed summary from orchestrator status
  const fetchCompletedSummaryFromOrchestrator = async (flight_id) => {
    try {
      log.info('Fetching completed summary from orchestrator:', flight_id);
              const response = await fetch(`http://localhost:5000/api/orchestration/${flight_id}/status`);
      if (response.ok) {
        const status = await response.json();
        if (status.summary?.status === 'completed' && status.summary?.result) {
          log.info('Found completed summary in orchestrator status');
          setSummary(status.summary.result);
          updateCache(status.summary.result, reportType);
        }
      }
    } catch (error) {
      log.error('Error fetching completed summary from orchestrator:', error.message);
    }
  };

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

  // Detect if we have raw text response (from new backend format or streaming)
  const isRawTextResponse = summary && (
    typeof summary === 'object' && 
    (summary.data?.summary || summary.summary || summary.raw_response || summary.partial_content) &&
    typeof (summary.data?.summary || summary.summary || summary.raw_response || summary.partial_content) === 'string'
  );

  // Component for displaying raw text AI responses
  const RawTextDisplay = ({ summary }) => {
    if (!summary) return null;
    
    // Extract the raw text from various possible locations
    let rawText = '';
    try {
      if (summary.data?.summary) {
        rawText = summary.data.summary;
      } else if (summary.summary) {
        rawText = summary.summary;
      } else if (summary.raw_response) {
        rawText = summary.raw_response;
      } else if (summary.partial_content) {
        rawText = summary.partial_content;  // CRITICAL FIX: Handle streamed content
      }
    } catch (error) {
      console.error('Error extracting streaming content:', error);
      rawText = 'Error displaying streaming content';
    }

    if (!rawText || typeof rawText !== 'string') {
      return null;
    }
    
    // Convert markdown-style text to HTML for better display
    const formatText = (text, isStreaming = false) => {
      // For streaming content, use minimal formatting to avoid corruption
      if (isStreaming) {
        return text
          .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') // Bold
          .replace(/### (.*?)$/gm, '<h3>$1</h3>') // H3 headers
          .replace(/\n\n/g, '</p><p>') // Paragraphs
          .replace(/\n/g, '<br/>'); // Line breaks
      }
      
      // For completed content, use full formatting
      return text
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>') // Bold
        .replace(/### (.*?)$/gm, '<h3>$1</h3>') // H3 headers
        .replace(/\* (.*?)$/gm, '<li>$1</li>') // List items
        .replace(/\n\n/g, '</p><p>') // Paragraphs
        .replace(/\n/g, '<br/>') // Line breaks
        .replace(/(<li>.*?<\/li>)/gs, '<ul>$1</ul>'); // Wrap lists
    };
    
    return (
      <div className="raw-text-analysis">
        <div className="ai-analysis-card">
          <div className="card-header">
            <h3>AI Analysis</h3>
            <div className="analysis-badge">
              <span className="badge-text">{reportType.charAt(0).toUpperCase() + reportType.slice(1)} Report</span>
              {summary.streaming && (
                <span className="streaming-status-badge active">
                  Streaming...
                </span>
              )}
            </div>
          </div>
          <div className="analysis-content">
            <div 
              className="raw-text-content"
              dangerouslySetInnerHTML={{ 
                __html: `<p>${formatText(rawText, summary.streaming)}</p>` 
              }}
              style={{
                lineHeight: '1.6',
                fontSize: '14px',
                color: '#e0e0e0'
              }}
            />
          </div>
        </div>
      </div>
    );
  };

  
  // Show "Generate AI Summary" button when auto-trigger fails or as manual retry
  if (isWaitingForAI && !summary && !loading) {
    return (
      <div className="ai-analysis-content">
        {renderHealthCheckStatus()}
        
        <div className="ai-summary-ready">
          <div className="ready-content">
            <h3>AI Analysis Ready</h3>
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
                Generate AI Summary
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }
  
  // Show loading state when actively generating
  if (loading && !summary && aiSummaryState !== 'streaming') {
    return (
      <div className="ai-analysis-content">
        {renderHealthCheckStatus()}
        
        <div className="ai-summary-loading">
          <div className="ai-loading-animation">
            <div className="ai-spinner">
              <div className="spinner-ring outer"></div>
              <div className="spinner-ring middle"></div>
              <div className="spinner-ring inner"></div>
              <div className="ai-core">
                <div className="core-dot"></div>
                <div className="core-dot"></div>
                <div className="core-dot"></div>
              </div>
            </div>
          </div>
          <div className="loading-content">
            <p className="loading-text">
              AI analyzing data...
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
            {renderHealthCheckStatus()}
            
            {isBatchAnalysis ? (
              <BatchSummaryDisplay summary={summary} />
            ) : isRawTextResponse ? (
              <RawTextDisplay summary={summary} />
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

  // Default fallback - show manual generate option
  return (
    <div className="ai-analysis-content">
      {renderHealthCheckStatus()}
      
      <div className="ai-summary-ready">
        <div className="ready-content">
          <h3>AI Analysis Ready</h3>
          <p>Your flight data has been processed and is ready for AI analysis.</p>
          
          <div className="generate-section">
            <button 
              className="generate-button large" 
              onClick={handleGenerateClick}
            >
              Generate AI Summary
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AISummary;