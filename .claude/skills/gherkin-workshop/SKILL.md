---
name: gherkin-workshop
description: >
  Systematische Gherkin-Scenario-Entdeckung für eine User Story vor der Implementierung.
  Nutzt drei parallele RE-Techniken (Example Mapping, State-Transition-Analyse,
  Input-Partition-Analyse) und einen unabhängigen Review-Agenten in einem Qualitäts-Loop.
  Produziert vollständige, implementierungsreife Feature-Files.
  Idealerweise vor jeder Story-Implementierung einsetzen – auch wenn bereits
  eine Feature-Datei existiert, prüfe ob sie vollständig ist. Typische Trigger:
  „Gherkin schreiben", „Szenarien fehlen", „Feature-File unvollständig",
  „vor der Implementierung", „Was soll die US abdecken?", „welche Szenarien brauchen wir?",
  User nennt eine US-ID im Kontext von „loslegen", „anfangen" oder „als nächstes" –
  auch ohne explizite Erwähnung von Gherkin.
user-invocable: true
---

# Gherkin-Workshop

Aufruf: `/gherkin-workshop <US-ID>`
Beispiel: `/gherkin-workshop US-904`

---

<a id="GHW-pflicht-lektuere"></a>
## Pflicht-Lektüre

Lies vor dem Start – **abschnittsweise, nicht als Volldatei**, soweit das Projekt einen Weg dafür
anbietet (Navigationstabelle in `AGENTS.md`). Ganz lesen nur, wenn du fast alles brauchst.

- `docs/stories/user-stories.md` (Index) → `docs/stories/szenario_N_*.md` – Akzeptanzkriterien der Ziel-US (US-Präfix = Szenario-Nummer, oder `grep -l "US-NNN" docs/stories/`)
- `docs/reference/glossary.md` – Ubiquitäre Sprache (nur Begriffe daraus in Szenarien)
- `docs/process/e2e-testing.md` – Gherkin-Konventionen, Tag-Schema, Traceability-Regeln
- `docs/history/adr.md` – Explizite Entwurfsentscheidungen (Constraints für Szenarien)
- `docs/guidelines/coding-guideline-ux.md` – Interaction-Design-Prinzipien (Leer-Zustand, Feedback, Fehlermeldungen)
- `features/` – Bestehende Feature-Files (Pattern-Konsistenz)

---

<a id="GHW-kontext-laden"></a>
## Kontext laden

Gherkin-Szenarien sind die Spec – sie dürfen nachträglich nicht angepasst werden, um die
Implementierung zu bestätigen. Was hier unvollständig oder ungenau ist, zieht sich durch
alle folgenden Phasen.

Lies die Pflicht-Dateien. Lade bei konkretem Bedarf nach:
- `docs/reference/architecture.md` (bei architektonischen Fragen in [Story-Kern](#GHW-story-kern) oder [Regelentdeckung](#GHW-regelentdeckung))
- `docs/reference/skeleton-spec.md` / `docs/reference/mvp-spec.md` – nur bei konkretem Bedarf; `adr.md`
  hat Vorrang, weil diese Dateien Entscheidungen und unverifizierte Spec-Details vermischen

**Voraussetzung:** Falls die US-ID in `docs/stories/` nicht gefunden wird oder
`docs/reference/glossary.md` keine relevanten Entitäten enthält: stopp und frage den User –
alle folgenden Schritte bauen auf diesen Grundlagen auf.

Notiere schriftlich:

<a id="GHW-story-kern"></a>
**Story-Kern:**
- Was ist das Geschäftsziel?
- Welche Entitäten sind betroffen? (Name aus docs/reference/glossary.md)
- Welche Zustände kann jede Entität haben? (z.B. Ingredient: Aktiv / Soft-Deleted)
- Welche Operationen definiert die US? (Create / Read-Einzeln / Read-Liste / Update / Delete / Restore / Filter / Sort / andere)
- Welche expliziten Validierungsregeln nennt die US oder adr.md?

<a id="GHW-bestandsanalyse"></a>
**Bestandsanalyse:**
Existiert bereits eine Feature-Datei für diese US? Gesucht wird über das Feature-Tag, nicht über
den Dateinamen – mehrere Stories teilen sich eine Entität (`grep -l '@US-NNN' features/`).
- **JA:** vollständig lesen und notiere:
  - Vorhandene Szenarien und Tags
  - Offensichtliche Lücken
- **NEIN:** Notiere „neu anlegen". [Scenario-Entdeckung](#GHW-scenario-entdeckung) startet mit leerem Pool.

<a id="GHW-verwandte-stories"></a>
**Verwandte Stories:** `python3 -m prozesscode.verwandte-stories US-NNN` ausführen. Es nennt aus dem [fachlichen Index](../../../docs/stories/user-stories.md#UST-index) die Stories mit derselben oder der umgekehrten Operation auf derselben Entität, jeweils mit Stufe, und die Abschnitte in `adr.md` und im Entscheidungsarchiv, die die Story nennen. Anlass: Ein Workshop übernahm still das Kriterium einer anderen Story und hob einen Aufschub im Archiv auf (CM-S164-1).
- Die Ausgabe dem User vorlegen, **bevor** die [Regelentdeckung](#GHW-regelentdeckung) beginnt. Je verwandter Story entscheidet er: gemeinsamer Workshop oder ausdrücklich gezogene Grenze – die Grenze als Verweis in beide Story-Texte schreiben.
- Eine Operation, die laut Ausgabe einer anderen Story gehört, und ein Aufschub aus dem Archiv kommen erst nach diesem Entscheid in die Szenarien.
- Ändert der Workshop den Schnitt (neue Operation, Stories zusammengelegt), die Zeilen im Index mitziehen.
- Meldet das Werkzeug eine fehlende Index-Zeile: zuerst ergänzen (Entität aus dem Glossar, Operation aus der Liste im Index), dann erneut aufrufen.

<a id="GHW-adr-constraints"></a>
**Constraints aus adr.md:**
Welche Entscheidungen betreffen diese US?
(z.B. „Soft-Delete-Pattern", „IDs sind UUIDs", „Sortierung alphabetisch nach Name")

<a id="GHW-eingabefelder"></a>
**Eingabefelder (für die [Scenario-Entdeckung](#GHW-scenario-entdeckung), Agents B + C):**
Welche Felder nimmt jede Operation als Eingabe?
Pro Feld: Name, Typ (String / Zahl / Enum / Referenz), bekannte Constraints (NOT NULL, max. Länge, unique, etc.)

**Wertebereiche:** Für jeden Zahlwert, jedes Datum und jede Sammlung der Story – eingegeben
**oder berechnet** (Summe, Anzahl) – den realistischen Bereich nach
[ADR-S154-1](../../../docs/history/adr.md) entwerfen und dem User zur Bestätigung vorlegen
(Regelentdeckung). Die bestätigten Werte samt Überlegung gehören in die ADR des Features.

<a id="GHW-ux-kontext"></a>
### UX-Kontext (für die [Scenario-Entdeckung](#GHW-scenario-entdeckung), alle Agents)

Prüfe für jede Operation aus dem [Story-Kern](#GHW-story-kern) welche UX-Prinzipien zutreffen – notiere je "Relevant" oder "Nicht relevant" mit einem Satz Begründung:
- **[Leerer Zustand](../../../docs/guidelines/coding-guideline-ux.md#CGU-leerer-zustand):** Gibt es Listen oder Ansichten, die leer sein können? Bei "Relevant": Leerer Zustand erfordert Erklärungstext ("Noch keine X angelegt.") + nächste Aktion.
- **[Sichtbares Feedback](../../../docs/guidelines/coding-guideline-ux.md#CGU-feedback):** Gibt es mutierende Operationen, die auf eine Server-Antwort warten? Bei "Relevant": Lade- und Bestätigungszustand beschreiben.
- **[Fehlermeldungen als Hilfe](../../../docs/guidelines/coding-guideline-ux.md#CGU-fehlermeldungen):** Gibt es Fehlerfälle mit UI-Fehlermeldungen? Bei "Relevant": Format "[Was ist falsch]." oder "[Was ist falsch] ([Constraint])." – Platzierung nahe am betroffenen Element.
- **[Pflichtfeld-Affordance](../../../docs/guidelines/coding-guideline-ux.md#CGU-formular-baseline)** (motiviert durch [Least Surprise](../../../docs/guidelines/coding-guideline-ux.md#CGU-least-surprise))**:** Hat eine Operation ein Formular mit Pflichtfeldern? Bei "Relevant": Pflichtfelder müssen erkennbar markiert sein – eigenes Szenario (→ Formular-/Dialog-Baseline in der [UI-Verhaltens-Checkliste](#GHW-ui-verhaltens-checkliste); Details: [UX-Guideline „Formular-/Dialog-Baseline"](../../../docs/guidelines/coding-guideline-ux.md#CGU-formular-baseline)).

Notiere alle Blöcke schriftlich – die [Scenario-Entdeckung](#GHW-scenario-entdeckung) übergibt sie verbatim an die Agents.

---

<a id="GHW-nutzungskontext"></a>
## Nutzungskontext & Ablauf (Dialog mit User, vor der Regelentdeckung)

Der [UX-Kontext](#GHW-ux-kontext) und die [UI-Verhaltens-Checkliste](#GHW-ui-verhaltens-checkliste)
prüfen Formular-Mechanik: Leerzustand, Feedback, Fokus, Abbrechen. Ob der Weg zum Ziel überhaupt
passt, entscheidet sich früher – daran, wer in welcher Lage was erreichen will und wie diese
Person über die Sache denkt. Fehlt dieser Schritt, entsteht die Eingabe entlang des Datenmodells
statt entlang des Nutzers, und ganze Szenarien-Gruppen werden für eine Bedienung geschrieben, die
niemand so haben will.

**Beispiel:** Eine Zutatenzeile als „Zutat suchen, dann Menge in deren Einheit eintragen" folgt dem
Datenmodell. Gedacht und gesprochen wird aber „250 g Mehl" – Menge → Einheit → Zutat → Zusatz – und
„5 Äpfel" ganz ohne Einheit. Wer das erst nach den Szenarien bemerkt, schreibt eine Gruppe von
Such-Szenarien für eine Eingabe, die danach einem anderen Modell weicht.

**Vorgehen:** Entwirf die Punkte unten zuerst selbst – aus den Personas in
`docs/stories/user-stories.md`, dem Szenario-Narrativ der Story und vorhandenen Beispieldaten –,
dann lege den Entwurf dem User zur Korrektur vor. Fragen ohne eigenen Entwurf verschieben die
Vorarbeit auf den User.

- **Wer, wo, womit:** Persona, Situation (Küche, unterwegs, abends auf dem Sofa), Gerät, freie
  Hände, Ablenkung.
- **Auslöser und Ziel:** Was hat die Person gerade vor sich (Kochbuch, Webseite, nur den Kopf), und
  woran merkt sie, dass sie fertig ist?
- **Mentales Modell:** Wie würde sie die Sache in eigenen Worten sagen oder aufschreiben – in
  welcher Reihenfolge, in welcher Form? Die Eingabe folgt dieser Form, nicht dem Datenmodell.
  Liegen echte Beispieldaten vor (Altbestand, Import-Quellen), am Bestand prüfen, nicht schätzen.
- **Vorbilder:** Wie lösen etablierte Apps, die der User kennt, dieselbe Aufgabe? Was davon
  übernehmen, was bewusst nicht?
- **Ablauf:** Schritte vom Auslöser bis zum Ziel, einschließlich der späteren Korrektur (z.B. nach
  dem Kochen eine Menge anpassen).
- **Bewertete Alternativen:** Für jede Darstellungs- oder Eingabeentscheidung, die Szenarien
  entstehen oder wegfallen lässt, mindestens eine Alternative mit ihrem Tradeoff gegen die Punkte
  oben bewerten. „Kennt man so" oder „war im alten System so" ist kein Argument, sondern der
  Hinweis auf eine Konvention, deren Nutzen hier erst zu zeigen ist.

**Abgrenzung:** Layout, Komponenten und Abstände gehören nicht hierher, sondern in den UI-Entwurf
vor der Umsetzung (Skill `implementing-scenario`, Vorabanalyse). Hier zählt nur, was das
**Verhalten** und damit die Szenarien ändert.

**Ergebnis:** Ein schriftlicher Block „Nutzungskontext", vom User bestätigt. Er ist der Maßstab für
die Fragen der [Regelentdeckung](#GHW-regelentdeckung), geht verbatim an die Agents der
[Scenario-Entdeckung](#GHW-scenario-entdeckung) und landet gekürzt in der Beschreibung unter
`Feature:` der Feature-Datei – dort liest ihn der UI-Entwurf bei der Umsetzung.

---

<a id="GHW-regelentdeckung"></a>
## Regelentdeckung (Dialog mit User)

Ziel: Domänenwissen erfassen, das nicht aus Dokumenten ableitbar ist – und latente
Anforderungen aufdecken, die noch nicht in der User Story formuliert wurden.

<a id="GHW-dialog-fuehrung"></a>
### Wie der Dialog funktioniert

Mehrere Runden sind ausdrücklich erwünscht. Starte mit **Tracer-Bullet-Fragen**: Das sind
die 2–3 Fragen, deren Antworten möglichst viele andere Fragen von selbst beantworten.
Erst wenn diese geklärt sind, folgen spezifischere Fragen in weiteren Runden.

**Warum Tracer Bullets zuerst?** Eine Antwort wie „Name ist case-insensitiv beim
Duplikat-Check" beantwortet gleichzeitig Fragen zu Groß-/Kleinschreibung, Trimming-Logik
und Fehlermeldungstext. Wer zuerst die Fragen mit der höchsten Aufklärungswirkung stellt,
braucht insgesamt weniger Runden.

Faustregel pro Runde: **maximal 3–5 Fragen**, Tracer Bullets idealerweise zuerst.
Keine Fragen stellen zu Dingen, die aus den Docs ableitbar sind – das signalisiert dem User,
dass die Vorbereitung in [Kontext laden](#GHW-kontext-laden) übersprungen wurde.

Typische Frage-Kategorien:

| Kategorie | Beispiele |
|-----------|-----------|
| Tracer Bullets | „Welche Felder sind bei welchen Operationen Pflicht?" / „Gibt es Zustände oder Kombinationen, die du für besonders fehleranfällig hältst?" |
| Eindeutigkeit | „Case-sensitiv? Werden Leerzeichen beim Vergleich ignoriert?" |
| Grenzfälle | „Was passiert wenn [Szenario X] und [Zustand Y] gleichzeitig gelten?" |
| Fehlermeldungen | „Spezifische oder generische Meldung für [Fehlerfall]?" |
| Latente Regeln | „Gibt es Regeln, die sich nicht aus den Akzeptanzkriterien ergeben, aber wichtig sind?" |
| Technische Fehler | „Gibt es für diese Operation Fehlerverhalten jenseits der allgemeinen Behandlung (→ adr.md: Querschnittliche Fehlerbehandlung)?" |
| Draft-Saving & Abbrechen | „Wie komplex sind die Eingaben dieses Formulars? Trivial → kein Draft-Saving, Abbrechen ohne Rückfrage (Standard). Nicht-trivial → (1) Soll es einen 'Als Entwurf speichern'-Button geben? Falls ja: Abbrechen bietet Entwurf-Option an. Falls nein: (a) Abbrechen ohne Rückfrage oder (b) Bestätigungsdialog? (→ [UX-Guideline „Destructive Actions schützen"](../../../docs/guidelines/coding-guideline-ux.md#CGU-destructive-actions))" |

<a id="GHW-grill-me"></a>
### grill-me für tiefere Exploration

Aktiviere den `grill-me`-Skill wenn der Dialog keinen neuen Informationsgewinn mehr bringt –
d.h. Antworten bestätigen nur bereits Bekanntes, ohne neue Constraints oder Fälle aufzudecken.
Das passiert typischerweise nach 4–5 Runden, aber das Kriterium ist der sinkende
Erkenntnisgewinn, nicht die Rundenzahl. `grill-me` ist auch sinnvoll wenn: grundlegende
Unklarheiten bestehen, die US nur den Standardfall beschreibt (keine Fehlerfälle, keine
Zustandsübergänge), oder das Domänenmodell unvollständig ist.

Warte nach jeder Runde auf die Antwort des Users – Widersprüche entstehen oft erst durch die
Kombination zweier Antworten. Prüfe nach jeder neuen Antwort alle bisherigen rückwirkend auf
Konsistenz.

Der Dialog ist abgeschlossen, wenn:
- Jede Operation aus [Story-Kern](#GHW-story-kern) hat entweder (a) mindestens eine geklärte Validierungsregel
  oder (b) der User hat explizit bestätigt, dass keine gilt – notiere dies als Befund.
  Ohne explizite Bestätigung ist die Abwesenheit einer Antwort kein Abschluss.
- Alle Zustände aus [Story-Kern](#GHW-story-kern) haben definiertes Verhalten bei allen dortigen Operationen –
  außer einer Operation wurde durch adr.md oder explizite User-Aussage als „nicht
  applicable" markiert
- Keine offenen Widersprüche bestehen – prüfe: Widerspricht Antwort X der Antwort Y
  zu derselben Entität / Operation / Zustand?
- Keine Regel verlangt eine Bedienung, die dem bestätigten [Nutzungskontext](#GHW-nutzungskontext)
  widerspricht (etwa eine Eingabereihenfolge gegen das mentale Modell)
- Technische Fehler: entweder story-spezifisches Verhalten dokumentiert, oder explizit
  bestätigt dass die allgemeine Behandlung (adr.md: Querschnittliche Fehlerbehandlung)
  gilt – „keine Antwort" ist kein Abschluss
- Draft-Saving & Abbrechen: für jedes Formular dieser Story explizit entschieden — trivial (→ kein Draft-Saving, Abbrechen ohne Rückfrage) oder nicht-trivial (→ Draft-Saving ja/nein, Abbrechen-Verhalten per [UX-Guideline „Destructive Actions schützen"](../../../docs/guidelines/coding-guideline-ux.md#CGU-destructive-actions) geklärt); bei Draft-Saving oder Bestätigungsdialog: Szenarien eingeplant
- [UI-Verhaltens-Checkliste](#GHW-ui-verhaltens-checkliste) (siehe unten) vollständig abgearbeitet

<a id="GHW-ui-verhaltens-checkliste"></a>
### UI-Verhaltens-Checkliste (Pflichtprüfung vor Abschluss der Regelentdeckung)

Diese Aspekte werden sonst als Implementierungsdetails entschieden — ohne Gherkin-Deckung.
Prüfe jeden Punkt für **jede** Operation aus [Story-Kern](#GHW-story-kern) – auch für Operationen ohne Formular
und ohne Dialog (Bedienelement in einer Listenzeile, Button in einem Toast). Trifft ein Punkt
auf eine Operation nicht zu, wird er unten als „Nicht relevant" notiert; das ist der vorgesehene
Weg – nicht der stille Ausschluss der ganzen Tabelle für diese Operation.
Für jeden relevanten Aspekt ohne vorhandenes Szenario: jetzt ein Szenario formulieren,
nicht später als Implementierungsdetail überlassen.

| Aspekt | Prüffrage | Wenn relevant und kein Szenario vorhanden |
|--------|-----------|-------------------------------------------|
| **Nach erfolgreicher Aktion** | Schließt sich der Dialog/das Formular nach dem Absenden? Werden Felder zurückgesetzt? Erscheint eine Bestätigung? | Szenario formulieren, das den sichtbaren Zustand nach Erfolg beschreibt |
| **Abbrechen** | Gibt es einen Abbrechen-Pfad (Button, Escape, Klick außerhalb)? Wohin führt er? Gehen Eingaben verloren? | Szenario formulieren, das die Abbrechen-Navigation und den Endzustand beschreibt |
| **Feld-Initialisierung** | Welche Werte **und Fehler-/Validierungszustände** zeigen Felder beim Öffnen — beim *ersten* Öffnen (Leer, Defaults, vorausgefüllt?) **und beim erneuten Öffnen nach einem abgebrochenen oder fehlgeschlagenen Versuch** (bleibt eine alte Fehlermeldung/Markierung stehen?) | Szenario je relevantem Öffnungs-Kontext, das den sichtbaren Zustand beschreibt — inkl. „kein Rest-Fehler nach Abbrechen + erneutem Öffnen" |
| **Async-Zustände & Sperren während Pending** | Welche Bedienelemente lassen sich während einer laufenden mutierenden Aktion auslösen? **Alle** konfliktträchtigen/schließenden Kontrollen (auslösender Button, **Abbrechen, Escape, Backdrop**) müssen gesperrt sein — nicht nur der Auslöser ([UX-Guideline „Sichtbares Feedback"](../../../docs/guidelines/coding-guideline-ux.md#CGU-feedback) „Sperren während Pending"). | Szenario je Kontrolle, das die Sperre während der laufenden Aktion beobachtet |
| **Transientes Feedback (Toast/Snackbar)** | Zeigt die Operation eine Rückmeldung, die von selbst wieder verschwindet? Dann je eigene Prüffrage: Wie lange bleibt sie stehen? Wodurch verschwindet sie außer durch Zeitablauf (Klick daneben, Klick auf eine Aktion darin)? Lässt sie sich manuell schließen (auf Touch Pflicht – dort gibt es kein Hover, das die Zeit anhält)? Was passiert, wenn die Operation ein zweites Mal ausgelöst wird, bevor die erste Rückmeldung weg ist – erbt die zweite die Restlaufzeit der ersten? Trägt die Rückmeldung eine Aktion (z.B. Rückgängig): auf welchen Vorgang wirkt sie, wenn mehrere kurz nacheinander liefen? | Szenario je beobachtbarem Aspekt – Lebensdauer, Schließbarkeit und der Wirkbereich einer Aktion darin sind je eigene Fehlergründe |
| **Pflichtfeld-Affordance** | Hat das Formular Pflichtfelder? Sind sie als solche markiert (statisch, vor jeder Eingabe sichtbar)? | Eigenes Happy-Path-Szenario „Pflichtfelder sind als solche markiert" (getestet **beim Öffnen**, nicht im Error-Szenario) |
| **Autofokus beim Öffnen** | Liegt der Fokus beim Öffnen auf dem visuell ersten Feld? | Eigenes Happy-Path-Szenario (E2E: visuell oberstes Input hat Fokus) + Guideline-Invariant „kein CSS-Reorder von Formularfeldern" |
| **Fokus nach Validierungsfehler** | Springt der Fokus nach Submit-Fehler aufs erste fehlerhafte Feld? | **Asserts an bestehende Error-Szenarien** (kein neues Szenario): ein Fall „erstes Feld fehlerhaft" + ein Fall „nur späteres Feld fehlerhaft" |
| **Tastatur & Dialog-Fokus** (Enter-Submit, Escape, Fokus-Falle/-Rückkehr) | Liefert das Framework/HTML-native das Verhalten (echtes `<form>`, MUI `Dialog`)? | **Kein Szenario** — per [UX-Guideline „Formular-/Dialog-Baseline"](../../../docs/guidelines/coding-guideline-ux.md#CGU-formular-baseline) + Review erzwingen |
| **Erreichbarkeit (Navigation)** | Entsteht durch diese Story eine neue Seite/Route, **und** existiert bereits mindestens eine andere Seite in der Anwendung? | Szenario „Wie kommt der Nutzer zu [Seite]" formulieren. Es ist querschnittlich (siehe [Ablage-Regel](#GHW-ablage-regel) unten) und gehört daher in `features/navigation.feature`, Tag `@CROSS-navigation`. Ist diese Story die **erste** Seite der Anwendung (keine andere Seite existiert), gibt es noch nichts, wohin navigiert werden könnte: „Nicht relevant" notieren. Strukturelle Vorgabe (Nav-Eintrag je Route): [UX-Guideline „Erreichbarkeit / Navigation"](../../../docs/guidelines/coding-guideline-ux.md#CGU-navigation). |

**Träger-Regel (welcher Mechanismus bekommt ein Szenario?):**
Frage pro Mechanismus zuerst: *Liefert das Framework / HTML-native das Verhalten?*
- **Ja → kein Szenario**, per [UX-Guideline „Formular-/Dialog-Baseline"](../../../docs/guidelines/coding-guideline-ux.md#CGU-formular-baseline) + Review erzwingen (sonst testet das Szenario nur das Framework).
- **Nein (eigene Logik) → Szenario/Assert.** Dabei: statische Affordance (Markierung) → **eigenes** Szenario beim Öffnen (one-behavior, eigener Fehlergrund). Nur im Fehlerzustand beobachtbare Mechanik (Fokus aufs erste fehlerhafte Feld) → **Asserts an bestehende Error-Szenarien**, weil „erstes fehlerhaftes Feld" mehrere Input-Partitionen braucht, die die Error-Szenarien schon liefern. Begründung + Details: [UX-Guideline „Formular-/Dialog-Baseline"](../../../docs/guidelines/coding-guideline-ux.md#CGU-formular-baseline).

<a id="GHW-ablage-regel"></a>
#### Ablage-Regel (gehört das Szenario in die Story-Feature-Datei?)

Der Workshop läuft je User Story und legt Szenarien standardmäßig in deren Feature-Datei ab.
Prüfe jedes Szenario aus dieser Checkliste vorher gegen den **Querschnitts-Test**:

> Lässt sich sein Given/When/Then ohne Bezug auf die konkrete Entität formulieren, und würde es
> auf einer zweiten Seite identisch gefordert?

Beide Teile ja → das Verhalten ist querschnittlich und gehört **nicht** in die Story-Feature-Datei,
sondern in eine `@CROSS-<domain>`-Datei (Tag-Schema: [`docs/process/e2e-testing.md`](../../../docs/process/e2e-testing.md#E2E-tag-konventionen)). Sonst
sammelt sich in der Story-Datei Verhalten, das mit der Story nichts zu tun hat, und muss beim
Hinzufügen jeder weiteren Seite nachträglich angefasst werden. Typische Treffer: Navigation,
Sperren während Pending, Undo-/Toast-Verhalten, Fokusführung.

Nicht hier zu klären ist, wodurch gesichert ist, dass sich die **übrigen** Seiten ebenso
verhalten (eine Querschnitts-Datei nutzt eine Seite als Vertreter) – das regelt **ADR-S112-5**
über geteilte Implementierung, Import-Guard, eine parametrisierte Suite und eine
Fähigkeits-Deklaration je Seite. Der Umzug **bestehender** Szenarien ist dort ebenfalls verortet
(Migrationsschritt „Szenarien umziehen + umtaggen + Tests umbenennen", gebunden an die zweite Seite) – dieser Skill entscheidet nur über
**neu entdeckte** Szenarien.

Notiere das Ergebnis der Checkliste schriftlich — für jeden Aspekt entweder:
- „Relevant – Szenario formuliert: [Titel]"
- „Relevant – bereits durch Szenario [Titel] abgedeckt"
- „Nicht relevant – [ein Satz Begründung]"

**Achtung:** Offenbart der Dialog eine Architekturentscheidung, die nicht in adr.md
steht (z.B. eine neue Verhaltenssemantik oder ein neues Zustandsmodell)? → Stopp.
Per AGENTS.md-Regel: Business-Logik-Entscheidungen beim User nachfragen und erst dann
in adr.md dokumentieren, bevor Szenarien geschrieben werden.

---

<a id="GHW-regel-tiefe"></a>
## Tiefe je Regel (Dialog mit User, nach der Regelentdeckung)

Die Agents und der [Review-Loop](#GHW-review-loop) prüfen jede Regel auf Vollständigkeit: jede
Regel ein Fehlerszenario, jede Mehrdeutigkeit aufgelöst. Für eine Regel, die bald ersetzt wird, wirkt
das wie eine Sperrklinke – jede Runde findet neue Ränder, jeder Fix bringt eine neue Regel mit neuen
Rändern, und spezifiziert, umgesetzt und getestet wird Verhalten, das danach weicht. Dieser Schritt
legt deshalb vor der [Scenario-Entdeckung](#GHW-scenario-entdeckung) fest, wie tief jede Regel
spezifiziert wird.

**Vorgehen:** Beantworte für jede Regel aus der [Regelentdeckung](#GHW-regelentdeckung) –
einschließlich der [UI-Verhaltens-Checkliste](#GHW-ui-verhaltens-checkliste) – zwei Fragen. Entwirf
die Antworten selbst und begründe jede mit der Story, auf die sie sich stützt; dann lege die Liste
dem User zur Bestätigung vor. Wie lange eine Regel gilt, ist Fachwissen.

1. **Ab wann wird sie gebraucht?** Wird sie erst in einer späteren Ausbaustufe gebraucht, wird sie
   auch erst dort spezifiziert und umgesetzt. Einzige Ausnahme: Der Aufschub ist teurer als das
   Umsetzen jetzt. „Einfach umzusetzen" allein ist kein Grund.
   - **Kosten jetzt:** Code, die Tests dazu und das Risiko, dass sich erst beim Ausprobieren
     zeigt, dass typische Fälle falsch laufen – die Korrektur kostet dann einen ganzen
     Entwicklungsdurchlauf.
   - **Kosten später:** bestehende Daten migrieren, fertige Teile umbauen.
2. **Ist ihre Ablösung fest eingeplant?** Fest eingeplant heißt: Eine Story ersetzt oder ändert die
   Regel ausdrücklich und ist einer zugesagten Ausbaustufe zugeordnet. Eine Story mit dem Vermerk
   „kommt vielleicht" (z. B. eine geparkte Story) oder eine offene Frage zählt nicht – die Regel
   gilt dann als stabil. Mit zu prüfen sind die Akzeptanzkriterien **späterer Stufen derselben
   Story**: Ändert eins davon das Verhalten, ist die Regel für die frühere Stufe eine
   Übergangsregel. Ein Szenario, das dieses Verhalten behauptet – auch dessen Abwesenheit („keine
   Meldung am Titel") –, wird so geschrieben, dass es die spätere Stufe übersteht, oder kommt im
   Kopf der Feature-Datei auf die Liste der Punkte für den Workshop jener Stufe.

| Einstufung | Tiefe |
|---|---|
| Stabil | Volle Tiefe, wie in den folgenden Schritten beschrieben |
| Übergangsregel (Ablösung fest eingeplant) | Gutfall und die typischsten Fehler – keine Grenzfälle, keine weiteren Partitionen. Verhalten außerhalb dieser Fälle darf unbestimmt bleiben, solange kein [teurer Schaden](#GHW-schaden) möglich ist |

**Typisch heißt häufig:** ein Fall, der im beabsichtigten Gebrauch oft vorkommt – belegt durch seine
Häufigkeit in echten Daten, wo es sie gibt, sonst durch den [Nutzungskontext](#GHW-nutzungskontext).
Ein seltener Fall fällt weg, auch wenn er normal ist. Beispiel: In einer Sammlung von gut tausend
Zutatenzeilen schreiben zehn Menge und Einheit zusammen („250g") – normal, aber selten; für eine
Übergangslösung kein eigenes Szenario.

**Eingaben, die erst die Nachfolgelösung unterstützt,** sind keine typischen Fehler, auch wenn sie
häufig sind – sie werden mit der Ablösung gültig. Sie bekommen nur dann ein Szenario, wenn ihre
unbestimmte Behandlung sie still falsch speichern könnte (sie sehen wohlgeformt aus, werden aber
anders gemeint); sonst genügt der unbestimmte Pfad.

<a id="GHW-schaden"></a>
### Schaden durch unbestimmtes Verhalten

Möglich sind falsche oder verlorene Daten und eine
Seite, die sich nicht mehr bedienen lässt. Ein solcher Schaden braucht ein Szenario, wenn seine
Behebung – wie oft er vorkommt mal was sie kostet – teurer ist als Szenario und Umsetzung. Daten,
die vor der nächsten Ausbaustufe ohnehin verworfen werden, senken diese Kosten. Beispiel: Eine
gelöschte Zutat lässt ein Rezept nicht mehr anzeigen – selten, einmalig zu beheben, und die Daten
sind noch Wegwerfdaten; kein Szenario.

<a id="GHW-stabiles-in-uebergang"></a>
### Stabiles in einer Übergangsregel

Enthält eine Übergangsregel eine stabile Regel – etwa die
Wertgrenzen eines gespeicherten Felds, die auch die Nachfolgelösung prüft –, behält die stabile ihre
volle Tiefe. Benenne den stabilen Teil über seine Quelle (ADR, Akzeptanzkriterium); volle Tiefe
bekommt nur, was diese Quelle festlegt, alles Übrige derselben Regel bleibt Übergang. Beispiel: Die
Wertgrenzen einer Menge (größer als 0, Nachkommastellen, Maximum) stehen in einer ADR und sind
stabil; woran der Zerleger eine Menge erkennt (Vorzeichen oder Komma am Zeilenanfang), steht dort
nicht und gehört zum Zerleger – keine Grenzfälle dafür.

<a id="GHW-regel-tiefe-ergebnis"></a>
### Ergebnis der Tiefe je Regel

Eine Liste „Tiefe je Regel" (Regel · gebraucht ab · ablösende Story oder „keine fest
eingeplante" · Tiefe), vom User bestätigt. Sie geht verbatim an die Agents der
[Scenario-Entdeckung](#GHW-scenario-entdeckung) und an den Review-Agenten. Der Kopf der
Feature-Datei nennt die Übergangsregeln mit ihrer ablösenden Story, damit Umsetzung und spätere
Workshops sehen, welche Szenarien mit der Ablösung entfallen.

---

<a id="GHW-scenario-entdeckung"></a>
## Parallele Scenario-Entdeckung

Starte drei Sub-Agenten **parallel** (in einer einzigen Nachricht mit drei Agent-Aufrufen).
Befülle die `[Platzhalter]` vor dem Senden mit den konkreten Werten aus [Kontext laden](#GHW-kontext-laden) und [Regelentdeckung](#GHW-regelentdeckung).

Jeder Agent bekommt (jeweils aus dem gleichnamigen Block des [Kontext-Ladens](#GHW-kontext-laden)):
- [Story-Kern](#GHW-story-kern) inkl. Entitäten + Zustände
- [Eingabefelder](#GHW-eingabefelder) mit Typen und Constraints
- User-Antworten aus dem Dialog der [Regelentdeckung](#GHW-regelentdeckung) – **verbatim, nicht paraphrasiert**
  (Paraphrasen können implizite Regeln verlieren, die der User beiläufig formuliert hat)
- [Constraints aus adr.md](#GHW-adr-constraints) – nur US-bezogene + allgemeine Architekturregeln
- Bestehende Szenarien aus der [Bestandsanalyse](#GHW-bestandsanalyse) („keine" wenn neu)
- [UX-Kontext](#GHW-ux-kontext) – welche UX-Prinzipien gelten, mit Relevanzbewertung
- [Nutzungskontext](#GHW-nutzungskontext) – vom User bestätigt, verbatim
- [Tiefe je Regel](#GHW-regel-tiefe) – vom User bestätigt, verbatim

**Warum parallel?** Jede Technik hat blinde Flecken. Example Mapping findet Business Rules,
State-Transition findet vergessene Zustandskombinationen, Input-Partition findet
Feldvalidierungen. Zusammen decken sie systematisch mehr ab als jede Technik allein.

Der Prompt für jeden Agent ist der Inhalt der jeweiligen Referenz-Datei, befüllt mit deinen
Werten aus [Kontext laden](#GHW-kontext-laden) und [Regelentdeckung](#GHW-regelentdeckung). Lies jede Datei unmittelbar vor dem Agent-Aufruf und füge den Inhalt
als Instruktionen in den Prompt ein:
- **Agent A – Example Mapping** → `references/agent-a-example-mapping.md`
- **Agent B – State-Transition-Analyse** → `references/agent-b-state-transition.md`
- **Agent C – Input-Partition-Analyse** → `references/agent-c-input-partition.md`

Starte alle Agents parallel (je ein unabhängiger Agent-Aufruf, alle in einer Antwort) –
nicht sequentiell. Warum: Sequentielle Starts würden es späteren Agents ermöglichen, die
Outputs früherer zu sehen und unbewusst zu kopieren, statt eigenständig zu analysieren.

Warte auf alle Outputs bevor [Synthese](#GHW-synthese) beginnt. Wenn ein Agent-Output leer oder
offensichtlich inkonsistent mit dem Input ist, wiederhole diesen Agent-Aufruf.

---

<a id="GHW-synthese"></a>
## Synthese

Führe die Outputs von A, B, C zusammen:

1. **Deduplizierung:** Semantisch gleiche Szenarien zusammenführen. Behalte die präzisere
   Formulierung. Verliere keine Information – nur echte Duplikate entfernen.

2. **Widersprüche auflösen:** Wenn Agents verschiedene Outcomes für denselben Fall beschreiben,
   prüfe gegen adr.md und US-Akzeptanzkriterien. Nicht auflösbar?
   → Als offene Frage markieren und User fragen (kein Weitermachen mit Widerspruch).

   Wie Widersprüche erkennen:
   - Gleicher Szenario-Titel oder gleicher Given+When → unterschiedliches Then = Widerspruch
   - Komplementäre Fälle (ein Agent: „Zutat existiert", anderer: „Zutat existiert nicht")
     sind **kein** Widerspruch – beide in den Pool aufnehmen

3. **Vollständige Gherkin-Szenarien formulieren** (Formatregeln: [`docs/process/e2e-testing.md`](../../../docs/process/e2e-testing.md#E2E-bdd-gherkin)):
   - Background: übernehmen wenn vorhanden und die Given-Steps noch mit docs/reference/glossary.md-Entitäten
     und adr.md-Zustandsmodell übereinstimmen; bei Zweifel verwerfen und neu definieren –
     ein unpassender Background korrumpiert still alle darunterliegenden Szenarien, während
     Redundanz nur kosmetisch ist. Neu definieren wenn Voraussetzungen für alle Szenarien
     identisch sind.
   - Konkrete Werte statt Platzhalter (z.B. „Tomaten" statt „[Zutat]")
   - Mutierende Szenarien (create/delete/update): Then beschreibt vollständigen sichtbaren
     Endzustand, nicht nur die geänderte Eigenschaft
   - Parametrisierbare Szenarien: Wenn mehrere error-Szenarien dieselbe Fehlermeldung und
     denselben Prozessfluss haben, nur der Eingabewert variiert, mit Kommentar
     `# Kandidat für Scenario Outline` markieren – Entscheidung trifft der User in der Freigabe

4. **Sortierreihenfolge:**
   - Kategorienreihenfolge: happy-path → error → edge-case
   - **Innerhalb jeder Kategorie – Aufbau-/Abhängigkeitsprinzip (PRIMÄR):** Ein Szenario, dessen
     Vorbedingung oder Then-Aussage ein Verhalten *voraussetzt*, das ein anderes Szenario erst
     etabliert, kommt **nach** diesem. Atomare/grundlegende Verhaltensbausteine vor den darauf
     komponierten. Prüffrage je Szenario-Paar: „Setzt B voraus, dass das in A geprüfte Verhalten
     bereits funktioniert?" Ja → A vor B; steht es andersherum → umsortieren.
     Kanonisches Beispiel (echte Inversion, die ohne diese Regel durchrutschte): „Abbrechen
     schließt Dialog und verwirft Eingaben" (atomar: Abbrechen schließt + leert) muss VOR „Felder
     nach Abbrechen beim erneuten Öffnen wieder leer" (komponiert: setzt Schließen+Leeren voraus,
     um den Reopen-Zustand überhaupt prüfen zu können). Folge der Inversion: das komponierte
     Szenario muss beide Verhaltensteile auf einmal erzwingen, und das atomare wird zum
     wirkungslosen Guard-Test ohne eigenen RED-Beitrag.
   - **Innerhalb happy-path (SEKUNDÄR, bei gleicher Abhängigkeitsstufe):** trivialster Anwendungsfall
     zuerst, dann zunehmend komplexer (z.B. erst „Leere Liste anzeigen", dann „anlegen", dann
     „mehrere sortiert anzeigen"). Szenarien ohne Backend-Interaktion (reine UI-Zustandsprüfungen
     wie Feld-Init, Abbrechen) kommen vor Szenarien mit mutierenden Server-Anfragen.
   - Innerhalb error: häufigster Fehler im Produktivbetrieb zuerst
   - Innerhalb edge-case: schwerwiegendste Konsequenz bei fehlendem Test zuerst

Der Entwurf muss vollständig ausformuliert sein, bevor [Review-Loop](#GHW-review-loop) beginnt –
der Review-Agent kann nur prüfen, was er lesen kann.

---

<a id="GHW-review-loop"></a>
## Review-Loop

Lies `references/agent-review.md` – der Inhalt ist der Prompt für den Review-Agenten.
Füge ihn zusammen mit diesen Inputs in den Agent-Aufruf ein:
- Feature-Entwurf aus [Synthese](#GHW-synthese) (vollständig, verbatim)
- User Story + Akzeptanzkriterien (verbatim aus [Kontext laden](#GHW-kontext-laden), nicht paraphrasiert)
- Constraints aus adr.md (aus [Kontext laden](#GHW-kontext-laden))
- [Tiefe je Regel](#GHW-regel-tiefe) (vom User bestätigt, verbatim)
- [UX-Kontext](#GHW-ux-kontext) (die notierten Blöcke, verbatim – wie für die Discovery-Agents)

**Nach dem Review – Loop (max. 3 Iterationen):**

Schreibe „Review-Loop Iteration N/3" als sichtbare Überschrift vor jeden Review-Start,
damit der User den Fortschritt sehen kann.

1. Review-Agenten starten, Findings auswerten
2. CRITICAL oder HIGH vorhanden → Entwurf überarbeiten, weiter mit nächster Iteration
3. MEDIUM vorhanden:
   - **Formal behebbar** (z.B. falsche Sortierung, fehlender Whitespace-Test, falscher Tag):
     selbst beheben, Review wiederholen
   - **Business-Entscheidung erforderlich** (die Korrektur hätte Business-Impact – d.h. eine
     falsche Annahme würde ungewolltes Verhalten im Produkt erzeugen, z.B. eine implizite
     Validierungsregel die bestimmt was erlaubt oder verboten ist, oder Zustandsübergangs-
     semantik): User fragen, warten
   - **Nicht lösbar**: in `docs/open-questions.md` dokumentieren (Format dort) mit Kontext [US-ID],
     Problem, warum nicht gelöst, konkretes Action Item
4. LOW → Formulierungskorrekturen selbst beheben; inhaltliche LOW-Findings in der
   Freigabe-Nachricht an den User notieren
5. Keine CRITICAL/HIGH mehr → weiter mit [Feature-File-Freigabe](#GHW-feature-file-freigabe)

**ABBRUCHBEDINGUNG:** Nach Iteration 3 noch CRITICAL/HIGH vorhanden →
Findings + Kontext dem User präsentieren, fragen wie weiter.

---

<a id="GHW-feature-file-freigabe"></a>
## Feature-File schreiben & Freigabe

**Feature-File schreiben:**
Pfad: `features/<entity-plural-english>.feature`
Konvention: englischer Plural des Domain-Entitätsnamens aus docs/reference/glossary.md
(z.B. `features/ingredients.feature` für Zutat, `features/recipes.feature` für Rezept).
Wenn eine US mehrere Entitäten betrifft, benenne die Datei nach der primären Entität
(der, die in der US-Überschrift dominant ist); falls unklar: User fragen.
Eine Feature-Datei gehört genau einer Story (`@US-NNN` auf Feature-Ebene). Ist der Name schon von
der Datei einer **anderen** Story belegt, bekommt die neue Datei die Story-ID angehängt:
`features/<entity-plural-english>-us-nnn.feature` (z.B. `features/recipes-us-614.feature`).
Vollständig ersetzen nur eine Datei, die **dieselbe** Story trägt; sonst neu anlegen.

**Stufen eintragen:** Im Header `# @stufen: <PHASE>[, <PHASE>]` – die Stufen der Story, deren
Akzeptanzkriterien jetzt vollständig spezifiziert sind; eine nur teilweise spezifizierte Stufe
bleibt draußen, damit sie als „ohne Workshop" wieder vorgelegt wird. Format und Wirkung:
[Datei-Direktiven](references/scenario-clustering.md#CLU-datei-direktiven).

**Verhalten im Kopf prüfen:** Jede Aussage des Kopfs über Verhalten, die kein Szenario trägt, wird
ein Szenario – auch wenn sie nicht E2E testbar scheint; die Testebene entscheidet die Umsetzung.
Im Kopf bleibt nur bewusst Offenes, mit `→ keine (unbestimmt erlaubt)`, und was aus einem
Szenario folgt. Regel: [Kopf-Regeln ohne Szenario](references/scenario-clustering.md#CLU-kopf-regeln).

**Entscheidungen dokumentieren:**
Wurden im Workshop explizite Entscheidungen getroffen (z.B. Fehlermeldungstext,
Grenzfall-Verhalten), die noch nicht in adr.md stehen?
Falls ja: Einträge in `docs/history/adr.md` ergänzen.

**Freigabe vom User einholen:**
Präsentiere:
1. Zusammenfassung: Anzahl Szenarien je Tag-Kategorie, was ist neu vs. vorher?
2. Vollständiger Inhalt der Feature-Datei
3. Verbleibende MEDIUM/LOW-Findings (falls vorhanden) mit kurzem Kontext

Frage: „Bitte prüfe die Szenarien. Gibt es Anpassungsbedarf, bevor wir mit
implementing-scenario starten?"

Warte auf explizite Freigabe. Bei Anpassungsbedarf: überarbeiten und erneut vorlegen.

Falls User-Feedback ein Szenario fordert, das einer Regel in adr.md oder dem docs/reference/glossary.md
widerspricht: Konflikt explizit benennen, Regel zitieren, fragen ob das Szenario angepasst
oder die Regel aktualisiert werden soll. Business-Logic-Entscheidungen gehören dem User
(AGENTS.md-Regel: Business-Impact → nachfragen).

---

<a id="GHW-szenario-clustering"></a>
## Szenario-Clustering

Erst möglich, wenn die Szenarien vollständig und freigegeben sind ([Feature-File-Freigabe](#GHW-feature-file-freigabe)).

Die freigegebenen Szenarien in Implementierungs-Läufe gruppieren – ein Lauf bündelt die
Szenarien, die zusammen umgesetzt werden. Folge dem [Algorithmus](references/scenario-clustering.md#CLU-algorithmus) in
`references/scenario-clustering.md` und schreibe für jedes Szenario den dort beschriebenen
[Lauf-Kommentar-Tag](references/scenario-clustering.md#CLU-output) in die Feature-Datei.

Dem User das Ergebnis kurz vorlegen (Anzahl Läufe, grobe Gruppierung) und freigeben lassen.
Kommt später doch ein Szenario hinzu, diesen Schritt für die betroffenen Läufe erneut anwenden.

---

<a id="GHW-nach-dem-workshop"></a>
## Nach dem Workshop

Das Feature-File ist implementierungsbereit und in Läufe gruppiert (`# @run-N`).
Nächster Schritt: `implementing-scenario` in Lauf-Reihenfolge – beginne mit `# @run-1`.
