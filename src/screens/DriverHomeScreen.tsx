import '../styles/DriverHome.css'

const DriverHomeScreen = () => {
  return (
    <div className="driver-home">
      <div className="home-header">
        <div className="driver-status">
          <div className="status-indicator online"></div>
          <div className="status-text">
            <span className="status-label">You're Online</span>
            <span className="status-sublabel">Ready to accept orders</span>
          </div>
        </div>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon">📦</div>
          <div className="stat-info">
            <div className="stat-value">12</div>
            <div className="stat-label">Today's Orders</div>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon">💰</div>
          <div className="stat-info">
            <div className="stat-value">450 QR</div>
            <div className="stat-label">Earnings</div>
          </div>
        </div>
      </div>

      <div className="quick-actions">
        <h3 className="section-title">Quick Actions</h3>
        
        <div className="action-card">
          <div className="action-icon">📍</div>
          <div className="action-content">
            <div className="action-title">Current Location</div>
            <div className="action-subtitle">Al Sadd, Doha</div>
          </div>
          <div className="action-arrow">›</div>
        </div>

        <div className="action-card">
          <div className="action-icon">⏰</div>
          <div className="action-content">
            <div className="action-title">Working Hours</div>
            <div className="action-subtitle">8h 32m today</div>
          </div>
          <div className="action-arrow">›</div>
        </div>

        <div className="action-card">
          <div className="action-icon">⭐</div>
          <div className="action-content">
            <div className="action-title">Rating</div>
            <div className="action-subtitle">4.8 / 5.0</div>
          </div>
          <div className="action-arrow">›</div>
        </div>
      </div>

      <div className="info-banner">
        <div className="banner-icon">💡</div>
        <div className="banner-text">
          Press <strong>"A"</strong> key to accept new orders
        </div>
      </div>
    </div>
  )
}

export default DriverHomeScreen
