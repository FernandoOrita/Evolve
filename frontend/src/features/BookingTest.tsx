import { useState } from 'react'
import { assignmentsUrl, bookAgent, type Assignment } from '../api/shiftsApi.ts'
import ApiCallBar from '../components/ApiCallBar.tsx'
import OptionPicker, { type PickerOption } from '../components/OptionPicker.tsx'
import ResponseModal from '../components/ResponseModal.tsx'
import { AssignmentCard } from '../components/ResultCards.tsx'
import { AGENT_CASES, agentName, SHIFT_CASES } from '../data/testCases.ts'
import { useApiCall } from '../hooks/useApiCall.ts'
import styles from './BookingTest.module.css'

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

/** Test : POST d'une affectation pour l'agent et le quart choisis. */
export default function BookingTest() {
  const [agentId, setAgentId] = useState('agt_3')
  const [shiftId, setShiftId] = useState('shf_2')
  const { loading, result, run, clearResult } = useApiCall<Assignment>()

  return (
    <>
      <div className={styles.columns}>
        <OptionPicker name="book-agent" legend="1. Choisis un agent" options={AGENT_OPTIONS} selected={agentId} onSelect={setAgentId} />
        <OptionPicker name="book-shift" legend="2. Choisis un quart" options={SHIFT_OPTIONS} selected={shiftId} onSelect={setShiftId} />
      </div>

      <ApiCallBar
        method="POST"
        url={assignmentsUrl(shiftId)}
        body={{ agentId }}
        loading={loading}
        label="Réserver l'agent 📌"
        onCall={() => run(() => bookAgent(shiftId, agentId))}
      />

      {result && (
        <ResponseModal
          title="Affectation créée"
          subtitle={<><strong>{agentName(result.data.agentId)}</strong> est réservé(e) sur {result.data.shiftId}</>}
          response={result}
          onClose={clearResult}
        >
          <AssignmentCard assignment={result.data} />
        </ResponseModal>
      )}
    </>
  )
}
