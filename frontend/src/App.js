import React, { useState } from 'react';
import './App.css';
import KeyValueTable from './components/KeyValueTable';
import Loader from './components/Loader';

function App() {
  const [results, setResults] = useState([]);
  const [selectedContentKey, setSelectedContentKey] = useState(null);
  const [fileName, setFileName] = useState('');
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const [isFileUploaded, setIsFileUploaded] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleFileUpload = async (event) => {
    if (event.target.files && event.target.files.length > 0) {
      const file = event.target.files[0];
      setFileName(file.name);
      const formData = new FormData();
      formData.append('customerLog', file);

      setLoading(true);

      try {
        const response = await fetch('/upload', {
          method: 'POST',
          body: formData,
        });

        if (!response.ok) throw new Error('Network response was not ok.');

        const data = await response.json();
        setResults(data);
        setIsFileUploaded(true);
        setSelectedContentKey(null);
      } catch (error) {
        console.error('Error during fetch:', error);
      } finally {
        setLoading(false);
      }
    }
  };

const handleDownload = async () => {
  try {
      const response = await fetch('/download_param_diff');
      if (!response.ok) {
          const errorData = await response.json();
          throw new Error(errorData.error || 'Failed to download file');
      }
      
      // Get filename from Content-Disposition header
      const contentDisposition = response.headers.get('Content-Disposition');
      let filename = 'param_diff.txt'; // fallback filename
      if (contentDisposition) {
          const filenameMatch = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
          if (filenameMatch && filenameMatch[1]) {
              filename = filenameMatch[1].replace(/['"]/g, '');
          }
      }
      
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename; // Use the filename from the server
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
  } catch (error) {
      console.error('Error downloading file:', error);
      alert('Failed to download the parameter difference file: ' + error.message);
  }
};

  const handleButtonClick = (contentKey) => {
    setSelectedContentKey(contentKey);
  };

  const getStatusColor = (status) => {
    return status ? '#006400' : '#8b0000';
  };

  const toggleSidebar = () => {
    setIsSidebarOpen(!isSidebarOpen);
  };

  // Check if Param Diff exists and has a download report
  const hasParamDiff = results.some(item => 
    item.key === 'Param Diff' && 
    item.value?.value?.['Download Report']
  );

  return (
    <div className="App">
      <div className="top-section">
        <button onClick={() => document.getElementById('fileInput').click()}>
          Upload and Process ULog File
        </button>
        <input 
          type="file" 
          id="fileInput" 
          onChange={handleFileUpload} 
          style={{ display: 'none' }} 
        />
        {fileName && <span className="filename-display">Uploaded File: {fileName}</span>}
        {isFileUploaded && hasParamDiff && (
          <button 
            onClick={handleDownload}
            className="download-button"
          >
            Download Parameter Difference
          </button>
        )}
      </div>
      <div className="main-content">
        {loading ? (
          <Loader />
        ) : (
          isFileUploaded && (
            <div className={`sidebar ${isSidebarOpen ? 'open' : 'closed'}`}>
              <button className="toggle-button" onClick={toggleSidebar}>
                <span className="hamburger-icon"></span>
                <span className="hamburger-icon"></span>
                <span className="hamburger-icon"></span>
              </button>
              {isSidebarOpen && results.map((item) => (
                <button
                  key={item.key}
                  onClick={() => handleButtonClick(item.key)}
                  style={{ backgroundColor: getStatusColor(item.value.status) }}
                  className={selectedContentKey === item.key ? 'active' : ''}
                >
                  {item.key.replace(/_/g, ' ')}
                </button>
              ))}
            </div>
          )
        )}
        <div className="content">
          {selectedContentKey && (
            <KeyValueTable 
              data={results.find(item => item.key === selectedContentKey).value} 
            />
          )}
        </div>
      </div>
    </div>
  );
}

export default App;