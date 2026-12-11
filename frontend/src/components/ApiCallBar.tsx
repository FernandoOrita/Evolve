import { availableAgentsUrl } from '../api/shiftsApi.ts'
import { useAvailableAgents } from '../hooks/useAvailableAgents.ts'
import ResponseModal from './ResponseModal.tsx'
import styles from './ApiCallBar.module.css'

/** Aperçu de la requête + bouton d'appel + erreur + modale de réponse. */
export default function ApiCallBar({ shiftId }: { shiftId: string }) {
  const { loading, error, result, call, clearResult, clearError } = useAvailableAgents()
  const id = shiftId.trim()

  return (
    <div className={styles.bar}>
      <div className={styles.request}>
        <span className={styles.method}>GET</span>
        <code className={styles.url}>{id ? availableAgentsUrl(id) : '/api/shifts/{id}/available-agents'}</code>
      </div>

      <button className="btn btn-primary" disabled={!id || loading} onClick={() => call(id)}>
        {loading ? (
          <>
            <span className="spinner" aria-hidden="true" /> Appel en cours…
          </>
        ) : (
          <>Appeler l'API ⚡</>
        )}
      </button>

      {error && (
        <div className={styles.error} role="alert">
          <span>⚠️ {error}</span>
          <button className={styles.dismiss} onClick={clearError} aria-label="Masquer l'erreur">
            ✕
          </button>
        </div>
      )}

      {result && <ResponseModal shiftId={result.shiftId} result={result.response} onClose={clearResult} />}
    </div>
  )
}
