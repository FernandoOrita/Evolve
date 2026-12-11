import type { CSSProperties, ReactNode } from 'react'
import styles from './TestCard.module.css'

interface Props {
  index: number
  title: string
  description: ReactNode
  tag: string
  accent: string
  children: ReactNode
}

/** Carte d'un scénario de test : numéro, titre, description, puis le contenu propre au test. */
export default function TestCard({ index, title, description, tag, accent, children }: Props) {
  return (
    <article
      className={styles.card}
      style={{ '--accent': accent, animationDelay: `${index * 120}ms` } as CSSProperties}
    >
      <header className={styles.header}>
        <span className={styles.number}>{String(index).padStart(2, '0')}</span>
        <div className={styles.titles}>
          <h2>{title}</h2>
          <p>{description}</p>
        </div>
        <span className={styles.tag}>{tag}</span>
      </header>
      {children}
    </article>
  )
}
