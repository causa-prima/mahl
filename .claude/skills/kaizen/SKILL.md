---
name: kaizen
description: >
  Wird ausgelöst, wenn die Session-Agenda die Retro als nächste Aufgabe nennt („Retro-Auslöser: …
  [RETRO FÄLLIG]" – nach 15 Defekten, frühestens nach 5 Sessions, oder nach 15 Sessions seit der letzten Retro) oder wenn der User "Retro", "Kaizen",
  "Rückschau" oder "Retrospektive" anfordert. Prüft, ob Defekte beim Auftreten behandelt wurden
  und ob die Maßnahmen wirken, sucht gemeinsame Ursachen über das Fenster, misst die Einstufung,
  räumt den Regelbestand auf und archiviert lessons_learned.md.
user-invocable: true
---

# Kaizen-Retro

Die Retro ist der **„Check"**: Sie leistet, was ein Einzelfall nicht leisten kann. Einzelfälle sind
beim Auftreten erledigt – eingestuft, eingedämmt, mit Maßnahme oder begründet ohne
([Reaktion auf einen Defekt](../../../docs/kaizen/process.md#KPR-reaktion)). Grundlagen:
[Schnitt](../../../docs/kaizen/process.md#KPR-schnitt),
[Reichweite](../../../docs/kaizen/process.md#KPR-reichweite),
[Ursache](../../../docs/kaizen/process.md#KPR-ursache),
[Wahl der Maßnahme](../../../docs/kaizen/process.md#KPR-massnahme),
[BEWÄHRT](../../../docs/kaizen/process.md#KPR-bewaehrt)- und
[Obsolet-Kriterien](../../../docs/kaizen/process.md#KPR-obsolet).

**Nicht Teil der Retro:** die Wiederholung eines Falls (wird beim Erfassen gezählt), das Anlegen
von Maßnahmen zu einzelnen Defekten (geschieht beim Erfassen), Grooming der OBS (macht der Drain).

<a id="KZN-vorbereitung"></a>
## Vorbereitung: Datenbasis, Fenster, Modellversion

- **Datenbasis:** die Defekte in `docs/kaizen/lessons_learned.md`. Einträge im alten Format (Tags im
  Titel) tragen Stufe, `seit`, Gefunden durch, Ursache und Behandlung im Text, Tätigkeit und
  Fehlgriff gar nicht. Was fehlt, wird zuerst eingestuft: Stufe und Gefunden durch nach der
  [Rubrik](references/einstufung_rubrik.md), Tätigkeit und Fehlgriff nach
  [Tätigkeit und Fehlgriff](../../../docs/kaizen/process.md#KPR-taetigkeit-fehlgriff), die Ursache
  am Session-Log.
- **Quer-Blick-Fenster:** die Datenbasis und die drei vorigen (die jüngsten drei Archivdateien
  `docs/kaizen/archive/session_*.md`, `FENSTER_VORPERIODEN` in `retro_report`) – damit eine Ursache,
  die je Periode nur einmal auftritt, als Gruppe sichtbar wird, und die Leitkennzahl einen Verlauf
  hat. Der Report wertet aus, was Felder trägt; Perioden vor S156 zählen nicht mit
  ([bewusster Bruch](../../../docs/kaizen/process.md#KPR-bruch-altformat)).
- **Modellversion** dieser Session festhalten (`"model"` im eigenen Session-Log); sie gehört zu jeder
  Einstufung und Bewertung, damit sich Prozess- und Modelleffekte trennen lassen.

**Ablauf** – in dieser Reihenfolge. Die Schritte bis zur Vorlage sammeln und schlagen vor, entschieden wird
gebündelt in der Vorlage. Was der User entscheiden muss, soll **wenig** sein; ein Vorschlag mit
eindeutiger Abwägung und geringen Kosten steht dort als „setze ich um, wenn du nicht widersprichst".

1. [Behandlung geprüft](#KZN-behandlung) – fand die Reaktion beim Auftreten statt?
2. [Wirksamkeit der Maßnahmen](#KZN-wirksamkeit) – Rückfälle, BEWÄHRT, obsolet
3. [Quer-Blick](#KZN-quer-blick) – gemeinsame Ursachen, Lösungen übertragen
4. [Blick des Users](#KZN-user)
5. [Gesundheit des Prozess-Codes](#KZN-guard-stats) – Guard-Auslösungen und [Testabdeckung](#KZN-coverage)
6. [Stichprobe der Einstufungen](#KZN-stichprobe)
7. [Regelbestand aufräumen](#KZN-aufraeumen)
8. [Vorlage und Freigabe](#KZN-findings-praesentieren)
9. [Umsetzen](#KZN-aenderungen-umsetzen)
10. [Archivieren](#KZN-archivieren)
11. [Session-Abschluss anbieten](#KZN-session-abschluss)

---

<a id="KZN-behandlung"></a>
## Behandlung geprüft

Getrennt von der Wirksamkeit (die fragt, ob es wieder passierte; diese hier, ob überhaupt gehandelt
wurde). Zwei Prüfungen je Defekt der Datenbasis:

- **Mechanisch:** Jeder Defekt nennt eine Behandlung – Fix-Commit, Maßnahme, Rückfall an CM-…
  oder „begründet keine: <Grund>" mit einem zulässigen Grund
  ([Ausgänge](../../../docs/kaizen/process.md#KPR-massnahme)). Fehlt sie, ist das ein Befund.
- **Inhaltlich** (anfangs jeder Defekt, später eine Stichprobe): Gibt es die genannte Maßnahme im
  Repo (Datei lesen, Check in seiner Liste, Test vorhanden)? Sind die Folgen eingedämmt – bei
  DURCHGERUTSCHT auch das, was seit `S<NNN>` darauf aufbaute? Passt die Maßnahme zur Ursache (bei
  IM KONTEXT, NICHT ANGEWENDET kein weiterer Text zur selben Regel)? Ein **„begründet keine"** wird
  gegen OBS und LL zum selben Werkzeug oder Mechanismus gehalten – S156 stand „keine Abstürze" gegen
  eine vorhandene OBS mit zwei Abbrüchen.

Ergebnis: Liste der Lücken (fehlend, nicht auffindbar, nicht eingedämmt, unpassend zur Ursache,
Begründung widerlegt).

---

<a id="KZN-wirksamkeit"></a>
## Wirksamkeit der Maßnahmen

**Rückfälle zuerst mechanisch abgleichen, nicht aus einer Liste:** Jede LL-ID der Datenbasis gegen
`countermeasures.md` suchen (`grep -c '<LL-ID>' docs/kaizen/countermeasures.md`), ebenso jede in
einem Eintrag genannte CM. Ein Rückfall, den ein Eintrag behauptet oder nahelegt, der aber an keiner
Maßnahme steht, wird jetzt vermerkt. Grund: In S156 standen zehn Rückfälle an keiner Maßnahme,
einer davon trotz behauptetem Vermerk. Den Vermerk braucht diese Prüfung – `retro_report.py` zählt
Rückfälle nicht aus dem Maßnahmentext. Rückfall ist jedes Eintreten der Situation, die eine Maßnahme
verhindern soll, gleich ob mit Schaden und ob als LL oder OBS erfasst.

**Je Rückfall eine Reaktion**, sofern beim Auftreten noch keine fiel: verschärfen oder begründet
beibehalten ([Rückfall](../../../docs/kaizen/process.md#KPR-rueckfall)). Ein Vermerk ohne Reaktion
genügt nicht.

**Bestehende Maßnahmen durchgehen:** Übersicht mit `python3 -m prozesscode.cm list` (`--status AKTIV`
filtert), jeden bewerteten Eintrag mit `python3 -m prozesscode.cm get <ID>` – die Datei ist größer
als die Read-Grenze. `python3 -m prozesscode.retro_report` liefert die **eskalierten** Maßnahmen
(nach zwei Retros noch OFFEN) und die AKTIV-Einträge **ohne Wirksamkeitskriterium**. Je
AKTIV/OFFEN-Eintrag:

- **Kriterium vorhanden?** Ohne `**Wirksamkeit prüfen:**` ist jede weitere Frage unbeantwortbar –
  nachtragen, oder BEWÄHRT bzw. OBSOLET nach
  [„Ohne Wirksamkeitskriterium kein AKTIV"](../../../docs/kaizen/process.md#KPR-wirksamkeitskriterium).
- **Ist die relevante Arbeit vorgekommen?** Die Session-Historie steht in den Commit-Nachrichten:
  `git log --format='%(trailers:key=Session-Ende,valueonly=true)%x09%s'` gibt Session und Betreff,
  `git log --format='%B' <commit>` (bei Bedarf `--stat`) die ganze Nachricht. Fehlt zu einer Session
  jeder Commit: als Fehler melden, nicht als „nicht beobachtbar" werten.
- **Harte Daten statt Selbstbericht:** Adressiert die Maßnahme ein Verhalten, das ein Agent nicht
  selbst als Problem loggt, ist „keine neuen Einträge dazu" kein Beleg – die primäre Datenquelle
  auswerten, fehlt sie, den User fragen ([BEWÄHRT](../../../docs/kaizen/process.md#KPR-bewaehrt)).
- **BEWÄHRT?** Situation nach Einführung mindestens 3× aufgetreten, kein Rückfall.
- **Regression?** Passt ein neuer Defekt inhaltlich zu einem BEWÄHRT-Eintrag → zurück auf AKTIV.
- **Obsolet?** Tool oder Prozess existiert nicht mehr, Problem strukturell unmöglich, oder einmalige
  Situation.

Kein Eintrag – CM, LL oder OBS – wird dem User nur per ID vorgelegt: Ein paar erklärende Sätze
gehören dazu ([`principles.md`, Kommunikation](../../../docs/kaizen/principles.md#KPI-kommunikation)).

---

<a id="KZN-quer-blick"></a>
## Quer-Blick

Über das ganze Fenster, gesucht wird, was der Einzelfall nicht zeigt:

- **Gruppen prüfen:** `python3 -m prozesscode.retro_report` listet im Abschnitt „Gruppen im Fenster"
  jede Gruppe ab zwei Fällen – je Tätigkeit, Fehlgriff, Zelle Tätigkeit × Fehlgriff, Ursache und
  Ursache-Anker, mit IDs. Je Gruppe die Frage: **Hätte eine einzige Maßnahme alle diese Fälle
  verhindert?** Ja → ein Vorschlag, die Fälle sind, was die Maßnahme abdecken muss. Nein → die
  Gruppe bleibt liegen; die Häufung allein ist kein Befund. Die Einträge, die der Report je Periode
  „von Hand einstufen" nennt, fehlen in den Gruppen – nach ihrer [Einstufung](#KZN-vorbereitung)
  mitprüfen.
- **Nach „Gefunden durch" und `seit`:** Welche Prüfungen lassen Defekte lange durch? Wo findet nur der
  User? Das ist die Leitkennzahl ([Reichweite](../../../docs/kaizen/process.md#KPR-reichweite)) – der
  Report nennt sie je Periode über die Einträge mit Feldern; von Hand eingestufte dazurechnen und die
  Perioden vergleichen.
- **Kennzahlen je Periode:** Der Report nennt im Abschnitt „Kennzahlen je Periode“ Defekte je
  Session mit 95-%-Intervall, je Stufe und Fundstelle, die Anteile von Tätigkeit, Fehlgriff und
  Ursache, die Latenz der durchgerutschten Defekte und den Umfang aus Git (Commits, geänderte Zeilen)
  als zweite Bezugsgröße. Dazu kommt der exakte Test der Datenbasis gegen die Perioden davor.
  `--verlauf` nimmt alle Archivperioden statt der jüngsten drei. Überlappen sich zwei Intervalle,
  ist ein Unterschied nicht belegt.
- **Yokoten:** Für jeden Vorschlag fragen, ob die Lösung auf gleichartige Stellen übertragen werden
  sollte – auch auf Stellen ohne bisherigen Defekt.

Jeder Vorschlag geht durch die
[Wahl der Maßnahme](../../../docs/kaizen/process.md#KPR-massnahme) in deren Reihenfolge: Gewicht,
Form, bei einer Anweisung Reichweite. Bei unsicherer Wirksamkeit und teurem Betrieb ist ein Pilot an
Fällen mit bekannter Antwort ein eigener Ausgang.

---

<a id="KZN-user"></a>
## Blick des Users

Den User nach zeitraum- und prozessweiten Beobachtungen fragen, die an keiner einzelnen Session
hängen:

> „Ist dir über die letzten Sessions hinweg etwas am Prozess/System aufgefallen – ein falsches
> Ergebnis, das ich nicht erfasst habe, eine wiederkehrende Reibung, ein Werkzeug-Wunsch?"

Erfassen, nicht bewerten: Defekt der Periode → LL in die **aktuelle** `lessons_learned.md`, mit
Reaktion wie beim Auftreten und mit `lessons add --session <Session, in der er entstand>` – sonst
trägt er die Nummer der Retro-Session und liegt nach dem Archivieren in der falschen Periode;
Reibung → OBS (`Status: NEU`, `Quelle: User`), entschieden im Drain.
Was während der Retro selbst schiefgeht, gehört zur laufenden Session und wird bei ihrem Abschluss
erfasst. Dieselbe Ablage gilt für alles, was die anderen Schritte zutage fördern.

---

<a id="KZN-guard-stats"></a>
## Guard-Auslösungen sichten

```bash
python3 -m prozesscode.guard-stats
```

**Warum in der Retro.** Der Ausfall eines Guards löst per Definition nichts aus – die Frage
„hat er je gefeuert?" ist der einzige Zugang dazu ([Begründung](../../../docs/guidelines/coding-guideline-python.md#CGP-guard-protokoll)).
Sie gehört hierher, weil die Retro der Ort der **Bestandssichtung** ist und der Abstand
zwischen zwei Retros genug Auslösungen sammelt.

**Wie der Befund zu lesen ist – drei Fälle, drei verschiedene Schlüsse:**

- **Nie gefeuert, aber der Report meldet dünne Datenlage** → kein Befund. Die Zahl sagt dann
  etwas über das Alter des Protokolls, nicht über den Guard.
- **Nie gefeuert bei ausreichender Datenlage** → der Guard ist *entweder* kaputt *oder*
  überflüssig, und von außen sind beide nicht zu unterscheiden. Also prüfen, nicht annehmen:
  ihn einmal absichtlich brechen und sehen, ob er anspringt (die Gegenprobe aus
  [`principles.md`](../../../docs/kaizen/principles.md#KPI-kommunikation)). Springt er an, ist
  er überflüssig geworden – das ist eine OBS, keine stille Löschung.
- **Im Protokoll, aber nicht mehr definiert** → ein umbenannter oder entfernter Guard.
  Aufräumen, damit die Zählung zuordenbar bleibt.

**Gegenproben zählen nicht als Betrieb.** Wer einen Guard absichtlich bricht, erzeugt Auslösungen;
sie werden abgezogen.

Der Bash-Hook führt sein eigenes Protokoll (`tool-usage.py`) und ist hier **nicht** enthalten.

<a id="KZN-coverage"></a>
## Testabdeckung des Prozess-Codes sichten

```bash
python3 -m prozesscode.coverage-run
```

**Metrik, kein Gate** ([Begründung](../../../docs/guidelines/coding-guideline-python.md#CGP-was-nicht-gilt)).
Gesucht wird **kein Zielwert**, sondern die Stelle, an der offensichtlich Tests fehlen.

**Beim Lesen zwei Gruppen trennen**, sonst wirkt die Zahl dramatischer als sie ist:

- **Dünne CLI-Fassade über getestetem Kern** – `obs.py`, `td.py`, `tracker.py` und die
  Wrapper-Scripts stehen bei 0 %, ihre Kernmodule (`obs_entry`, `td_entry`, `tracker_entry`)
  aber bei 86–99 %. Kein Befund.
- **Logik und Guards mit Lücken** – das ist der Befund. In S128 etwa `qa-check.py` (36 %),
  `check-anchors.py` (40 %), `check-code-quality-nonblocking.py` (32 %).

**Welche Gruppe, entscheidet die Zeile, nicht die Prozentzahl:** `python3 -m prozesscode.coverage-run
--fehlend <modul>` (etwa `retro_ausloeser`, `hooks/check-anchors`) nennt die ungedeckten Zeilen. Fehlen
nur Ausgabe und Argument-Parsing, ist es Fassade; fehlt eine Entscheidung, ist es der Befund.

Ein Guard mit Lücken gehört zusammen mit [Guard-Auslösungen](#KZN-guard-stats) gelesen: Wenig
Abdeckung *und* keine Auslösung ist ein deutlich stärkeres Signal als jedes für sich.

---

<a id="KZN-stichprobe"></a>
## Stichprobe der Einstufungen

Die Drift der alten Impact-Skala kam schleichend und war nur über die Zeit sichtbar
([Herleitung](../../../docs/kaizen/process.md#KPR-impact-warum)). Deshalb wird bei jeder Retro
nachgemessen:

- **Art, Stufe, Gefunden durch, Tätigkeit, Fehlgriff:** drei blinde **Opus**-Bewerter (nie ein
  kleineres Modell), Rubrik und Ausgabeform in
  [`references/einstufung_rubrik.md`](references/einstufung_rubrik.md). Einträge ohne Tags, ohne die
  Felder von Stufe bis Ursache, ohne Behandlung und Maßnahmen-Bezug; vorher die Leak-Prüfung (Wörter,
  die die Einstufung verraten, entfernen). Der Auftrag fragt nur nach Einstufung und Begründung, nie
  nach Unklarheiten.
- **Tätigkeit und Fehlgriff:** gemessen an Defekten außerhalb der Erprobung der Rubrik (S133–S156).
  Ein Wert, der in der Menge nicht vorkommt, ist nicht gemessen – solange ANDERE GRÖSSE ungemessen
  ist ([Verlässlichkeit](../../../docs/kaizen/process.md#KPR-taetigkeit-fehlgriff)), fehlende Fälle
  aus dem Archiv vor S133 dazunehmen.
- **Übereinstimmung** als Krippendorffs Alpha, nominal je Merkmal (Formel in der Rubrik-Datei). Bei
  kleinem n trägt Alpha nichts (S156: vier Einträge, α ≈ 0,45 aus einer einzigen Uneinigkeit) –
  dann nur die Einzelfälle lesen. Uneinigkeiten werden einzeln gelesen; eine neue Regel braucht
  mehrere echt uneinige Einträge, ein Einzelfall bleibt Einzelfall. Wird die Rubrik geschärft, dann
  an einer Entwicklungsmenge und gemessen an einer getrennten Testmenge.
- **Erfasser gegen Bewerter:** je Merkmal die Einstufung beim Erfassen gegen die einstimmigen
  Bewerter halten. Alpha misst nur die Bewerter untereinander; ob die Erfassung beim Auftreten der
  Rubrik folgt, zeigt erst dieser Vergleich (Retro S160: elf Abweichungen, darunter dreimal die
  Ursache WERKZEUG für einen Fehler im eigenen Prozess-Code). Die Bewerter sehen die Ursache nicht –
  ein Fehlgriff, den sie setzen, wo der Erfasser WERKZEUG hat, ist darum erst am Text zu prüfen.
- **Ursache:** nicht blind – aus dem Eintragstext ist „im Kontext" nicht beurteilbar. Für eine
  Stichprobe am Session-Log prüfen, ob die Regel seit dem letzten Compact geladen war
  ([Ursache](../../../docs/kaizen/process.md#KPR-ursache)), auch bei LÜCKE. Prinzipien gelten als im
  Kontext.
- **`seit ?`** zählen; jedes braucht eine Begründung.
- **Modellversion** der Bewerter und des Erfassers festhalten.
- **Verteilung** der Stufen und der Leitkennzahl über die Perioden des Fensters nennen – die
  Nachbewertung misst Übereinstimmung zu einem Zeitpunkt, nicht die Verschiebung über die Zeit.

**Wann es seltener wird:** Bleibt das Alpha über mehrere Retros stabil, genügt eine kleine
Stichprobe; nach einem Modellwechsel wird wieder voll gemessen. Die Schwelle für „stabil" ist noch
offen (in der Literatur gilt für Alpha 0,8 als belastbar, 0,667 als vorläufig – ungeprüft).

---

<a id="KZN-aufraeumen"></a>
## Regelbestand aufräumen

Gegengewicht zur Maßnahmen-Pflicht: Ohne Aufräumen wächst der Regelbestand mit jedem Defekt.

1. **Netto-Zuwachs der Periode** – je Bereich zwischen dem Commit der letzten Retro
   (`git log --oneline --grep='^Retro S[0-9]'`) und HEAD, getrennt nach Ladekosten:

   ```bash
   git diff --stat <retro-commit>..HEAD -- docs/kaizen/principles.md
   git diff --stat <retro-commit>..HEAD -- .claude/skills .claude/agents
   git diff --stat <retro-commit>..HEAD -- docs/guidelines docs/process
   ```

   Für Zeichen statt Zeilen: `git show <commit>:<datei> | wc -c` vorher und nachher. Prinzipien
   wiegen am schwersten (jede Session und nach jedem Compact geladen).
2. **Gleichartige Regeln zusammenführen:** Regeln, die dieselbe Absicht für verschiedene Einzelfälle
   wiederholen, zu einer größeren Regel machen, deren Lücken bewusst akzeptiert werden.
3. <a id="KZN-inventur"></a>**Inventur einer Scheibe des Bestands:** Punkt 1 sieht nur den Zuwachs; hier wird reihum
   der ganze Bestand auf Kosten und Nutzen geprüft, je Retro eine Scheibe (ein Umlauf rund 40
   Sessions). `python3 -m prozesscode.regel-inventur` nennt die fällige Scheibe mit Rohdaten
   (Zeichen, geladen in x von y Logs, CM-Bezüge, Verweise, LL-IDs, Änderungsgeschichte je
   Abschnitt mit Modell; im Kopf das heutige Modell seit Commit und Session; Grenzen: `--help`). Je Regel
   oder Regelsatz die Prüfkarte – Urteil, keine Messung:
   - **Kosten:** Ladekosten (Zeichen × Ladehäufigkeit) und Aufwand jeder Anwendung.
   - **Relevanz:** Wie oft tritt die Lage ein, für die sie gilt?
   - **Schaden ohne sie:** Wie groß, und fängt ihn ohnehin ein späteres Gate oder Review?
   - **Andere Durchsetzung:** periodisch im Review prüfen und beheben statt bei jeder Anwendung,
     oder Hook/Gate – lohnt bei seltener Lage, umkehrbarem Schaden und teurer Dauerlast.
   - **Art:** Kompensation eines Modellverhaltens („der Agent tut sonst X") oder
     Projektfestlegung (Konvention, Architektur, Vorliebe des Users). Nur Kompensationen veralten
     mit dem Modell; eine Regel kann beides enthalten – dann je Teil.
   - **Herkunft:** Unter welchem Modell entstand der Kompensationsteil, unter welchem wurde er
     zuletzt inhaltlich geändert (Änderungsgeschichte; +1 aus 26e2429 ist nur der Anker; ein
     Einstieg kann ein Umzug sein – weiter mit `git log -S '<kennzeichnender Satz>'`)? Inhaltlich
     neu gefasst unter dem heutigen Modell zählt nur, wenn der Anlass ein Fehler unter diesem
     Modell war, nicht bloßes Umformulieren.
   - **Beweislastumkehr für alte Kompensationen:** Stammt die inhaltliche Fassung eines
     Kompensationsteils aus einem älteren Modell, bleibt er nur mit einem Beleg unter dem heutigen
     Modell, dass das kompensierte Verhalten noch auftritt: ein Rückfall seit dem Modellwechsel (LL
     oder OBS – Session in der ID gegen die Session im Kopf – oder ein Eintrag im Feld Rückfälle
     einer Maßnahme, auch selbst gefangen), eine Primärquelle (Guard-Protokoll, Session-Logs) oder
     ein Experiment. Ein Rückfall belegt nur, dass das Problem besteht; ob die Regel in ihrer Form
     wirkt, entscheidet [Rückfall](../../../docs/kaizen/process.md#KPR-rueckfall). Ohne Beleg:
     kürzen oder streichen (Ausgänge unten). Für Projektfestlegungen gilt weiter: Ein fehlender
     LL-Bezug belegt keine Wirkungslosigkeit – LL erfassen nur Fehlschläge.
   - **Vorbildwirkung:** Agenten kopieren den Bestand. Nach dem Streichen trägt er das Muster
     weiter, Fehler zeigen sich spät; eine erste Abweichung dagegen wird kopiert und breitet sich aus.
   - **Experiment** (Subagent mit und ohne die Regel an einem historischen Fall) nur, wenn Kosten
     hoch und das Urteil aus den Punkten davor unklar ist – an einem Fall ohne Vorbild im Bestand.
     Bei einer alten Kompensation mit niedrigen Ladekosten reicht statt des Experiments das
     probeweise Streichen mit Detektor.

   Ausgang je Regel: behalten · kürzen · zusammenführen · verlagern · streichen (probeweise nur
   mit einem Detektor für die erste Abweichung und längerem Fenster). Ausführlich vorgelegt werden
   nur Regeln mit Änderungsvorschlag, der Rest als „behalten" in einer Zeile. Die Commit-Nachricht
   der Retro trägt `Regel-Inventur: <Scheibe> (Modell <id>)` – daran erkennt das Werkzeug die
   nächste Scheibe, und das Urteil bleibt dem Modell zuordenbar, unter dem es fiel. Fehlt die
   Zeile, kommt dieselbe Scheibe wieder.

---

<a id="KZN-takt"></a>
## Takt und Umfang der Retro

Ob der Auslöser die Retro zur richtigen Zeit bringt, lässt sich nach einer einzelnen Retro nicht
sagen, erst über mehrere. Jede Retro erhebt deshalb ihren Befund und legt ihn ab; entschieden wird
über die Reihe.

- **Zu spät?** Was hat diese Retro beschlossen, das früher hätte beschlossen werden können und
  sollen? Je Punkt: Wann lag genug vor, und warum fiel es nicht früher? Zwei Antworten trennen:
  **ad hoc versäumt** (der Einzelfall hätte es beim Auftreten leisten müssen) ist kein Takt-Signal,
  sondern eine Lücke aus [Behandlung geprüft](#KZN-behandlung); **brauchte den Quer-Blick**, und die
  Fälle dafür lagen schon zu einem früheren Zeitpunkt vollständig vor – das spricht für „zu spät".
- **Zu früh?** Das Gegenstück, sonst misst der Schritt nur in eine Richtung: Welche Schritte liefen
  leer, weil Material fehlte – keine Gruppe ab zwei Fällen, Maßnahmen ohne neue Evidenz, eine
  Stichprobe zu klein für ein Alpha? Und: Hätte ein Beschluss dieser Retro unter einigen Sessions
  Warten gelitten? Material allein belegt nicht, dass die Retro jetzt nötig war – auch eine zu
  früh gekommene Retro findet Gruppen.
- **Zu viel, zu wenig?** Welcher Schritt brachte nichts, was fehlte, wo musste improvisiert werden?
  Das ändert den Ablauf dieses Skills, nicht den Takt.

**Ablage:** in der Commit-Nachricht der Retro eine Zeile `Takt: zu früh | passend | zu spät –
<Beleg>`. Frühere Befunde: `git log --grep='^Retro S[0-9]' --format=%B | grep '^Takt:'`.

**Entscheidung über die Reihe:** Solange nur wenige Befunde vorliegen, wird nur ein deutliches
„viel zu früh" oder „viel zu spät" gemeldet. Angepasst wird der [Auslöser](../../../docs/kaizen/process.md#KPR-retro-trigger)
(die Schwellen für Defekte und Sessions) erst, wenn mehrere Retros in dieselbe Richtung zeigen – ein
Einzelbefund bleibt Einzelbefund, wie bei der Rubrik. Ausnahme: Ist die Ursache benannt und
keine Schwankung – etwa eine geänderte Erfassung, die die Defekte je Session verschiebt –, wird
gleich angepasst, und die nächste Retro prüft den neuen Wert.

---

<a id="KZN-findings-praesentieren"></a>
## Vorlage und Freigabe

Eine Vorlage in zwei Teilen: zuerst die **Einordnung** – Kennzahlen und Befunde, die den Rahmen
setzen und selten eine Entscheidung brauchen –, dann die **Entscheidungen**, die wichtigste zuletzt
und damit frisch. Grund: Nach den Entscheidungen kommt die Einordnung zu spät – der User ist dann
gedanklich schon in ihnen. Punkte, die ohne Widerspruch
umgesetzt werden, stehen gesammelt am Ende als Liste. **Warte auf Freigabe**; sie kann teilweise
erteilt werden, umgesetzt wird nur Freigegebenes.

**Je Vorschlag:** **Problem**, **Warum jetzt**, **Vorschlag**, **Alternativen** (verworfen und
warum) und die **Abwägung** (Gewicht, erwartete Wirksamkeit, Kosten). Jede Sachaussage mit
„(geprüft: <Quelle>)" oder „(ungeprüft)". Keine Tracker-ID ohne Erklärung.

**Guard- und Gate-Vorschläge tragen zusätzlich den Durchgangsweg**: die **Prüfstelle** (Datei,
Funktion, Zeitpunkt) und den **nachverfolgten Weg** des Falls, den sie fangen soll, bis dorthin –
belegt im Code oder Skill, nicht angenommen. Erreicht der Fall die Stelle in dem Zustand, den die
Prüfung sieht? Bleibt das offen, wird es vor der Vorlage geklärt. Grund: Zweimal in Folge gab der
User einen Guard frei, dessen Prüfstelle der gemeinte Fall nie erreicht hätte.

**Vor der Vorlage gegenlesen lassen** – Agent `gegenleser`; wie oft, Aufruf und Umgang mit den
Befunden: [Für den Aufrufer](../../agents/gegenleser.md#GGL-aufruf).

```
# Einordnung
## Kennzahlen
Defekte je Session und Leitkennzahl (Gefunden durch: USER) dieser und der vorigen Perioden, mit
Intervall; Verteilung der Stufen.
## Stichprobe der Einstufungen
Alpha je Merkmal oder Einzelfälle, Erfasser gegen Bewerter, `seit ?`, Ursachen am Log, Modellversionen.
## Prozess-Code-Gesundheit
- Guards ohne Auslösung: … (kaputt oder überflüssig? – Vorschlag je Guard)
- Module mit Abdeckungslücke: …
## Regelbestand
Netto-Zuwachs je Bereich; Kandidaten zum Zusammenführen; Inventur der Scheibe: Regeln mit
Änderungsvorschlag samt Prüfkarte, übrige als „behalten".
## Takt und Umfang
Takt: zu früh | passend | zu spät – Beleg; Reihe der früheren Befunde; Änderungen am Ablauf.

# Entscheidungen
## Behandlung – Lücken je Defekt
| Defekt | Lücke | Vorschlag |
## Wirksamkeit der Maßnahmen
| Maßnahme | Rückfall / Evidenz | Reaktion bzw. Statuswechsel | Begründung |
Eskalierte Maßnahmen (nur wenn der Report welche ausweist): priorisieren oder verwerfen?
## Quer-Blick – Gruppen und Vorschläge
| Gruppe | Fälle | Vorschlag | Abwägung | Alternativen (verworfen) |
Gruppen ohne gemeinsame Maßnahme: je eine Zeile mit dem Grund.

Setze ich um, wenn du nicht widersprichst: Liste mit IDs.
Neu erfasste oder ergänzte OBS: eine Zeile.
```

**Leere Abschnitte nicht still weglassen** – jeden mit seiner Überschrift nennen und in einem Satz
sagen, warum er leer ist. Sonst ist nicht erkennbar, ob er geprüft-und-leer oder vergessen wurde.

---

<a id="KZN-aenderungen-umsetzen"></a>
## Umsetzen

Nur Freigegebenes, in dieser Reihenfolge (`countermeasures.md` verweist auf Ziele, die schon
existieren müssen); Prozess-Code nach Skill `write-code`, Abschnitt Prozess-Code:

1. `docs/kaizen/principles.md` – jeder neue oder erweiterte Eintrag muss das Aufnahmekriterium im
   Kopf der Datei erfüllen: **in jeder Session handlungsrelevant**. Was nur für Retro, Erfassung oder
   das Schreiben von Skills gilt, gehört in den Skill oder in `docs/kaizen/process.md`.
2. Guidelines, Skills, Prozess-Code – Ablage: [„Wann gehört etwas wohin?"](../../../docs/kaizen/process.md#KPR-wohin).
   Bei echter Überschneidung mit dem User absprechen.
3. `docs/kaizen/countermeasures.md` – Verweise auf die Änderungen davor; jede neue oder auf AKTIV
   gesetzte Maßnahme bekommt ihr `**Wirksamkeit prüfen:**`.
4. Neue OFFEN-Einträge sichtbar machen – nach der Weiche in
   [„Umsetzung offener Maßnahmen"](../../../docs/kaizen/process.md#KPR-offene-massnahmen): definiert →
   Punkt unter „Nächste Prioritäten" in `docs/AGENT_MEMORY.md` mit Verweis; Antwort steht noch aus
   und braucht Recherche → CM bleibt OFFEN, Ausgestaltung als OBS mit `Bezug:` in den Drain.
   Gegebenenfalls zusätzlich `docs/tech-debt.md` oder `docs/open-questions.md`.

OBS-Entscheidungen und das Archivieren aufgelöster OBS macht der Drain, nicht die Retro.

---

<a id="KZN-archivieren"></a>
## lessons_learned.md archivieren

Immer, auch wenn `lessons_learned.md` keinen Eintrag hat: Der Dateiname ist die Grenze, ab der der
[Auslöser](../../../docs/kaizen/process.md#KPR-retro-trigger) Sessions zählt.

1. Grenzen bestimmen. R ist die laufende Retro-Session; X ist das Ende der jüngsten archivierten
   Periode plus 1 (`ls docs/kaizen/archive/session_*`, größtes Y in `session_<X>_to_<Y>.md`).
   Die Periode endet bei R − 1: Die Einträge der Retro-Session schreibt `closing-session` erst nach
   dem Archivieren, sie gehören in die neue Periode, und Session R zählt dort mit.
2. Datei verschieben (nicht kopieren):
   ```bash
   mv docs/kaizen/lessons_learned.md docs/kaizen/archive/session_<X>_to_<R−1>.md
   ```
3. Neue `docs/kaizen/lessons_learned.md` aus Template anlegen (Vorbedingung: Template muss unter `.claude/skills/kaizen/references/lessons_learned_template.md` liegen – falls nicht: User informieren):
   ```bash
   cp .claude/skills/kaizen/references/lessons_learned_template.md docs/kaizen/lessons_learned.md
   ```
4. Prüfen: `python3 -m prozesscode.retro_ausloeser` meldet `0/15 Defekte, 0/15 Sessions`.

---

<a id="KZN-session-abschluss"></a>
## Session-Abschluss anbieten

Die Retro ist durch – `lessons_learned.md` ist archiviert, beide Zählungen des Auslösers beginnen neu, die Retro erscheint am nächsten Session-Start nicht mehr (kein manuelles Entfernen nötig). Dem User die **Wahl** anbieten:

- **Session abschließen** (empfohlen): Skill `closing-session` starten – pflegt AGENT_MEMORY und schreibt den Abschluss-Commit.
- **Weiterarbeiten:** Retro abgeschlossen, Session-Abschluss später via `closing-session`.
- **Etwas anderes** – nach User-Wunsch.
