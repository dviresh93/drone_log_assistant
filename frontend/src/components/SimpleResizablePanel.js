import React, { useRef, useEffect, useState } from 'react';
import './SimpleResizable.css';

const SimpleResizablePanel = ({ 
  children, 
  direction = 'right', 
  initialSize = 280, 
  minSize = 100, 
  maxSize = 500,
  className = '',
  onResize = () => {}
}) => {
  const [size, setSize] = useState(initialSize);
  const containerRef = useRef(null);
  const isDraggingRef = useRef(false);
  const startPosRef = useRef(0);
  const startSizeRef = useRef(0);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    // Set initial size
    if (direction === 'left' || direction === 'right') {
      container.style.width = `${initialSize}px`;
    } else {
      container.style.height = `${initialSize}px`;
    }

    // Create handle element
    const handle = document.createElement('div');
    handle.className = `simple-resize-handle simple-resize-handle-${direction}`;
    container.appendChild(handle);

    const onMouseDown = (e) => {
      e.preventDefault();
      e.stopPropagation();
      
      // Disable all scrolling
      document.body.style.overflow = 'hidden';
      document.documentElement.style.overflow = 'hidden';
      
      // Disable text selection
      document.body.style.userSelect = 'none';
      
      // Get current size and position
      const rect = container.getBoundingClientRect();
      startSizeRef.current = direction === 'left' || direction === 'right' ? rect.width : rect.height;
      startPosRef.current = direction === 'left' || direction === 'right' ? e.clientX : e.clientY;
      
      // Set dragging state
      isDraggingRef.current = true;
      handle.classList.add('active');
      
      // Create overlay to capture all mouse events
      const overlay = document.createElement('div');
      overlay.className = 'simple-resize-overlay';
      overlay.style.cursor = direction === 'left' || direction === 'right' ? 'ew-resize' : 'ns-resize';
      document.body.appendChild(overlay);
      
      const onMouseMove = (e) => {
        if (!isDraggingRef.current) return;
        
        let delta, newSize;
        
        if (direction === 'right') {
          delta = e.clientX - startPosRef.current;
          newSize = startSizeRef.current + delta;
        } else if (direction === 'left') {
          delta = startPosRef.current - e.clientX;
          newSize = startSizeRef.current + delta;
        } else if (direction === 'bottom') {
          delta = e.clientY - startPosRef.current;
          newSize = startSizeRef.current + delta;
        } else if (direction === 'top') {
          delta = startPosRef.current - e.clientY;
          newSize = startSizeRef.current + delta;
        }
        
        // Constrain size
        newSize = Math.max(minSize, Math.min(maxSize, newSize));
        
        // Apply size
        if (direction === 'left' || direction === 'right') {
          container.style.width = `${newSize}px`;
        } else {
          container.style.height = `${newSize}px`;
        }
        
        setSize(newSize);
        onResize(newSize);
      };
      
      const onMouseUp = () => {
        // Clean up
        isDraggingRef.current = false;
        handle.classList.remove('active');
        document.body.style.overflow = '';
        document.documentElement.style.overflow = '';
        document.body.style.userSelect = '';
        
        // Remove overlay
        if (document.body.contains(overlay)) {
          document.body.removeChild(overlay);
        }
        
        // Remove event listeners
        document.removeEventListener('mousemove', onMouseMove);
        document.removeEventListener('mouseup', onMouseUp);
      };
      
      // Add event listeners
      document.addEventListener('mousemove', onMouseMove);
      document.addEventListener('mouseup', onMouseUp);
    };
    
    // Add event listener to handle
    handle.addEventListener('mousedown', onMouseDown);
    
    // Cleanup
    return () => {
      handle.removeEventListener('mousedown', onMouseDown);
    };
  }, [direction, initialSize, minSize, maxSize, onResize]);

  return (
    <div 
      ref={containerRef}
      className={`simple-resizable ${className}`}
      data-direction={direction}
    >
      {children}
    </div>
  );
};

export default SimpleResizablePanel; 