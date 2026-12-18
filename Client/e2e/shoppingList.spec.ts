import type { APIRequestContext, Page } from '@playwright/test'
import { test, expect } from './fixtures'
import { holdNextRequest } from './holdRequest'
import { waitForRender } from './waitForRender'
import { planRecipeViaApi, unplanRecipeViaApi } from './api/plannedRecipesApi'
import { seedRecipesWithIngredientsViaApi, seedRecipesWithSaltViaApi } from './api/recipesApi'
import { generateShoppingListViaApi } from './api/shoppingListApi'
import { exactly } from './exactText'
import { navEntry } from './pages/navigation'
import {
  clickToShoppingList, noPlannedRecipesHint, plannedEntries, toRecipeListLink, toShoppingListButton, transferFromPlannedPage,
} from './pages/plannedRecipesPage'
import {
  emptyShoppingListHint, expectShoppingList, expectShoppingListPage, shoppingListItems, toPlannedRecipesLink,
} from './pages/shoppingListPage'
import type { ShoppingListRow } from './pages/shoppingListPage'

// Das geschützte Leerzeichen zwischen Zahl und Einheit.
const nbsp = String.fromCodePoint(0xa0)

// Given: das Rezept "Pfannkuchen" mit der Zutat "<Zeile Pfannkuchen>" ist vorgemerkt / And: das Rezept "Waffeln" mit
// der Zutat "<Zeile Waffeln>" ist vorgemerkt – die gemeinsame Vorbedingung der beiden Grundrisse.
async function planPancakesAndWaffles(request: Readonly<APIRequestContext>, pancakesLine: string, wafflesLine: string): Promise<void> {
  const ids = await seedRecipesWithIngredientsViaApi(
    request,
    { title: 'Pfannkuchen', lines: [pancakesLine] },
    { title: 'Waffeln', lines: [wafflesLine] },
  )
  await Promise.all(ids.map((id) => planRecipeViaApi(request, id)))
}

// Given: das Rezept "Pfannkuchen" mit <Zeilen> ist vorgemerkt / And: danach sind zusätzlich 11 Rezepte mit je
// "9999,999 g Mehl" vorgemerkt – ihre Summe sprengt die Mengengrenze, das Übernehmen scheitert. Alle Rezepte entstehen
// in einem Aufruf (jede Zutat wird einmal angelegt); vorgemerkt werden die elf erst mit `planHeavyRecipes`,
// nacheinander.
async function seedPancakesAndHeavyRecipes(request: Readonly<APIRequestContext>, pancakesLines: readonly string[]) {
  const heavyRecipes = Array.from({ length: 11 }, (_, index) => ({ title: `Großbrot ${String(index + 1)}`, lines: ['9999,999 g Mehl'] }))
  const [pancakesId, ...heavyIds] = await seedRecipesWithIngredientsViaApi(request, { title: 'Pfannkuchen', lines: pancakesLines }, ...heavyRecipes)
  const planHeavyRecipes = () => heavyIds.reduce(async (previous, id) => {
    await previous
    await planRecipeViaApi(request, id)
  }, Promise.resolve())
  return { pancakesId, planHeavyRecipes }
}

// @US-201-happy-path
test.describe('US201_HappyPath: Einkaufsliste', () => {
  // Szenario: Eine noch nie gefüllte Einkaufsliste zeigt einen Hinweis
  test('US201_HappyPath_GetShoppingList_NeverFilled_ShowsHintAndLinkToPlannedRecipes', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" ist vorgemerkt
    const [pancakesId] = await seedRecipesWithSaltViaApi(request, 'Pfannkuchen')
    await planRecipeViaApi(request, pancakesId)

    // And: die Einkaufsliste ist leer (DB-Reset der Auto-Fixture)

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // Then: sehe ich den Hinweis "Die Einkaufsliste ist leer." und den Link "Zu den vorgemerkten Rezepten"
    await expect(page.getByRole('heading', { level: 1, name: 'Einkaufsliste' })).toBeVisible()
    await expect(emptyShoppingListHint(page)).toBeVisible()
    await expect(toPlannedRecipesLink(page)).toBeVisible()

    // When: ich auf "Zu den vorgemerkten Rezepten" klicke
    await toPlannedRecipesLink(page).click()

    // Then: zeigt die Vorgemerkt-Seite genau das Rezept "Pfannkuchen" – „genau“ schließt den Leerzustand-Hinweis aus
    await expect(page.getByRole('heading', { level: 1, name: 'Vorgemerkt' })).toBeVisible()
    await expect(plannedEntries(page)).toHaveText([exactly('Pfannkuchen')])
    await expect(noPlannedRecipesHint(page)).toBeHidden()
  })
})

// @US-201-happy-path
test.describe('US201_HappyPath: Übernehmen', () => {
  // Szenario: Die Zutaten der vorgemerkten Rezepte alphabetisch auf die Einkaufsliste übernehmen
  test('US201_HappyPath_GenerateShoppingList_TwoPlannedRecipes_ShowsIngredientsAlphabetically', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit den Zutaten "250 g Mehl", "0,5 l Milch" und "3 Stück Eier" ist vorgemerkt
    // And: das Rezept "Kartoffelsuppe" mit den Zutaten "1000 g Kartoffeln" und "Salz" ist vorgemerkt
    // And: das Rezept "Linsensalat" mit der Zutat "200 g Linsen" existiert und ist nicht vorgemerkt
    const [pancakesId, soupId] = await seedRecipesWithIngredientsViaApi(
      request,
      { title: 'Pfannkuchen', lines: ['250 g Mehl', '0,5 l Milch', '3 Stück Eier'] },
      { title: 'Kartoffelsuppe', lines: ['1000 g Kartoffeln', 'Salz'] },
      { title: 'Linsensalat', lines: ['200 g Linsen'] },
    )
    await planRecipeViaApi(request, pancakesId)
    await planRecipeViaApi(request, soupId)

    // And: die Einkaufsliste ist leer (DB-Reset der Auto-Fixture)

    // When: ich zur Vorgemerkt-Seite navigiere / And: ich auf "Auf die Einkaufsliste" klicke
    await transferFromPlannedPage(page)

    // Then: sehe ich die Einkaufsliste
    await expectShoppingListPage(page)

    // And: zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge
    const expected: readonly ShoppingListRow[] = [
      { name: 'Eier', quantity: '3 Stück' },
      { name: 'Kartoffeln', quantity: '1000 g' },
      { name: 'Mehl', quantity: '250 g' },
      { name: 'Milch', quantity: '0,5 l' },
      { name: 'Salz', quantity: '–' },
    ]
    await expectShoppingList(page, expected)

    // When: ich die Seite neu lade
    await page.reload()

    // Then: zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    await expectShoppingList(page, expected)

    // When: ich in der Navigationsleiste auf "Vorgemerkt" klicke
    await navEntry(page, 'Vorgemerkt').click()

    // Then: zeigt die Vorgemerkt-Seite genau die Rezepte "Kartoffelsuppe", "Pfannkuchen" in dieser Reihenfolge
    await expect(plannedEntries(page)).toHaveText([exactly('Kartoffelsuppe'), exactly('Pfannkuchen')])
  })

  // Szenario: Dieselbe Zutat aus mehreren Rezepten steht einmal mit der Gesamtmenge da
  test('US201_HappyPath_GenerateShoppingList_SameIngredientInTwoRecipes_ShowsOneEntryWithTotal', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit den Zutaten "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    // And: das Rezept "Waffeln" mit den Zutaten "300 g Mehl" und "100 g Butter" ist vorgemerkt
    const ids = await seedRecipesWithIngredientsViaApi(
      request,
      { title: 'Pfannkuchen', lines: ['250 g Mehl', '0,5 l Milch'] },
      { title: 'Waffeln', lines: ['300 g Mehl', '100 g Butter'] },
    )
    await Promise.all(ids.map((id) => planRecipeViaApi(request, id)))

    // When: ich zur Vorgemerkt-Seite navigiere / And: ich auf "Auf die Einkaufsliste" klicke
    await transferFromPlannedPage(page)

    // Then: zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge
    await expectShoppingList(page, [
      { name: 'Butter', quantity: '100 g' },
      { name: 'Mehl', quantity: '550 g' },
      { name: 'Milch', quantity: '0,5 l' },
    ])
  })

  // Szenario: Die Einkaufsliste bleibt bis zum erneuten Übernehmen unverändert, das sie dann ersetzt
  test('US201_HappyPath_GenerateShoppingList_PlannedRecipesChangedAfterwards_KeepsListUntilReplaced', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit den Zutaten "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    // And: das Rezept "Kartoffelsuppe" mit den Zutaten "1000 g Kartoffeln" und "Salz" ist vorgemerkt
    // And: das Rezept "Linsensalat" mit der Zutat "200 g Linsen" existiert
    const [pancakesId, soupId, lentilsId] = await seedRecipesWithIngredientsViaApi(
      request,
      { title: 'Pfannkuchen', lines: ['250 g Mehl', '0,5 l Milch'] },
      { title: 'Kartoffelsuppe', lines: ['1000 g Kartoffeln', 'Salz'] },
      { title: 'Linsensalat', lines: ['200 g Linsen'] },
    )
    await planRecipeViaApi(request, pancakesId)
    await planRecipeViaApi(request, soupId)

    // And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    await generateShoppingListViaApi(request)

    // And: danach ist "Kartoffelsuppe" nicht mehr vorgemerkt und "Linsensalat" vorgemerkt
    await unplanRecipeViaApi(request, soupId)
    await planRecipeViaApi(request, lentilsId)

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // Then: zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge
    await expectShoppingList(page, [
      { name: 'Kartoffeln', quantity: '1000 g' },
      { name: 'Mehl', quantity: '250 g' },
      { name: 'Milch', quantity: '0,5 l' },
      { name: 'Salz', quantity: '–' },
    ])

    // When: ich in der Navigationsleiste auf "Vorgemerkt" klicke / And: ich auf "Auf die Einkaufsliste" klicke
    await navEntry(page, 'Vorgemerkt').click()
    await clickToShoppingList(page)

    // Then: zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge
    const replaced: readonly ShoppingListRow[] = [
      { name: 'Linsen', quantity: '200 g' },
      { name: 'Mehl', quantity: '250 g' },
      { name: 'Milch', quantity: '0,5 l' },
    ]
    await expectShoppingList(page, replaced)

    // When: ich die Seite neu lade
    await page.reload()

    // Then: zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    await expectShoppingList(page, replaced)
  })

  // Szenario: „Auf die Einkaufsliste" ist gesperrt, solange das Übernehmen läuft
  test('US201_HappyPath_GenerateShoppingList_ResponsePending_ButtonDisabledThenShowsList', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit der Zutat "250 g Mehl" ist vorgemerkt
    const [pancakesId] = await seedRecipesWithIngredientsViaApi(request, { title: 'Pfannkuchen', lines: ['250 g Mehl'] })
    await planRecipeViaApi(request, pancakesId)
    // „solange die Antwort aussteht": das Übernehmen (POST) bleibt zurückgehalten, bis der Test es freigibt
    const generate = await holdNextRequest(page, '/api/shopping-list/generate', 'POST')

    // When: ich zur Vorgemerkt-Seite navigiere / And: ich auf "Auf die Einkaufsliste" klicke – der Klick setzt einen
    //   bedienbaren Button voraus (Playwright-Actionability), „deaktiviert" ist also ein Übergang.
    await transferFromPlannedPage(page)

    // Then: ist "Auf die Einkaufsliste" deaktiviert, solange die Antwort aussteht. Kein Warten auf `arrived` davor:
    //   Löst der Klick nichts aus, meldet diese Prüfung den bedienbaren Button, statt dass der Test bis zum Timeout hängt.
    await expect(toShoppingListButton(page)).toBeDisabled()
    await generate.complete()

    // And: sehe ich danach die Einkaufsliste
    await expectShoppingListPage(page)

    // And: zeigt die Einkaufsliste genau den Eintrag "Mehl" mit der Menge "250 g"
    await expectShoppingList(page, [{ name: 'Mehl', quantity: '250 g' }])
  })
})

// @US-201-edge-case
test.describe('US201_EdgeCase: Übernehmen', () => {
  // Beispiel-Spalten = Spalten der Beispieltabelle im Feature-File.
  const withoutQuantityExamples = [
    { pancakesLine: '50 g Zucker', wafflesLine: 'Zucker', name: 'Zucker', quantity: '50 g' },
    { pancakesLine: 'Zucker', wafflesLine: '50 g Zucker', name: 'Zucker', quantity: '50 g' },
    { pancakesLine: 'Salz', wafflesLine: 'Salz', name: 'Salz', quantity: '–' },
  ] as const
  withoutQuantityExamples.forEach(({ pancakesLine, wafflesLine, name, quantity }) => {
    // Szenario: Zutaten ohne Menge auf der Einkaufsliste
    // Beispiel: alle
    test(`US201_EdgeCase_GenerateShoppingList_IngredientWithoutQuantity_ShowsTotalOrNoQuantity (${pancakesLine} + ${wafflesLine})`, async ({ page, request }) => {
      // Given: das Rezept "Pfannkuchen" mit der Zutat "<Zeile Pfannkuchen>" ist vorgemerkt
      // And: das Rezept "Waffeln" mit der Zutat "<Zeile Waffeln>" ist vorgemerkt
      await planPancakesAndWaffles(request, pancakesLine, wafflesLine)

      // When: ich zur Vorgemerkt-Seite navigiere / And: ich auf "Auf die Einkaufsliste" klicke
      await transferFromPlannedPage(page)

      // Then: zeigt die Einkaufsliste genau den Eintrag "<Zutat>" mit der Menge "<Menge>"
      await expectShoppingList(page, [{ name, quantity }])
    })
  })

  // Beispiel-Spalten = Spalten der Beispieltabelle im Feature-File; `fall` ist die Spalte „Fall“.
  const notationExamples = [
    { pancakesLine: '0,1 l Milch', wafflesLine: '0,2 l Milch', name: 'Milch', quantity: '0,3 l', fall: 'exakt dezimal addiert' },
    { pancakesLine: '0,125 l Milch', wafflesLine: '0,375 l Milch', name: 'Milch', quantity: '0,5 l', fall: 'keine Nullen am Ende' },
    { pancakesLine: '0,5 l Milch', wafflesLine: '0,5 l Milch', name: 'Milch', quantity: '1 l', fall: 'ganze Zahl ohne Komma' },
    { pancakesLine: '0,125 l Milch', wafflesLine: '0,25 l Milch', name: 'Milch', quantity: '0,375 l', fall: 'drei Nachkommastellen bleiben' },
    { pancakesLine: '6000 g Mehl', wafflesLine: '5000 g Mehl', name: 'Mehl', quantity: '11000 g', fall: 'über dem Rezept-Maximum, ohne Tausenderpunkt' },
  ] as const
  notationExamples.forEach(({ pancakesLine, wafflesLine, name, quantity, fall }) => {
    // Szenario: Gesamtmengen stehen in deutscher Schreibweise da
    // Beispiel: alle
    test(`US201_EdgeCase_GenerateShoppingList_TotalQuantity_ShowsGermanNotation (${fall})`, async ({ page, request }) => {
      // Given: das Rezept "Pfannkuchen" mit der Zutat "<Zeile Pfannkuchen>" ist vorgemerkt
      // And: das Rezept "Waffeln" mit der Zutat "<Zeile Waffeln>" ist vorgemerkt
      await planPancakesAndWaffles(request, pancakesLine, wafflesLine)

      // When: ich zur Vorgemerkt-Seite navigiere / And: ich auf "Auf die Einkaufsliste" klicke
      await transferFromPlannedPage(page)

      // Then: zeigt die Einkaufsliste genau den Eintrag "<Zutat>" mit der Menge "<Menge>"
      await expectShoppingList(page, [{ name, quantity }])
    })
  })

  // Szenario: Ohne Vormerkungen bietet die Vorgemerkt-Seite kein Übernehmen an
  test('US201_EdgeCase_GenerateShoppingList_NothingPlanned_OffersNoButton', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" existiert
    await seedRecipesWithSaltViaApi(request, 'Pfannkuchen')

    // And: kein Rezept ist vorgemerkt (DB-Reset der Auto-Fixture)

    // When: ich zur Vorgemerkt-Seite navigiere
    await page.goto('/planned')

    // Then: sehe ich den Hinweis "Noch keine Rezepte vorgemerkt." und den Link "Zur Rezept-Liste"
    await expect(noPlannedRecipesHint(page)).toBeVisible()
    await expect(toRecipeListLink(page)).toBeVisible()

    // And: sehe ich keinen Button "Auf die Einkaufsliste" – erst nach dem Hinweis geprüft, der die geladene Antwort
    //   belegt; derselbe Locator wie beim Klick (Step-Hinweis im Feature-Kopf).
    await expect(toShoppingListButton(page)).toHaveCount(0)
  })

  // Szenario: Nach erneutem Übernehmen erscheint die bisherige Liste auch nicht kurz
  test('US201_EdgeCase_GenerateAgain_WhileListLoads_ShowsNoOldEntries', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit der Zutat "250 g Mehl" ist vorgemerkt
    // And: das Rezept "Kartoffelsuppe" mit der Zutat "1000 g Kartoffeln" ist vorgemerkt
    const [pancakesId, soupId] = await seedRecipesWithIngredientsViaApi(
      request,
      { title: 'Pfannkuchen', lines: ['250 g Mehl'] },
      { title: 'Kartoffelsuppe', lines: ['1000 g Kartoffeln'] },
    )
    await planRecipeViaApi(request, pancakesId)
    await planRecipeViaApi(request, soupId)

    // And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    await generateShoppingListViaApi(request)

    // And: danach ist "Kartoffelsuppe" nicht mehr vorgemerkt
    await unplanRecipeViaApi(request, soupId)

    // And: ich habe die Einkaufsliste geöffnet – erst mit den geladenen Einträgen liegt die bisherige Liste vor
    await page.goto('/shopping-list')
    await expectShoppingList(page, [{ name: 'Kartoffeln', quantity: '1000 g' }, { name: 'Mehl', quantity: '250 g' }])

    // When: ich in der Navigationsleiste auf "Vorgemerkt" klicke / And: ich auf "Auf die Einkaufsliste" klicke –
    //   „solange die Einkaufsliste lädt": ihr Abruf nach dem Übernehmen bleibt zurückgehalten
    await navEntry(page, 'Vorgemerkt').click()
    const list = await holdNextRequest(page, '/api/shopping-list', 'GET')
    await clickToShoppingList(page)

    // Then: sehe ich, solange die Einkaufsliste lädt, keinen ihrer Einträge – geprüft auf der Einkaufsliste, nachdem
    //   der Abruf läuft und die Seite gerendert ist
    await list.arrived
    await expectShoppingListPage(page)
    await waitForRender(page)
    await expect(shoppingListItems(page)).toHaveCount(0)

    // And: zeigt die Einkaufsliste danach genau den Eintrag "Mehl" mit der Menge "250 g"
    await list.complete()
    await expectShoppingList(page, [{ name: 'Mehl', quantity: '250 g' }])
  })

  // Szenario: Ist beim Übernehmen nichts mehr vorgemerkt, wird die Einkaufsliste leer
  test('US201_EdgeCase_Generate_NothingPlannedAnymore_EmptiesShoppingList', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit der Zutat "250 g Mehl" ist vorgemerkt
    const [pancakesId] = await seedRecipesWithIngredientsViaApi(request, { title: 'Pfannkuchen', lines: ['250 g Mehl'] })
    await planRecipeViaApi(request, pancakesId)

    // And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    await generateShoppingListViaApi(request)

    // And: ich habe die Vorgemerkt-Seite geöffnet
    await page.goto('/planned')
    await expect(plannedEntries(page)).toHaveCount(1)

    // And: die Vormerkung von "Pfannkuchen" wird danach auf einem anderen Gerät aufgehoben – über die API, die Seite
    //   zeigt sie weiter
    await unplanRecipeViaApi(request, pancakesId)

    // When: ich auf "Auf die Einkaufsliste" klicke
    await clickToShoppingList(page)

    // Then: sehe ich die Einkaufsliste
    await expectShoppingListPage(page)

    // And: sehe ich den Hinweis "Die Einkaufsliste ist leer." und den Link "Zu den vorgemerkten Rezepten"
    await expect(emptyShoppingListHint(page)).toBeVisible()
    await expect(toPlannedRecipesLink(page)).toBeVisible()
  })

  // Beispiel-Spalte „Ort“ = Spalte der Beispieltabelle im Feature-File; `open` öffnet den Ort, `texts` liest die
  // Einträge dort ungekürzt – das geschützte Leerzeichen bleibt im Text erhalten.
  const noBreakExamples = [
    {
      ort: 'die Einkaufsliste',
      open: async (page: Readonly<Page>) => { await page.goto('/shopping-list') },
      // Name und Menge sind eigene Blöcke der Kachel; innerText trennt sie durch eine Leerzeile, die hier entfällt.
      texts: async (page: Readonly<Page>) => (await shoppingListItems(page).allInnerTexts())
        .map((text) => text.split('\n').filter((line) => line.trim() !== '').join('\n')),
      expected: [`Mehl\n250${nbsp}g`],
    },
    {
      ort: 'die Detailansicht von "Pfannkuchen"',
      open: async (page: Readonly<Page>, pancakesId: string) => { await page.goto(`/recipes/${pancakesId}`) },
      texts: (page: Readonly<Page>) => page.getByRole('list', { name: 'Zutaten' }).getByRole('listitem').allInnerTexts(),
      expected: [`250${nbsp}g Mehl`],
    },
  ] as const
  noBreakExamples.forEach(({ ort, open, texts, expected }) => {
    // Szenario: Zahl und Einheit einer Menge brechen nicht auseinander
    // Beispiel: alle
    test(`US201_EdgeCase_Quantity_NumberAndUnit_SeparatedByNoBreakSpace (${ort})`, async ({ page, request }) => {
      // Given: das Rezept "Pfannkuchen" mit der Zutat "250 g Mehl" ist vorgemerkt
      const [pancakesId] = await seedRecipesWithIngredientsViaApi(request, { title: 'Pfannkuchen', lines: ['250 g Mehl'] })
      await planRecipeViaApi(request, pancakesId)

      // And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
      await generateShoppingListViaApi(request)

      // When: ich <Ort> öffne
      await open(page, pancakesId)

      // Then: stehen bei "Mehl" die Zahl "250" und die Einheit "g" untrennbar beieinander – ein geschütztes Leerzeichen
      await expect.poll(() => texts(page)).toEqual(expected)
    })
  })

  // Szenario: Nach dem Übernehmen stehen die Vormerkungen ohne Warten da
  test('US201_EdgeCase_Generate_ThenBackToPlannedPage_ShowsPlannedRecipesWhileReloading', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit der Zutat "250 g Mehl" ist vorgemerkt
    const [pancakesId] = await seedRecipesWithIngredientsViaApi(request, { title: 'Pfannkuchen', lines: ['250 g Mehl'] })
    await planRecipeViaApi(request, pancakesId)

    // When: ich zur Vorgemerkt-Seite navigiere / And: ich auf "Auf die Einkaufsliste" klicke
    await transferFromPlannedPage(page)
    await expectShoppingList(page, [{ name: 'Mehl', quantity: '250 g' }])

    // And: ich in der Navigationsleiste auf "Vorgemerkt" klicke – „solange die Vormerkungen neu laden": ihr erneuter
    //   Abruf bleibt zurückgehalten
    const planned = await holdNextRequest(page, '/api/planned-recipes', 'GET')
    await navEntry(page, 'Vorgemerkt').click()

    // Then: zeigt die Vorgemerkt-Seite, solange die Vormerkungen neu laden, genau das Rezept "Pfannkuchen"
    await planned.arrived
    await expect(plannedEntries(page)).toHaveText([exactly('Pfannkuchen')])
    await planned.complete()
  })

  // Szenario: Die Einkaufsliste sortiert Umlaute und Kleinschreibung wie im Wörterbuch
  test('US201_EdgeCase_GenerateShoppingList_UmlautsAndLowercase_SortedLikeDictionary', async ({ page, request }) => {
    // Given: das Rezept "Gemüsepfanne" mit den Zutaten "1 Stück Zwiebel", "2 Stück Mohrrübe", "30 ml Öl",
    //   "1 Bund basilikum", "3 Stück Möhre", "10 g Mohn" und "4 Stück Apfel" ist vorgemerkt
    const [panId] = await seedRecipesWithIngredientsViaApi(request, {
      title: 'Gemüsepfanne',
      lines: ['1 Stück Zwiebel', '2 Stück Mohrrübe', '30 ml Öl', '1 Bund basilikum', '3 Stück Möhre', '10 g Mohn', '4 Stück Apfel'],
    })
    await planRecipeViaApi(request, panId)

    // When: ich zur Vorgemerkt-Seite navigiere / And: ich auf "Auf die Einkaufsliste" klicke
    await transferFromPlannedPage(page)

    // Then: zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge
    await expectShoppingList(page, [
      { name: 'Apfel', quantity: '4 Stück' },
      { name: 'basilikum', quantity: '1 Bund' },
      { name: 'Mohn', quantity: '10 g' },
      { name: 'Möhre', quantity: '3 Stück' },
      { name: 'Mohrrübe', quantity: '2 Stück' },
      { name: 'Öl', quantity: '30 ml' },
      { name: 'Zwiebel', quantity: '1 Stück' },
    ])
  })

  // Szenario: Scheitert das Übernehmen, bleibt die bisherige Einkaufsliste
  test('US201_EdgeCase_Generate_TotalTooLarge_StaysOnPlannedPageAndKeepsList', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit den Zutaten "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    const { pancakesId, planHeavyRecipes } = await seedPancakesAndHeavyRecipes(request, ['250 g Mehl', '0,5 l Milch'])
    await planRecipeViaApi(request, pancakesId)

    // And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    await generateShoppingListViaApi(request)

    // And: danach sind zusätzlich 11 Rezepte mit je "9999,999 g Mehl" vorgemerkt
    await planHeavyRecipes()

    // When: ich zur Vorgemerkt-Seite navigiere / And: ich auf "Auf die Einkaufsliste" klicke
    const generated = page.waitForResponse((r) => r.request().method() === 'POST' && new URL(r.url()).pathname === '/api/shopping-list/generate')
    await transferFromPlannedPage(page)

    // Then: bin ich nach der Antwort weiter auf der Vorgemerkt-Seite – geprüft, nachdem die Antwort verarbeitet ist
    expect((await generated).ok()).toBe(false)
    await waitForRender(page)
    await expect(page).toHaveURL(/\/planned$/)
    await expect(page.getByRole('heading', { level: 1, name: 'Vorgemerkt' })).toBeVisible()

    // When: ich in der Navigationsleiste auf "Einkaufsliste" klicke
    await navEntry(page, 'Einkaufsliste').click()

    // Then: zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge
    await expectShoppingList(page, [{ name: 'Mehl', quantity: '250 g' }, { name: 'Milch', quantity: '0,5 l' }])
  })

  // Szenario: Scheitert das Übernehmen, ist „Auf die Einkaufsliste" wieder bedienbar
  test('US201_EdgeCase_Generate_TotalTooLarge_ButtonUsableAgainAfterResponse', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit der Zutat "250 g Mehl" ist vorgemerkt
    const { pancakesId, planHeavyRecipes } = await seedPancakesAndHeavyRecipes(request, ['250 g Mehl'])
    await planRecipeViaApi(request, pancakesId)

    // And: danach sind zusätzlich 11 Rezepte mit je "9999,999 g Mehl" vorgemerkt
    await planHeavyRecipes()
    // Das Übernehmen (POST) bleibt zurückgehalten, bis der Test es freigibt: „wieder bedienbar" ist ein Übergang
    //   gesperrt → frei, und die Sperre wird vorher gesehen.
    const generate = await holdNextRequest(page, '/api/shopping-list/generate', 'POST')

    // When: ich zur Vorgemerkt-Seite navigiere / And: ich auf "Auf die Einkaufsliste" klicke
    await transferFromPlannedPage(page)
    await expect(toShoppingListButton(page)).toBeDisabled()

    // Then: ist "Auf die Einkaufsliste" nach der Antwort wieder bedienbar – die Antwort ist der Fehler
    await generate.complete()
    await expect(toShoppingListButton(page)).toBeEnabled()
  })
})
