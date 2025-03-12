import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './AISummary.css';

const AISummary = ({ refreshTrigger }) => {
  const [summary, setSummary] = useState('');
  const [logFile, setLogFile] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [rawResponse, setRawResponse] = useState(null);

  // This effect runs on component mount
  useEffect(() => {
    // Initial load - fetch summary if available
    fetchSummary();
  }, []);

  // This effect runs whenever refreshTrigger changes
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
      
      // Store the raw response for debugging
      setRawResponse(response.data);
      
      // Check all possible ways the summary might be structured
      if (response.data) {
        if (typeof response.data === 'string') {
          // If the response is a string directly
          setSummary(response.data);
          setLogFile('');
        } else if (response.data.summary) {
          // If the response has a summary property
          setSummary(response.data.summary);
          setLogFile(response.data.log_file || '');
        } else if (response.data.text) {
          // If the response has a text property
          setSummary(response.data.text);
          setLogFile(response.data.log_content || '');
        } else {
          // If we can't find the summary in any expected location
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
    <div className="ai-summary-container">
      <h3>AI Analysis Summary</h3>
      {loading ? (
        <p>Generating AI analysis...</p>
      ) : error ? (
        <div>
          <p className="error-message">{error}</p>
          {rawResponse && (
            <details>
              <summary>Debug Info</summary>
              <pre className="debug-info">
                {JSON.stringify(rawResponse, null, 2)}
              </pre>
            </details>
          )}
        </div>
      ) : summary ? (
        <div className="summary-content">
          <p className="log-file-info">Analysis of: {logFile}</p>
          <div className="summary-text">{summary}</div>
        </div>
      ) : (
        <div>
          <p>No analysis available. Download a log file to generate analysis.</p>
          {rawResponse && (
            <details>
              <summary>Debug Info</summary>
              <pre className="debug-info">
                {JSON.stringify(rawResponse, null, 2)}
              </pre>
            </details>
          )}
        </div>
      )}
    </div>
  );
}

export default AISummary; 