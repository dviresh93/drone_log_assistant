import React, { useState, useEffect } from 'react';
import './AISummary.css';
import ChatInterface from './ChatInterface';

// Export the summaryCache object that App.js is trying to access
export const summaryCache = {
  data: null,
  timestamp: null,
  modelInfo: null,
  logFile: null,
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
  
  // Process results to extract summary data
  useEffect(() => {
    if (!results || results.length === 0 || !isAIAssistSelected) return;
    
    // Check for batch processing indicator
    const isBatchProcessing = results.some(item => 
      item.key === "Batch processing Complete!"
    );
    
    fetchAISummary(isBatchProcessing, reportType);
  }, [results, isAIAssistSelected]);
  
  // Enhanced fetchAISummary with multiple endpoint attempts and better error handling
  const fetchAISummary = (isBatchProcessing, type) => {
    setLoading(true);
    setError(null);
    
    console.log(`Fetching ${type} AI summary for`, isBatchProcessing ? 'batch processing' : 'single file');
    console.log("Regenerating status:", regenerating);
    
    // Check cache first if not regenerating
    if (!regenerating && 
        summaryCache.data && 
        summaryCache.reportType === type && 
        new Date().getTime() - summaryCache.timestamp < 3600000) { // 1 hour cache
      console.log("Using cached summary data");
      setSummary(summaryCache.data);
      setLoading(false);
      return;
    }
    
    // Try different endpoints in sequence
    const tryEndpoints = async () => {
      // List of endpoints to try in order
      const endpoints = [
        `/get_ai_summary?report_type=${type}`,
        `/get_concise_ai_summary?report_type=${type}`,
        `/api/ai_summary?report_type=${type}`
      ];
      
      for (let i = 0; i < endpoints.length; i++) {
        const endpoint = endpoints[i];
        console.log(`Trying endpoint ${i+1}/${endpoints.length}: ${endpoint}`);
        
        try {
          const response = await fetch(endpoint);
          
          if (!response.ok) {
            console.log(`Endpoint ${endpoint} returned ${response.status}`);
            continue; // Try the next endpoint
          }
          
          const data = await response.json();
          console.log('AI summary response:', data);
          
          if (data.summary) {
            // Check if the summary is already an object
            const summaryData = typeof data.summary === 'string' 
              ? JSON.parse(data.summary) 
              : data.summary;
            
            // Store the processing mode with the summary data
            summaryData.processing_mode = data.processing_mode || (isBatchProcessing ? "batch" : "single");
            
            // Update the cache
            summaryCache.data = data;
            summaryCache.timestamp = new Date().getTime();
            summaryCache.reportType = type;
            
            setSummary(summaryData);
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
            console.log("No summary data in response");
          }
        } catch (err) {
          console.error(`Error with endpoint ${endpoint}:`, err);
          // Continue to next endpoint
        }
      }
      
      // If we get here, all endpoints failed
      console.error('All endpoints failed');
      
      // Create mock data for development/testing
      if (process.env.NODE_ENV === 'development') {
        console.log("Creating mock AI summary data for development");
        
        const mockData = {
          log_file: "mock-log.ulg",
          processing_mode: isBatchProcessing ? "batch" : "single",
          summary: {
            common_issues: [
              "Mock GPS signal interference",
              "Mock battery voltage fluctuation"
            ],
            recommendations: [
              "Mock: Check GPS antenna placement",
              "Mock: Verify battery health"
            ],
            log_summaries: [{
              filename: "mock-log",
              issues: ["Mock issue 1", "Mock issue 2"],
              status: "MOCK"
            }],
            pass_rate: 0.5,
            fail_rate: 0.5,
            invalid_rate: 0,
            total_files: 1,
            processing_mode: isBatchProcessing ? "batch" : "single"
          }
        };
        
        setSummary(mockData.summary);
        summaryCache.data = mockData;
        summaryCache.timestamp = new Date().getTime();
        summaryCache.reportType = type;
        
        if (!flightId) {
          const newFlightId = `flight-${Date.now()}`;
          setFlightId(newFlightId);
        }
        
        setLoading(false);
        setRegenerating(false);
        setError("Using mock data (API endpoints not available)");
        return;
      }
      
      setError("Failed to fetch AI summary. Please try again.");
      setLoading(false);
      setRegenerating(false);
    };
    
    // Start the endpoint attempts
    tryEndpoints();
  };
  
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
  
  // Render single log summary with enhanced presentation
  const renderSingleLogSummary = () => {
    // Use console.log to help debug
    console.log("Rendering single log summary with data:", summary);
    
    // Access the nested summary structure
    const summaryData = summary.summary || {};
    
    // Get the first log summary from the array (for single file mode)
    const logSummary = summary.log_summaries && summary.log_summaries.length > 0 
      ? summary.log_summaries[0] 
      : null;
    
    // The filename is in different places in the API response
    const filename = logSummary?.filename || 
                     summary.log_file || 
                     summary.filename ||
                     "Unknown file";
    
    // Extract other relevant data from summary
    const status = logSummary?.status || summary.status || "UNKNOWN";
    const droneType = summary.drone_type || "Unknown";
    const firmwareVersion = summary.firmware_version || "Unknown";
    const flightDuration = summary.flight_duration || "Unknown";
    
    // Issues and recommendations
    const issues = logSummary?.issues || summary.issues || [];
    const recommendations = summary.recommendations || [];
    
    // Flight pattern data if available
    const flightPattern = summary.flight_pattern || {};
    
    return (
      <div className="single-log-summary">
        <div className="flight-status-section">
          <div className={`status-badge ${status.toLowerCase()}`}>
            {status}
          </div>
          <div className="filename-display">{filename}</div>
        </div>
        
        {/* Drone Information Section */}
        <div className="drone-info-section">
          <div className="info-group">
            <span className="info-label">Drone Type:</span>
            <span className="info-value">{droneType}</span>
          </div>
          <div className="info-group">
            <span className="info-label">Firmware:</span>
            <span className="info-value">{firmwareVersion}</span>
          </div>
          <div className="info-group">
            <span className="info-label">Flight Duration:</span>
            <span className="info-value">{flightDuration}</span>
          </div>
        </div>
        
        {/* Flight Pattern Section */}
        {Object.keys(flightPattern).length > 0 && (
          <div className="flight-pattern-section">
            <h3 className="section-title">Flight Pattern Analysis</h3>
            <div className="flight-pattern-metrics">
              {Object.entries(flightPattern).map(([key, value]) => {
                // Format the key for display
                const formattedKey = key
                  .replace(/_/g, ' ')
                  .replace(/\b\w/g, l => l.toUpperCase());
                
                return (
                  <div key={key} className="pattern-metric">
                    <span className="metric-label">{formattedKey}:</span>
                    <span className="metric-value">{value}</span>
                  </div>
                );
              })}
            </div>
          </div>
        )}
        
        <div className="analysis-cards">
          {/* Issues Card */}
          <div className="analysis-card issues-card">
            <h3>
              <span className="issues-icon">⚠️</span> 
              Issues
              {issues.length > 0 && 
                <span className="issues-count">{issues.length}</span>
              }
            </h3>
            
            {issues && issues.length > 0 ? (
              <ul className="issues-list">
                {issues.map((issue, idx) => (
                  <li key={idx} className="issue-item">
                    <div className="issue-content">
                      {issue}
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <div className="no-issues">
                <div className="no-issues-icon">✅</div>
                <p>No issues detected in this flight log.</p>
              </div>
            )}
          </div>
          
          {/* Recommendations Card */}
          <div className="analysis-card recommendations-card">
            <h3>
              <span className="recommendations-icon">💡</span> 
              Recommendations
              {recommendations.length > 0 && 
                <span className="recommendations-count">{recommendations.length}</span>
              }
            </h3>
            
            {recommendations && recommendations.length > 0 ? (
              <ul className="recommendations-list">
                {recommendations.map((rec, idx) => (
                  <li key={idx} className="recommendation-item">
                    <div className="recommendation-content">
                      {rec}
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <div className="no-recommendations">
                <div className="no-recommendations-icon">👍</div>
                <p>No recommendations needed for this flight.</p>
              </div>
            )}
          </div>
        </div>
        
        {/* Raw Data Section (for debugging or advanced users) */}
        {reportType === 'detailed' && (
          <div className="raw-data-section">
            <details>
              <summary>Raw Analysis Data</summary>
              <pre className="raw-data-content">
                {JSON.stringify(summary, null, 2)}
              </pre>
            </details>
          </div>
        )}
      </div>
    );
  };
  
  // Render batch summary analysis
  const renderBatchSummary = () => {
    const commonIssues = summary.common_issues || [];
    const recommendations = summary.recommendations || [];
    const logSummaries = summary.log_summaries || [];
    const totalFiles = summary.total_files || 0;
    const passRate = summary.pass_rate || 0;
    const failRate = summary.fail_rate || 0;
    const invalidRate = summary.invalid_rate || 0;
    
    return (
      <div className="batch-summary">
        <div className="batch-header">
          <h3>Batch Analysis Results</h3>
          <div className="batch-stats">
            <div className="stat-item total">
              <span className="stat-label">Total Files:</span>
              <span className="stat-value">{totalFiles}</span>
            </div>
            <div className="stat-item pass">
              <span className="stat-label">Pass Rate:</span>
              <span className="stat-value">{Math.round(passRate * 100)}%</span>
            </div>
            <div className="stat-item fail">
              <span className="stat-label">Fail Rate:</span>
              <span className="stat-value">{Math.round(failRate * 100)}%</span>
            </div>
            <div className="stat-item invalid">
              <span className="stat-label">Invalid Rate:</span>
              <span className="stat-value">{Math.round(invalidRate * 100)}%</span>
            </div>
          </div>
        </div>
        
        <div className="batch-content">
          <div className="batch-section common-issues">
            <h3>Common Issues</h3>
            {commonIssues.length > 0 ? (
              <ul className="issues-list">
                {commonIssues.map((issue, idx) => (
                  <li key={idx} className="issue-item">{issue}</li>
                ))}
              </ul>
            ) : (
              <p className="no-issues">No common issues detected across logs.</p>
            )}
          </div>
          
          <div className="batch-section recommendations">
            <h3>Recommendations</h3>
            {recommendations.length > 0 ? (
              <ul className="recommendations-list">
                {recommendations.map((rec, idx) => (
                  <li key={idx} className="recommendation-item">{rec}</li>
                ))}
              </ul>
            ) : (
              <p className="no-recommendations">No recommendations needed.</p>
            )}
          </div>
          
          <div className="batch-section log-summaries">
            <h3>Individual Log Summaries</h3>
            {logSummaries.length > 0 ? (
              <div className="log-summaries-list">
                {logSummaries.map((log, idx) => (
                  <div key={idx} className={`log-summary-item ${log.status?.toLowerCase()}`}>
                    <h4 className="log-filename">{log.filename}</h4>
                    <span className={`log-item-status ${log.status?.toLowerCase()}`}>
                      {log.status}
                    </span>
                    
                    {log.issues && log.issues.length > 0 && (
                      <div className="log-item-issues">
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
            ) : (
              <p className="no-logs">No individual log data available.</p>
            )}
          </div>
        </div>
      </div>
    );
  };
  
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
        <div className="summary-content">
          {/* Header with controls */}
          <div className="ai-summary-header">
            <h2>AI Flight Analysis</h2>
            <div className="ai-summary-controls">
              {viewMode === 'summary' && (
                <div className="report-type-selector">
                  <label htmlFor="report-type">Report Type:</label>
                  <select 
                    id="report-type"
                    className="report-type-dropdown"
                    value={reportType}
                    onChange={handleReportTypeChange}
                    disabled={regenerating}
                  >
                    <option value="concise">Concise</option>
                    <option value="detailed">Detailed</option>
                    <option value="summary">Brief</option>
                  </select>
                </div>
              )}
              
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
                disabled={loading || viewMode === 'chat'}
              >
                <span>{regenerating || loading ? 'Regenerating...' : 'Regenerate'}</span>
              </button>
            </div>
          </div>
          
          {/* Tab navigation */}
          <div className="summary-tabs">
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
          
          <div className="tab-content">
            {viewMode === 'summary' ? (
              <div className="summary-tab">
                {summary.processing_mode === "batch" ? (
                  renderBatchSummary()
                ) : (
                  renderSingleLogSummary()
                )}
              </div>
            ) : (
              <div className="chat-tab">
                {/* Properly render the ChatInterface component */}
                {flightId ? (
                  <ChatInterface 
                    flightId={flightId} 
                    isVisible={viewMode === 'chat'} 
                  />
                ) : (
                  <div className="chat-error">
                    <p>Unable to initialize chat. Missing flight ID.</p>
                    <button onClick={() => {
                      const newFlightId = `flight-${Date.now()}`;
                      setFlightId(newFlightId);
                    }}>
                      Try Again
                    </button>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      ) : isAIAssistSelected ? (
        <div className="ai-summary-loading">
          <div className="spinner"></div>
          <p className="loading-text">Waiting for analysis to begin<span className="blink">...</span></p>
        </div>
      ) : null}
    </div>
  );
};

export default AISummary;