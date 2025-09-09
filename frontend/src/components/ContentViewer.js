import React from 'react';

const ContentViewer = ({ content }) => {
  if (!content) return null;
  
  return (
    <div className="content-viewer">
      <pre>{JSON.stringify(content, null, 2)}</pre>
    </div>
  );
};

export default ContentViewer; 