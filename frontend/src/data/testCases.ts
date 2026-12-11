/** Données des scénarios : les ids existants de data.json + des ids qui n'existent pas. */

export interface ShiftCase {
  id: string
  title: string
  detail: string
  exists: boolean
}

export interface AgentCase {
  id: string
  name: string
  detail: string
  exists: boolean
}

export const SHIFT_CASES: ShiftCase[] = [
  { id: 'shf_1', title: 'Warehouse 3, Dorval', detail: '22:00 → 06:00 · GUARD_LICENSE · 2 places', exists: true },
  { id: 'shf_2', title: 'Bell Centre, Montréal', detail: '23:00 → 03:00 · GUARD_LICENSE + CROWD_CONTROL · 1 place', exists: true },
  { id: 'shf_3', title: 'Quart inexistant', detail: 'Absent de data.json', exists: false },
  { id: 'SHF_1', title: 'Mauvaise casse', detail: 'Les ids sont sensibles à la casse', exists: false },
  { id: 'shf_999', title: 'Id hors limites', detail: 'Aucun quart ne porte ce numéro', exists: false },
  { id: 'quart-42', title: 'Format inattendu', detail: 'Ne suit pas le format shf_N', exists: false },
]

export const AGENT_CASES: AgentCase[] = [
  { id: 'agt_1', name: 'Jordan Reyes', detail: 'GUARD_LICENSE, FIRST_AID · déjà sur shf_1', exists: true },
  { id: 'agt_2', name: 'Priya Nadeau', detail: 'GUARD_LICENSE expirée le 2026-08-31', exists: true },
  { id: 'agt_3', name: 'Marc Tremblay', detail: 'GUARD_LICENSE + CROWD_CONTROL', exists: true },
  { id: 'agt_99', name: 'Agent inexistant', detail: 'Absent de data.json', exists: false },
  { id: 'AGT_3', name: 'Mauvaise casse', detail: 'Les ids sont sensibles à la casse', exists: false },
]

export const shiftTitle = (id: string) => SHIFT_CASES.find((s) => s.id === id)?.title ?? id
export const agentName = (id: string) => AGENT_CASES.find((a) => a.id === id)?.name ?? id
