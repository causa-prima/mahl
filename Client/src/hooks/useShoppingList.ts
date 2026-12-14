import { useMutationState, useQueryClient } from '@tanstack/react-query'
import type { Result } from 'neverthrow'
import type { IngredientId } from '../domain/ingredient'
import type { ApiError } from '../types/apiError'
import { checkShoppingListItem, fetchShoppingList, generateShoppingList } from '../services/shoppingListApi'
import type { ShoppingListItem } from '../services/shoppingListApi'
import { useResultMutation } from './useResultMutation'
import { useResultQuery } from './useResultQuery'

const shoppingListKey = ['shopping-list'] as const

type Tap = { readonly ingredientId: IngredientId; readonly tappedAt: string }
type CachedShoppingList = Result<readonly ShoppingListItem[], ApiError>

const checkKey = ['check-shopping-list-item'] as const

// ADR-S164-1: Abhaken wirkt sofort. Die noch unbeantworteten Tipps liegen als Überlagerung über der Liste des Servers,
// der sie noch nicht kennt – auch wenn die Liste zwischendurch neu geladen wird, bleibt die Kachel, wo sie ist.
export function useShoppingList() {
  const items = useResultQuery(shoppingListKey, fetchShoppingList)
  // React Query reicht die Variablen einer Mutation nur als unknown heraus. Unter checkKey läuft ausschließlich die
  // Mutation aus useCheckShoppingListItem mit einem Tap; ein Type Guard hätte einen Zweig, der nie eintritt.
  const pendingTaps = useMutationState({
    filters: { mutationKey: checkKey, status: 'pending' },
    select: (mutation) => mutation.state.variables as Tap,
  })
  return items?.map((item) => {
    // Je Zutat steht höchstens ein Tipp aus: Eine abgehakte Kachel lässt sich nicht antippen.
    const tap = pendingTaps.find((pending) => pending.ingredientId === item.ingredientId)
    return tap === undefined ? item : { ...item, checkedAt: tap.tappedAt }
  })
}

// ADR-S164-1: Die Antwort setzt den Zeitpunkt im Cache und lädt die Liste nicht neu – eine Antwort darf keine noch
// ausstehende andere Änderung zurückspringen lassen. Die Mutation reicht den Tipp an den Erfolgs-Callback durch.
// Den Tipp-Zeitpunkt nimmt der Client von der Uhr des Geräts im Moment des Tipps. Der Erfolgs-Callback läuft, solange die
// Mutation noch aussteht: Die Überlagerung endet erst, wenn der Cache den Tipp trägt.
export function useCheckShoppingListItem() {
  const queryClient = useQueryClient()
  const [mutate] = useResultMutation(
    (tap: Tap) => checkShoppingListItem(tap.ingredientId, tap.tappedAt).map(() => tap),
    (tap) => {
      queryClient.setQueryData(shoppingListKey, (cached: CachedShoppingList | undefined) => cached?.map((items) =>
        items.map((item) => (item.ingredientId === tap.ingredientId ? { ...item, checkedAt: tap.tappedAt } : item))))
    },
    checkKey,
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
