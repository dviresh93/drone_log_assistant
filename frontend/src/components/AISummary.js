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

  return (
    <div 
      className={`ai-summary-container ${displayInCenter ? 'in-center' : isExpanded ? 'expanded' : 'minimized'}`}
      onClick={!isExpanded && !displayInCenter ? onToggle : undefined}
    >
      <div className={`ai-summary-content ${isExpanded || displayInCenter ? 'visible' : ''}`}>
        <div className="ai-summary-header">
          <h2>AI Analysis</h2>
          <div className="ai-summary-controls">
            <div className="report-type-selector">
              <label htmlFor="report-type">Report Type:</label>
              <select 
                id="report-type" 
                value={reportType} 
                onChange={handleReportTypeChange}
                className="report-type-dropdown"
              >
                <option value="detailed">Detailed</option>
                <option value="summary">Summary</option>
                <option value="concise">Concise</option>
              </select>
            </div>
            
            <button 
              className={summary ? "regenerate-button" : "generate-button"} 
              onClick={() => fetchSummary(true)}
              disabled={loading}
            >
              {summary ? "Regenerate Report" : "Generate Report"}
            </button>
            
            {summary && (
              <DownloadButton 
                summaryText={summary} 
                fileName={getFileName()} 
              />
            )}
          </div>
        </div>
        
        {loading ? (
          <div className="ai-loading">
            <div className="loading-spinner"></div>
            <p>Generating AI analysis...</p>
          </div>
        ) : error ? (
          <div className="ai-error">{error}</div>
        ) : summary ? (
          <div className="summary-content">
            {timestamp && (
              <div className="ai-metadata">
                <span className="ai-timestamp">Generated: {timestamp}</span>
                <span className="ai-report-type">Type: {reportType.charAt(0).toUpperCase() + reportType.slice(1)}</span>
                {modelInfo && <span className="ai-model">Model: {modelInfo}</span>}
              </div>
            )}
            <p className="log-file-info">Analysis of: {logFile}</p>
            <div className="summary-text">{summary}</div>
          </div>
        ) : (
          <div className="empty-state">
            <p>No analysis available yet. Select a report type and click "Generate Report" to analyze the uploaded log file.</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default AISummary; 