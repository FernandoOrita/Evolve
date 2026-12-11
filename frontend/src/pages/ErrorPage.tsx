import { useEffect, useState, type CSSProperties } from 'react'
import { Link, useLocation, useNavigate } from 'react-router'
import { ERROR_CODES, FALLBACK_ERROR } from '../data/errorCodes.ts'
import type { ErrorState } from '../hooks/useApiCall.ts'
import styles from './ErrorPage.module.css'

const REDIRECT_SECONDS = 10

/**
 * Une page par code d'erreur : /400, /404, /409, /422, /500…
 * Toute autre adresse inconnue est traitée comme un 404 « page introuvable ».
 * Après un appel API en erreur, l'état de navigation contient le détail (message, méthode, URL).
 */
export default function ErrorPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const apiError = location.state as ErrorState | null

  const codeInPath = /^\/(\d{3})$/.exec(location.pathname)?.[1]
  const status = apiError?.status ?? (codeInPath ? Number(codeInPath) : 404)
  const isUnknownPage = !apiError && !codeInPath
  const info = ERROR_CODES[status] ?? FALLBACK_ERROR

  const [seconds, setSeconds] = useState(REDIRECT_SECONDS)

  // Compte à rebours, puis retour automatique à l'accueil
  useEffect(() => {
    const timer = setInterval(() => setSeconds((s) => s - 1), 1000)
    return () => clearInterval(timer)
  }, [])

  useEffect(() => {
    if (seconds <= 0) navigate('/', { replace: true })
  }, [seconds, navigate])

  const colors = { '--c1': info.colors[0], '--c2': info.colors[1] } as CSSProperties

  return (
    <section className={styles.page} style={colors}>
      <div className={styles.code} aria-hidden="true">
        {String(status)
          .split('')
          .map((digit, i) => (
            <span key={i} style={{ animationDelay: `${-i * 0.9}s` }}>
              {digit}
            </span>
          ))}
      </div>

      <h1 className={styles.title}>
        <span aria-hidden="true">{info.emoji}</span> {isUnknownPage ? 'Page introuvable' : info.title}
      </h1>

      <p className={styles.text}>
        {isUnknownPage ? (
          <>
            L'adresse <code>{location.pathname}</code> ne correspond à aucune page.
          </>
        ) : (
          info.description
        )}
      </p>

      {apiError && (
        <div className={styles.response}>
          <span className={styles.status}>
            {apiError.method} · HTTP {apiError.status}
          </span>
          <code>{apiError.url}</code>
          <code className={styles.message}>{JSON.stringify({ error: apiError.message })}</code>
        </div>
      )}

      <Link to="/" className={`btn btn-primary ${styles.home}`}>
        ← Retour à l'accueil
      </Link>

      <div className={styles.countdown}>
        <span>Redirection automatique dans {Math.max(seconds, 0)} s</span>
        <span className={styles.track}>
          <span className={styles.progress} style={{ animationDuration: `${REDIRECT_SECONDS}s` }} />
        </span>
      </div>
    </section>
  )
}
