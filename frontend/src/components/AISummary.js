import React, { useState, useEffect, useCallback, useRef } from 'react';
import axios from 'axios';
import './AISummary.css';
import DownloadButton from './DownloadButton';

// Create a cache outside component for persistence across renders
const summaryCache = {
  data: null,
  timestamp: null,
  modelInfo: null,
  logFile: null,
  reportType: 'detailed' // Default report type
};

const AISummary = ({ refreshTrigger, mode, onToggle, displayInCenter = false }) => {
  const [summary, setSummary] = useState('');
  const [logFile, setLogFile] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [timestamp, setTimestamp] = useState('');
  const [modelInfo, setModelInfo] = useState('');
  const [reportType, setReportType] = useState(summaryCache.reportType || 'detailed');
  
  // Use refs to track state without triggering re-renders
  const requestInProgress = useRef(false);
  const isExpanded = mode !== 'minimized';

  // No automatic fetch on mount - only when generate button is clicked
  useEffect(() => {
    // Only update from cache if available
    if (summaryCache.data) {
      console.log("Using cached data on mount");
      setSummary(summaryCache.data);
      setLogFile(summaryCache.logFile || '');
      setTimestamp(summaryCache.timestamp || new Date().toLocaleString());
      setModelInfo(summaryCache.modelInfo || 'GPT Model');
      setReportType(summaryCache.reportType || 'detailed');
    }
  }, []);

  // Function to fetch the AI summary
  const fetchSummary = useCallback(async (forceRefresh = false) => {
    // Prevent multiple simultaneous requests
    if (requestInProgress.current && !forceRefresh) {
      console.log("Request already in progress, skipping");
      return;
    }
    
    // If we have cached data for this report type and aren't forcing refresh, use cache
    if (summaryCache.data && summaryCache.reportType === reportType && !forceRefresh) {
      console.log("Using cached summary data for report type:", reportType);
      setSummary(summaryCache.data);
      setLogFile(summaryCache.logFile || '');
      setTimestamp(summaryCache.timestamp || new Date().toLocaleString());
      setModelInfo(summaryCache.modelInfo || 'GPT Model');
      return;
    }
    
    setLoading(true);
    setError(null);
    requestInProgress.current = true;
    
    try {
      console.log(`AISummary: Fetching ${reportType} summary...`);
      const response = await axios.get('/get_ai_summary', {
        params: { report_type: reportType }
      });
      
      // Set current timestamp
      const now = new Date();
      const formattedTime = now.toLocaleString();
      
      let summaryText = '';
      let logFileName = '';
      let modelName = 'GPT Model';
      
      if (response.data) {
        if (typeof response.data === 'string') {
          summaryText = response.data;
        } else if (response.data.summary) {
          summaryText = response.data.summary;
          logFileName = response.data.log_file || '';
          modelName = response.data.model || 'GPT Model';
        } else if (response.data.text) {
          summaryText = response.data.text;
          logFileName = response.data.log_content || '';
          modelName = response.data.model || 'GPT Model';
        } else {
          throw new Error('Summary format not recognized');
        }
        
        // Update state
        setSummary(summaryText);
        setLogFile(logFileName);
        setTimestamp(formattedTime);
        setModelInfo(modelName);
        
        // Update cache
        summaryCache.data = summaryText;
        summaryCache.logFile = logFileName;
        summaryCache.timestamp = formattedTime;
        summaryCache.modelInfo = modelName;
        summaryCache.reportType = reportType;
      } else {
        throw new Error('No data received from server');
      }
    } catch (err) {
      console.error('Error fetching AI summary:', err);
      setError(`Failed to load AI summary: ${err.message}`);
    } finally {
      setLoading(false);
      requestInProgress.current = false;
    }
  }, [reportType]);

  // Handle the refresh trigger (explicit refresh)
  useEffect(() => {
    if (refreshTrigger > 0) {
      console.log("Refresh trigger activated, forcing refresh");
      fetchSummary(true); // Force refresh
    }
  }, [refreshTrigger, fetchSummary]);

  // Handle changing the report type
  const handleReportTypeChange = (e) => {
    const newType = e.target.value;
    setReportType(newType);
    summaryCache.reportType = newType;
    
    // Don't automatically fetch when type changes - wait for user to click generate
    console.log("Report type changed to:", newType);
  };

  // Get the filename from session storage or use a default
  const getFileName = () => {
    // Try to get the filename from localStorage or session storage
    const storedFileName = sessionStorage.getItem('fileName') || 
                          localStorage.getItem('currentFileName') || 
                          'log-file';
    return storedFileName.replace(/\.[^/.]+$/, ''); // Remove extension if present
  };

  // Add this function to render the structured data
  const renderStructuredSummary = (data) => {
    // If it's a string, just return it
    if (typeof data === 'string') {
      return <div className="summary-markdown">{data}</div>;
    }
    
    // Handle object data (from Pydantic model)
    return (
      <div className="structured-summary">
        <div className="flight-status-section">
          <div className="flight-meta">
            <div>Drone: {data.drone_type || 'Unknown'}</div>
            <div>Firmware: {data.firmware_version || 'Unknown'}</div>
            <div>Duration: {data.flight_duration ? `${data.flight_duration.toFixed(2)}s` : 'Unknown'}</div>
          </div>
        </div>
        
        {/* Flight Summary Section - New Addition */}
        {data.flight_summary && (
          <div className="summary-section flight-summary">
            <h3>Flight Summary</h3>
            <p>{data.flight_summary}</p>
          </div>
        )}
        
        {/* Issues - with detailed stats */}
        {Array.isArray(data.issues) && data.issues.length > 0 && (
          <div className="summary-section">
            <h3>Issues</h3>
            <ul className="issues-list">
              {data.issues.map((issue, idx) => (
                <li key={idx} className="issue-item">
                  <div className="issue-header">
                    <span className="issue-type">{issue.issue_type}</span>
                  </div>
                  <p className="issue-desc">{issue.description}</p>
                  
                  {/* Display detailed values if available */}
                  {issue.values && Object.keys(issue.values).length > 0 && (
                    <div className="issue-details">
                      <div className="value-grid">
                        {Object.entries(issue.values).map(([key, value]) => (
                          <div key={key} className="value-item">
                            <span className="value-label">{key}:</span>
                            <span className="value-number">{typeof value === 'number' ? value.toFixed(2) : value}</span>
                          </div>
                        ))}
                      </div>
                      
                      {issue.timestamps && issue.timestamps.length > 0 && (
                        <div className="timestamps">
                          <span className="timestamp-label">At times:</span>
                          {issue.timestamps.map((timestamp, i) => (
                            <span key={i} className="timestamp-value">
                              {typeof timestamp === 'number' ? timestamp.toFixed(2) : timestamp}s
                              {i < issue.timestamps.length - 1 ? ', ' : ''}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}
        
        {/* Flight Pattern */}
        {data.flight_pattern && (
          <div className="summary-section">
            <h3>Flight Pattern</h3>
            <div className="pattern-grid">
              <div>Total: {data.flight_pattern.total_duration?.toFixed(2)}s</div>
              <div>Hover: {data.flight_pattern.hover_duration?.toFixed(2)}s ({data.flight_pattern.hover_count} times)</div>
              <div>Motion: {data.flight_pattern.motion_duration?.toFixed(2)}s ({data.flight_pattern.motion_count} times)</div>
              <div>Fast: {data.flight_pattern.fastforward_duration?.toFixed(2)}s ({data.flight_pattern.fastforward_count} times)</div>
            </div>
            
            {/* Display timestamp ranges if available */}
            {data.flight_pattern.hover_timestamps && data.flight_pattern.hover_timestamps.length > 0 && (
              <div className="timestamp-ranges">
                <h4>Hover Timestamps</h4>
                <div className="timestamp-list">
                  {data.flight_pattern.hover_timestamps.map((range, idx) => (
                    <div key={`hover-${idx}`} className="timestamp-range">
                      {Array.isArray(range) && range.length === 2 
                        ? `${range[0]?.toFixed(2)}s - ${range[1]?.toFixed(2)}s` 
                        : range}
                    </div>
                  ))}
                </div>
              </div>
            )}
            
            {data.flight_pattern.motion_timestamps && data.flight_pattern.motion_timestamps.length > 0 && (
              <div className="timestamp-ranges">
                <h4>Motion Timestamps</h4>
                <div className="timestamp-list">
                  {data.flight_pattern.motion_timestamps.map((range, idx) => (
                    <div key={`motion-${idx}`} className="timestamp-range">
                      {Array.isArray(range) && range.length === 2 
                        ? `${range[0]?.toFixed(2)}s - ${range[1]?.toFixed(2)}s` 
                        : range}
                    </div>
                  ))}
                </div>
              </div>
            )}
            
            {data.flight_pattern.fastforward_timestamps && data.flight_pattern.fastforward_timestamps.length > 0 && (
              <div className="timestamp-ranges">
                <h4>Fastforward Timestamps</h4>
                <div className="timestamp-list">
                  {data.flight_pattern.fastforward_timestamps.map((range, idx) => (
                    <div key={`fast-${idx}`} className="timestamp-range">
                      {Array.isArray(range) && range.length === 2 
                        ? `${range[0]?.toFixed(2)}s - ${range[1]?.toFixed(2)}s` 
                        : range}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
        
        {/* Recommendations */}
        {Array.isArray(data.recommendations) && data.recommendations.length > 0 && (
          <div className="summary-section">
            <h3>Recommendations</h3>
            <ul className="recommendations-list">
              {data.recommendations.map((rec, idx) => (
                <li key={idx}>{rec}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    );
  };

  return (
    <div className={`ai-summary ${mode} ${displayInCenter ? 'center-display' : ''}`}>
      <div className="summary-header modern">
        <div className="header-left">
          <h2>AI Flight Analysis</h2>
          {logFile && <span className="log-badge">{logFile}</span>}
        </div>
        
        {!displayInCenter && (
          <div className="header-controls">
            <div className="report-type-selector">
              <select 
                className="sleek-select"
                value={reportType} 
                onChange={handleReportTypeChange}
                disabled={loading}
              >
                <option value="detailed">Detailed</option>
                <option value="concise">Concise</option>
                <option value="summary">Summary</option>
              </select>
            </div>
            
            <div className="button-group">
              <button 
                className="analyze-button" 
                onClick={() => fetchSummary(true)}
                disabled={loading}
              >
                {loading ? 'Generating AI Report...' : 'Generate AI Report'}
              </button>
              
              {summary && !loading && !error && (
                <DownloadButton 
                  summaryText={typeof summary === 'string' ? summary : JSON.stringify(summary, null, 2)} 
                  fileName={getFileName()}
                  className="download-button-inline"
                />
              )}
            </div>
            
            {onToggle && (
              <button className="view-toggle" onClick={onToggle}>
                {mode === 'expanded' ? '−' : '+'}
              </button>
            )}
          </div>
        )}
      </div>
      
      <div className="summary-body">
        {loading ? (
          <div className="loading-container">
            <div className="loading-spinner"></div>
            <p>Generating AI report from flight data...</p>
          </div>
        ) : error ? (
          <div className="error-container">
            <p>{error}</p>
          </div>
        ) : summary ? (
          <div className="summary-content">
            {timestamp && (
              <div className="metadata-bar">
                <span>Generated: {timestamp}</span>
                <span>•</span>
                <span>{reportType.charAt(0).toUpperCase() + reportType.slice(1)}</span>
                {modelInfo && (
                  <>
                    <span>•</span>
                    <span>{modelInfo}</span>
                  </>
                )}
              </div>
            )}
            
            {renderStructuredSummary(summary)}
          </div>
        ) : (
          <div className="empty-state">
            <p>Select analysis type and click "Generate AI Report" to begin</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default AISummary; 