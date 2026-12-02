// Was `python3 -m prozesscode.session-agenda --ueberblick` liefert (session-agenda.ueberblick).
export type Ueberblick = {
  aufgabe: string | null
  weg: string | null
  phase: string | null
  story: string | null
  lauf: string | null
  // Alle als Einzeiler in Rangfolge, nicht als Modulnamen – die kennt nur der Agent.
  // Auffangnetze: Eine Prüfung wurde umgangen oder ist aus. Der Agent fragt dazu nach.
  befunde: string[]
  // Verlangt eine Entscheidung des Users (fällige Fragen und Schuld); der Agent legt sie vor.
  vorlagen: string[]
  // Fällig, aber hinter der Aufgabe eingereiht.
  danach: string[]
  // Zählerstände vor ihrem Auslöser – nur Information.
  stand: string[]
}

// Lädt (noch kein Ergebnis), da (Überblick), kaputt (Grund) – oder ausgeblendet nach dem ersten Prompt.
export type Stand =
  | { art: 'laedt' }
  | { art: 'da'; ueberblick: Ueberblick }
  | { art: 'kaputt'; grund: string }
  | { art: 'aus' }

declare module 'claude-code' {
  interface PluginState {
    'naechste-aufgabe': { stand: Stand }
  }
}
