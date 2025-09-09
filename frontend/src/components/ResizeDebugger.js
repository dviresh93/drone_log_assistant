import React, { useEffect, useState } from 'react';

const ResizeDebugger = () => {
  const [debugInfo, setDebugInfo] = useState({
    mousePosition: { x: 0, y: 0 },
    isDragging: false,
    lastEvent: 'None',
    elementUnderCursor: 'None'
  });

  useEffect(() => {
    const handleMouseMove = (e) => {
      const elementUnderCursor = document.elementFromPoint(e.clientX, e.clientY);
      const elementInfo = elementUnderCursor ? 
        `${elementUnderCursor.tagName} - Classes: ${elementUnderCursor.className}` : 
        'None';
      
      setDebugInfo(prev => ({
        ...prev,
        mousePosition: { x: e.clientX, y: e.clientY },
        lastEvent: 'mousemove',
        elementUnderCursor: elementInfo
      }));
    };

    const handleMouseDown = (e) => {
      setDebugInfo(prev => ({
        ...prev,
        isDragging: true,
        lastEvent: 'mousedown'
      }));
    };

    const handleMouseUp = (e) => {
      setDebugInfo(prev => ({
        ...prev,
        isDragging: false,
        lastEvent: 'mouseup'
      }));
    };

    document.addEventListener('mousemove', handleMouseMove);
    document.addEventListener('mousedown', handleMouseDown);
    document.addEventListener('mouseup', handleMouseUp);

    return () => {
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mousedown', handleMouseDown);
      document.removeEventListener('mouseup', handleMouseUp);
    };
  }, []);

  return (
    <div style={{
      position: 'fixed',
      bottom: 10,
      left: 10,
      backgroundColor: 'rgba(0,0,0,0.8)',
      color: '#00ff00',
      padding: 10,
      borderRadius: 5,
      zIndex: 10000,
      fontFamily: 'monospace',
      fontSize: 12,
      maxWidth: 400
    }}>
      <div>Mouse: X: {debugInfo.mousePosition.x}, Y: {debugInfo.mousePosition.y}</div>
      <div>Dragging: {debugInfo.isDragging ? 'Yes' : 'No'}</div>
      <div>Last Event: {debugInfo.lastEvent}</div>
      <div>Element: {debugInfo.elementUnderCursor}</div>
    </div>
  );
};

export default ResizeDebugger; 