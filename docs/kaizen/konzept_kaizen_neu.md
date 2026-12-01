# Konzept: Neuordnung des Kaizen-Systems – offener Rest

**Status:** Restkonzept der Neuordnung. Die entschiedenen Regeln stehen an ihrem festen Ort: Schnitt, Reichweite, Zähleinheit, Ursache, Reaktion auf einen Defekt,
Wahl der Maßnahme, Andon und Retro-Auslöser in `process.md`; der Retro-Ablauf samt Messung der Einstufung im Skill
`kaizen` (Rubrik unter `.claude/skills/kaizen/references/einstufung_rubrik.md`); das Erfassen im
Skill `closing-session`. Hier steht nur, was für die übrigen Überführungsstufen noch offen ist.
Die Datei wird gelöscht, wenn alle Stufen erledigt sind.

---

<a id="KKZ-ueberfuehrung"></a>
## Überführung in den Dauerbetrieb (Fahrplan)

Offene Stufen, in der Reihenfolge ihrer Abhängigkeiten:

| Stufe | Was | Grundlage |
|---|---|---|
| Code | `lessons.py` mit den neuen Feldern (`Behandelt:` statt `Regel:`; Art, Stufe, `seit`, Gefunden durch, Ursache), Impact-Tag beim LL ersatzlos streichen (im Übergang konstant `MITTEL`, trägt nichts); Parser in `retro_report`; danach den Abschnitt „Übergang" in `process.md`, die Übergangsform im LL-Header und in `closing-session` entfernen | Regeln und Skills festgelegt |
| Werkzeuge | früherer gleicher Fall; geladene Regelquellen (baut auf dem Verlaufsleser von `check-belege.py` auf); `seit` bestimmen | offene Punkte |
| Übergang und Altlasten | Archiv-Einträge alt → neu oder bewusster Bruch (Eingang: `docs/kaizen/archive/einstufung_s133_bis_s155.md`); jedes Vorkommen von `KRITISCH` einordnen | offene Punkte |
| Aufräumen | dieses Konzept löschen; den Test `test_konzept_und_entwurf_der_kaizen_neuordnung_bleiben_geschuetzt` in `tests/test_ref_direction.py` auf das Nötige kürzen | – |

Die zweite Retro läuft schon im festen Ablauf und prüft das Modell selbst: Sinkt der Anteil der
Defekte, die der User finden musste? Bleibt Alpha stabil? Verschieben sich Einstufungen mit einem
Modellwechsel?

<a id="KKZ-offen"></a>
## Offene Punkte

- Bestimmen von `seit S<NNN>` beim Erfassen: wie billig (Git bei Code; schwerer bei Aussagen und
  Entscheidungen), gegebenenfalls mit Werkzeug.
- OBS-Skala: In `process.md` ist sie als eigene Skala gefasst (Schaden je Vorfall); prüfen, ob
  `obs_parse`/`obs-drain` oder der OBS-Header dafür etwas ändern müssen (ungeprüft).
- Jedes Vorkommen von `KRITISCH` einzeln einordnen: meint es die alte LL-Skala (umbenennen bzw.
  entfernen) oder die OBS-Skala (bleibt)?
- Werkzeug, mit dem der Agent beim Erfassen einen möglichen früheren gleichen Fall findet.
- Werkzeug, das aus dem Session-Log (auch der Subagenten) die seit dem letzten Compact geladenen
  Regelquellen nennt – Beleg für NICHT IM KONTEXT gegenüber IM KONTEXT, NICHT ANGEWENDET. Nachträglich
  kostet die Prüfung von Hand rund zehn Aufrufe je Eintrag.
- Erweiterung der Subagenten-Rückmeldung (heute Reibungen mit `Ursache:` und `Folge:`, geprüft:
  `.claude/agents/backend-layer-implementer.md`, frontend-layer-implementer gleich), damit der
  Orchestrator Ursache, `Gefunden durch` und die Kontext-Frage beim Erfassen beantworten kann.
- Schwelle für „stabil" bei der Messung der Einstufung; `studie.py` auf die neuen Merkmale umstellen.
- Verteilung der Einstufungen über Retro-Perioden mechanisch sichtbar machen – für die Defekt-Skala
  und die OBS-Skala. Bei Impact stieg der HOCH-Anteil über rund 50 Sessions von 6 % auf 75–91 %, ohne
  dass es ein Werkzeug zeigte. Bis dahin nennt die Retro sie von Hand (Skill `kaizen`, Stichprobe).
- Für den Altbestand ist offen, ob das Feld `Quelle:` zuverlässig den Finder meint oder den Melder
  (ungeprüft) – relevant für die Leitkennzahl über alte Perioden.
