import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { apiRequest } from './api'

import { AuthContext } from './auth-context'
import type { User } from './auth-context'
const SESSION_KEY = 'fraud_hotel_session'

function readSession(): User | null {
  try {
    const value = JSON.parse(sessionStorage.getItem(SESSION_KEY) || 'null')
    return value && typeof value.token === 'string' && typeof value.login === 'string' && typeof value.is_admin === 'boolean' ? value : null
  } catch { return null }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(readSession)
  const [checking, setChecking] = useState(() => Boolean(readSession()))
  useEffect(() => {
    const stored = readSession()
    if (!stored) return
    const controller = new AbortController()
    apiRequest<Omit<User, 'token'>>('/api/session', { signal: controller.signal, headers: { Authorization: 'Bearer ' + stored.token } })
      .then(data => {
        const session = { ...data, token: stored.token }
        sessionStorage.setItem(SESSION_KEY, JSON.stringify(session))
        setUser(session)
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          sessionStorage.removeItem(SESSION_KEY)
          setUser(null)
        }
      })
      .finally(() => { if (!controller.signal.aborted) setChecking(false) })
    return () => controller.abort()
  }, [])

  async function login(acc_login: string, acc_password: string) {
    const data = await apiRequest<User>('/api/user-login', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ acc_login, acc_password }),
    })
    sessionStorage.setItem(SESSION_KEY, JSON.stringify(data))
    setUser(data)
    return data
  }

  async function logout() {
    if (user) await apiRequest('/api/user-logout', { method: 'POST', headers: { Authorization: 'Bearer ' + user.token } })
    sessionStorage.removeItem(SESSION_KEY)
    setUser(null)
  }

  return <AuthContext.Provider value={{ user, checking, login, logout }}>{children}</AuthContext.Provider>
}
