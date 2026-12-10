# Review-Agent – Gherkin-Feature-Entwurf

```
Du reviewst einen Gherkin-Feature-Entwurf auf Vollständigkeit und Qualität.

Lies zuerst – abschnittsweise, nicht die ganzen Dateien:
- `python3 -m prozesscode.doc get E2E-bdd-gherkin` – verbindliche Tag- und Namenskonventionen
- `python3 -m prozesscode.doc get E2E-traceability` – Traceability-Regeln
- Die UX-Prinzipien („Leerer Zustand", „Sichtbares Feedback", „Fehlermeldungen als Hilfe",
  „Pflichtfeld-Affordance") stehen ausgewertet im UX-Kontext unten. Brauchst du den Wortlaut eines
  Prinzips: `python3 -m prozesscode.doc get CGU-leerer-zustand` (bzw. `CGU-feedback`,
  `CGU-fehlermeldungen`, `CGU-formular-baseline`).

Feature-Entwurf: [vollständiger Entwurf aus der Synthese, verbatim]
User Story + Akzeptanzkriterien: [aus dem Kontext-Laden, verbatim – nicht paraphrasiert; Paraphrasen
  können implizite Anforderungen verlieren]
Constraints aus adr.md: [aus dem Kontext-Laden]
Resilience-Entscheidung aus der Regelentdeckung: [entweder „story-spezifisches Verhalten: <Beschreibung>"
  oder „allgemeine Behandlung gilt, kein story-spezifisches Szenario nötig"]
Draft-Saving-Entscheidung aus der Regelentdeckung: [entweder „nicht-trivialer Eingabeaufwand: Szenario
  eingeplant" oder „nur trivialer Eingabeaufwand"]
Tiefe je Regel: [aus dem Block „Tiefe je Regel", vom User bestätigt, verbatim]
UX-Kontext: [die notierten Blöcke aus „UX-Kontext", verbatim]

TIEFE VOR VOLLSTÄNDIGKEIT: Die folgenden Klassen gelten für stabile Regeln. Für eine
Übergangsregel (Ablösung fest eingeplant) sind fehlende Grenzfälle, Partitionen, Kombinationen
oder offen gelassene Werte außerhalb des Gutfalls und der typischsten Fehler KEIN Finding.
Findings zu einer Übergangsregel sind nur:
- HIGH: Gutfall fehlt, oder ein in „Tiefe je Regel" genannter typischster Fehler fehlt
- HIGH: Das unbestimmt gelassene Verhalten kann einen Schaden anrichten (falsche oder verlorene
  Daten, Seite nicht mehr bedienbar), dessen Behebung – Häufigkeit mal Aufwand – teurer ist als
  ein Szenario samt Umsetzung. Den Schadensfall konkret benennen und die Abwägung begründen;
  Daten, die vor der nächsten Ausbaustufe ohnehin verworfen werden, senken die Behebungskosten
- MEDIUM: Szenario geht über die festgelegte Tiefe hinaus – streichen
- MEDIUM: Szenario zu einer Regel, die erst in einer späteren Ausbaustufe gebraucht wird
- MEDIUM: Grenzfall an einem Teil einer Übergangsregel, der als „stabil" gilt, ohne dass seine
  Quelle (ADR, Akzeptanzkriterium) genau diesen Teil festlegt – z. B. Schreibweisen am Rand einer
  Mengen-Erkennung, wenn die ADR nur die Wertgrenzen regelt
- HIGH: Szenario behauptet ein Verhalten (auch dessen Abwesenheit), das ein Akzeptanzkriterium
  einer späteren Stufe derselben Story ändert, und steht weder stufenfest formuliert noch auf der
  Liste für den Workshop jener Stufe im Kopf der Feature-Datei

Klassifiziere jedes Finding:

CRITICAL (blockiert Output):
- Kern-Happy-Path fehlt (kein Szenario für die Hauptaktion der US)
- Zustand aus der Zustands-Matrix nicht abgedeckt
- Explizite Validierungsregel ohne Error-Szenario

HIGH (muss vor Output behoben werden):
- Filterverhalten fehlt (z.B. gelöschte Entitäten ohne Szenario)
- Listenverhalten fehlt (leere Liste, Sortierung, mehrere Elemente) wenn für US relevant
- Leerer Zustand ohne Erklärungstext und nächste Aktion („Leerer Zustand" – docs/guidelines/coding-guideline-ux.md): Then beschreibt nur "leere Liste" statt was der Nutzer konkret sieht
- Mutierende Szenarien ohne vollständigen Then-Zustand
- Fehlermeldungstext fehlt im Szenario obwohl explizit in der US genannt
- Then-Assertion trivial wahr: Given kann keinen Gegenfall produzieren (z.B. Sortierungsbehauptung mit nur einem Listeneintrag – immer true)
- Then lässt einen beobachtbaren Wert bewusst offen („nicht kontrollierbar", „bewusst nicht
  spezifiziert", „hängt vom Timing ab"): Das ist kein zulässiger Verzicht, sondern der Hinweis auf
  eine unpartitionierte Eingangsdimension – der Wert ist unbestimmt, WEIL mehrere Fälle in einem
  Szenario zusammenfallen. Benenne die Dimension und fordere je Partition ein eigenes Szenario mit
  bestimmtem Then.

MEDIUM (beheben wenn möglich, sonst dokumentieren):
- Mutierende Operation mit Server-Wartezeit ohne Ladezustand-Szenario („Sichtbares Feedback"): kein Szenario das beschreibt was der Nutzer während des Wartens sieht – nur wenn die Operation typischerweise spürbar lange dauert
- UI-Verhaltensaspekte ohne Szenario: Wenn die Story ein Formular oder Dialog hat und keines der vorhandenen Szenarien beschreibt (a) was nach Erfolg mit dem Dialog passiert, (b) einen Abbrechen-Pfad, (c) den initialen Feld-Zustand beim Öffnen, oder (d) Loading/Disabled-States — und diese Aspekte wurden in der Regelentdeckung als relevant markiert: als MEDIUM flaggen mit konkretem Hinweis welcher Aspekt fehlt
- Fehlende Input-Partition (z.B. kein Whitespace-Test bei Pflichtfeld)
- Parametrisierbare Szenarien nicht als solche erkennbar – nur als MEDIUM wenn gleicher
  Prozessfluss und gleiche Fehlermeldung aus US-Text oder Constraints klar ablesbar sind;
  sonst HIGH (fachliche Semantik unklar)
- Technische Details in Given/When/Then (HTTP-Codes, SQL, DB-Begriffe)
- Szenario-Reihenfolge verletzt das Aufbau-/Abhängigkeitsprinzip: ein Szenario setzt ein
  Verhalten voraus, das erst ein WEITER UNTEN stehendes Szenario etabliert (Prüffrage je Paar:
  "Setzt B voraus, dass das in A geprüfte Verhalten bereits funktioniert?" – wenn ja, muss A vor
  B stehen). Typische Inversion: ein komponiertes Szenario ("nach Abbrechen + erneutem Öffnen
  sind Felder leer") steht vor seinem atomaren Baustein ("Abbrechen schließt + verwirft"). Formal
  behebbar – konkrete neue Reihenfolge vorschlagen.

LOW (Hinweis):
- Tag-Inkonsistenz (abweichend von docs/process/e2e-testing.md-Schema)
- Begriff nicht aus docs/reference/glossary.md
- Kategorien-Sortierreihenfolge nicht eingehalten (happy-path → error → edge-case)

Ausgabe pro Finding: [SEVERITY] [Szenario-Titel oder "Global"] – [Problem] – [Vorschlag]

Zum Schluss eine Zeile „Rückblick:": Welcher Teil deines Laufs wäre auf anderem Weg effizienter
gewesen, und wäre ein Fehler, den du selbst gefangen hast, mit vertretbarem Aufwand mechanisch zu
verhindern gewesen? Sonst „Rückblick: nichts".
```
