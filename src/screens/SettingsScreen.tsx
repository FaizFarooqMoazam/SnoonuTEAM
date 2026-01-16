import Card from '../components/Card'
import '../styles/Screens.css'

const SettingsScreen = () => {
  return (
    <div className="screen">
      <div className="screen-header">
        <h1 className="screen-title">Settings ⚙️</h1>
        <p className="screen-subtitle">Customize your experience</p>
      </div>

      <div className="screen-body">
        <div className="settings-section">
          <h3 className="section-title">Account</h3>
          <Card>
            <div className="settings-item">
              <span className="settings-icon">🔐</span>
              <span className="settings-label">Privacy</span>
              <span className="settings-arrow">›</span>
            </div>
          </Card>
          <Card>
            <div className="settings-item">
              <span className="settings-icon">🔔</span>
              <span className="settings-label">Notifications</span>
              <span className="settings-arrow">›</span>
            </div>
          </Card>
        </div>

        <div className="settings-section">
          <h3 className="section-title">Preferences</h3>
          <Card>
            <div className="settings-item">
              <span className="settings-icon">🌙</span>
              <span className="settings-label">Dark Mode</span>
              <label className="toggle">
                <input type="checkbox" />
                <span className="toggle-slider"></span>
              </label>
            </div>
          </Card>
          <Card>
            <div className="settings-item">
              <span className="settings-icon">🌐</span>
              <span className="settings-label">Language</span>
              <span className="settings-arrow">›</span>
            </div>
          </Card>
        </div>

        <div className="settings-section">
          <h3 className="section-title">About</h3>
          <Card>
            <div className="settings-item">
              <span className="settings-icon">ℹ️</span>
              <span className="settings-label">App Version</span>
              <span className="settings-value">1.0.0</span>
            </div>
          </Card>
        </div>
      </div>
    </div>
  )
}

export default SettingsScreen
