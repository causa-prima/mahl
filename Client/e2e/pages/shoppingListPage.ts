import { expect } from '../fixtures'
import type { Locator, Page } from '@playwright/test'
import { exactly } from '../exactText'
import { planRecipeViaApi } from '../api/plannedRecipesApi'
import { seedRecipesWithIngredientsViaApi } from '../api/recipesApi'
import { generateShoppingListViaApi } from '../api/shoppingListApi'
import type { TouchTargetPageDefinition } from './touchTargetPage'

// Der Leerzustand-Hinweis der Einkaufsliste.
export function emptyShoppingListHint(page: Readonly<Page>) {
  return page.getByText('Die Einkaufsliste ist leer.')
}

// Der Link des Leerzustands zur Vorgemerkt-Seite.
export function toPlannedRecipesLink(page: Readonly<Page>) {
  return page.getByRole('link', { name: 'Zu den vorgemerkten Rezepten' })
}

// Die offenen Einträge der Einkaufsliste: eine Liste, benannt nach der Überschrift der Seite.
export function shoppingListItems(page: Readonly<Page>) {
  return page.getByRole('list', { name: 'Einkaufsliste' }).getByRole('listitem')
}

// Die Überschrift des Bereichs „Abgehakt“ (features/shopping-lists-us-303.feature) – exakt dieser Text.
function checkedHeading(page: Readonly<Page>) {
  return page.getByRole('heading', { name: 'Abgehakt', exact: true })
}

// Der Hinweis „Alles abgehakt 🎉“ (features/shopping-lists-us-303.feature), gefunden über seinen Text ohne Emoji: So
// erfasst „sehe ich nicht den Hinweis“ auch eine abweichende Schreibweise.
export function allCheckedHint(page: Readonly<Page>) {
  return page.getByText('Alles abgehakt')
}

// „sehe ich den Hinweis "Alles abgehakt 🎉"“: sichtbar genau dieser Text, oberhalb der Überschrift „Abgehakt“
// (Step-Hinweis in features/shopping-lists-us-303.feature).
export async function expectAllCheckedHint(page: Readonly<Page>): Promise<void> {
  const hint = allCheckedHint(page)
  await expect(hint).toHaveText(exactly('Alles abgehakt 🎉'))
  const [hintBox, headingBox] = await Promise.all([hint.boundingBox(), checkedHeading(page).boundingBox()])
  expect(hintBox?.y ?? Infinity).toBeLessThan(headingBox?.y ?? -Infinity)
}

// „liest ein Screenreader den Hinweis als "X" vor“: der Hinweis im Barrierefreiheitsbaum – dort fehlt, was aria-hidden
// ausblendet. Ein Absatz wie der Leerzustand-Hinweis.
export async function expectAllCheckedHintReadAs(page: Readonly<Page>, text: string): Promise<void> {
  await expect(allCheckedHint(page)).toMatchAriaSnapshot(`- paragraph: ${text}`)
}

// Die abgehakten Einträge: eine eigene Liste, benannt nach der Überschrift ihres Bereichs.
function checkedShoppingListItems(page: Readonly<Page>) {
  return page.getByRole('list', { name: 'Abgehakt', exact: true }).getByRole('listitem')
}

// Ein Eintrag, wie das Feature-File ihn nennt: „–“ als Menge heißt, es ist keine Menge angezeigt. Der Bereich ist die
// optionale Spalte aus features/shopping-lists-us-303.feature; fehlt er, ist der Eintrag offen.
export type ShoppingListRow = { readonly section?: 'offen' | 'Abgehakt'; readonly name: string; readonly quantity: string }

type Section = NonNullable<ShoppingListRow['section']>

// Liest je Kachel einer Liste Name und Menge getrennt (Step-Hinweis in features/shopping-lists.feature): Die Kachel
// zeigt beide als eigene Zeilen (ADR-S067-1), ohne Menge nur die Namenszeile. Mehr als zwei Zeilen landen ungeteilt
// in der Menge und lassen den Vergleich scheitern, statt still eine Zeile zu verlieren.
async function readTiles(tiles: Readonly<Locator>, section: Section): Promise<readonly Required<ShoppingListRow>[]> {
  const texts = await tiles.allInnerTexts()
  return texts.map((text) => {
    const [name = '', ...quantity] = text.split('\n').filter((line) => line.trim() !== '')
    // Das geschützte Leerzeichen zwischen Zahl und Einheit liest sich wie ein gewöhnliches, so wie es das Szenario
    // schreibt („250 g“); dass es geschützt ist, prüft der eigene Test „Zahl und Einheit einer Menge brechen nicht
    // auseinander“ (shoppingList.spec.ts).
    return { section, name, quantity: quantity.length === 0 ? '–' : quantity.join('\n').replaceAll(String.fromCodePoint(0xa0), ' ') }
  })
}

// Beide Bereiche in Anzeigereihenfolge: erst die offenen Einträge, dann die abgehakten.
async function readShoppingList(page: Readonly<Page>): Promise<readonly Required<ShoppingListRow>[]> {
  return [...await readTiles(shoppingListItems(page), 'offen'), ...await readTiles(checkedShoppingListItems(page), 'Abgehakt')]
}

// „zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge“ – navigiert nicht selbst, prüft beide Bereiche
// vollständig und schließt den Leerzustand aus (Step-Hinweise in features/shopping-lists.feature und
// features/shopping-lists-us-303.feature). Ohne abgehakte Zeile fehlt der Bereich „Abgehakt“ samt Überschrift.
export async function expectShoppingList(page: Readonly<Page>, rows: readonly ShoppingListRow[]): Promise<void> {
  const expected = rows.map(({ section = 'offen', name, quantity }) => ({ section, name, quantity }))
  await expect.poll(() => readShoppingList(page)).toEqual(expected)
  // Ternär statt if/else: ESLint functional/no-conditional-statements verbietet if-Anweisungen.
  await (expected.some(({ section }) => section === 'Abgehakt')
    ? expect(checkedHeading(page)).toHaveText(exactly('Abgehakt'))
    : expect(checkedHeading(page)).toHaveCount(0))
  await expect(emptyShoppingListHint(page)).toBeHidden()
}

// Ein Tipp auf eine Kachel; `answered` erfüllt sich mit der Antwort des Servers auf das Abhaken bzw. Zurückholen.
export type Tap = { readonly answered: Promise<void> }

// Vor „ich die Seite neu lade“ und vor einem Klick in der Navigationsleiste wartet der Test auf `answered` (Step-Hinweis
// in features/shopping-lists-us-303.feature) – sonst bräche das Neuladen eine laufende Anfrage ab (Bekannte Grenzen).
// `answered` hängt an der Anfrage dieses Tipps, nicht an irgendeiner Antwort: Bei mehreren Tipps hintereinander
// erfüllte sonst die erste Antwort das Warten aller. Deshalb wartet die Funktion, bis ihre Anfrage abgeschickt ist –
// der nächste Tipp sieht dann nur noch seine eigene. `action` ist das letzte Pfadsegment der Route (ADR-S166-1,
// ADR-S168-1).
async function tapTile(page: Readonly<Page>, tiles: Readonly<Locator>, name: string, action: 'check' | 'uncheck'): Promise<Tap> {
  const route = new RegExp(`/api/shopping-list/items/[^/]+/${action}$`)
  const request = page.waitForRequest((r) => r.method() === 'PUT' && route.test(new URL(r.url()).pathname))
  await tiles.filter({ has: page.getByText(name, { exact: true }) }).getByRole('button').click()
  const sent = await request
  return { answered: sent.response().then(() => undefined) }
}

// „ich auf den offenen Eintrag "X" klicke“: die Kachel mit genau diesem Namen in der Liste der offenen Einträge.
export async function tapOpenItem(page: Readonly<Page>, name: string): Promise<Tap> {
  return tapTile(page, shoppingListItems(page), name, 'check')
}

// „ich auf den abgehakten Eintrag "X" klicke“: die Kachel mit genau diesem Namen im Bereich „Abgehakt“.
export async function tapCheckedItem(page: Readonly<Page>, name: string): Promise<Tap> {
  return tapTile(page, checkedShoppingListItems(page), name, 'uncheck')
}

// „sehe ich die Einkaufsliste“: die Seite unter ihrer Adresse, erkennbar an der Überschrift.
export async function expectShoppingListPage(page: Readonly<Page>): Promise<void> {
  await expect(page).toHaveURL(/\/shopping-list$/)
  await expect(page.getByRole('heading', { level: 1, name: 'Einkaufsliste' })).toBeVisible()
}

// Zustände der Einkaufsliste für die Touch-Target-Suite (Querschnitts-Verträge „Bedienbarkeit per Finger" in
// shopping-lists.feature und shopping-lists-us-303.feature). Der DB-Reset der Fixture lässt die Einkaufsliste leer;
// der Zustand „Liste" merkt danach ein Rezept vor, übernimmt über die API und lädt die Seite neu – mit einer Zutat
// ohne Menge, der niedrigsten Kachel (nur eine Textzeile); „gemischt" hakt
// einen der Einträge ab, „alles abgehakt" die übrigen.
export const shoppingListTouchTargets: TouchTargetPageDefinition = {
  name: 'Einkaufsliste',
  states: (page, request) => [
    {
      name: 'Leerzustand',
      reach: async () => {
        await page.goto('/shopping-list')
        await expect(toPlannedRecipesLink(page)).toBeVisible()
      },
    },
    {
      name: 'Liste',
      reach: async () => {
        const [pancakesId] = await seedRecipesWithIngredientsViaApi(request, { title: 'Pfannkuchen', lines: ['250 g Mehl', '0,5 l Milch', 'Salz'] })
        await planRecipeViaApi(request, pancakesId)
        await generateShoppingListViaApi(request)
        await page.reload()
        await expect(shoppingListItems(page)).toHaveCount(3)
      },
    },
    {
      name: 'gemischt',
      reach: async () => {
        const flour = await tapOpenItem(page, 'Mehl')
        await flour.answered
        await expect(checkedShoppingListItems(page)).toHaveCount(1)
      },
    },
    {
      name: 'alles abgehakt',
      reach: async () => {
        const milk = await tapOpenItem(page, 'Milch')
        const salt = await tapOpenItem(page, 'Salz')
        await Promise.all([milk.answered, salt.answered])
        await expect(allCheckedHint(page)).toBeVisible()
      },
    },
  ],
}
