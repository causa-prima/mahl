import { vi } from 'vitest'
import { http, HttpResponse } from 'msw'
import { server } from '../mocks/server'

type Summary = { readonly id: string; readonly title: string }

type Options = Readonly<{
  planned?: readonly Summary[]
  putGate?: Promise<void>
  deleteGate?: Promise<void>
}>

// Zustandsbehafteter Fake-Server für /api/planned-recipes (ADR-S153-1: idempotentes PUT/DELETE auf die Rezept-ID, 204).
// Er sortiert nicht: Die Reihenfolge der Vormerkungen ist Serversache (ADR-S142-1). GET liefert deshalb die
// Vormerkungen in der Reihenfolge des übergebenen `catalog` – das Given übergibt ihn in Server-Reihenfolge.
// `put`/`deleted` zählen die Schreibaufrufe als Rezept-ID beim Eintreffen; `putDeleteFinished` erhält bei jedem PUT
// zusätzlich, ob das DELETE desselben Rezepts zu diesem Zeitpunkt schon abgeschlossen war. `putGate`/`deleteGate`:
// die Antwort (und die Änderung des Serverzustands) kommt erst, wenn das Tor aufgeht. `planElsewhere` merkt vor,
// ohne dass der Client es erfährt (anderes Gerät).
export function plannedRecipesServer(catalog: readonly Summary[], options: Options = {}) {
  let planned: readonly string[] = (options.planned ?? []).map((r) => r.id)
  let finishedDeletes: readonly string[] = []
  const put = vi.fn<(id: string) => void>()
  const deleted = vi.fn<(id: string) => void>()
  const putDeleteFinished = vi.fn<(id: string, deleteFinished: boolean) => void>()
  server.use(
    http.get('/api/planned-recipes', () => HttpResponse.json(catalog.filter((r) => planned.includes(r.id)))),
    http.put('/api/planned-recipes/:id', async ({ params }) => {
      const id = String(params.id)
      put(id)
      putDeleteFinished(id, finishedDeletes.includes(id))
      await options.putGate
      planned = [...planned.filter((p) => p !== id), id]
      return new HttpResponse(null, { status: 204 })
    }),
    http.delete('/api/planned-recipes/:id', async ({ params }) => {
      const id = String(params.id)
      deleted(id)
      await options.deleteGate
      planned = planned.filter((p) => p !== id)
      finishedDeletes = [...finishedDeletes, id]
      return new HttpResponse(null, { status: 204 })
    }),
  )
  return {
    put,
    deleted,
    putDeleteFinished,
    planElsewhere: (recipe: Summary) => {
      planned = [...planned.filter((p) => p !== recipe.id), recipe.id]
    },
  }
}
