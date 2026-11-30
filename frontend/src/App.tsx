import { useEffect, useRef, useState } from 'react'
import { BrowserRouter, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router'
import Layout from './components/Layout'
import Home from './pages/Home'
import UserDashboard from './pages/UserDashboard'
import AdminDashboard from './pages/AdminDashboard'
import './App.css'

const KONAMI_SEQUENCE = [
  'ArrowUp',
  'ArrowUp',
  'ArrowDown',
  'ArrowDown',
  'ArrowLeft',
  'ArrowRight',
  'ArrowLeft',
  'ArrowRight',
]

const ADMIN_UNLOCK_KEY = 'fraud_hotel_admin_unlocked'

function hasAdminSession(): boolean {
  if (sessionStorage.getItem(ADMIN_UNLOCK_KEY) === 'true') {
    return true
  }
  try {
    const rawUser = localStorage.getItem('user') || sessionStorage.getItem('user')
    if (rawUser) {
      const parsed = JSON.parse(rawUser)
      return Boolean(parsed?.is_admin)
    }
  } catch {
  }
  return false
}

function AppRoutes() {
  const [adminUnlocked, setAdminUnlocked] = useState<boolean>(() => hasAdminSession())
  const adminUnlockedRef = useRef<boolean>(adminUnlocked)
  const konamiIndexRef = useRef<number>(0)
  const navigate = useNavigate()
  const location = useLocation()

  useEffect(() => {
    adminUnlockedRef.current = adminUnlocked
  }, [adminUnlocked])

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      const target = event.target
      const isEditing =
        target instanceof HTMLElement &&
        (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName))

      if (isEditing || event.repeat) {
        return
      }

      const expectedCode = KONAMI_SEQUENCE[konamiIndexRef.current]

      if (event.code === expectedCode) {
        konamiIndexRef.current += 1

        if (konamiIndexRef.current === KONAMI_SEQUENCE.length) {
          konamiIndexRef.current = 0

          if (adminUnlockedRef.current && location.pathname !== '/admin') {
            navigate('/admin')
            return
          }

          const nextState = !adminUnlockedRef.current
          adminUnlockedRef.current = nextState
          setAdminUnlocked(nextState)
          sessionStorage.setItem(ADMIN_UNLOCK_KEY, String(nextState))
          navigate(nextState ? '/admin' : '/', { replace: true })
        }
      } else {
        if (konamiIndexRef.current === 2 && event.code === 'ArrowUp') {
          konamiIndexRef.current = 2
        } else {
          konamiIndexRef.current = event.code === KONAMI_SEQUENCE[0] ? 1 : 0
        }
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [navigate, location.pathname])

  const canAccessAdmin = adminUnlocked || hasAdminSession()

  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Home />} />
        <Route path="/user" element={<UserDashboard />} />
        <Route
          path="/admin"
          element={canAccessAdmin ? <AdminDashboard /> : <Navigate to="/" replace />}
        />
      </Route>
    </Routes>
  )
}

function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  )
}

export default App
