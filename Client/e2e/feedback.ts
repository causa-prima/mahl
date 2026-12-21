import type { Page } from '@playwright/test'
import { expect } from './fixtures'

// „sehe ich keinen Toast“ – erst prüfen, nachdem die Anzeige die Antwort des Servers zeigt; ein Toast trägt die Rolle
// alert (MUI-Snackbar) oder status
export async function expectNoToast(page: Readonly<Page>): Promise<void> {
  await expect(page.getByRole('alert')).toHaveCount(0)
  await expect(page.getByRole('status')).toHaveCount(0)
}

// „sehe ich keine Ladeanzeige“ – eine Ladeanzeige trägt die Rolle progressbar (MUI CircularProgress/LinearProgress);
// erst prüfen, nachdem die Seite das auslösende Ereignis gerendert hat (waitForRender)
export async function expectNoLoadingIndicator(page: Readonly<Page>): Promise<void> {
  await expect(page.getByRole('progressbar')).toHaveCount(0)
}
