import { useState } from 'react'
import { NavLink, useNavigate } from 'react-router'
import { useAuth } from '../auth-context'

function Navbar() {
  const { user, checking, logout } = useAuth()
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()
  async function signOut() {
    setPending(true)
    setError('')
    try { await logout(); navigate('/', { replace: true }) }
    catch { setError('Nie udało się wylogować. Spróbuj ponownie.') }
    finally { setPending(false) }
  }
  return <header>
    <nav className="navbar" aria-label="Nawigacja główna">
      <NavLink to="/" className="brand">The Fraud Hotel</NavLink>
      <div className="nav-links">
        <NavLink to="/" end>Strona główna</NavLink>
        <NavLink to="/user">Panel użytkownika</NavLink>
        {!checking && user?.is_admin && <>
          <NavLink to="/admin" end>Rezerwacje</NavLink>
          <NavLink to="/admin/employees">Pracownicy</NavLink>
        </>}
        {!checking && (user
          ? <button className="nav-logout" onClick={signOut} disabled={pending}>{pending ? 'Wylogowywanie…' : 'Wyloguj (' + user.login + ')'}</button>
          : <NavLink to="/login">Zaloguj się</NavLink>)}
      </div>
    </nav>
    {error && <p className="nav-error" role="alert">{error}</p>}
  </header>
}
export default Navbar
