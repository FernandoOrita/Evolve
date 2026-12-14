import type { CSSProperties } from 'react'
import { STORAGE_STYLES } from '../data/storageTypes.ts'
import { useStorage } from '../hooks/storageContext.ts'
import styles from './StorageBadge.module.css'

/** Pastille de l'en-tête : quel stockage le backend utilise (JSON ou base de données). */
export default function StorageBadge() {
  const status = useStorage()

  if (status.state === 'loading') {
    return <span className={`${styles.badge} ${styles.loading}`}>Stockage…</span>
  }

  if (status.state === 'offline') {
    return (
      <span className={`${styles.badge} ${styles.offline}`} title={status.message}>
        <span className={styles.dot} /> API hors ligne
      </span>
    )
  }

  const { info } = status
  const look = STORAGE_STYLES[info.type] ?? { icon: '💾', color: '#a3abd1', kind: 'Stockage' }

  return (
    <span
      className={styles.badge}
      style={{ '--tone': look.color } as CSSProperties}
      title={`${look.kind} · ${info.location}\nAtomicité : ${info.atomicity}`}
      aria-label={`Stockage : ${info.label}${info.tenant ? `, tenant ${info.tenant}` : ''}`}
    >
      <span className={styles.dot} />
      <span className={styles.icon} aria-hidden="true">
        {look.icon}
      </span>
      <span className={styles.kind}>{look.kind}</span>
      <strong>{info.label}</strong>
      {info.tenant && <span className={styles.tenant}>Tenant {info.tenant}</span>}
    </span>
  )
}
