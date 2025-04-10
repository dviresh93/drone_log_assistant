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
  
  // Process results to extract summary data
  useEffect(() => {
    if (!results || results.length === 0 || !isAIAssistSelected) return;
    
    // Check for batch processing indicator
    const isBatchProcessing = results.some(item => 
      item.key === "Batch processing Complete!"
    );
    
    if (isBatchProcessing) {
      setLoading(true);
      setError(null);
      
      // For batch processing, fetch the AI summary directly
      fetch('/get_ai_summary')
        .then(response => {
          if (!response.ok) {
            throw new Error(`Server responded with status: ${response.status}`);
          }
          return response.json();
        })
        .then(data => {
          if (data.summary) {
            // Check if the summary is already an object
            const summaryData = typeof data.summary === 'string' 
              ? JSON.parse(data.summary) 
              : data.summary;
            
            // Store the processing mode with the summary data
            summaryData.processing_mode = data.processing_mode || "batch";
            
            setSummary(summaryData);
          } else {
            setError("No summary data available");
          }
        })
        .catch(error => {
          setError(`Error: ${error.message}`);
        })
        .finally(() => {
          setLoading(false);
        });
    }
  }, [results, isAIAssistSelected]);
  
  // Render batch summary with enhanced presentation
  const renderBatchSummary = () => {
    return (
      <div className="batch-summary">
        <h2>Batch Analysis Summary</h2>
        
        <div className="batch-metrics">
          <div className="metric">
            <span className="metric-label">Files Processed</span>
            <span className="metric-value">{summary.total_files || 0}</span>
          </div>
          
          <div className="metric">
            <span className="metric-label">Pass Rate</span>
            <span className="metric-value">{(summary.pass_rate * 100).toFixed(0)}%</span>
          </div>
          
          <div className="metric">
            <span className="metric-label">Fail Rate</span>
            <span className="metric-value">{(summary.fail_rate * 100).toFixed(0)}%</span>
          </div>
        </div>
        
        <div className="section-divider"></div>
        
        <h3>Common Issues</h3>
        {summary.common_issues && summary.common_issues.length > 0 ? (
          <ul className="common-issues">
            {summary.common_issues.map((issue, index) => (
              <li key={index}>{issue}</li>
            ))}
          </ul>
        ) : (
          <p>No common issues detected.</p>
        )}
        
        <div className="section-divider"></div>
        
        <h3>Recommendations</h3>
        {summary.recommendations && summary.recommendations.length > 0 ? (
          <ul className="recommendations">
            {summary.recommendations.map((rec, index) => (
              <li key={index}>{rec}</li>
            ))}
          </ul>
        ) : (
          <p>No recommendations available.</p>
        )}
        
        <div className="section-divider"></div>
        
        <h3>Log Details</h3>
        <div className="log-details">
          {summary.log_summaries && summary.log_summaries.map((log, index) => (
            <div key={index} className={`log-summary ${log.status.toLowerCase()}`}>
              <div className="log-filename">{log.filename}</div>
              <div className="log-status">
                Status: <strong>{log.status}</strong>
              </div>
              
              {log.issues && log.issues.length > 0 && (
                <div className="log-issues">
                  <strong>Issues:</strong>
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
    );
  };
  
  // Render single log summary with enhanced presentation
  const renderSingleLogSummary = () => {
    return (
      <div className="single-log-summary">
        <h2>Flight Log Analysis</h2>
        
        {/* Similar enhanced presentation for single log */}
      </div>
    );
  };
  
  // Render fallback content
  const renderFallbackContent = () => {
    return (
      <div className="fallback-content">
        <h2>Analysis Results</h2>
        <div className="json-content">
          <pre>{JSON.stringify(summary, null, 2)}</pre>
        </div>
      </div>
    );
  };

  // Main render function
  return (
    <div className="ai-analysis-content">
      {loading ? (
        <div className="ai-summary-loading">
          <div className="spinner"></div>
          <p className="loading-text">Analyzing logs<span className="blink">...</span></p>
        </div>
      ) : error ? (
        <div className="ai-summary-error">
          <p className="error-message">{error}</p>
          <button 
            className="refresh-button"
            onClick={() => {
              setError(null);
              setSummary(null);
              if (results && results.length > 0) {
                fetch('/get_ai_summary')
                  .then(response => response.json())
                  .then(data => {
                    if (data.summary) {
                      const summaryData = typeof data.summary === 'string' 
                        ? JSON.parse(data.summary) 
                        : data.summary;
                      summaryData.processing_mode = data.processing_mode || "batch";
                      setSummary(summaryData);
                    }
                  })
                  .catch(e => setError(`Error: ${e.message}`));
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
          ) : summary.drone_type || summary.issues || summary.flight_summary ? (
            renderSingleLogSummary()
          ) : (
            renderFallbackContent()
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