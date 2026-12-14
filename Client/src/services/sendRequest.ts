import { errAsync, okAsync, ResultAsync } from 'neverthrow'
import { toUnexpectedError } from '../types/apiError'
import type { ApiError } from '../types/apiError'

// Die eine Quelle für den Header eines JSON-Bodys; der Server bindet den Body nur mit diesem Content-Type.
export const jsonHeaders = { 'Content-Type': 'application/json' } as const

// Sendet einen Request. Jede Nicht-2xx-Antwort ist ein Fehler: der Zustand ändert sich dann nicht.
export function sendRequest(method: 'PUT' | 'DELETE' | 'POST', url: string, init: RequestInit = {}): ResultAsync<Response, ApiError> {
  return ResultAsync.fromPromise(fetch(url, { ...init, method }), toUnexpectedError).andThen((response) =>
    response.ok
      ? okAsync<Response, ApiError>(response)
      : errAsync<Response, ApiError>({ kind: 'Unexpected', message: `${method} ${url} fehlgeschlagen: ${String(response.status)}` }),
  )
}
