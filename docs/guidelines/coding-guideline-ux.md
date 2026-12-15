# Guideline für Frontend UX / Interaction Design

<!--
wann-lesen: Bei jeder neuen oder geänderten React-Komponente — beim Schreiben und im Self-Review.
Scope: Interaction Design (Sichtbarkeit, Feedback, Terminologie, Fehlerzustände), dazu die bisher
getroffenen visuellen Festlegungen ([Visuelle Baseline](#CGU-visuelle-baseline)).
Visuelle Konsistenz (Spacing, Hierarchie, Farbe) wird vollständig geregelt, sobald mehr als ~3
Komponenten dieselben visuellen Entscheidungen treffen müssen.
-->

<a id="CGU-inhalt"></a>
## Inhalt

| Prinzip | Wann relevant |
|---|---|
| [Principle of Least Surprise](#CGU-least-surprise) | Bei jedem Button, Link, Formular, Navigation |
| [Don't Make Me Think](#CGU-dont-make-me-think) | Bei Labels, Aktionsbeschriftungen, Strukturentscheidungen |
| [Sichtbares Feedback](#CGU-feedback) | Bei jeder Aktion, die etwas verändert |
| [Fehlermeldungen als Hilfe](#CGU-fehlermeldungen) | Bei jeder Validierung oder Fehlerbehandlung |
| [Destructive Actions schützen](#CGU-destructive-actions) | Bei Löschen, Archivieren, Überschreiben |
| [Konsistente Terminologie](#CGU-terminologie) | Bei allen sichtbaren Texten (Labels, Buttons, Meldungen) |
| [Leerer Zustand erklärt sich](#CGU-leerer-zustand) | Bei jeder Liste, Tabelle oder Ansicht, die leer sein kann |
| [Formular-/Dialog-Baseline](#CGU-formular-baseline) | Bei jedem Formular oder Dialog (Pflichtfeld-Markierung, Fokus-Führung, Tastatur) |
| [Erreichbarkeit / Navigation](#CGU-navigation) | Sobald mehr als eine Seite/Route existiert |
| [Visuelle Baseline](#CGU-visuelle-baseline) | Bei jeder Komponente, die Abstände, Größen, Überschriften oder Farben festlegt |

> **Voraussetzung:** Diese Guideline gilt für alle React-Komponenten.
> `docs/guidelines/coding-guideline-typescript.md` beschreibt die technische Umsetzung.

---

<a id="CGU-least-surprise"></a>
## Principle of Least Surprise

**Warum:** Nutzer bauen mentale Modelle auf. Jede Überraschung erzeugt Unsicherheit und Vertrauensverlust.

**Entscheidungsregel:** Tut eine Aktion genau das, was Label, Position und Kontext erwarten lassen?
- Ja → kein Handlungsbedarf.
- Nein → Label oder Verhalten anpassen, bis beides übereinstimmt.

✅ "Speichern" speichert. "Abbrechen" verwirft – bei aufwendigen Eingaben erst nach einer Nachfrage ([Sonderfall: Formular-Abbrechen](#CGU-destructive-actions)). "Löschen" löscht.
❌ "Speichern" speichert und navigiert überraschend auf eine andere Seite ohne Ankündigung.

**Reihenfolge:** Aktionen in der Reihenfolge anordnen, die der mentalen Abfolge des Nutzers entspricht (primäre Aktion zuerst, destruktive Aktion am Ende). Ausnahme sind die Aktionszeilen, die ein Formular oder eine Nachfrage abschließen: Dort steht die Hauptaktion bzw. die destruktive Aktion rechts, also zuletzt – festgelegt in der [Visuellen Baseline](#CGU-visuelle-baseline).

---

<a id="CGU-dont-make-me-think"></a>
## Don't Make Me Think

**Warum:** Jede Erklärung, die die UI selbst liefern müsste, kostet den Nutzer kognitive Energie.

**Entscheidungsregel:** Braucht ein Nutzer einen Tooltip, eine Legende oder eine Erklärung, um ein UI-Element zu verstehen?
- Nein → gut.
- Ja → Label oder Struktur überarbeiten, bis der Tooltip überflüssig ist.

✅ Button "Zutat anlegen" braucht keine Erklärung.
❌ Button "+" braucht einen Tooltip "Neue Zutat anlegen" → Label direkt ändern.

**Ausnahme:** Tooltips für sekundäre Informationen, die das Layout sprengen würden (z.B. Erklärung eines Fachbegriffs), sind erlaubt — nie als Ersatz für ein klares primäres Label.

---

<a id="CGU-feedback"></a>
## Sichtbares Feedback

**Warum:** Ohne Feedback wissen Nutzer nicht, ob ihre Aktion ankam.

**Entscheidungsregel:**
1. Hat die Aktion einen direkten, sichtbaren UI-Zustandswechsel (Checkbox hakt, Item verschwindet, Wert ändert sich)?
   → Kein zusätzliches Feedback nötig. Der Zustandswechsel ist das Feedback.
2. Gibt es keinen direkten UI-Zustandswechsel?
   → Toast oder Inline-Feedback ist Pflicht.

✅ Checkbox "Immer vorrätig" → hakt sofort → kein Toast nötig.
✅ Formular bleibt nach "Speichern" offen → Toast "Gespeichert" Pflicht.
❌ "Speichern" → nichts ändert sich sichtbar → kein Feedback → Nutzer klickt mehrfach.

**Ladezeiten:** Jede Aktion, die auf eine Server-Antwort wartet, zeigt einen Ladezustand (Spinner, deaktivierter Button o.ä.) — nie eine eingefrorene UI ohne Reaktion.

**Sperren während Pending:** Während einer laufenden mutierenden Aktion werden **alle konfliktträchtigen Bedienelemente gesperrt** — nicht nur der auslösende Button, sondern auch die Schließ-Pfade (Abbrechen, Escape, Backdrop-Klick). Sonst kann der Nutzer den Kontext wechseln (Dialog schließen + neu öffnen), während die alte Aktion noch läuft; deren spätes Ergebnis wirkt dann auf den neuen Kontext (schließt den frischen Dialog, verwirft neue Eingaben). Faustregel: Was den Kontext der laufenden Aktion verändern oder sie verwaisen lassen könnte, bleibt bis zu ihrem Abschluss gesperrt.

---

<a id="CGU-fehlermeldungen"></a>
## Fehlermeldungen als Hilfe

**Warum:** Eine Fehlermeldung, die nicht erklärt was falsch ist und wie man es beheben kann, ist keine Hilfe.

**Entscheidungsregel:** Kann der Nutzer aus der Fehlermeldung direkt ableiten, was er ändern muss?
- Ja → gut.
- Nein → Meldung konkretisieren.

Format: "[Was ist falsch]." oder "[Was ist falsch] ([Constraint])."

✅ "Name darf nicht leer sein."
✅ "Name ist zu lang (maximal 200 Zeichen)."
❌ "Ungültige Eingabe."
❌ "Fehler beim Speichern." (ohne Ursache oder Handlungsaufforderung)

**Platzierung:** Fehlermeldungen erscheinen so nah wie möglich am betroffenen Element — nicht ausschließlich als Toast, wenn ein Formularfeld betroffen ist.

**Länge begrenzen:** Eine Ausgabe – Fehlermeldung, Hinweis, Toast – wächst nicht mit den Daten. Aufzählungen nennen höchstens drei Einträge, danach „und N weitere" (z. B. die Rezepte, die das Löschen einer Zutat sperren). Zitierter eingegebener Text wird ab einer festen Länge gekürzt und endet mit „…", ohne ein Zeichen zu zerteilen. Die Regel gilt querschnittlich und wird einmal geteilt umgesetzt (ADR-S112-5); die konkrete Kürzungslänge hält die ADR fest, die mit dieser Umsetzung entsteht.

✅ „Zutat 'Mehl' wird in den Rezepten 'Brot', 'Kuchen', 'Pfannkuchen' und 2 weiteren verwendet …"
❌ Eine versehentlich eingefügte Zeile aus 10 000 Zeichen erscheint vollständig in der Meldung.

---

<a id="CGU-destructive-actions"></a>
## Destructive Actions schützen

**Warum:** Irreversible Aktionen erzeugen Angst. Rückgängig-machen schafft Vertrauen.

**Entscheidungsregel (gestuft):**

| Vorrang | Situation | Verhalten |
|---|---|---|
| **erste Wahl** | Soft-Delete machbar | Soft-Delete + Wiederherstellungsmöglichkeit im UI. Undo-Toast zusätzlich, wenn kein offensichtlicher Restore-Weg im normalen UI existiert. |
| **Rückfall** | Soft-Delete zu komplex | Bestätigungsdialog ("Wirklich löschen?"). Kein Undo. |
| **Sonderfall** | Irreversibel + schwerwiegend | Explizite Bestätigung (z.B. Name eintippen). Nur für außergewöhnliche Fälle — aktuell in Mahl nicht vorgesehen. |

Soft-Delete hat immer Vorrang vor dem Bestätigungsdialog.

✅ Zutat löschen → wird als gelöscht markiert → im UI wiederherstellbar → kein Datenverlust.
❌ Zutat löschen → sofort unwiederbringlich weg → Nutzer muss neu anlegen.

**Sonderfall: Formular-Abbrechen**

Abbrechen eines Formulars trifft keine persistierten Daten — die Eingaben existieren nur im Browser-Zustand. Die Stufentabelle oben gilt nicht direkt. Vor der Implementierung klären: Wie komplex sind die Eingaben, und soll es Draft-Saving geben? Das Abbrechen-Verhalten folgt daraus:

| Eingabeaufwand | Draft-Saving als Feature? | Abbrechen-Verhalten |
|---|---|---|
| Trivial (wenige Felder, schnell wiederherstellbar) | Nein — Standard | Keine Rückfrage — kommentarlos schließen. |
| Nicht-trivial (z.B. neues Rezept) | Ja | Abbrechen bietet "Als Entwurf speichern" an (konsistent mit dediziertem Button). |
| Nicht-trivial | Nein | Explizite Entscheidung: (a) Keine Rückfrage oder (b) Bestätigungsdialog ("Eingaben verwerfen?"). |

Beides vor der Implementierung als explizite Feature-Entscheidung festhalten.

---

<a id="CGU-terminologie"></a>
## Konsistente Terminologie

**Warum:** Synonyme erzeugen Unsicherheit. Nutzer fragen sich: "Ist das dasselbe?"

**Entscheidungsregel:** Verwende für jedes Konzept ausschließlich den Terminus aus `docs/reference/glossary.md`. Keine Synonyme — auch nicht in Labels, Buttons, Fehlermeldungen oder leeren Zuständen.

✅ "Zutat" durchgehend in Labels, Buttons, Fehlermeldungen, leeren Zuständen.
❌ "Zutat" im Button, "Ingredient" im Fehler, "Produkt" im leeren Zustand.

**Neues UI-Konzept ohne Glossar-Eintrag:** Erst Glossar-Eintrag ergänzen, dann im UI verwenden.

---

<a id="CGU-leerer-zustand"></a>
## Leerer Zustand erklärt sich

**Warum:** Eine leere Liste ohne Kontext lässt Nutzer im Unklaren — ist das ein Fehler oder gewollt?

**Entscheidungsregel:** Jede Liste oder Ansicht, die leer sein kann, zeigt:
1. Warum sie leer ist ("Noch keine Zutaten angelegt.")
2. Was der Nutzer als nächstes tun kann (primäre Aktion oder Hinweis).

✅ "Noch keine Zutaten angelegt." + Button "Zutat anlegen"
❌ Leere Liste ohne Text.
❌ "Keine Daten vorhanden." (erklärt nicht warum und was zu tun ist)

**Gefilterter vs. echter leerer Zustand:** Ist die Liste durch einen aktiven Filter leer, erklärt der leere Zustand den Filter und wie man ihn aufhebt — nicht "Noch nichts angelegt".

---

<a id="CGU-formular-baseline"></a>
## Formular-/Dialog-Baseline

**Warum:** Jedes Formular braucht dieselben Grund-Mechaniken (Pflichtfeld-Erkennbarkeit, Fokus-Führung, Tastatur-Bedienung). Werden sie pro Formular neu — oder gar nicht — entschieden, driften sie auseinander, und Tastatur-/Screenreader-Nutzer verlieren die Orientierung. Diese Baseline gilt für **jedes** Formular und jeden Dialog.

**Entscheidungsregel — pro Mechanismus zuerst fragen: Liefert das Framework / HTML-native das Verhalten?**
- **Ja → kein Szenario.** Per dieser Guideline + Review erzwingen (beim Schreiben *und* beim Reviewen). Ein Szenario würde nur das Framework testen.
- **Nein (eigene Logik) → Szenario/Assert** wie unten.

<a id="CGU-custom-mechanismen"></a>
### Custom — mit Szenario abgesichert

| Mechanismus | Verhalten | Träger |
|---|---|---|
| **Pflichtfeld-Affordance** | Jedes Pflichtfeld ist als solches markiert (MUI `required` → Asterisk + `aria-required`), sichtbar **beim Öffnen**, vor jeder Eingabe. | Eigenes Happy-Path-Szenario („… sind als Pflichtfeld markiert"), getestet beim Öffnen (nicht im Fehler-Szenario — separates Behavior, eigener Fehlergrund). **Quelle der Wahrheit, *welche* Felder Pflicht sind = die Leerwert-Error-Szenarien** („leeres X schlägt fehl"). Jedes Feld mit solchem Error-Szenario muss markiert sein. |
| **Autofokus beim Öffnen** | Beim Öffnen liegt der Fokus auf dem **visuell ersten** Eingabefeld. | Eigenes Happy-Path-Szenario, **E2E** (visuell oberstes Input hat Fokus). Invariant: Formularfelder **nicht per CSS umsortieren** (DOM-Reihenfolge == visuelle Reihenfolge) — sonst fokussiert `autoFocus` ein nicht-erstes Feld, besonders im responsiven/Mobile-Layout. |
| **Fokus aufs erste fehlerhafte Feld** | Nach Validierungsfehler springt der Fokus auf das **erste fehlerhafte** Feld (ein Fehler → dieses; mehrere → das erste). | Asserts an die bestehenden Error-Szenarien — mind. ein Fall „erstes Feld fehlerhaft" **und** ein Fall „nur späteres Feld fehlerhaft", damit „erstes" gepinnt ist. Custom, weil die Validierung server-only ist (ADR-S090-1) → kein nativer Client-Fokus. |

<a id="CGU-framework-mechanismen"></a>
### Framework-geliefert — KEIN Szenario, per Review erzwungen

| Mechanismus | Verhalten | Geliefert von / zu erzwingen |
|---|---|---|
| **Enter sendet ab** | Enter in einem **einzeiligen** Feld sendet das Formular ab; in einem **mehrzeiligen** Feld (`textarea`) erzeugt Enter einen Zeilenumbruch (kein Submit). Submit aus mehrzeiligem Feld optional via Cmd/Ctrl+Enter. | Natives `<form>` + Submit-Button. **Review:** echtes `<form>` mit `type="submit"`-Button — **keine** manuellen `keydown→submit`-Handler an Feldern (die brechen den Textarea-Zeilenumbruch). **`formNoValidate` am Submit-Button setzen, sobald Pflichtfelder (`required`) mit server-only-Validierung (ADR-S090-1) kombiniert werden** — sonst kappt die HTML5-Constraint-Validation den Submit, *bevor* `onSubmit` feuert, und die Leerwert-Error-Szenarien erreichen den Server nie; `required` bleibt als A11y-/UX-Affordance bestehen. |
| **Escape schließt** | Escape schließt den Dialog / bricht ab. | MUI `Dialog` (`onClose` feuert auf `escapeKeyDown`). **Review:** `onClose` ist ans tatsächliche Schließen verdrahtet. |
| **Fokus-Falle** | Tab/Shift+Tab zyklen innerhalb des Dialogs. | MUI `Dialog` (`disableEnforceFocus=false`, Default). Nicht abschalten. |
| **Fokus-Rückkehr** | Beim Schließen kehrt der Fokus zum auslösenden Element zurück. | MUI `Dialog` (`disableRestoreFocus=false`, Default). Nicht abschalten. |

✅ Pflichtfelder mit Asterisk; Fokus beim Öffnen im ersten Feld; nach Fehler Fokus aufs fehlerhafte Feld; Enter speichert; Escape schließt.
❌ Pflichtfelder optisch nicht von optionalen unterscheidbar; nach „Speichern" mit Fehler bleibt der Fokus auf dem Button und die Fehlermeldung steht ungesehen darüber; ein manueller Enter-Handler, der in einem künftigen mehrzeiligen Feld den Zeilenumbruch verschluckt.

---

<a id="CGU-navigation"></a>
## Erreichbarkeit / Navigation

**Warum:** Eine Seite, die nur per direkter URL erreichbar ist, findet niemand — Deep-Links sind kein Ersatz für eine sichtbare Navigation. Ohne strukturelle Regel wird das erst bemerkt, wenn schon mehrere Seiten ohne Verbindung zueinander existieren.

**Entscheidungsregel:** Sobald eine zweite Seite/Route eingeführt wird, bekommt **jede** erreichbare Seite einen Eintrag in der In-App-Navigation (z.B. AppBar/Sidebar) — strukturell, für jede neue Route, unabhängig davon, ob die einzelne Story das erwähnt. Bei genau einer Seite (aktueller Stand) ist diese Regel nicht anwendbar.

**Abgrenzung zu Gherkin-Szenarien:** Diese Guideline erzwingt nur die *strukturelle* Regel ("jede Route hat einen Nav-Eintrag", per Review). Das *konkrete* Verhalten ("von A nach B navigieren") ist ein Gherkin-Szenario — es gehört in `features/navigation.feature` (Tag `@CROSS-navigation`), nicht in das Feature-File der einzelnen Entität, damit bestehende Feature-Dateien beim Hinzufügen einer neuen Seite nicht nachträglich angepasst werden müssen. Details: ADR-S103-1; Aufnahme in den Szenario-Pool via [`gherkin-workshop`-UI-Verhaltens-Checkliste](../../.claude/skills/gherkin-workshop/SKILL.md#GHW-ui-verhaltens-checkliste).

✅ Neue Seite „Rezepte" → Eintrag in der AppBar-Navigation + Szenario „Von der Zutatenliste zu den Rezepten navigieren" in `features/navigation.feature`.
❌ Neue Seite nur per manuell eingegebener URL erreichbar; Navigations-Szenario im `ingredients.feature` versteckt, weil es „gerade dort naheliegend war".

---

<a id="CGU-visuelle-baseline"></a>
## Visuelle Baseline

**Warum:** Ohne Maßstab wählt jede Komponente ihre Abstände, Größen und Farben selbst – und Mängel
wie eine am oberen Rand klebende Überschrift, ein fehlender Abstand zwischen Leerzustand und Button,
gegeneinander versetzte Kanten oder eine zu kontrastarme Aktion fallen erst im Screenshot auf.

**Stand, nicht System:** Der Abschnitt hält die Entscheidungen fest, die mit der einzigen Seite
(Zutaten) getroffen wurden – er ist aus einem Beispiel abgeleitet und verallgemeinert nicht. Eine
vollständige Regelung von Abständen, Hierarchie und Farbe folgt, sobald mehr als ~3 Komponenten
dieselben visuellen Entscheidungen treffen müssen.

**Entscheidungsregel:** Ein visueller Wert kommt aus dem Theme (`Client/src/main.tsx`) oder aus einer
der Festlegungen unten. Braucht eine Komponente einen Wert, den beides nicht hergibt, wird er hier
ergänzt – nicht als Einzelwert in der Komponente gesetzt.

- **Bedienelemente** messen mindestens 44×44px (`docs/process/nfr.md`, Accessibility) – als
  Komponenten-Default im Theme, bisher für Button, IconButton und ListItemButton. Ein neuer Bedienelement-Typ
  bekommt dort seinen Default; `Client/e2e/accessibility.spec.ts` meldet ihn, solange er fehlt.
- **Seitenrumpf:** `Container component="main" maxWidth="sm"`. Den seitlichen Rand gibt der
  Container, den oberen und unteren das Theme (`theme.spacing(2)`). Listenzeilen tragen
  `disableGutters`, damit ihr Text bündig mit Überschrift und Buttons steht.
- **Navigationsleiste** ([Erreichbarkeit / Navigation](#CGU-navigation), eine geteilte Komponente
  `AppLayout` um alle Routen): MUI-`AppBar` oben, darin ein `nav` „Hauptnavigation" mit Text-Einträgen
  (`Button component={NavLink}`), ohne App-Name und Icons. Unten liegen Undo-Toast und Formular-Aktionen, deshalb
  nicht als `BottomNavigation`. Der Eintrag der geöffneten Seite trägt `aria-current="page"`
  und ist daran sichtbar markiert, fett und unterstrichen, also nicht nur über die Farbe. Die Markierung hängt
  am Attribut, damit beide nicht auseinanderlaufen.
- **Hierarchie:** Genau ein Seitentitel je Seite, `Typography variant="h5" component="h1"
  gutterBottom` – `h5` für die Größe auf dem Handy, `h1` für die Dokumentstruktur.
- **Abschnittsüberschriften** innerhalb einer Seite (z. B. „Zutaten", „Zubereitung" der Rezept-Detailansicht):
  `Typography variant="h6" component="h2" gutterBottom` – eine Ebene unter dem Seitentitel, mit demselben
  Abstand zur folgenden Liste wie dieser.
- **Nummerierte Schritte** (Rezept-Detailansicht): `List component="ol"`, damit ein Screenreader die Reihenfolge
  ansagt. Jeder Eintrag ist ein `ListItem alignItems="flex-start"` mit der Nummer als eigenem Element
  (`ListItemIcon`, Text „1.") und dem Text daneben (`ListItemText`) – so läuft eine mehrzeilige Anweisung unter
  den Text statt unter die Nummer (hängender Einzug). Die Nummer steht im sichtbaren Text, nicht in einem
  CSS-Marker.
- **Listeneinträge, die zu einer Detailansicht führen** (Rezept-Liste): `ListItem disableGutters disablePadding`
  um einen `ListItemButton component={RouterLink} disableGutters` – die ganze Zeile ist der Link, das
  Touch-Ziel mindestens 44px hoch, der Text bündig mit Überschrift. Die Hauptaktion der Seite („Rezept
  anlegen") steht über der Liste, per `Stack spacing={2}` von ihr abgesetzt.
- **Listeneinträge mit eigener Aktion** (Umschalter „Vormerken" der Rezept-Liste): Die Aktion steht neben dem
  `ListItemButton` im `ListItem` (`sx={{ gap: 1 }}`), nicht als `secondaryAction` – dessen reservierter Platz
  reicht nur für einen Icon-Button, ein Text-Button läge über dem Titel. Der Button behält seine Breite
  (`flexShrink: 0`), ein langer Titel bricht um. Ein **Icon-Button** darf dagegen als `secondaryAction`
  einer Link-Zeile stehen (Vorgemerkt-Seite): MUI reserviert dafür rechts Platz, Titel und Button
  überlappen nicht.
- **Symbol für „Eintrag weg"** – entschieden nach dem, was mit dem Objekt passiert, nicht nach der Liste:
  - **×** (`Close`): Der Eintrag verlässt die Liste, das Objekt bleibt bestehen – ein Bezug oder eine
    Zugehörigkeit endet (Vormerkung auf der Vorgemerkt-Seite, Zutat im Rezept). Verb im Toast: „entfernt".
  - **Papierkorb** (`Delete`): Das Objekt selbst verschwindet – es existiert nur hier oder wird aus dem
    Bestand genommen (Zutat auf der Zutaten-Seite, Rezept-Schritt). Verb im Toast: „gelöscht".

  Der Name für Screenreader nennt Objekt und Verb („Pfannkuchen entfernen", „Mehl löschen"). Grund: Ein
  Papierkorb liest sich als Löschen; stünde er für „aus der Liste nehmen", fürchtete der Nutzer um das
  Rezept. Das × ist ohne Beschriftung mehrdeutig (schließen, abbrechen) – am Ende einer Listenzeile, mit
  Screenreader-Namen und einem Toast, der sofort „entfernt" samt „Rückgängig" zeigt, trägt es trotzdem.
  Quellen (Designsysteme und Fachartikel, keine Studie): Soracom Design System „Delete or remove"
  (Remove = umkehrbar, Delete = endgültig, Papierkorb nur für Delete); UX Magazine „UI copy: Remove vs.
  Delete" (Papierkorb bei „Remove" wird als Löschen gelesen); NN/g „Cancel vs. Close" (Mehrdeutigkeit des ×).
- **Seitentitel mit Aktion** (Rezept-Detailansicht): Titel und Aktion in einer `Stack direction="row" spacing={2}`
  mit `alignItems: 'center'`, `justifyContent: 'space-between'`, `minHeight` in Touch-Target-Höhe und `mb: 1`;
  der Titel selbst ohne `gutterBottom`. Sonst verschiebt der Titelabstand die Mitte, und die Seite springt, wenn
  die Aktion erst nach dem Laden erscheint.
- **Kachel-Raster** (Einkaufsliste, ADR-S067-1): eine `List` mit `display: 'grid'`, drei Spalten
  `repeat(3, minmax(0, 1fr))` und `gap: 1`. Jede Kachel ist ein `ListItem disablePadding` mit Rahmen
  (`border: 1`, `borderColor: 'divider'`, `borderRadius: 1`) und Innenabstand `p: 1`. Oben steht der Name
  (`body1`), darunter die Menge (`body2`, `text.secondary`). Ohne Menge steht nur der Name. Anders als die
  Bring!-Kachel in ADR-S067-1 hat sie kein Icon (UI-Entwurf mit dem User). Jede Kachel ist antippbar – eine
  **offene** hakt ab, eine **abgehakte** holt zurück: Die ganze Fläche ist ein `ListItemButton` (Innenabstand
  `p: 1` dort statt am `ListItem`, `borderRadius: 'inherit'`, damit Hover und Ripple die runden Ecken halten); die Mindesthöhe von 44px gibt der Theme-Default. Eine
  **abgehakte** Kachel steht im Bereich „Abgehakt" unter einer Abschnittsüberschrift, ist gedämpft – Name und
  Menge `text.secondary` auf `action.hover`, rechnerisch etwa 5,3:1 (nicht gemessen) – und trägt den Zustand
  über ihren Bereich, die Farbe nur zusätzlich. Lange Wörter
  brechen per `hyphens: 'auto'` und notfalls per `overflowWrap: 'anywhere'` um, `minmax(0, …)` hält die Spalten
  gleich breit. Bei 375 px bleiben so etwa 90 px Text je Kachel (gerechnet, nicht gemessen).
- **Hauptaktion unter einer Liste** (Vorgemerkt-Seite, „Auf die Einkaufsliste"): `contained`, `fullWidth`,
  per `Stack spacing={2}` von der Liste abgesetzt – derselbe Abstand wie die Hauptaktion über einer Liste.
- **Fließtext und Leerzustand:** `Typography` mit `gutterBottom`, damit der Abstand zum folgenden
  Button dem einer Liste entspricht.
- **Formularfelder im Dialog:** `fullWidth` und `margin="dense"`.
- **Formularfelder auf einer eigenen Seite** (z. B. „Rezept anlegen", ADR-S135-4): `fullWidth` und `margin="normal"` – eine Seite mit vielen, teils mehrzeiligen Feldern braucht am Handy mehr Abstand zwischen den Feldern als ein Dialog mit zweien. Eine Hilfsaktion („Schritt hinzufügen") steht direkt unter den Feldern, zu denen sie gehört; die Hauptaktion („Speichern") ist davon per `Stack spacing={2}` abgesetzt – derselbe Theme-Abstand wie im Seitenrumpf.
- **Mehrere Meldungen an einem Feld** (Zutatenfeld, ADR-S135-4): Aufzählung als `FormHelperText component="ul"`; den Einzug (`1.25em` statt Browser-Default 40px) setzt das Theme für jedes `ul`-FormHelperText – die Aufzählungszeichen bleiben, damit die Listensemantik erhalten bleibt.
- **Abschluss-Aktionen eines Formulars** („Abbrechen", „Speichern"): eine Zeile, rechtsbündig, die
  Hauptaktion rechts – im Dialog liefert das `DialogActions`, auf einer eigenen Seite eine
  `Stack direction="row"` mit `sx={{ justifyContent: 'flex-end' }}` (`justifyContent` nimmt der Stack
  in MUI v7 nicht als Prop an). So stehen sie auf Seite und Dialog gleich, und
  die Hauptaktion liegt rechts im Daumenbereich.
- **Nachfrage vor einer destruktiven Aktion** (z. B. „Eingaben verwerfen?"): MUI `Dialog` mit
  `role="alertdialog"` und der Frage als Titel, ohne Erklärtext. Die sichere Aktion steht links und hat beim
  Öffnen den Fokus, die destruktive steht rechts als Text-Button in der Theme-Fehlerfarbe
  (`color="error"`) – sie ist kenntlich, ohne zur Hauptaktion zu werden. Escape und ein Klick neben die
  Nachfrage wirken wie die sichere Aktion: Eine beiläufige Geste darf nichts verwerfen.
- **Farbe:** Die Primärfarbe trägt die Hauptaktion einer Ansicht (`variant="contained"`, etwa
  „Zutat anlegen", „Speichern"). Ein Umschalter mit Text in einer Liste füllt deshalb auch im
  Zustand „an" nicht: aus `outlined`, an `text` – Text und Symbol tragen den Zustand, und viele
  eingeschaltete Zeilen konkurrieren nicht mit der Hauptaktion. Aktionen auf dunklem Grund (Snackbar) übernehmen dessen
  Textfarbe (`color="inherit"`) – Primärblau erreicht dort nicht die geforderten 4,5:1.

✅ Neuer Bearbeiten-Dialog: Felder `fullWidth margin="dense"`, Speichern `contained`, sonst keine eigenen Abstände.
❌ `sx={{ mt: 3 }}` an einer Überschrift, weil es „so besser aussah" – der Wert gehört ins Theme oder in diesen Abschnitt, sonst sieht die nächste Seite anders aus.
