import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import standardImage from '../assets/room-standard.jpg'
import { apiRequest } from '../api'

type Room = { room_number: number; price_per_night: number }
type Reservation = { id: number }
const currency = new Intl.NumberFormat('pl-PL', { style: 'currency', currency: 'PLN' })

function UserDashboard() {
  const [rooms, setRooms] = useState<Room[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)
  const [selectedRoom, setSelectedRoom] = useState<Room | null>(null)
  const [bookingError, setBookingError] = useState('')
  const [success, setSuccess] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [checkIn, setCheckIn] = useState('')
  const [checkOut, setCheckOut] = useState('')
  const dialog = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const controller = new AbortController()
    apiRequest<Room[]>('/api/rooms', { signal: controller.signal })
      .then(data => {
        if (!Array.isArray(data) || data.some(room =>
          !Number.isInteger(room.room_number) || !Number.isFinite(room.price_per_night) || room.price_per_night < 0
        )) throw new Error('Nieprawidłowe dane pokoi.')
        setRooms(data)
      })
      .catch(() => {
        if (!controller.signal.aborted) setError('Nie udało się pobrać pokoi. Sprawdź połączenie i spróbuj ponownie.')
      })
      .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [reload])

  function chooseRoom(room: Room) {
    setSelectedRoom(room)
    setBookingError('')
    setSuccess('')
    setCheckIn('')
    setCheckOut('')
    dialog.current?.showModal()
  }

  async function bookRoom(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!selectedRoom || submitting) return
    setBookingError('')
    const guestName = String(new FormData(event.currentTarget).get('guest_name') || '').trim()
    if (!guestName || !checkIn || !checkOut || checkOut <= checkIn) {
      setBookingError('Podaj imię i nazwisko oraz datę wymeldowania późniejszą niż zameldowanie.')
      return
    }
    setSubmitting(true)
    try {
      const reservation = await apiRequest<Reservation>('/api/reservation-create', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          room_number: selectedRoom.room_number,
          guest_name: guestName,
          check_in: checkIn + 'T14:00:00',
          check_out: checkOut + 'T11:00:00',
        }),
      })
      setSuccess('Rezerwacja #' + reservation.id + ' potwierdzona. Pokój ' + selectedRoom.room_number + ', ' + checkIn + ' – ' + checkOut + '.')
      dialog.current?.close()
    } catch (err) {
      setBookingError(err instanceof Error ? err.message : 'Nie udało się zapisać rezerwacji.')
    } finally {
      setSubmitting(false)
    }
  }

  const nights = checkIn && checkOut
    ? Math.max(0, Math.round((Date.parse(checkOut) - Date.parse(checkIn)) / 86400000))
    : 0

  return (
    <section className="rooms-page">
      <div className="rooms-header">
        <span className="luxury-eyebrow">TWÓJ POBYT · THE FRAUD HOTEL</span>
        <h1>Przestrzeń dla Ciebie.</h1>
        <p>Wybierz pokój i zaplanuj niezapomniany pobyt. Dostępność wybranego terminu potwierdzimy podczas rezerwacji.</p>
      </div>
      {success && <p className="booking-success" role="status">{success}</p>}
      {loading && <p role="status">Ładowanie pokoi…</p>}
      {error && <div role="alert"><p>{error}</p><button className="room-button" onClick={() => { setLoading(true); setError(''); setReload(value => value + 1) }}>Spróbuj ponownie</button></div>}
      {!loading && !error && rooms.length === 0 && <p>Brak pokoi w ofercie.</p>}
      {!loading && !error && <div className="rooms-grid">
        {rooms.map(room => (
          <article className="room-card" key={room.room_number}>
            <img src={standardImage} alt="Przykładowe wnętrze pokoju" loading="lazy" width="900" height="675" />
            <div className="room-details">
              <h2>Pokój {room.room_number}</h2>
              <p>Wybierz daty pobytu i zarezerwuj ten pokój.</p>
              <div className="room-info"><span>Za noc</span><strong>{currency.format(room.price_per_night)}</strong></div>
              <button className="room-button" onClick={() => chooseRoom(room)} aria-label={'Zarezerwuj pokój ' + room.room_number}>Wybierz pokój</button>
            </div>
          </article>
        ))}
      </div>}
      <dialog ref={dialog} className="booking-dialog" aria-labelledby="booking-title" onCancel={event => { if (submitting) event.preventDefault() }}>
        {selectedRoom && <form onSubmit={bookRoom}>
          <span className="luxury-eyebrow">TWÓJ POBYT</span>
          <h2 id="booking-title">Pokój {selectedRoom.room_number}</h2>
          <p>{currency.format(selectedRoom.price_per_night)} / noc · zameldowanie 14:00, wymeldowanie 11:00</p>
          <fieldset disabled={submitting}>
            <label>Imię i nazwisko<input name="guest_name" autoComplete="name" required maxLength={200} /></label>
            <label>Zameldowanie<input type="date" name="check_in" required value={checkIn} onChange={event => setCheckIn(event.target.value)} /></label>
            <label>Wymeldowanie<input type="date" name="check_out" required min={checkIn || undefined} value={checkOut} onChange={event => setCheckOut(event.target.value)} /></label>
          </fieldset>
          {nights > 0 && <p role="status">Liczba nocy: {nights} · Razem: {currency.format(nights * selectedRoom.price_per_night)}</p>}
          {bookingError && <p role="alert">{bookingError}</p>}
          <button type="submit" className="room-button" disabled={submitting}>{submitting ? 'Zapisywanie…' : 'Potwierdź rezerwację'}</button>
          <button type="button" className="room-button" disabled={submitting} onClick={() => dialog.current?.close()}>Anuluj</button>
        </form>}
      </dialog>
    </section>
  )
}
export default UserDashboard
