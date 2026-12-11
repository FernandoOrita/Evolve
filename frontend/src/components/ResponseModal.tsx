import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import type { ApiSuccess } from '../api/shiftsApi.ts'
import { initials } from '../utils/initials.ts'
import JsonView from './JsonView.tsx'
import styles from './ResponseModal.module.css'

interface Props {
  shiftId: string
  result: ApiSuccess
  onClose: () => void
}

/** Modale qui présente la réponse de l'API : statut, agents sous forme de cartes, et le JSON brut. */
export default function ResponseModal({ shiftId, result, onClose }: Props) {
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
    await navigator.clipboard.writeText(JSON.stringify(result.data, null, 2))
    setCopied(true)
    setTimeout(() => setCopied(false), 1500)
  }

  const count = result.data.length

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
            <h2 id="response-title">Réponse reçue</h2>
            <p className={styles.subtitle}>
              Quart <strong>{shiftId}</strong> · {count === 0 ? 'aucun agent disponible' : `${count} agent${count > 1 ? 's' : ''} disponible${count > 1 ? 's' : ''}`}
            </p>
          </div>
          <button ref={closeButton} className={styles.close} onClick={requestClose} aria-label="Fermer">
            ✕
          </button>
        </header>

        <div className={styles.meta}>
          <span className={styles.status}>
            <span className={styles.statusDot} /> {result.status} OK
          </span>
          <span className={styles.method}>GET</span>
          <code className={styles.url}>{result.url}</code>
          <span className={styles.duration}>{result.durationMs} ms</span>
        </div>

        {count > 0 ? (
          <ul className={styles.agents}>
            {result.data.map((agent, i) => (
              <li key={agent.id} className={styles.agent} style={{ animationDelay: `${150 + i * 90}ms` }}>
                <span className={styles.avatar}>{initials(agent.name)}</span>
                <span>
                  <span className={styles.agentName}>{agent.name}</span>
                  <span className={styles.agentId}>{agent.id}</span>
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className={styles.empty}>
            La réponse est un tableau vide : personne n'est qualifié et libre pour ce quart.
          </p>
        )}

        <div className={styles.jsonHeader}>
          <span>JSON brut</span>
          <button className={styles.copy} onClick={copyJson}>
            {copied ? '✓ Copié' : 'Copier'}
          </button>
        </div>
        <JsonView value={result.data} />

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
