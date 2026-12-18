import type { APIRequestContext } from '@playwright/test'
import { E2E_API_BASE, expect } from '../fixtures'

// ADR-S112-3: Ein Serverfehler wird real ausgelöst, nicht als Antwort gefälscht. Der E2E-only-Endpoint stellt
// ihn out-of-band scharf; der nächste Request mit dieser Methode und diesem Pfad wirft dann in der echten
// Pipeline des Servers. Die Seite wird ganz normal bedient.
// Ein einmaliger Fehler genügt: Der GET-Pfad des Clients macht aus jedem Fehler ein Err und endet für React Query
// regulär (conditionalGet.ts, useResultQuery.ts) – einen automatischen zweiten Versuch, der den Fehler heilen
// könnte, gibt es deshalb nicht.
export async function armServerFaultViaApi(
  request: Readonly<APIRequestContext>,
  method: string,
  path: string,
): Promise<void> {
  const response = await request.post(`${E2E_API_BASE}/api/test/fault`, { data: { method, path } })
  expect(response.status(), 'Fault-Endpoint muss in der E2E-Umgebung 204 liefern').toBe(204)
}
