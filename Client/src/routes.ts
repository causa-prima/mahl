import type { RecipeId } from './domain/recipe'

// Adressen der Seiten: einzige Quelle für Routentabelle, Navigationsleiste und Verweise zwischen den Seiten.
// Die Komponententests schreiben die Adressen bewusst aus – sie legen fest, was der Nutzer in der Adresszeile sieht.
export const ingredientsPath = '/ingredients'
export const recipesPath = '/recipes'
export const newRecipePath = `${recipesPath}/new`
export const recipeDetailRoute = `${recipesPath}/:id`
export const plannedRecipesPath = '/planned'
export const shoppingListPath = '/shopping-list'

export function recipeDetailPath(id: RecipeId): string {
  return `${recipesPath}/${id}`
}
