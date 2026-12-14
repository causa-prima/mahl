import { screen, within } from '@testing-library/react'

// Zutat-Id aus dem Namen: je Name genau eine, damit Fixtures sie nicht von Hand nummerieren.
export const ingredientIdOf = (name: string): string => `ingredient-${name}`

// Test-Data-Builder (TDD-test-data-builder): ein Einkaufslisten-Eintrag der Server-Antwort. Kommt ein Pflichtfeld
// hinzu, ändert sich nur dieser Builder. Standard: offen, mit Zutat-Id nach Namen.
export const aShoppingListItem = (overrides: {
  readonly name: string
  readonly quantity?: number | null
  readonly unit?: string | null
  readonly checkedAt?: string | null
  readonly ingredientId?: string
}) => ({
  ingredientId: ingredientIdOf(overrides.name),
  quantity: null,
  unit: null,
  checkedAt: null,
  ...overrides,
})

// Je Eintrag der Liste (Standard: "Einkaufsliste", daneben "Abgehakt") die nicht-leeren Textzeilen (Blatt-Elemente):
// Name, darunter die Menge. Blätter ohne Text (z.B. ein Icon) zählen nicht. Voraussetzung: Name und Menge sind
// getrennte Elemente.
export const listedItems = (listName = 'Einkaufsliste'): string[][] => within(screen.getByRole('list', { name: listName }))
  .getAllByRole('listitem')
  .map((item) => [...item.querySelectorAll('*')]
    .filter((el) => el.children.length === 0)
    .map((el) => el.textContent)
    .filter((text) => text !== ''))
