export interface AvailableAgent {
  id: string
  name: string
}

export interface ApiSuccess {
  kind: 'success'
  status: number
  url: string
  durationMs: number
  data: AvailableAgent[]
}

export interface ApiNotFound {
  kind: 'not-found'
  status: 404
  url: string
  message: string
}

export type AvailableAgentsResult = ApiSuccess | ApiNotFound

/** Erreur « technique » : backend arrêté, réponse 5xx, JSON illisible… */
export class ApiError extends Error {}

export function availableAgentsUrl(shiftId: string): string {
  return `/api/shifts/${encodeURIComponent(shiftId)}/available-agents`
}

/** GET /api/shifts/{id}/available-agents. Un 404 est un résultat attendu, pas une exception. */
export async function fetchAvailableAgents(shiftId: string): Promise<AvailableAgentsResult> {
  const url = availableAgentsUrl(shiftId)
  const started = performance.now()

  let response: Response
  try {
    response = await fetch(url, { headers: { Accept: 'application/json' } })
  } catch {
    throw new ApiError("Impossible de joindre l'API. Le backend Flask est-il démarré (python app.py) ?")
  }

  if (response.status === 404) {
    const body = (await response.json().catch(() => null)) as { error?: string } | null
    return { kind: 'not-found', status: 404, url, message: body?.error ?? 'Ressource introuvable' }
  }

  if (!response.ok) {
    // Quand Flask est arrêté, le proxy de Vite répond 500/502 : on donne un message utile.
    throw new ApiError(
      response.status >= 500
        ? `Erreur ${response.status} : le backend Flask est-il démarré sur le port 5000 ?`
        : `Réponse inattendue : HTTP ${response.status}`,
    )
  }

  const data = (await response.json()) as AvailableAgent[]
  return { kind: 'success', status: response.status, url, durationMs: Math.round(performance.now() - started), data }
}
