import { request } from './http.ts'

export interface AvailableAgent {
  id: string
  name: string
}

export interface Assignment {
  id: string
  shiftId: string
  agentId: string
}

export function availableAgentsUrl(shiftId: string): string {
  return `/api/shifts/${encodeURIComponent(shiftId)}/available-agents`
}

export function assignmentsUrl(shiftId: string): string {
  return `/api/shifts/${encodeURIComponent(shiftId)}/assignments`
}

/** GET /api/shifts/{id}/available-agents */
export function fetchAvailableAgents(shiftId: string) {
  return request<AvailableAgent[]>('GET', availableAgentsUrl(shiftId))
}

/** POST /api/shifts/{id}/assignments  { agentId } → 201 + l'affectation créée */
export function bookAgent(shiftId: string, agentId: string) {
  return request<Assignment>('POST', assignmentsUrl(shiftId), { agentId })
}
