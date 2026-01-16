import Card from '../components/Card'
import Button from '../components/Button'
import '../styles/Screens.css'

const ProfileScreen = () => {
  return (
    <div className="screen">
      <div className="profile-header">
        <div className="avatar">👤</div>
        <h2 className="profile-name">Ahmed Al-Mansouri</h2>
        <p className="profile-email">Driver ID: #DR-4582</p>
      </div>

      <div className="screen-body">
        <Card>
          <div className="list-item">
            <span className="list-icon">📧</span>
            <div className="list-content">
              <div className="list-title">Email</div>
              <div className="list-subtitle">ahmed.driver@snoonu.com</div>
            </div>
          </div>
        </Card>

        <Card>
          <div className="list-item">
            <span className="list-icon">📱</span>
            <div className="list-content">
              <div className="list-title">Phone</div>
              <div className="list-subtitle">+974 5555 1234</div>
            </div>
          </div>
        </Card>

        <Card>
          <div className="list-item">
            <span className="list-icon">🚗</span>
            <div className="list-content">
              <div className="list-title">Vehicle</div>
              <div className="list-subtitle">Toyota Camry - ABC 1234</div>
            </div>
          </div>
        </Card>

        <Card>
          <div className="list-item">
            <span className="list-icon">⭐</span>
            <div className="list-content">
              <div className="list-title">Rating</div>
              <div className="list-subtitle">4.8 / 5.0 (245 reviews)</div>
            </div>
          </div>
        </Card>

        <div className="button-group">
          <Button variant="primary" fullWidth>Edit Profile</Button>
          <Button variant="secondary" fullWidth>Sign Out</Button>
        </div>
      </div>
    </div>
  )
}

export default ProfileScreen
