import React, { useState } from 'react';
import './Collapsible.css';

const Collapsible = ({ title, children }) => {
  const [isOpen, setIsOpen] = useState(false);

  const toggleCollapsible = () => {
    setIsOpen(!isOpen);
  };

  return (
    <div className="Collapsible">
      <button className="Collapsible__toggle" onClick={toggleCollapsible}>
        {title}
      </button>
      <div className={`Collapsible__content${isOpen ? ' open' : ''}`}>
        {children}
      </div>
    </div>
  );
};

export default Collapsible;