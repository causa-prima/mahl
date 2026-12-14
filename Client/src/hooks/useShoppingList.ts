import { useQueryClient } from '@tanstack/react-query'
import type { Result } from 'neverthrow'
import type { IngredientId } from '../domain/ingredient'
import type { ApiError } from '../types/apiError'
import { checkShoppingListItem, fetchShoppingList, generateShoppingList } from '../services/shoppingListApi'
import type { ShoppingListItem } from '../services/shoppingListApi'
import { useResultMutation } from './useResultMutation'
import { useResultQuery } from './useResultQuery'

const shoppingListKey = ['shopping-list'] as const

export const useShoppingList = () => useResultQuery(shoppingListKey, fetchShoppingList)

type Tap = { readonly ingredientId: IngredientId; readonly tappedAt: string }
type CachedShoppingList = Result<readonly ShoppingListItem[], ApiError>

// ADR-S164-1: Die Antwort setzt den Zeitpunkt im Cache und lädt die Liste nicht neu – eine Antwort darf keine noch
// ausstehende andere Änderung zurückspringen lassen. Die Mutation reicht den Tipp an den Erfolgs-Callback durch.
// Den Tipp-Zeitpunkt nimmt der Client von der Uhr des Geräts im Moment des Tipps.
export function useCheckShoppingListItem() {
  const queryClient = useQueryClient()
  const [mutate] = useResultMutation(
    (tap: Tap) => checkShoppingListItem(tap.ingredientId, tap.tappedAt).map(() => tap),
    (tap) => {
      queryClient.setQueryData(shoppingListKey, (cached: CachedShoppingList | undefined) => cached?.map((items) =>
        items.map((item) => (item.ingredientId === tap.ingredientId ? { ...item, checkedAt: tap.tappedAt } : item))))
    },
  )
  return (ingredientId: IngredientId) => { mutate({ ingredientId, tappedAt: new Date().toISOString() }) }
}

// Nach dem Übernehmen steht die alte Liste im Cache. Sie wird entfernt statt nur als veraltet markiert:
// Sonst zeigte die Einkaufsliste beim Öffnen erst die alte Liste und tauschte sie dann aus.
export function useGenerateShoppingList(onGenerated: () => void) {
  const queryClient = useQueryClient()
  const [mutate, , generating] = useResultMutation(generateShoppingList, () => {
    queryClient.removeQueries({ queryKey: shoppingListKey })
    onGenerated()
  })
  // Das Übernehmen hat keine Eingabe; die Mutation (TVariables = unknown) bekommt sie hier.
  return { generate: () => { mutate(undefined) }, generating }
}
