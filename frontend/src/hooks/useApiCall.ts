import { useState } from 'react'
import { useNavigate } from 'react-router'
import { HttpError, type ApiResponse } from '../api/http.ts'

/** Ce que la page d'erreur reçoit dans l'état de navigation. */
export interface ErrorState {
  status: number
  message: string
  method: string
  url: string
}

/**
 * Lance un appel API :
 * - succès → `result` est rempli (le composant affiche la modale) ;
 * - erreur HTTP → redirection vers la page du code d'erreur (/404, /409, /422…).
 */
export function useApiCall<T>() {
  const navigate = useNavigate()
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<ApiResponse<T> | null>(null)

  async function run(call: () => Promise<ApiResponse<T>>) {
    setLoading(true)
    try {
      setResult(await call())
    } catch (e) {
      const error =
        e instanceof HttpError ? e : new HttpError(500, e instanceof Error ? e.message : 'Erreur inattendue', 'GET', '')
      const state: ErrorState = { status: error.status, message: error.message, method: error.method, url: error.url }
      navigate(`/${error.status}`, { state })
    } finally {
      setLoading(false)
    }
  }

  return { loading, result, setResult, run, clearResult: () => setResult(null) }
}
