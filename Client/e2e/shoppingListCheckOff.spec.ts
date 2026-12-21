import type { APIRequestContext, Page } from '@playwright/test'
import { test, expect } from './fixtures'
import { planRecipeViaApi, unplanRecipeViaApi } from './api/plannedRecipesApi'
import { seedRecipesWithIngredientsViaApi } from './api/recipesApi'
import { checkItemsViaApi, generateShoppingListViaApi, shoppingListIdsViaApi } from './api/shoppingListApi'
import { expectNoLoadingIndicator, expectNoToast } from './feedback'
import { holdNextRequest } from './holdRequest'
import type { HeldRequest } from './holdRequest'
import { navEntry } from './pages/navigation'
import { transferFromPlannedPage } from './pages/plannedRecipesPage'
import {
  allCheckedHint, emptyShoppingListHint, expectAllCheckedHint, expectAllCheckedHintReadAs, expectShoppingList,
  expectShoppingListPage, tapCheckedItem, tapOpenItem, toPlannedRecipesLink,
} from './pages/shoppingListPage'
import type { ShoppingListRow, Tap } from './pages/shoppingListPage'
import { waitForRender } from './waitForRender'

// Given: das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl", "0,5 l Milch" und "Salz" ist vorgemerkt
// And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
async function pancakesOnShoppingList(request: Readonly<APIRequestContext>): Promise<void> {
  const [pancakesId] = await seedRecipesWithIngredientsViaApi(
    request,
    { title: 'Pfannkuchen', lines: ['3 Stück Eier', '250 g Mehl', '0,5 l Milch', 'Salz'] },
  )
  await planRecipeViaApi(request, pancakesId)
  await generateShoppingListViaApi(request)
}

// Given: das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
// And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
async function eggsFlourAndMilkOnShoppingList(request: Readonly<APIRequestContext>): Promise<void> {
  const [pancakesId] = await seedRecipesWithIngredientsViaApi(
    request,
    { title: 'Pfannkuchen', lines: ['3 Stück Eier', '250 g Mehl', '0,5 l Milch'] },
  )
  await planRecipeViaApi(request, pancakesId)
  await generateShoppingListViaApi(request)
}

type EggsPendingThenFlour = { readonly eggs: Tap; readonly eggsResponse: HeldRequest; readonly flour: Tap }

// When: ich auf den offenen Eintrag "Eier" klicke – die Antwort für "Eier" hält der Test zurück, eingerichtet vor dem
//   Klick (Step-Hinweis)
// And: ich auf den offenen Eintrag "Mehl" klicke, solange die Antwort für "Eier" aussteht
async function tapEggsThenFlourWhileEggsPending(
  page: Readonly<Page>,
  request: Readonly<APIRequestContext>,
): Promise<EggsPendingThenFlour> {
  const [eggsId = ''] = await shoppingListIdsViaApi(request, 'Eier')
  const eggsResponse = await holdNextRequest(page, `/api/shopping-list/items/${eggsId}/check`, 'PUT')
  const eggs = await tapOpenItem(page, 'Eier')
  await eggsResponse.arrived
  const flour = await tapOpenItem(page, 'Mehl')
  return { eggs, eggsResponse, flour }
}

// Then der beiden Szenarien, in denen "Eier" und danach "Mehl" abgehakt wird
const eggsAndFlourChecked: readonly ShoppingListRow[] = [
  { section: 'offen', name: 'Milch', quantity: '0,5 l' },
  { section: 'Abgehakt', name: 'Mehl', quantity: '250 g' },
  { section: 'Abgehakt', name: 'Eier', quantity: '3 Stück' },
]

// Then der Szenarien, nach denen "Eier", "Mehl" und "Milch" alle offen sind – ohne Bereich „Abgehakt“
const allOpen: readonly ShoppingListRow[] = [
  { name: 'Eier', quantity: '3 Stück' },
  { name: 'Mehl', quantity: '250 g' },
  { name: 'Milch', quantity: '0,5 l' },
]

// @US-303-happy-path
test.describe('US303_HappyPath: Abhaken', () => {
  // Szenario: Einen Eintrag abhaken
  test('US303_HappyPath_CheckItem_OneItem_MovesToCheckedSectionAndStaysThere', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" … ist vorgemerkt / And: die Zutaten … sind auf die Einkaufsliste übernommen
    await pancakesOnShoppingList(request)

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // And: ich auf den offenen Eintrag "Mehl" klicke
    const flour = await tapOpenItem(page, 'Mehl')

    // Then: zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge
    const expected: readonly ShoppingListRow[] = [
      { section: 'offen', name: 'Eier', quantity: '3 Stück' },
      { section: 'offen', name: 'Milch', quantity: '0,5 l' },
      { section: 'offen', name: 'Salz', quantity: '–' },
      { section: 'Abgehakt', name: 'Mehl', quantity: '250 g' },
    ]
    await expectShoppingList(page, expected)

    // When: ich in der Navigationsleiste auf "Vorgemerkt" klicke / And: … auf "Einkaufsliste" klicke – erst, wenn
    //   keine Abhak-Anfrage mehr aussteht (Step-Hinweis)
    await flour.answered
    await navEntry(page, 'Vorgemerkt').click()
    // Der Wechsel muss wirklich stattfinden – sonst prüfte das Then nur die nie verlassene Seite.
    await expect(page.getByRole('heading', { level: 1, name: 'Vorgemerkt' })).toBeVisible()
    await navEntry(page, 'Einkaufsliste').click()

    // Then: zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    await expectShoppingList(page, expected)

    // When: ich die Seite neu lade
    await page.reload()

    // Then: zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    await expectShoppingList(page, expected)
  })

  // Szenario: Zuletzt Abgehaktes steht im Bereich „Abgehakt" zuerst
  test('US303_HappyPath_CheckItem_ThreeItemsOneAfterAnother_ShowsLastCheckedFirst', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" … ist vorgemerkt / And: die Zutaten … sind auf die Einkaufsliste übernommen
    await pancakesOnShoppingList(request)

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // And: ich auf den offenen Eintrag "Eier" klicke / … "Salz" … / … "Mehl" …
    const taps = [await tapOpenItem(page, 'Eier'), await tapOpenItem(page, 'Salz'), await tapOpenItem(page, 'Mehl')]

    // Then: zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge
    const expected: readonly ShoppingListRow[] = [
      { section: 'offen', name: 'Milch', quantity: '0,5 l' },
      { section: 'Abgehakt', name: 'Mehl', quantity: '250 g' },
      { section: 'Abgehakt', name: 'Salz', quantity: '–' },
      { section: 'Abgehakt', name: 'Eier', quantity: '3 Stück' },
    ]
    await expectShoppingList(page, expected)

    // When: ich die Seite neu lade – erst, wenn keine Abhak-Anfrage mehr aussteht (Step-Hinweis)
    await Promise.all(taps.map(({ answered }) => answered))
    await page.reload()

    // Then: zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    await expectShoppingList(page, expected)
  })

  // Szenario: Abhaken wartet nicht auf den Server
  test('US303_HappyPath_CheckItem_ResponsePending_MovesImmediatelyAndOtherTilesStayTappable', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    // And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    await eggsFlourAndMilkOnShoppingList(request)

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // And: ich auf den offenen Eintrag "Eier" klicke / And: … auf "Mehl" …, solange die Antwort für "Eier" aussteht
    const { eggs, eggsResponse, flour } = await tapEggsThenFlourWhileEggsPending(page, request)

    // Then: zeigt die Einkaufsliste, solange die Antwort für "Eier" aussteht, genau diese Einträge in dieser Reihenfolge
    await expectShoppingList(page, eggsAndFlourChecked)

    // When: ich die Seite neu lade – erst, wenn keine Abhak-Anfrage mehr aussteht (Step-Hinweis): Die Antwort für "Eier"
    //   wird nach dem Then freigegeben, das „solange" nennt
    await eggsResponse.complete()
    await Promise.all([eggs.answered, flour.answered])
    await page.reload()

    // Then: zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    await expectShoppingList(page, eggsAndFlourChecked)
  })

  // Szenario: Erneutes Übernehmen ersetzt auch abgehakte Einträge
  test('US303_HappyPath_GenerateShoppingList_ItemsChecked_ReplacesAllAsOpen', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit den Zutaten "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    // And: das Rezept "Kartoffelsuppe" mit den Zutaten "1000 g Kartoffeln" und "Salz" ist vorgemerkt
    // And: das Rezept "Waffeln" mit den Zutaten "300 g Mehl" und "100 g Butter" existiert
    const [pancakesId, soupId, wafflesId] = await seedRecipesWithIngredientsViaApi(
      request,
      { title: 'Pfannkuchen', lines: ['250 g Mehl', '0,5 l Milch'] },
      { title: 'Kartoffelsuppe', lines: ['1000 g Kartoffeln', 'Salz'] },
      { title: 'Waffeln', lines: ['300 g Mehl', '100 g Butter'] },
    )
    await planRecipeViaApi(request, pancakesId)
    await planRecipeViaApi(request, soupId)

    // And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    await generateShoppingListViaApi(request)

    // And: auf der Einkaufsliste sind nacheinander "Mehl" und "Kartoffeln" abgehakt
    await checkItemsViaApi(request, 'Mehl', 'Kartoffeln')

    // And: danach ist "Kartoffelsuppe" nicht mehr vorgemerkt und "Waffeln" vorgemerkt
    await unplanRecipeViaApi(request, soupId)
    await planRecipeViaApi(request, wafflesId)

    // When: ich zur Vorgemerkt-Seite navigiere / And: ich auf "Auf die Einkaufsliste" klicke
    await transferFromPlannedPage(page)

    // Then: sehe ich die Einkaufsliste
    await expectShoppingListPage(page)

    // And: zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge – ohne Bereich „Abgehakt“
    const replaced: readonly ShoppingListRow[] = [
      { name: 'Butter', quantity: '100 g' },
      { name: 'Mehl', quantity: '550 g' },
      { name: 'Milch', quantity: '0,5 l' },
    ]
    await expectShoppingList(page, replaced)

    // When: ich die Seite neu lade
    await page.reload()

    // Then: zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    await expectShoppingList(page, replaced)
  })
})

// Given: das Rezept "Pfannkuchen" mit den Zutaten "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
// And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
async function flourAndMilkOnShoppingList(request: Readonly<APIRequestContext>): Promise<void> {
  const [pancakesId] = await seedRecipesWithIngredientsViaApi(
    request,
    { title: 'Pfannkuchen', lines: ['250 g Mehl', '0,5 l Milch'] },
  )
  await planRecipeViaApi(request, pancakesId)
  await generateShoppingListViaApi(request)
}

const fiveMinutes = 5 * 60 * 1000

// @US-303-edge-case
test.describe('US303_EdgeCase: Abhaken', () => {
  // Szenario: Eine eintreffende Antwort verschiebt keine Kachel, deren Anfrage noch aussteht
  test('US303_EdgeCase_CheckItem_ResponseArrivesWhileOtherPending_KeepsPendingTileInPlace', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    // And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    await eggsFlourAndMilkOnShoppingList(request)

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // And: ich auf den offenen Eintrag "Eier" klicke / And: … auf "Mehl" …, solange die Antwort für "Eier" aussteht
    const { eggsResponse, flour } = await tapEggsThenFlourWhileEggsPending(page, request)

    // Then: zeigt die Einkaufsliste, nachdem die Antwort für "Mehl" eingetroffen ist und solange die Antwort für
    //   "Eier" aussteht, genau diese Einträge in dieser Reihenfolge
    await flour.answered
    await waitForRender(page)
    await expectShoppingList(page, eggsAndFlourChecked)

    // Aufräumen: die zurückgehaltene Antwort freigeben, damit sie nicht über das Testende hinaus aussteht
    await eggsResponse.complete()
  })

  // Szenario: Abhaken zeigt weder Toast noch Ladeanzeige
  test('US303_EdgeCase_CheckItem_ResponsePendingAndAnswered_ShowsNeitherToastNorLoadingIndicator', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" … ist vorgemerkt / And: die Zutaten … sind auf die Einkaufsliste übernommen
    await flourAndMilkOnShoppingList(request)

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // And: ich auf den offenen Eintrag "Mehl" klicke – die Antwort für "Mehl" hält der Test zurück, eingerichtet vor
    //   dem Klick (Step-Hinweis)
    const [flourId = ''] = await shoppingListIdsViaApi(request, 'Mehl')
    const flourResponse = await holdNextRequest(page, `/api/shopping-list/items/${flourId}/check`, 'PUT')
    const flour = await tapOpenItem(page, 'Mehl')
    await flourResponse.arrived

    // Then: sehe ich, solange die Antwort für "Mehl" aussteht, weder einen Toast noch eine Ladeanzeige
    await waitForRender(page)
    await expectNoToast(page)
    await expectNoLoadingIndicator(page)

    // And: sehe ich auch nach der Antwort keinen Toast
    await flourResponse.complete()
    await flour.answered
    await waitForRender(page)
    await expectNoToast(page)
  })

  // Szenario: Direkt nach dem Übernehmen zählt der erste Tipp, auch wenn die Uhr des Geräts nachgeht
  test('US303_EdgeCase_CheckItem_DeviceClockFiveMinutesBehind_FirstTapCounts', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" … ist vorgemerkt / And: die Zutaten … sind auf die Einkaufsliste übernommen
    await flourAndMilkOnShoppingList(request)

    // And: die Uhr des Geräts geht fünf Minuten nach – die Uhr der Seite startet fünf Minuten vor der des Servers
    //   (beide laufen auf diesem Rechner) und läuft von dort weiter; der Tipp trägt ihren Zeitpunkt
    await page.clock.install({ time: Date.now() - fiveMinutes })

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // And: ich auf den offenen Eintrag "Mehl" klicke
    const flour = await tapOpenItem(page, 'Mehl')

    // And: ich die Seite neu lade – erst nach der Antwort (Step-Hinweis)
    await flour.answered
    await page.reload()

    // Then: zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge
    await expectShoppingList(page, [
      { section: 'offen', name: 'Milch', quantity: '0,5 l' },
      { section: 'Abgehakt', name: 'Mehl', quantity: '250 g' },
    ])
  })
})

// @US-303-happy-path
test.describe('US303_HappyPath: Zurückholen', () => {
  // Szenario: Einen abgehakten Eintrag zurückholen
  test('US303_HappyPath_UncheckItem_OneOfThreeChecked_ReturnsToItsAlphabeticalPlaceAndStaysThere', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl", "0,5 l Milch", "Salz" und
    //   "100 g Zucker" ist vorgemerkt
    const [pancakesId] = await seedRecipesWithIngredientsViaApi(
      request,
      { title: 'Pfannkuchen', lines: ['3 Stück Eier', '250 g Mehl', '0,5 l Milch', 'Salz', '100 g Zucker'] },
    )
    await planRecipeViaApi(request, pancakesId)

    // And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    await generateShoppingListViaApi(request)

    // And: auf der Einkaufsliste sind nacheinander "Eier", "Salz" und "Milch" abgehakt
    await checkItemsViaApi(request, 'Eier', 'Salz', 'Milch')

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // And: ich auf den abgehakten Eintrag "Salz" klicke
    const salt = await tapCheckedItem(page, 'Salz')

    // Then: zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge
    const expected: readonly ShoppingListRow[] = [
      { section: 'offen', name: 'Mehl', quantity: '250 g' },
      { section: 'offen', name: 'Salz', quantity: '–' },
      { section: 'offen', name: 'Zucker', quantity: '100 g' },
      { section: 'Abgehakt', name: 'Milch', quantity: '0,5 l' },
      { section: 'Abgehakt', name: 'Eier', quantity: '3 Stück' },
    ]
    await expectShoppingList(page, expected)

    // When: ich die Seite neu lade – erst, wenn keine Anfrage mehr aussteht (Step-Hinweis)
    await salt.answered
    await page.reload()

    // Then: zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    await expectShoppingList(page, expected)
  })
})

// @US-303-edge-case
test.describe('US303_EdgeCase: Zurückholen', () => {
  // Szenario: Ein erneut abgehakter Eintrag steht im Bereich „Abgehakt" wieder zuerst
  test('US303_EdgeCase_UncheckItem_ThenCheckAgain_StandsFirstInCheckedArea', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    const [pancakesId] = await seedRecipesWithIngredientsViaApi(
      request,
      { title: 'Pfannkuchen', lines: ['3 Stück Eier', '250 g Mehl', '0,5 l Milch'] },
    )
    await planRecipeViaApi(request, pancakesId)

    // And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    await generateShoppingListViaApi(request)

    // And: auf der Einkaufsliste sind nacheinander "Eier" und "Mehl" abgehakt
    await checkItemsViaApi(request, 'Eier', 'Mehl')

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // And: ich auf den abgehakten Eintrag "Eier" klicke
    const uncheckEggs = await tapCheckedItem(page, 'Eier')

    // And: ich auf den offenen Eintrag "Eier" klicke
    const checkEggs = await tapOpenItem(page, 'Eier')

    // Then: zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge
    const expected: readonly ShoppingListRow[] = [
      { section: 'offen', name: 'Milch', quantity: '0,5 l' },
      { section: 'Abgehakt', name: 'Eier', quantity: '3 Stück' },
      { section: 'Abgehakt', name: 'Mehl', quantity: '250 g' },
    ]
    await expectShoppingList(page, expected)

    // When: ich die Seite neu lade – erst, wenn keine Anfrage mehr aussteht (Step-Hinweis)
    await Promise.all([uncheckEggs.answered, checkEggs.answered])
    await page.reload()

    // Then: zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    await expectShoppingList(page, expected)
  })

  // Szenario: Wird der letzte abgehakte Eintrag zurückgeholt, verschwindet der Bereich „Abgehakt"
  test('US303_EdgeCase_UncheckItem_LastCheckedItem_CheckedAreaDisappears', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit den Zutaten "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    const [pancakesId] = await seedRecipesWithIngredientsViaApi(
      request,
      { title: 'Pfannkuchen', lines: ['250 g Mehl', '0,5 l Milch'] },
    )
    await planRecipeViaApi(request, pancakesId)

    // And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    await generateShoppingListViaApi(request)

    // And: auf der Einkaufsliste ist "Mehl" abgehakt
    await checkItemsViaApi(request, 'Mehl')

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // And: ich auf den abgehakten Eintrag "Mehl" klicke
    const flour = await tapCheckedItem(page, 'Mehl')

    // Then: zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge – ohne Bereich „Abgehakt“
    const expected: readonly ShoppingListRow[] = [
      { name: 'Mehl', quantity: '250 g' },
      { name: 'Milch', quantity: '0,5 l' },
    ]
    await expectShoppingList(page, expected)

    // When: ich die Seite neu lade – erst, wenn keine Anfrage mehr aussteht (Step-Hinweis)
    await flour.answered
    await page.reload()

    // Then: zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    await expectShoppingList(page, expected)
  })

  // Szenario: Zurückholen wartet nicht auf den Server
  test('US303_EdgeCase_UncheckItem_ResponsePending_ReturnsImmediately', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    // And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    await eggsFlourAndMilkOnShoppingList(request)

    // And: auf der Einkaufsliste ist "Mehl" abgehakt
    await checkItemsViaApi(request, 'Mehl')

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // And: ich auf den abgehakten Eintrag "Mehl" klicke – die Antwort für "Mehl" hält der Test zurück, eingerichtet
    //   vor dem Klick (Step-Hinweis)
    const [flourId = ''] = await shoppingListIdsViaApi(request, 'Mehl')
    const flourResponse = await holdNextRequest(page, `/api/shopping-list/items/${flourId}/uncheck`, 'PUT')
    const flour = await tapCheckedItem(page, 'Mehl')
    await flourResponse.arrived

    // Then: zeigt die Einkaufsliste, solange die Antwort für "Mehl" aussteht, genau diese Einträge in dieser
    //   Reihenfolge – ohne Bereich „Abgehakt“
    await expectShoppingList(page, allOpen)

    // When: ich die Seite neu lade – erst, wenn keine Anfrage mehr aussteht (Step-Hinweis)
    await flourResponse.complete()
    await flour.answered
    await page.reload()

    // Then: zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    await expectShoppingList(page, allOpen)
  })

  // Szenario: Zurückholen zeigt weder Toast noch Ladeanzeige
  test('US303_EdgeCase_UncheckItem_ResponsePendingAndAnswered_ShowsNeitherToastNorLoadingIndicator', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit den Zutaten "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    // And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    await flourAndMilkOnShoppingList(request)

    // And: auf der Einkaufsliste ist "Mehl" abgehakt
    await checkItemsViaApi(request, 'Mehl')

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // And: ich auf den abgehakten Eintrag "Mehl" klicke – die Antwort für "Mehl" hält der Test zurück, eingerichtet
    //   vor dem Klick (Step-Hinweis)
    const [flourId = ''] = await shoppingListIdsViaApi(request, 'Mehl')
    const flourResponse = await holdNextRequest(page, `/api/shopping-list/items/${flourId}/uncheck`, 'PUT')
    const flour = await tapCheckedItem(page, 'Mehl')
    await flourResponse.arrived

    // Then: sehe ich, solange die Antwort für "Mehl" aussteht, weder einen Toast noch eine Ladeanzeige
    await waitForRender(page)
    await expectNoToast(page)
    await expectNoLoadingIndicator(page)

    // And: sehe ich auch nach der Antwort keinen Toast
    await flourResponse.complete()
    await flour.answered
    await waitForRender(page)
    await expectNoToast(page)
  })

  // Szenario: Ein Vertipper lässt sich zurückholen, solange seine Anfrage noch läuft
  test('US303_EdgeCase_CheckThenUncheckItem_BothResponsesPending_ShowsItemOpen', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    // And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    await eggsFlourAndMilkOnShoppingList(request)

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // And: ich auf den offenen Eintrag "Mehl" klicke – die Antwort hält der Test zurück (Step-Hinweis)
    const [flourId = ''] = await shoppingListIdsViaApi(request, 'Mehl')
    const checkResponse = await holdNextRequest(page, `/api/shopping-list/items/${flourId}/check`, 'PUT')
    const check = await tapOpenItem(page, 'Mehl')
    await checkResponse.arrived

    // And: ich auf den abgehakten Eintrag "Mehl" klicke, solange die Antwort für "Mehl" aussteht – auch diese Antwort
    //   hält der Test zurück, damit das Then allein die Anzeige vor jeder Antwort prüft (vertauschte Antworten: eigenes
    //   Szenario)
    const uncheckResponse = await holdNextRequest(page, `/api/shopping-list/items/${flourId}/uncheck`, 'PUT')
    const uncheck = await tapCheckedItem(page, 'Mehl')
    await uncheckResponse.arrived

    // Then: zeigt die Einkaufsliste, solange die Antwort für "Mehl" aussteht, genau diese Einträge in dieser Reihenfolge
    await expectShoppingList(page, allOpen)

    // When: ich die Seite neu lade – erst, wenn keine Anfrage mehr aussteht (Step-Hinweis); die Antworten in der
    //   Reihenfolge der Tipps
    await checkResponse.complete()
    await uncheckResponse.complete()
    await Promise.all([check.answered, uncheck.answered])
    await page.reload()

    // Then: zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    await expectShoppingList(page, allOpen)
  })

  // Szenario: Treffen die Antworten zweier Tipps vertauscht ein, gilt trotzdem der letzte
  test('US303_EdgeCase_CheckThenUncheckItem_ResponsesSwapped_LastTapWins', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    // And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    await eggsFlourAndMilkOnShoppingList(request)

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // And: ich auf den offenen Eintrag "Mehl" klicke – die Antwort hält der Test zurück (Step-Hinweis)
    const [flourId = ''] = await shoppingListIdsViaApi(request, 'Mehl')
    const checkResponse = await holdNextRequest(page, `/api/shopping-list/items/${flourId}/check`, 'PUT')
    const check = await tapOpenItem(page, 'Mehl')
    await checkResponse.arrived

    // And: ich auf den abgehakten Eintrag "Mehl" klicke, solange die Antwort für "Mehl" aussteht
    const uncheck = await tapCheckedItem(page, 'Mehl')

    // And: die Antwort auf den zweiten Tipp vor der auf den ersten eintrifft
    await uncheck.answered
    await checkResponse.complete()
    await check.answered

    // Then: zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge – erst, nachdem die Seite die Antwort auf
    //   den ersten Tipp verarbeitet hat; davor zeigte sie den richtigen Stand auch dann, wenn diese Antwort ihn danach
    //   überschriebe
    await waitForRender(page)
    await expectShoppingList(page, allOpen)

    // When: ich die Seite neu lade
    await page.reload()

    // Then: zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    await expectShoppingList(page, allOpen)
  })
})

// @US-303-happy-path
test.describe('US303_HappyPath: Alles abgehakt', () => {
  // Szenario: Ist alles abgehakt, erscheint ein Hinweis
  test('US303_HappyPath_CheckItem_LastOpenItem_ShowsAllCheckedHintUntilOneIsOpenAgain', async ({ page, request }) => {
    // Given: das Rezept "Pfannkuchen" mit den Zutaten "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    // And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    await flourAndMilkOnShoppingList(request)

    // And: auf der Einkaufsliste ist "Mehl" abgehakt
    await checkItemsViaApi(request, 'Mehl')

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // And: ich auf den offenen Eintrag "Milch" klicke
    const milk = await tapOpenItem(page, 'Milch')

    // Then: sehe ich den Hinweis "Alles abgehakt 🎉"
    await expectAllCheckedHint(page)

    // And: liest ein Screenreader den Hinweis als "Alles abgehakt" vor
    await expectAllCheckedHintReadAs(page, 'Alles abgehakt')

    // And: zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge
    const allChecked: readonly ShoppingListRow[] = [
      { section: 'Abgehakt', name: 'Milch', quantity: '0,5 l' },
      { section: 'Abgehakt', name: 'Mehl', quantity: '250 g' },
    ]
    await expectShoppingList(page, allChecked)

    // When: ich die Seite neu lade – erst, wenn keine Anfrage mehr aussteht (Step-Hinweis)
    await milk.answered
    await page.reload()

    // Then: sehe ich den Hinweis "Alles abgehakt 🎉"
    await expectAllCheckedHint(page)

    // And: zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    await expectShoppingList(page, allChecked)

    // When: ich auf den abgehakten Eintrag "Mehl" klicke
    const flour = await tapCheckedItem(page, 'Mehl')

    // Then: sehe ich nicht den Hinweis "Alles abgehakt 🎉"
    await expect(allCheckedHint(page)).toHaveCount(0)

    // And: zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge
    await expectShoppingList(page, [
      { section: 'offen', name: 'Mehl', quantity: '250 g' },
      { section: 'Abgehakt', name: 'Milch', quantity: '0,5 l' },
    ])

    // Aufräumen: die Antwort abwarten, damit keine Anfrage über das Testende hinaus aussteht
    await flour.answered
  })
})

// @US-303-edge-case
test.describe('US303_EdgeCase: Alles abgehakt', () => {
  // Szenario: Auf einer leeren Einkaufsliste erscheint kein „Alles abgehakt"
  test('US303_EdgeCase_GetShoppingList_Empty_ShowsNoAllCheckedHint', async ({ page }) => {
    // Given: die Einkaufsliste ist leer (DB-Reset der Auto-Fixture)

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // Then: sehe ich den Hinweis "Die Einkaufsliste ist leer." und den Link "Zu den vorgemerkten Rezepten"
    await expect(emptyShoppingListHint(page)).toBeVisible()
    await expect(toPlannedRecipesLink(page)).toBeVisible()

    // And: sehe ich nicht den Hinweis "Alles abgehakt 🎉"
    await expect(allCheckedHint(page)).toHaveCount(0)
  })
})
