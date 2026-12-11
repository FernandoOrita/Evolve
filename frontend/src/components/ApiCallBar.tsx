import type { HttpMethod } from '../api/http.ts'
import styles from './ApiCallBar.module.css'

interface Props {
  method: HttpMethod
  url: string
  /** Corps JSON envoyé, affiché sous l'URL (POST) */
  body?: unknown
  disabled?: boolean
  loading: boolean
  label: string
  onCall: () => void
}

/** Aperçu de la requête (méthode, URL, corps) + bouton d'appel. */
export default function ApiCallBar({ method, url, body, disabled, loading, label, onCall }: Props) {
  return (
    <div className={styles.bar}>
      <div className={styles.request}>
        <div className={styles.line}>
          <span className={`${styles.method} ${method === 'POST' ? styles.post : ''}`}>{method}</span>
          <code className={styles.url}>{url}</code>
        </div>
        {body !== undefined && <code className={styles.body}>{JSON.stringify(body)}</code>}
      </div>

      <button className="btn btn-primary" disabled={disabled || loading} onClick={onCall}>
        {loading ? (
          <>
            <span className="spinner" aria-hidden="true" /> Appel en cours…
          </>
        ) : (
          label
        )}
      </button>
    </div>
  )
}
