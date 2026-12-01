# Konzept: Neuordnung des Kaizen-Systems – offener Rest

**Status:** Restkonzept der Neuordnung. Die entschiedenen Regeln stehen an ihrem festen Ort: Schnitt, Reichweite, Zähleinheit, Ursache, Reaktion auf einen Defekt,
Wahl der Maßnahme und Andon in `process.md`; der Retro-Ablauf samt Messung der Einstufung im Skill
`kaizen` (Rubrik unter `.claude/skills/kaizen/references/einstufung_rubrik.md`); das Erfassen im
Skill `closing-session`. Hier steht nur, was für die übrigen Überführungsstufen noch offen ist.
Die Datei wird gelöscht, wenn alle Stufen erledigt sind.

---

<a id="KKZ-ausloeser"></a>
## Auslöser der Retro (Richtung entschieden, Form offen)

Entschieden: Ein Grundtakt, den Defekte beschleunigen (Vorbild: Fehlerbudget aus SRE, geprüft:
SRE-Workbook *Error Budget Policy*). Umwege zählen nicht mehr mit.

Varianten in der Diskussion:
- **Heutiges Jenga, nur Defekte:** Abzüge sammeln sich bis zur Retro an; −5 je Session ergibt eine
  Obergrenze.
- **Gleitendes Fenster mit konstantem Abzug:** Defekte fallen nach N Einheiten aus der Rechnung
  (misst die aktuelle Rate, wie das SRE-Budget über ein gleitendes Zeitfenster), der konstante
  Abzug je Einheit sorgt dafür, dass überhaupt eine Retro stattfindet.
- **Zählung (vom User bevorzugt):** Retro nach einer festen Anzahl Defekt-LL; begrenzt zugleich die
  Menge, die eine Retro auswerten muss. Braucht zusätzlich eine Obergrenze nach Arbeitseinheiten,
  sonst findet bei seltenen Defekten nie eine Retro statt.
Stand: **Zählung mit Obergrenze** – Retro nach N Defekt-LL **oder** spätestens nach M
Arbeitseinheiten. Ohne Obergrenze fände bei seltenen Defekten – also gerade wenn es gut läuft – nie
ein Check statt.

**Vorläufige Werte, beim Erreichen zu prüfen:** N = 15 Defekt-LL, M = 15 Sessions.
- N: Die zwölf Archiv-Perioden S064–S148 hatten im Mittel knapp 18 LL (geprüft: Zählung je
  Archivdatei); im Pilot waren 10 von 12 LL Defekte. Abgeleitet (eine Stichprobe von 12, nicht
  gemessen): rund 15 Defekte je bisheriger Periode – der Takt bliebe ungefähr wie heute. Ein erster
  Ansatz mit N = 10 hatte den Defekt-Anteil nicht eingerechnet und war für Muster zu klein (User).
- **Quer-Blick-Fenster größer als N:** N bestimmt nur, wie viel **neu** hinzukommt; der Quer-Blick
  sieht auch vorige Datenbasen (Fenster: Skill `kaizen`, Vorbereitung).
- M: heutige Obergrenze 20 Sessions, typische Perioden 4–12 Sessions.

**Datenbasis einer Retro:** von jetzt rückwärts, bis die Regel ausgelöst hätte.

**Einheit für die Obergrenze.** Sie misst kein Fehlerpotential (eingetretene Defekte zählt N,
unentdeckte findet auch der Check nicht), sondern die **Arbeitsmenge**, die einen Check lohnend
macht: neue Belege für die Wirksamkeit der Maßnahmen, Veränderung am Prozess-Code, neue Erfahrung
des Users. Kriterien:

| Kriterium | Warum |
|---|---|
| Zweckbezug | wächst mit dem, was den Check lohnend macht |
| mechanisch erhebbar | ohne Schätzung |
| unabhängig von der Zerlegung | ob Arbeit in einer oder drei Sessions oder Läufen geschieht, darf die Zahl nicht ändern – daran scheitern Session und Lauf (Läufe und Sessions sind unterschiedlich groß; S153 hatte sechs Läufe, geprüft: Git-Log) |
| rückwirkend berechenbar | fürs Nachspielen |
| grob genügt | nur eine Obergrenze |
| vorhersehbar für den User | er soll abschätzen können, wann die nächste Retro kommt |

Kandidaten: geänderte Zeilen (Git, ohne generierte Dateien; erfasst keine Recherche), Tool-Aufrufe
oder Tokens aus den Session-Logs (erfasst Recherche; ob die Logs weit genug zurückreichen, ist
ungeprüft), Kalenderzeit mit Aktivität (wie SRE), Session als Vergleichsbasis.

**Vorgehen (entschieden):** Kandidaten auf der Historie nebeneinander nachspielen. Nur wenn Zeilen
oder Tool-Aufrufe deutlich anders verlaufen als Sessions, lohnt die komplexere Einheit; sonst
gleicht sich die Größenstreuung über viele Einheiten aus. N und M ebenfalls aus der Historie.
Bisherige Retro-Perioden hatten 11–23 LL (geprüft: Archiv S064–S148), davon künftig nur der
Defekt-Anteil.

<a id="KKZ-ueberfuehrung"></a>
## Überführung in den Dauerbetrieb (Fahrplan)

Offene Stufen, in der Reihenfolge ihrer Abhängigkeiten:

| Stufe | Was | Grundlage |
|---|---|---|
| Auslöser | N, M und Einheit auf der Historie nachspielen, Entscheidung des Users ([Auslöser](#KKZ-ausloeser)) | offene Punkte |
| Code | `lessons.py` mit den neuen Feldern (`Behandelt:` statt `Regel:`; Art, Stufe, `seit`, Gefunden durch, Ursache), Impact-Tag beim LL ersatzlos streichen (im Übergang konstant `MITTEL`, trägt nichts); Parser in `jenga_score` und `retro_report`, neuer Auslöser statt Jenga-Score; danach den Abschnitt „Übergang" in `process.md`, die Übergangsform im LL-Header und in `closing-session` entfernen | Regeln, Skills und Auslöser festgelegt |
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
- Nachspielen der Auslöser-Varianten auf der Historie; Wahl der Einheit.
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
