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
    // Access the 'value' key within the results[contentKey] object
    const contentValue = results[contentKey]['value'];
    // Update the state with the content of the 'value' key
    setSelectedContent(contentValue);
  };

  const determineTabColor = (key) => {
    // Access the 'status' key within the results[key] object
    const status = results[key]['status'];
    // Determine the color based on the value of the 'status' key
    if (status === true) {
      return "green";
    } else if (status === false) {
      return "red";
    } else {
      return "grey"; // Default color if status is undefined or not a boolean
    }
  };


  // Dynamically generate buttons based on results keys
  const tabs = Object.keys(results).filter(key => results[key] !== null).map((key) => (
    <button key={key} onClick={() => handleButtonClick(key)} style={{ backgroundColor: determineTabColor(key) }}>
      {key.replace('_', ' ')}
    </button>
  ));

  // Display the selected content
  const displayContent = selectedContent ? Object.entries(selectedContent).map(([key, value]) => `${key}: ${value}`).join('\n') : '';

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
