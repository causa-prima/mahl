import type { APIRequestContext } from '@playwright/test'
import { E2E_API_BASE, expect } from '../fixtures'

// Übernimmt die Zutaten der vorgemerkten Rezepte direkt über den API-Port (ADR-S154-3: POST /generate, 204) – für
// die Vorbedingung „die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen“.
export async function generateShoppingListViaApi(request: Readonly<APIRequestContext>): Promise<void> {
  const response = await request.post(`${E2E_API_BASE}/api/shopping-list/generate`)
  expect(response.status(), 'Übernehmen über die API muss gelingen (204)').toBe(204)
}

// Die Zutat-IDs der genannten Einträge, wie die Einkaufsliste sie über die API liefert (ADR-S166-1) – Adresse des
// Abhakens. Jeder Name muss auf der Liste stehen.
export async function shoppingListIdsViaApi(request: Readonly<APIRequestContext>, ...names: readonly string[]): Promise<readonly string[]> {
  const listResponse = await request.get(`${E2E_API_BASE}/api/shopping-list`)
  expect(listResponse.status(), 'Einkaufsliste über die API muss sich laden lassen (200)').toBe(200)
  const items = await listResponse.json() as readonly { readonly ingredientId: string; readonly name: string }[]
  return names.map((name) => {
    const item = items.find((candidate) => candidate.name === name)
    expect(item, `"${name}" muss auf der Einkaufsliste stehen`).toBeDefined()
    return item?.ingredientId ?? ''
  })
}

// „auf der Einkaufsliste sind nacheinander "X" und "Y" abgehakt“ – direkt über den API-Port (ADR-S166-1: PUT auf die
// Zutat-ID mit dem Tipp-Zeitpunkt, 204). Der Step-Hinweis in features/shopping-lists-us-303.feature verlangt streng
// aufsteigende Zeitpunkte, alle vor späteren Klicks im Browser: je Name eine Millisekunde, endend vor dem Aufruf.
// Der Server antwortet auch bei unbekannter Zutat mit 204 – deshalb sucht der Helfer jeden Namen vorher auf der Liste.
export async function checkItemsViaApi(request: Readonly<APIRequestContext>, ...names: readonly string[]): Promise<void> {
  const ids = await shoppingListIdsViaApi(request, ...names)
  const firstTap = Date.now() - names.length
  // Nacheinander, nicht parallel: Die Reihenfolge der Anfragen folgt der der Zeitpunkte.
  await ids.reduce(async (previous, id, index) => {
    await previous
    const response = await request.put(`${E2E_API_BASE}/api/shopping-list/items/${id}/check`, {
      data: { tappedAt: new Date(firstTap + index).toISOString() },
    })
    expect(response.status(), `Abhaken von "${names[index]}" über die API muss gelingen (204)`).toBe(204)
  }, Promise.resolve())
}
