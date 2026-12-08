import type { Page, Route } from '@playwright/test'

// Eine zurückgehaltene Anfrage: `arrived` erfüllt sich, sobald die Anfrage den Browser verlassen hat (sie läuft also
// wirklich); `complete` ist der Schritt „die Anfrage ist abgeschlossen".
export type HeldRequest = {
  readonly arrived: Promise<void>
  readonly complete: () => Promise<void>
}

// Given „… dauert spürbar" / „solange die Antwort aussteht": hält die nächste Anfrage mit dieser Methode an diesen
// Pfad zurück, bis der Test sie freigibt. „Während … noch läuft" ist so kein Wettlauf gegen eine feste Verzögerung –
// die Antwort käme sonst womöglich vor der Prüfung an. `complete` reicht die Anfrage an den Server weiter, wartet
// seine Antwort ab und entfernt erst dann den Handler: page.unroute reicht noch offene Anfragen seines Handlers
// sofort weiter. Eine weitere Anfrage braucht deshalb einen eigenen Aufruf.
export async function holdNextRequest(page: Readonly<Page>, path: string, method: string): Promise<HeldRequest> {
  const held = Promise.withResolvers<Route>()
  const hold = async (route: Readonly<Route>): Promise<void> => {
    if (route.request().method() !== method) { await route.fallback(); return }
    held.resolve(route)
  }
  await page.route(`**${path}`, hold)
  return {
    arrived: held.promise.then(() => undefined),
    complete: async () => {
      const route = await held.promise
      const response = page.waitForResponse((r) => r.request().method() === method && new URL(r.url()).pathname === path)
      await route.continue()
      await response
      await page.unroute(`**${path}`, hold)
    },
  }
}
