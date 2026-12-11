import { Link, Outlet } from 'react-router'
import styles from './Layout.module.css'

export default function Layout() {
  return (
    <div className={styles.shell}>
      {/* Fond animé : trois halos flous qui dérivent lentement */}
      <div className={styles.backdrop} aria-hidden="true">
        <span className={`${styles.blob} ${styles.blobViolet}`} />
        <span className={`${styles.blob} ${styles.blobCyan}`} />
        <span className={`${styles.blob} ${styles.blobPink}`} />
        <div className={styles.grid} />
      </div>

      <header className={styles.header}>
        <Link to="/" className={styles.brand}>
          <span className={styles.logo}>E</span>
          <span>
            Evolve <span className={styles.brandSub}>· Banc d'essai API</span>
          </span>
        </Link>
        <span className={styles.env}>
          <span className={styles.liveDot} /> localhost:5000
        </span>
      </header>

      <main className={styles.main}>
        <Outlet />
      </main>

      <footer className={styles.footer}>Flask + React · Planification des agents</footer>
    </div>
  )
}
