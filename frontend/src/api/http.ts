export type HttpMethod = 'GET' | 'POST'

/** Réponse HTTP, réussie ou non, avec ce qu'il faut pour l'afficher. */
export interface ApiResult<T> {
  ok: boolean
  method: HttpMethod
  url: string
  /** 0 si l'API n'a pas pu être jointe */
  status: number
  statusText: string
  durationMs: number
  data: T
  /** En-tête X-Next-Cursor (pagination), s'il est présent */
  nextCursor: string | null
}

/** Réponse réussie (2xx) : `data` est du type attendu. */
export type ApiResponse<T> = ApiResult<T> & { ok: true }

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

export const STATUS_TEXT: Record<number, string> = {
  0: 'Injoignable',
  200: 'OK',
  201: 'Created',
  400: 'Bad Request',
  404: 'Not Found',
  405: 'Method Not Allowed',
  409: 'Conflict',
  422: 'Unprocessable Entity',
  500: 'Internal Server Error',
  502: 'Bad Gateway',
  503: 'Service Unavailable',
}

/** Envoie la requête et retourne TOUJOURS un résultat (même en erreur) : utile pour afficher les statuts. */
export async function send<T = unknown>(method: HttpMethod, url: string, body?: unknown): Promise<ApiResult<T>> {
  const started = performance.now()
  const elapsed = () => Math.round(performance.now() - started)

  let response: Response
  try {
    response = await fetch(url, {
      method,
      headers: { Accept: 'application/json', ...(body !== undefined && { 'Content-Type': 'application/json' }) },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch {
    const data = { error: "Impossible de joindre l'API. Le backend Flask est-il démarré ?" } as T
    return { ok: false, method, url, status: 0, statusText: STATUS_TEXT[0]!, durationMs: elapsed(), data, nextCursor: null }
  }

  // Flask répond toujours en JSON ; sinon (ex. proxy quand Flask est arrêté) data = null
  const data = (await response.json().catch(() => null)) as T
  return {
    ok: response.ok,
    method,
    url,
    status: response.status,
    statusText: STATUS_TEXT[response.status] ?? response.statusText,
    durationMs: elapsed(),
    data,
    nextCursor: response.headers.get('X-Next-Cursor'),
  }
}

/** Comme send, mais lève HttpError si la réponse n'est pas 2xx (utilisé pour rediriger vers les pages d'erreur). */
export async function request<T>(method: HttpMethod, url: string, body?: unknown): Promise<ApiResponse<T>> {
  const result = await send<T>(method, url, body)
  if (!result.ok) {
    const message =
      (result.data as { error?: string } | null)?.error ??
      (result.status >= 500 || result.status === 0
        ? 'Le backend Flask ne répond pas : est-il démarré sur le port 5000 ?'
        : `Réponse HTTP ${result.status}`)
    throw new HttpError(result.status === 0 ? 503 : result.status, message, method, url)
  }
  return result as ApiResponse<T>
}
