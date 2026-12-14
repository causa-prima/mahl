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
