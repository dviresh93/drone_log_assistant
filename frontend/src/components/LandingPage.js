import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './LandingPage.css';

const LandingPage = () => {
  const [content, setContent] = useState({
    title: 'ULog Analyzer',
    summary: 'Loading...',
    instructions: [],
    limitations: [],
    key_features: [],
    supported_versions: {}
  });
  
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  useEffect(() => {
    const fetchContent = async () => {
      try {
        setLoading(true);
        const response = await axios.get('/landing_page_content');
        setContent(response.data);
        setLoading(false);
      } catch (err) {
        console.error('Error fetching landing page content:', err);
        setError('Failed to load landing page content.');
        setLoading(false);
      }
    };
    
    fetchContent();
  }, []);
  
  if (loading) {
    return <div className="landing-page-loading">Loading...</div>;
  }
  
  if (error) {
    return <div className="landing-page-error">{error}</div>;
  }
  
  return (
    <div className="landing-page">
      <h1 className="landing-title">{content.title}</h1>
      
      <div className="landing-summary-container">
        <div className="landing-summary">
          <p>{content.summary}</p>
        </div>
        
        <div className="version-section">
          <h2>Supported Firmware Versions</h2>
          <div className="version-grid">
            {Object.entries(content.supported_versions).map(([drone, versions]) => (
              <div key={drone} className="version-item">
                <h3>{drone}</h3>
                <div className="version-tags">
                  {versions.map((version, index) => (
                    <span key={`${drone}-${index}`} className="version-tag">{version}</span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
      
      <div className="landing-content-grid">
        <div className="landing-section instructions-section">
          <h2>Instructions</h2>
          <ol className="landing-list">
            {content.instructions.map((item, index) => (
              <li key={`instruction-${index}`}>{item}</li>
            ))}
          </ol>
        </div>
        
        <div className="landing-column">
          <div className="landing-section features-section">
            <h2>Key Features</h2>
            <ul className="landing-list">
              {content.key_features.map((item, index) => (
                <li key={`feature-${index}`}>{item}</li>
              ))}
            </ul>
          </div>
          
          <div className="landing-section limitations-section">
            <h2>Limitations</h2>
            <ul className="landing-list">
              {content.limitations.map((item, index) => (
                <li key={`limitation-${index}`}>{item}</li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
};

export default LandingPage; 