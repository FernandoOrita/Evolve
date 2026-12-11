import { request, send } from './http.ts'

export interface AvailableAgent {
  id: string
  name: string
}

export interface Assignment {
  id: string
  shiftId: string
  agentId: string
}

export function availableAgentsUrl(shiftId: string, cursor?: string | null): string {
  const base = `/api/shifts/${encodeURIComponent(shiftId)}/available-agents`
  return cursor ? `${base}?cursor=${encodeURIComponent(cursor)}` : base
}

export function assignmentsUrl(shiftId: string): string {
  return `/api/shifts/${encodeURIComponent(shiftId)}/assignments`
}

/** GET /api/shifts/{id}/available-agents (paginé : 100 par page, suite via `cursor`) */
export function fetchAvailableAgents(shiftId: string, cursor?: string | null) {
  return request<AvailableAgent[]>('GET', availableAgentsUrl(shiftId, cursor))
}

/** POST /api/shifts/{id}/assignments  { agentId } → 201 + l'affectation créée. Lève HttpError sinon. */
export function bookAgent(shiftId: string, agentId: string) {
  return request<Assignment>('POST', assignmentsUrl(shiftId), { agentId })
}

/** Même appel, mais retourne la réponse quel que soit le statut (test des requêtes simultanées). */
export function bookAgentRaw(shiftId: string, agentId: string) {
  return send<Assignment | { error: string }>('POST', assignmentsUrl(shiftId), { agentId })
}
