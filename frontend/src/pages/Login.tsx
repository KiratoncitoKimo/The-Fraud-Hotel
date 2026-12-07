import { useState } from 'react'
import type { FormEvent } from 'react'
import { Navigate, useNavigate } from 'react-router'
import { useAuth } from '../auth-context'

export default function Login() {
  const { user, checking, login } = useAuth()
  const navigate = useNavigate()
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  if (checking) return <p role="status">Sprawdzanie sesji…</p>
  if (user) return <Navigate to={user.is_admin ? '/admin' : '/user'} replace />

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (pending) return
    const form = new FormData(event.currentTarget)
    setPending(true)
    setError('')
    try {
      const session = await login(String(form.get('login') || '').trim(), String(form.get('password') || ''))
      navigate(session.is_admin ? '/admin' : '/user', { replace: true })
    } catch {
      setError('Nie udało się zalogować. Sprawdź login, hasło i połączenie z serwerem.')
    } finally { setPending(false) }
  }

  return <section className="login-page">
    <div className="rooms-header">
      <span className="luxury-eyebrow">THE FRAUD HOTEL · TWOJE KONTO</span>
      <h1>Witaj ponownie.</h1>
      <p>Zaloguj się do swojego konta.</p>
    </div>
    <form className="login-form" onSubmit={submit}>
      <fieldset disabled={pending}>
        <label htmlFor="login">Login</label>
        <input id="login" name="login" autoComplete="username" required autoCapitalize="none" spellCheck={false} />
        <label htmlFor="password">Hasło</label>
        <input id="password" name="password" type="password" autoComplete="current-password" required />
      </fieldset>
      {error && <p role="alert">{error}</p>}
      <button className="room-button" type="submit" disabled={pending}>{pending ? 'Logowanie…' : 'Zaloguj się'}</button>
    </form>
  </section>
}
