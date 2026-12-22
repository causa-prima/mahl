# Lessons Learned

<!--
Inhalt: nur Defekte – falsche Ergebnisse (falsche Aussage, fehlerhafter Code oder Test,
widersprüchlicher Text). Umwege, Reibung und Abweichungen ohne Schaden → docs/kaizen/observations.md.
Definitionen (Schnitt, Reichweite, Ursache, Reaktion, Wahl der Maßnahme): docs/kaizen/process.md.
Technische Schuld gehört in docs/tech-debt.md, nicht hierher.
Einträge pro Session gruppiert, ein Bullet je Ursache (mehrere falsche Ergebnisse aus einer
Ursache = ein Eintrag; Stufe nach der Folge mit der größten Reichweite, seit nach der frühesten).
Die Session-Überschrift entsteht mit dem ersten Eintrag der Session; eine Session ohne Defekt hat
keine (Sessions zählt der Retro-Auslöser aus der Git-Historie).

Eintrag-Format (Werte und Regeln: process.md – Reichweite, Tätigkeit und Fehlgriff, Ursache, Reaktion):
  ## Session NNN – YYYY-MM-DD

  - **LL-S<NNN>-<n> – Kurztitel**
    Quelle: User | Subagent | Orchestrator   (Melder des Eintrags)
    Stufe: GEFANGEN | DURCHGERUTSCHT seit S<NNN>|? (committet | in Betrieb | an den User)
    Gefunden durch: USER | REVIEW | AUTOMATIK | SELBST | ANDERER AGENT[; durchgelassen von: <…>]
    Tätigkeit: AUSSAGE | AUFTRAG | PRÜFURTEIL | PROZESSCODE | PRODUKTCODE | DOKU | BETRIEB
    Fehlgriff: SCHUTZ ENTFERNT | PRÜFUNG UNTAUGLICH | UNGEPRÜFT | UNVOLLSTÄNDIG | ANDERE GRÖSSE |
               REGEL VERFEHLT | AUSFÜHRUNG | SONSTIGES
    Ursache: <WERKZEUG | LÜCKE | REGEL FALSCH | NICHT IM KONTEXT | IM KONTEXT, NICHT ANGEWENDET | SONSTIGES>[ – <Anker>] (geprüft: <Beleg am Log>)
    Was: <falsches Ergebnis und Folgen>
    Warum: <wie es dazu kam>
    Behandelt: <Fix-Commit / Maßnahme | Rückfall an CM-… | begründet keine: <Grund>>
    CM-Bezug: <CM-ID>     (optional)

  Die Zeile Fehlgriff entfällt bei der Ursache WERKZEUG. Den Anker der Regel trägt die Ursache genau
  bei REGEL FALSCH, NICHT IM KONTEXT und IM KONTEXT, NICHT ANGEWENDET.

  Zum Feld CM-Bezug: die Maßnahme, an der der Rückfall vermerkt oder die neue Maßnahme angelegt
  ist; gibt es keine, entfällt die Zeile. Die Maßnahme muss existieren und den Eintrag schon
  nennen – erst vermerken, dann erfassen; die zu vermerkende ID nennt `lessons add`.
  (Zeilenanfang bewusst nicht „CM-Bezug:" – sonst zählte ein grep nach dem Feld diese Erklärung mit.)

Schreiben per `python3 -m prozesscode.lessons add` (Skill closing-session) – es prüft Werte,
Kombinationen, Anker und CM-Bezug.
-->

> **Dieser Header ist die kanonische Format-Quelle** (Eintrag-Format, IDs).
> **Definitionen** und Reaktionsregeln: `docs/kaizen/process.md`
> **Archiv:** `docs/kaizen/archive/`

---

## Session 170 – 2026-12-21

- **LL-S170-1 – Retro-Vorlage: Pflichtlektüre-Hook könne nur ganze Dateien – ohne Blick in den Code behauptet**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: REVIEW
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: regelquellen b245ead1 --bis 908: KPI-kommunikation geladen (Z. 8, SessionStart-Block 3))
  Was: Die Vorlage zu D2 sagte, der Hook stelle nur ganze Dateien zu und brauche für Abschnitte einen Umbau. Die Tabelle FEST stellt längst Anker zu (ARC-auth, NFR-security). Beide Gegenleser fanden es vor der Freigabe; der Vorschlag wurde dadurch billiger.
  Warum: Die Fähigkeit des Hooks aus der Erinnerung beschrieben statt FEST zu lesen; Redaktionsarbeit an der Vorlage löste den Selbst-Check nicht aus.
  Behandelt: Vorlage vor der Freigabe korrigiert (D2 als zwei Einträge in FEST umgesetzt); Rückfall an CM-S064-1 vermerkt
  CM-Bezug: CM-S064-1

- **LL-S170-2 – Retro-Vorlage: zwei Schlüsse aus einem Teil des Raums – Regel hinter dem Agenda-Verhalten und Hauptertrag der Stichprobe übersehen**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: REVIEW
  Tätigkeit: AUSSAGE
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: regelquellen b245ead1 --bis 908: KPI-kommunikation geladen (Z. 8), KZN-stichprobe geladen (Z. 23, Skill kaizen))
  Was: (1) Das Agenda-Verhalten (nur jetzt beansprucht den Slot) als Codefehler eingestuft; die Regel im AGENT_MEMORY-Kopf (S125) und Rang 4 der Rangtabelle nicht gesichtet – der Vorschlag ließ beide Stellen aus, die Alternative ‚nur im Stub melden' fehlte. (2) Kleinere Stichprobe für die nächste Retro nur mit stabilem Alpha begründet; der Hauptertrag (Erfasser gegen Bewerter) und die im Skill offene Schwelle für ‚stabil' übersehen. Beide Gegenleser fanden beides vor der Freigabe.
  Warum: Quellen nur beim Code bzw. bei Alpha gesucht; Zerlegung nach Quellen und Optionen vor der Empfehlung nicht ausgeführt.
  Behandelt: Vorlage korrigiert: Regel, Rangtabelle und Stub mitgeändert, Alternative aufgenommen und verworfen, volle Stichprobe beibehalten; Rückfall an CM-S095-2 vermerkt
  CM-Bezug: CM-S095-2

- **LL-S170-3 – Retro-Vorlage: zwei Belege falsch zugeordnet – Latenz 17 an LL-S166-2, LL-S166-1 als Fall ohne Gegenleser gezählt**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: REVIEW
  Tätigkeit: AUSSAGE
  Fehlgriff: AUSFÜHRUNG
  Ursache: SONSTIGES (geprüft: Gegenleser-Berichte (Log Z. 957, 1032): retro_report nennt 17 für LL-S169-1; LL-S166-1 trägt ‚Der Gegenleser fing beides')
  Was: Die Vorlage nannte die maximale Latenz 17 bei LL-S166-2 (richtig: 13; 17 gehört zu LL-S169-1) und zählte LL-S166-1 zu den Prämissen ohne Gegenlesen, obwohl sie ihn selbst unter den Gegenleser-Funden führte. Das Dringlichkeitsargument für den Prämissen-Pilot stützte sich so auf drei statt zwei Fälle.
  Warum: Zahlen und Fälle aus Report und Datenbasis übertragen, ohne sie am Eintrag gegenzulesen – Flüchtigkeit, die Zuordnung war bekannt.
  Behandelt: Vorlage vor der Freigabe korrigiert; begründet keine Maßnahme: Das Gegenlesen der Vorlage ist die Maßnahme und hat gegriffen

- **LL-S170-4 – Agenda legte eingetretene Session-Anker nie vor – Regel ‚nur jetzt beansprucht den Slot' beim Einführen der Anker nicht nachgezogen**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S146 (committet)
  Gefunden durch: SELBST; durchgelassen von: Einführung der Session-Anker (0a01e58)
  Tätigkeit: DOKU
  Fehlgriff: UNVOLLSTÄNDIG
  Ursache: LÜCKE (geprüft: git log -S'Nur ein' -- docs/AGENT_MEMORY.md → 4af000f (S125); Session-Anker mit 0a01e58 (Session-Ende 146); CMT-restsuche erst seit S161 (CM-S161-1))
  Was: Seit S125 regelt der AGENT_MEMORY-Kopf, dass nur ‚Fällig: jetzt' den Aufgaben-Slot beansprucht. Als S146 Session-Anker (‚Fällig: S167') einführte, blieb die Regel stehen: Ein erreichter Anker wurde nie zur Aufgabe. Folge: Story-Schnitt und Prämissen-Pilot lagen drei Sessions, die Mutanten-Stufen 2–4 seit S147–S149 – ‚--only priorities' meldete 0 von 10.
  Warum: Beim Einführen einer neuen Fälligkeitsform nur den Parser erweitert, nicht die Regeln gesucht, die auf der alten Form aufbauten; eine Restsuche nach aufgehobenen Einschränkungen gab es damals nicht.
  Behandelt: Behoben S170 (Retro D4): anstehend_gruende in session-agenda, Regel in AGENT_MEMORY-Kopf und Rangtabelle angepasst, Gegenprobe 7 von 11; begründet keine neue Maßnahme: CMT-restsuche (seit S161) deckt den Fall ab, ihr Auslöser umfasst seit S170 auch aufgehobene Einschränkungen

- **LL-S170-5 – Tests für neuen Agenda- und lessons-Code hätten falsche Meldungstexte nicht gezeigt – Sperrklinke riss**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: AUTOMATIK; durchgelassen von: eigene Gesamtprüfung vor dem Stagen
  Tätigkeit: PROZESSCODE
  Fehlgriff: PRÜFUNG UNTAUGLICH
  Ursache: IM KONTEXT, NICHT ANGEWENDET – CGP-meldungen (geprüft: regelquellen b245ead1 --bis 2300: CGP-meldungen und CGP-mutanten-sichten geladen (Z. 1250, doc get))
  Was: Die Tests zu anstehend_gruende, rendere_prioritaeten, modul_priorities, bruchstellen_massnahmen und dem Bruchstellen-Hinweis prüften per ‚in' bzw. nur beansprucht/Stub-Teilstring; Kopfzeile, Leerzeile, Trenner, Inhalt, Kontext-Argument und Hinweistext blieben ungeprüft. Die Sperrklinke meldete 19 + 6 + 3 neue Überlebende, nachdem Suite und Gesamtprüfung als grün galten.
  Warum: Die Regel ‚Ausgabe exakt vergleichen oder Text als Konstante' war geladen, beim Schreiben der Tests aber nicht auf jede Ausgabezeile angewendet – die Frage ‚würde der Test bei falschem Text rot?' blieb aus.
  Behandelt: Behoben S170: Texte als Modulkonstanten, exakte Vergleiche (zwei Gründe, zwei Maßnahmen), ROOT- und Inhaltsprüfung, Abschnitt über doc.abschnitt, zwei äquivalente Mutanten per Pragma mit Grund; Sperrklinke gehalten; Rückfall an CM-S116-1 vermerkt (Muster des Test-Review-Pilots aus D3)
  CM-Bezug: CM-S116-1

## Session 171 – 2026-12-22

- **LL-S171-1 – Aussagen über den Story-Bestand ungeprüft in Sichtungs-Vorlagen**
  Quelle: Orchestrator
  Stufe: DURCHGERUTSCHT seit S171 (an den User)
  Gefunden durch: USER; durchgelassen von: Vorlage je Gruppe (Story-Sichtung CM-S164-1), ohne Gegenleser
  Tätigkeit: AUSSAGE
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Session-Log: Prinzipien-Block 3 (Kommunikation & Argumentation) beim Session-Start und nach jedem Compact injiziert; die Aussagen stehen ohne vorherigen Lese- oder grep-Aufruf auf die genannten Stellen)
  Was: Fünf Aussagen über Stories und Entscheidungen gingen ungeprüft an den User und waren falsch: C1 und C2 „verweisen schon aufeinander“ (US-904/602/908 bzw. US-902/905 nannten einander nicht), C5 „Lücke, keine Konfliktregel“ (ADR-S000-13 und ADR-S164-1 legen Last-Write-Wins fest; der User fragte nach), C6 „die Einkaufsliste muss mit Link-Vormerkungen umgehen“ (der User widerlegte es), „das Skript hätte den S164-Fall verfehlt“ (die Archivstelle nennt US-303 selbst). Folge: zusätzliche Runden; C1 und C2 wären sonst als gezogene Grenze in den Index gegangen.
  Warum: Die Aussagen stützten sich auf die Erinnerung an die frühere Sichtung bzw. auf eine Schlussfolgerung aus Story-Texten, nicht auf einen Lese-Aufruf in dieser Session; die Gruppen-Vorlagen liefen bewusst ohne Gegenleser.
  Behandelt: Alle fünf berichtigt und in den Story-Dateien umgesetzt (Verweise C1/C2, Konfliktregel an US-306, C6 als Grabstein US-621); Rückfall an CM-S163-1 vermerkt (Pilot Prämissenliste steht aus).
  CM-Bezug: CM-S163-1
