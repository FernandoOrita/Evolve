import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router'
import type { NotFoundState } from '../hooks/useAvailableAgents.ts'
import styles from './NotFoundPage.module.css'

const REDIRECT_SECONDS = 10

export default function NotFoundPage() {
  const navigate = useNavigate()
  const location = useLocation()
  // Rempli quand on arrive ici après un 404 de l'API ; vide pour une URL inconnue du frontend.
  const apiError = location.state as NotFoundState | null
  const [seconds, setSeconds] = useState(REDIRECT_SECONDS)

  // Compte à rebours, puis retour automatique à l'accueil
  useEffect(() => {
    const timer = setInterval(() => setSeconds((s) => s - 1), 1000)
    return () => clearInterval(timer)
  }, [])

  useEffect(() => {
    if (seconds <= 0) navigate('/', { replace: true })
  }, [seconds, navigate])

  return (
    <section className={styles.page}>
      <div className={styles.code} aria-hidden="true">
        <span>4</span>
        <span className={styles.zero}>0</span>
        <span>4</span>
      </div>

      <h1 className={styles.title}>{apiError ? 'Quart introuvable' : 'Page introuvable'}</h1>

      {apiError ? (
        <div className={styles.details}>
          <p>
            L'API ne connaît pas le quart <code className={styles.shift}>{apiError.shiftId}</code>.
          </p>
          <div className={styles.response}>
            <span className={styles.status}>404 NOT FOUND</span>
            <code>{apiError.url}</code>
            <code className={styles.message}>{JSON.stringify({ error: apiError.message })}</code>
          </div>
        </div>
      ) : (
        <p className={styles.text}>
          L'adresse <code>{location.pathname}</code> ne correspond à aucune page.
        </p>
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
