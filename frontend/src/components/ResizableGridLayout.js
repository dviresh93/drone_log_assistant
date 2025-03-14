import React, { useState, useEffect } from 'react';
import ResizablePanel from './ResizablePanel';
import './ResizableGridLayout.css';

const ResizableGridLayout = ({ children }) => {
  // Default sizes
  const [leftSize, setLeftSize] = useState(280);
  const [rightSize, setRightSize] = useState(280);
  const [bottomSize, setBottomSize] = useState(396);
  
  // Add state for panel modes
  const [leftMode, setLeftMode] = useState('normal'); // normal, minimized
  const [rightMode, setRightMode] = useState('normal'); // normal, minimized
  const [bottomMode, setBottomMode] = useState('normal'); // normal, minimized, fullscreen
  
  // Store previous sizes when minimizing
  const [prevLeftSize, setPrevLeftSize] = useState(leftSize);
  const [prevRightSize, setPrevRightSize] = useState(rightSize);
  const [prevBottomSize, setPrevBottomSize] = useState(bottomSize);

  // Get children by slot name
  const getChildBySlot = (slot) => {
    return React.Children.toArray(children).find(
      child => child.props.slot === slot
    );
  };

  // Extract children for each section
  const topSection = getChildBySlot('top');
  const leftSection = getChildBySlot('left');
  const centerSection = getChildBySlot('center');
  const rightSection = getChildBySlot('right');
  const bottomSection = getChildBySlot('bottom');

  // Handle mode changes
  const handleLeftModeChange = () => {
    if (leftMode === 'normal') {
      setPrevLeftSize(leftSize);
      setLeftSize(40);
      setLeftMode('minimized');
    } else {
      setLeftSize(prevLeftSize);
      setLeftMode('normal');
    }
  };

  const handleRightModeChange = () => {
    if (rightMode === 'normal') {
      setPrevRightSize(rightSize);
      setRightSize(40);
      setRightMode('minimized');
    } else {
      setRightSize(prevRightSize);
      setRightMode('normal');
    }
  };

  const handleBottomModeChange = (mode) => {
    if (mode === bottomMode) return;
    
    if (mode === 'minimized') {
      setPrevBottomSize(bottomSize);
      setBottomSize(40);
    } else if (mode === 'fullscreen') {
      setPrevBottomSize(bottomSize);
      setBottomSize(window.innerHeight - 60);
    } else {
      setBottomSize(prevBottomSize);
    }
    setBottomMode(mode);
  };

  return (
    <div className="resizable-grid-layout">
      {/* Top section - fixed height */}
      <div className="resizable-grid-top">
        {topSection}
      </div>
      
      <div className="resizable-grid-middle">
        {/* Left sidebar - resizable */}
        <ResizablePanel 
          direction="right" 
          initialSize={leftSize}
          minSize={40}
          maxSize={500}
          onResize={setLeftSize}
          mode={leftMode}
          onModeChange={handleLeftModeChange}
        >
          {leftSection}
        </ResizablePanel>
        
        {/* Center content */}
        <div className="resizable-grid-center">
          {centerSection}
        </div>
        
        {/* Right sidebar - resizable */}
        <ResizablePanel 
          direction="left" 
          initialSize={rightSize}
          minSize={40}
          maxSize={500}
          onResize={setRightSize}
          mode={rightMode}
          onModeChange={handleRightModeChange}
        >
          {rightSection}
        </ResizablePanel>
      </div>
      
      {/* Bottom section - resizable */}
      <ResizablePanel 
        direction="top" 
        initialSize={bottomSize}
        minSize={40}
        maxSize={window.innerHeight - 60}
        onResize={setBottomSize}
        mode={bottomMode}
        onModeChange={handleBottomModeChange}
        allowFullscreen
      >
        {bottomSection}
      </ResizablePanel>
    </div>
  );
};

export default ResizableGridLayout; 