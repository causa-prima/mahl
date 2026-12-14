import { afterEach, describe, it, expect, vi } from 'vitest'
import { act, fireEvent, screen, waitFor, within } from '@testing-library/react'
import { delay, http, HttpResponse } from 'msw'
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

  // ADR-S106-3
  // Ladeverhalten aus dem Kopf von features/shopping-lists.feature: während des Ladens steht unter der
  // Überschrift nichts – kein Leerzustand. Kein Szenario treibt den Test.
  it('ShoppingListLoading_ResponsePending_ShowsOnlyHeading', async () => {
    // Given: der Server antwortet noch nicht
    const requested = vi.fn()
    server.use(http.get('/api/shopping-list', async () => {
      requested()
      await delay('infinite')
    }))

    // When: ich zur Einkaufsliste navigiere
    renderApp('/shopping-list')

    // Then: der Abruf lief; nur die Überschrift ist da
    await waitFor(() => { expect(requested).toHaveBeenCalled() })
    expect(screen.getByRole('heading', { level: 1, name: 'Einkaufsliste' })).toBeInTheDocument()
    expect(screen.queryByText(hint)).not.toBeInTheDocument()
    expect(screen.queryByRole('link', { name: linkName })).not.toBeInTheDocument()
    expect(screen.queryByRole('progressbar')).not.toBeInTheDocument()
  })

  // ADR-S106-3
  // Ladeverhalten aus dem Kopf von features/shopping-lists.feature: ein Ladefehler zeigt nie den Leerzustand
  // (der Fehlerhinweis selbst ist noch nicht gebaut). Kein Szenario treibt den Test. Zum Fehler wird die 500 hier
  // über ihren leeren Body, der sich nicht als JSON lesen lässt – den Statuscode wertet der Abruf noch nicht aus.
  it('ShoppingListLoading_ServerError_NeverShowsEmptyState', async () => {
    // Given: der Abruf schlägt mit 500 fehl
    const requested = vi.fn()
    server.use(http.get('/api/shopping-list', () => {
      requested()
      return new HttpResponse(null, { status: 500 })
    }))

    // When: ich zur Einkaufsliste navigiere
    const { queryClient } = renderApp('/shopping-list')

    // Then: der Abruf lief und ist abgeschlossen; weder Hinweis noch Link erscheinen
    await waitFor(() => { expect(requested).toHaveBeenCalled() })
    await waitFor(() => { expect(queryClient.isFetching()).toBe(0) })
    expect(screen.getByRole('heading', { level: 1, name: 'Einkaufsliste' })).toBeInTheDocument()
    expect(screen.queryByText(hint)).not.toBeInTheDocument()
    expect(screen.queryByRole('link', { name: linkName })).not.toBeInTheDocument()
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

  // ADR-S106-3
  // Vertrag aus dem Kopf von features/shopping-lists.feature, Abschnitt „Regeln“: „Zahl und Einheit einer Menge
  // brechen nicht auseinander (geschütztes Leerzeichen) – auf der Einkaufsliste wie in der Detailansicht eines
  // Rezepts.“ Kein Szenario treibt den Test.
  it('ShoppingListPage_Quantity_NumberAndUnitSeparatedByNoBreakSpace', async () => {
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
type CheckRequest = { readonly ingredientId: string; readonly tappedAt: string }

// Der Server liefert die Einträge in dieser Reihenfolge und nimmt das Abhaken mit 204 an. Ein Eintrag, dessen Abhaken
// der Server beantwortet hat, steht in jeder weiteren Liste mit dem Tipp-Zeitpunkt abgehakt; ein Tipp, den er noch
// nicht beantwortet hat, ist ihm unbekannt. Die Abrufe der Liste und die Anfragen zum Abhaken stehen zur Prüfung bereit.
function serveShoppingList(items: readonly object[], answerCheck: (ingredientId: string) => Promise<void> = () => Promise.resolve()) {
  const checkRequests = vi.fn<(request: CheckRequest) => void>()
  const checks = () => checkRequests.mock.calls.map(([request]) => request)
  const listRequests = vi.fn()
  const answeredRequests = vi.fn<(request: CheckRequest) => void>()
  server.use(
    http.get('/api/shopping-list', () => {
      listRequests()
      return HttpResponse.json(items.map((item) => {
        const answer = answeredRequests.mock.calls.find(([request]) => request.ingredientId === (item as CheckRequest).ingredientId)
        return answer === undefined ? item : { ...item, checkedAt: answer[0].tappedAt }
      }))
    }),
    http.put('/api/shopping-list/items/:ingredientId/check', async ({ params, request }) => {
      const { tappedAt } = (await request.json()) as { tappedAt: string }
      const checkRequest = { ingredientId: String(params.ingredientId), tappedAt }
      checkRequests(checkRequest)
      await answerCheck(checkRequest.ingredientId)
      answeredRequests(checkRequest)
      return new HttpResponse(null, { status: 204 })
    }),
  )
  return { checks, listRequests }
}

const tap = async (name: string) => {
  fireEvent.click(await screen.findByRole('button', { name: new RegExp(`^${name}`) }))
}

// @US-303-happy-path
describe('Einkaufsliste-Seite: Abhaken', () => {
  afterEach(() => { vi.useRealTimers() })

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
    // UI-Entwurf: Die abgehakte Kachel ist in diesem Lauf nicht antippbar
    expect(within(screen.getByRole('list', { name: 'Abgehakt' })).queryAllByRole('button')).toEqual([])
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
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-03-01T10:00:00Z'))
    const eierGate = gate()
    const { checks, listRequests } = serveShoppingList(threeItems, (id) => (id === eierId ? eierGate.opened : Promise.resolve()))
    const { queryClient } = renderApp('/shopping-list')

    // When: ich auf den offenen Eintrag "Eier" klicke
    await tap('Eier')
    // And: ich auf den offenen Eintrag "Mehl" klicke, solange die Antwort für "Eier" aussteht
    vi.setSystemTime(new Date('2026-03-01T10:00:05Z'))
    await tap('Mehl')

    // Then: solange die Antwort für "Eier" aussteht, steht offen nur Milch, "Abgehakt" zeigt Mehl, dann Eier
    await waitFor(() => { expect(checks()).toHaveLength(2) })
    expect(listedItems()).toEqual([milch])
    expect(listedItems('Abgehakt')).toEqual([mehl, eier])
    // MUI markiert eine gesperrte Kachel (div, kein Formular-Element) mit aria-disabled; toBeEnabled sähe das nicht
    expect(screen.getByRole('button', { name: /^Milch/ })).not.toHaveAttribute('aria-disabled', 'true')

    // And: nach der Antwort für "Eier" bleibt der Stand, und die Liste wurde nicht neu geladen
    eierGate.open()
    // Der Stand gilt schon vor der Antwort (Überlagerung); geprüft wird erst, wenn die Antwort verarbeitet ist und
    //   kein Abruf mehr läuft – sonst wäre die Prüfung auch bei einem Neuladen nach der Antwort grün
    await waitFor(() => { expect([queryClient.isMutating(), queryClient.isFetching()]).toEqual([0, 0]) })
    expect(listedItems('Abgehakt')).toEqual([mehl, eier])
    expect(listedItems()).toEqual([milch])
    // ADR-S164-1: Eine Antwort lädt die Liste nicht neu – der Server kennt "Eier" erst jetzt, eine neu geladene Liste
    //   könnte eine andere noch ausstehende Änderung zurückspringen lassen
    expect(listRequests).toHaveBeenCalledTimes(1)
  })

  // ADR-S106-3
  // Vertrag aus dem Kopf von features/shopping-lists-us-303.feature, Abschnitt „Regeln“: „Trifft die Antwort einer
  // Anfrage ein, während eine andere noch aussteht, bleibt deren Kachel, wo sie ist – auch wenn die Liste dabei neu
  // geladen wird und der Server den anderen Tipp noch nicht kennt“ (ADR-S164-1). Kein Szenario treibt den Test.
  it('ShoppingListPage_ResponseArrivesWhileOtherPending_ListReload_KeepsPendingTileInPlace', async () => {
    // Given: der Server beantwortet "Eier" nicht und "Mehl" sofort; seine Liste führt nur "Mehl" als abgehakt
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date('2026-03-01T10:00:00Z'))
    const eierGate = gate()
    const { listRequests } = serveShoppingList(threeItems, (id) => (id === eierId ? eierGate.opened : Promise.resolve()))
    const { queryClient } = renderApp('/shopping-list')
    await tap('Eier')
    vi.setSystemTime(new Date('2026-03-01T10:00:05Z'))
    await tap('Mehl')
    // Die Antwort für "Mehl" ist beim Client verarbeitet, nur die für "Eier" steht aus
    await waitFor(() => { expect(queryClient.isMutating()).toBe(1) })

    // When: die Liste wird neu geladen, während "Eier" aussteht
    await act(() => queryClient.refetchQueries())

    // Then: die Liste wurde neu geladen, und "Eier" bleibt abgehakt, wo es war
    expect(listRequests).toHaveBeenCalledTimes(2)
    expect(listedItems('Abgehakt')).toEqual([mehl, eier])
    expect(listedItems()).toEqual([milch])
    // Aufräumen: die zurückgehaltene Antwort freigeben und abwarten, damit sie nicht in den nächsten Test läuft
    eierGate.open()
    await waitFor(() => { expect(queryClient.isMutating()).toBe(0) })
  })

  // ADR-S106-3
  // Vertrag aus dem Kopf von features/shopping-lists-us-303.feature, Abschnitt „Regeln“: „Nach Namen sortiert nur der
  // Server“ (ADR-S142-1) – das Gerät teilt die Einträge nur auf die beiden Bereiche auf. Kein Szenario treibt den
  // Test: Alle übrigen Fixtures kommen schon alphabetisch, ein Gerät, das selbst nach Namen sortiert, fiele dort nicht auf.
  it('ShoppingListPage_OpenArea_KeepsServerOrderNotAlphabetical', async () => {
    // Given: der Server liefert die offenen Einträge in der Reihenfolge Salz, Eier, Milch, Mehl (nicht alphabetisch)
    serveShoppingList([salzItem, eierItem, milchItem, mehlItem])

    // When: ich zur Einkaufsliste navigiere
    renderApp('/shopping-list')

    // Then: die Einträge stehen in der Reihenfolge des Servers
    await screen.findByRole('list', { name: 'Einkaufsliste' })
    expect(listedItems()).toEqual([salz, eier, milch, mehl])
  })

  // ADR-S106-3
  // Vertrag aus dem Kopf von features/shopping-lists-us-303.feature, Abschnitt „Regeln“: „Den Bereich „Abgehakt“
  // ordnet das Gerät selbst nach dem Tipp-Zeitpunkt“ (ADR-S164-1). Kein Szenario treibt den Test: Die Zeitpunkte
  // kommen mit unterschiedlicher Zeitzone vom Server und werden als Zeitpunkte verglichen, nicht als Text.
  it('ShoppingListPage_CheckedArea_OrdersByInstantNotByText_TieKeepsServerOrder', async () => {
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
    expect(listedItems('Abgehakt')).toEqual([salz, eier, mehl])
    expect(listedItems()).toEqual([milch])
  })

  // ADR-S106-3
  // Vertrag aus dem Kopf von features/shopping-lists-us-303.feature: „Abhaken und Zurückholen zeigen keinen Toast und
  // keinen Ladezustand – der Zustandswechsel ist das Feedback“ (UX-Guideline „Sichtbares Feedback“, Regel 1).
  // Kein Szenario treibt den Test.
  it('ShoppingListPage_TapOpenItem_ShowsNeitherLoadingStateNorToast', async () => {
    // Given: der Server beantwortet das Abhaken erst, wenn der Test es freigibt
    const checkGate = gate()
    const { checks } = serveShoppingList(pancakeItems, () => checkGate.opened)
    renderApp('/shopping-list')

    // When: ich auf den offenen Eintrag "Mehl" klicke
    await tap('Mehl')

    // Then: bei ausstehender Antwort steht Mehl schon im Bereich "Abgehakt"; es gibt weder Spinner noch Meldung
    await waitFor(() => { expect(checks()).toHaveLength(1) })
    expect(listedItems('Abgehakt')).toEqual([mehl])
    expect(screen.queryByRole('progressbar')).not.toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
    expect(screen.queryByRole('status')).not.toBeInTheDocument()

    // And: nach der Antwort ist der Eintrag abgehakt, und auch dann gibt es keine Meldung
    checkGate.open()
    await waitFor(() => { expect(listedItems('Abgehakt')).toEqual([mehl]) })
    expect(screen.queryByRole('progressbar')).not.toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
  })

  // ADR-S166-1
  // Survivor-Test nach der Freigabe: Der Body des PUT ist JSON; der Server bindet ihn nur mit diesem Content-Type.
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
})
