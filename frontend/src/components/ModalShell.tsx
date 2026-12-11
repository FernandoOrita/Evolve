import { useEffect, useRef, useState, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import styles from './ModalShell.module.css'

interface Props {
  labelledBy: string
  onClose: () => void
  /** Modale large (deux colonnes) */
  wide?: boolean
  /** Le contenu reçoit `close` : ferme avec l'animation de sortie */
  children: (close: () => void) => ReactNode
}

/** Cadre commun des modales : fond flouté, animations d'entrée/sortie, Échap, clic à l'extérieur. */
export default function ModalShell({ labelledBy, onClose, wide = false, children }: Props) {
  const [closing, setClosing] = useState(false)
  const close = () => setClosing(true)

  // Sécurité : si l'animation de sortie ne se termine pas (CSS non chargé, animation absente…),
  // on ferme quand même. onClose n'est appelé qu'une fois (le parent démonte alors la modale).
  const closed = useRef(false)
  const finish = () => {
    if (closed.current) return
    closed.current = true
    onClose()
  }
  useEffect(() => {
    if (!closing) return
    const timer = setTimeout(finish, 300)
    return () => clearTimeout(timer)
  })

  useEffect(() => {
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

  return createPortal(
    <div
      className={`${styles.overlay} ${closing ? styles.overlayClosing : ''}`}
      onClick={close}
      onAnimationEnd={(e) => {
        // on prévient le parent quand l'animation de sortie du fond est finie
        if (closing && e.target === e.currentTarget) finish()
      }}
    >
      <div
        className={`${styles.panel} ${wide ? styles.wide : ''} ${closing ? styles.panelClosing : ''}`}
        role="dialog"
        aria-modal="true"
        aria-labelledby={labelledBy}
        onClick={(e) => e.stopPropagation()}
      >
        <div className={styles.glow} aria-hidden="true" />
        {children(close)}
      </div>
    </div>,
    document.body,
  )
}
