import { useState } from 'react'
import { useNavigate } from 'react-router'
import { ApiError, fetchAvailableAgents, type ApiSuccess } from '../api/shiftsApi.ts'

export interface NotFoundState {
  shiftId: string
  message: string
  url: string
}

/**
 * Appelle l'endpoint et décide quoi faire du résultat :
 * - 200 → `result` est rempli (le composant affiche la modale) ;
 * - 404 → redirection vers la page 404, avec le détail dans l'état de navigation ;
 * - autre erreur → `error` est rempli (bandeau d'erreur).
 */
export function useAvailableAgents() {
  const navigate = useNavigate()
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<{ shiftId: string; response: ApiSuccess } | null>(null)

  async function call(shiftId: string) {
    setLoading(true)
    setError(null)
    try {
      const response = await fetchAvailableAgents(shiftId)
      if (response.kind === 'not-found') {
        const state: NotFoundState = { shiftId, message: response.message, url: response.url }
        navigate('/404', { state })
        return
      }
      setResult({ shiftId, response })
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Erreur inattendue')
    } finally {
      setLoading(false)
    }
  }

  return { loading, error, result, call, clearResult: () => setResult(null), clearError: () => setError(null) }
}
