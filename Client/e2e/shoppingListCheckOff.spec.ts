import type { APIRequestContext } from '@playwright/test'
import { test, expect } from './fixtures'
import { planRecipeViaApi } from './api/plannedRecipesApi'
import { seedRecipesWithIngredientsViaApi } from './api/recipesApi'
import { generateShoppingListViaApi } from './api/shoppingListApi'
import { navEntry } from './pages/navigation'
import { expectShoppingList, tapOpenItem } from './pages/shoppingListPage'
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
})
