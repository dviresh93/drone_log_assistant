import React, { useState } from 'react';
import ResizablePanel from './ResizablePanel';
import './ResizableGridLayout.css';

const ResizableGridLayout = ({ children, isAIAssistSelected, isFileUploaded }) => {
  // Default sizes
  const [leftSize, setLeftSize] = useState(330);
  const [rightSize, setRightSize] = useState(340);
  const [bottomSize, setBottomSize] = useState(40);
  
  // Mode state for bottom panel
  const [bottomMode, setBottomMode] = useState('minimized'); // normal, minimized, fullscreen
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
        
        {/* Right sidebar - always maintain reasonable size but control visibility with CSS */}
        <ResizablePanel 
          direction="left" 
          initialSize={rightSize}  // Keep consistent size
          minSize={40}            // Never collapse completely
          maxSize={500}
          onResize={setRightSize}
          showControls={false}
        >
          {rightSection}
        </ResizablePanel>
      </div>
      
      {/* Always render bottom panel but control visibility with CSS */}
      {bottomSection && (
        <ResizablePanel 
          direction="top" 
          initialSize={bottomSize}
          minSize={40}
          maxSize={window.innerHeight - 60}
          onResize={setBottomSize}
          mode={bottomMode}
          onModeChange={handleBottomModeChange}
          allowFullscreen
          showControls={!isAIAssistSelected} // Hide controls when AI Assist is active
          className={isAIAssistSelected ? 'ai-assist-active' : ''}
        >
          {bottomSection}
        </ResizablePanel>
      )}
    </div>
  );
};

export default ResizableGridLayout; 