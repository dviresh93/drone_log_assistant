import React, { useState, useEffect } from 'react';
import './AISummary.css';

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
  
  // Process results to extract summary data
  useEffect(() => {
    if (!results || results.length === 0 || !isAIAssistSelected) return;
    
    // Check for batch processing indicator
    const isBatchProcessing = results.some(item => 
      item.key === "Batch processing Complete!"
    );
    
    fetchAISummary(isBatchProcessing, reportType);
  }, [results, isAIAssistSelected]);
  
  const fetchAISummary = (isBatchProcessing, type) => {
    setLoading(true);
    setError(null);
    
    console.log(`Fetching ${type} AI summary for`, isBatchProcessing ? 'batch processing' : 'single file');
    
    fetch(`/get_ai_summary?report_type=${type}`)
      .then(response => {
        if (!response.ok) {
          throw new Error(`Server responded with status: ${response.status}`);
        }
        return response.json();
      })
      .then(data => {
        console.log('AI summary response:', data);
        if (data.summary) {
          // Check if the summary is already an object
          const summaryData = typeof data.summary === 'string' 
            ? JSON.parse(data.summary) 
            : data.summary;
          
          // Store the processing mode with the summary data
          summaryData.processing_mode = data.processing_mode || (isBatchProcessing ? "batch" : "single");
          
          setSummary(summaryData);
        } else {
          setError("No summary data available");
        }
      })
      .catch(error => {
        console.error('Error fetching AI summary:', error);
        setError(`Error: ${error.message}`);
      })
      .finally(() => {
        setLoading(false);
        setRegenerating(false);
      });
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
  
  // Render single log summary with enhanced presentation
  const renderSingleLogSummary = () => {
    // Extract log summary from the first log if available
    const logSummary = summary.log_summaries && summary.log_summaries.length > 0 
      ? summary.log_summaries[0] 
      : null;
    
    const filename = logSummary?.filename || summary.filename || "Unknown file";
    const status = logSummary?.status || summary.status || "Unknown";
    const issues = logSummary?.issues || summary.issues || [];
    const recommendations = summary.recommendations || [];
    const flightSummary = summary.flight_summary || "";
    
    // Extract all available data from the summary
    const droneType = summary.drone_type || logSummary?.drone_type;
    const firmwareVersion = summary.firmware_version || logSummary?.firmware_version;
    const flightDuration = summary.flight_duration || logSummary?.flight_duration;
    const flightDistance = summary.flight_distance || logSummary?.flight_distance;
    const maxAltitude = summary.max_altitude || logSummary?.max_altitude;
    const maxSpeed = summary.max_speed || logSummary?.max_speed;
    const batteryInfo = summary.battery_info || logSummary?.battery_info;
    const performanceMetrics = summary.performance_metrics || logSummary?.performance_metrics || {};
    const detailedAnalysis = summary.detailed_analysis || logSummary?.detailed_analysis || "";
    
    return (
      <div className="single-log-summary">
        <div className="ai-summary-header">
          <h2>Flight Log Analysis</h2>
          <div className="ai-summary-controls">
            <div className="report-type-selector">
              <label htmlFor="report-type">Report Type:</label>
              <select 
                id="report-type" 
                className="report-type-dropdown"
                value={reportType}
                onChange={handleReportTypeChange}
                disabled={regenerating}
              >
                <option value="detailed">Detailed</option>
                <option value="concise">Concise</option>
                <option value="summary">Summary</option>
              </select>
            </div>
            <button 
              className="regenerate-button"
              onClick={() => {
                setRegenerating(true);
                const isBatchProcessing = results.some(item => 
                  item.key === "Batch processing Complete!"
                );
                fetchAISummary(isBatchProcessing, reportType);
              }}
              disabled={regenerating}
            >
              {regenerating ? 'Regenerating...' : 'Regenerate'}
            </button>
          </div>
        </div>
        
        <div className="flight-status-section">
          <div className={`status-badge ${status.toLowerCase()}`}>
            {status}
          </div>
          <div className="filename-display">{filename}</div>
        </div>
        
        {/* Drone Information Section */}
        <div className="info-section">
          {(droneType || firmwareVersion) && (
            <div className="info-card">
              <h3>Drone Information</h3>
              <div className="info-grid">
                {droneType && (
                  <div className="info-item">
                    <span className="info-label">Drone Type</span>
                    <span className="info-value">{droneType}</span>
                  </div>
                )}
                {firmwareVersion && (
                  <div className="info-item">
                    <span className="info-label">Firmware Version</span>
                    <span className="info-value">{firmwareVersion}</span>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
        
        {/* Flight Metrics Section */}
        <div className="info-section">
          {(flightDuration || flightDistance || maxAltitude || maxSpeed) && (
            <div className="info-card">
              <h3>Flight Metrics</h3>
              <div className="info-grid">
                {flightDuration && (
                  <div className="info-item">
                    <span className="info-label">Flight Duration</span>
                    <span className="info-value">{flightDuration}</span>
                  </div>
                )}
                {flightDistance && (
                  <div className="info-item">
                    <span className="info-label">Distance Traveled</span>
                    <span className="info-value">{flightDistance}</span>
                  </div>
                )}
                {maxAltitude && (
                  <div className="info-item">
                    <span className="info-label">Maximum Altitude</span>
                    <span className="info-value">{maxAltitude}</span>
                  </div>
                )}
                {maxSpeed && (
                  <div className="info-item">
                    <span className="info-label">Maximum Speed</span>
                    <span className="info-value">{maxSpeed}</span>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
        
        {/* Battery Information */}
        {batteryInfo && (
          <div className="info-section">
            <div className="info-card">
              <h3>Battery Information</h3>
              <div className="info-grid">
                {Object.entries(batteryInfo).map(([key, value]) => (
                  <div className="info-item" key={key}>
                    <span className="info-label">{key.replace(/_/g, ' ')}</span>
                    <span className="info-value">{value}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
        
        {/* Flight Summary */}
        {flightSummary && (
          <div className="flight-summary-card">
            <h3>Flight Summary</h3>
            <p className="flight-summary-text">{flightSummary}</p>
          </div>
        )}
        
        {/* Detailed Analysis */}
        {detailedAnalysis && (
          <div className="detailed-analysis-card">
            <h3>Detailed Analysis</h3>
            <p className="detailed-analysis-text">{detailedAnalysis}</p>
          </div>
        )}
        
        <div className="analysis-grid">
          {/* Left column - Issues */}
          <div className="analysis-column">
            {issues.length > 0 && (
              <div className="analysis-card issues-card">
                <h3>Identified Issues</h3>
                <ul className="issues-list">
                  {issues.map((issue, index) => (
                    <li key={index} className="issue-item">
                      <div className="issue-content">{issue}</div>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
          
          {/* Right column - Recommendations */}
          <div className="analysis-column">
            {recommendations.length > 0 && (
              <div className="analysis-card recommendations-card">
                <h3>Recommendations</h3>
                <ul className="recommendations-list">
                  {recommendations.map((rec, index) => (
                    <li key={index} className="recommendation-item">
                      <div className="recommendation-content">{rec}</div>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
        
        {/* Performance Metrics */}
        {Object.keys(performanceMetrics).length > 0 && (
          <div className="analysis-card metrics-card">
            <h3>Performance Metrics</h3>
            <div className="metrics-grid">
              {Object.entries(performanceMetrics).map(([key, value]) => (
                <div className="metric-item" key={key}>
                  <span className="metric-label">{key.replace(/_/g, ' ')}</span>
                  <span className="metric-value">{value}</span>
                </div>
              ))}
            </div>
          </div>
        )}
        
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
  
  // Render batch summary with enhanced presentation
  const renderBatchSummary = () => {
    return (
      <div className="batch-summary">
        <div className="ai-summary-header">
          <h2>Batch Analysis Results</h2>
          <div className="ai-summary-controls">
            <div className="report-type-selector">
              <label htmlFor="report-type">Report Type:</label>
              <select 
                id="report-type" 
                className="report-type-dropdown"
                value={reportType}
                onChange={handleReportTypeChange}
                disabled={regenerating}
              >
                <option value="detailed">Detailed</option>
                <option value="concise">Concise</option>
                <option value="summary">Summary</option>
              </select>
            </div>
            <button 
              className="regenerate-button"
              onClick={() => {
                setRegenerating(true);
                const isBatchProcessing = results.some(item => 
                  item.key === "Batch processing Complete!"
                );
                fetchAISummary(isBatchProcessing, reportType);
              }}
              disabled={regenerating}
            >
              {regenerating ? 'Regenerating...' : 'Regenerate'}
            </button>
          </div>
        </div>
        
        {/* Overview Section */}
        {summary.overview && (
          <div className="batch-overview-card">
            <h3>Overview</h3>
            <p className="batch-overview-text">{summary.overview}</p>
          </div>
        )}
        
        {/* Metrics section */}
        {summary.metrics && (
          <div className="batch-metrics-card">
            <h3>Analysis Metrics</h3>
            <div className="batch-metrics">
              {Object.entries(summary.metrics).map(([key, value]) => (
                <div className="metric" key={key}>
                  <span className="metric-label">{key.replace(/_/g, ' ')}</span>
                  <span className="metric-value">{value}</span>
                </div>
              ))}
            </div>
          </div>
        )}
        
        <div className="analysis-grid">
          {/* Left column */}
          <div className="analysis-column">
            {/* Common issues section */}
            {summary.common_issues && summary.common_issues.length > 0 && (
              <div className="analysis-card issues-card">
                <h3>Common Issues</h3>
                <ul className="common-issues">
                  {summary.common_issues.map((issue, index) => (
                    <li key={index} className="issue-item">
                      <div className="issue-content">{issue}</div>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
          
          {/* Right column */}
          <div className="analysis-column">
            {/* Recommendations section */}
            {summary.recommendations && summary.recommendations.length > 0 && (
              <div className="analysis-card recommendations-card">
                <h3>Recommendations</h3>
                <ul className="recommendations">
                  {summary.recommendations.map((rec, index) => (
                    <li key={index} className="recommendation-item">
                      <div className="recommendation-content">{rec}</div>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
        
        {/* Individual log summaries */}
        {summary.log_summaries && summary.log_summaries.length > 0 && (
          <div className="log-details-section">
            <h3>Individual Log Details</h3>
            <div className="log-details">
              {summary.log_summaries.map((log, index) => (
                <div key={index} className={`log-summary-card ${log.status.toLowerCase()}`}>
                  <div className="log-header">
                    <div className="log-filename">{log.filename}</div>
                    <div className={`log-status status-${log.status.toLowerCase()}`}>
                      {log.status}
                    </div>
                  </div>
                  
                  {log.flight_summary && (
                    <div className="log-flight-summary">
                      <h4>Flight Summary</h4>
                      <p>{log.flight_summary}</p>
                    </div>
                  )}
                  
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
        )}
        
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
          {summary.processing_mode === "batch" ? (
            renderBatchSummary()
          ) : (
            renderSingleLogSummary()
          )}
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