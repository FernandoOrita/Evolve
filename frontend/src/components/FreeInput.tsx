import styles from './FreeInput.module.css'

interface Props {
  label: string
  placeholder: string
  value: string
  onChange: (value: string) => void
}

export default function FreeInput({ label, placeholder, value, onChange }: Props) {
  return (
    <label className={styles.wrap}>
      <span className={styles.label}>{label}</span>
      <input
        className={styles.input}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        spellCheck={false}
        autoComplete="off"
      />
    </label>
  )
}
