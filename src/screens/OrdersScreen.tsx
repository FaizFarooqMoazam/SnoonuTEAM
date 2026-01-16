import { useState, useEffect, useRef } from 'react'
import { Html5Qrcode } from 'html5-qrcode'
import '../styles/OrdersScreen.css'

export interface Order {
  id: number
  customer: string
  address: string
  status: 'pick-up' | 'drop-off'
  time: string
}

interface OrdersScreenProps {
  orders: Order[]
  onAcceptOrder?: (order: Order) => void
}

const OrdersScreen: React.FC<OrdersScreenProps> = ({ orders }) => {
  const [showAcceptModal, setShowAcceptModal] = useState(false)
  const [pendingOrderNumber, setPendingOrderNumber] = useState<number | null>(null)
  const [showCameraModal, setShowCameraModal] = useState(false)
  const [selectedOrder, setSelectedOrder] = useState<Order | null>(null)
  const [currentOrderIndex, setCurrentOrderIndex] = useState(0)
  const [userLocation, setUserLocation] = useState<{ lat: number; lng: number } | null>(null)
  const [showCompletionModal, setShowCompletionModal] = useState(false)
  const [scanningQR, setScanningQR] = useState(false)
  const videoRef = useRef<HTMLVideoElement>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const qrScannerRef = useRef<Html5Qrcode | null>(null)
  const qrReaderRef = useRef<HTMLDivElement>(null)

  // Get the current active order
  const currentOrder = orders.length > 0 ? orders[currentOrderIndex] : null

  // Get user's location on mount
  useEffect(() => {
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          setUserLocation({
            lat: position.coords.latitude,
            lng: position.coords.longitude
          })
        },
        (error) => {
          console.error('Error getting location:', error)
          // Default to Doha center if location access denied
          setUserLocation({ lat: 25.2854, lng: 51.5310 })
        }
      )
    } else {
      // Default to Doha center if geolocation not supported
      setUserLocation({ lat: 25.2854, lng: 51.5310 })
    }
  }, [])

  useEffect(() => {
    const handleKeyPress = (e: KeyboardEvent) => {
      console.log('Key pressed:', e.key, 'currentOrder:', currentOrder)
      if (e.key.toLowerCase() === 'a' && !showAcceptModal && !showCameraModal) {
        const nextOrderId = orders.length > 0 ? Math.max(...orders.map(o => o.id)) + 1 : 1
        setPendingOrderNumber(nextOrderId)
        setShowAcceptModal(true)
      }
      if (e.key === 'Escape' && showCameraModal) {
        handleCloseCamera()
      }
      if (e.key.toLowerCase() === 'n') {
        console.log('N pressed, currentOrder exists:', !!currentOrder)
        if (currentOrder) {
          // Simulate successful QR scan and complete order
          console.log('Calling handleOrderComplete')
          handleOrderComplete()
        }
      }
    }

    window.addEventListener('keydown', handleKeyPress)
    return () => window.removeEventListener('keydown', handleKeyPress)
  }, [orders, showAcceptModal, showCameraModal, currentOrder, currentOrderIndex])

  useEffect(() => {
    if (showCameraModal && !scanningQR && videoRef.current) {
      startCamera()
    }
    return () => {
      if (!scanningQR) {
        stopCamera()
      }
    }
  }, [showCameraModal, scanningQR])

  const startCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ 
        video: { facingMode: 'environment' },
        audio: false 
      })
      if (videoRef.current) {
        videoRef.current.srcObject = stream
        streamRef.current = stream
      }
    } catch (error) {
      console.error('Error accessing camera:', error)
      alert('Unable to access camera. Please check permissions.')
      handleCloseCamera()
    }
  }

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop())
      streamRef.current = null
    }
  }

  const handleOrderClick = (order: Order) => {
    setSelectedOrder(order)
    setShowCameraModal(true)
    setScanningQR(false)
  }

  const startQRScanner = async (order: Order) => {
    if (qrReaderRef.current) {
      try {
        const html5QrCode = new Html5Qrcode('qr-reader')
        qrScannerRef.current = html5QrCode

        await html5QrCode.start(
          { facingMode: 'environment' },
          {
            fps: 10,
            qrbox: { width: 250, height: 250 }
          },
          (decodedText) => {
            // Check if scanned QR matches the order
            if (decodedText === `ORDER_${order.id}`) {
              handleOrderComplete()
            } else {
              alert('Wrong QR code! Please scan the correct order QR.')
            }
          },
          (errorMessage) => {
            // Ignore scan errors (they happen frequently)
          }
        )
      } catch (error) {
        console.error('Error starting QR scanner:', error)
      }
    }
  }

  const stopQRScanner = async () => {
    if (qrScannerRef.current) {
      try {
        await qrScannerRef.current.stop()
        qrScannerRef.current.clear()
        qrScannerRef.current = null
      } catch (error) {
        console.error('Error stopping QR scanner:', error)
      }
    }
  }

  const handleOrderComplete = async () => {
    console.log('handleOrderComplete called')
    await stopQRScanner()
    setScanningQR(false)
    setShowCameraModal(false)
    setShowCompletionModal(true)
    console.log('showCompletionModal set to true')

    // Show completion animation for 1 second
    setTimeout(() => {
      console.log('Hiding completion modal')
      setShowCompletionModal(false)
      
      // Move to next order
      if (currentOrderIndex < orders.length - 1) {
        setCurrentOrderIndex(currentOrderIndex + 1)
      } else {
        // All orders complete
        setCurrentOrderIndex(0)
      }
    }, 1000)
  }

  const handleCloseCamera = async () => {
    await stopQRScanner()
    stopCamera()
    setScanningQR(false)
    setShowCameraModal(false)
    setSelectedOrder(null)
  }

  const handleAccept = () => {
    if (pendingOrderNumber && window.onAcceptOrder) {
      const newOrder: Order = {
        id: pendingOrderNumber,
        customer: `Customer ${pendingOrderNumber}`,
        address: 'Al Sadd, Doha, Qatar',
        status: 'drop-off',
        time: new Date().toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })
      }
      window.onAcceptOrder(newOrder)
    }
    setShowAcceptModal(false)
    setPendingOrderNumber(null)
  }

  const handleDecline = () => {
    setShowAcceptModal(false)
    setPendingOrderNumber(null)
  }

  return (
    <>
      <div className="orders-screen">
        {currentOrder ? (
          <>
            <div className="map-container">
            {userLocation ? (
              <iframe
                src={`https://www.google.com/maps/embed/v1/directions?key=AIzaSyBFw0Qbyq9zTFTd-tUY6dZWTgaQzuU17R8&origin=${userLocation.lat},${userLocation.lng}&destination=25.3548,51.4831&mode=driving`}
                className="map-iframe"
                title="Delivery Map"
                loading="lazy"
                referrerPolicy="no-referrer-when-downgrade"
                allow="geolocation"
              />
            ) : (
              <div className="map-loading">
                <div className="loading-spinner">📍</div>
                <div className="loading-text">Getting your location...</div>
              </div>
            )}
            <div className="map-overlay">
              <div className="map-header">
                <div className="map-status">
                  <div className="map-status-icon">🚗</div>
                  <div className="map-status-text">
                    <span className="map-status-label">En Route</span>
                    <span className="map-status-time">15 mins away</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="order-info-card" onClick={() => handleOrderClick(currentOrder)}>
            <div className="order-info-header">
              <div className="order-info-number">Order #{currentOrder.id}</div>
              <div className={`order-info-status ${currentOrder.status}`}>
                {currentOrder.status === 'pick-up' ? '📍 Pick Up' : '🏠 Drop Off'}
              </div>
            </div>
            <div className="order-info-customer">
              <span className="customer-icon">👤</span>
              {currentOrder.customer}
            </div>
            <div className="order-info-address">
              <span className="address-icon">📍</span>
              {currentOrder.address}
            </div>
            <div className="order-info-footer">
              <div className="order-info-time">⏰ {currentOrder.time}</div>
              <div className="order-info-hint">📸 Tap to deliver</div>
            </div>
            {orders.length > 1 && (
              <div className="order-counter">
                Order {currentOrderIndex + 1} of {orders.length}
              </div>
            )}
          </div>
        </>
      ) : (
        <div className="empty-state-fullscreen">
          <div className="empty-icon">📦</div>
          <div className="empty-title">No Active Orders</div>
          <div className="empty-subtitle">Press "A" to accept new orders</div>
        </div>
      )}
      </div>

      {showAcceptModal && (
        <div className="modal-overlay" onClick={handleDecline}>
          <div className="accept-modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div className="modal-icon">🔔</div>
              <h2 className="modal-title">New Order Available</h2>
            </div>
            <div className="modal-body">
              <div className="modal-order-number">Order #{pendingOrderNumber}</div>
              <div className="modal-detail">
                <span className="modal-label">Customer:</span>
                <span className="modal-value">Customer {pendingOrderNumber}</span>
              </div>
              <div className="modal-detail">
                <span className="modal-label">Location:</span>
                <span className="modal-value">Al Sadd, Doha</span>
              </div>
              <div className="modal-question">Do you want to accept this order?</div>
            </div>
            <div className="modal-actions">
              <button className="modal-btn decline" onClick={handleDecline}>
                Decline
              </button>
              <button className="modal-btn accept" onClick={handleAccept}>
                Accept Order
              </button>
            </div>
          </div>
        </div>
      )}

      {showCameraModal && selectedOrder && (
        <div className="modal-overlay camera-overlay" onClick={handleCloseCamera}>
          <div className="camera-modal" onClick={(e) => e.stopPropagation()}>
            <div className="camera-header">
              <div className="camera-order-info">
                <div className="camera-order-number">Order #{selectedOrder.id}</div>
                <div className="camera-order-customer">{selectedOrder.customer}</div>
              </div>
              <button className="camera-close-btn" onClick={handleCloseCamera}>✕</button>
            </div>
            <div className="camera-view">
              {scanningQR ? (
                <div id="qr-reader" ref={qrReaderRef} className="qr-scanner"></div>
              ) : (
                <>
                  <video ref={videoRef} autoPlay playsInline className="camera-video" />
                  <div className="camera-overlay-frame"></div>
                </>
              )}
            </div>
            <div className="camera-controls">
              <div className="camera-hint">
                {scanningQR ? 'Scan QR Code to complete delivery' : 'Press ESC to close'}
              </div>
              {!scanningQR && (
                <button className="camera-capture-btn">
                  <span className="capture-icon">📸</span>
                  Capture Proof of Delivery
                </button>
              )}
            </div>
          </div>
        </div>
      )}

      {showCompletionModal && (
        <div style={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          backgroundColor: 'rgba(18, 177, 0, 0.95)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 99999,
          animation: 'fadeIn 0.8s ease-out'
        }}>
          <div style={{
            fontSize: '200px',
            color: '#00FF00',
            animation: 'scaleUp 0.8s ease-out'
          }}>
            ✓
          </div>
        </div>
      )}
    </>
  )
}

export default OrdersScreen
