# Konzept: Neuordnung des Kaizen-Systems (Entwurf, S155)

**Status:** Entwurf, uncommittet. Hält die in S155 mit dem User getroffenen Entscheidungen und
die offenen Punkte fest. Wird nach Abschluss in `process.md`, die Skills `kaizen` und
`closing-session` sowie den Prozess-Code überführt und danach gelöscht.

**Erste Retro nach dem neuen Modell:** läuft nach dem
[Entwurf des Retro-Ablaufs](entwurf_retro_ablauf.md) mit einer Handliste der eingestuften
Einträge daneben.

**Ausgangspunkt:** Die Impact-Skala mischte zwei Arten von Schaden (falsches Ergebnis und Umweg)
auf einer Skala, und die Sofortreaktion „Andon" der obersten Stufe widersprach deren rückblickender
Definition. Ziel des Users: möglichst gute Ergebnisse bei möglichst geringer menschlicher Aufsicht
und Intervention, unter Berücksichtigung der Besonderheiten agentischer Entwicklung.

---

<a id="KKZ-schnitt"></a>
## Schnitt nach Art des Schadens (entschieden)

Bisher trennte die **Zeitrichtung** LL von OBS: LL für das, was passiert ist, OBS für das, was
besser sein könnte. Künftig trennt die **Art des Schadens**:

| Track | Inhalt | Skala | Speist |
|---|---|---|---|
| **LL – Defekte** | nur falsche Ergebnisse: inhaltlich falsche Aussage, fehlerhafter Code oder Test, widersprüchlicher Text | Reichweite | Retro-Auslöser, Andon, Maßnahmen-Pflicht |
| **OBS – Verschwendung und Reibung** | Umwege und Reibung, ob schon eingetreten oder absehbar | Aufwand × Häufigkeit | Drain |

- Ein **Umweg** ist ein korrekter, aber ineffizienter Weg. Er wandert nicht, er wiederholt sich –
  seine Wiederholung zeigt sich im OBS als Häufigkeit.
- Ein Umweg, hinter dem eine **nachweislich falsche Annahme** steht, auf die Entscheidungen
  gestützt wurden, ist ein Defekt. Beispiel (S139): Ein mutmut-Fehler wurde über mehrere Sessions
  als Eigenschaft des Werkzeugs behandelt und umgangen (Ausnahmeliste, Umbauten, Handproben statt
  Sperrklinke), bis eine neuere Version ihn behob. Die Definition muss eng bleiben – „hätte man
  besser machen können" genügt nicht, sonst kehrt die Drift nach oben zurück.
- Eine **Abweichung vom Ablauf ohne Schaden** ist ein Beinahe-Fehler: Ließ das System sie zu,
  ist das eine Reibung (OBS), sonst kein Eintrag.
- Triviales ohne inhaltlichen Fehler (Beispiel: nackte Tracker-ID im Commit) ist kein Defekt,
  sondern Reibung.

**Begründung:** DORA trennt Stabilität (Change Failure Rate, Rework Rate) von Durchsatz; Lean
hält mit dem Andon nur bei Defekten an (geprüft: LEI-Lexikon *Jidoka*, *Andon*; DORA-Kennzahlen
selbst ungeprüft). Das OBS bewertet bereits Impact × Häufigkeit (geprüft: Kopf von
`observations.md`).

<a id="KKZ-reichweite"></a>
## Skala für Defekte: Reichweite (entschieden)

Zwei Stufen, rückblickend, gezählt statt geschätzt:

| Stufe | Wann |
|---|---|
| GEFANGEN | von der Arbeitskette gefunden, bevor es die Grenze überschritt – gleich durch welche Prüfung |
| DURCHGERUTSCHT seit S\<NNN\> | hat die Grenze überschritten; S\<NNN\> ist die Session, in der das geschah |

**Die Grenze** ist eines von drei zählbaren Ereignissen: Das falsche Ergebnis wurde **committet**,
**hat in Betrieb gewirkt** (etwa ein Hook, der nach dem Speichern sofort greift und falsch
entschied) oder wurde **dem User übergeben** (Antwort, Empfehlung, Begründung, Vorlage).

- **Warum nicht auch „einer Entscheidung zugrunde gelegt":** Eine Entscheidung des Users setzt die
  Übergabe an ihn voraus und ist damit schon erfasst. Zählten auch Entscheidungen der Agenten
  untereinander (der Orchestrator gibt auf eine falsche Annahme hin einen Test frei), wäre fast
  jeder später in der eigenen Kette gefangene Fehler durchgerutscht.

- **Warum die Grenze und nicht die „vorgesehene Prüfung":** Im Pilot mit blind gestellten
  Bewertern war die Stufe das einzige Merkmal mit echter Uneinigkeit, und jedes Mal an derselben
  Frage: Welche Prüfung war für diesen Fehler vorgesehen – Testsuite, Mutationstest oder Review?
  Das lässt sich nur beurteilen, nicht zählen. Die Grenze dagegen ist ein Ereignis.
- **Was das bedeutet:** Fängt die eigene Kette den Fehler, auch an einer späteren Stelle als der
  ersten möglichen, ist nichts schiefgegangen – es war nur weniger effizient als möglich. Das
  braucht nicht jedes Mal sofort eine Maßnahme (User-Entscheid). Umgekehrt zählt alles, was den
  User erreicht, als durchgerutscht, auch wenn er es bei einer Vorlage selbst bemerkt: Seine
  Aufmerksamkeit ist das, was gespart werden soll. Im Pilot wurden dadurch drei bisher
  durchgerutschte Fälle zu gefangenen (in der eigenen Kette vor dem Commit gefunden) und zwei
  bisher gefangene zu durchgerutschten (eine widersprüchliche Empfehlung, die der User fand, und
  eine falsche Aussage in einer Begründung an ihn).
- **Welche Prüfung einen Fehler durchließ, geht nicht verloren**, es wandert in ein eigenes Feld
  (siehe unten) und speist den Quer-Blick der Retro.

**Feld `Gefunden durch:`** – der konkrete Schritt, der den Fehler fand (Testsuite, Mutationstest,
Review, Gegenprobe, Werkzeug-Meldung, User …). Wo erkennbar, ergänzt um `durchgelassen von:` mit
der früheren Prüfung, die ihn hätte fangen können. Das erste ist ein Ereignis und gehört in jeden
Eintrag; das zweite ist ein Urteil, informiert nur und stuft nichts.

- **Warum zwei statt drei Stufen:** Eine dritte Stufe „in späteren Sessions weiterverwendet" löste
  dieselbe Reaktion aus wie DURCHGERUTSCHT und unterschied sich nur im Umfang des Eindämmens. Eine
  Stufe, die nichts anderes steuert, kostet bei jeder Einstufung Aufwand und Uneinigkeit (User-Entscheid).
- **`seit S<NNN>`** ersetzt die dritte Stufe und ein eigenes Feld: Es zeigt, wie lange der Defekt
  unentdeckt war (Entsprechung zu „Time to Detect" bei SRE; im Quer-Blick: welche Prüfungen lassen
  Defekte lange durch?), und liefert den Bereich fürs Eindämmen. Liegt S\<NNN\> in der laufenden
  Session, steht deren Nummer. `seit ?` nur mit Begründung – sonst wird es zum bequemen Normalfall;
  die Retro zählt die Fragezeichen in der Stichprobe.
- Die Stufe bleibt DURCHGERUTSCHT, gleich wie weit S\<NNN\> zurückliegt: Es zählt das **Auftreten
  des Schadens**, nicht wie weit die Ursache zurückliegt (User-Entscheid). `seit` informiert, es
  stuft nicht hoch.

**Warum Reichweite statt Ausmaß** (Ableitung, nicht gemessen):
- Abnehmer der Agenten-Arbeit ist derzeit der User, nicht Nutzer in Produktion (Phase SKELETON).
  Der Schaden, der zählt, sind seine Aufmerksamkeit und sein Vertrauen sowie die Arbeit, die auf
  dem Fehler aufbaut. Die Reichweite misst genau das.
- Software hat keinen Ausschuss: Teuer ist nicht der Defekt, sondern was darauf aufbaut und wie
  lange er unentdeckt bleibt.
- Agenten nehmen vorhandenen Code und Doku als Wahrheit und kopieren Muster – ein committeter
  Defekt pflanzt sich stärker fort. Deshalb ist „committet" eine sinnvolle Grenze.
- SRE bemisst die Schwere nach Kundenwirkung, weil dort echte Kunden in stark schwankendem Ausmaß
  getroffen werden (geprüft: SRE-Book, Postmortem-Kriterien). Ausmaß wäre bei uns eine Schätzfrage,
  und Schätzfragen haben nachweislich gedriftet (siehe `KPR-impact-warum` in `process.md`).

**Bewusste blinde Flecken:** das Ausmaß (falscher Doku-Satz und falscher Guard landen auf
derselben Stufe) und latente Schäden (ein Guard, der still nicht schützt, zählt erst bei
eingetretenem Schaden; das Risiko kann als OBS erfasst werden).

**Leitkennzahl:** Anteil der Defekte, die der User finden musste – Entsprechung zu „entwischt bis
zum Kunden" (DORA) und „Eingreifen des Bereitschaftsdienstes" (SRE). Sollte über die Zeit sinken.
Für neue Einträge liest sie sich aus `Gefunden durch: User`. Für den Altbestand ist offen, ob das
Feld `Quelle:` zuverlässig den Finder meint oder den Melder (ungeprüft).

<a id="KKZ-zaehleinheit"></a>
## Ein LL = eine Ursache (Vorschlag)

- Ein LL beschreibt **eine Ursache**; ihre **Folgen** (falsche Ergebnisse) werden gezählt – das
  Eindämmen findet sie ohnehin. Ein eigenes Feld dafür erst, wenn die Probeläufe zeigen, dass es
  sich lohnt; bis dahin ein Satz im Eintrag.
- Die Stufe richtet sich nach der Folge mit der größten Reichweite, `seit` nach der frühesten.
- Nicht „ein Defekt je LL": Drei Defekte aus einer falschen Annahme (Beispiel S151, Bash-Hook
  gegen ein angenommenes Bedrohungsmodell gehärtet) wären sonst drei Einträge mit derselben
  Ursache, Analyse und Regel.
- Gelegenheiten (wie oft ein Defekt hätte wirken können) werden nicht erfasst – kaum bestimmbar und
  „hätte schiefgehen können".
- Defekt und Umweg gemischt kommt nur in alten Einträgen vor; neu wird der Umweg als OBS erfasst
  und per `Bezug:` verbunden.

<a id="KKZ-ursache"></a>
## Ursachen-Feld (Vorschlag, vom User befürwortet)

Ersetzt voraussichtlich die Kategorie („Wo liegt der Fix?", vergeben vor jeder Analyse). Ziel:
Der Quer-Blick der Retro soll verschieden aussehende Defekte mit derselben Art Ursache
zusammenführen. SRE stützt seine Trendanalyse auf eine Vorlage, die Auslöser und Ursache
einheitlich erfasst (geprüft: SRE-Workbook, *Postmortem Analysis*).

Prüfreihenfolge = Zeilenreihenfolge, der erste passende Wert gilt:

| Ursache | Wann | Naheliegender Ansatzpunkt |
|---|---|---|
| WERKZEUG | Ein Werkzeug lieferte ein falsches Ergebnis, und der Agent durfte sich darauf verlassen | Werkzeug reparieren, Gegenprobe einbauen |
| LÜCKE | Keine Regel deckte den **konkreten** Fall ab | Regel oder Schritt ergänzen |
| REGEL FALSCH | Die Regel wurde befolgt und führte selbst zum Fehler | Regel korrigieren |
| NICHT IM KONTEXT | Eine Regel oder Information deckte den Fall ab, war beim Handelnden aber nicht im Kontext (nicht gelesen, nicht übergeben, durch Compact verloren) | Ladeweg, Injektion oder Übergabe reparieren |
| IM KONTEXT, NICHT ANGEWENDET | Die Regel war im Kontext und wurde nicht befolgt | durchsetzen; prüfen, ob der Kontext überladen ist |
| SONSTIGES | passt nirgends | Retro sichtet; bei Häufung neuen Wert bilden |

- **Mechanisierung ist bei jeder Ursache eine Option** (User-Entscheid): Sie darf nur begründet
  ausgeschlossen werden, weil eine erzwungene Regel nicht vergessen werden kann. Auch eine
  **teilweise** Mechanisierung ist meist besser als nur eine Regel. Der Aufwand muss den Nutzen
  rechtfertigen. Deckt sich mit SRE: Systeme zu ändern ist zuverlässiger als Verhalten zu ändern
  (geprüft: SRE-Workbook, *Postmortem Culture*).
- Die Grenze zwischen NICHT IM KONTEXT und IM KONTEXT, NICHT ANGEWENDET ist **nachprüfbar**: Der
  Session-Verlauf zeigt, ob Datei, Abschnitt oder Subagenten-Prompt die Regel enthielt – und zwar
  **nach** dem letzten Compact. Beim Erfassen ist das meist klar; Hilfe brauchen drei Fälle:
  nach einem Compact (Suche im Session-Log), bei Fehlern eines Subagenten (was er selbst las,
  kennt der Orchestrator nicht – die Subagenten-Logs enthalten Auftrag und jeden Read-Aufruf,
  geprüft: `~/.claude/projects/<projekt>/<session>/subagents/agent-*.jsonl`, 584 Dateien), und „im Kontext, aber weit weg" (gehört zu Recht zu IM KONTEXT, NICHT
  ANGEWENDET; dort zeigt sich auch Überladung).
- **Schätzen genügt nicht – belegt in S155:** Bei sieben Einträgen aus S141–S149, bei denen die
  Regel in einer Guideline, einem Skill oder einer Werkzeughilfe stand, wurde der Kontext am
  Session-Log geprüft. Vier der sieben Schätzungen „im Kontext, nicht angewendet" waren falsch.
  Bei zweien behauptete der Eintragstext selbst „die Regel war bekannt", und alle drei blinden
  Bewerter folgten ihm; einmal stand die vermeintliche Regel für diese Art Code gar nirgends
  (dann LÜCKE). Bestätigt wurden die Fälle, in denen der Log ein klares Ladeereignis zeigte (Skill
  geladen, Abschnitt per `doc get` gelesen, Werkzeughilfe ausgegeben). Prinzipien sind die
  Ausnahme: Sie werden bei jedem Session-Start und nach jedem Compact eingespielt.
  **Folge:** Die Ursache wird beim Erfassen am Log belegt, nicht aus der Erinnerung oder dem
  Selbstbericht geschätzt. Das ist ein Kandidat für ein Werkzeug: „Welche Regelquellen (Dateien,
  Anker, Skills) waren seit dem letzten Compact im Kontext?" Nachträglich kostet die Prüfung rund
  zehn Aufrufe je Eintrag.
- **Risiko:** Unsere Prinzipien sind breit; fast jeder Fall ist von irgendeinem abgedeckt. Deshalb
  verlangt LÜCKE/NICHT IM KONTEXT die Abdeckung des **konkreten** Falls. Übernahme erst nach
  Messung mit blind gestellten Opus-Bewertern, wie bei der Impact-Rubrik.
- Die Bruchstellen (`KPR-bruchstellen`) können eine Unterebene für Aussagen-Defekte bleiben.
- Verwandt: eine in S155 erfasste Beobachtung, dass der Regel- und Anweisungsbestand
  Agenten-Kontext ohne nachgewiesene Wirkung belegt (Aufräumen wenig tragender Regeln).

<a id="KKZ-einzelfall"></a>
## Einzelfall beim Auftreten erledigen (entschieden)

Lean (Andon, Jidoka) und SRE (Postmortem je Störfall ab vorab festgelegter Schwelle) bearbeiten
den Einzelfall beim Auftreten, nicht gesammelt (geprüft: LEI-Lexikon, SRE-Book). Daraus:

- Beim Erfassen wird geprüft, ob es den Fall schon gab (Wiederholung **zählen**, nicht schätzen),
  und sofort reagiert. Ein Rückfall wird sofort an der Maßnahme vermerkt.
- Das verlagert Arbeit nach `closing-session`. Ohne Werkzeug (Suche über LL und CM der letzten
  Perioden) rät der Agent, ob es den Fall schon gab.
- **Der Orchestrator muss alle Informationen zum Erfassen bekommen** (User-Hinweis): Die
  Rückmeldungen der Subagenten liefern heute Reibungen mit `Ursache:` und `Folge:` (geprüft:
  `.claude/agents/backend-layer-implementer.md`, frontend-layer-implementer gleich). Für Reichweite,
  Ursachen-Feld (was war im Kontext?) und Finder sind sie gegebenenfalls zu erweitern.

<a id="KKZ-reaktion"></a>
## Reaktion auf einen Defekt (entschieden)

Zwei getrennte Dinge: **Folgen eindämmen** betrifft den konkreten Defekt, **Ursache abstellen** ist
die Maßnahme.

**Folgen eindämmen** – bei jedem Defekt, sofort; das ist kein Andon, sondern vollständiges Beheben:
- GEFANGEN: beheben.
- DURCHGERUTSCHT seit S\<NNN\>: beheben und prüfen, was seit S\<NNN\> darauf aufgebaut hat.

**Ursache abstellen** – wann die Maßnahme stehen muss:

| Stufe | erstmals | wiederholt |
|---|---|---|
| GEFANGEN | bis Session-Ende, **außer** kein zuverlässiger Fix ist möglich oder er kostet zu viel (siehe unten) – dann keine Pflicht, die Retro sieht es im Quer-Blick | bis Session-Ende (die bestehende Regel oder Maßnahme hat nicht gehalten) |
| DURCHGERUTSCHT | bis Session-Ende | **Andon:** vor dem Weiterarbeiten an der betroffenen Tätigkeit |

- **Wiederholt** heißt: **genau dasselbe Problem** ist nachweislich schon einmal aufgetreten,
  **oder** der fehlerhafte Mechanismus wird in der laufenden Arbeit erkennbar wieder benutzt (etwa
  ein kaputter Guard, der in derselben Session gleich wieder greift). Prüfsatz: *Hätte eine **wirksame**
  Behebung des ersten Falls auch diesen verhindert?* – „wirksam", damit der Satz auch trägt, wenn
  der erste Fall schon eine Maßnahme bekam und das Problem trotzdem wiederkam (dann zugleich
  Rückfall auf diese Maßnahme: sie war nicht wirksam). Nur ein Prinzip oder eine Klassen-CM hätte
  beide abgedeckt → nicht wiederholt, sondern dieselbe Klasse.
- **Zwei Ebenen zählen beide hoch** (User-Entscheid): Der **Fall** zählt als „wiederholt" in dieser
  Tabelle; die **Klasse** zählt als Rückfall an der CM, deren Klasse der Fall angehört – darüber
  entscheidet die Retro (verschärfen oder begründet beibehalten). Gröbere Klassen-CMs aus dem
  Quer-Blick passen zu „genau dasselbe" nie, deshalb braucht es beide Ebenen.
- **Rückfall unabhängig vom Track:** Tritt die Situation ein, die eine CM verhindern soll, wird das
  sofort an der CM vermerkt – gleich ob mit Schaden und ob als LL oder OBS erfasst. Sonst sähe eine
  CM rückfallfrei aus, deren Lücke sich nur in einer Abweichung ohne Schaden zeigte (Beispiel S154:
  Ein Subagent übersprang die Test-Freigabe; der Blob-Anker der zugehörigen CM erkennt nur
  Teständerungen nach einer Freigabe, nicht eine ausgelassene).
- Jede Maßnahme prüft die Mechanisierung (Ausschluss nur begründet, teilweise zählt, siehe
  Ursachen-Feld); der Ansatzpunkt folgt aus der Ursache. Abwägung und zulässige Ausgänge:
  [Wahl der Maßnahme](#KKZ-massnahme).
- **Beim Auftreten beheben, nicht in der Retro sammeln** (User-Entscheid, S155): Sonst kommt in der
  Retro zu viel auf einmal zur Entscheidung. Ein gefangener Fall bleibt nur dann ohne Maßnahme, wenn
  (a) **kein zuverlässiger Fix möglich** ist – er ginge nur als Anweisung im Workflow, nicht
  mechanisch –, oder (b) die **Umsetzung zu viel kostet** (was zu den Kosten zählt:
  [Wahl der Maßnahme](#KKZ-massnahme)); (b) bestätigt der User. Der Grund steht im Eintrag.
  Grund (b) gilt auch bei DURCHGERUTSCHT; Grund (a) dort nicht, weil eine Anweisung bei einer
  Lücke die richtige Maßnahme sein kann.
- **Umformulieren ist kein neues Anweisen** (User-Hinweis, S155): Grund (a) schließt nicht aus,
  eine bestehende Regel unwesentlich nachzuschärfen. Unwesentlich heißt alle drei: die **Absicht**
  der Regel bleibt dieselbe (der Fall lag in ihrer Absicht, nur nicht in ihrem Wortlaut); es
  entsteht **kein neuer Schritt und keine neue Pflicht**; die Regel wird **höchstens um einen
  Halbsatz** länger. Fehlt eines davon, ist es eine neue Regel – dann gelten der Reichweiten-Schritt
  aus [Wahl der Maßnahme](#KKZ-massnahme) und Grund (a).
- Nicht bis Session-Ende zu schaffen (zu groß, oder braucht eine Entscheidung des Users) → offene
  Maßnahme mit Termin, User informiert.
- „Andon" meint hier die erste Stufe (melden, eindämmen, Ursache abstellen, weiterarbeiten). Die
  zweite Stufe (anhalten und fragen) richtet sich nicht nach dieser Tabelle, sondern danach, ob die
  Ursache außerhalb der Reichweite des Orchestrators liegt oder eine Entscheidung des Users braucht.

<a id="KKZ-massnahme"></a>
## Wahl der Maßnahme (entschieden, Ausformung Vorschlag)

Anlass (S155): Die Pflicht „Maßnahme bis Session-Ende" ließ sich am billigsten mit einem weiteren
Satz in einer bestehenden Regel erfüllen – der Orchestrator schlug genau das vor, für zwei Fälle,
deren Ursache „im Kontext, nicht angewendet" war. Ohne Abwägung wächst so der Regelbestand mit
jedem Defekt, belegt Kontext, und einzelne Anweisungen gehen im Rauschen unter (User-Einschätzung;
eigene Daten passen dazu: „im Kontext, nicht angewendet" ist über S133–S154 die größte
Ursachengruppe, gerechnet rund die Hälfte der Defekte).

**Abwägung je Maßnahme (User-Entscheid):** *Rechtfertigt das Problem die Mittel?* In drei
Schritten, in dieser Reihenfolge – zuerst das Problem, dann die Form, zuletzt die Reichweite einer
Anweisung. Anlass der Reihenfolge (S155): Ein Vorschlag stieg bei Kosten und Wirksamkeit ein und
fragte nie, ob die Situation im regulären Ablauf überhaupt wiederkehrt.

1. **Braucht es eine Maßnahme? (Gewicht des Problems)** Kann die Situation im regulären Ablauf
   wieder eintreten, und wie oft – belegt oder wahrscheinlich? Dazu Stufe, Korrekturaufwand,
   bleibender Schaden. Ein Mini-Problem bekommt kein Mittel mit großem Aufwand; ist das Gewicht zu
   klein, lautet die Behandlung „begründet keine", und die Abwägung endet hier.
2. **Welche Form?** Kandidaten nach erwarteter Wirksamkeit und Kosten vergleichen:
   - **Wirksamkeit**, mit Erfahrungswerten als Anker:
     - mechanisch: rund 100 % des mechanisch prüfbaren Teils; der Rest wird benannt.
     - ausdrückliche, belegte Prüfung, die im Bericht erscheint und von einem anderen Agenten oder
       dem User gegengeprüft wird: deutlich zuverlässiger als eine Anweisung.
     - einfache Anweisung in Skill, Guideline, Prinzip oder Meldung: wird häufig nicht erinnert.
   - **Kosten:**
     - mechanisch: Bau, spätere Anpassung, die in Kauf genommene Komplexität und die Laufzeit je
       Lauf (ein Regex kostet nichts, ein Mutationslauf Minuten).
     - Workflow und Regeln: Kontext bei jedem Laden (Prinzipien: jede Session und nach jedem
       Compact) und die zusätzliche Prüfung bei jedem Durchlauf.
   - **Die Ursache schränkt die Wahl ein:** Bei „im Kontext, nicht angewendet" ist weiterer Text zu
     derselben Regel keine Maßnahme – die Regel war da. In Frage kommen ein Mechanismus, eine
     belegte Prüfung mit Gegenprüfung, oder der Rückfall-Vermerk an der Regel bzw. Maßnahme, über
     deren Form dann die Retro entscheidet.
   - **Was ein Mechanismus ist:** etwas, das ohne Zutun des Agenten erzwingt oder prüft (Hook,
     Gate, Werkzeug, Test). Text ist eine Anweisung – auch in einer Hook-Meldung, einem Skill-Schritt
     oder einer Vorlage, also auch am richtigen Ort.
3. **Nur bei einer Anweisung: Reichweite (kein Overfitting, User-Entscheid).** Statt vieler kleiner
   Regeln für Einzelfälle lieber eine größere Regel, deren Lücken bewusst akzeptiert oder anders
   aufgefangen werden (etwa durch ein Review, das solche Fälle ohnehin fängt):
   - **So allgemein formulieren und umsetzen, wie es trägt:** Die Regel soll nicht nur diesen Fall
     treffen, sondern gleich die ähnlich gelagerten, deren Auftreten wahrscheinlich ist. Abzuwägen
     ist, wie weit die Verallgemeinerung reicht, ohne beliebig zu werden.
   - **Erst die bestehende Regel prüfen:** Gibt es eine gleichartige, die sich erweitern lässt oder
     mit der zusammenzuführen ist?
   - Eine Regel für genau einen Fall ist zulässig, wenn Schritt 1 eine belegte oder wahrscheinliche
     Wiederkehr ergab **und** die Korrektur aufwendig oder der bleibende Schaden hoch ist.
   - Ein Mechanismus für einen Einzelfall braucht diesen Schritt nicht – seine Kosten wägt Schritt 2.

**Zulässige Ausgänge der Pflicht** – „begründet keine" ist ein regulärer Ausgang aus Schritt 1
oder 3, kein Restfall; der Eintrag zählt dann weiter für die Wiederholungsprüfung (Vorschlag):
- begründet keine – zulässige Gründe: Gewicht zu klein (Schritt 1), Reichweiten-Test negativ
  (Schritt 3), kein zuverlässiger Fix möglich (nur bei GEFANGEN), Kosten zu hoch (vom User
  bestätigt); siehe [Reaktion auf einen Defekt](#KKZ-reaktion);
- Mechanismus;
- belegte Prüfung, die im Bericht oder in der Vorlage erscheint und dort gegengeprüft wird (vom
  User oder einem anderen Agenten) – auch als Ersatz einer bestehenden, wirkungslosen Anweisung;
- bestehende Regel ersetzen oder schärfen, ohne sie zu verlängern;
- Regel oder Prüfung an die Stelle verschieben, die bei der Tätigkeit gelesen wird;
- neue Regel – nur bei einer Lücke und nach Schritt 3.

**Gegengewicht in der Retro:** Netto-Zuwachs des Regelbestands je Periode (Zeichen in Prinzipien,
Skills, Agent-Definitionen und Guidelines, getrennt nach Ladekosten; mechanisch aus Git) und
Aufräumen – gleichartige Regeln zusammenführen, Regeln ohne nachgewiesene Wirkung prüfen. Siehe
[Retro als „Check"](#KKZ-retro).

<a id="KKZ-andon"></a>
## Andon in zwei Stufen (entschieden)

Bei Toyota ist der Andon zuerst ein Ruf nach Hilfe: Der Teamleiter kommt sofort und dämmt
innerhalb des Takts ein; die Linie hält erst an einer festgelegten Position an, wenn er
entscheidet, dass es nicht schnell lösbar ist (geprüft: LEI-Artikel, Sekundärquellen).

Übertragung: Werker = Subagent oder Orchestrator; Teamleiter = für den Subagenten der
Orchestrator, für den Orchestrator der User. Den User zu holen ist der teuerste Schritt – der
Orchestrator ist deshalb meist sein eigener Teamleiter.

1. **Melden und eindämmen (Normalfall):** fehlerhaften Mechanismus nicht weiter benutzen,
   darauf aufbauende Ergebnisse markieren, Ursache beheben, weiterarbeiten. Der User wird im
   nächsten Bericht informiert, nicht gefragt.
2. **Anhalten und fragen (Ausnahme):** nur wenn die Ursache außerhalb der Reichweite des
   Orchestrators liegt oder eine Entscheidung des Users braucht. Dann ruht die betroffene
   Tätigkeit, Unabhängiges läuft weiter. Nie: Abbruch der ganzen Session.

Nicht anwendbar, wenn die Ursache für die Agenten nicht eingrenzbar ist. Beispiel (S151): Ein
mutmut-Lauf mit 20 Workern ohne Speichergrenze beendete die WSL-VM wiederholt; die Agenten sahen
nur den Absturz, nicht die Ursache, gelöst wurde es von außen.

<a id="KKZ-retro"></a>
## Retro als „Check" (entschieden)

Was ein Einzelfall nicht leisten kann, bleibt periodisch:

1. **Wirksamkeit der Maßnahmen prüfen** (PDCA-„Check"; BEWÄHRT, Rückfall, obsolet).
2. **Quer-Blick:** gemeinsame Ursachen hinter einzeln behobenen Fällen finden und Lösungen auf
   gleichartige Stellen übertragen (Yokoten, geprüft: LEI-Lexikon). Betrachtet **alle** Defekte seit
   der letzten Retro, gegebenenfalls darüber hinaus.
3. **Blick des Users einholen.**
4. **Gesundheit des Prozess-Codes** (Guard-Auslösungen, Abdeckung).
5. Dazu eine **Stichprobe der Einstufungen** – die Drift kam schleichend und war nur über die Zeit
   sichtbar. Siehe [Messung der Einstufung](#KKZ-messung).
6. **Regelbestand aufräumen:** Netto-Zuwachs der Periode ansehen, gleichartige Regeln
   zusammenführen, Regeln ohne nachgewiesene Wirkung prüfen. Siehe
   [Wahl der Maßnahme](#KKZ-massnahme).

Entfällt: Musterjagd über Tag-Tripel (die Wiederholung wird beim Erfassen gezählt), Einlösen der
CM-Bezüge (beim Erfassen), OBS-Berührung (übernimmt der Drain). Außerdem prüft die Retro, ob die
Behandlung beim Auftreten tatsächlich stattfand und was aufgeschoben wurde.

<a id="KKZ-messung"></a>
## Messung der Einstufung (entschieden)

Am Anfang des neuen Modells wird bei jeder Retro blind nachbewertet: mehrere Opus-Bewerter stufen
eine Stichprobe ohne Tags, Regel und Maßnahmen-Bezug unabhängig ein. Methode wie in der
Rubrik-Studie dieser Neuordnung:
- Übereinstimmung als **Krippendorffs Alpha**, nominal je Merkmal (Art, Stufe, Gefunden durch).
- Getrennte **Entwicklungs- und Testmenge**: Die Rubrik wird an der einen geschärft und an der
  anderen gemessen, sonst misst man die Anpassung an die eigenen Beispiele.
- **Leak-Prüfung** des blinden Texts: Wörter, die die Einstufung verraten, werden vorher entfernt.
- Uneinigkeiten werden einzeln gelesen; eine neue Regel braucht mehrere echt uneinige Einträge,
  ein Einzelfall bleibt Einzelfall.
- **Die Ursache wird nicht blind bewertet, sondern am Session-Log geprüft.** Nur aus dem
  Eintragstext schließen Bewerter LÜCKE, sobald der Text keine Regel nennt, und folgen einem
  Selbstbericht wie „die Regel war bekannt"; den Unterschied zwischen NICHT IM KONTEXT und IM
  KONTEXT, NICHT ANGEWENDET kann der Text grundsätzlich nicht zeigen (S155: vier von sieben
  Schätzungen falsch, siehe [Ursachen-Feld](#KKZ-ursache)). Auch den Regelstand der Session
  mitzugeben löst das nur für die Prinzipien. Die Retro prüft deshalb eine Stichprobe der Ursachen
  am Log, für die Einträge, deren Regel nicht in den Prinzipien steht.

**Mit festgehalten wird die Modellversion** von Bewertern und Erfasser. Dann ist unterscheidbar,
ob sich Einstufungen wegen des Prozesses oder wegen eines Modellwechsels verschieben. Die
Modellversion steht je Nachricht im Session-Log (geprüft: in den Logs bis 2026-09-10
`claude-opus-5`, ab 2026-09-24 `claude-opus-5-5`).

**Wann es seltener wird:** Bleibt das Alpha über mehrere Retros stabil, genügt die kleine
Stichprobe aus der Retro. Nach einem Modellwechsel wird wieder voll gemessen. Die Schwelle für
„stabil" ist offen; in der Literatur gilt für Krippendorffs Alpha 0,8 als belastbar und 0,667 als
vorläufig tragfähig (ungeprüft, aus dem Gedächtnis).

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
- **Quer-Blick-Fenster größer als N:** N bestimmt nur, wie viel **neu** hinzukommt. Der Quer-Blick
  sieht die Defekte der laufenden und der drei vorigen Datenbasen (wie heute das Muster-Fenster aus
  aktueller und drei Archiv-Perioden) – sonst wären Muster über 15 Einträge selten.
- M: heutige Obergrenze 20 Sessions, typische Perioden 4–12 Sessions.

**Datenbasis einer Retro:** von jetzt rückwärts, bis die Regel ausgelöst hätte. Für die erste
Retro nach dem neuen Modell reichte die laufende Periode (S149–S154) dafür nicht; mit S148 sind es
17 Defekte (Einstufung S155), das Quer-Blick-Fenster davor umfasst S133–S147.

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

Nach der ersten Retro (nach dem [Entwurf](entwurf_retro_ablauf.md), dessen Abschnitt „Erfahrungen
der ersten Retro" sie füllt) geht das Modell in Stufen in den festen Bestand über. Angestoßen wird
das vom letzten Schritt der Retro: ein Prioritätspunkt in `AGENT_MEMORY.md`. Die Reihenfolge folgt
den Abhängigkeiten:

| Stufe | Was | Grundlage |
|---|---|---|
| Regeln an ihren festen Ort | Schnitt, Reichweite, Ursache, Reaktion auf einen Defekt, Wahl der Maßnahme, Andon nach `process.md` (eine Quelle der Kaizen-Definitionen) | dieses Konzept |
| Skills | Der Entwurf – korrigiert um die Erfahrungen der ersten Retro – ersetzt den Ablauf im Skill `kaizen`; `closing-session` erfasst mit den neuen Feldern (Art, Stufe, `seit`, Gefunden durch, Ursache am Log, Behandelt), mit Wiederholungsprüfung und Behebung beim Auftreten | Entwurf, dieses Konzept |
| Auslöser | N, M und Einheit auf der Historie nachspielen, Entscheidung des Users ([Auslöser](#KKZ-ausloeser)) | offene Punkte |
| Code | `lessons.py` mit den neuen Feldern (`Behandelt:` statt `Regel:`), Parser in `jenga_score` und `retro_report`, neuer Auslöser statt Jenga-Score, OBS-Skala im Drain | Regeln, Skills und Auslöser festgelegt |
| Werkzeuge | früherer gleicher Fall; geladene Regelquellen (baut auf dem Verlaufsleser von `check-belege.py` auf); `seit` bestimmen | offene Punkte |
| Übergang und Altlasten | Archiv-Einträge alt → neu oder bewusster Bruch; jedes Vorkommen von `KRITISCH` einordnen | offene Punkte |
| Aufräumen | Konzept und Entwurf löschen, den Hinweis oben im Skill `kaizen` entfernen (Handliste und ihre Hook-Ausnahme entfernt schon die Retro) | – |

Die zweite Retro läuft dann schon im festen Ablauf und prüft das Modell selbst: Sinkt der Anteil
der Defekte, die der User finden musste? Bleibt Alpha stabil? Verschieben sich Einstufungen mit
einem Modellwechsel?

<a id="KKZ-offen"></a>
## Offene Punkte

- Bestimmen von `seit S<NNN>` beim Erfassen: wie billig (Git bei Code; schwerer bei Aussagen und
  Entscheidungen), gegebenenfalls mit Werkzeug.
- Nachspielen der Auslöser-Varianten auf der Historie; Wahl der Einheit.
- OBS-Skala im OBS **eigenständig** definieren. Inhaltlich bleibt sie: Der Drain muss Verschwendung
  und Defekt-Risiko gegeneinander priorisieren und braucht dafür eine gemeinsame Einheit
  (erwartbarer Schaden je Vorfall × Häufigkeit); heute leiht sie ihre Definition von der LL-Rubrik.
- Jedes Vorkommen von `KRITISCH` (34 Dateien) einzeln einordnen: meint es die LL-Skala (umbenennen
  bzw. entfernen) oder die OBS-Skala (bleibt)?
- Werkzeug, mit dem der Agent beim Erfassen einen möglichen früheren gleichen Fall findet.
- Werkzeug, das aus dem Session-Log (auch der Subagenten) die seit dem letzten Compact geladenen
  Regelquellen nennt – Beleg für NICHT IM KONTEXT gegenüber IM KONTEXT, NICHT ANGEWENDET.
- Erweiterung der Subagenten-Rückmeldung, damit der Orchestrator Ursache, `Gefunden durch` und
  die Kontext-Frage beim Erfassen beantworten kann.
- Schwelle für „stabil" bei der Messung der Einstufung; `studie.py` auf die neuen Merkmale umstellen.
- Verteilung der Einstufungen über Retro-Perioden sichtbar machen – für die Defekt-Skala und die
  OBS-Skala, die heute ihre Definition von der LL-Rubrik leiht. Bei Impact stieg der HOCH-Anteil
  über rund 50 Sessions von 6 % auf 75–91 %, ohne dass es ein Werkzeug zeigte; aufgedeckt erst durch
  einen Eindruck des Users und eine Auswertung der Git-Historie. Die blinde Nachbewertung
  misst Übereinstimmung zu einem Zeitpunkt, nicht die Verschiebung über Perioden, und deckt die
  OBS-Skala nicht ab.
- Übergang: Archiv-Einträge tragen die alten Tags; Abbildung alt → neu oder bewusster Bruch.
- Umsetzung in Code (jenga_score, retro_report, LL- und OBS-Parser, obs-drain) und Skills. Dabei
  im LL-Format das Pflichtfeld `Regel:` durch `Behandelt:` ersetzen – ein Pflichtfeld „Regel" legt
  bei jedem Eintrag eine neue Regel nahe (Vermutung aus S155, ungeprüft).
- Uncommittete Vorarbeit aus S155 (Rubrik R3, 32 umgestufte Tags, E1–E4): vor dem Umbau committen
  oder im neuen Modell aufgehen lassen.

<a id="KKZ-quellen"></a>
## Quellen

- LEI-Lexikon: [Jidoka](https://www.lean.org/lexicon-terms/jidoka/), [Andon](https://www.lean.org/lexicon-terms/andon/), [Yokoten](https://lean.org/lexicon/yokoten), [Kaizen](https://www.lean.org/lexicon-terms/kaizen/)
- LEI: [Team Leaders – The Engine of Toyota's Performance](https://www.lean.org/the-lean-post/articles/team-leaders-the-engine-of-toyotas-performance/), [4S Help Chain (NUMMI)](https://www.lean.org/the-lean-post/articles/understanding-the-4s-help-chain-part-1-lessons-from-nummi-on-how-to-manage-work-disruptions/)
- DORA: [Report 2021](https://dora.dev/research/2021/dora-report/2021-dora-accelerate-state-of-devops-report.pdf), [Value Stream Management](https://dora.dev/guides/value-stream-management/)
- SRE: [Book – Postmortem Culture](https://sre.google/sre-book/postmortem-culture/), [Workbook – Postmortem Culture](https://sre.google/workbook/postmortem-culture/), [Workbook – Postmortem Analysis](https://sre.google/workbook/postmortem-analysis/), [Workbook – Error Budget Policy](https://sre.google/workbook/error-budget-policy/)
