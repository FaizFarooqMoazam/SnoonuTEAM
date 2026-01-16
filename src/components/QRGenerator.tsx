import { useEffect, useState } from 'react'
import QRCode from 'qrcode'
import '../styles/QRGenerator.css'

interface QRGeneratorProps {
  orders: Array<{ id: number; customer: string }>
}

const QRGenerator: React.FC<QRGeneratorProps> = ({ orders }) => {
  const [qrCodes, setQrCodes] = useState<{ [key: number]: string }>({})

  useEffect(() => {
    const generateQRCodes = async () => {
      const codes: { [key: number]: string } = {}
      for (const order of orders) {
        try {
          const qrDataURL = await QRCode.toDataURL(`ORDER_${order.id}`, {
            width: 300,
            margin: 2,
            color: {
              dark: '#000000',
              light: '#FFFFFF'
            }
          })
          codes[order.id] = qrDataURL
        } catch (error) {
          console.error(`Error generating QR for order ${order.id}:`, error)
        }
      }
      setQrCodes(codes)
    }

    if (orders.length > 0) {
      generateQRCodes()
    }
  }, [orders])

  const downloadQRCode = (orderId: number, qrDataURL: string) => {
    const link = document.createElement('a')
    link.href = qrDataURL
    link.download = `order_${orderId}_qr.png`
    link.click()
  }

  return (
    <div className="qr-generator-container">
      <h2 className="qr-title">Order QR Codes</h2>
      <div className="qr-grid">
        {orders.map((order) => (
          <div key={order.id} className="qr-card">
            <div className="qr-card-header">
              <span className="qr-order-number">Order #{order.id}</span>
              <span className="qr-customer">{order.customer}</span>
            </div>
            {qrCodes[order.id] && (
              <>
                <img 
                  src={qrCodes[order.id]} 
                  alt={`QR Code for Order ${order.id}`}
                  className="qr-image"
                />
                <button 
                  className="qr-download-btn"
                  onClick={() => downloadQRCode(order.id, qrCodes[order.id])}
                >
                  📥 Download
                </button>
              </>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}

export default QRGenerator
