// Was der Pane gerade zeigt.
export type Eintrag =
  | { art: 'leer' }
  | { art: 'laedt', id: string }
  | { art: 'da', id: string, text: string }
  | { art: 'kaputt', id: string, grund: string }

declare module 'claude-code' {
  interface PluginState {
    'tracker-klick': { eintrag: Eintrag, verlauf: string[] }
  }
}
