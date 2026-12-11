import { useEffect, useRef, type CSSProperties } from 'react'
import type { ApiResult } from '../api/http.ts'
import { agentName } from '../data/testCases.ts'
import JsonView from './JsonView.tsx'
import ModalShell from './ModalShell.tsx'
import styles from './DualResponseModal.module.css'

export interface RaceResult {
  label: string
  agentId: string
  result: ApiResult<unknown>
}

interface Props {
  shiftId: string
  results: [RaceResult, RaceResult]
  onClose: () => void
}

/** Couleur du statut : vert (2xx), ambre (409), violet (422), rose (404), rouge (le reste). */
function tone(status: number): string {
  if (status >= 200 && status < 300) return 'var(--green)'
  if (status === 409) return 'var(--amber)'
  if (status === 422) return 'var(--violet)'
  if (status === 404) return 'var(--pink)'
  return 'var(--red)'
}

function verdict(successes: number): { icon: string; text: string; className: string } {
  if (successes === 1) {
    return { icon: '🔒', text: "Atomique : une seule réservation a réussi, l'autre a été refusée.", className: styles.good }
  }
  if (successes === 0) {
    return { icon: '🚫', text: "Aucune réservation n'a réussi (quart complet, agent indisponible ou introuvable).", className: styles.neutral }
  }
  return {
    icon: '✌️',
    text: 'Les deux ont réussi : il restait au moins deux places, et deux agents différents disponibles.',
    className: styles.neutral,
  }
}

/** Deux réponses côte à côte : statut, durée, message et JSON de chacune des requêtes simultanées. */
export default function DualResponseModal({ shiftId, results, onClose }: Props) {
  const closeButton = useRef<HTMLButtonElement>(null)
  useEffect(() => closeButton.current?.focus(), [])

  const successes = results.filter((r) => r.result.ok).length
  const v = verdict(successes)

  return (
    <ModalShell labelledBy="race-title" onClose={onClose} wide>
      {(close) => (
        <>
          <header className={styles.header}>
            <div>
              <h2 id="race-title">Deux réservations simultanées</h2>
              <p className={styles.subtitle}>
                Quart <strong>{shiftId}</strong> · envoyées au même instant
              </p>
            </div>
            <button ref={closeButton} className={styles.close} onClick={close} aria-label="Fermer">
              ✕
            </button>
          </header>

          <p className={`${styles.verdict} ${v.className}`}>
            <span aria-hidden="true">{v.icon}</span> {v.text}
          </p>

          <div className={styles.columns}>
            {results.map(({ label, agentId, result }, i) => {
              const error = (result.data as { error?: string } | null)?.error
              return (
                <section
                  key={label}
                  className={styles.column}
                  style={{ '--tone': tone(result.status), animationDelay: `${150 + i * 150}ms` } as CSSProperties}
                  aria-label={`Réponse ${label}`}
                >
                  <header className={styles.columnHeader}>
                    <span className={styles.label}>{label}</span>
                    <span className={styles.agent}>
                      {agentName(agentId)} <code>{agentId}</code>
                    </span>
                  </header>

                  <div className={styles.statusRow}>
                    <span className={styles.status}>
                      <span className={styles.dot} /> {result.status} {result.statusText}
                    </span>
                    <span className={styles.duration}>{result.durationMs} ms</span>
                  </div>

                  <p className={styles.message}>
                    {result.ok ? '✅ Affectation créée et enregistrée.' : `❌ ${error ?? 'Refusée'}`}
                  </p>

                  <JsonView value={result.data} />
                </section>
              )
            })}
          </div>

          <footer className={styles.footer}>
            <button className="btn btn-primary" onClick={close}>
              Fermer
            </button>
          </footer>
        </>
      )}
    </ModalShell>
  )
}
