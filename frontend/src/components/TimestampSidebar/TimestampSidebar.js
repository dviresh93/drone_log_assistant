import React from 'react';
import './TimestampSidebar.css';

const TimestampSidebar = ({ timestamps, isOpen, onToggle }) => {
  return (
    <div className={`timestamp-sidebar ${!isOpen ? 'closed' : ''}`}>
      <button className="toggle-button" onClick={onToggle}>
        <span className="hamburger-icon"></span>
        <span className="hamburger-icon"></span>
        <span className="hamburger-icon"></span>
      </button>
      <div className="sidebar-content">
        <h3 className="sidebar-title">Motion Timestamps</h3>

        {/* Hover Section */}
        <div className="timestamp-category">
          <div className="category-header">
            <span className="category-label">Hover</span>
            <span className="interval-count">
              {Array.isArray(timestamps.hover) ? timestamps.hover.length : 0} intervals
            </span>
          </div>
          <div className="interval-list">
            {Array.isArray(timestamps.hover) && timestamps.hover.map((interval, index) => (
              <div key={index} className="timestamp-interval">
                <span className="interval-number">{index + 1}.</span>
                <span className="interval-time">
                  {`${interval[0].toFixed(2)}s → ${interval[1].toFixed(2)}s`}
                </span>
                <span className="interval-duration">
                  {`(${(interval[1] - interval[0]).toFixed(2)}s)`}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Movement Section */}
        <div className="timestamp-category">
          <div className="category-header">
            <span className="category-label">Movement</span>
            <span className="interval-count">
              {Array.isArray(timestamps.movement) ? timestamps.movement.length : 0} intervals
            </span>
          </div>
          <div className="interval-list">
            {Array.isArray(timestamps.movement) && timestamps.movement.map((interval, index) => (
              <div key={index} className="timestamp-interval">
                <span className="interval-number">{index + 1}.</span>
                <span className="interval-time">
                  {`${interval[0].toFixed(2)}s → ${interval[1].toFixed(2)}s`}
                </span>
                <span className="interval-duration">
                  {`(${(interval[1] - interval[0]).toFixed(2)}s)`}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Fastforward Section */}
        <div className="timestamp-category">
          <div className="category-header">
            <span className="category-label">Fastforward</span>
            <span className="interval-count">
              {Array.isArray(timestamps.fastforward) ? timestamps.fastforward.length : 0} intervals
            </span>
          </div>
          <div className="interval-list">
            {Array.isArray(timestamps.fastforward) && timestamps.fastforward.map((interval, index) => (
              <div key={index} className="timestamp-interval">
                <span className="interval-number">{index + 1}.</span>
                <span className="interval-time">
                  {`${interval[0].toFixed(2)}s → ${interval[1].toFixed(2)}s`}
                </span>
                <span className="interval-duration">
                  {`(${(interval[1] - interval[0]).toFixed(2)}s)`}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default TimestampSidebar;