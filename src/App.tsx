import { useState } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import MobileContainer from './components/MobileContainer'
import SplashScreen from './components/SplashScreen'
import DriverHomeScreen from './screens/DriverHomeScreen'
import OrdersScreen, { Order } from './screens/OrdersScreen'
import ProfileScreen from './screens/ProfileScreen'
import QRGenerator from './components/QRGenerator'

// Extend window interface for global callback
declare global {
  interface Window {
    onAcceptOrder?: (order: Order) => void
  }
}

function App() {
  const [showSplash, setShowSplash] = useState(true)
  const [orders, setOrders] = useState<Order[]>([
    {
      id: 1,
      customer: 'Ahmed Al-Khalifa',
      address: 'West Bay, Doha, Qatar',
      status: 'pick-up',
      time: '2:30 PM'
    },
    {
      id: 2,
      customer: 'Fatima Hassan',
      address: 'The Pearl, Doha, Qatar',
      status: 'drop-off',
      time: '3:15 PM'
    },
    {
      id: 3,
      customer: 'Mohammed Ali',
      address: 'Al Sadd, Doha, Qatar',
      status: 'pick-up',
      time: '4:00 PM'
    }
  ])

  // Set up global callback for accepting orders
  window.onAcceptOrder = (newOrder: Order) => {
    setOrders(prev => [...prev, newOrder])
  }

  return (
    <BrowserRouter>
      <MobileContainer>
        {showSplash ? (
          <SplashScreen onFinish={() => setShowSplash(false)} />
        ) : (
          <Routes>
            <Route path="/" element={<DriverHomeScreen />} />
            <Route path="/orders" element={<OrdersScreen orders={orders} />} />
            <Route path="/profile" element={<ProfileScreen />} />
            <Route path="/qr-codes" element={<QRGenerator orders={orders} />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        )}
      </MobileContainer>
    </BrowserRouter>
  )
}

export default App
