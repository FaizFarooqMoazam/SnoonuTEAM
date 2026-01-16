import Button from '../components/Button'
import Card from '../components/Card'
import '../styles/Screens.css'

const HomeScreen = () => {
  return (
    <div className="screen">
      <div className="screen-header">
        <h1 className="screen-title">Welcome Back! 👋</h1>
        <p className="screen-subtitle">Ready to get started?</p>
      </div>

      <div className="screen-body">
        <Card>
          <div className="card-content">
            <div className="card-icon">📊</div>
            <h3 className="card-title">Dashboard</h3>
            <p className="card-text">View your stats and analytics</p>
          </div>
        </Card>

        <Card>
          <div className="card-content">
            <div className="card-icon">🎯</div>
            <h3 className="card-title">Goals</h3>
            <p className="card-text">Track your progress and achievements</p>
          </div>
        </Card>

        <Card>
          <div className="card-content">
            <div className="card-icon">💡</div>
            <h3 className="card-title">Tips & Tricks</h3>
            <p className="card-text">Learn something new today</p>
          </div>
        </Card>

        <div className="button-group">
          <Button variant="primary" fullWidth>Get Started</Button>
          <Button variant="outline" fullWidth>Learn More</Button>
        </div>
      </div>
    </div>
  )
}

export default HomeScreen
