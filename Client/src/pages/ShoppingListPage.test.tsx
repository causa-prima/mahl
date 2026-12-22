import { afterEach, describe, it, expect, vi } from 'vitest'
import { act, cleanup, fireEvent, screen, waitFor, within } from '@testing-library/react'
import type { QueryClient } from '@tanstack/react-query'
import { http, HttpResponse } from 'msw'
import { server } from '../mocks/server'
import { renderApp } from '../test/renderApp'
import { aShoppingListItem, ingredientIdOf, listedItems } from '../test/shoppingListItems'
import { nbsp } from '../test/nbsp'
import { gate } from '../test/gate'

const hint = 'Die Einkaufsliste ist leer.'
const linkName = 'Zu den vorgemerkten Rezepten'
const eierId = ingredientIdOf('Eier')
const mehlId = ingredientIdOf('Mehl')
const salzId = ingredientIdOf('Salz')

// @US-201-happy-path
describe('Einkaufsliste-Seite', () => {
  // Szenario: Eine noch nie gefüllte Einkaufsliste zeigt einen Hinweis
  it('US201_HappyPath_ShoppingListPage_NeverFilled_ShowsHintAndLinkToPlannedRecipes', async () => {
    // Given: die Einkaufsliste ist leer
    const requested = vi.fn()
    server.use(http.get('/api/shopping-list', () => {
      requested()
      return HttpResponse.json([])
    }))

    // When: ich zur Einkaufsliste navigiere
    renderApp('/shopping-list')

    // Then: sehe ich den Hinweis "Die Einkaufsliste ist leer." und den Link "Zu den vorgemerkten Rezepten" – die
    //   Überschrift aus dem freigegebenen UI-Entwurf; der Abruf belegt, dass der Hinweis aus der Antwort des Servers folgt
    expect(await screen.findByText(hint)).toBeInTheDocument()
    expect(requested).toHaveBeenCalled()
    expect(screen.getByRole('heading', { level: 1, name: 'Einkaufsliste' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: linkName })).toHaveAttribute('href', '/planned')
  })

  // Szenario: Eine noch nie gefüllte Einkaufsliste zeigt einen Hinweis
  it('US201_HappyPath_ShoppingListPage_NeverFilled_LinkLeadsToPlannedPage', async () => {
    // Given: das Rezept "Pfannkuchen" ist vorgemerkt, die Einkaufsliste ist leer
    server.use(
      http.get('/api/shopping-list', () => HttpResponse.json([])),
      http.get('/api/planned-recipes', () => HttpResponse.json([{ id: '3f2b8c1e-0000-4000-8000-000000000501', title: 'Pfannkuchen' }])),
    )
    renderApp('/shopping-list')

    // When: ich auf "Zu den vorgemerkten Rezepten" klicke
    fireEvent.click(await screen.findByRole('link', { name: linkName }))

    // Then: die Vorgemerkt-Seite zeigt genau das Rezept "Pfannkuchen"
    expect(await screen.findByRole('heading', { level: 1, name: 'Vorgemerkt' })).toBeInTheDocument()
    const items = await within(await screen.findByRole('list', { name: 'Vorgemerkt' })).findAllByRole('listitem')
    expect(items.map((item) => item.textContent)).toEqual(['Pfannkuchen'])
  })
})

// @US-201-edge-case
describe('Einkaufsliste-Seite: Mengen', () => {
  // Szenario: Zutaten ohne Menge auf der Einkaufsliste
  // Beispiel: Salz | Salz | Salz | –
  it('US201_EdgeCase_ShoppingListPage_ItemWithoutQuantity_ShowsOnlyName', async () => {
    // Given: der Server liefert "Salz" ohne Menge
    server.use(http.get('/api/shopping-list', () => HttpResponse.json([aShoppingListItem({ name: 'Salz' })])))

    // When: ich zur Einkaufsliste navigiere
    renderApp('/shopping-list')

    // Then: die Liste "Einkaufsliste" zeigt genau einen Eintrag, nur mit dem Namen "Salz"
    await screen.findByRole('list', { name: 'Einkaufsliste' })
    expect(listedItems()).toEqual([['Salz']])
    expect(screen.queryByText(hint)).not.toBeInTheDocument()
  })

  // Szenario: Zahl und Einheit einer Menge brechen nicht auseinander
  // Beispiel: die Einkaufsliste
  it('US201_EdgeCase_ShoppingListPage_Quantity_NumberAndUnitSeparatedByNoBreakSpace', async () => {
    // Given: der Server liefert "Mehl" mit 250 g
    server.use(http.get('/api/shopping-list', () => HttpResponse.json([aShoppingListItem({ name: 'Mehl', quantity: 250, unit: 'g' })])))

    // When: ich zur Einkaufsliste navigiere
    renderApp('/shopping-list')

    // Then: zwischen "250" und "g" steht genau ein geschütztes Leerzeichen
    await screen.findByRole('list', { name: 'Einkaufsliste' })
    expect(listedItems()).toEqual([['Mehl', `250${nbsp}g`]])
  })

  // Szenario: Gesamtmengen stehen in deutscher Schreibweise da
  // Beispiel: alle
  it.each([
    { name: 'Milch', quantity: 0.3, unit: 'l', shown: `0,3${nbsp}l` },
    { name: 'Milch', quantity: 0.5, unit: 'l', shown: `0,5${nbsp}l` },
    { name: 'Milch', quantity: 1, unit: 'l', shown: `1${nbsp}l` },
    { name: 'Milch', quantity: 0.375, unit: 'l', shown: `0,375${nbsp}l` },
    { name: 'Mehl', quantity: 11000, unit: 'g', shown: `11000${nbsp}g` },
  ])('US201_EdgeCase_ShoppingListPage_Quantity_ShownGerman_$shown', async ({ name, quantity, unit, shown }) => {
    // Given: der Server liefert die Zutat mit der Gesamtmenge
    server.use(http.get('/api/shopping-list', () => HttpResponse.json([aShoppingListItem({ name, quantity, unit })])))

    // When: ich zur Einkaufsliste navigiere
    renderApp('/shopping-list')

    // Then: die Liste zeigt genau einen Eintrag: den Namen der Zutat und darunter die Menge in deutscher Schreibweise
    await screen.findByRole('list', { name: 'Einkaufsliste' })
    expect(listedItems()).toEqual([[name, shown]])
    expect(screen.queryByText(hint)).not.toBeInTheDocument()
  })
})

const eierItem = aShoppingListItem({ name: 'Eier', quantity: 3, unit: 'Stück' })
const mehlItem = aShoppingListItem({ name: 'Mehl', quantity: 250, unit: 'g' })
const milchItem = aShoppingListItem({ name: 'Milch', quantity: 0.5, unit: 'l' })
const salzItem = aShoppingListItem({ name: 'Salz' })
const pancakeItems = [eierItem, mehlItem, milchItem, salzItem] as const
const threeItems = [eierItem, mehlItem, milchItem] as const
const eier = ['Eier', `3${nbsp}Stück`] as const
const mehl = ['Mehl', `250${nbsp}g`] as const
const milch = ['Milch', `0,5${nbsp}l`] as const
const salz = ['Salz'] as const
const kartoffelnItem = aShoppingListItem({ name: 'Kartoffeln', quantity: 1000, unit: 'g' })
const butterItem = aShoppingListItem({ name: 'Butter', quantity: 100, unit: 'g' })
const kartoffeln = ['Kartoffeln', `1000${nbsp}g`] as const
const butter = ['Butter', `100${nbsp}g`] as const
const mehl550 = ['Mehl', `550${nbsp}g`] as const
type ShoppingListItemFixture = ReturnType<typeof aShoppingListItem>
// Abhaken ("check") oder Zurückholen ("uncheck"): das letzte Segment der Route (ADR-S166-1, ADR-S168-1).
type TapAction = 'check' | 'uncheck'
const isTapAction = (action: string): action is TapAction => action === 'check' || action === 'uncheck'
// Eine Anfrage zum Abhaken oder Zurückholen mit dem Tipp-Zeitpunkt aus dem Body.
type TapRequest = { readonly ingredientId: string; readonly action: TapAction; readonly tappedAt: string }

// Der Stand eines Eintrags beim Server: Unter den beantworteten Anfragen zu ihm gilt die mit dem jüngsten
// Tipp-Zeitpunkt (ADR-S164-1) – abgehakt mit ihrem Zeitpunkt oder offen. Ohne beantwortete Anfrage der Stand der Fixture.
function serverStateOf(item: ShoppingListItemFixture, answered: readonly TapRequest[]) {
  const latest = answered
    .filter((request) => request.ingredientId === item.ingredientId)
    .reduce<TapRequest | undefined>((newest, request) => (
      newest === undefined || Date.parse(request.tappedAt) >= Date.parse(newest.tappedAt) ? request : newest), undefined)
  if (latest === undefined) return item
  return { ...item, checkedAt: latest.action === 'check' ? latest.tappedAt : null }
}

// Der Server liefert die Einträge in dieser Reihenfolge und nimmt Abhaken und Zurückholen mit 204 an, jede andere Aktion
// lehnt er mit 404 ab (wie der echte Server: keine solche Route). Eine Anfrage, die
// er beantwortet hat, prägt jede weitere Liste (serverStateOf); eine, die er noch nicht beantwortet hat, ist ihm
// unbekannt. `answerTap` hält die Antwort auf eine Anfrage zurück, bis das Promise sich erfüllt. Die Abrufe der Liste
// und die Anfragen zum Abhaken (`checks`) und Zurückholen (`unchecks`) stehen zur Prüfung bereit.
function serveShoppingList(
  items: readonly ShoppingListItemFixture[],
  answerTap: (request: TapRequest) => Promise<void> = () => Promise.resolve(),
) {
  const tapRequests = vi.fn<(request: TapRequest) => void>()
  const requestsTo = (action: TapAction) => tapRequests.mock.calls
    .map(([request]) => request)
    .filter((request) => request.action === action)
    .map(({ ingredientId, tappedAt }) => ({ ingredientId, tappedAt }))
  const listRequests = vi.fn()
  const answeredRequests = vi.fn<(request: TapRequest) => void>()
  server.use(
    http.get('/api/shopping-list', () => {
      listRequests()
      const answered = answeredRequests.mock.calls.map(([request]) => request)
      return HttpResponse.json(items.map((item) => serverStateOf(item, answered)))
    }),
    http.put<{ ingredientId: string; action: string }, { tappedAt: string }>('/api/shopping-list/items/:ingredientId/:action', async ({ params, request }) => {
      if (!isTapAction(params.action)) return new HttpResponse(null, { status: 404 })
      const { tappedAt } = await request.json()
      const tapRequest = { ingredientId: params.ingredientId, action: params.action, tappedAt }
      tapRequests(tapRequest)
      await answerTap(tapRequest)
      answeredRequests(tapRequest)
      return new HttpResponse(null, { status: 204 })
    }),
  )
  return { checks: () => requestsTo('check'), unchecks: () => requestsTo('uncheck'), listRequests }
}

const tap = async (name: string) => {
  fireEvent.click(await screen.findByRole('button', { name: new RegExp(`^${name}`) }))
}

// Ein Tipp auf die Kachel in einer bestimmten Liste ("Einkaufsliste" für offene, "Abgehakt" für abgehakte Einträge):
// Wartet, bis die Kachel dort steht – ein zweiter Tipp auf dieselbe Zutat trifft so nicht die Kachel vor dem Wandern.
const tapIn = async (listName: string, name: string) => {
  const list = await screen.findByRole('list', { name: listName })
  fireEvent.click(await within(list).findByRole('button', { name: new RegExp(`^${name}`) }))
}

// Alle Anfragen sind beantwortet und verarbeitet, und kein Abruf läuft: Ein Stand, der jetzt gilt, hängt nicht mehr
// an der Überlagerung ausstehender Tipps. Ob der Client eine Antwort verarbeitet hat, sieht nur React Query
// (isMutating), die Zähler des Fakes sehen nur die Anfrage – darauf warten auch Zwischenstände wie „eine steht aus“.
const settled = async (queryClient: Readonly<QueryClient>) => {
  await waitFor(() => { expect([queryClient.isMutating(), queryClient.isFetching()]).toEqual([0, 0]) })
}

type Tiles = readonly (readonly string[])[]

// Offen und „Abgehakt“ zeigen genau diese Einträge in dieser Reihenfolge.
const expectAreas = (open: Tiles, checked: Tiles) => {
  expect(listedItems()).toEqual(open)
  expect(listedItems('Abgehakt')).toEqual(checked)
}

// Offen zeigt genau diese Einträge in dieser Reihenfolge; der Bereich „Abgehakt“ fehlt samt Überschrift.
const expectOnlyOpen = (open: Tiles) => {
  expect(listedItems()).toEqual(open)
  expect(screen.queryByRole('heading', { name: 'Abgehakt' })).not.toBeInTheDocument()
  expect(screen.queryByRole('list', { name: 'Abgehakt' })).not.toBeInTheDocument()
}

// Der Stand stellt sich ein und gilt noch, wenn alle Antworten verarbeitet sind und kein Abruf mehr läuft – die
// Überlagerung ausstehender Tipps endet, ohne dass eine Kachel springt.
const expectThroughSettling = async (queryClient: Readonly<QueryClient>, expectation: () => void) => {
  await waitFor(expectation)
  await settled(queryClient)
  expectation()
}

const expectNoLoadingStateNorToast = () => {
  expect(screen.queryByRole('progressbar')).not.toBeInTheDocument()
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  expect(screen.queryByRole('status')).not.toBeInTheDocument()
}

// Tests mit Fake-Uhr (vi.useFakeTimers) bekommen danach die echte zurück.
afterEach(() => { vi.useRealTimers() })

// Given: Eier, Mehl und Milch offen; der Server beantwortet "Eier" erst, wenn der Test `eierGate` öffnet, alles andere
//   sofort. When: ich klicke auf "Eier" und fünf Sekunden später (Uhr des Geräts) auf "Mehl", solange "Eier" aussteht.
async function tapEierThenMehlWhileEierPending() {
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(new Date('2026-03-01T10:00:00Z'))
  const eierGate = gate()
  const fake = serveShoppingList(threeItems, ({ ingredientId }) => (ingredientId === eierId ? eierGate.opened : Promise.resolve()))
  const { queryClient } = renderApp('/shopping-list')
  await tap('Eier')
  vi.setSystemTime(new Date('2026-03-01T10:00:05Z'))
  await tap('Mehl')
  return { ...fake, eierGate, queryClient }
}

// @US-303-happy-path
describe('Einkaufsliste-Seite: Abhaken', () => {

  // Szenario: Einen Eintrag abhaken
  it('US303_HappyPath_ShoppingListPage_TapOpenItem_MovesItToCheckedAreaWithTappedAt', async () => {
    // Given: die Einkaufsliste zeigt Eier, Mehl, Milch und Salz, alle offen
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-03-01T10:00:00Z'))
    const { checks, listRequests } = serveShoppingList(pancakeItems)
    renderApp('/shopping-list')
    await screen.findByRole('list', { name: 'Einkaufsliste' })
    expect(screen.queryByRole('heading', { name: 'Abgehakt' })).not.toBeInTheDocument()
    expect(screen.queryByRole('list', { name: 'Abgehakt' })).not.toBeInTheDocument()

    // When: ich auf den offenen Eintrag "Mehl" klicke
    await tap('Mehl')

    // Then: Mehl steht allein im Bereich "Abgehakt", die übrigen offen in der Reihenfolge des Servers;
    //   der Server bekam den Tipp-Zeitpunkt, und die Liste wurde nicht neu geladen
    await waitFor(() => { expect(listedItems('Abgehakt')).toEqual([mehl]) })
    expect(screen.getByRole('heading', { level: 2, name: 'Abgehakt' })).toBeInTheDocument()
    expect(listedItems()).toEqual([eier, milch, salz])
    // ADR-S166-1: Route mit Zutat-Id, Body mit dem Tipp-Zeitpunkt nach der Uhr des Geräts
    expect(checks()).toEqual([{ ingredientId: mehlId, tappedAt: '2026-03-01T10:00:00.000Z' }])
    // ADR-S164-1: Die Antwort lädt die Liste nicht neu
    expect(listRequests).toHaveBeenCalledTimes(1)
  })

  // Szenario: Zuletzt Abgehaktes steht im Bereich „Abgehakt" zuerst
  it('US303_HappyPath_ShoppingListPage_TapSeveralItems_CheckedAreaShowsLatestFirst', async () => {
    // Given: die Einkaufsliste zeigt Eier, Mehl, Milch und Salz, alle offen; die Uhr des Geräts läuft zwischen den Tipps
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-03-01T10:00:00Z'))
    const { checks } = serveShoppingList(pancakeItems)
    renderApp('/shopping-list')

    // When: ich nacheinander auf die offenen Einträge "Eier", "Salz" und "Mehl" klicke
    await tap('Eier')
    vi.setSystemTime(new Date('2026-03-01T10:00:05Z'))
    await tap('Salz')
    vi.setSystemTime(new Date('2026-03-01T10:00:09Z'))
    await tap('Mehl')

    // Then: offen steht nur Milch; "Abgehakt" zeigt Mehl, Salz, Eier – der jüngste Tipp zuerst
    await waitFor(() => { expect(listedItems('Abgehakt')).toEqual([mehl, salz, eier]) })
    expect(listedItems()).toEqual([milch])
    // ADR-S166-1: je Tipp Route mit Zutat-Id und der Tipp-Zeitpunkt nach der Uhr des Geräts
    expect(checks()).toEqual([
      { ingredientId: eierId, tappedAt: '2026-03-01T10:00:00.000Z' },
      { ingredientId: salzId, tappedAt: '2026-03-01T10:00:05.000Z' },
      { ingredientId: mehlId, tappedAt: '2026-03-01T10:00:09.000Z' },
    ])
  })

  // Szenario: Abhaken wartet nicht auf den Server
  it('US303_HappyPath_ShoppingListPage_TapWhileResponsePending_MovesImmediatelyAndOtherTilesStayTappable', async () => {
    // Given: die Einkaufsliste zeigt Eier, Mehl und Milch, alle offen; der Server beantwortet "Eier" erst, wenn der
    //   Test es freigibt; die Uhr des Geräts läuft zwischen den Tipps
    // When: ich auf den offenen Eintrag "Eier" klicke
    // And: ich auf den offenen Eintrag "Mehl" klicke, solange die Antwort für "Eier" aussteht
    const { checks, listRequests, eierGate, queryClient } = await tapEierThenMehlWhileEierPending()

    // Then: solange die Antwort für "Eier" aussteht, steht offen nur Milch, "Abgehakt" zeigt Mehl, dann Eier
    await waitFor(() => { expect(checks()).toHaveLength(2) })
    expectAreas([milch], [mehl, eier])
    // MUI markiert eine gesperrte Kachel (div, kein Formular-Element) mit aria-disabled; toBeEnabled sähe das nicht
    expect(screen.getByRole('button', { name: /^Milch/ })).not.toHaveAttribute('aria-disabled', 'true')

    // And: nach der Antwort für "Eier" bleibt der Stand, und die Liste wurde nicht neu geladen
    eierGate.open()
    // Der Stand gilt schon vor der Antwort (Überlagerung); geprüft wird erst, wenn die Antwort verarbeitet ist und
    //   kein Abruf mehr läuft – sonst wäre die Prüfung auch bei einem Neuladen nach der Antwort grün
    await settled(queryClient)
    expectAreas([milch], [mehl, eier])
    // ADR-S164-1: Eine Antwort lädt die Liste nicht neu – der Server kennt "Eier" erst jetzt, eine neu geladene Liste
    //   könnte eine andere noch ausstehende Änderung zurückspringen lassen
    expect(listRequests).toHaveBeenCalledTimes(1)
  })

  // Szenario: Eine eintreffende Antwort verschiebt keine Kachel, deren Anfrage noch aussteht
  it('US303_EdgeCase_ShoppingListPage_ResponseArrivesWhileOtherPending_ListReload_KeepsPendingTileInPlace', async () => {
    // Given: der Server beantwortet "Eier" nicht und "Mehl" sofort; seine Liste führt nur "Mehl" als abgehakt
    const { listRequests, eierGate, queryClient } = await tapEierThenMehlWhileEierPending()
    // Die Antwort für "Mehl" ist beim Client verarbeitet, nur die für "Eier" steht aus
    await waitFor(() => { expect(queryClient.isMutating()).toBe(1) })

    // When: die Liste wird neu geladen, während "Eier" aussteht
    await act(() => queryClient.refetchQueries())

    // Then: die Liste wurde neu geladen, und "Eier" bleibt abgehakt, wo es war
    expect(listRequests).toHaveBeenCalledTimes(2)
    expectAreas([milch], [mehl, eier])
    // Aufräumen: die zurückgehaltene Antwort freigeben und abwarten, damit sie nicht in den nächsten Test läuft
    eierGate.open()
    await waitFor(() => { expect(queryClient.isMutating()).toBe(0) })
  })

  // Szenario: Einen Eintrag abhaken
  // Prüft die Kopf-Regel „Nach Namen sortiert nur der Server" (ADR-S142-1): Das Gerät teilt die Einträge nur auf die
  // beiden Bereiche auf. Alle übrigen Fixtures kommen schon alphabetisch, ein Gerät, das selbst nach Namen sortiert,
  // fiele dort nicht auf.
  it('US303_HappyPath_ShoppingListPage_OpenArea_KeepsServerOrderNotAlphabetical', async () => {
    // Given: der Server liefert die offenen Einträge in der Reihenfolge Salz, Eier, Milch, Mehl (nicht alphabetisch)
    serveShoppingList([salzItem, eierItem, milchItem, mehlItem])

    // When: ich zur Einkaufsliste navigiere
    renderApp('/shopping-list')

    // Then: die Einträge stehen in der Reihenfolge des Servers
    await screen.findByRole('list', { name: 'Einkaufsliste' })
    expect(listedItems()).toEqual([salz, eier, milch, mehl])
  })

  // Szenario: Zuletzt Abgehaktes steht im Bereich „Abgehakt" zuerst
  // Prüft die Kopf-Regel „Den Bereich „Abgehakt" ordnet das Gerät selbst nach dem Tipp-Zeitpunkt" (ADR-S164-1): Die
  // Zeitpunkte kommen mit unterschiedlicher Zeitzone vom Server und werden als Zeitpunkte verglichen, nicht als Text.
  it('US303_HappyPath_ShoppingListPage_CheckedArea_OrdersByInstantNotByText_TieKeepsServerOrder', async () => {
    // Given: der Server liefert Salz und Eier (nicht alphabetisch) mit demselben Zeitpunkt (12:00 UTC, in zwei
    //   Schreibweisen) und Mehl eine Stunde früher, als Text aber größer
    serveShoppingList([
      { ...salzItem, checkedAt: '2026-03-01T14:00:00+02:00' },
      { ...eierItem, checkedAt: '2026-03-01T12:00:00+00:00' },
      { ...mehlItem, checkedAt: '2026-03-01T13:00:00+02:00' },
      milchItem,
    ])

    // When: ich zur Einkaufsliste navigiere
    renderApp('/shopping-list')

    // Then: "Abgehakt" zeigt Salz und Eier (gleicher Zeitpunkt: Reihenfolge des Servers), dann Mehl; offen steht Milch
    await screen.findByRole('list', { name: 'Abgehakt' })
    expectAreas([milch], [salz, eier, mehl])
  })

  // Szenario: Abhaken zeigt weder Toast noch Ladeanzeige
  it('US303_EdgeCase_ShoppingListPage_TapOpenItem_ShowsNeitherLoadingStateNorToast', async () => {
    // Given: der Server beantwortet das Abhaken erst, wenn der Test es freigibt
    const checkGate = gate()
    const { checks } = serveShoppingList(pancakeItems, () => checkGate.opened)
    const { queryClient } = renderApp('/shopping-list')

    // When: ich auf den offenen Eintrag "Mehl" klicke
    await tap('Mehl')

    // Then: bei ausstehender Antwort steht Mehl schon im Bereich "Abgehakt"; es gibt weder Spinner noch Meldung
    await waitFor(() => { expect(checks()).toHaveLength(1) })
    expectAreas([eier, milch, salz], [mehl])
    expectNoLoadingStateNorToast()

    // And: nach der Antwort ist der Eintrag abgehakt, und auch dann gibt es keine Meldung
    checkGate.open()
    await settled(queryClient)
    expectAreas([eier, milch, salz], [mehl])
    expectNoLoadingStateNorToast()
  })

  // ADR-S166-1
  // Der Body des PUT ist JSON; der Server bindet ihn nur mit diesem Content-Type.
  // Szenario: Einen Eintrag abhaken
  it('US303_HappyPath_ShoppingListPage_TapOpenItem_SendsTappedAtAsJson', async () => {
    // Given: der Server nimmt das Abhaken an und merkt sich den Content-Type der Anfrage
    const contentType = vi.fn<(value: string | null) => void>()
    server.use(
      http.get('/api/shopping-list', () => HttpResponse.json(pancakeItems)),
      http.put('/api/shopping-list/items/:ingredientId/check', ({ request }) => {
        contentType(request.headers.get('Content-Type'))
        return new HttpResponse(null, { status: 204 })
      }),
    )
    renderApp('/shopping-list')

    // When: ich auf den offenen Eintrag "Mehl" klicke
    await tap('Mehl')

    // Then: der Body kam als JSON
    await waitFor(() => { expect(contentType).toHaveBeenCalledWith('application/json') })
  })

  // Das Given „die Zutaten sind übernommen“ entsteht hier in derselben Sitzung – der Button navigiert selbst zur Liste,
  // und die Übernehmen-Mutation (ohne Tipp) liegt im selben Mutation-Cache wie die Tipps. Ein Tipp direkt danach
  // (Vorrats-Check) bleibt auch nach der Antwort abgehakt.
  // Szenario: Einen Eintrag abhaken
  it('US303_HappyPath_ShoppingListPage_TapRightAfterGenerate_StaysChecked', async () => {
    // Given: Pfannkuchen ist vorgemerkt, und ich habe die Zutaten eben auf die Einkaufsliste übernommen
    serveShoppingList(pancakeItems)
    server.use(
      http.get('/api/planned-recipes', () => HttpResponse.json([{ id: '3f2b8c1e-0000-4000-8000-000000000501', title: 'Pfannkuchen' }])),
      http.post('/api/shopping-list/generate', () => new HttpResponse(null, { status: 204 })),
    )
    const { queryClient } = renderApp('/planned')
    fireEvent.click(await screen.findByRole('button', { name: 'Zutaten aller vorgemerkten Rezepte auf die Einkaufsliste' }))
    await screen.findByRole('list', { name: 'Einkaufsliste' })

    // When: ich auf den offenen Eintrag "Mehl" klicke
    await tap('Mehl')

    // Then: Mehl steht im Bereich "Abgehakt", die übrigen offen – auch nachdem die Antwort verarbeitet ist
    await expectThroughSettling(queryClient, () => { expectAreas([eier, milch, salz], [mehl]) })
  })

  // Szenario: Erneutes Übernehmen ersetzt auch abgehakte Einträge
  // Abgehakt wird hier auf dem Gerät, nicht beim Server: Die beantworteten Tipps stehen noch im Mutation-Cache, wenn
  // die neue Liste kommt, und dürfen ihren alten Stand nicht über die neuen Einträge derselben Zutat legen.
  it('US303_HappyPath_ShoppingListPage_GenerateAfterTapsOnDevice_ShowsNewEntriesOpen', async () => {
    // Given: Pfannkuchen und Kartoffelsuppe sind übernommen; auf dem Gerät sind nacheinander Mehl und Kartoffeln
    //   abgehakt, die Antworten sind verarbeitet; danach ist Kartoffelsuppe nicht mehr vorgemerkt und Waffeln
    //   vorgemerkt – das Übernehmen liefert Butter, Mehl und Milch, alle offen
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-03-01T10:00:00Z'))
    serveShoppingList([kartoffelnItem, mehlItem, milchItem, salzItem])
    server.use(
      http.get('/api/planned-recipes', () => HttpResponse.json([
        { id: '3f2b8c1e-0000-4000-8000-000000000501', title: 'Pfannkuchen' },
        { id: '3f2b8c1e-0000-4000-8000-000000000503', title: 'Waffeln' },
      ])),
      http.post('/api/shopping-list/generate', () => {
        serveShoppingList([butterItem, { ...mehlItem, quantity: 550 }, milchItem])
        return new HttpResponse(null, { status: 204 })
      }),
    )
    const { queryClient } = renderApp('/shopping-list')
    await tapIn('Einkaufsliste', 'Mehl')
    vi.setSystemTime(new Date('2026-03-01T10:00:05Z'))
    await tapIn('Einkaufsliste', 'Kartoffeln')
    await expectThroughSettling(queryClient, () => { expectAreas([milch, salz], [kartoffeln, mehl]) })

    // When: ich zur Vorgemerkt-Seite navigiere
    fireEvent.click(screen.getByRole('link', { name: 'Vorgemerkt' }))
    // And: ich auf "Auf die Einkaufsliste" klicke
    fireEvent.click(await screen.findByRole('button', { name: 'Zutaten aller vorgemerkten Rezepte auf die Einkaufsliste' }))

    // Then: sehe ich die Einkaufsliste mit Butter, Mehl und Milch, alle offen; der Bereich "Abgehakt" fehlt
    expect(await screen.findByRole('heading', { level: 1, name: 'Einkaufsliste' })).toBeInTheDocument()
    await expectThroughSettling(queryClient, () => { expectOnlyOpen([butter, mehl550, milch]) })
  })
})

const zuckerItem = aShoppingListItem({ name: 'Zucker', quantity: 100, unit: 'g' })
const zucker = ['Zucker', `100${nbsp}g`] as const
// Länger als die Default-gcTime von React Query für Mutationen (5 min, @tanstack/query-core 5.108.4, removable.ts).
const moreThanFiveMinutes = 5 * 60 * 1000 + 1

// Given: Eier und Milch offen, Mehl abgehakt; der Server beantwortet das Zurückholen erst, wenn der Test `uncheckGate`
//   öffnet. When: ich klicke auf den abgehakten Eintrag "Mehl".
async function tapCheckedMehlWhileUncheckPending() {
  const uncheckGate = gate()
  const fake = serveShoppingList(
    [eierItem, { ...mehlItem, checkedAt: '2026-03-01T10:00:00+00:00' }, milchItem],
    () => uncheckGate.opened,
  )
  const { queryClient } = renderApp('/shopping-list')
  await tapIn('Abgehakt', 'Mehl')
  return { ...fake, uncheckGate, queryClient }
}

// @US-303-happy-path
describe('Einkaufsliste-Seite: Zurückholen', () => {

  // Szenario: Einen abgehakten Eintrag zurückholen
  it('US303_HappyPath_ShoppingListPage_TapCheckedItem_ReturnsItToOpenAreaAtServerPlace', async () => {
    // Given: der Server liefert Eier, Mehl, Milch, Salz und Zucker; nacheinander abgehakt sind Eier, Salz und Milch
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-03-01T10:01:00Z'))
    const { checks, unchecks, listRequests } = serveShoppingList([
      { ...eierItem, checkedAt: '2026-03-01T10:00:00+00:00' },
      mehlItem,
      { ...milchItem, checkedAt: '2026-03-01T10:00:10+00:00' },
      { ...salzItem, checkedAt: '2026-03-01T10:00:05+00:00' },
      zuckerItem,
    ])
    const { queryClient } = renderApp('/shopping-list')

    // When: ich auf den abgehakten Eintrag "Salz" klicke
    await tapIn('Abgehakt', 'Salz')

    // Then: offen stehen Mehl, Salz, Zucker in der Reihenfolge des Servers; "Abgehakt" zeigt Milch, dann Eier –
    //   auch nachdem die Antwort verarbeitet ist
    await expectThroughSettling(queryClient, () => { expectAreas([mehl, salz, zucker], [milch, eier]) })
    // ADR-S168-1: Route mit Zutat-Id, Body mit dem Tipp-Zeitpunkt nach der Uhr des Geräts; kein Abhaken
    expect(unchecks()).toEqual([{ ingredientId: salzId, tappedAt: '2026-03-01T10:01:00.000Z' }])
    expect(checks()).toEqual([])
    // ADR-S164-1: Die Antwort lädt die Liste nicht neu
    expect(listRequests).toHaveBeenCalledTimes(1)

    // When: ich die Seite neu lade – neue Caches, der Stand kommt allein vom Server
    cleanup()
    renderApp('/shopping-list')

    // Then: zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    await screen.findByRole('list', { name: 'Abgehakt' })
    expectAreas([mehl, salz, zucker], [milch, eier])
    expect(listRequests).toHaveBeenCalledTimes(2)
  })

  // Szenario: Zurückholen wartet nicht auf den Server
  it('US303_EdgeCase_ShoppingListPage_TapCheckedItem_WhileResponsePending_MovesImmediately', async () => {
    // Given: Eier und Milch offen, Mehl abgehakt; der Server beantwortet das Zurückholen erst, wenn der Test es freigibt
    // When: ich auf den abgehakten Eintrag "Mehl" klicke
    const { unchecks, listRequests, uncheckGate, queryClient } = await tapCheckedMehlWhileUncheckPending()

    // Then: solange die Antwort aussteht, steht Mehl schon offen an seiner Stelle, und der Bereich "Abgehakt" fehlt
    await waitFor(() => { expect(unchecks()).toHaveLength(1) })
    expectOnlyOpen([eier, mehl, milch])

    // And: nach der Antwort bleibt der Stand, und die Liste wurde nicht neu geladen
    uncheckGate.open()
    await settled(queryClient)
    expectOnlyOpen([eier, mehl, milch])
    expect(listRequests).toHaveBeenCalledTimes(1)
  })

  // Szenario: Zurückholen zeigt weder Toast noch Ladeanzeige
  it('US303_EdgeCase_ShoppingListPage_TapCheckedItem_ShowsNeitherLoadingStateNorToast', async () => {
    // Given: Eier und Milch offen, Mehl abgehakt; der Server beantwortet das Zurückholen erst, wenn der Test es freigibt
    // When: ich auf den abgehakten Eintrag "Mehl" klicke
    const { unchecks, uncheckGate, queryClient } = await tapCheckedMehlWhileUncheckPending()

    // Then: bei ausstehender Antwort steht Mehl schon offen; es gibt weder Spinner noch Meldung
    await waitFor(() => { expect(unchecks()).toHaveLength(1) })
    expectOnlyOpen([eier, mehl, milch])
    expectNoLoadingStateNorToast()

    // And: nach der Antwort ist der Eintrag offen, und auch dann gibt es keine Meldung
    uncheckGate.open()
    await settled(queryClient)
    expectOnlyOpen([eier, mehl, milch])
    expectNoLoadingStateNorToast()
  })

  // Szenario: Ein Vertipper lässt sich zurückholen, solange seine Anfrage noch läuft
  it('US303_EdgeCase_ShoppingListPage_TapSameTileWhileItsRequestPending_ReturnsItImmediately', async () => {
    // Given: Eier, Mehl und Milch offen; der Server beantwortet keine Anfrage, bis der Test es freigibt (Funkloch);
    //   die Uhr des Geräts läuft zwischen den Tipps
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-03-01T10:00:00Z'))
    const funkloch = gate()
    const { checks, unchecks } = serveShoppingList(threeItems, () => funkloch.opened)
    const { queryClient } = renderApp('/shopping-list')

    // When: ich auf den offenen Eintrag "Mehl" klicke
    await tapIn('Einkaufsliste', 'Mehl')
    // And: ich auf den abgehakten Eintrag "Mehl" klicke, solange die Anfrage zum Abhaken aussteht
    const checkedMehl = await within(await screen.findByRole('list', { name: 'Abgehakt' })).findByRole('button', { name: /^Mehl/ })
    // MUI markiert eine gesperrte Kachel (div, kein Formular-Element) mit aria-disabled; toBeEnabled sähe das nicht
    expect(checkedMehl).not.toHaveAttribute('aria-disabled', 'true')
    vi.setSystemTime(new Date('2026-03-01T10:00:05Z'))
    fireEvent.click(checkedMehl)

    // Then: beide Anfragen sind unterwegs, keine beantwortet; Mehl steht wieder offen an seiner Stelle
    await waitFor(() => { expect([checks().length, unchecks().length]).toEqual([1, 1]) })
    expectOnlyOpen([eier, mehl, milch])
    // Das Zurückholen wartet nicht auf die Antwort zum Abhaken (ADR-S164-1: kein Senden nacheinander)
    expect(checks()).toEqual([{ ingredientId: mehlId, tappedAt: '2026-03-01T10:00:00.000Z' }])
    expect(unchecks()).toEqual([{ ingredientId: mehlId, tappedAt: '2026-03-01T10:00:05.000Z' }])
    // Aufräumen: die zurückgehaltenen Antworten freigeben und abwarten, damit sie nicht in den nächsten Test laufen
    funkloch.open()
    await settled(queryClient)
  })

  // Szenario: Treffen die Antworten zweier Tipps vertauscht ein, gilt trotzdem der letzte
  it('US303_EdgeCase_ShoppingListPage_AnswersOfTwoTapsOnSameTileReversed_TileStaysWhereLastTapPutIt', async () => {
    // Given: Eier, Mehl und Milch offen; der Server hält die Antwort auf das Abhaken zurück, bis der Test es freigibt,
    //   und beantwortet das Zurückholen sofort; die Uhr des Geräts läuft zwischen den Tipps
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-03-01T10:00:00Z'))
    const checkGate = gate()
    const { unchecks, listRequests } = serveShoppingList(threeItems, ({ action }) => (action === 'check' ? checkGate.opened : Promise.resolve()))
    const { queryClient } = renderApp('/shopping-list')

    // When: ich auf den offenen Eintrag "Mehl" klicke und danach auf den abgehakten Eintrag "Mehl"
    await tapIn('Einkaufsliste', 'Mehl')
    vi.setSystemTime(new Date('2026-03-01T10:00:05Z'))
    await tapIn('Abgehakt', 'Mehl')
    // Die Antwort auf das Zurückholen ist verarbeitet, die auf das Abhaken steht noch aus
    await waitFor(() => { expect([unchecks().length, queryClient.isMutating()]).toEqual([1, 1]) })

    // Then: Mehl steht offen, wie der letzte Tipp es hingestellt hat – nicht, wie es der ältere, noch ausstehende will
    expectOnlyOpen([eier, mehl, milch])

    // And: auch nach der verspäteten Antwort auf das Abhaken bleibt Mehl offen, ohne dass die Liste neu geladen wurde
    checkGate.open()
    await settled(queryClient)
    expectOnlyOpen([eier, mehl, milch])
    expect(listRequests).toHaveBeenCalledTimes(1)
  })

  // Szenario: Treffen die Antworten zweier Tipps vertauscht ein, gilt trotzdem der letzte
  // Umgekehrt: Die Antwort auf ein älteres Zurückholen trifft nach der auf ein neueres Abhaken ein.
  it('US303_EdgeCase_ShoppingListPage_AnswersOfReturnAndCheckAgainReversed_TileStaysChecked', async () => {
    // Given: Eier und Milch offen, Mehl abgehakt; der Server hält die Antwort auf das Zurückholen zurück, bis der Test
    //   es freigibt, und beantwortet das Abhaken sofort; die Uhr des Geräts läuft zwischen den Tipps
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-03-01T10:01:00Z'))
    const uncheckGate = gate()
    const { checks, listRequests } = serveShoppingList(
      [eierItem, { ...mehlItem, checkedAt: '2026-03-01T10:00:00+00:00' }, milchItem],
      ({ action }) => (action === 'uncheck' ? uncheckGate.opened : Promise.resolve()),
    )
    const { queryClient } = renderApp('/shopping-list')

    // When: ich auf den abgehakten Eintrag "Mehl" klicke und danach auf den offenen Eintrag "Mehl"
    await tapIn('Abgehakt', 'Mehl')
    vi.setSystemTime(new Date('2026-03-01T10:01:05Z'))
    await tapIn('Einkaufsliste', 'Mehl')
    // Die Antwort auf das Abhaken ist verarbeitet, die auf das Zurückholen steht noch aus
    await waitFor(() => { expect([checks().length, queryClient.isMutating()]).toEqual([1, 1]) })

    // Then: Mehl ist abgehakt, wie der letzte Tipp es hingestellt hat – nicht, wie es der ältere, noch ausstehende will
    expectAreas([eier, milch], [mehl])

    // And: auch nach der verspäteten Antwort auf das Zurückholen bleibt Mehl abgehakt, ohne dass die Liste neu geladen wurde
    uncheckGate.open()
    await settled(queryClient)
    expectAreas([eier, milch], [mehl])
    expect(listRequests).toHaveBeenCalledTimes(1)
  })

  // Szenario: Treffen die Antworten zweier Tipps vertauscht ein, gilt trotzdem der letzte
  // Deckt den Fall, dass die Antwort auf den älteren Tipp Minuten hängt: Einen beendeten Tipp, dessen Kachel
  // nicht mehr zuletzt getippt wurde, räumt React Query sonst nach seiner gcTime (Default 5 min) aus dem Mutation-Cache.
  it('US303_EdgeCase_ShoppingListPage_AnswerOfOlderTapOnSameTileMinutesLate_TileStaysWhereLastTapPutIt', async () => {
    // Given: Eier, Mehl und Milch offen; der Server hält die Antwort auf das Abhaken von "Mehl" zurück, bis der Test es
    //   freigibt, und beantwortet alles andere sofort; die Uhr des Geräts läuft und lässt sich vorspulen
    vi.useFakeTimers({ shouldAdvanceTime: true, toFake: ['setTimeout', 'clearTimeout', 'Date'] })
    vi.setSystemTime(new Date('2026-03-01T10:00:00Z'))
    const checkMehlGate = gate()
    const { checks, unchecks, listRequests } = serveShoppingList(threeItems, ({ ingredientId, action }) => (
      ingredientId === mehlId && action === 'check' ? checkMehlGate.opened : Promise.resolve()))
    const { queryClient } = renderApp('/shopping-list')

    // When: ich auf den offenen Eintrag "Mehl" klicke, danach auf den abgehakten Eintrag "Mehl", danach auf "Eier"
    await tapIn('Einkaufsliste', 'Mehl')
    vi.setSystemTime(new Date('2026-03-01T10:00:05Z'))
    await tapIn('Abgehakt', 'Mehl')
    vi.setSystemTime(new Date('2026-03-01T10:00:10Z'))
    await tapIn('Einkaufsliste', 'Eier')
    // Nur die Antwort auf das Abhaken von "Mehl" steht aus
    await waitFor(() => { expect([checks().length, unchecks().length, queryClient.isMutating()]).toEqual([2, 1, 1]) })
    // And: mehr als fünf Minuten vergehen
    act(() => { vi.advanceTimersByTime(moreThanFiveMinutes) })

    // Then: Mehl steht offen, wie der letzte Tipp darauf es hingestellt hat; Eier ist abgehakt
    expectAreas([mehl, milch], [eier])

    // And: auch nach der verspäteten Antwort auf das Abhaken von "Mehl", ohne dass die Liste neu geladen wurde
    checkMehlGate.open()
    await settled(queryClient)
    expectAreas([mehl, milch], [eier])
    expect(listRequests).toHaveBeenCalledTimes(1)
  })

  // Szenario: Einen abgehakten Eintrag zurückholen
  // Prüft die Kopf-Regel „Nach Namen sortiert nur der Server" (ADR-S142-1): Ein zurückgeholter Eintrag kehrt an die
  // Stelle zurück, die ihm diese Reihenfolge gibt. Im Szenario kommen die Einträge alphabetisch, ein Gerät, das den
  // zurückgeholten Eintrag selbst nach Namen einsortiert, fiele dort nicht auf.
  it('US303_HappyPath_ShoppingListPage_ReturnedItem_TakesServerPlaceNotAlphabetical', async () => {
    // Given: der Server liefert Salz, Eier, Milch, Mehl (nicht alphabetisch); Eier ist abgehakt
    serveShoppingList([salzItem, { ...eierItem, checkedAt: '2026-03-01T10:00:00+00:00' }, milchItem, mehlItem])
    const { queryClient } = renderApp('/shopping-list')

    // When: ich auf den abgehakten Eintrag "Eier" klicke
    await tapIn('Abgehakt', 'Eier')

    // Then: Eier steht an der Stelle, die ihm die Reihenfolge des Servers gibt – vor und nach der Antwort
    await expectThroughSettling(queryClient, () => { expectOnlyOpen([salz, eier, milch, mehl]) })
  })
})

// @US-303-edge-case
describe('Einkaufsliste-Seite: Zurückholen, Randfälle', () => {

  // Szenario: Ein erneut abgehakter Eintrag steht im Bereich „Abgehakt" wieder zuerst
  it('US303_EdgeCase_ShoppingListPage_ReturnAndCheckAgain_CheckedAreaShowsItFirst', async () => {
    // Given: der Server liefert Eier, Mehl und Milch; nacheinander abgehakt sind Eier und Mehl; die Uhr des Geräts
    //   läuft zwischen den Tipps
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-03-01T10:01:00Z'))
    const { checks, unchecks, listRequests } = serveShoppingList([
      { ...eierItem, checkedAt: '2026-03-01T10:00:00+00:00' },
      { ...mehlItem, checkedAt: '2026-03-01T10:00:05+00:00' },
      milchItem,
    ])
    const { queryClient } = renderApp('/shopping-list')

    // When: ich auf den abgehakten Eintrag "Eier" klicke
    await tapIn('Abgehakt', 'Eier')
    // And: ich auf den offenen Eintrag "Eier" klicke
    vi.setSystemTime(new Date('2026-03-01T10:01:05Z'))
    await tapIn('Einkaufsliste', 'Eier')

    // Then: offen steht nur Milch; "Abgehakt" zeigt Eier vor Mehl – auch nachdem die Antworten verarbeitet sind
    await expectThroughSettling(queryClient, () => { expectAreas([milch], [eier, mehl]) })
    // ADR-S166-1, ADR-S168-1: erst das Zurückholen, dann das Abhaken, je mit dem Tipp-Zeitpunkt nach der Uhr des Geräts
    expect(unchecks()).toEqual([{ ingredientId: eierId, tappedAt: '2026-03-01T10:01:00.000Z' }])
    expect(checks()).toEqual([{ ingredientId: eierId, tappedAt: '2026-03-01T10:01:05.000Z' }])
    expect(listRequests).toHaveBeenCalledTimes(1)
  })

  // Szenario: Wird der letzte abgehakte Eintrag zurückgeholt, verschwindet der Bereich „Abgehakt"
  it('US303_EdgeCase_ShoppingListPage_ReturnLastCheckedItem_CheckedAreaDisappears', async () => {
    // Given: der Server liefert Mehl und Milch; Mehl ist abgehakt
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-03-01T10:01:00Z'))
    const { unchecks } = serveShoppingList([{ ...mehlItem, checkedAt: '2026-03-01T10:00:00+00:00' }, milchItem])
    const { queryClient } = renderApp('/shopping-list')

    // When: ich auf den abgehakten Eintrag "Mehl" klicke
    await tapIn('Abgehakt', 'Mehl')

    // Then: die Einkaufsliste zeigt Mehl und Milch; Bereich "Abgehakt" samt Überschrift fehlt – auch nach der Antwort
    await expectThroughSettling(queryClient, () => { expectOnlyOpen([mehl, milch]) })
    expect(unchecks()).toEqual([{ ingredientId: mehlId, tappedAt: '2026-03-01T10:01:00.000Z' }])
  })
})

const allCheckedHintText = 'Alles abgehakt 🎉'
const findAllCheckedHint = () => screen.findByText((_, element) => element?.tagName === 'P' && element.textContent === allCheckedHintText)
// „sehe ich nicht den Hinweis“: Teiltext ohne Emoji, in jeder Form – wie der E2E-Helfer allCheckedHint.
const queryAllCheckedHint = () => screen.queryByText(/Alles abgehakt/)
// Was ein Screenreader liest: der Text des Absatzes ohne das Element mit aria-hidden="true". Eine Annäherung – sie
// sieht nur direkte Kinder; verbindlich prüft der E2E-Test den echten Barrierefreiheitsbaum.
const readAloud = (paragraph: Readonly<HTMLElement>) => Array.from(paragraph.childNodes)
  .filter((node) => !(node instanceof Element && node.getAttribute('aria-hidden') === 'true'))
  .map((node) => node.textContent)
  .join('')
  .trim()

// @US-303-happy-path
describe('Einkaufsliste-Seite: Alles abgehakt', () => {
  // Szenario: Ist alles abgehakt, erscheint ein Hinweis
  it('US303_HappyPath_ShoppingListPage_TapLastOpenItem_ShowsAllCheckedHintAboveCheckedArea', async () => {
    // Given: der Server liefert Mehl und Milch; Mehl ist abgehakt
    serveShoppingList([{ ...mehlItem, checkedAt: '2026-03-01T10:00:00+00:00' }, milchItem])
    renderApp('/shopping-list')

    // When: ich auf den offenen Eintrag "Milch" klicke
    await tapIn('Einkaufsliste', 'Milch')

    // Then: sehe ich den Hinweis "Alles abgehakt 🎉", oberhalb der Überschrift "Abgehakt"; ein Screenreader liest
    //   "Alles abgehakt" vor (das Emoji ist ausgeblendet)
    const paragraph = await findAllCheckedHint()
    expect(readAloud(paragraph)).toBe('Alles abgehakt')
    const heading = screen.getByRole('heading', { name: 'Abgehakt' })
    expect(paragraph.compareDocumentPosition(heading) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(listedItems()).toEqual([])
    expect(listedItems('Abgehakt')).toEqual([milch, mehl])
  })

  // Szenario: Ist alles abgehakt, erscheint ein Hinweis
  it('US303_HappyPath_ShoppingListPage_AllCheckedOnServer_ShowsAllCheckedHint', async () => {
    // Given: der Server liefert Mehl und Milch, beide abgehakt
    serveShoppingList([
      { ...mehlItem, checkedAt: '2026-03-01T10:00:00+00:00' },
      { ...milchItem, checkedAt: '2026-03-01T10:00:10+00:00' },
    ])

    // When: ich die Einkaufsliste öffne (auch nach dem Neuladen)
    renderApp('/shopping-list')

    // Then: sehe ich den Hinweis "Alles abgehakt 🎉" und genau dieselben Einträge in derselben Reihenfolge
    await findAllCheckedHint()
    expect(listedItems()).toEqual([])
    expect(listedItems('Abgehakt')).toEqual([milch, mehl])
  })

  // Szenario: Ist alles abgehakt, erscheint ein Hinweis
  it('US303_HappyPath_ShoppingListPage_TapCheckedItem_HidesAllCheckedHint', async () => {
    // Given: der Server liefert Mehl und Milch, beide abgehakt
    serveShoppingList([
      { ...mehlItem, checkedAt: '2026-03-01T10:00:00+00:00' },
      { ...milchItem, checkedAt: '2026-03-01T10:00:10+00:00' },
    ])
    renderApp('/shopping-list')
    await findAllCheckedHint()

    // When: ich auf den abgehakten Eintrag "Mehl" klicke
    await tapIn('Abgehakt', 'Mehl')

    // Then: sehe ich nicht den Hinweis "Alles abgehakt 🎉"; Mehl steht offen, Milch abgehakt
    await waitFor(() => { expect(listedItems()).toEqual([mehl]) })
    expect(queryAllCheckedHint()).not.toBeInTheDocument()
    expect(listedItems('Abgehakt')).toEqual([milch])
  })
})

// @US-303-edge-case
describe('Einkaufsliste-Seite: Alles abgehakt, leere Liste', () => {
  // Szenario: Auf einer leeren Einkaufsliste erscheint kein „Alles abgehakt"
  it('US303_EdgeCase_ShoppingListPage_EmptyList_ShowsNoAllCheckedHint', async () => {
    // Given: die Einkaufsliste ist leer
    serveShoppingList([])

    // When: ich zur Einkaufsliste navigiere
    renderApp('/shopping-list')

    // Then: sehe ich den Hinweis "Die Einkaufsliste ist leer." und den Link; nicht den Hinweis "Alles abgehakt 🎉"
    expect(await screen.findByText(hint)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: linkName })).toBeInTheDocument()
    expect(queryAllCheckedHint()).not.toBeInTheDocument()
  })
})
