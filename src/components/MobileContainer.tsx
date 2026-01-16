import React from 'react'
import '../styles/MobileContainer.css'
import BottomNav from './BottomNav'

interface MobileContainerProps {
  children: React.ReactNode
}

const MobileContainer: React.FC<MobileContainerProps> = ({ children }) => {
  return (
    <div className="mobile-device">
      <div className="mobile-screen">
        <div className="status-bar">
          <span className="time">{new Date().toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })}</span>
          <div className="status-icons">
            <span className="signal">📶</span>
            <span className="wifi">📡</span>
            <span className="battery">🔋</span>
          </div>
        </div>
        <div className="screen-content">
          {children}
        </div>
        <BottomNav />
      </div>
    </div>
  )
}

export default MobileContainer
