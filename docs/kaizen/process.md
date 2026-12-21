# Kaizen-Prozess

<!--
wann-lesen: Beim Erfassen eines Defekts (Schnitt, Stufe, Ursache, Reaktion, Maßnahme) oder einer
            Beobachtung, beim Starten einer Retro, beim Bewerten einer Maßnahme.
-->

<a id="KPR-schnitt"></a>
## Schnitt nach Art des Schadens: Defekt oder Reibung

Zwei Tracks, getrennt nach der **Art des Schadens** (nicht nach der Zeitrichtung):

| Track | Inhalt | Skala | Speist |
|---|---|---|---|
| `lessons_learned.md` – **Defekte** | nur falsche Ergebnisse: inhaltlich falsche Aussage (an den User, an einen Subagenten, in Doku oder Kommentar), fehlerhafter Code oder Test, widersprüchlicher Text | [Reichweite](#KPR-reichweite) | Retro-Auslöser, Maßnahmen-Pflicht, [Andon](#KPR-andon) |
| `observations.md` – **Verschwendung und Reibung** | Umwege und Reibung, schon eingetreten oder absehbar | [Impact × Häufigkeit](#KPR-score) | Drain |

- Ein **Umweg** ist ein korrekter, aber ineffizienter Weg. Er wandert nicht, er wiederholt sich –
  seine Wiederholung zeigt sich im OBS als Häufigkeit.
- Ein Umweg, hinter dem eine **nachweislich falsche Annahme** steht, auf die Entscheidungen
  gestützt wurden, ist ein Defekt. Beispiel (S139): Ein mutmut-Fehler wurde über mehrere Sessions
  als Eigenschaft des Werkzeugs behandelt und umgangen, bis eine neuere Version ihn behob. Die
  Definition bleibt eng – „hätte man besser machen können" genügt nicht.
- Eine **Abweichung vom Ablauf ohne Schaden** ist ein Beinahe-Fehler: Ließ das System sie zu, ist
  das eine Reibung (OBS), sonst kein Eintrag. Ein Rückfall auf eine Maßnahme wird trotzdem vermerkt
  ([Reaktion auf einen Defekt](#KPR-reaktion)).
- Triviales ohne inhaltlichen Fehler (nackte Tracker-ID im Commit) ist Reibung, kein Defekt.
- Ein Defekt mit einem Umweg daneben: der Defekt als LL, der Umweg als OBS, per `Bezug:` verbunden.

<a id="KPR-erfassungsgrenze"></a>
**Erfasst wird ein Defekt, der die eigene Arbeit verlassen hat:** (a) Er überschritt die
[Grenze](#KPR-reichweite) – committet, in Betrieb, dem User übergeben –, oder (b) eine Prüfung
außerhalb der eigenen Arbeitsschleife fand ihn: Review, Gegenleser, anderer Agent, Gate, Hook,
Sperrklinke, Testlauf nach einer Freigabe. **Nicht erfasst** wird, was der Handelnde selbst
bemerkt, bevor es seine Arbeit verlässt – im Entwurf, im Arbeitsbaum, in der eigenen
Gesamtprüfung vor dem Commit, im eigenen TDD-Lauf vor der Freigabe; bei einem Subagenten alles,
was er in seinem Lauf vor dem Report selbst fängt. Trifft so ein Fall eine Maßnahme, wird der
Rückfall trotzdem an ihr vermerkt – als Kurzeintrag „S\<NNN\> selbst gefangen – \<ein Satz\>" im
Feld **Rückfälle** –, wie bei einer Abweichung ohne Schaden; wäre er
mit vertretbarem Aufwand mechanisch zu verhindern gewesen ([Rückblick](#KPR-arbeitsende)), geht er als Abweichung mit Ursache und Folge in den
Session-Commit ([Umwege](../../.claude/skills/closing-session/SKILL.md#CLS-umwege)).
Ob ein erfasster Defekt eine Maßnahme braucht, entscheidet die [Wahl der Maßnahme](#KPR-massnahme)
– auch „begründet keine" ist ein Ausgang, und der Eintrag zählt weiter für die
Wiederholungsprüfung.

*Warum diese Grenze (aus den Zwecken der Erfassung):* Die Leitkennzahl braucht, was die
Grenze überschritt; die Bewertung der Prüfnetze braucht, was ein Netz fing. Die vor jeder Weitergabe
selbst gefangenen trugen nur zum Nenner bei: Von sechs solchen Einträgen in S160–S164 löste keiner
eine Maßnahme aus, einer war selbst ein Defekt beim Erfassen. Von S156 bis S164 galt „Jeder Defekt
wird erfasst"; die danach zu viel erfassten Einträge sind gelöscht.

<a id="KPR-arbeitsende"></a>
**Rückblick am Arbeitsende – für jeden Agenten.** Wer eine Arbeit beendet – der Orchestrator beim
Session-Abschluss, jeder Subagent vor seinem Report, auch ein ad hoc beauftragter –, stellt zwei
Fragen: **Welcher Teil der Arbeit wäre auf anderem Weg effizienter gewesen?** Und je Fehler, den er
selbst gefangen hat: **Wäre er mit vertretbarem Aufwand mechanisch zu verhindern gewesen?** Ein Ja
zur ersten ist eine Reibung (OBS), zur zweiten eine Abweichung mit Ursache und Folge. Ein Subagent
schreibt beides in seinen Report; der Aufrufer legt es ab wie eigene Funde, ein ad-hoc-Auftrag
fordert den Rückblick ausdrücklich an. Warum: Selbst gefangene Fehler werden nicht
mehr erfasst – ohne diese Frage ginge mit dem Eintrag auch die Gelegenheit verloren, sie billig
abzustellen.

Wissen ohne Defekt (Tool-Fakt, Setup-Hinweis) gehört nicht hierher, sondern nach
`docs/process/dev-workflow.md`, in eine Config oder einen Code-Kommentar.

**Begründung:** DORA trennt Stabilität (Change Failure Rate, Rework Rate) von Durchsatz; Lean hält
mit dem Andon nur bei Defekten an (geprüft: LEI-Lexikon *Jidoka*, *Andon*; DORA-Kennzahlen
ungeprüft). Die frühere Impact-Skala mischte beide Schadensarten auf einer Achse und driftete
([Warum die Rubrik so knapp ist](#KPR-impact-warum)).

---

<a id="KPR-reichweite"></a>
## Stufe eines Defekts: Reichweite

Zwei Stufen, rückblickend, gezählt statt geschätzt:

| Stufe | Wann |
|---|---|
| GEFANGEN | von der Arbeitskette gefunden, bevor es die Grenze überschritt – gleich durch welche Prüfung |
| DURCHGERUTSCHT seit S\<NNN\> | hat die Grenze überschritten; S\<NNN\> ist die Session, in der das geschah |

**Die Grenze** ist eines von drei zählbaren Ereignissen: Das falsche Ergebnis wurde **committet**,
**hat in Betrieb gewirkt** (ein Hook, der nach dem Speichern sofort greift und falsch entschied; eine
ausgeführte Aktion mit Wirkung außerhalb der laufenden Arbeit) oder wurde **dem User übergeben**
(Antwort, Empfehlung, Begründung, Vorlage) – auch wenn er es dann selbst bemerkte: Seine
Aufmerksamkeit ist das, was gespart werden soll. Entscheidungen der Agenten untereinander
überschreiten die Grenze nicht; sonst wäre fast jeder in der eigenen Kette gefangene Fehler
durchgerutscht. Fängt die eigene Kette den Fehler an einer späteren Stelle als der ersten möglichen,
ist nichts schiefgegangen – es war nur weniger effizient.

**Warum die Grenze und nicht die „vorgesehene Prüfung":** Welche Prüfung für einen Fehler vorgesehen
war, lässt sich nur beurteilen; im Pilot mit blind gestellten Bewertern war genau das die einzige
echte Uneinigkeit. Die Grenze ist ein Ereignis.

**`seit S<NNN>`** zeigt, wie lange der Defekt unentdeckt war (Entsprechung zu „Time to Detect" bei
SRE), und liefert den Bereich fürs Eindämmen. Liegt S\<NNN\> in der laufenden Session, steht deren
Nummer. `seit ?` nur mit Begründung – die Retro zählt die Fragezeichen. Die Stufe bleibt
DURCHGERUTSCHT, gleich wie weit S\<NNN\> zurückliegt: Es zählt das Auftreten des Schadens; `seit`
informiert, es stuft nicht hoch.

**`Gefunden durch:`** – der Schritt, der den Fehler fand: USER, REVIEW (Review-Agent, Auditor,
Gegenleser oder ein anderer Agent, dessen Auftrag das Prüfen war), AUTOMATIK (Testsuite,
Mutationstest, Gate, Hook, Build, Werkzeug-Meldung), SELBST (der Handelnde bei der eigenen
Kontrolle), ANDERER AGENT (ein Agent, dessen Auftrag kein Prüfen war, z. B. ein Implementer, der
beim Bauen auf den Fehler stößt). Wo erkennbar, ergänzt um `durchgelassen von:` mit der früheren
Prüfung, die ihn hätte fangen können – ein Urteil, das nur informiert und nichts stuft.

**Leitkennzahl:** Anteil der Defekte, die der User finden musste (`Gefunden durch: USER`) –
Entsprechung zu „entwischt bis zum Kunden" (DORA) und „Eingreifen des Bereitschaftsdienstes" (SRE).
Sie soll über die Zeit sinken.

**Warum Reichweite statt Ausmaß** (Ableitung, nicht gemessen): Abnehmer der Agenten-Arbeit ist derzeit
der User, nicht Nutzer in Produktion. Der Schaden, der zählt, sind seine Aufmerksamkeit und sein
Vertrauen sowie die Arbeit, die auf dem Fehler aufbaut – und Agenten nehmen vorhandenen Code und Doku
als Wahrheit, ein committeter Defekt pflanzt sich deshalb fort. Ausmaß wäre eine Schätzfrage, und
Schätzfragen haben nachweislich gedriftet. **Bewusste blinde Flecken:** das Ausmaß (falscher
Doku-Satz und falscher Guard landen auf derselben Stufe) und latente Schäden (ein Guard, der still
nicht schützt, zählt erst bei eingetretenem Schaden; das Risiko kann als OBS erfasst werden).

---

<a id="KPR-zaehleinheit"></a>
## Ein LL = eine Ursache

Ein LL beschreibt **eine Ursache**; ihre Folgen (die falschen Ergebnisse) werden im Eintrag genannt
und gezählt. Die Stufe richtet sich nach der Folge mit der größten Reichweite, `seit` nach der
frühesten. Grund: Drei Defekte aus einer falschen Annahme (S151, Bash-Hook gegen ein angenommenes
Bedrohungsmodell gehärtet) wären sonst drei Einträge mit derselben Ursache, Analyse und Maßnahme.
Gelegenheiten (wie oft ein Defekt hätte wirken können) werden nicht erfasst.

---

<a id="KPR-taetigkeit-fehlgriff"></a>
## Tätigkeit und Fehlgriff

Zwei Merkmale beschreiben, **wie** das falsche Ergebnis entstand; der
[Quer-Blick](../../.claude/skills/kaizen/SKILL.md#KZN-quer-blick) der Retro gruppiert nach ihnen. Je
Merkmal gilt genau ein Wert. Zwei Merkmale mit wenigen Werten statt einer feinen Liste: Viele Werte
machen die Einstufung unsicher, weil mehrere passen, und zerlegen den Bestand in Einzelfälle; wenige
Werte allein sind zu grob. Feiner wird es über die Kombination (Zelle Tätigkeit × Fehlgriff) und über
den Anker der [Ursache](#KPR-ursache), der die konkrete Regel nennt.

**Tätigkeit – wobei entstand das falsche Ergebnis?** Gemeint ist das Erzeugnis, das falsch war –
nicht, wo der Fehler entdeckt wurde, und nicht, worum es inhaltlich ging.

| Tätigkeit | Das falsche Erzeugnis ist … |
|---|---|
| AUSSAGE | eine Aussage, Erklärung, Empfehlung, Entscheidungsvorlage oder ein Befund an den User |
| AUFTRAG | ein Auftrag, eine Vorgabe oder eine Prämisse an einen Subagenten (Spawn-Prompt, Arbeitsauftrag) |
| PRÜFURTEIL | ein Urteil über ein vorliegendes Artefakt: freigeben, Befunde verwerfen oder übernehmen, „verifiziert" melden, im Review etwas streichen oder durchlassen |
| PROZESSCODE | ein Guard oder Prozess-Werkzeug (Hook, Gate, Check, Wrapper, Script unter `prozesscode/`) |
| PRODUKTCODE | Produktcode oder Produkttest |
| DOKU | Doku, Skill-Text, Guideline oder Tracker-Eintrag |
| BETRIEB | ein Werkzeugaufruf oder eine Aktion im Betrieb (Befehl mit falschen Parametern, Lauf ohne Grenzen) |

- Passen zwei Werte, gilt der, in dem das falsche Ergebnis **zuerst** entstand: Geht ein falsches
  Prüfurteil danach als Aussage an den User, ist es PRÜFURTEIL.
- Ein Prüfurteil bleibt PRÜFURTEIL, auch wenn es als Meldung an den User formuliert ist
  („verifiziert", „geprüft").
- AUSSAGE gilt für Schlüsse, Erklärungen und Empfehlungen, die kein Urteil über ein vorliegendes
  Artefakt sind.

**Fehlgriff – welcher Denk- oder Arbeitsschritt riss?** Prüfreihenfolge = Zeilenreihenfolge, der
erste passende Wert gilt. Bei der Ursache WERKZEUG entfällt der Fehlgriff: Dort riss kein Schritt des
Agenten.

| Fehlgriff | Trifft zu, wenn … |
|---|---|
| SCHUTZ ENTFERNT | etwas Bestehendes (Test, Assertion, Bedingung, Paket, Regel, Sperre) gestrichen, abgeschwächt oder umgangen wurde, ohne zu prüfen, was es schützt |
| PRÜFUNG UNTAUGLICH | eine Prüfung (Test, Gegenprobe, Zählung, Suche, Messung) lief oder gebaut wurde und man sich auf ihr Ergebnis verließ, obwohl sie den Fehler gar nicht hätte zeigen können |
| UNGEPRÜFT | eine Behauptung als Tatsache behandelt wurde, ohne sie an der Quelle oder am tatsächlichen Stand zu prüfen – eine eigene Annahme oder Erinnerung, die Aussage eines Subagenten, die Vorschrift eines Dokuments |
| UNVOLLSTÄNDIG | geprüft oder nachgedacht wurde, aber nur über einen Teil des Raums: eine von mehreren Quellen, ein Teil der Formen oder Pfade, nicht alle Optionen, ein zu kurzer Zeitraum, nur eine Stelle von mehreren |
| ANDERE GRÖSSE | vollständig und richtig erhoben, aber eine andere Größe berichtet wurde: eine andere Zähleinheit, eine andere Grundgesamtheit oder ein anderer Zeitpunkt, eine Ersatzgröße statt der Zielgröße |
| REGEL VERFEHLT | eine bestehende, konkrete Projektregel (Guideline, Skill-Schritt, ADR, Prozessdoku) nicht gesucht, nicht angewendet oder nach dem Wortlaut statt nach ihrer Absicht angewendet wurde und kein Wert darüber den Fehler beschreibt |
| AUSFÜHRUNG | das Richtige bekannt war, ein Schritt aber ausgelassen oder vertan wurde (Flüchtigkeit) |
| SONSTIGES | nichts davon passt; die Begründung im Eintrag ist dann besonders genau |

Gar nicht an der Quelle geprüft ist UNGEPRÜFT, geprüft, aber nur ein Teil, ist UNVOLLSTÄNDIG. Der
Fehlgriff sagt, welcher Schritt riss; die Ursache, warum keine Regel ihn verhinderte.

**Verlässlichkeit (geprüft: Blindrunde, drei Opus-Bewerter, 52 Defekte aus S133–S156):**
Krippendorffs α 0,95 für die Tätigkeit, 0,93 für den Fehlgriff. Der Wert ist eher zu hoch: Alle
Bewerter waren dasselbe Modell, und die Rubrik entstand an denselben Defekten; gegen eine Kodierung
von vor der Rubrik sinkt er auf 0,86 bzw. 0,76. Beim Fehlgriff kommt die Einigkeit aus der
Prüfreihenfolge – in 69 % der Urteile passte ein zweiter Wert ernsthaft. Erprobt wurde eine Liste
mit dem Fehlgriff WERKZEUG und ohne ANDERE GRÖSSE; für die geltende Liste ist α nicht gemessen. Die
nächste Retro misst an einer neuen Menge nach.

<a id="KPR-bruchstellen"></a>
### Bruchstellen der Aussagekette

Vier Prinzipien in [„Kommunikation & Argumentation"](principles.md#KPI-kommunikation) sichern die
Kette „Frage → Erhebung → Aussage" an je einer Bruchstelle; jede trägt eine eigene Maßnahme in
`countermeasures.md`. Der Fehlgriff bestimmt die Bruchstelle:

| Fehlgriff | Bruchstelle | Prinzip | Maßnahme |
|---|---|---|---|
| UNGEPRÜFT | gar nichts erhoben | „Unterstützt" ≠ „beweist" | CM-S064-1 |
| PRÜFUNG UNTAUGLICH | am untauglichen Aufbau erhoben | Die Gegenprobe | CM-S116-1, mechanisierbare Unterklasse (Ersatz-Artefakt) CM-S133-1 |
| UNVOLLSTÄNDIG | nur über einen Teil des Raums erhoben | Vollständige Zerlegung | CM-S095-2 |
| ANDERE GRÖSSE | korrekt erhoben, in einer anderen Größe berichtet | Die berichtete Größe ist die gemessene | CM-S127-1 |

Wer einen Fall einer dieser Maßnahmen zuordnet (Rückfall-Vermerk beim Erfassen, Wirksamkeit in der
Retro), liest die Bruchstelle am Fehlgriff ab. `lessons add` liest die Spalte „Maßnahme" und
nennt sie als Hinweis, wenn ein Eintrag mit einem dieser Fehlgriffe ohne `--cm-bezug` erfasst wird
– sonst bleibt ein Rückfall leicht unvermerkt. Der Hinweis sperrt nicht – nicht jeder Fall ist ein
Rückfall. Diese Prinzipien überschneiden sich inhaltlich
stark; ohne feste Zuordnung landete ein Fall beliebig bei einer von ihnen, und die Rückfallzählung
der Maßnahmen wäre nichts wert.

---

<a id="KPR-ursache"></a>
## Ursache eines Defekts

Ziel: Der Quer-Blick der Retro soll verschieden aussehende Defekte mit derselben Art Ursache
zusammenführen; SRE stützt seine Trendanalyse auf eine einheitlich erfasste Ursache (geprüft:
SRE-Workbook, *Postmortem Analysis*). Prüfreihenfolge = Zeilenreihenfolge, der erste passende Wert
gilt:

| Ursache | Wann | Naheliegender Ansatzpunkt |
|---|---|---|
| WERKZEUG | Ein Werkzeug lieferte ein falsches Ergebnis, und der Agent durfte sich darauf verlassen – nicht, wenn das falsche Erzeugnis das eigene Werkzeug ist (Tätigkeit PROZESSCODE): dann riss beim Bau ein Schritt, und der Fehlgriff sagt, welcher; `lessons add` weist die Kombination ab | Werkzeug reparieren, Gegenprobe einbauen |
| LÜCKE | Keine Regel deckte den **konkreten** Fall ab | Regel oder Schritt ergänzen |
| REGEL FALSCH | Die Regel wurde befolgt und führte selbst zum Fehler | Regel korrigieren |
| NICHT IM KONTEXT | Eine Regel oder Information deckte den Fall ab, war beim Handelnden aber nicht im Kontext (nicht gelesen, nicht übergeben, durch Compact verloren) | Ladeweg, Injektion oder Übergabe reparieren |
| IM KONTEXT, NICHT ANGEWENDET | Die Regel war im Kontext und wurde nicht befolgt – auch wenn sie dort weit weg stand | durchsetzen; prüfen, ob der Kontext überladen ist |
| SONSTIGES | passt nirgends | Retro sichtet; bei Häufung neuen Wert bilden |

**Die Ursache wird am Session-Log belegt, nicht geschätzt.** Ob eine Regel im Kontext war, zeigt der
Log: Wurde Datei, Abschnitt (`doc get`), Skill oder Werkzeughilfe **nach dem letzten Compact**
geladen, oder stand sie im Subagenten-Auftrag? Subagenten-Logs enthalten Auftrag und jeden
Read-Aufruf (`~/.claude/projects/<projekt>/<session>/subagents/agent-*.jsonl`). Ob der Abschnitt
einer Regel geladen war, nennt `python3 -m prozesscode.regelquellen <session> [--agent <id>]
--anker <ANKER> --bis <Zeile des Defekts>` – mit Ladestelle oder, wenn nicht, mit dem Compact und
einer bloßen Nennung des Ankers; die Grenzen stehen in seiner Hilfe. Alles Weitere im Log findet der
Skill `recall-session`. Prinzipien gelten als im Kontext – sie werden bei jedem
Session-Start und nach jedem Compact eingespielt. Beleg in S155: Vier von sieben geschätzten
„im Kontext, nicht angewendet" waren am Log falsch, zweimal folgte die Schätzung dem Selbstbericht
„die Regel war bekannt"; in S156 hatte ein als LÜCKE erfasster Eintrag die Regel nachweislich
geladen. Die Prüfung lohnt also bei jedem Wert, der von einer Regel abhängt.

**Abdeckung heißt den konkreten Fall.** Die Prinzipien sind breit, fast jeder Fall ist von
irgendeinem abgedeckt. LÜCKE und NICHT IM KONTEXT verlangen deshalb eine Regel, die genau diesen
Fall trifft, nicht nur seine Klasse.

**Die Regel als Anker.** Bei REGEL FALSCH, NICHT IM KONTEXT und IM KONTEXT, NICHT ANGEWENDET nennt
die Ursache die Regel – die konkreteste, die den Fall verhindert hätte –, als Anker:
`Ursache: IM KONTEXT, NICHT ANGEWENDET – CGP-echtes-artefakt (geprüft: …)`. Bei den übrigen Werten
gibt es keine solche Regel, der Anker entfällt. Ein Prinzip (`KPI-…`) ist als Anker nur bei REGEL
FALSCH und IM KONTEXT, NICHT ANGEWENDET zulässig und nur, wenn es den konkreten Fall trifft; bei
NICHT IM KONTEXT nie, denn Prinzipien gelten als im Kontext. Der Anker hängt an der Ursache, nicht am
Fehlgriff, weil die Ursache entscheidet, ob es eine Regel gab. `lessons add` prüft Pflicht, Form und
Existenz des Ankers.

**Mechanisierung ist bei jeder Ursache eine Option** und darf nur begründet ausgeschlossen werden:
Eine erzwungene Regel kann nicht vergessen werden, auch eine teilweise Mechanisierung ist meist
besser als nur eine Regel (deckt sich mit SRE, geprüft: SRE-Workbook, *Postmortem Culture*). Der
Aufwand muss den Nutzen rechtfertigen – [Wahl der Maßnahme](#KPR-massnahme).

---

<a id="KPR-reaktion"></a>
## Reaktion auf einen Defekt

Der Einzelfall wird **beim Auftreten** erledigt, nicht in der Retro gesammelt – wie Lean (Andon,
Jidoka) und SRE (Postmortem je Störfall ab vorab festgelegter Schwelle, geprüft: LEI-Lexikon,
SRE-Book). Sonst kommt in der Retro zu viel auf einmal zur Entscheidung. Zwei getrennte Dinge:

**Folgen eindämmen** – bei jedem Defekt, sofort; das ist kein Andon, sondern vollständiges Beheben:
- GEFANGEN: beheben.
- DURCHGERUTSCHT seit S\<NNN\>: beheben und prüfen, was seit S\<NNN\> darauf aufgebaut hat.

**Ursache abstellen** – wann die Maßnahme stehen muss:

| Stufe | erstmals | wiederholt |
|---|---|---|
| GEFANGEN | bis Session-Ende | bis Session-Ende (die bestehende Regel oder Maßnahme hat nicht gehalten) |
| DURCHGERUTSCHT | bis Session-Ende | **[Andon](#KPR-andon):** vor dem Weiterarbeiten an der betroffenen Tätigkeit |

- **Wiederholt** heißt: **genau dasselbe Problem** ist nachweislich schon einmal aufgetreten, **oder**
  der fehlerhafte Mechanismus wird in der laufenden Arbeit erkennbar wieder benutzt (ein kaputter
  Guard, der in derselben Session gleich wieder greift). Prüfsatz: *Hätte eine **wirksame** Behebung
  des ersten Falls auch diesen verhindert?* Hatte der erste Fall schon eine Maßnahme, ist das
  zugleich ein Rückfall auf sie. Hätte nur ein Prinzip oder eine breitere Maßnahme beide abgedeckt,
  ist es nicht „wiederholt", sondern ein Rückfall auf diese. Ob es den Fall schon gab, wird beim
  Erfassen **gesucht**, nicht geschätzt: nach Merkmalen mit `python3 -m prozesscode.lessons list`
  (Anker, Fehlgriff, Tätigkeit; aktuelle Datei und Archive ab S156), nach Wörtern per `grep`, dazu
  `cm list`. Die Merkmale tragen, weil eine Wiederholung oft den Gegenstand wechselt – eine
  Wortsuche fand einen solchen Vorläufer nicht, der Filter auf Anker und Fehlgriff fand ihn unter
  acht Einträgen.
- **Zwei Ebenen zählen beide hoch:** Der **Fall** zählt als „wiederholt" in dieser Tabelle; an
  jeder Maßnahme, die die eingetretene Situation verhindern soll, zählt er als Rückfall – über die
  Reaktion darauf entscheidet die Retro ([Rückfall](#KPR-rueckfall)).
- **Rückfall sofort vermerken, unabhängig vom Track:** Tritt die Situation ein, die eine Maßnahme
  verhindern soll, wird das sofort an der Maßnahme vermerkt – gleich ob mit Schaden und ob als LL
  oder OBS erfasst: die ID im Feld **Rückfälle**, ohne Fallschilderung (die steht in der Lesson;
  Format: Kopf von `countermeasures.md`). Sonst sähe eine Maßnahme rückfallfrei aus, deren Lücke sich nur in einer
  Abweichung ohne Schaden zeigte (S154: Ein Subagent übersprang die Test-Freigabe; der Blob-Anker
  der zugehörigen Maßnahme erkennt nur Teständerungen nach einer Freigabe, nicht eine ausgelassene).
- **Ohne Maßnahme bleibt ein Defekt nur aus einem dieser Gründe:** (a) **kein zuverlässiger Fix
  möglich** – er ginge nur als Anweisung im Workflow, nicht mechanisch; gilt nur bei GEFANGEN, erstmals, weil bei einer Lücke eine Anweisung die richtige
  Maßnahme sein kann und eine Wiederholung zeigt, dass die bestehende nicht hält; die Retro sieht
  den Fall im Quer-Blick; (b) die **Umsetzung kostet zu viel** – vom User bestätigt; (c) die
  Abwägung in der [Wahl der Maßnahme](#KPR-massnahme) ergibt „begründet keine". Der Eintrag nennt
  den Grund unter `Behandelt: begründet keine: <Grund>`.
- **Umformulieren ist kein neues Anweisen:** Grund (a) schließt nicht aus, eine bestehende Regel
  unwesentlich nachzuschärfen. Unwesentlich heißt alle drei: Die **Absicht** der Regel bleibt (der
  Fall lag in ihrer Absicht, nur nicht in ihrem Wortlaut), es entsteht **kein neuer Schritt und
  keine neue Pflicht**, die Regel wird **höchstens um einen Halbsatz** länger. Fehlt eines, ist es
  eine neue Regel.
- Nicht bis Session-Ende zu schaffen (zu groß, oder braucht eine Entscheidung des Users) → offene
  Maßnahme mit Termin ([Umsetzung offener Maßnahmen](#KPR-offene-massnahmen)), User informiert.

---

<a id="KPR-massnahme"></a>
## Wahl der Maßnahme

*Rechtfertigt das Problem die Mittel?* Ohne diese Abwägung lässt sich die Pflicht „Maßnahme bis
Session-Ende" am billigsten mit einem weiteren Satz in einer bestehenden Regel erfüllen – der
Regelbestand wächst mit jedem Defekt, belegt Kontext, und einzelne Anweisungen gehen im Rauschen
unter. „Im Kontext, nicht angewendet" war über S133–S154 die größte Ursachengruppe (gerechnet rund
die Hälfte der Defekte). Drei Fragen, in dieser Reihenfolge – zuerst das Problem, dann die Form,
zuletzt die Reichweite einer Anweisung:

<a id="KPR-massnahme-gewicht"></a>
**Gewicht – braucht es eine Maßnahme?** Kann die Situation im regulären Ablauf wieder eintreten, und
wie oft – belegt oder wahrscheinlich? Liegt eine **wiederkehrende Tätigkeits-Klasse** darunter, oder
war die Auslösung an eine einmalige Umstellung gebunden, die grundsätzlich nicht wiederkehrt? Dazu
Stufe, Korrekturaufwand, bleibender Schaden. Ein Mini-Problem bekommt kein Mittel mit großem
Aufwand; ist das Gewicht zu klein, lautet die Behandlung „begründet keine", und die Abwägung endet
hier. Eine Maßnahme wird auf der Ebene der Klasse formuliert, nicht auf der einmaligen Auslösung.

<a id="KPR-massnahme-form"></a>
**Form – welche Art Maßnahme?** Kandidaten nach erwarteter Wirksamkeit und Kosten vergleichen.
- **Wirksamkeit**, mit Erfahrungswerten als Anker: **mechanisch** – rund 100 % des mechanisch
  prüfbaren Teils, der Rest wird benannt; **belegte Prüfung**, die im Bericht erscheint und von einem
  anderen Agenten oder dem User gegengeprüft wird – deutlich zuverlässiger als eine Anweisung;
  **einfache Anweisung** in Skill, Guideline, Prinzip oder Meldung – wird häufig nicht erinnert.
- **Kosten:** mechanisch – Bau, spätere Anpassung, in Kauf genommene Komplexität, Laufzeit je Lauf (ein
  Regex kostet nichts, ein Mutationslauf Minuten); Workflow und Regeln – Kontext bei jedem Laden
  (Prinzipien: jede Session und nach jedem Compact) und die zusätzliche Prüfung bei jedem Durchlauf.
- **Die Ursache schränkt die Wahl ein:** Bei IM KONTEXT, NICHT ANGEWENDET ist weiterer Text zu
  derselben Regel keine Maßnahme – die Regel war da. In Frage kommen ein Mechanismus, eine belegte
  Prüfung mit Gegenprüfung, oder der Rückfall-Vermerk an der Regel bzw. Maßnahme, über deren Form
  dann die Retro entscheidet.
- **Was ein Mechanismus ist:** etwas, das ohne Zutun des Agenten erzwingt oder prüft (Hook, Gate,
  Werkzeug, Test). Text ist eine Anweisung – auch in einer Hook-Meldung, einem Skill-Schritt oder
  einer Vorlage.
- **Pilot vor dem Einbau:** Ist die Wirksamkeit einer Form unsicher und teuer im Betrieb (etwa ein
  zusätzlicher Subagent), erst an Fällen mit bekannter Antwort messen, dann einbauen.

<a id="KPR-massnahme-reichweite"></a>
**Reichweite – nur bei einer Anweisung: kein Overfitting.** Statt vieler kleiner Regeln für
Einzelfälle lieber eine größere, deren Lücken bewusst akzeptiert oder anders aufgefangen werden
(etwa durch ein Review, das solche Fälle ohnehin fängt). So allgemein formulieren, wie es trägt –
nicht nur diesen Fall, sondern die ähnlich gelagerten, deren Auftreten wahrscheinlich ist, ohne
beliebig zu werden. **Erst die bestehende Regel prüfen:** Gibt es eine gleichartige, die sich
erweitern lässt oder mit der zusammenzuführen ist? Eine Regel für genau einen Fall ist zulässig,
wenn die Gewichtsfrage eine belegte oder wahrscheinliche Wiederkehr ergab **und** die Korrektur
aufwendig oder der bleibende Schaden hoch ist. Ein Mechanismus für einen Einzelfall braucht diese
Frage nicht – seine Kosten wägt die Formfrage.

**Zulässige Ausgänge** – „begründet keine" ist ein regulärer Ausgang, kein Restfall:
- begründet keine – Gewicht zu klein, Reichweiten-Test negativ, kein zuverlässiger Fix möglich (nur
  bei GEFANGEN, erstmals), Kosten zu hoch (vom User bestätigt);
- Mechanismus;
- belegte Prüfung, die im Bericht oder in der Vorlage erscheint und dort gegengeprüft wird – auch als
  Ersatz einer bestehenden, wirkungslosen Anweisung;
- bestehende Regel ersetzen oder schärfen, ohne sie zu verlängern;
- Regel oder Prüfung an die Stelle verschieben, die bei der Tätigkeit gelesen wird;
- neue Regel – nur bei einer Lücke und nach der Reichweitenfrage.

Eine Maßnahme mit Wirkung über den Einzelfall hinaus bekommt einen Eintrag in `countermeasures.md`
mit [Wirksamkeitskriterium](#KPR-wirksamkeitskriterium). **Gegengewicht:** Die Retro sieht den
Netto-Zuwachs des Regelbestands je Periode, prüft reihum eine Scheibe des ganzen Bestands auf Kosten
und Nutzen und räumt auf (Skill `kaizen`, [Regelbestand aufräumen](../../.claude/skills/kaizen/SKILL.md#KZN-aufraeumen)).

---

<a id="KPR-andon"></a>
## Andon in zwei Stufen

Bei Toyota ist der Andon zuerst ein Ruf nach Hilfe: Der Teamleiter kommt sofort und dämmt innerhalb
des Takts ein; die Linie hält erst an, wenn er entscheidet, dass es nicht schnell lösbar ist
(geprüft: LEI-Artikel, Sekundärquellen). Übertragung: Werker = Subagent oder Orchestrator;
Teamleiter = für den Subagenten der Orchestrator, für den Orchestrator der User. Den User zu holen
ist der teuerste Schritt – der Orchestrator ist deshalb meist sein eigener Teamleiter.

1. **Melden und eindämmen (Normalfall):** fehlerhaften Mechanismus nicht weiter benutzen, darauf
   aufbauende Ergebnisse markieren, Ursache beheben, weiterarbeiten. Der User wird im nächsten
   Bericht informiert, nicht gefragt.
2. **Anhalten und fragen (Ausnahme):** nur wenn die Ursache außerhalb der Reichweite des
   Orchestrators liegt oder eine Entscheidung des Users braucht. Dann ruht die betroffene Tätigkeit,
   Unabhängiges läuft weiter. Nie: Abbruch der ganzen Session.

„Melden und eindämmen" löst die [Reaktions-Tabelle](#KPR-reaktion) aus (wiederholt und
durchgerutscht); „Anhalten und fragen" richtet sich nicht nach der Tabelle, sondern nur danach, ob
die Ursache außerhalb der Reichweite liegt. Nicht anwendbar, wenn die Ursache für die Agenten nicht eingrenzbar
ist (S151: Ein mutmut-Lauf ohne Speichergrenze beendete die WSL-VM wiederholt; die Agenten sahen nur
den Absturz, gelöst wurde es von außen).

---

<a id="KPR-observations"></a>
## observations.md – Beobachtungs-Backlog

Der Track für Verschwendung und Reibung ([Schnitt](#KPR-schnitt)). **Eintrags-Format, ID-Schema, Impact/Häufigkeit-Werte und Erfassungs-Regel stehen kanonisch im Header von `docs/kaizen/observations.md`** (dort werden Einträge geschrieben) – hier nicht duplizieren.

**Erfassung ist billig, Beurteilung gehört in den Drain:** Erfasst wird lokal, ohne Gesamtwissen
über den Backlog. Ob zwei Einträge dasselbe Problem beschreiben, welche Antwort die beste ist und ob
sie sich lohnt, entscheidet der Drain – dort ist es revidierbar und mit Abstand beurteilt.

---

<a id="KPR-gefahr"></a>
## Gefahr & Kandidaten-Bewertung

**Gefahr ist eine Eigenschaft eines KANDIDATEN** (der geplanten Änderung), **nicht der Beobachtung/des Findings.** Sie ist daher kein Header-Feld in `observations.md`, sondern wird bei der **Kandidaten-Auswahl** abgewogen. Dieselbe Disziplin gilt bei der [Wahl der Maßnahme](#KPR-massnahme) für einen Defekt.

- **Sorgfalt UND Beweisbarkeit skalieren mit Gefahr:** Je höher die Gefahr eines Kandidaten, desto wichtiger der nachträgliche **Beweis**, dass durch die Änderung **kein neues/anderes Problem** entstanden ist (Verifikation / Pilot / Vorher-Nachher).
- **Evaluierungs-Gate:** Nicht-triviale oder höher-Gefahr-Antworten werden **NICHT sofort** umgesetzt → Kandidaten erarbeiten, abwägen (für OBS beim **Drain**, für einen Defekt bei der Wahl der Maßnahme – dort mit Frist nach der [Reaktions-Tabelle](#KPR-reaktion); was bis dahin nicht zu schaffen ist, wird offene Maßnahme mit Termin), dann begründet committen. Trivial / niedrige Gefahr → sofort umsetzen + Einzeiler.
- **Vertrauens-/Ermüdungs-Multiplikator:** Der wahre Impact einer Agent-Auffälligkeit ist **größer als ihr lokaler Defekt** – jede Auffälligkeit erodiert zusätzlich das User-Vertrauen, was mehr manuelle Kontrolle und Ermüdung nach sich zieht (sich selbst verstärkender Kreis). Konsequenzen für die Kandidaten-Bewertung: (1) den Multiplikator zum lokalen Impact **hinzuzählen** – scheinbar „geringe" Auffälligkeiten summieren sich über diesen Kanal; (2) bei gleichem lokalem Impact schlägt der **strukturelle/mechanische Guard (Poka-Yoke)** den Wachsamkeits-Guard („der Agent passt besser auf" / „der User fängt es beim Mitlesen ab"), weil letzterer den Ermüdungskreis nicht bricht, sondern speist. Priorisierungs-Linse, kein Einzel-Fix.

---

<a id="KPR-drain"></a>
## Backlog-Abbau: kontinuierlicher Drain (nicht Retro)

Offene OBS (Status `NEU`) werden **kontinuierlich pro Session** abgebaut, **nicht** in der Retro. Grund: OBS-Verarbeitung ist *generatives Design* (Reibung → Kandidaten → lohnt-sich-Entscheidung), die Retro ist *diagnostisch* (Symptom → Muster → Root Cause). Design in den Diagnose-Container zu zwingen, lässt die Retro mit OBS-Themen volllaufen (OBS-S095-1).

**Trigger:** Der SessionStart-Hook schlägt jede Session einen Drain-Satz vor (un-vergessbar – Disziplin allein scheiterte). Orchestrator schlägt vor, User bestätigt/vertagt. Der Zustand ist **sichtbar** („N vorgeschlagen, Backlog bei M, davon K behandlungswürdig"), aber **ohne Strafscore** – OBS zählen nicht für den [Retro-Auslöser](#KPR-retro-trigger).

<a id="KPR-score"></a>
### Score und Behandlungswürdigkeit (S122)

**Score = Impact × Häufigkeit** – Gesamtschaden = Schaden je Vorfall × Zahl der Vorfälle. Die Werte sind nicht frei gewählt (mechanisch in `obs_parse.py`, `IMPACT`/`FREQ`):

| | gelegentlich (1) | häufig (2) | dauerhaft (4) |
|---|---|---|---|
| **GERING (0)** | 0 | 0 | 0 |
| **MITTEL (1)** | 1 | 2 | 4 |
| **HOCH (3)** | 3 | 6 | 12 |
| **KRITISCH (9)** | 9 | 18 | 36 |

**GERING = 0**, weil die [Impact-Rubrik](#KPR-impact-kategorien) GERING als „kein falsches Ergebnis, keine Ablaufabweichung, höchstens ein Umweg von Minuten" definiert – also *ohne* Qualitäts- oder Prozessfolge, nicht als „wenig". Was folgenlos ist, bleibt es auch gehäuft, und darf in einer Cluster-Summe nichts beitragen; fünf folgenlose Einträge sind zusammen immer noch folgenlos. Die Impact-Stufen springen um Faktor 3 (qualitativ verschieden, nicht linear), die Häufigkeit verdoppelt je Stufe. Eine naheliegende lineare Skala (1–4 × 1–3) scheitert daran, dass `GERING × dauerhaft` dann gleichauf mit `HOCH × gelegentlich` läge – ein folgenloses Dauerärgernis so schwer wie ein seltener schwerer Befund.

**Behandlungswürdig ab Score 2** = `MITTEL × häufig`: die kleinste Kombination, in der beide Dimensionen über der Bagatellstufe liegen. Darunter kostet die Einzelbehandlung mehr, als sie einbringt – solche Einträge verlassen den Pool über die Alters-Lane, nicht die Wert-Lane.

**Einheit = Cluster oder Einzeleintrag.** Einträge, die sich **in einem Zug miterledigen lassen** (Feld `- Zusammen-erledigen:`, Pflichtangabe bei der Erfassung), bilden über die transitive Hülle eine Einheit mit summiertem Score; sie wird gemeinsam priorisiert **und gemeinsam bearbeitet**. Maßstab ist **Bearbeitungs-Kolokation**, nicht Problem-Identität:

> *Wenn ich A bearbeite – liegt B dann ohnehin offen vor mir, und kostet es dadurch deutlich weniger?*

Typisch trifft das zu, wenn dieselben Artefakte in ähnlicher Weise berührt sind oder dieselbe Sache betroffen ist. **Nicht** gemeint sind: (a) zwei Einträge, die *dasselbe* Problem beschreiben – die gehören **konsolidiert** (s. unten), nicht geclustert; (b) eine **Vorfrage**, die vor dem anderen zu entscheiden wäre – eine Reihenfolge-Abhängigkeit macht nichts billiger; (c) bloße Themen-Ähnlichkeit ohne gemeinsames Artefakt.

Beim Aufgreifen ist die Zusammengehörigkeit am Volltext zu prüfen und ein nicht tragendes Mitglied herauszulösen (es behält seinen Einzel-Score) – die teure Beurteilung gehört in den Drain, nicht in die billige Erfassung. Kanten zu erledigten Einträgen bilden keine Einheit, bleiben aber als Kontext auffindbar: Ein neuer Eintrag am selben Artefakt sagt, dass die frühere Lösung dort unvollständig war.

*Reichweite:* Cluster entstehen vor allem im Rückstau. Bei gesundem Backlog sind verwandte Einträge selten gleichzeitig offen (der S122-Bestand trug genau einen echten Cluster, aus Einträgen über fünf Sessions hinweg) – das Cluster-Scoring ist daher überwiegend ein Altlast-Werkzeug, das `Zusammen-erledigen:`-Feld dagegen dauerhaft nützlich.

<a id="KPR-lanes-trigger"></a>
### Lanes und Trigger

**Wie viele pro Session:** Der Satz zeigt **alle** behandlungswürdigen Einheiten – ungedeckelt. Ein Deckel begrenzte nur den Vorschlag, nicht die Arbeit, und versteckte damit Behandlungswürdiges; für verdauliche Portionen sorgt der Skill, der wenige Einheiten auf einmal vorlegt. Die **Backlog-Größe steuert bewusst nichts**: Sie misst Menge, nicht Wert.

**Lanes des Drain-Satzes:**
- **Wert-Lane:** behandlungswürdige Einheiten nach Score (Hauptbudget).
- **Alters-Lane:** **alle** Einträge älter als `ALT_AB` = **15 Sessions** abzüglich `VORGRIFF` = **3**, sonst das älteste (1 Slot) – gezwungen zur Entscheidung → Anti-Starvation. Alter = aktuelle Session − Erfassungs-Session (aus der OBS-ID). Der Vollzugriff ist nötig, weil mehr als ein Eintrag pro Session nachaltert; ein Slot je Drain führte den Zufluss nicht ab. Der **Vorgriff** nimmt mit, was in den nächsten drei Sessions überaltern würde: Einträge werden in Schüben erfasst und überaltern in Schüben, ohne ihn lösten zwei Schübe in Folge-Sessions zwei Drains hintereinander aus. **`ALT_AB` steuert nicht den Durchsatz** – der entspricht im Gleichgewicht dem Zufluss, unabhängig von der Grenze – sondern den **stehenden Bestand** ≈ Zufluss × `ALT_AB` (S127–S157 kamen rund 2 Einträge je Session hinzu, gezählt über alle; was die Wert-Lane früher abführt, senkt den Bestand).
- **Wiedervorlage-Lane:** fällige geparkte Items (s. „Drei Ausgänge"), garantiert und außerhalb des Budgets. Dazu, ohne eigenen Auslöser, die Wiedervorlagen **im Fenster**: Ein laufender Drain prüft sie mit (s. „Drei Ausgänge").
*(Offene Fragen hingen bis S116 als vierte Lane hier mit dran; seit S117 sind sie ein eigenes Modul der Session-Agenda – s. unten.)*

**Trigger – wann beansprucht der Drain die Session?** Drei Lanes, drei Auslöser, ODER-verknüpft (`obs-drain.triggers()`):
1. **Wert:** Summe der **Top-5**-Einheiten ≥ **9**. Die Kappung bei 5 ist die gemessene Kapazität einer Drain-Session (S109…S121: 7/5/5/5/3/1/3): Was mehr wert ist, als eine Session abarbeiten kann, darf nicht mittriggern – sonst löst eine lange Liste Bagatellen dieselbe Summe aus wie ein schwerer Befund. Die **9** = `KRITISCH × gelegentlich`, der kleinste Einzelbefund, der eine Session allein rechtfertigt. Gedeckelt ist nur die Trigger-*Frage*, nicht der Satz.
2. **Alter:** ≥ **4** Einträge über `ALT_AB` (ohne Vorgriff – der erweitert nur den Satz eines Drains, der ohnehin läuft). Ohne eigenen Auslöser hinge die Alters-Lane am Wert-Trigger und käme genau dann nie zum Zug, wenn sie am nötigsten ist – wenn nur noch Bagatellen übrig sind.
3. **Wiedervorlage:** mindestens eine fällige Wiedervorlage (Fensterende erreicht). Sie ist zum Termin zugesagt; hinge sie an den beiden anderen Auslösern, erschiene sie nur, wenn der Drain ohnehin dran ist, und sonst bloß in der nachrangigen Kurzzeile der Agenda.

**Warum nicht die Backlog-Größe** (bis S121: `B ≥ 13`): Sie misst Menge statt Wert, und sie ist selbsterhaltend – jede Drain-Session erzeugt neue Einträge und hält B damit über der Schwelle. Zwischen S112 und S121 kam so zehn Sessions lang keine Feature-Arbeit mehr dran.

**Same-Artefakt-Kolokation:** Berührt ein anderes offenes OBS dieselbe Datei (Skript/Hook *oder* Skill/Doc), Mitnahme erwägen – spart Kontext-Laden, vermeidet Konflikt-Fixes über Sessions, bündelt teure Doc-QA. Verhältnis zu `Zusammen-erledigen:`: Beide fragen nach Bearbeitungs-Kolokation, auf verschiedenen Wegen – die Kolokation **mechanisch** (gleiche Datei, aus dem Text erkannt), als bloßer Hinweis; das Feld **beurteilt**, und es trägt auch über Dateigrenzen (dieselbe Sache in mehreren Dateien). Nur das Feld bildet die Einheit.

**Drei Ausgänge je Item:** umsetzen / **verwerfen** (mit Grund → Archiv) / **aufschieben** → `WIEDERVORLAGE S<ab>–S<bis>` oder kurz `WIEDERVORLAGE S<bis>` (mit Grund + **Pflicht-Termin**). Das Fenster sagt, ab wann die Behandlung frühestens Sinn hat (`ab`: die Voraussetzung kann erfüllt sein) und wann sie spätestens kommt (`bis`); ohne `ab` beginnt es `VORGRIFF` Sessions vor dem Termin. Geparkte Items fallen bis dahin aus dem Pool. **Im Fenster** erscheinen sie im Satz eines Drains, der ohnehin läuft, und werden geprüft: Voraussetzung erfüllt → behandeln; voraussichtlich auch zum Termin nicht → Termin realistisch neu setzen; sonst unverändert lassen. Zum Fensterende injiziert `obs-drain.py` sie als fällige Wiedervorlage, die selbst auslöst. Fehlt der Termin oder trägt ein Eintrag einen unbekannten Status, gilt er **sofort** als fällig – so kann ein geparktes Item nie still liegenbleiben (eine Warnung allein erreichte die Session-Agenda nicht, sie liest nur stdout). Für event-basierte Reaktivierung („wieder aktiv wenn X") zusätzlich eine Re-Trigger-Notiz; der Termin bleibt der verlässliche Backstop.

**Bias-Auslöschung (Relevanz wird zweimal beurteilt):** heiß bei der Erfassung (Bias *für* Aufnahme), kalt bei der Behandlung (Bias *zur* Abwertung) – entgegengesetzt, daher kalibrierter zusammen. Damit die kalte Abwertung nichts Wertvolles killt, wendet der Drain (Skill `draining-observations`, Schritt [„**Vorentscheidung**"](../../.claude/skills/draining-observations/SKILL.md#DRN-vorentscheidung)) den **Kalt-Abwertungs-Prüfsatz** an.

**Vorprägung (Anker-Bias, getrennt vom Obigen):** Schon genanntes Lösungswissen – vom User geäußerte Maßnahmen, vermutete Ursachen, Analogieschlüsse – wird nicht getilgt (Informationsverlust) und nicht in die Beobachtung gemischt, sondern steht im optionalen Feld `- Vorprägung:`. Es wird beim normalen `obs.py get` **nicht mitgelesen**, nur als Hinweis angekündigt; Abruf per `--vorprägung`, und zwar erst **nach** eigener Kandidatenbildung. Begründung (S115): Eine Verifikationspflicht *nach* dem Lesen kommt zu spät – wer den Volltext gesehen hat, ist geprägt, unabhängig davon, was die Regel danach fordert. Umgekehrt wäre stilles Verbergen so schädlich wie Tilgen, deshalb sind Hinweis im `get` und `+Vorprägung`-Marker im Drain-Satz Pflicht. Der Inhalt ist zudem **agentenformuliert** und daher beim Drain gegen das tatsächliche Ziel des Users zu verifizieren, nicht als Auftrag zu lesen – genau daran ist der S115-Drain zunächst gescheitert.

**Durchführung:** Skill `draining-observations` (guardrailed Discovery + Entscheidung).

**Aufgelöste Einträge** (Status `UMGESETZT` oder `VERWORFEN`) → nach `docs/kaizen/archive/observations_archive.md` verschieben, damit die Live-`observations.md` scannbar bleibt. Das übernimmt **mechanisch** `python3 -m prozesscode.obs-archive` (kein Hand-Cut/Paste); solange es aussteht, listet der Drain-Satz sie als **Hygiene-Reminder**.

<a id="KPR-rolle-retro"></a>
### Rolle in der Retro

Die Retro behandelt OBS nicht (das macht der Drain), berührt sie aber an zwei Stellen:
- **Behandlung gegenhalten:** Ein „begründet keine" an einem Defekt wird gegen OBS und LL zum
  selben Werkzeug oder Mechanismus gehalten (S156: „keine Abstürze" stand gegen eine vorhandene OBS
  mit zwei Abbrüchen). Verlinkte OBS findet die ID-gezielte Suche `Bezug: LL-<ID>`, auch im Archiv
  (`docs/kaizen/archive/observations_archive.md`).
- **Neu erfassen:** Was der Blick des Users oder die Analyse an Reibung zutage fördert, wird als OBS
  erfasst; entschieden wird darüber im Drain.

---

<a id="KPR-session-agenda"></a>
## Session-Agenda: was verlangt zum Session-Start eine Entscheidung?

Registriert sind **fünf** SessionStart-Hooks, je einer pro Injektionsblock:
`python3 -m prozesscode.session-agenda --block <name>` (Blöcke: `verhalten`, `doku`,
`kommunikation`, `bash-allowlist`, `agenda`; Module innerhalb der Agenda: `--list`, einzeln
abrufen: `--only <name>`). Ziel ist **Fokus**, nicht Tokensparen – ein Session-Start mit
mehreren konkurrierenden Aufträgen zeigt in keine Richtung.

<a id="KPR-injektions-cap"></a>
### Warum fünf Hooks und nicht einer

Claude Code verwirft Hook-stdout oberhalb von **10.000 UTF-16 code units kommentarlos**: Der
Text wandert in eine Datei, injiziert wird eine 2.000er-Vorschau, der Hook bekommt Exit 0 und
kein Signal. Bis S128 lief alles in *einem* Block mit 23.123 units – die Agenda stand am Ende
und kam damit **in keiner Session an**, 27 Sessions lang unbemerkt. Der Cap gilt **pro
registriertem Command**, deshalb die Aufteilung. Er ist undokumentiert und nicht konfigurierbar
(anthropics/claude-code#84021, #51537).

Drei Konsequenzen, die beim Ändern zu beachten sind:

- **Reihenfolge gibt es nicht.** Hooks eines Events laufen parallel und treffen gemischt ein.
  Jeder Block nennt sich selbst; wer aus der Position schließt, schließt falsch.
- **Wer einen Block ergänzt, muss `settings.json` mitziehen.** Ein Block ohne Registrierung
  wird nie injiziert. Der Test `test_settings_registriert_genau_die_definierten_bloecke` hält
  beide Seiten zusammen.
- **Der Guard misst in UTF-16 units, nicht in Bytes oder Zeichen.** `BUDGET` (8.000) liegt
  unter `CAP` (10.000), damit Wachstum auffällt, solange noch Luft ist. Wächst eine
  Injektionsquelle wie `principles.md`, läuft die Werkzeug-Suite mit und meldet es.

<a id="KPR-agenda-aufbau"></a>
### Aufbau der Agenda

Die **Agenda** selbst ist einer dieser fünf Blöcke und enthält zusammenhängend:

1. **Zustand** – Phase, Story, nächster Lauf; dazu Arbeitsbaum und die letzten drei Commits.
   Wenige Zeilen, ohne Titel und ohne Kurzfassung.
2. **Nächste Aufgabe** – genau *eine*, nach der Rangfolge unten. Ihr Text ist **buchstäblich**
   die Ausgabe von `--only <name>` für dieses Modul; keine zusammenfassende Kopfzeile davor,
   die den Inhalt darunter doppelte. Umgekehrt heißt das: Jeder Modulinhalt muss ohne
   Rahmenzeile sagen, worum es geht und was zu tun ist.
3. **Befunde** – was die Auffangnetze (`anker-defekt`, `ordinale`, `commit-hook`) melden, voll
   und unter eigenem Label. Ein Befund heißt, dass eine Prüfung umgangen wurde oder aus ist –
   die Edit-/Write-Hooks hätten ihn verhindern sollen. Er beansprucht den Aufgaben-Slot nicht,
   aber der Agent nennt ihn zu Beginn selbst (was, wo, auf welchem Weg) und fragt, ob wir ihm
   jetzt nachgehen. Als Einzeiler bliebe er liegen, bis der User ihn bemerkt.
4. **Vorlagen** – fällige offene Fragen und fällig gewordene technische Schuld, voll und unter
   eigenem Label. Sie verlangen eine Entscheidung des Users, keinen Arbeitstag: Der Agent legt
   sie zu Beginn vor (bei Schuld: jetzt angehen, als Priorität eintragen oder den Anker
   verschieben) und entscheidet nicht selbst.
5. **Danach fällig** – je Aufgaben-Kandidat, der fällig ist, aber hinter der gewählten Aufgabe
   wartet, eine Zeile **mit seinem Messwert**. Ein verdrängter Kandidat darf nie verschwinden:
   Man kann nicht anfordern, wovon man nicht weiß, dass es existiert, und der User übersteuert
   regelmäßig. Der Rang steht im **Label** des Abschnitts („Danach fällig – … nicht Gegenstand
   dieser Session, außer der User sagt es an"), nicht in der Trennerform: Trenner markieren die
   *Grenze* (ohne den unteren liefe der Abschnitt optisch in der Aufgabe weiter), Labels den
   *Rang*. Ein neutrales Label wie „Ebenfalls offen" las sich dagegen gleichrangig zur Aufgabe.

Nicht in der Agenda steht der **Stand** vor den Auslösern (`Retro-Auslöser: 11/15 Defekte`,
`Backlog 29 drainbar`, Szenarien ohne Lauf): Er ist kein Auftrag, und der Agent holt ihn bei
Bedarf per `--only <name>`. Der User sieht ihn im Band der Mod `naechste-aufgabe`, dort in
derselben Reihenfolge wie hier und als letzte Zeile.

**Rangfolge** (hier kanonisch, mechanisch in der `MODULE`-Liste des Scripts):

| Rang | Modul | Beansprucht, wenn |
|------|-------|-------------------|
| 1 | `retro` | 15 Defekte (frühestens nach 5 Sessions) oder 15 Sessions seit der letzten Retro ([Retro-Auslöser](#KPR-retro-trigger)) |
| 2 | `abhaengigkeiten` | kein Commit des laufenden Monats trägt `Dependency-Check: JJJJ-MM` ([Ablauf](../process/dev-workflow.md#DEV-abhaengigkeiten-durchsicht)) |
| 3 | `obs-drain` | `triggers()` erfüllt – Top-5-Score ≥ 9 oder ≥ 4 Einträge über 15 Sessions alt |
| 4 | `priorities` | ein AGENT_MEMORY-Punkt steht an: `Fällig: jetzt` oder sein Anker ist eingetreten (Session, Phase … erreicht) |
| 5 | `next-run` | es gibt einen fälligen Lauf (Phase erreicht, Vorgänger erledigt) |

`abhaengigkeiten` steht vor dem Drain, weil die Verdrängung asymmetrisch ist: Erledigt
verschwindet die Durchsicht für den Monat, verdrängt den Drain also höchstens bis dahin – der Drain
dagegen hängt an einer Backlog-Schwelle und könnte sie beliebig lange verdrängen.

`open-questions`, `td-due` und `ungeclusterte-szenarien` beanspruchen **nie** – sie verlangen eine
Entscheidung, keinen Arbeitstag; als Aufgabe verdrängte eine 34 Sessions alte Frage eine
laufende Story.

**Fällige offene Fragen gehen zusätzlich direkt an den User.** Alle Agenda-Blöcke landen im
Agenten-Kontext; ob ein Block, dessen Zweck die Weitergabe ist, beim User ankommt, hinge sonst
allein an der Disziplin des Agenten – in S117 real durchgerutscht. `prozesscode/user-message.py`
läuft deshalb als eigener SessionStart-Hook: Der User sieht die Fragen im Terminal, der Agent
bekommt sie nicht. Die Zeile nennt ID, Titel und den Abrufbefehl – sie ersetzt die Vorlage
nicht, sie macht ihr Ausbleiben bemerkbar. Nur die offenen Fragen: Eine Zeile, die bei jedem
Start erscheint, bedeutet nichts mehr. Mechanik und die Warnung vor der irreführenden Hook-Doku
stehen im Docstring des Moduls.

**`priorities` zeigt nur den obersten Punkt voll**, den Rest als Titel + Fälligkeit mit Zeiger
auf `AGENT_MEMORY.md`. Die Liste ist ein Terminplan, kein Auftrag: Neun Punkte im Volltext, oft
mehrere davon anstehend, wären wieder genau die konkurrierenden Aufträge, gegen
die die Rangfolge gebaut ist. Voll gezeigt wird der erste anstehende Punkt samt Grund, weil er
der Auslöser ist; ohne einen solchen (Übersteuerungs-Pfad `--only priorities`) der erste überhaupt.

**Warum ein eingetretener Anker zählt und nicht nur `jetzt`:** Ein Punkt, der nur in der Kurzform
steht, wird nie zur Aufgabe – ein erreichter Termin wie `S167` läge sonst beliebig lange still.
Hinter den Rängen davor wartet er trotzdem. Gelesen wird der Anker mit derselben Logik wie bei TD-Einträgen
(`td_anchors.faellig_gruende`); ein unlesbarer Anker steht ebenfalls an, damit er auffällt.

**Warum `next-run` über alle Feature-Dateien auflöst und trotzdem nichts Zurückgestelltes
behauptet:** Beide naheliegenden Zuschnitte sind falsch. Ohne Filter meldete die Agenda
querschnittliche Szenarien als offene Läufe, obwohl ihre Feature-Datei den Scope ausdrücklich
zurückstellt – eine behauptete Arbeit. Mit Story-Filter fielen sie ganz heraus und wurden nie
vorgelegt – eine behauptete Vollständigkeit. Den Schnitt macht deshalb nicht die Story, sondern
die **Phase**: Jeder Lauf trägt eine, und beansprucht wird nur, was das Projekt erreicht hat.
Die Story bleibt Sortierkriterium (sie kommt zuerst, damit eine Story am Stück gebaut wird),
nicht Filter. Szenarien ohne Lauf-Clustering meldet `ungeclusterte-szenarien` – als das, was sie
sind: eingeplant, aber ungeclustert. Es schneidet wie der Resolver nach erreichter Phase; ein
Szenario einer späteren Phase erschiene sonst als anstehende Arbeit.

**Warum der Drain nicht an der Backlog-Größe hängt:** s. [„Lanes und Trigger"](#KPR-lanes-trigger) oben.

**Keine Extremschwellen** (etwa „sehr volles Backlog schlägt fällige Retro"): nicht
kalibrierbar – in S116 zeigten Backlog-Rückgang und der Stand des Retro-Auslösers gleichzeitig auf die
Retro, die Erklärungen sind konfundiert. Eine falsch gesetzte Schwelle kostet dasselbe wie keine
(eine formlose Übersteuerung), zusätzlich aber Pflege. Der User übersteuert informiert – die
Messwerte stehen in den Stubs.

**Ausfallverhalten:** Jedes Modul scheitert einzeln und sichtbar (Warnzeile mit Einzelabruf);
die Agenda läuft weiter. Ein Totalausfall wäre von „nichts zu tun" ununterscheidbar.

---

<a id="KPR-eintrag-format"></a>
## Eintrag-Format (lessons_learned.md)

**Format-Skeleton und Feldwerte stehen kanonisch im Header von `docs/kaizen/lessons_learned.md`** (dort, wo Einträge geschrieben werden) – hier nicht duplizieren. Was ein Eintrag festhält, folgt aus den Abschnitten oben (Stufe, Tätigkeit und Fehlgriff, Ursache, Behandlung). Dieser Abschnitt ergänzt nur die Prozess-Regeln zu IDs/Quelle:

**ID für neue LL-Einträge:** `LL-S<NNN>-<n>` (3-stellige Session-Nummer, laufende Nummer innerhalb der Session), direkt am Anfang des Titels: `- **LL-S158-1 – Kurztitel**`. Ältere Einträge tragen davor noch die Tags Impact, Kategorie und Kontext; die Werkzeuge lesen beide Formen.

<a id="KPR-bruch-altformat"></a>
**Bewusster Bruch bei S156:** Einträge im alten Format werden nicht nachträglich
eingestuft; Gruppen und Kennzahlen der Retro beginnen mit S156, `retro_report` nennt ältere Perioden
nur als „altes Format". Nachtragen hieße nicht nur Felder vergeben: Erfasst wurde damals etwas
anderes (auch Umwege und Abweichungen ohne Schaden – in S148–S155 5 von 25 Einträgen), ein Verlauf über
den Bruch zeigte vor allem die geänderte Erfassung. Die Handeinstufung S133–S155 bleibt zum
Nachschlagen in `docs/kaizen/archive/einstufung_s133_bis_s155.md`.

**Quelle-Markierung:** Pflicht-Zeile `Quelle: User | Subagent | Orchestrator` – Herkunft des Eintrags (KEINE Session – die steckt in der ID); `Subagent`/`Orchestrator` machen die Feedback-Quelle beobachtbar (z.B. ob Schicht-Implementer-Feedback ankommt). `Quelle` meint den Melder; wer den Fehler **fand**, steht in `Gefunden durch` ([Reichweite](#KPR-reichweite)).

**Behandlung beim Erfassen, nicht in der Retro:** Rückfall-Vermerk und neue Maßnahme stehen in
`countermeasures.md`, bevor der Eintrag geschrieben ist ([Reaktion auf einen Defekt](#KPR-reaktion));
der Eintrag nennt sie unter `Behandelt:`. Die Retro prüft nur noch, ob das geschah.

**Keine retroaktiven IDs:** Bestands-Einträge bekommen NICHT nachträglich IDs (bewusste Entscheidung).

---

<a id="KPR-impact-kategorien"></a>
## Impact-Skala für Beobachtungen: Schaden je Vorfall

Die Skala bemisst bei einer Beobachtung (OBS) den Schaden, den **ein** Vorfall erwartbar anrichtet;
mit der Häufigkeit ergibt sie den [Score](#KPR-score). Sie stammt aus der früheren LL-Rubrik und
bewertet deshalb auch Defekt-Risiken – der Drain muss Verschwendung und Defekt-Risiko in einer
Einheit gegeneinander priorisieren. Defekte selbst stuft die [Reichweite](#KPR-reichweite) ein,
nicht diese Skala.

Bemessen wird, was ein Vorfall tatsächlich anrichtet – nicht, was schlimmstenfalls passieren könnte.

**Falsches Ergebnis** heißt inhaltlich falsch: eine falsche Aussage, fehlerhafter Code oder Test, ein
widersprüchlicher Text. Unnötige, aber korrekte Arbeit ist kein falsches Ergebnis, sondern ein Umweg.

**Vorgesehene Prüfung** ist die erste Prüfung, deren Zweck genau diese Art Fehler ist. Fängt erst
eine spätere Prüfung den Fehler, ist er an der vorgesehenen vorbeigekommen.

| Impact | Schaden eines Vorfalls |
|---------|-----------|
| **KRITISCH** | reicht über die Session hinaus: Nacharbeit über mehr als eine Session, oder ein falsches Ergebnis wird in späteren Sessions weiterverwendet. |
| **HOCH** | Ein falsches Ergebnis wird umgesetzt, committet oder einer Entscheidung zugrunde gelegt, ohne dass die vorgesehene Prüfung es fängt – gleich, wer es danach findet. |
| **MITTEL** | Ein falsches Ergebnis wird gefangen, bevor es umgesetzt, committet oder einer Entscheidung zugrunde gelegt wird – durch die vorgesehene Prüfung, die eigene Kontrolle oder die Durchsicht des Users bei einer Vorlage. Ebenso: eine Abweichung vom vorgesehenen Ablauf ohne falsches Ergebnis, oder ein Umweg, der deutlich mehr als Minuten kostet. |
| **GERING** | Kein falsches Ergebnis, keine Ablaufabweichung; ein Umweg von Minuten. |

<a id="KPR-impact-warum"></a>
### Warum die Rubrik so knapp ist (S155)

Herleitung aus der Zeit, als die Skala auch Defekte einstufte; die Drift war Anlass für den
[Schnitt nach Art des Schadens](#KPR-schnitt). Die Lehre zur Rubrik-Arbeit gilt für jede Skala hier.

**Drift.** Die Vorgängerin bemaß die Fehlerklasse „falls unbemerkt" und kannte nur eine Gegenfrage
nach oben. Retros stuften daraufhin 37 von 113 niedrig erfassten Einträgen hoch und einen herab; der
HOCH-Anteil stieg von 6 % (S085–094) auf 75–91 % (ab S140), GERING kam ab S107 nicht mehr vor – die
Stufe unterschied nichts mehr (geprüft: Git-Historie von `lessons_learned.md` und Archiv, S155).

**Erst ausgebaut, dann zurückgebaut.** Der erste Reparaturversuch fügte nach jeder Bewerterrunde
Regeln für die gemeldeten Unklarheiten hinzu (305 → 724 Wörter); jede Runde meldete neue. Die Ursache
lag im Auftrag – er fragte nach Unklarheiten und bekam sie –, nicht in der Rubrik. Die jetzige
Fassung entstand umgekehrt: minimal beginnen, eine Regel nur aufnehmen, wenn mehrere Einträge
**echte** Uneinigkeit zeigen, und am Zweck der Stufen messen (heute der OBS-Score; damals auch
Retro-Takt, Maßnahmen-Pflicht und Muster-Abgleich), nicht an der Einigkeit allein.

**Belegt** an 137 blind gestellten Einträgen (S085–S144, geschichtet in Entwicklungs-, Test- und
Reserveset), bewertet von Opus – dem Modell, das in der Praxis einstuft:
- Übereinstimmung (Krippendorffs α, ordinal): 0,90 auf dem Entwicklungs-, 0,91 auf dem zurückgehaltenen
  Testset – kein Abfall, also nicht auf die Entwicklungsfälle zugeschnitten. Mit sichtbarem Ist-Tag und
  als Retro-Sanity-Check gerahmt vergaben die Bewerter nicht mehr HOCH als blind.
- Die Regel „Vorgesehene Prüfung" kam als einzige nachträglich hinzu (mehrere Einträge uneinig, ob eine
  spätere Prüfung als Fang zählt). Gegenprobe ohne sie: α 0,74 statt 0,875 bei der Neubewertung
  S133–S154, 0,84 statt 0,86 auf dem Reserveset – sie bleibt.
- Verteilung: HOCH 26 % statt 46 % (Entwicklungs- und Testset), bei S133–S154 33 % statt 77 %;
  KRITISCH tragen nur Fälle, die tatsächlich über Sessions wirkten. Einträge S133–S154 sind danach neu
  eingestuft (32 von 57 geändert).

Zwei Läufe desselben Modells stimmen fast immer überein – hohe Einigkeit allein belegt deshalb nicht,
dass eine Fassung trifft. Ein schwächeres Modell (Sonnet) wich deutlich stärker ab; es stuft in der
Praxis nicht ein und zählt nicht.

**Konsequenz für Änderungen:** Eine neue Regel braucht mehrere Einträge mit echter Uneinigkeit
unter der geltenden Fassung, nicht eine gemeldete Unklarheit. Bewerter-Aufträge fragen nur nach
Stufe und Begründung – nie nach Unklarheiten oder Verbesserungen, sonst liefern sie welche.

---

<a id="KPR-wohin"></a>
## Wann gehört etwas wohin?

| Ziel | Kriterium |
|------|-----------|
| `lessons_learned.md` | Jeder **Defekt** – ein falsches Ergebnis ([Schnitt](#KPR-schnitt)), immer |
| `observations.md` | Jeder **Umweg und jede Reibung**, eingetreten oder absehbar, und eine Abweichung ohne Schaden, die das System zuließ. Defekt mit Umweg daneben → beide Dateien, per `Bezug:` verlinkt |
| `principles.md` | Verhaltensregel die in jeder Session gilt; zu querschnittlich für eine Guideline/Skill |
| `countermeasures.md` | Eine Maßnahme mit Wirkung über den Einzelfall hinaus – beim Auftreten eines Defekts nach der [Reaktions-Tabelle](#KPR-reaktion) oder aus dem Quer-Blick der Retro; dazu jeder Rückfall, sofort an der betroffenen Maßnahme |
| Guideline / Skill | Das Problem liegt an einem fehlenden oder falschen Schritt in einem konkreten Arbeitsablauf. Ob es dafür eine Anweisung braucht und wie weit sie reicht: [Wahl der Maßnahme](#KPR-massnahme). (Meist wird zusätzlich ein `countermeasures.md`-Eintrag angelegt, der auf diese Änderung verweist.) |

**OBS-Antworten durch dieselbe Gewichtsfrage:** Wird für ein OBS eine Antwort beschlossen, gilt dieselbe [Gewichtsfrage](#KPR-massnahme-gewicht) wie für einen Defekt:
- *Stehende, verifizierbare* Änderung (wiederkehrende Klasse, dauerhafte Leitplanke) → **CM** anlegen; das OBS schließt mit `Bezug: → CM-…` und Status `UMGESETZT`.
- *Einmal-Änderung ohne Tracking* → inline als `Maßnahme:` im OBS festgehalten, Status `UMGESETZT` (keine CM – sie wäre sofort obsolet).

**principles.md ⇄ countermeasures.md:** Ein Prinzip in `principles.md` ist die **Fließtext-Leitplanke** (wird jede Session geladen, keine Tags). Jedes Prinzip hat **zusätzlich** einen Tracking-Eintrag in `countermeasures.md` mit Status – nur dort lassen sich Rückfälle vermerken, und nur so bleibt es **evaluierbar** (BEWÄHRT/Rückfall). Die CM-Maßnahme verweist aufs Prinzip („Regel in principles.md dokumentiert"). BEWÄHRT-CMs bleiben in der Datei (Abschnitt „Bewährte Maßnahmen", Regressionserkennung). Konsequenz: Ein neu angelegtes Prinzip **immer** mit einem CM-Eintrag spiegeln – sonst ist es nicht bewertbar.

**Messwerkzeug bei CM-Definition (gilt für alle Maßnahmen):** Beim Festlegen einer Maßnahme zugleich bestimmen, **woran** ihre Wirksamkeit später beurteilt wird (sonst lässt sich BEWÄHRT/Rückfall nie belegen). Default-Kanal: lessons_learned + Session-Dateien – reicht für **selbst-berichtbare** Probleme. Adressiert die Maßnahme ein Verhalten, das der Agent **nicht** selbst als Problem loggt (z.B. Bash-Permission), muss schon jetzt eine **harte Datenquelle** benannt oder geschaffen werden (z.B. ein Log). Der Check ist leichtgewichtig: Default genügt meistens; nur die Lücke „nicht selbst-berichtet" erzwingt eine explizite Datenquelle.

---

<a id="KPR-retro-trigger"></a>
## Retro-Auslöser

**Regel:** Retro nach **15 Defekten**, frühestens aber **5 Sessions** nach der letzten Retro – oder
spätestens nach **15 Sessions**, je nachdem, was zuerst eintritt. Ein Defekt ist ein Eintrag in `lessons_learned.md`; Umwege zählen
nicht mit. Datenbasis einer Retro: von jetzt rückwärts, bis die Regel ausgelöst hätte. Ist eine
Schwelle erreicht, beginnt die nächste Session mit einer Retro (Skill `kaizen`); ob der Takt passt,
prüft jede Retro ([Takt der Retro](../../.claude/skills/kaizen/SKILL.md#KZN-takt)).

**Jeder Defekt zählt gleich.** Die Dringlichkeit eines Defekts steuert die
[Reaktions-Tabelle](#KPR-reaktion), nicht der Retro-Takt. Die Retro prüft, was ad hoc schiefging,
und das wächst mit der Zahl der Defekte, kaum mit ihrer Stufe.

**Warum eine Mindestzahl an Sessions:** Die Defekt-Schwelle ist auf rund 2 Defekte je Session
geeicht (siehe die Werte unten: Retro alle 5–9 Sessions). Wie viele Defekte je Session anfallen,
hängt aber auch daran, wie dicht erfasst wird: Unter der früheren Regel „Jeder Defekt wird
erfasst" waren es 6 je Session (S156–S159), der Zuwachs lag ganz bei dem, was die eigene Kette fand; die Funde des Users
blieben bei rund 0,75 je Session (Retro S160, aus der Einstufung abgeleitet). Die Retro kam so nach
vier Sessions, und keiner ihrer Beschlüsse hätte unter Warten gelitten. Die Mindestzahl hält den
gemeinten Abstand, ohne die Defekt-Schwelle an eine Erfassungsdichte zu binden: Bei 2 je Session
greift sie nicht. Der Wert 5 ist der untere Rand des bisherigen Abstands, nicht gemessen; jede Retro
prüft ihn über ihren Takt-Befund.

**Warum eine Obergrenze in Sessions:** Ohne sie fände bei seltenen Defekten – also gerade wenn es
gut läuft – nie ein Check statt. Vorbild ist das Fehlerbudget aus SRE (geprüft: SRE-Workbook
*Error Budget Policy*).

**Werte, nachgespielt** über S064–S157 (Defekte S133–S155 aus der Einstufung, davor LL-Anzahl ×
0,79 – abgeleitet):
- Seit S127 (rund 2 Defekte je Session) lösen immer die Defekte aus, alle 5–9 Sessions; die
  Einheit der Obergrenze ändert keinen Termin.
- Eine Obergrenze von 10 Sessions hätte in S101–S126 auch bei normaler Rate ausgelöst (nach S103,
  S113, S123); 15 greift nur bei seltenen Defekten (S064–S100: nach S078 und S093), 20 einmal.
- Eine Defekt-Schwelle von 10/12/15/20 ergibt 13/11/9/7 Retros, im Median 6/7/9/13 Sessions
  Abstand; tatsächlich lagen 4–12 Sessions zwischen den Retros, zuletzt 4–7.

**Einheit Session – nach Plausibilität, nicht gemessen.** Die Obergrenze misst kein
Fehlerpotential, sondern die Arbeitsmenge, die einen Check lohnend macht. Session ist die
einfachste und für den User vorhersehbarste Einheit, hängt aber an der Zerlegung der Arbeit
(Sessions sind unterschiedlich groß). Zeilen und Tool-Aufrufe je Session gibt es erst ab S127,
also nicht für die Zeiträume, in denen die Obergrenze gegriffen hätte. Seitdem blieben die Zeilen
je Session stabil (1.400–2.750 je Periode); die Tool-Aufrufe stiegen in drei Monaten auf das
2,7-Fache, gewertet als geänderte Arbeitsweise (mehr Subagenten-Arbeit), nicht als mehr
prüfenswerte Arbeit (ungeprüft). In Kalenderzeit sind 15 Sessions je nach Tempo rund 4½ bis 6½
Wochen (gerechnet). Wert und Einheit der Obergrenze bleiben ungeprüft, bis sie einmal auslöst.

**Gezählt** von [`retro_ausloeser.py`](#KPR-ausloeser-script); die Session-Agenda zeigt den Befund
an jedem Session-Start.

---

<a id="KPR-scripts"></a>
## Scripts

<a id="KPR-ausloeser-script"></a>
### retro_ausloeser.py
Läuft an jedem Session-Start (Modul `retro` der [Session-Agenda](#KPR-agenda-aufbau)) und auf
Abruf. Zählt die Einträge der aktuellen `lessons_learned.md` und die abgeschlossenen Sessions
(Git-Trailer `Session-Ende: N`) nach dem Ende der jüngsten archivierten Periode
(`session_<X>_to_<Y>.md` → nach Y). Sessions zählt Git, nicht die Datei: Eine Session ohne Defekt
hat dort keine Überschrift.
Output: eine Zeile, z. B. `Retro-Auslöser: 4/15 Defekte, 2/15 Sessions  [OK]`; sind die Defekte
erreicht, der Mindestabstand aber nicht, steht statt `[OK]` `[WARTET: frühestens nach 5 Sessions]`.

<a id="KPR-retro-report-script"></a>
### retro_report.py
Läuft zu Beginn jeder Retro (im `kaizen`-Skill).
Input: aktuelle `lessons_learned.md`, `countermeasures.md`, die jüngsten Retro-Archivdateien in
`docs/kaizen/archive/` (vorige Perioden des Fensters; ihre Namen auch für die Eskalation).
Output: die Gruppen im Fenster ab zwei Fällen je Tätigkeit, Fehlgriff, Zelle Tätigkeit × Fehlgriff,
Ursache und Ursache-Anker, mit IDs; Einträge ohne diese Felder je Periode gesondert; Stufe × Gefunden
durch über das Fenster, die [Leitkennzahl](#KPR-reichweite) je Periode; Kennzahlen je Periode (Defekte
je Session mit Intervall, Latenz, Umfang aus Git; `--verlauf` über alle Archivperioden); AKTIV ohne
Wirksamkeitskriterium; eskalierte Maßnahmen.
Details: Kommentar-Header in `prozesscode/retro_report.py`.

---

<a id="KPR-archivierung"></a>
## Archivierung (nach Retro)

Die aktuelle `lessons_learned.md` wird nach `docs/kaizen/archive/` verschoben.
Ablauf: Skill `kaizen`, [lessons_learned.md archivieren](../../.claude/skills/kaizen/SKILL.md#KZN-archivieren).
Damit beginnen beide Zählungen des [Auslösers](#KPR-retro-trigger) neu: Die Defekte stehen nur in
der aktuellen Datei, die Sessions zählen ab dem Ende der archivierten Periode. Archiviert wird
deshalb nach jeder Retro, auch ohne Eintrag.

---

<a id="KPR-offene-massnahmen"></a>
## Umsetzung offener Maßnahmen

**Sichtbarkeit:** Eine Countermeasure entsteht beim Auftreten eines Defekts ([Reaktion](#KPR-reaktion)) oder aus dem Quer-Blick der Retro – sie ist der Tracking-Anker (Status, Wirksamkeitskriterium, Rückfall-Vermerke). Offen ist sie, wenn ihre Umsetzung nicht in derselben Session fertig wird; die Frage ist dann, wo die **Umsetzung** wieder vorgelegt wird.

**Default: die Maßnahme dort definieren, wo sie entsteht.** Das Abwägen der Kandidaten gehört in die [Wahl der Maßnahme](#KPR-massnahme) – nicht in den Drain. Ist sie definiert (konkreter nächster Schritt + überprüfbares Done-Kriterium), bekommt sie einen Punkt unter „Nächste Prioritäten" in `docs/AGENT_MEMORY.md`, als **Kurzzusammenfassung mit Verweis** auf `countermeasures.md` – keine Kopie, das Dokument wird bei jedem Session-Start vollständig injiziert.

**Ausnahme, begründungspflichtig:** Steht nicht die Umsetzung aus, sondern die **Antwort selbst** – es gibt mehrere ernsthafte Kandidaten, deren Abwägung eigene Recherche braucht –, bleibt die CM auf OFFEN und die Ausgestaltung geht als Eintrag in `docs/kaizen/observations.md` (mit `Bezug:` auf die CM) in den Drain. Der Grund ist im CM-Eintrag zu notieren; „ist noch nicht definiert" allein zählt nicht, sonst wird die Ausnahme zum bequemen Standardweg. Ebenso wenig zählen mehrere Kandidaten, die sich ohne Recherche abwägen lassen: Sie werden dem User mit Empfehlung vorgelegt und jetzt entschieden. **Preis dieser Route bewusst mitdenken:** Der Drain ist ratenbegrenzt und nach Impact × Häufigkeit priorisiert – ein Eintrag kann dort viele Sessions liegen. Für einen Defekt, dessen Maßnahme laut [Reaktions-Tabelle](#KPR-reaktion) bis Session-Ende oder vor dem Weiterarbeiten stehen muss, ist das in aller Regel zu langsam.

**Nicht** nach `AGENT_MEMORY.md` gehört eine unfertige Maßnahme: Die Datei hat außer der Injektion **keinen** Wiedervorlage-Mechanismus, ein Punkt ohne nächsten Schritt belastet dort nur die Prioritätenliste – das verwechselt Sichtbarkeit mit Wiedervorlage. (Diese Unterscheidung fehlte bis S116; die Regel stammt aus der Zeit vor dem kontinuierlichen Drain und kannte nur einen Ablageort.)

Falls inhaltlich zutreffend zusätzlich als technische Schuld (`docs/tech-debt.md`) oder offene Frage (`docs/open-questions.md`). Ablauf: `kaizen`-Skill, Schritt [„Änderungen umsetzen"](../../.claude/skills/kaizen/SKILL.md#KZN-aenderungen-umsetzen).

**Eskalation:** Eine Maßnahme die nach 2 Retros noch OFFEN ist, wird in der nächsten Retro als ESKALIERT präsentiert – im Skill-Schritt [„Findings präsentieren & Freigabe einholen"](../../.claude/skills/kaizen/SKILL.md#KZN-findings-praesentieren), Template-Abschnitt „Eskalierte Maßnahmen" (gespeist aus dem Abschnitt „Eskalierte Maßnahmen" des `retro_report.py`-Outputs). Der User entscheidet dann: Umsetzung priorisieren oder bewusst verwerfen (Begründung in der Maßnahme notieren).

---

<a id="KPR-bewaehrt"></a>
## BEWÄHRT-Kriterium für Countermeasures

Eine Maßnahme gilt als BEWÄHRT wenn:
- Die relevante Situation nach Einführung der Maßnahme mindestens 3× aufgetreten ist
- Kein Rückfall beobachtet wurde
- "Aufgetreten" = die Art der Arbeit, bei der das Problem hätte entstehen können, hat stattgefunden

Nachweis: Die Commit-Nachrichten der Sessions lesen (`git log --grep='^Session-Ende: '`, bei Bedarf `--stat`) und beurteilen, ob die relevante Arbeit stattfand.

> **Harte Daten bei nicht-selbstberichteten Verhaltensweisen:** Adressiert die Maßnahme ein Agenten-Verhalten, das der Agent **nicht selbst** als Problem in lessons_learned einträgt (z.B. Bash-Permission-Verstöße, abgelehnte Befehle), ist „keine neuen lessons_learned dazu" **kein** Beleg für BEWÄHRT (der Agent sieht es nicht als Problem). Stattdessen die primäre Datenquelle auswerten (z.B. `.claude/tmp/denied-commands.log`). Fehlt diese, ist **keine verlässliche/belastbare Aussage** möglich – dann den User fragen, ob ihm das Verhalten aufgefallen ist und wie mit dem Punkt weiter verfahren werden soll.

<a id="KPR-wirksamkeitskriterium"></a>
### Ohne Wirksamkeitskriterium kein AKTIV

Jede AKTIV-Maßnahme trägt ein Feld `**Wirksamkeit prüfen:**`, das drei Dinge nennt: **bei welcher
Art von Arbeit** die Situation auftritt (so wird „3× aufgetreten" zählbar), **welche Quelle** es
zeigt (Commit-Nachricht, Log, Script-Lauf) und **was als Rückfall zählt**. Eine Maßnahme, für die
sich das nicht formulieren lässt, ist entweder strukturell erledigt (→ BEWÄHRT, wenn ein Mechanismus
das Problem unmöglich macht und sein Bruchtest belegt ist) oder ohne Gegenstand (→ OBSOLET).

Grund: Als diese Regel entstand, trugen 17 von 32 AKTIV-Maßnahmen kein solches Feld (14, wenn
man frei formulierte Sätze wie „BEWÄHRT erst, wenn …" mitzählt), überwiegend die ältesten.
Jede Retro schrieb „keine neue Evidenz, unverändert" – nicht, weil sie nicht wirkten, sondern weil
sich gar nicht feststellen ließ, ob sie es tun. AKTIV unterschied dadurch eine wirksame, eine
unwirksame und eine nie geprüfte Maßnahme nicht mehr. `retro_report.py` listet AKTIV-Einträge ohne
das Feld, damit eine Lücke nicht erst bei der nächsten Sichtung auffällt.

<a id="KPR-rueckfall"></a>
### Rückfall: verschärfen oder begründet beibehalten

Ein Rückfall ist ein Beleg, dass die Maßnahme in ihrer jetzigen Form nicht trägt. Vermerkt wird er
beim Auftreten ([Reaktion auf einen Defekt](#KPR-reaktion)); die Reaktion darauf ist eine von zwei,
und die Retro nennt sie ausdrücklich, sofern sie nicht schon beim Auftreten fiel:

- **Verschärfen** – die Maßnahme ändert sich (neuer Skill-Schritt, Mechanismus, Pflichtfeld), mit
  Bezug auf den Rückfall, nach der [Wahl der Maßnahme](#KPR-massnahme). Fällt sie nach einem
  Formwechsel wieder zurück, liegt der nächste Schritt eine Stufe höher: Anweisung → belegte Prüfung
  mit Gegenprüfung → Mechanismus.
- **Begründet beibehalten** – die Retro hält fest, *warum* die Form trotz Rückfall bleibt (etwa:
  Dauerrisiko eines Urteils, das sich nicht mechanisieren lässt, und der Rückfall wurde von einem
  nachgelagerten Gate gefangen).

Die Entscheidung steht als eine Zeile im Feld **Reaktionen** der Maßnahme (`- S<NNN>: verschärft –
…` bzw. `begründet beibehalten – <Grund>`), den Fall selbst trägt die Lesson. Ein Vermerk, der den
Rückfall nur verzeichnet und mit „Bleibt AKTIV" endet, ist keine dieser beiden. Grund: So wuchsen
Maßnahmen zu Changelogs – CM-S064-1 auf rund 19.000 Zeichen mit zehn Session-Nachträgen, die die
Lessons wiederholten, ohne dass sich an ihrer Form etwas änderte.

<a id="KPR-obsolet"></a>
## Obsolet-Kriterien für Countermeasures

Ein Eintrag ist obsolet wenn:
- Das betroffene Tool oder die Technologie nicht mehr genutzt wird
- Der zugrundeliegende Prozess so fundamental umgebaut wurde, dass das Problem strukturell nicht mehr entstehen kann
- Es sich um eine einmalige Situation handelte, die grundsätzlich nicht wiederkehren kann

**Wohin mit VERWORFEN/OBSOLET-CMs:** Wie BEWÄHRT-Einträge **in `countermeasures.md` belassen** (Abschnitt „Verworfene / Obsolete Maßnahmen"), **nicht** in ein Archiv – damit die Verwerf-/Obsolet-Begründung beim Regressions-Scan auffindbar bleibt und der Eintrag bei Wiederauftreten zurück nach „Aktive Maßnahmen" kann. (Ein CM-Archiv existiert bewusst nicht; nur OBS und lessons_learned werden archiviert.)

---

<a id="KPR-quellen"></a>
## Quellen der Defekt-Regeln

Grundlage für Schnitt, Reichweite, Ursache, Reaktion und Andon:

- LEI-Lexikon: [Jidoka](https://www.lean.org/lexicon-terms/jidoka/), [Andon](https://www.lean.org/lexicon-terms/andon/), [Yokoten](https://lean.org/lexicon/yokoten), [Kaizen](https://www.lean.org/lexicon-terms/kaizen/)
- LEI: [Team Leaders – The Engine of Toyota's Performance](https://www.lean.org/the-lean-post/articles/team-leaders-the-engine-of-toyotas-performance/), [4S Help Chain (NUMMI)](https://www.lean.org/the-lean-post/articles/understanding-the-4s-help-chain-part-1-lessons-from-nummi-on-how-to-manage-work-disruptions/)
- DORA: [Report 2021](https://dora.dev/research/2021/dora-report/2021-dora-accelerate-state-of-devops-report.pdf), [Value Stream Management](https://dora.dev/guides/value-stream-management/)
- SRE: [Book – Postmortem Culture](https://sre.google/sre-book/postmortem-culture/), [Workbook – Postmortem Culture](https://sre.google/workbook/postmortem-culture/), [Workbook – Postmortem Analysis](https://sre.google/workbook/postmortem-analysis/), [Workbook – Error Budget Policy](https://sre.google/workbook/error-budget-policy/)
