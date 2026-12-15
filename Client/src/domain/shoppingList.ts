import type { IngredientId } from './ingredient'

// Ein Tipp auf eine Kachel: Abhaken ("check") oder Zurückholen ("uncheck"), mit dem Zeitpunkt nach der Uhr des Geräts.
// Die Aktion ist zugleich das letzte Segment der Route (ADR-S166-1, ADR-S168-1); eine eigene Abbildung im Service wäre
// ein zweiter Ort für dieselben zwei Wörter.
export type Tap = { readonly ingredientId: IngredientId; readonly action: 'check' | 'uncheck'; readonly tappedAt: string }

// Der Stand eines Eintrags, den ein Tipp herstellt: abgehakt mit dem Tipp-Zeitpunkt oder offen.
export function applyTap<T extends { readonly checkedAt: string | null }>(item: T, tap: Tap): T {
  return { ...item, checkedAt: tap.action === 'check' ? tap.tappedAt : null }
}

// Der letzte Tipp auf eine Zutat ist der zuletzt erzeugte, nicht der mit dem jüngsten Zeitpunkt: so sagt es die Regel
// („der letzte Tipp“). Vom Server, der nach Zeitpunkt entscheidet (ADR-S164-1), weicht das bis zum Neuladen nur ab,
// wenn die Uhr des Geräts zwischen zwei Tipps rückwärts springt oder zwei Tipps denselben Zeitpunkt tragen und
// vertauscht ankommen. Erwartet die Tipps in der Reihenfolge, in der sie entstanden sind.
export function lastTapOn<T extends { readonly tap: Tap }>(taps: readonly T[], ingredientId: IngredientId): T | undefined {
  return taps.filter(({ tap }) => tap.ingredientId === ingredientId).at(-1)
}

// Offen: Einträge ohne Zeitpunkt in Reihenfolge des Servers. Abgehakt: jüngster Zeitpunkt zuerst, bei Gleichstand in
// Reihenfolge des Servers (ADR-S164-1; Array.sort ist stabil). Zeitpunkte werden als Zeitpunkte verglichen, nicht
// als Text: der Server schreibt "+00:00", das Gerät "Z".
export function splitByCheckedAt<T extends { readonly checkedAt: string | null }>(items: readonly T[]) {
  return {
    open: items.filter((item) => item.checkedAt === null),
    checked: items
      .filter((item): item is T & { readonly checkedAt: string } => item.checkedAt !== null)
      .map((item) => ({ item, instant: Date.parse(item.checkedAt) }))
      .sort((a, b) => b.instant - a.instant)
      .map(({ item }) => item),
  }
}
