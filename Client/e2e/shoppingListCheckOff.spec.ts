import type { APIRequestContext } from '@playwright/test'
import { test, expect } from './fixtures'
import { planRecipeViaApi, unplanRecipeViaApi } from './api/plannedRecipesApi'
import { seedRecipesWithIngredientsViaApi } from './api/recipesApi'
import { checkItemsViaApi, generateShoppingListViaApi, shoppingListIdsViaApi } from './api/shoppingListApi'
import { holdNextRequest } from './holdRequest'
import { navEntry } from './pages/navigation'
import { transferFromPlannedPage } from './pages/plannedRecipesPage'
import { expectShoppingList, expectShoppingListPage, tapOpenItem } from './pages/shoppingListPage'
import type { ShoppingListRow } from './pages/shoppingListPage'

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
    const [pancakesId] = await seedRecipesWithIngredientsViaApi(
      request,
      { title: 'Pfannkuchen', lines: ['3 Stück Eier', '250 g Mehl', '0,5 l Milch'] },
    )
    await planRecipeViaApi(request, pancakesId)

    // And: die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    await generateShoppingListViaApi(request)

    // When: ich zur Einkaufsliste navigiere
    await page.goto('/shopping-list')

    // And: ich auf den offenen Eintrag "Eier" klicke – die Antwort für "Eier" hält der Test zurück, eingerichtet vor
    //   dem Klick (Step-Hinweis)
    const [eggsId = ''] = await shoppingListIdsViaApi(request, 'Eier')
    const eggsResponse = await holdNextRequest(page, `/api/shopping-list/items/${eggsId}/check`, 'PUT')
    const eggs = await tapOpenItem(page, 'Eier')
    await eggsResponse.arrived

    // And: ich auf den offenen Eintrag "Mehl" klicke, solange die Antwort für "Eier" aussteht – die Antwort für "Mehl"
    //   kommt an, bevor das Then prüft; so steht fest, dass sie die Kachel "Eier" nicht zurückholt
    const flour = await tapOpenItem(page, 'Mehl')
    await flour.answered

    // Then: zeigt die Einkaufsliste, solange die Antwort für "Eier" aussteht, genau diese Einträge in dieser Reihenfolge
    const expected: readonly ShoppingListRow[] = [
      { section: 'offen', name: 'Milch', quantity: '0,5 l' },
      { section: 'Abgehakt', name: 'Mehl', quantity: '250 g' },
      { section: 'Abgehakt', name: 'Eier', quantity: '3 Stück' },
    ]
    await expectShoppingList(page, expected)

    // When: ich die Seite neu lade – erst, wenn keine Abhak-Anfrage mehr aussteht (Step-Hinweis): Die Antwort für "Eier"
    //   wird nach dem Then freigegeben, das „solange" nennt
    await eggsResponse.complete()
    await eggs.answered
    await page.reload()

    // Then: zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    await expectShoppingList(page, expected)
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
