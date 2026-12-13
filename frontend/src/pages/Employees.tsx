import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { NavLink } from 'react-router'
import { useAuth } from '../auth-context'
import { apiRequest } from '../api'

type Employee = { id: number; full_name: string; position: string; email: string; phone: string; active: boolean }
function message(error: unknown) {
  return error instanceof Error ? error.message : 'Nie udało się wykonać operacji.'
}

export default function Employees() {
  const { user } = useAuth()
  const token = user?.token
  const [employees, setEmployees] = useState<Employee[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [reload, setReload] = useState(0)
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('active')
  const [editing, setEditing] = useState<Employee | null>(null)
  const [editorOpen, setEditorOpen] = useState(false)
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)
  const [confirming, setConfirming] = useState<Employee | null>(null)
  const editor = useRef<HTMLDialogElement>(null)
  const confirmation = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const controller = new AbortController()
    apiRequest<Employee[]>('/api/employees?include_inactive=true', {
      signal: controller.signal, headers: { Authorization: 'Bearer ' + token },
    }).then(data => {
      if (!Array.isArray(data)) throw new Error('Nieprawidłowa odpowiedź serwera.')
      setEmployees(data)
    }).catch(err => {
      if (!controller.signal.aborted) setError(message(err))
    }).finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [token, reload])

  function openEditor(employee: Employee | null) {
    setEditing(employee)
    setFormError('')
    setEditorOpen(true)
    editor.current?.showModal()
  }

  function storeEmployee(employee: Employee) {
    setEmployees(previous => {
      const updated = previous.some(item => item.id === employee.id)
        ? previous.map(item => item.id === employee.id ? employee : item)
        : [...previous, employee]
      return updated.sort((a, b) => a.full_name.localeCompare(b.full_name, 'pl'))
    })
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (saving) return
    const form = new FormData(event.currentTarget)
    const data = Object.fromEntries(['full_name', 'position', 'email', 'phone'].map(key => [key, String(form.get(key) || '').trim()]))
    if (data.full_name.length < 2 || data.position.length < 2) {
      setFormError('Podaj imię i nazwisko oraz stanowisko (co najmniej 2 znaki).')
      return
    }
    setSaving(true)
    setFormError('')
    try {
      const employee = await apiRequest<Employee>(editing ? '/api/employees/' + editing.id : '/api/employees', {
        method: editing ? 'PATCH' : 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + token },
        body: JSON.stringify(data),
      })
      storeEmployee(employee)
      setNotice(editing ? 'Zapisano zmiany pracownika.' : 'Dodano pracownika.')
      editor.current?.close()
    } catch (err) { setFormError(message(err)) }
    finally { setSaving(false) }
  }

  async function changeStatus() {
    if (!confirming || saving) return
    setSaving(true)
    setFormError('')
    try {
      const employee = await apiRequest<Employee>('/api/employees/' + confirming.id, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + token },
        body: JSON.stringify({ active: !confirming.active }),
      })
      storeEmployee(employee)
      setNotice(employee.active ? 'Przywrócono pracownika do aktywnego zespołu.' : 'Pracownik został przeniesiony do archiwum.')
      confirmation.current?.close()
    } catch (err) { setFormError(message(err)) }
    finally { setSaving(false) }
  }

  const query = search.trim().toLocaleLowerCase('pl')
  const visible = employees.filter(employee =>
    (status === 'all' || employee.active === (status === 'active')) &&
    [employee.full_name, employee.position, employee.email, employee.phone].some(value => value.toLocaleLowerCase('pl').includes(query))
  )
  const activeCount = employees.filter(employee => employee.active).length

  return <section className="employees-page">
    <div className="rooms-header">
      <span className="luxury-eyebrow">THE FRAUD HOTEL · ADMINISTRACJA</span>
      <h1>Twój zespół.</h1>
      <p>Dane kontaktowe i stanowiska pracowników hotelu. Zarządzaj aktywnym zespołem i archiwum.</p>
      <NavLink className="luxury-text-link" to="/admin">Wróć do rezerwacji</NavLink>
    </div>
    <div className="staff-toolbar">
      <label>Szukaj pracownika<input type="search" value={search} onChange={event => setSearch(event.target.value)} placeholder="Nazwisko, stanowisko lub kontakt" /></label>
      <label>Status<select value={status} onChange={event => setStatus(event.target.value)}>
        <option value="active">Aktywni</option><option value="archived">Archiwum</option><option value="all">Wszyscy</option>
      </select></label>
      <button className="staff-action staff-primary" disabled={loading || Boolean(error) || saving} onClick={() => openEditor(null)}>Dodaj pracownika</button>
    </div>
    {notice && <p className="booking-success" role="status">{notice}</p>}
    {loading && <p role="status">Ładowanie zespołu…</p>}
    {error && <div role="alert"><p>{error}</p><button className="staff-action" onClick={() => { setError(''); setLoading(true); setReload(value => value + 1) }}>Spróbuj ponownie</button></div>}
    {!loading && !error && <>
      <p className="staff-count" role="status">Aktywni: {activeCount} · Archiwum: {employees.length - activeCount} · Wyniki: {visible.length}</p>
      <div className="admin-section">
        {visible.length === 0
          ? <p>{employees.length === 0 ? 'Nie dodano jeszcze pracowników. Zacznij od przycisku „Dodaj pracownika”.' : 'Brak pracowników spełniających wybrane kryteria.'}</p>
          : <div className="table-wrapper" role="region" aria-label="Lista pracowników" tabIndex={0}><table className="reservations-table">
            <thead><tr><th scope="col">Imię i nazwisko</th><th scope="col">Stanowisko</th><th scope="col">Kontakt</th><th scope="col">Status</th><th scope="col">Akcje</th></tr></thead>
            <tbody>{visible.map(employee => <tr key={employee.id}>
              <td>{employee.full_name}</td><td>{employee.position}</td>
              <td><div className="staff-contact"><span>{employee.email || 'E-mail: brak'}</span><span>{employee.phone || 'Telefon: brak'}</span></div></td>
              <td><span className={'status ' + (employee.active ? 'status-confirmed' : 'status-pending')}>{employee.active ? 'Aktywny' : 'Archiwum'}</span></td>
              <td><div className="staff-actions">
                <button className="staff-action" disabled={saving} onClick={() => openEditor(employee)} aria-label={'Edytuj: ' + employee.full_name}>Edytuj</button>
                <button className="staff-action" disabled={saving} onClick={() => { setConfirming(employee); setFormError(''); confirmation.current?.showModal() }} aria-label={(employee.active ? 'Archiwizuj: ' : 'Przywróć: ') + employee.full_name}>{employee.active ? 'Archiwizuj' : 'Przywróć'}</button>
              </div></td>
            </tr>)}</tbody>
          </table></div>}
      </div>
    </>}
    <dialog ref={editor} className="booking-dialog" aria-labelledby="employee-title" onClose={() => setEditorOpen(false)} onCancel={event => { if (saving) event.preventDefault() }}>
      {editorOpen && <form onSubmit={save}>
        <h2 id="employee-title">{editing ? 'Edytuj pracownika' : 'Nowy pracownik'}</h2>
        <fieldset disabled={saving}>
          <label>Imię i nazwisko<input name="full_name" required minLength={2} maxLength={120} autoComplete="off" defaultValue={editing?.full_name || ''} /></label>
          <label>Stanowisko<input name="position" required minLength={2} maxLength={100} defaultValue={editing?.position || ''} /></label>
          <label>E-mail (opcjonalnie)<input name="email" type="email" maxLength={254} defaultValue={editing?.email || ''} /></label>
          <label>Telefon (opcjonalnie)<input name="phone" type="tel" maxLength={40} defaultValue={editing?.phone || ''} /></label>
        </fieldset>
        {formError && <p role="alert">{formError}</p>}
        <button className="room-button" type="submit" disabled={saving}>{saving ? 'Zapisywanie…' : 'Zapisz'}</button>
        <button className="room-button" type="button" disabled={saving} onClick={() => editor.current?.close()}>Anuluj</button>
      </form>}
    </dialog>
    <dialog ref={confirmation} className="booking-dialog" aria-labelledby="employee-status-title" onClose={() => setConfirming(null)} onCancel={event => { if (saving) event.preventDefault() }}>
      {confirming && <>
        <h2 id="employee-status-title">{confirming.active ? 'Archiwizować pracownika?' : 'Przywrócić pracownika?'}</h2>
        <p>{confirming.full_name}</p>
        <p>{confirming.active ? 'Dane pozostaną w archiwum. Możesz później przywrócić pracownika do listy aktywnych.' : 'Pracownik pojawi się na liście aktywnego zespołu.'}</p>
        {formError && <p role="alert">{formError}</p>}
        <button className="room-button" disabled={saving} onClick={changeStatus}>{saving ? 'Zapisywanie…' : confirming.active ? 'Archiwizuj' : 'Przywróć'}</button>
        <button className="room-button" disabled={saving} onClick={() => confirmation.current?.close()}>Anuluj</button>
      </>}
    </dialog>
  </section>
}
