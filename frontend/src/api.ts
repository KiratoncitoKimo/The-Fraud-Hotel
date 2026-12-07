export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:5001').replace(/\/$/, '')

export async function apiRequest<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, options)
  const result = await response.json()
  if (!response.ok || result.status !== 'success') {
    throw new Error(result.message || 'Nie udało się wykonać operacji.')
  }
  return result.data as T
}
