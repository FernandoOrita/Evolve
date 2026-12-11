export type HttpMethod = 'GET' | 'POST'

/** Réponse HTTP réussie (2xx), avec ce qu'il faut pour l'afficher dans la modale. */
export interface ApiResponse<T> {
  method: HttpMethod
  url: string
  status: number
  statusText: string
  durationMs: number
  data: T
}

/** Réponse en erreur (4xx/5xx) ou API injoignable (503). */
export class HttpError extends Error {
  readonly status: number
  readonly method: HttpMethod
  readonly url: string

  constructor(status: number, message: string, method: HttpMethod, url: string) {
    super(message)
    this.status = status
    this.method = method
    this.url = url
  }
}

const STATUS_TEXT: Record<number, string> = { 200: 'OK', 201: 'Created' }

export async function request<T>(method: HttpMethod, url: string, body?: unknown): Promise<ApiResponse<T>> {
  const started = performance.now()

  let response: Response
  try {
    response = await fetch(url, {
      method,
      headers: { Accept: 'application/json', ...(body !== undefined && { 'Content-Type': 'application/json' }) },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new HttpError(503, "Impossible de joindre l'API. Le backend Flask est-il démarré (python app.py) ?", method, url)
  }

  // Flask répond toujours en JSON ; si ce n'est pas le cas (ex. proxy Vite quand Flask est arrêté), payload = null
  const payload: unknown = await response.json().catch(() => null)

  if (!response.ok) {
    const message =
      (payload as { error?: string } | null)?.error ??
      (response.status >= 500
        ? 'Le backend Flask ne répond pas : est-il démarré sur le port 5000 ?'
        : `Réponse HTTP ${response.status}`)
    throw new HttpError(response.status, message, method, url)
  }

  return {
    method,
    url,
    status: response.status,
    statusText: STATUS_TEXT[response.status] ?? response.statusText,
    durationMs: Math.round(performance.now() - started),
    data: payload as T,
  }
}
