import { BrowserRouter, Navigate, Outlet, Route, Routes } from 'react-router'
import { AuthProvider } from './auth'
import { useAuth } from './auth-context'
import Layout from './components/Layout'
import Home from './pages/Home'
import UserDashboard from './pages/UserDashboard'
import AdminDashboard from './pages/AdminDashboard'
import Login from './pages/Login'
import Employees from './pages/Employees'
import './App.css'

function AdminRoute() {
  const { user, checking } = useAuth()
  if (checking) return <p role="status">Sprawdzanie sesji…</p>
  if (!user) return <Navigate to="/login" replace />
  if (!user.is_admin) return <Navigate to="/user" replace />
  return <Outlet />
}

function App() {
  return <BrowserRouter><AuthProvider><Routes>
    <Route element={<Layout />}>
      <Route path="/" element={<Home />} />
      <Route path="/user" element={<UserDashboard />} />
      <Route path="/login" element={<Login />} />
      <Route path="/admin" element={<AdminRoute />}>
        <Route index element={<AdminDashboard />} />
        <Route path="employees" element={<Employees />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Route>
  </Routes></AuthProvider></BrowserRouter>
}
export default App
