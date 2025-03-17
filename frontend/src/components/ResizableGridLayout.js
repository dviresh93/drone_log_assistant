import React, { useState } from 'react';
import ResizablePanel from './ResizablePanel';
import './ResizableGridLayout.css';

const ResizableGridLayout = ({ children, isAIAssistSelected }) => {
  // Default sizes
  const [leftSize, setLeftSize] = useState(330);
  const [rightSize, setRightSize] = useState(340);
  const [bottomSize, setBottomSize] = useState(40);
  
  // Remove left and right mode states, keep only bottom
  const [bottomMode, setBottomMode] = useState('minimized'); // normal, minimized, fullscreen
    
  // Remove prev sizes for left and right, keep only bottom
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
        {/* Left sidebar */}
        <ResizablePanel 
          direction="right" 
          initialSize={leftSize}
          minSize={40}
          maxSize={500}
          onResize={setLeftSize}
          showControls={false}
        >
          {leftSection}
        </ResizablePanel>
        
        {/* Center content */}
        <div className="resizable-grid-center">
          {centerSection}
        </div>
        
        {/* Right sidebar */}
        <ResizablePanel 
          direction="left" 
          initialSize={rightSize}
          minSize={40}
          maxSize={500}
          onResize={setRightSize}
          showControls={false}
        >
          {rightSection}
        </ResizablePanel>
      </div>
      
      {/* Only render bottom panel if it exists */}
      {bottomSection && !isAIAssistSelected && (
        <ResizablePanel 
          direction="top" 
          initialSize={bottomSize}
          minSize={40}
          maxSize={window.innerHeight - 60}
          onResize={setBottomSize}
          mode={bottomMode}
          onModeChange={handleBottomModeChange}
          allowFullscreen
          showControls={true}
        >
          {bottomSection}
        </ResizablePanel>
      )}
    </div>
  );
};

export default ResizableGridLayout; 

// Add to your main app component (e.g., App.js)
window.setBottomMode = (mode) => {
  console.log('setBottomMode called with:', mode);
  console.trace('Called from:');
  // You can implement a real function here later
}; 