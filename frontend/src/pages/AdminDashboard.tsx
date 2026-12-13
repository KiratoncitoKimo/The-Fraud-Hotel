import { useEffect, useState } from 'react'

import { API_BASE_URL } from '../api'
import { useAuth } from '../auth-context'

interface ApiReservation {
  id: number
  room_number: number
  guest_name: string
  check_in: string
  check_out: string
  price_per_night?: number | null
}

interface ApiRoom {
  room_number: number
  price_per_night: number
}

interface DashboardReservation {
  id: number
  guest: string
  room: number
  roomNumber: number
  checkInRaw: string
  checkOutRaw: string
  checkInFormatted: string
  checkOutFormatted: string
  priceInfo: string
  status: 'W trakcie' | 'Potwierdzona' | 'Zakończona'
}

function formatDateTimePL(isoString: string): string {
  if (!isoString) return 'Brak danych'
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return isoString

  const day = String(date.getDate()).padStart(2, '0')
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const year = date.getFullYear()
  const hours = String(date.getHours()).padStart(2, '0')
  const minutes = String(date.getMinutes()).padStart(2, '0')

  return `${day}.${month}.${year} ${hours}:${minutes}`
}

function computeStatus(
  checkInRaw: string,
  checkOutRaw: string
): 'W trakcie' | 'Potwierdzona' | 'Zakończona' {
  const now = new Date()
  const start = new Date(checkInRaw)
  const end = new Date(checkOutRaw)

  if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) {
    return 'Potwierdzona'
  }
  if (end <= now) return 'Zakończona'
  if (start <= now && now < end) return 'W trakcie'
  return 'Potwierdzona'
}

function formatPriceInfo(
  pricePerNight: number | null | undefined,
  checkInRaw: string,
  checkOutRaw: string
): string {
  if (pricePerNight === null || pricePerNight === undefined) {
    return 'Brak ceny'
  }

  const start = new Date(checkInRaw)
  const end = new Date(checkOutRaw)
  if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime()) || end <= start) {
    return `${pricePerNight.toFixed(2)} PLN / noc`
  }

  const msPerDay = 1000 * 60 * 60 * 24
  const nights = Math.max(1, Math.ceil((end.getTime() - start.getTime()) / msPerDay))
  const total = pricePerNight * nights

  return `${total.toFixed(2)} PLN (${nights} ${nights === 1 ? 'noc' : nights < 5 ? 'noce' : 'nocy'})`
}

function AdminDashboard() {
  const { user } = useAuth()
  const [reservations, setReservations] = useState<DashboardReservation[]>([])
  const [rooms, setRooms] = useState<ApiRoom[]>([])
  const [loading, setLoading] = useState<boolean>(true)
  const [error, setError] = useState<string | null>(null)
  const [deletingId, setDeletingId] = useState<number | null>(null)

  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        const [resResponse, roomsResponse] = await Promise.all([
          fetch(`${API_BASE_URL}/api/reservations`, { headers: { Authorization: 'Bearer ' + user?.token } }),
          fetch(`${API_BASE_URL}/api/rooms`, { headers: { Authorization: 'Bearer ' + user?.token } }),
        ])

        if (!resResponse.ok) {
          throw new Error(`Błąd serwera rezerwacji: ${resResponse.status}`)
        }

        const resResult = await resResponse.json()
        const roomsResult = roomsResponse.ok ? await roomsResponse.json() : null

        if (roomsResult?.status === 'success' && Array.isArray(roomsResult.data)) {
          setRooms(roomsResult.data)
        }

        if (resResult.status === 'success' && Array.isArray(resResult.data)) {
          const mapped: DashboardReservation[] = resResult.data.map(
              (item: ApiReservation) => ({
                id: item.id,
                guest: item.guest_name,
                room: item.room_number,
                roomNumber: item.room_number,
                checkInRaw: item.check_in,
                checkOutRaw: item.check_out,
                checkInFormatted: formatDateTimePL(item.check_in),
                checkOutFormatted: formatDateTimePL(item.check_out),
                priceInfo: formatPriceInfo(
                  item.price_per_night,
                  item.check_in,
                  item.check_out
                ),
                status: computeStatus(item.check_in, item.check_out),
              })
            )
          setReservations(mapped)
        } else {
          setError(resResult.message || 'Nie udało się pobrać rezerwacji.')
        }
      } catch {
        setError('Brak połączenia z serwerem API.')
      } finally {
        setLoading(false)
      }
    }

    fetchDashboardData()
  }, [user?.token])

  const handleDeleteReservation = async (reservationId: number) => {
    setDeletingId(reservationId)
    try {
      const response = await fetch(`${API_BASE_URL}/api/reservation-destroy`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + user?.token },
        body: JSON.stringify({ id: reservationId }),
      })

      const result = await response.json()
      if (response.ok && result.status === 'success') {
        setReservations((prev) => prev.filter((r) => r.id !== reservationId))
      } else {
        setError(result.message || 'Nie udało się usunąć rezerwacji.')
      }
    } catch {
      setError('Błąd połączenia podczas usuwania rezerwacji.')
    } finally {
      setDeletingId(null)
    }
  }

  const totalRoomsCount = rooms.length
  const now = new Date()

  const currentlyOccupiedRooms = new Set(
    reservations
      .filter((r) => {
        const start = new Date(r.checkInRaw)
        const end = new Date(r.checkOutRaw)
        return (
          !Number.isNaN(start.getTime()) &&
          !Number.isNaN(end.getTime()) &&
          start <= now &&
          now < end
        )
      })
      .map((r) => r.roomNumber)
  ).size

  return (
    <section className="admin-page">
      <div className="admin-header">
        <span className="luxury-eyebrow">THE FRAUD HOTEL · ADMINISTRACJA</span>
        <h1>Wszystko pod kontrolą.</h1>
        <p>Zarządzanie hotelem The Fraud Hotel</p>
      </div>

      <div className="admin-stats">
        <article className="stat-card">
          <span>Liczba pokoi</span>
          <strong>{totalRoomsCount}</strong>
        </article>

        <article className="stat-card">
          <span>Wszystkie rezerwacje</span>
          <strong>{reservations.length}</strong>
        </article>

        <article className="stat-card">
          <span>Wolne pokoje</span>
          <strong>{Math.max(0, totalRoomsCount - currentlyOccupiedRooms)}</strong>
        </article>
      </div>

      <div className="admin-section">
        <div className="admin-section-header">
          <h2>Ostatnie rezerwacje</h2>
          <span>
            {loading
              ? 'Ładowanie danych...'
              : error
              ? 'Błąd połączenia'
              : 'Połączono z API'}
          </span>
        </div>

        {error ? (
          <p className="error-message">{error}</p>
        ) : (
          <div
            className="table-wrapper"
            tabIndex={0}
            role="region"
            aria-label="Ostatnie rezerwacje — tabela"
          >
            <table className="reservations-table">
              <thead>
                <tr>
                  <th scope="col">ID</th>
                  <th scope="col">Gość</th>
                  <th scope="col">Pokój</th>
                  <th scope="col">Zameldowanie</th>
                  <th scope="col">Wymeldowanie</th>
                  <th scope="col">Koszt</th>
                  <th scope="col">Status</th>
                  <th scope="col">Akcje</th>
                </tr>
              </thead>

              <tbody>
                {!loading && reservations.length === 0 ? (
                  <tr>
                    <td colSpan={8}>Brak aktywnych rezerwacji w bazie danych.</td>
                  </tr>
                ) : (
                  reservations.map((reservation) => (
                    <tr key={reservation.id}>
                      <td>#{reservation.id}</td>
                      <td>{reservation.guest}</td>
                      <td>{reservation.room}</td>
                      <td>{reservation.checkInFormatted}</td>
                      <td>{reservation.checkOutFormatted}</td>
                      <td>{reservation.priceInfo}</td>
                      <td>
                        <span
                          className={
                            reservation.status === 'Zakończona'
                              ? 'status status-pending'
                              : 'status status-confirmed'
                          }
                        >
                          {reservation.status}
                        </span>
                      </td>
                      <td>
                        <button
                          type="button"
                          onClick={() => handleDeleteReservation(reservation.id)}
                          disabled={deletingId === reservation.id}
                        >
                          {deletingId === reservation.id ? 'Usuwanie...' : 'Usuń'}
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  )
}

export default AdminDashboard
