import type { ShiftCase } from '../data/testCases.ts'
import styles from './ShiftPicker.module.css'

interface Props {
  cases: ShiftCase[]
  selected: string
  onSelect: (id: string) => void
}

/** Grille de quarts à choisir (boutons radio stylés : accessibles au clavier avec les flèches). */
export default function ShiftPicker({ cases, selected, onSelect }: Props) {
  return (
    <fieldset className={styles.grid}>
      <legend className={styles.legend}>Choisis un quart</legend>
      {cases.map((shift, i) => (
        <label
          key={shift.id}
          className={`${styles.option} ${shift.expected === 'valid' ? styles.valid : styles.invalid}`}
          style={{ animationDelay: `${250 + i * 60}ms` }}
        >
          <input
            type="radio"
            name="shift"
            value={shift.id}
            checked={selected === shift.id}
            onChange={() => onSelect(shift.id)}
          />
          <span className={styles.top}>
            <code className={styles.id}>{shift.id}</code>
            <span className={styles.badge}>{shift.expected === 'valid' ? '200 attendu' : '404 attendu'}</span>
          </span>
          <span className={styles.title}>{shift.title}</span>
          <span className={styles.detail}>{shift.detail}</span>
        </label>
      ))}
    </fieldset>
  )
}
