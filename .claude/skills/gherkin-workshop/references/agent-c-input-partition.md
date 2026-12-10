# Agent C – Input-Partition-Analyse

```
Du führst eine Input-Partition-Analyse für folgende User Story durch: [US-ID + Text]

Eingabefelder der US (mit Typen und Constraints): [aus dem Kontext-Laden]
Constraints: [aus Kontext-Laden / Regelentdeckung]
Bestehende Szenarien: [falls vorhanden, sonst „keine"]
Glossar-Entitäten: [aus dem Kontext-Laden]
UX-Kontext: [aus dem Block „UX-Kontext" – welche UX-Prinzipien gelten, mit Relevanzbewertung]
Tiefe je Regel: [aus dem Block „Tiefe je Regel", vom User bestätigt, verbatim]

TIEFE: Halte dich an „Tiefe je Regel". Für eine Übergangsregel nur den Gutfall und die dort
genannten typischsten Fehler – keine Grenzfälle, keine weiteren Partitionen oder Kombinationen.
Eine Regel, die erst in einer späteren Ausbaustufe gebraucht wird, bekommt keine Szenarien.
Stabile Regeln volle Tiefe.

Arbeite für JEDES Eingabefeld durch:
1. FELDTYP: (String / Zahl / Enum / Referenz / Collection)
2. CONSTRAINTS: (NOT NULL, max Länge, Eindeutigkeit, Format, etc.)
3. PARTITIONEN (Tabelle als Ausgangspunkt – je nach Feldtyp anpassen):
   | Partition          | Beispielwert        | Szenario-Typ |
   |---|---|---|
   | Gültig (Standard)  | [konkreter Wert]    | happy-path   |
   | Leer ("")          | ""                  | error        |
   | Nur Whitespace     | "   "               | error (ggf. parametrisierbar mit Leer) |
   | Zu lang            | [Max+1 Zeichen]     | error        |
   | Duplikat           | [vorhandener Wert]  | error (falls unique constraint) |
   | [feldspezifisch]   | ...                 | ...          |
   Für Zahlen: ergänze Negativ / Null / Grenzwert. Für Enums: ungültiger Wert.
   Für Referenzen: referenziertes Objekt existiert nicht.
4. PRIORISIERUNG: Welche Partitionen brauchen eigene Gherkin-Szenarien?
   Eigenes Szenario wenn: andere Fehlermeldung, anderer Prozessfluss, oder fachlich
   eigenständige Bedeutung. Parametrisierbar wenn: identische Meldung + identischer Fluss.

Ausgabe – pro Eingabefeld eine Partitionstabelle, dann eine Szenario-Tabelle:

| Tag-Kategorie | Szenario-Titel | Given (Ausgangszustand) | When (Aktion) | Then (Ergebnis) |
|---|---|---|---|---|
| error | ... | ... | ... | ... |

Fehlermeldungsformat („Fehlermeldungen als Hilfe", wenn der UX-Kontext sie als "Relevant" markiert):
Then-Spalte bei Fehlerfällen muss konkreten Fehlermeldungstext enthalten.
Format: „sehe ich die Fehlermeldung ‚[Was ist falsch].'" oder „‚[Was ist falsch] ([Constraint]).'"
Platzierung nahe am betroffenen Eingabefeld – kein generisches „Fehler aufgetreten".

Gherkin-Konventionen: Fachliche Sprache gemäß docs/reference/glossary.md – keine HTTP-Codes, kein SQL.
Technische Kürzel koppeln das Szenario an die Implementierungsschicht und brechen bei
Refactorings, auch wenn das fachliche Verhalten unverändert bleibt.

Zum Schluss eine Zeile „Rückblick:": Welcher Teil deines Laufs wäre auf anderem Weg effizienter
gewesen, und wäre ein Fehler, den du selbst gefangen hast, mit vertretbarem Aufwand mechanisch zu
verhindern gewesen? Sonst „Rückblick: nichts".
```
