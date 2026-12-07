import { createContext, useContext } from 'react'

export type User = { id: number; login: string; is_admin: boolean; token: string }
type Auth = { user: User | null; checking: boolean; login: (login: string, password: string) => Promise<User>; logout: () => Promise<void> }
export const AuthContext = createContext<Auth | null>(null)

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('AuthProvider is required')
  return context
}
