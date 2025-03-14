import React, { useState, useEffect } from 'react';
import ResizablePanel from './ResizablePanel';
import './ResizableGridLayout.css';

const ResizableGridLayout = ({ children }) => {
  // Default sizes
  const [leftSize, setLeftSize] = useState(280);
  const [rightSize, setRightSize] = useState(280);
  const [bottomSize, setBottomSize] = useState(396);
  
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
          minSize={200}
          maxSize={500}
          onResize={setLeftSize}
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
          minSize={200}
          maxSize={500}
          onResize={setRightSize}
        >
          {rightSection}
        </ResizablePanel>
      </div>
      
      {/* Bottom section - resizable */}
      <ResizablePanel 
        direction="top" 
        initialSize={bottomSize}
        minSize={200}
        maxSize={600}
        onResize={setBottomSize}
      >
        {bottomSection}
      </ResizablePanel>
    </div>
  );
};

export default ResizableGridLayout; 