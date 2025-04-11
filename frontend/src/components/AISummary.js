import React, { useState, useEffect, useRef, useCallback } from 'react';
import './AISummary.css';
import ChatInterface from './ChatInterface';

// Export a consistent cache object that both components can use
export const summaryCache = {
  data: null,
  timestamp: null,
  reportType: null
};

const AISummary = ({ results, timestamps, isAIAssistSelected, setIsAIAssistSelected }) => {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [reportType, setReportType] = useState('concise');
  const [regenerating, setRegenerating] = useState(false);
  const [viewMode, setViewMode] = useState('summary');
  const [flightId, setFlightId] = useState(null);
  
  const summaryCacheRef = useRef({}).current; // Ensure cache is properly initialized
  const [debugInfo, setDebugInfo] = useState({
    apiCalls: [],
    dataTransformations: [],
    renderDecisions: []
  });
  
  // Fix: Make logDebug stable with useCallback to prevent re-renders
  const logDebug = useCallback((category, message, data) => {
    console.log(`[DEBUG:${category}]`, message, data);
    // Don't update state during render - use a ref for debugging instead
    if (process.env.NODE_ENV === 'development') {
      // Only update in useEffect, not during render
      window.debugData = window.debugData || {};
      window.debugData[category] = window.debugData[category] || [];
      window.debugData[category].push({
        timestamp: new Date().toISOString(),
        message,
        data
      });
    }
  }, []);
  
  // Fix: Only log component updates, don't call logDebug directly
  useEffect(() => {
    console.log("AISummary component mounted/updated", {
      results: results?.length,
      isAIAssistSelected,
      summary: summary ? "present" : "null", 
      loading,
      error
    });
    
    // Debug the most important result if available
    if (results && results.length > 0) {
      console.log("Latest result:", results[results.length - 1]);
    }
    
    return () => console.log("AISummary component will unmount");
  }, [results, isAIAssistSelected, summary, loading, error]);
  
  // Process results to extract summary data
  useEffect(() => {
    if (!results || results.length === 0 || !isAIAssistSelected) return;
    
    // Check for batch processing indicator
    const isBatchProcessing = results.some(item => 
      item.key === "Batch processing Complete!"
    );
    
    fetchAISummary(isBatchProcessing, reportType);
  }, [results, isAIAssistSelected, reportType, logDebug]);
  
  // Enhanced fetchAISummary with multiple endpoint attempts and better error handling
  const fetchAISummary = useCallback(async (isBatchProcessing, type) => {
    console.log(`Starting fetchAISummary: isBatch=${isBatchProcessing}, type=${type}`);
    setLoading(true);
    setError(null);
    
    // Add debugging for cache check
    if (!regenerating && summaryCacheRef.data && summaryCacheRef.reportType === type) {
      const cacheAge = new Date().getTime() - (summaryCacheRef.timestamp || 0);
      console.log("Cache status", { 
        hasCachedData: !!summaryCacheRef.data,
        cacheAge: `${Math.round(cacheAge/1000)}s`,
        reportTypeMatch: summaryCacheRef.reportType === type,
        willUseCache: cacheAge < 3600000
      });
      
      if (cacheAge < 3600000) {
        console.log("Using cached data", summaryCacheRef.data);
        setSummary(summaryCacheRef.data);
        setLoading(false);
        return;
      }
    }
    
    // Try different endpoints in sequence
    const tryEndpoints = async () => {
      // List of endpoints to try in order
      const endpoints = [
        `/api/aianalysis?report_type=${type}`,
        `/get_ai_summary?report_type=${type}`,
        `/api/analyzeLog?report_type=${type}`
      ];
      
      console.log("Will try endpoints in sequence", endpoints);
      
      for (let i = 0; i < endpoints.length; i++) {
        const endpoint = endpoints[i];
        console.log(`Trying endpoint ${i+1}/${endpoints.length}`, endpoint);
        
        try {
          const response = await fetch(endpoint);
          console.log("Response status", { 
            endpoint, 
            status: response.status,
            ok: response.ok
          });
          
          if (!response.ok) {
            console.log(`Endpoint ${endpoint} returned ${response.status}`);
            continue; // Try the next endpoint
          }
          
          const data = await response.json();
          console.log("API Response", { endpoint, data });
          
          if (data && (data.summary || data.result)) {
            const summaryData = data.summary || data.result;
            console.log("Processing API response", { 
              dataType: typeof summaryData,
              isString: typeof summaryData === 'string',
              hasIssues: summaryData?.issues?.length > 0,
              hasRecommendations: summaryData?.recommendations?.length > 0
            });
            
            // Process the data
            let processedData;
            
            if (typeof summaryData === 'string') {
              try {
                processedData = JSON.parse(summaryData);
                console.log("Parsed string data", processedData);
              } catch (e) {
                console.log("Error parsing string data", { error: e.message });
                processedData = { text: summaryData };
              }
            } else {
              processedData = summaryData;
            }
            
            // Ensure proper structure and processing_mode
            processedData.processing_mode = processedData.processing_mode || 
              (isBatchProcessing ? "batch" : "single");
            
            // Store the processed data
            console.log("Final processed data", processedData);
            setSummary(processedData);
            
            // Update cache
            summaryCacheRef.data = processedData;
            summaryCacheRef.timestamp = new Date().getTime();
            summaryCacheRef.reportType = type;
            
            setLoading(false);
            setRegenerating(false);
            
            // If we have a log file, use it to set the flight ID
            if (data.log_file && !flightId) {
              const newFlightId = `flight-${Date.now()}`;
              console.log("Setting flight ID from log file:", newFlightId);
              setFlightId(newFlightId);
            }
            
            return; // Successfully got data, exit the function
          } else {
            console.log("No usable data in response", { endpoint });
          }
        } catch (err) {
          console.error(`Error with endpoint ${endpoint}:`, err);
        }
      }
      
      // If we get here, all endpoints failed
      console.error('All endpoints failed');
      setError("Failed to fetch analysis. Please try again later.");
      setLoading(false);
      setRegenerating(false);
    };
    
    // Start the endpoint attempts
    await tryEndpoints();
  }, [regenerating]);
  
  const handleReportTypeChange = (e) => {
    const newReportType = e.target.value;
    setReportType(newReportType);
    setRegenerating(true);
    
    // Check for batch processing indicator
    const isBatchProcessing = results.some(item => 
      item.key === "Batch processing Complete!"
    );
    
    fetchAISummary(isBatchProcessing, newReportType);
  };
  
  // Tab handling
  const handleTabChange = (tab) => {
    console.log(`Tab changed to: ${tab}`);
    setViewMode(tab);
    
    if (tab === 'chat' && !flightId) {
      // Generate a flight ID if we don't have one
      const newFlightId = `flight-${Date.now()}`;
      console.log(`Generating new flight ID: ${newFlightId}`);
      setFlightId(newFlightId);
    }
  };
  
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
              <span className="metric-value">{summary.total_files}</span>
            </div>
            <div className="metric">
              <span className="metric-label">Pass Rate</span>
              <span className="metric-value">{(summary.pass_rate * 100).toFixed(1)}%</span>
            </div>
            <div className="metric">
              <span className="metric-label">Fail Rate</span>
              <span className="metric-value">{(summary.fail_rate * 100).toFixed(1)}%</span>
            </div>
            <div className="metric">
              <span className="metric-label">Invalid Rate</span>
              <span className="metric-value">{(summary.invalid_rate * 100).toFixed(1)}%</span>
            </div>
          </div>
        </div>
        
        <div className="analysis-grid">
          <div className="analysis-card issues-card">
            <h3>Common Issues</h3>
            <ul className="common-issues">
              {summary.common_issues && summary.common_issues.map((issue, i) => (
                <li key={i} className="issue-item">
                  <div className="issue-content">{issue}</div>
                </li>
              ))}
            </ul>
          </div>
          
          <div className="analysis-card recommendations-card">
            <h3>Recommendations</h3>
            <ul className="recommendations-list">
              {summary.recommendations && summary.recommendations.map((rec, i) => (
                <li key={i} className="recommendation-item">
                  <div className="recommendation-content">{rec}</div>
                </li>
              ))}
            </ul>
          </div>
        </div>
        
        <div className="log-details-section">
          <h3>Log Details</h3>
          <div className="log-details">
            {summary.log_summaries.map((log, i) => (
              <div key={i} className="log-summary-card">
                <div className="log-header">
                  <span className="log-filename">{log.filename}</span>
                  <span className={`status-badge ${log.status.toLowerCase()}`}>
                    {log.status}
                  </span>
                </div>
                
                {log.issues && log.issues.length > 0 && (
                  <div className="log-issues">
                    <h4>Issues:</h4>
                    <ul>
                      {log.issues.map((issue, i) => (
                        <li key={i}>{issue}</li>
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
    
    return (
      <div className="single-log-analysis">
        <div className="info-card">
          <h3>Flight Information</h3>
          <div className="info-grid">
            <div className="info-item">
              <span className="info-label">Drone Type</span>
              <span className="info-value">{summary.drone_type || "Unknown"}</span>
            </div>
            <div className="info-item">
              <span className="info-label">Firmware</span>
              <span className="info-value">{summary.firmware_version || "Unknown"}</span>
            </div>
            <div className="info-item">
              <span className="info-label">Flight Duration</span>
              <span className="info-value">{summary.flight_duration ? `${summary.flight_duration.toFixed(1)}s` : "Unknown"}</span>
            </div>
            <div className="info-item">
              <span className="info-label">Log File</span>
              <span className="info-value">{summary.log_filename || "Unknown"}</span>
            </div>
          </div>
        </div>
  
        <div className="flight-summary-card">
          <h3>Flight Summary</h3>
          <p className="flight-summary-text">{summary.flight_summary || "No summary available"}</p>
        </div>
        
        <div className="analysis-grid">
          <div className="analysis-card issues-card">
            <h3>Issues Detected</h3>
            <ul className="issues-list">
              {summary.issues && summary.issues.map((issue, i) => (
                <li key={i} className="issue-item">
                  <div className="issue-type">{issue.issue_type}</div>
                  <div className="issue-content">{issue.description}</div>
                  <div className="issue-severity">Severity: {issue.severity}</div>
                </li>
              ))}
              {(!summary.issues || summary.issues.length === 0) && (
                <li className="no-issues">No issues detected</li>
              )}
            </ul>
          </div>
          
          {summary.flight_pattern && (
            <div className="analysis-card flight-pattern-card">
              <h3>Flight Pattern</h3>
              <div className="metrics-grid">
                <div className="metric-item">
                  <span className="metric-label">Hover Time</span>
                  <span className="metric-value">
                    {summary.flight_pattern.hover_duration ? 
                     `${summary.flight_pattern.hover_duration.toFixed(1)}s` : "N/A"}
                  </span>
                </div>
                <div className="metric-item">
                  <span className="metric-label">Motion Time</span>
                  <span className="metric-value">
                    {summary.flight_pattern.motion_duration ? 
                     `${summary.flight_pattern.motion_duration.toFixed(1)}s` : "N/A"}
                  </span>
                </div>
                <div className="metric-item">
                  <span className="metric-label">Hover Count</span>
                  <span className="metric-value">{summary.flight_pattern.hover_count || 0}</span>
                </div>
                <div className="metric-item">
                  <span className="metric-label">Motion Count</span>
                  <span className="metric-value">{summary.flight_pattern.motion_count || 0}</span>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    );
  };
  
  // Detect what type of data we received
  const isBatchAnalysis = summary && (
    summary.total_files !== undefined && 
    summary.log_summaries !== undefined
  );
  
  console.log("Current view mode:", viewMode);
  console.log("Current flight ID:", flightId);
  console.log("Current summary:", summary);
  
  // Main render function
  return (
    <div className="ai-analysis-content">
      {loading ? (
        <div className="ai-summary-loading">
          <div className="spinner"></div>
          <p className="loading-text">
            {regenerating ? 'Regenerating analysis' : 'Analyzing logs'}
            <span className="blink">...</span>
          </p>
        </div>
      ) : error ? (
        <div className="ai-summary-error">
          <p className="error-message">{error}</p>
          <button 
            className="retry-button"
            onClick={() => {
              setError(null);
              setSummary(null);
              if (results && results.length > 0) {
                const isBatchProcessing = results.some(item => 
                  item.key === "Batch processing Complete!"
                );
                fetchAISummary(isBatchProcessing, reportType);
              }
            }}
          >
            Retry Analysis
          </button>
        </div>
      ) : summary ? (
        <div className="ai-summary-content">
          <div className="summary-header">
            <h2>AI Flight Analysis</h2>
            
            {/* Add the report type dropdown here */}
            <div className="report-type-selector">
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
              className="regenerate-button" 
              onClick={() => {
                console.log("Regenerate button clicked");
                setRegenerating(true);
                
                // Force a small delay to ensure state is updated
                setTimeout(() => {
                  const isBatchProcessing = results.some(item => 
                    item.key === "Batch processing Complete!"
                  );
                  console.log("Calling fetchAISummary with regenerating =", true);
                  fetchAISummary(isBatchProcessing, reportType);
                }, 10);
              }}
            >
              Regenerate
            </button>
          </div>
          
          {/* Add tab navigation */}
          <div className="tab-navigation">
            <button 
              className={`tab-button ${viewMode === 'summary' ? 'active' : ''}`}
              onClick={() => handleTabChange('summary')}
            >
              Summary
            </button>
            <button 
              className={`tab-button ${viewMode === 'chat' ? 'active' : ''}`}
              onClick={() => handleTabChange('chat')}
            >
              Chat
            </button>
          </div>
          
          {/* Conditional rendering based on selected tab */}
          {viewMode === 'summary' ? (
            <div className="summary-view">
              {/* Display appropriate component based on data type */}
              {isBatchAnalysis ? (
                <BatchSummaryDisplay summary={summary} />
              ) : (
                <SingleLogDisplay summary={summary} />
              )}
              
              {/* Debug section */}
              <details className="raw-data-section">
                <summary>View Raw Data</summary>
                <pre className="raw-data-content">
                  {JSON.stringify(summary, null, 2)}
                </pre>
              </details>
            </div>
          ) : (
            <div className="chat-view">
              {/* Add the chat interface */}
              <ChatInterface 
                flightId={flightId} 
                summary={summary}
              />
            </div>
          )}
        </div>
      ) : isAIAssistSelected ? (
        <div className="ai-summary-loading">
          <div className="spinner"></div>
          <p className="loading-text">Waiting for analysis to begin<span className="blink">...</span></p>
        </div>
      ) : null}
      
      {/* Only show in development */}
      {process.env.NODE_ENV === 'development' && (
        <div className="debug-tools" style={{ position: 'fixed', bottom: '10px', right: '10px', zIndex: 9999 }}>
          <button onClick={() => console.log('Current state:', { summary, cache: summaryCacheRef, results })}>
            Log Debug
          </button>
        </div>
      )}
    </div>
  );
};

export default AISummary;