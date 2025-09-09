import React from 'react';
import './Loader.css';

const Loader = ({ message, subMessage }) => {
  return (
    <div className="loader-container">
      <div className="loader"></div>
      {message && (
        <div className="loader-message">
          <p className="loader-text">{message}</p>
          {subMessage && <p className="loader-subtext">{subMessage}</p>}
        </div>
      )}
    </div>
  );
};

export default Loader;