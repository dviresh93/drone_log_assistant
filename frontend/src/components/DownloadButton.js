import React from 'react';
import './DownloadButton.css';

const DownloadButton = ({ summaryText, fileName }) => {
  const handleDownload = () => {
    // Extract the base filename (without extension if present)
    const baseFileName = fileName.replace(/\.[^/.]+$/, '');
    
    // Format the content with a header
    const content = `AI-GENERATED REPORT\n\n${summaryText}`;
    
    // Create a blob with the content
    const blob = new Blob([content], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    
    // Create a download link and trigger it
    const a = document.createElement('a');
    a.href = url;
    // Use the same naming convention as other log downloads
    a.download = `${baseFileName}-ai-generated.txt`;
    document.body.appendChild(a);
    a.click();
    
    // Clean up
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <button className="download-ai-report-button" onClick={handleDownload}>
      Download AI Report
    </button>
  );
};

export default DownloadButton; 