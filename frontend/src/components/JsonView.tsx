import type { ReactNode } from 'react'
import styles from './JsonView.module.css'

// Une seule regex reconnaît chaque jeton JSON : clé ("..." suivi de :), chaîne, booléen/null, nombre.
const TOKEN = /("(?:\\.|[^"\\])*")(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g

/** Affiche une valeur en JSON indenté, avec coloration syntaxique (sans dangerouslySetInnerHTML). */
export default function JsonView({ value }: { value: unknown }) {
  const text = JSON.stringify(value, null, 2)
  const nodes: ReactNode[] = []
  let last = 0

  for (const match of text.matchAll(TOKEN)) {
    const index = match.index
    if (index > last) nodes.push(text.slice(last, index))

    const [token, str, colon, keyword] = match
    if (str !== undefined && colon !== undefined) {
      nodes.push(<span key={index} className={styles.key}>{str}</span>, colon)
    } else if (str !== undefined) {
      nodes.push(<span key={index} className={styles.string}>{str}</span>)
    } else if (keyword !== undefined) {
      nodes.push(<span key={index} className={styles.keyword}>{token}</span>)
    } else {
      nodes.push(<span key={index} className={styles.number}>{token}</span>)
    }
    last = index + token.length
  }
  nodes.push(text.slice(last))

  return (
    <pre className={styles.pre}>
      <code>{nodes}</code>
    </pre>
  )
}
