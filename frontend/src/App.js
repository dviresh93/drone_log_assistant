import React, { useState } from 'react';
import './App.css';
import KeyValueTable from './components/KeyValueTable';
import Loader from './components/Loader'; // Import the Loader component

function App() {
  const [results, setResults] = useState([]);
  const [selectedContentKey, setSelectedContentKey] = useState(null);
  const [fileName, setFileName] = useState('');
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const [isFileUploaded, setIsFileUploaded] = useState(false);
  const [loading, setLoading] = useState(false); // Loading state

  const handleFileUpload = async (event) => {
    if (event.target.files && event.target.files.length > 0) {
      const file = event.target.files[0];
      setFileName(file.name);
      const formData = new FormData();
      formData.append('customerLog', file);

      setLoading(true); // Start loading

      try {
        const response = await fetch('http://localhost:5000/upload', {
          method: 'POST',
          body: formData,
        });

        if (!response.ok) throw new Error('Network response was not ok.');

        const data = await response.json();
        setResults(data);
        setIsFileUploaded(true); // Set file uploaded state to true
        setSelectedContentKey(null); // Reset selected content key to ensure re-render
      } catch (error) {
        console.error('Error during fetch:', error);
      } finally {
        setLoading(false); // Stop loading
      }
    }
  };

  const handleButtonClick = (contentKey) => {
    setSelectedContentKey(contentKey);
  };

  const getStatusColor = (status) => {
    return status ? '#006400' : '#8b0000'; // Darker green and red
  };

  const toggleSidebar = () => {
    setIsSidebarOpen(!isSidebarOpen);
  };

  return (
    <div className="App">
      <div className="top-section">
        <button onClick={() => document.getElementById('fileInput').click()}>Upload and Process ULog File</button>
        <input type="file" id="fileInput" onChange={handleFileUpload} style={{ display: 'none' }} />
        {fileName && <span className="filename-display">Uploaded File: {fileName}</span>}
      </div>
      <div className="main-content">
        {loading ? ( // Show loading spinner if loading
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
          {selectedContentKey && <KeyValueTable data={results.find(item => item.key === selectedContentKey).value} />}
        </div>
      </div>
    </div>
  );
}

export default App;