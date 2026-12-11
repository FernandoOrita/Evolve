import styles from './OptionPicker.module.css'

export interface PickerOption {
  id: string
  title: string
  detail: string
  badge: string
  tone: 'good' | 'bad'
}

interface Props {
  /** Nom du groupe de boutons radio (unique par groupe dans la page) */
  name: string
  legend: string
  options: PickerOption[]
  selected: string
  onSelect: (id: string) => void
}

/** Grille de choix (boutons radio stylés : accessibles au clavier avec les flèches). */
export default function OptionPicker({ name, legend, options, selected, onSelect }: Props) {
  return (
    <fieldset className={styles.grid}>
      <legend className={styles.legend}>{legend}</legend>
      {options.map((option, i) => (
        <label
          key={option.id}
          className={`${styles.option} ${option.tone === 'good' ? styles.good : styles.bad}`}
          style={{ animationDelay: `${250 + i * 60}ms` }}
        >
          <input
            type="radio"
            name={name}
            value={option.id}
            checked={selected === option.id}
            onChange={() => onSelect(option.id)}
          />
          <span className={styles.top}>
            <code className={styles.id}>{option.id}</code>
            <span className={styles.badge}>{option.badge}</span>
          </span>
          <span className={styles.title}>{option.title}</span>
          <span className={styles.detail}>{option.detail}</span>
        </label>
      ))}
    </fieldset>
  )
}
