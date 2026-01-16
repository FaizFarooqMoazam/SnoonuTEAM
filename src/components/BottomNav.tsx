import { useNavigate, useLocation } from 'react-router-dom'
import '../styles/BottomNav.css'

const BottomNav = () => {
  const navigate = useNavigate()
  const location = useLocation()

  const isActive = (path: string) => location.pathname === path

  return (
    <nav className="bottom-nav">
      <button
        className={`nav-item ${isActive('/') ? 'active' : ''}`}
        onClick={() => navigate('/')}
      >
        <span className="nav-icon">🏠</span>
        <span className="nav-label">Home</span>
      </button>
      <button
        className={`nav-item ${isActive('/orders') ? 'active' : ''}`}
        onClick={() => navigate('/orders')}
      >
        <span className="nav-icon">📦</span>
        <span className="nav-label">Orders</span>
      </button>
      <button
        className={`nav-item ${isActive('/profile') ? 'active' : ''}`}
        onClick={() => navigate('/profile')}
      >
        <span className="nav-icon">👤</span>
        <span className="nav-label">Profile</span>
      </button>
    </nav>
  )
}

export default BottomNav
