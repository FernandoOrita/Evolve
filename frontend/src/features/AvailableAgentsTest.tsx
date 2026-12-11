import { useState } from 'react'
import { availableAgentsUrl, fetchAvailableAgents, type AvailableAgent } from '../api/shiftsApi.ts'
import ApiCallBar from '../components/ApiCallBar.tsx'
import FreeInput from '../components/FreeInput.tsx'
import OptionPicker, { type PickerOption } from '../components/OptionPicker.tsx'
import ResponseModal from '../components/ResponseModal.tsx'
import { AgentCards } from '../components/ResultCards.tsx'
import { SHIFT_CASES } from '../data/testCases.ts'
import { useApiCall } from '../hooks/useApiCall.ts'
import styles from './AvailableAgentsTest.module.css'

const OPTIONS: PickerOption[] = SHIFT_CASES.map((s) => ({
  id: s.id,
  title: s.title,
  detail: s.detail,
  badge: s.exists ? '200 attendu' : '404 attendu',
  tone: s.exists ? 'good' : 'bad',
}))

function plural(n: number) {
  return n === 0 ? 'aucun agent disponible' : `${n} agent${n > 1 ? 's' : ''} disponible${n > 1 ? 's' : ''}`
}

/** Test : GET des agents disponibles pour un quart choisi dans la liste (ou saisi librement). */
export default function AvailableAgentsTest({ freeInput = false }: { freeInput?: boolean }) {
  const [shiftId, setShiftId] = useState(freeInput ? '' : SHIFT_CASES[0]!.id)
  const { loading, result, setResult, run, clearResult } = useApiCall<AvailableAgent[]>()
  const [loadingMore, setLoadingMore] = useState(false)
  const id = shiftId.trim()

  /** Page suivante (curseur X-Next-Cursor) : les agents sont ajoutés à la liste déjà affichée. */
  async function loadMore() {
    if (!result?.nextCursor) return
    setLoadingMore(true)
    try {
      const next = await fetchAvailableAgents(id, result.nextCursor)
      setResult({ ...next, data: [...result.data, ...next.data] })
    } finally {
      setLoadingMore(false)
    }
  }

  return (
    <>
      {freeInput ? (
        <FreeInput label="Identifiant du quart" placeholder="ex. shf_2" value={shiftId} onChange={setShiftId} />
      ) : (
        <OptionPicker name="get-shift" legend="Choisis un quart" options={OPTIONS} selected={shiftId} onSelect={setShiftId} />
      )}

      <ApiCallBar
        method="GET"
        url={id ? availableAgentsUrl(id) : '/api/shifts/{id}/available-agents'}
        disabled={!id}
        loading={loading}
        label="Appeler l'API ⚡"
        onCall={() => run(() => fetchAvailableAgents(id))}
      />

      {result && (
        <ResponseModal
          title="Réponse reçue"
          subtitle={<>Quart <strong>{id}</strong> · {plural(result.data.length)}</>}
          response={result}
          onClose={clearResult}
        >
          <AgentCards agents={result.data} />
          {result.nextCursor && (
            <button className={`btn btn-ghost ${styles.more}`} onClick={loadMore} disabled={loadingMore}>
              {loadingMore ? <span className="spinner" aria-hidden="true" /> : '↓'} Page suivante (après {result.nextCursor})
            </button>
          )}
        </ResponseModal>
      )}
    </>
  )
}

