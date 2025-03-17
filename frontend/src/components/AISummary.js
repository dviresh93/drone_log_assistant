import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './AISummary.css';

const AISummary = ({ refreshTrigger, mode, onToggle, displayInCenter = false }) => {
  const [summary, setSummary] = useState('');
  const [logFile, setLogFile] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [rawResponse, setRawResponse] = useState(null);

  const isExpanded = mode !== 'minimized';

  useEffect(() => {
    if (isExpanded && !summary && !loading && !error) {
      fetchSummary();
    }
  }, [isExpanded, summary, loading, error]);

  useEffect(() => {
    if (refreshTrigger > 0) {
      fetchSummary();
    }
  }, [refreshTrigger]);

  const fetchSummary = async () => {
    setLoading(true);
    setError(null);
    
    try {
      console.log("AISummary: Fetching summary...");
      const response = await axios.get('/get_ai_summary');
      console.log("AISummary: Response received:", response.data);
      
      setRawResponse(response.data);
      
      if (response.data) {
        if (typeof response.data === 'string') {
          setSummary(response.data);
          setLogFile('');
        } else if (response.data.summary) {
          setSummary(response.data.summary);
          setLogFile(response.data.log_file || '');
        } else if (response.data.text) {
          setSummary(response.data.text);
          setLogFile(response.data.log_content || '');
        } else {
          setError('Summary format not recognized');
        }
      } else {
        setError('No data received from server');
      }
    } catch (err) {
      console.error('Error fetching AI summary:', err);
      setError(`Failed to load AI summary: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div 
      className={`ai-summary-container ${displayInCenter ? 'in-center' : isExpanded ? 'expanded' : 'minimized'}`}
      onClick={!isExpanded && !displayInCenter ? onToggle : undefined}
    >
      <div className="ai-summary-bar">
        <h3>AI Analysis</h3>
        {isExpanded && !displayInCenter && (
          <button 
            className="minimize-button" 
            onClick={(e) => {
              e.stopPropagation();
              onToggle();
            }}
            title="Minimize"
          >
            <span className="icon">_</span>
          </button>
        )}
      </div>
      <div className={`ai-summary-content ${isExpanded || displayInCenter ? 'visible' : ''}`}>
        {loading ? (
          <p className="loading-text">Generating AI analysis<span className="blink">...</span></p>
        ) : error ? (
          <div>
            <p className="error-message">{error}</p>
            {rawResponse && (
              <details>
                <summary>Debug Info</summary>
                <pre className="debug-info">{JSON.stringify(rawResponse, null, 2)}</pre>
              </details>
            )}
          </div>
        ) : summary ? (
          <div className="summary-content">
            <p className="log-file-info">Analysis of: {logFile}</p>
            <div className="summary-text">{summary}</div>
          </div>
        ) : (
          <p>No analysis available. Download a log file to generate analysis.</p>
        )}
      </div>
    </div>
  );
};

export default AISummary; 