import { useMutationState, useQueryClient } from '@tanstack/react-query'
import type { Mutation, MutationStatus } from '@tanstack/react-query'
import type { Result } from 'neverthrow'
import type { IngredientId } from '../domain/ingredient'
import { applyTap, lastTapOn } from '../domain/shoppingList'
import type { Tap } from '../domain/shoppingList'
import type { ApiError } from '../types/apiError'
import { fetchShoppingList, generateShoppingList, tapShoppingListItem } from '../services/shoppingListApi'
import type { ShoppingListItem } from '../services/shoppingListApi'
import { useResultMutation } from './useResultMutation'
import { useResultQuery } from './useResultQuery'

const shoppingListKey = ['shopping-list'] as const

type CachedShoppingList = Result<readonly ShoppingListItem[], ApiError>
type TapState = { readonly tap: Tap; readonly status: MutationStatus }

// Abhaken und Zurückholen laufen unter einem Schlüssel: Nur so stehen alle Tipps auf eine Zutat in einer Reihenfolge.
// Der Schlüssel trennt sie von den übrigen Mutationen im selben Cache, etwa dem Übernehmen.
const tapKey = ['tap-shopping-list-item'] as const
// Beendete Tipps bleiben im Mutation-Cache bis zum Neuladen der Seite (Begründung an useTapShoppingListItem).
const tapGcTime = Infinity

// Der Mutation-Cache liefert die Tipps in der Reihenfolge, in der sie entstanden sind: Er hält sie in einem Set
// (@tanstack/query-core 5.108.4, MutationCache.getAll/findAll). React Query reicht die Variablen nur als unknown heraus;
// unter tapKey läuft ausschließlich die Mutation aus useTapShoppingListItem mit einem Tap – ein Type Guard hätte einen
// Zweig, der nie eintritt. Liefert Daten statt der Mutation selbst: useMutationState erkennt eine Änderung nur am
// ausgewählten Wert.
const toTapState = (mutation: Readonly<Mutation>): TapState => ({ tap: mutation.state.variables as Tap, status: mutation.state.status })

// ADR-S164-1: Tipps wirken sofort. Steht der letzte Tipp auf eine Zutat noch aus, liegt er als Überlagerung über der
// Liste des Servers, der ihn noch nicht kennt – auch wenn die Liste zwischendurch neu geladen wird, bleibt die Kachel,
// wo sie ist. Ein älterer, noch ausstehender Tipp zählt nicht: Die Kachel steht, wo der letzte sie hingestellt hat.
export function useShoppingList() {
  const items = useResultQuery(shoppingListKey, fetchShoppingList)
  const taps = useMutationState({ filters: { mutationKey: tapKey }, select: toTapState })
  return items?.map((item) => {
    const last = lastTapOn(taps, item.ingredientId)
    return last?.status === 'pending' ? applyTap(item, last.tap) : item
  })
}

// ADR-S164-1: Die Antwort setzt den Stand im Cache und lädt die Liste nicht neu – eine Antwort darf keine noch
// ausstehende andere Änderung zurückspringen lassen. Sie schreibt nur, solange ihr Tipp der letzte auf die Zutat ist:
// Kommt die Antwort auf einen älteren Tipp nach der auf einen neueren, bliebe sonst der ältere Stand stehen. Die
// Reihenfolge hängt am Mutation-Cache: Ein beendeter Tipp, dessen Kachel nicht mehr zuletzt getippt wurde, verschwände
// nach der Default-gcTime (5 min), und ein länger hängender älterer Tipp gälte wieder als der letzte – deshalb bleiben
// Tipps bis zum Neuladen der Seite (gcTime: Infinity); der Cache wächst so um einen Eintrag je Tipp.
// Der Erfolgs-Callback läuft, solange die Mutation noch aussteht:
// Die Überlagerung endet erst, wenn der Cache den Tipp trägt. Den Tipp-Zeitpunkt nimmt der Client von der Uhr des Geräts.
export function useTapShoppingListItem() {
  const queryClient = useQueryClient()
  const [mutate] = useResultMutation(
    (tap: Tap) => tapShoppingListItem(tap).map(() => tap),
    (tap) => {
      const taps = queryClient.getMutationCache().findAll({ mutationKey: tapKey }).map(toTapState)
      if (lastTapOn(taps, tap.ingredientId)?.tap !== tap) return
      queryClient.setQueryData(shoppingListKey, (cached: CachedShoppingList | undefined) => cached?.map((items) =>
        items.map((item) => (item.ingredientId === tap.ingredientId ? applyTap(item, tap) : item))))
    },
    tapKey,
    tapGcTime,
  )
  return (ingredientId: IngredientId, action: Tap['action']) => { mutate({ ingredientId, action, tappedAt: new Date().toISOString() }) }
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
