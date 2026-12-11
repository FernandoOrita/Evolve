import { useState } from 'react'
import { assignmentsUrl, bookAgentRaw } from '../api/shiftsApi.ts'
import DualResponseModal, { type RaceResult } from '../components/DualResponseModal.tsx'
import OptionPicker, { type PickerOption } from '../components/OptionPicker.tsx'
import { AGENT_CASES, SHIFT_CASES } from '../data/testCases.ts'
import styles from './ConcurrentBookingTest.module.css'

const AGENT_OPTIONS: PickerOption[] = AGENT_CASES.map((a) => ({
  id: a.id,
  title: a.name,
  detail: a.detail,
  badge: a.exists ? 'existe' : 'inexistant',
  tone: a.exists ? 'good' : 'bad',
}))

const SHIFT_OPTIONS: PickerOption[] = SHIFT_CASES.map((s) => ({
  id: s.id,
  title: s.title,
  detail: s.detail,
  badge: s.exists ? 'existe' : 'inexistant',
  tone: s.exists ? 'good' : 'bad',
}))

/**
 * Test d'atomicité : DEUX POST lancés au même instant (Promise.all).
 * Sur la dernière place d'un quart, une seule doit réussir ; l'autre reçoit 409.
 * Les deux réponses (succès ou erreur) s'affichent côte à côte, sans redirection.
 */
export default function ConcurrentBookingTest() {
  const [shiftId, setShiftId] = useState('shf_2')
  const [agentA, setAgentA] = useState('agt_3')
  const [agentB, setAgentB] = useState('agt_3')
  const [loading, setLoading] = useState(false)
  const [results, setResults] = useState<[RaceResult, RaceResult] | null>(null)

  async function race() {
    setLoading(true)
    try {
      // Les deux fetch partent ensemble ; on attend les deux réponses, quelles qu'elles soient
      const [a, b] = await Promise.all([bookAgentRaw(shiftId, agentA), bookAgentRaw(shiftId, agentB)])
      setResults([
        { label: 'Requête A', agentId: agentA, result: a },
        { label: 'Requête B', agentId: agentB, result: b },
      ])
    } finally {
      setLoading(false)
    }
  }

  return (
    <>
      <OptionPicker name="race-shift" legend="1. Le quart visé par les deux requêtes" options={SHIFT_OPTIONS} selected={shiftId} onSelect={setShiftId} />

      <div className={styles.columns}>
        <OptionPicker name="race-agent-a" legend="2. Agent de la requête A" options={AGENT_OPTIONS} selected={agentA} onSelect={setAgentA} />
        <OptionPicker name="race-agent-b" legend="3. Agent de la requête B" options={AGENT_OPTIONS} selected={agentB} onSelect={setAgentB} />
      </div>

      <div className={styles.bar}>
        <div className={styles.requests}>
          {[
            ['A', agentA],
            ['B', agentB],
          ].map(([label, agent]) => (
            <div key={label} className={styles.request}>
              <span className={styles.tag}>{label}</span>
              <span className={styles.method}>POST</span>
              <code className={styles.url}>{assignmentsUrl(shiftId)}</code>
              <code className={styles.body}>{JSON.stringify({ agentId: agent })}</code>
            </div>
          ))}
        </div>
        <button className="btn btn-primary" disabled={loading} onClick={race}>
          {loading ? (
            <>
              <span className="spinner" aria-hidden="true" /> Envoi…
            </>
          ) : (
            'Lancer les deux en même temps ⚔️'
          )}
        </button>
      </div>

      {results && <DualResponseModal shiftId={shiftId} results={results} onClose={() => setResults(null)} />}
    </>
  )
}
