import type { Page } from '@playwright/test'

// „Erscheint nie" / „solange … ohne" hat kein sichtbares Gegenstück, auf das ein Test warten könnte: Nach einem
// Ereignis (Antwort, Klick) rendert die Seite erst, wenn der Client es verarbeitet hat. Ohne dieses Warten prüfte
// eine Negativ-Assertion womöglich vor dem Rendern und bestünde auch dann, wenn das Verbotene danach erscheint
// (Vakuitäts-Falle, coding-guideline-typescript.md, Negativ-Assertions). Zwei Animation-Frames statt einer festen
// Zeit: Der Render, den das Ereignis auslöst, ist danach gemalt. Als Ausdruck im Browser, weil die E2E-Typen keine
// DOM-Bibliothek kennen (tsconfig.playwright.json).
export async function waitForRender(page: Readonly<Page>): Promise<void> {
  await page.evaluate('new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
}
