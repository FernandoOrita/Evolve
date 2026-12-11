import { useEffect, useRef, useState, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import type { ApiResponse } from '../api/http.ts'
import JsonView from './JsonView.tsx'
import styles from './ResponseModal.module.css'

interface Props {
  title: string
  subtitle: ReactNode
  response: ApiResponse<unknown>
  onClose: () => void
  /** Résumé lisible de la réponse, affiché au-dessus du JSON brut */
  children?: ReactNode
}

/** Modale de réponse réussie : statut, requête, résumé, puis le JSON brut. */
export default function ResponseModal({ title, subtitle, response, onClose, children }: Props) {
  const [closing, setClosing] = useState(false)
  const [copied, setCopied] = useState(false)
  const closeButton = useRef<HTMLButtonElement>(null)

  // On joue l'animation de sortie, puis on prévient le parent quand elle est finie.
  const requestClose = () => setClosing(true)

  useEffect(() => {
    closeButton.current?.focus()
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden' // la page derrière ne défile plus

    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setClosing(true)
    }
    window.addEventListener('keydown', onKey)
    return () => {
      window.removeEventListener('keydown', onKey)
      document.body.style.overflow = previousOverflow
    }
  }, [])

  async function copyJson() {
    await navigator.clipboard.writeText(JSON.stringify(response.data, null, 2))
    setCopied(true)
    setTimeout(() => setCopied(false), 1500)
  }

  return createPortal(
    <div
      className={`${styles.overlay} ${closing ? styles.overlayClosing : ''}`}
      onClick={requestClose}
      onAnimationEnd={(e) => {
        if (closing && e.target === e.currentTarget) onClose()
      }}
    >
      <div
        className={`${styles.panel} ${closing ? styles.panelClosing : ''}`}
        role="dialog"
        aria-modal="true"
        aria-labelledby="response-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div className={styles.glow} aria-hidden="true" />

        <header className={styles.header}>
          <div className={styles.check} aria-hidden="true">
            <svg viewBox="0 0 24 24">
              <path d="M5 12.5l4.5 4.5L19 7.5" />
            </svg>
          </div>
          <div>
            <h2 id="response-title">{title}</h2>
            <p className={styles.subtitle}>{subtitle}</p>
          </div>
          <button ref={closeButton} className={styles.close} onClick={requestClose} aria-label="Fermer">
            ✕
          </button>
        </header>

        <div className={styles.meta}>
          <span className={styles.status}>
            <span className={styles.statusDot} /> {response.status} {response.statusText}
          </span>
          <span className={styles.method}>{response.method}</span>
          <code className={styles.url}>{response.url}</code>
          <span className={styles.duration}>{response.durationMs} ms</span>
        </div>

        {children}

        <div className={styles.jsonHeader}>
          <span>JSON brut</span>
          <button className={styles.copy} onClick={copyJson}>
            {copied ? '✓ Copié' : 'Copier'}
          </button>
        </div>
        <JsonView value={response.data} />

        <footer className={styles.footer}>
          <button className="btn btn-primary" onClick={requestClose}>
            Fermer
          </button>
        </footer>
      </div>
    </div>,
    document.body,
  )
}
