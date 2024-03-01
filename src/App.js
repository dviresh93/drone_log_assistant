// App.js
import React, { useState } from 'react';
import './App.css';

function App() {
  const [selectedContent, setSelectedContent] = useState('');
  const [results, setResults] = useState({
    battery_status_dict: null,
    gps_status_dict: null,
    accel_status_dict: null,
  });
  const [customerLog, setCustomerLog] = useState(null);
  const [fileName, setFileName] = useState(''); // New state variable to store the filename

  const handleFileUpload = async (event) => {
    if (event.target.files && event.target.files.length > 0) { // Check if any file is selected
      const file = event.target.files[0];
      setFileName(file.name); // Update the state with the file name
      const formData = new FormData();
      formData.append('customerLog', file);

      try {
        const response = await fetch('http://localhost:5000/upload', {
          method: 'POST',
          body: formData,
        });

        if (!response.ok) throw new Error('Network response was not ok.');

        const data = await response.json();
        setResults(data);
      } catch (error) {
        console.error('Error during fetch:', error);
      }
    } else {
      // Handle the case where no file is selected
    }
  };

  const handleButtonClick = (contentKey) => {
    setSelectedContent(contentKey);
  };

  const determineTabColor = (key) => {
    const statusValues = Object.values(results[key]);
    const allGood = statusValues.every(value => value === true);
    const allBad = statusValues.every(value => value === false);
    if (allGood) return "green";
    if (allBad) return "red";
    if (statusValues.includes(false)) return "orange";
    return "grey"; // Default color if none of the above conditions are met
  };

  // Dynamically generate buttons based on results keys
  const tabs = Object.keys(results).filter(key => results[key] !== null).map((key) => (
    <button key={key} onClick={() => handleButtonClick(key)} style={{ backgroundColor: determineTabColor(key) }}>
      {key.replace('_', ' ')}
    </button>
  ));

  // Display the selected content
  const displayContent = selectedContent ? JSON.stringify(results[selectedContent], null, 2) : '';

  return (
    <div className="App">
      <div className="top-section">
        <button onClick={() => document.getElementById('fileInput').click()}>Upload and Process ULog File</button>
        <input type="file" id="fileInput" onChange={handleFileUpload} style={{display: 'none'}} />
        {fileName && ( // This line checks if fileName is not empty
          <span className="filename-display">Uploaded File: {fileName}</span>
        )}
      </div>
      <div className="sidebar">
        {tabs}
      </div>
      {selectedContent && ( // This line checks if selectedContent is not empty
        <div className="content">
          <pre>{displayContent}</pre>
        </div>
      )}
    </div>
  );
}

export default App;
