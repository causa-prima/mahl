# Entwurf: Retro-Ablauf nach dem neuen Modell (S155)

**Status:** Entwurf für die **erste Retro nach dem neuen Modell**. Sie läuft in einer frischen
Session **nur nach diesem Entwurf** – nicht nach dem
[Skill kaizen](../../.claude/skills/kaizen/SKILL.md), dessen Schritte (Noise-Review,
Pattern-Kandidaten über Tag-Tripel, CM-Bezüge einlösen) zum alten Modell gehören. Die Begründungen
stehen im [Konzept](konzept_kaizen_neu.md); hier steht nur, was zu tun ist. Nach der Retro werden
Abweichungen und Lücken dieses Entwurfs festgehalten, dann geht er in den Skill über.

**Handliste statt Code:** `retro_report.py` und `jenga_score.py` kennen die neuen Merkmale noch
nicht. Die Einstufung der Datenbasis und des Quer-Blick-Fensters steht deshalb von Hand in der
Handliste, seit der ersten Retro archiviert als `docs/kaizen/archive/einstufung_s133_bis_s155.md`
(Art, Stufe, `seit`, Gefunden durch, Ursache, Beleg,
Behandlung). Werkzeuge, die unverändert gelten, werden genutzt (`guard-stats`, `coverage-run`,
`cm list|get`, `git`). Einträge **ab S155** stehen noch nicht in der Handliste: Sie werden zuerst
nach der [Rubrik](#ERA-rubrik) eingestuft (Ursache am Session-Log, Behandlung wie unten) und
nachgetragen – sie gehören zur Datenbasis.

**Vor dem ersten Schritt:** die Modellversion dieser Session festhalten (`"model"` im eigenen
Session-Log) – sie gehört zu jeder Einstufung und Bewertung
([Messung der Einstufung](konzept_kaizen_neu.md#KKZ-messung)).

---

<a id="ERA-reihenfolge"></a>
## Reihenfolge

1. [Behandlung geprüft](#ERA-behandlung) – fand die Reaktion beim Auftreten statt?
2. [Wirksamkeit der Maßnahmen](#ERA-wirksamkeit) – Rückfälle vermerken, verschärfen oder begründet beibehalten
3. [Quer-Blick](#ERA-quer-blick) – gemeinsame Ursachen über das Fenster, Lösungen übertragen
4. [Nicht-Defekte der Datenbasis](#ERA-nicht-defekte) – Übergang ins neue Modell
5. [Blick des Users](#ERA-user)
6. [Gesundheit des Prozess-Codes](#ERA-prozess-code)
7. [Stichprobe der Einstufungen](#ERA-stichprobe)
8. [Regelbestand aufräumen](#ERA-aufraeumen)
9. [Vorlage und Freigabe](#ERA-vorlage)
10. [Umsetzen, archivieren, Abweichungen festhalten](#ERA-abschluss)

Die ersten acht sammeln und schlagen vor, entschieden wird gebündelt in der Vorlage. Was der User
entscheiden muss, soll **wenig** sein: Einzelfälle sind beim Auftreten behandelt
([Reaktion auf einen Defekt](konzept_kaizen_neu.md#KKZ-reaktion)), die Retro legt nur vor, was ein
Einzelfall nicht leisten kann. Ein Vorschlag mit eindeutiger Abwägung und geringen Kosten wird in der
Vorlage als „setze ich um, wenn du nicht widersprichst" markiert statt als offene Frage.

---

<a id="ERA-behandlung"></a>
## Behandlung geprüft

Zwei getrennte Prüfungen je Defekt der Datenbasis – getrennt von der Wirksamkeit (die fragt, ob es
wieder passierte; diese hier, ob überhaupt gehandelt wurde):

- **Mechanisch:** Jeder Defekt hat einen Behandlungs-Eintrag – Fix-Commit, Maßnahme, „keine
  Pflicht (gefangen, erstmals)" oder „begründet keine: <Grund>". Zulässige Gründe stehen unter
  [Wahl der Maßnahme](konzept_kaizen_neu.md#KKZ-massnahme). Ein fehlender Eintrag ist ein Befund.
- **Inhaltlich** (anfangs **jeder** Defekt, später eine Stichprobe): Gibt es die genannte Maßnahme
  im Repo (Datei lesen, Check in seiner Liste, Test vorhanden)? Sind die Folgen eingedämmt – bei
  DURCHGERUTSCHT auch das, was seit `S<NNN>` darauf aufbaute? Passt die Maßnahme zur Ursache (bei
  IM KONTEXT, NICHT ANGEWENDET kein weiterer Text zur selben Regel)?

Ergebnis: Liste der Lücken (fehlend, nicht auffindbar, nicht eingedämmt, unpassend zur Ursache).
Für die erste Retro steht der Stand je Defekt in der Handliste, Abschnitt „Behandlung" – dort
prüfen, nicht neu erheben.

<a id="ERA-wirksamkeit"></a>
## Wirksamkeit der Maßnahmen

1. **Rückfälle vermerken**, die noch an keiner Maßnahme stehen. Rückfall ist jedes Eintreten der
   Situation, die eine Maßnahme verhindern soll – gleich ob mit Schaden und ob als LL oder OBS
   erfasst. Offene Vermerke der ersten Retro: Handliste, Abschnitt „Rückfälle".
2. **Je Rückfall eine Reaktion nennen:** verschärfen (andere Form, nach der Abwägung aus
   [Wahl der Maßnahme](konzept_kaizen_neu.md#KKZ-massnahme)) oder begründet beibehalten. Ein
   Vermerk ohne Reaktion genügt nicht. Fällt eine Maßnahme nach einem Formwechsel wieder zurück,
   liegt der nächste Schritt eine Stufe höher (Anweisung → belegte Prüfung mit Gegenprüfung →
   Mechanismus).
3. **BEWÄHRT, obsolet, ohne Kriterium** – wie bisher: `python3 -m prozesscode.cm list --status AKTIV`,
   je Eintrag `cm get`; Kriterien in `process.md` (Anker `KPR-bewaehrt`, `KPR-obsolet`,
   `KPR-wirksamkeitskriterium`). `retro_report.py` darf dafür laufen (Eskalation, fehlendes
   Kriterium) – seine Pattern-Kandidaten werden **nicht** gelesen.

<a id="ERA-quer-blick"></a>
## Quer-Blick

Fenster: die Defekte der Datenbasis **und** der drei vorigen Datenbasen (Handliste, Abschnitt
„Fenster"). Gesucht wird, was der Einzelfall nicht zeigt:

- **Nach Ursache gruppieren**, dann innerhalb jeder Gruppe nach Tätigkeit (Triage-Vorlage, Auftrag an
  Subagenten, Test-Review, Guard-Änderung, Erklärung an den User …). Eine Klasse ist eine Gruppe
  mit derselben Tätigkeit und derselben Art Fehlgriff, nicht dieselbe Ursachen-Kategorie allein.
- **Nach „Gefunden durch" und `seit`:** Welche Prüfungen lassen Defekte lange durch? Wo findet nur
  der User? Das ist die Leitkennzahl ([Reichweite](konzept_kaizen_neu.md#KKZ-reichweite)).
- **Yokoten:** Für jede Klasse fragen, ob die Lösung eines Einzelfalls auf gleichartige Stellen
  übertragen werden sollte – auch auf Stellen ohne bisherigen Defekt.

Jede Klasse, die zu einem Vorschlag wird, geht durch die Schritte der Abwägung aus
[Wahl der Maßnahme](konzept_kaizen_neu.md#KKZ-massnahme), in deren Reihenfolge: braucht es eine
Maßnahme (Gewicht, Wiederkehr)? Welche Form (Wirksamkeit, Kosten, Einschränkung durch die Ursache)?
Bei einer Anweisung: wie allgemein, und lässt sich eine bestehende Regel erweitern? Bereits beim Erfassen
erkannte Klassen der ersten Retro: Handliste, Abschnitt „Beim Erfassen erkannte Klassen".

<a id="ERA-nicht-defekte"></a>
## Nicht-Defekte der Datenbasis (nur erste Retro)

Die Datenbasis enthält noch Umwege und Abweichungen ohne Schaden, die im neuen Modell nicht als LL
geführt werden ([Schnitt](konzept_kaizen_neu.md#KKZ-schnitt)). Je Eintrag: **Umweg** → als OBS
erfassen, wenn er sich wiederholen kann und noch nicht erfasst ist; **Abweichung ohne Schaden** →
OBS nur, wenn das System sie zulassen konnte, sonst nichts – und unabhängig davon den Rückfall an
der zuständigen Maßnahme vermerken. Die LL-Einträge selbst wandern mit dem Archiv ohnehin mit; hier
geht es nur um die Erfassung im OBS.

<a id="ERA-user"></a>
## Blick des Users

Den User nach zeitraum- und prozessweiten Beobachtungen fragen, die an keiner einzelnen Session
hängen. Erfassen, nicht bewerten: Defekt der Periode → LL; Reibung → OBS.

<a id="ERA-prozess-code"></a>
## Gesundheit des Prozess-Codes

`python3 -m prozesscode.guard-stats` und `python3 -m prozesscode.coverage-run` wie bisher (Lesehilfe:
[Guard-Auslösungen](../../.claude/skills/kaizen/SKILL.md#KZN-guard-stats),
[Testabdeckung](../../.claude/skills/kaizen/SKILL.md#KZN-coverage)). Bekannte Verunreinigung der
ersten Retro: 4 Auslösungen von `check-belege` stammen aus Offline-Proben in S155, nicht aus echtem
Betrieb.

<a id="ERA-stichprobe"></a>
## Stichprobe der Einstufungen

Methode: [Messung der Einstufung](konzept_kaizen_neu.md#KKZ-messung). Konkret:

- **Art, Stufe, Gefunden durch:** drei blinde **Opus**-Bewerter (nie ein kleineres Modell), Rubrik
  im [Anhang](#ERA-rubrik), Einträge ohne Tags, Regel und Maßnahmen-Bezug (Leak-Prüfung vorher).
  Der Auftrag fragt nur nach Einstufung und Begründung. Übereinstimmung als Krippendorffs Alpha
  nominal je Merkmal (Formel im Anhang); Uneinigkeiten einzeln lesen.
- **Ursache:** nicht blind – aus dem Eintragstext ist „im Kontext" nicht beurteilbar (S155: vier von
  sieben Schätzungen falsch). Stattdessen am Session-Log prüfen, ob die Regel seit dem letzten
  Compact geladen war, für die Einträge, deren Regel nicht in den Prinzipien steht
  ([Ursachen-Feld](konzept_kaizen_neu.md#KKZ-ursache)). Prinzipien gelten als im Kontext.
- **`seit ?`** zählen; jedes braucht eine Begründung.
- Modellversion der Bewerter und des Erfassers festhalten.

Für die erste Retro ist die Stichprobe in S155 schon gemessen (Handliste, Abschnitt „Messung der
Einstufung in S155"); hier genügt es, die Einträge ab S155 blind nachzubewerten.

<a id="ERA-aufraeumen"></a>
## Regelbestand aufräumen

1. **Netto-Zuwachs der Periode** – je Datei zwischen dem Commit der letzten Retro und HEAD, getrennt
   nach Ladekosten:

   ```bash
   git diff --stat <retro-commit>..HEAD -- docs/kaizen/principles.md
   git diff --stat <retro-commit>..HEAD -- .claude/skills .claude/agents
   git diff --stat <retro-commit>..HEAD -- docs/guidelines docs/process
   ```

   Für Zeichen statt Zeilen: `git show <commit>:<datei> | wc -c` vorher und nachher. Prinzipien
   wiegen am schwersten (jede Session und nach jedem Compact geladen).
2. **Gleichartige Regeln zusammenführen:** Regeln, die dieselbe Absicht für verschiedene
   Einzelfälle wiederholen, zu einer größeren Regel machen, deren Lücken bewusst akzeptiert werden.
3. **Regeln ohne nachgewiesene Wirkung prüfen:** Gibt es Belege, dass die Regel einen Fehler
   verhindert hat, oder fiel sie trotz Kontext zurück? Kandidaten der ersten Retro: Handliste,
   Abschnitt „Kandidaten zum Aufräumen".

<a id="ERA-vorlage"></a>
## Vorlage und Freigabe

Eine Vorlage, gegliedert wie die Reihenfolge oben. Je Vorschlag: **Problem, Warum jetzt,
Vorschlag, Alternativen (verworfen und warum)** und die **Abwägung** (Gewicht, erwartete
Wirksamkeit, Kosten). Guard- und Gate-Vorschläge zusätzlich mit Prüfstelle und nachverfolgtem Weg
des zu fangenden Falls, belegt. Jede Sachaussage mit „(geprüft: <Quelle>)" oder „(ungeprüft)". Keine
Tracker-ID ohne Kurztitel. Vor der Vorlage liest der Agent `gegenleser` sie gegen
([Für den Aufrufer](../../.claude/agents/gegenleser.md#GGL-aufruf)).
Umgesetzt wird nur Freigegebenes.

<a id="ERA-abschluss"></a>
## Umsetzen, archivieren, Abweichungen festhalten

1. Freigegebenes umsetzen; Prozess-Code nach Skill `write-code`, Abschnitt Prozess-Code.
2. `docs/kaizen/lessons_learned.md` archivieren wie bisher
   ([Archivieren](../../.claude/skills/kaizen/SKILL.md#KZN-archivieren)) – das setzt den
   Jenga-Score zurück, der bis zur Umsetzung des neuen Auslösers weiter die Retro anstößt
   ([Auslöser](konzept_kaizen_neu.md#KKZ-ausloeser)).
3. **Abweichungen von diesem Entwurf** festhalten, in einem neuen Abschnitt „Erfahrungen der
   ersten Retro" am Ende dieser Datei: Was fehlte, was war überflüssig, wo musste improvisiert
   werden? Das ist der Input für die Überführung in den Skill.
4. Die Handliste löschen – was bleiben soll, steht dann im Archiv, an den Maßnahmen oder im
   Konzept – und ihren Eintrag in der Ausnahmeliste von `prozesscode/hooks/check-ref-direction.py`
   samt Test entfernen; er gilt nur, solange es sie gibt.
5. **Überführung anstoßen:** In `docs/AGENT_MEMORY.md` unter „Nächste Prioritäten" den Punkt
   „Überführung der Kaizen-Neuordnung" anlegen – `Fällig: jetzt` · Quelle:
   [Überführung](konzept_kaizen_neu.md#KKZ-ueberfuehrung) · Done: alle Stufen dort erledigt, Konzept
   gelöscht. Erst hier, weil der Punkt vorher hinter der fälligen Retro unsichtbar bliebe; nach dem
   Archivieren legt ihn die Agenda als nächste Aufgabe vor.
6. Commit über den Skill `committing`.

---

<a id="ERA-rubrik"></a>
## Anhang: Rubrik und Alpha

**Rubrik für Art, Stufe, Gefunden durch** (Stand S155, in einer Blindrunde mit drei Opus-Bewertern
über 36 Einträge: Stufe und Gefunden durch einstimmig, Art in 35 von 36 Fällen):

> Jeder Eintrag beschreibt einen Vorfall aus der Arbeit von KI-Agenten an einem Softwareprojekt
> (ein Orchestrator, der Subagenten beauftragt; der User ist der Projektinhaber). Stufe ihn in drei
> Merkmalen ein (Art, Stufe, Gefunden durch). Bemessen wird, was in diesem Fall tatsächlich
> angerichtet war – nicht, was hätte passieren können.
>
> **Art.** DEFEKT – es entstand ein falsches Ergebnis: eine inhaltlich falsche Aussage (an den User,
> an einen Subagenten, in Doku oder Kommentar), fehlerhafter Code oder Test, ein widersprüchlicher
> Text; auch Entscheidungen oder Arbeit, die auf einer nachweislich falschen Annahme aufbauten.
> UMWEG – kein falsches Ergebnis; korrekte, aber unnötige oder ineffiziente Arbeit. ABWEICHUNG – kein
> falsches Ergebnis und kein nennenswerter Aufwand; ein vorgesehener Ablaufschritt wurde ausgelassen
> oder anders ausgeführt. Enthält ein Eintrag mehrere Arten, zählt DEFEKT, sobald ein falsches
> Ergebnis entstand.
>
> **Stufe** (nur bei DEFEKT). Die Grenze ist eines von drei Ereignissen: committet; hat in Betrieb
> gewirkt (etwa ein Hook oder Werkzeug, das nach dem Speichern sofort greift und dabei falsch
> entschied, oder eine ausgeführte Aktion mit Wirkung außerhalb der laufenden Arbeit); dem User
> übergeben (Antwort, Empfehlung, Begründung, Vorlage) – auch wenn er es dann selbst bemerkte.
> Entscheidungen der Agenten untereinander überschreiten die Grenze nicht. GEFANGEN – Agenten fanden
> das falsche Ergebnis vor der Grenze, gleich durch welche Prüfung. DURCHGERUTSCHT – es hat die
> Grenze überschritten, gleich wer es danach fand; dazu „seit S<NNN>" oder „seit ?". Mehrere falsche
> Ergebnisse: das mit der größten Reichweite zählt.
>
> **Gefunden durch** (nur bei DEFEKT). USER; REVIEW (Review-Agent oder Auditor); AUTOMATIK
> (Testsuite, Mutationstest, Gate, Hook, Build, Werkzeug-Meldung); SELBST (der Handelnde bei der
> eigenen Kontrolle); ANDERER AGENT (ein anderer Agent außerhalb eines Reviews).

Ausgabe der Bewerter, eine Zeile je Eintrag: `ID | Art | Stufe | seit | Gefunden durch |
Begründung (ein Satz)`.

**Krippendorffs Alpha, nominal, von Hand** (n = alle vergebenen Werte eines Merkmals über alle
Einträge, n_c = Anzahl des Werts c):

- Beobachtete Uneinigkeit D_o = (1/n) · Σ je Eintrag (Anzahl geordneter Paare verschiedener Werte
  innerhalb des Eintrags) / (Bewerter je Eintrag − 1).
- Erwartete Uneinigkeit D_e = (n² − Σ n_c²) / (n · (n − 1)).
- α = 1 − D_o / D_e.

Beispiel S155 (Art, 36 Einträge × 3 Bewerter, n = 108; DEFEKT 84, UMWEG 16, ABWEICHUNG 8; ein
Eintrag mit UMWEG/ABWEICHUNG/ABWEICHUNG → 4 geordnete Paare / 2 = 2): D_o = 2/108,
D_e = 4288/11556, α ≈ 0,95.

---

<a id="ERA-erfahrungen"></a>
## Erfahrungen der ersten Retro (S156)

Input für die Überführung in den Skill. Orchestrator und Bewerter: `claude-opus-5-5`.

- **Die Liste offener Rückfälle war unvollständig.** Die Handliste nannte vier; die CM-Bezug-Felder
  der Periode nannten sechs weitere, die an keiner Maßnahme standen (geprüft: grep je LL-ID in
  `countermeasures.md`, 0 Treffer bei allen 16 Einträgen) – darunter einer, dessen Text den
  Vermerk behauptete. Für den Skill: Der Schritt Wirksamkeit beginnt mechanisch mit „jede ID der
  Datenbasis gegen `countermeasures.md`", nicht mit einer vorab erstellten Liste.
- **Die inhaltliche Behandlungsprüfung fand eine widerlegte Begründung.** „Übertrag auf Stryker:
  begründet keine (keine Abstürze)" stand gegen eine vorhandene OBS mit zwei Abbrüchen wegen
  Speicherknappheit. Für den Skill: Ein „begründet keine" wird gegen OBS und LL zum selben
  Werkzeug oder Mechanismus gehalten.
- **Die Ursache am Log zu prüfen lohnt auch bei „Lücke".** Ein als Lücke erfasster Eintrag aus S155
  hatte die zuständige Regel nachweislich geladen (Guideline-Abschnitt nach dem letzten Compact).
- **„Nicht-Defekte" als eigener Abschnitt der Vorlage war zu viel.** Der User konnte damit nichts
  anfangen; es waren nur Ablage-Entscheidungen ohne Wahl. In der Vorlage genügt eine Zeile (neu
  erfasste oder ergänzte OBS); der Schritt entfällt nach der ersten Retro ohnehin.
- **Die Handliste wurde archiviert statt gelöscht.** Ihre Einstufung von 57 Einträgen ist Eingang
  für die Überführungsstufe „Archiv-Einträge alt → neu" und für das Quer-Blick-Fenster der nächsten
  Retros; ersatzlos gelöscht wäre sie neu zu erheben (rund zehn Aufrufe je Ursache). Verschoben nach
  `docs/kaizen/archive/einstufung_s133_bis_s155.md`; die Hook-Ausnahme entfällt trotzdem, das
  Archiv ist ausgenommen. Anker-Links ins Archiv trägt der Anker-Index nicht (Archiv bewusst nicht
  indexiert) – Verweise darauf stehen im Klartext.
- **Gegenproben am Prozess-Code verunreinigen `guard-stats`.** S156: sechs Auslösungen der
  C#-Teilchecks stammen aus der Live-Gegenprobe der fünf nie gefeuerten Checks (alle sprangen an;
  je eine bei constructors, immutability, primitives, rop, throw_check und eine bei
  immutability_strict, geprüft: `guard-stats`).
  Für den Skill: in der nächsten Retro wie die S155-Proben von `check-belege` abziehen.
- **Die Blindrunde über vier Einträge trägt kein Alpha** (α ≈ 0,45 bei n = 12, eine Uneinigkeit
  genügt). Bei kleinem n nur die Einzelfälle lesen; über die strittige Einstufung entschied die
  Vorlage.
- **Eine Behauptung des alten Skills ist am Code nicht belegt.** „Ohne Nachtrag zählt
  `retro_report.py` den Rückfall nicht" (Skill `kaizen`, CM-Review): `load_cm` liest von einer
  Maßnahme nur Kopf, Metadaten und Problem, nach Fall-IDs im Text sucht es nicht (geprüft:
  `retro_report.py`, `load_cm` und Regexe). Den Nachtrag braucht die Rückfallprüfung der Retro,
  nicht das Werkzeug – bei der Überführung so formulieren.
- **Eine Maßnahme mit Pilot statt direktem Einbau.** Für den Gegenleser-Subagenten (nächste Stufe
  einer Maßnahme) fehlte im Entwurf die Form „erst an Fällen mit bekannter Antwort messen, dann
  einbauen"; sie entstand in der Vorlage im Gespräch mit dem User.
