import { useEffect } from 'react'
import '../styles/SplashScreen.css'

interface SplashScreenProps {
  onFinish: () => void
}

const SplashScreen: React.FC<SplashScreenProps> = ({ onFinish }) => {
  useEffect(() => {
    const timer = setTimeout(() => {
      onFinish()
    }, 2000)

    return () => clearTimeout(timer)
  }, [onFinish])

  return (
    <div className="splash-screen">
      <div className="splash-character">
        <div className="character-body">
          <div className="character-head">
            <div className="character-eyes">
              <div className="eye left"></div>
              <div className="eye right"></div>
            </div>
            <div className="character-beak"></div>
          </div>
          <div className="character-wings">
            <div className="wing left"></div>
            <div className="wing right"></div>
          </div>
          <div className="character-s">S</div>
        </div>
      </div>
    </div>
  )
}

export default SplashScreen
