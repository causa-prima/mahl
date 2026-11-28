# Einstufung S133–S155 nach dem neuen Kaizen-Modell (Handliste der ersten Retro)

**Status:** Archiv, read-only. Erstellt in S155 als Handliste für die erste Retro nach dem neuen
Modell, in der Retro S156 um die Einträge aus S155 ergänzt und hierher verschoben statt gelöscht:
Die Einstufung (Ursachen teils am Log belegt) ist Eingangsmaterial für die Überführungsstufe
„Archiv-Einträge alt → neu" und für das Quer-Blick-Fenster der nächsten Retros. Behandlungs- und
Rückfall-Stand sind der Stand vor der Retro S156; was sie entschied, steht an den Maßnahmen.

**Wie die Einstufung entstand:** Art, Stufe, `seit` und Gefunden durch vom Orchestrator (Modell
`claude-opus-5-5`), dann von je drei blinden Opus-Bewertern nachbewertet (Ergebnis unter
[Messung](#HER-messung)). Ursache mit Blick auf den Regelstand in Git; wo die Regel nicht in den
Prinzipien stand, am Session-Log geprüft (Spalte Beleg: „Log").

Abkürzungen: D = Defekt, U = Umweg, A = Abweichung ohne Schaden; G = gefangen, DR = durchgerutscht;
IMK = im Kontext, nicht angewendet; NIK = nicht im Kontext.

---

<a id="HER-datenbasis"></a>
## Datenbasis: S148–S155

17 Defekte (7 DR, 10 G), 1 Umweg, 3 Abweichungen. Der User fand 6 der 17 Defekte. Quelle der
Einträge: `docs/kaizen/archive/session_145_to_148.md` (S148) und `docs/kaizen/lessons_learned.md`
(S149–S154).

| Eintrag | Kurztitel | Art | Stufe | Gefunden durch | Ursache | Beleg |
|---|---|---|---|---|---|---|
| LL-S148-1 | Entscheidungsgrundlage aus ungemessener Kausalbehauptung | D | DR S148 | User | IMK | Prinzip |
| LL-S148-2 | Unsichtbares Zeichen als Escape geschrieben | D | G | Review | NIK | Log 892b35e8: Edit Z. 263, Codepunkt-Regel vorher nicht geladen |
| LL-S148-3 | Test-Review gab Eingaben jenseits des Szenarios frei | D | G | Review | IMK | Log 892b35e8: Regel per `doc get` Z. 250, Freigabe ab Z. 438 |
| LL-S148-4 | Ungeprüfte Behauptung an einen Subagenten weitergegeben | D | DR S148 | User | Lücke | Git: Regel „Kennzeichnung reist mit" erst S149 |
| LL-S148-5 | Übergangsregel eines OBS im Spawn-Prompt vergessen | D | DR S148 | User | NIK | Text; dazu Zusage an den User ohne Weckmechanismus |
| LL-S148-6 | Konfig-Empfehlung ohne ADR-Suche | A | – | – | – | – |
| LL-S148-7 | Aussage eines Subagenten über Werkzeugverhalten ohne Gegenprobe übernommen | D | G | Review | IMK | Prinzip |
| LL-S148-8 | ADR eine Aussage zugeschrieben, die nur im Code-Kommentar steht | D | G | selbst | Lücke | Git: kein Prinzip |
| LL-S148-9 | Zwei parallele Fix-Subagenten fuhren E2E gleichzeitig | U | – | – | – | – |
| LL-S149-1 | Ausnahme in einem neuen Guard ohne Bestandsfall eingebaut | D | G | Review | Lücke | Log f090c6b4 + Repo: YAGNI fehlt im Python-Pfad |
| LL-S150-1 | Review-Fix machte eine C#-Assertion per ?. wirkungslos | D | G | Review | IMK/Lücke strittig | Bewerter uneins |
| LL-S150-2 | SPA-Fallback unter /api verwandelte 405 in 404 | D | G | Review | Lücke | Text |
| LL-S151-1 | Survivor in einer Schutzbedingung als YAGNI gestrichen | D | G | Review | Lücke | Text |
| LL-S151-2 | Schwerer Lauf ohne Parallelitäts- und Speichergrenze brachte die WSL-VM zum Absturz | D | DR seit ? | User | Lücke | `seit ?`: Beginn der Standard-Parallelität nicht bestimmt |
| LL-S151-3 | Bash-Hook gegen ein angenommenes Bedrohungsmodell gehärtet | D | DR S151 | User | Lücke | Text |
| LL-S151-4 | Triage-Empfehlung in sich widersprüchlich, bestehende Regel nicht gesucht | D | DR S151 | User | IMK (ungeprüft am Log) | Text |
| LL-S153-1 | Prämisse an Subagenten als „geprüft" gekennzeichnet, ohne die Stelle gelesen zu haben | D | DR S153 | anderer Agent | IMK | Text: Belegpflicht benutzt, Kennzeichen falsch |
| LL-S154-1 | ADR-Text als Bauzustand an einen Subagenten weitergegeben | D | G | selbst | IMK | Prinzip |
| LL-S154-2 | Subagent legte PLANUNG und Test-Review zusammen | A | – | – | – | – |
| LL-S154-3 | Mehrdeutiger Fix-Auftrag ließ den Subagenten die Test-Freigabe überspringen | A | – | – | – | – |
| LL-S154-4 | Edit verwarf ein Leerzeichen am Ende von new_string | D | G | selbst | Werkzeug | gemessen S154 und S155 |
| LL-S155-1 | Schlüsse in der Konzeptarbeit ohne Prüfung gegen den eigenen Stand an den User gegeben | D | DR S155 | User | IMK | Prinzip |
| LL-S155-2 | Maßnahmen vorgeschlagen, ohne vorher zu fragen, ob es überhaupt eine braucht | U | – | – | – | Blind 2× U, 1× D; Retro S156: U (Defekt-Definition eng halten) |
| LL-S155-3 | Sperre eines Hooks umgangen statt ihren Grund geprüft | D | DR S155 | User | IMK | Meldung des Hooks lag beim Block vor |
| LL-S155-4 | Guard auf eine angenommene Form seiner Eingabe gebaut | D | G | selbst | IMK | Log 4a7c88b2: `doc get CGP-echtes-artefakt` Z. 5765 nach Compact Z. 4860, Guard-Write Z. 5848 |

**Nachtrag S155 (Retro S156):** Mit S155 20 Defekte (9 DR, 11 G), davon 8 vom User gefunden;
Blindrunde mit drei Opus-Bewertern, Art 3 von 4 einig (α ≈ 0,45 bei n = 12, zu klein für eine
Aussage), Stufe und Gefunden durch bei den Defekten einig.

<a id="HER-behandlung"></a>
## Behandlung der Defekte S148–S154

Stand nach der Nachbehandlung in S155. Die Retro prüft jede Zeile inhaltlich
(Schritt „Behandlung geprüft" des Retro-Ablaufs).

| Eintrag | Folgen eingedämmt | Behandelt |
|---|---|---|
| LL-S148-1 | Entscheidung in S148 neu getroffen | Abschluss-Triage in implementing-scenario: Kausalaussage erst nach Messung (S149) |
| LL-S148-2 | ja | Check `prozesscode/hooks/checks/unsichtbare_zeichen.py` (S149) |
| LL-S148-3 | ja | implementing-scenario, Test-Review: „Testdaten = Szenario-Eingaben" (S149) |
| LL-S148-4 | Kommentar nicht mehr im Code (geprüft S155: grep „ſ" leer) | Belegpflicht in implementing-scenario, „Kennzeichnung reist mit" im Prinzip (S149) |
| LL-S148-5 | Lauf fortgesetzt | Vordergrund-Vorgabe in beiden Layer-Implementer-Definitionen; Teil „Zusage ohne Weckmechanismus": begründet keine (Situation durch die Vorgabe entfallen) |
| LL-S148-7 | Fix-Subagent | Belegpflicht für Werkzeug-Aussagen in der PLANUNG (S149) |
| LL-S148-8 | ja | ADR-Zitat nur nach `decisions get` (Belegpflicht, S149) |
| LL-S149-1 | Ausnahme entfernt | keine Pflicht (gefangen, erstmals); Lücke „YAGNI im Python-Pfad" → Quer-Blick |
| LL-S150-1 | ja | Check `prozesscode/hooks/checks/nullbedingte_assertion.py` (S155) |
| LL-S150-2 | RED-Test, Fix | keine Pflicht (gefangen, erstmals) |
| LL-S151-1 | Szenario ergänzt, Effect zurück | keine Pflicht (gefangen, erstmals) → Quer-Blick |
| LL-S151-2 | `mutmut-run.py`: 4 Worker, systemd-run mit Speichergrenze | dort behoben; Übertrag auf Stryker begründet keine (60 Läufe seit 2026-11-18 ohne erfassten Absturz, ungeprüft am Log) |
| LL-S151-3 | zurückgebaut, Lücken behoben | Abschnitt `DEV-schutzziel` in dev-workflow.md; „CM-Bezug: neu" ohne angelegte CM → Retro |
| LL-S151-4 | in der Session korrigiert | Abschluss-Triage: „Bestehende Regelung zuerst" als belegte Zeile in der Vorlage (S155) |
| LL-S153-1 | Fix auf beide Tests ausgedehnt | Hook `prozesscode/hooks/check-belege.py` auf Agent und SendMessage (S155, live geprüft) |
| LL-S154-1 | im Test-Review korrigiert | Prinzip „Eine Vorschrift beschreibt nicht die Praxis" um ADR und Bauzustand ergänzt (S155) |
| LL-S154-4 | selbst bemerkt | Hook `prozesscode/hooks/check-edit-leerraum.py` mit Nachweis in `claude-code-anknuepfung.md` (S155) |

<a id="HER-rueckfaelle"></a>
## Rückfälle, noch an keiner Maßnahme vermerkt

| Fall | Maßnahme | Bemerkung |
|---|---|---|
| LL-S153-1, LL-S154-1 | CM-S064-1 „Tool-Verhalten als gesichertes Wissen präsentiert" | Zwei Rückfälle nach der Formänderung S149 (Belegpflicht). Form in S155 erneut gewechselt (Hook) – in der Retro als Reaktion festhalten |
| LL-S143-2 (Fenster) | Maßnahme zur Test-Review-Checkliste | Checklistenpunkt ausgelassen, Gate fing es |
| LL-S154-3 | CM-S070-1 (Test-Freigabe per Blob-Anker) | Abweichung ohne Schaden; der Anker erkennt nur Änderungen nach einer Freigabe, keine ausgelassene |
| LL-S151-3 | – | „CM-Bezug: neu" – Anlegen einer Maßnahme entscheiden (Klasse Guard-Änderung, siehe unten) |

<a id="HER-klassen"></a>
## Beim Erfassen erkannte Klassen

Vorarbeit für den Quer-Blick, nicht abschließend:

- **Ungeprüfte Aussage an einen Subagenten oder den User:** LL-S148-1, -4, -7, -8, LL-S153-1,
  LL-S154-1; im Fenster LL-S133-3, LL-S137-1, LL-S138-2, LL-S145-1. Maßnahme CM-S064-1.
- **Guard-Änderung ohne Abgleich, Formen oder Intention:** LL-S137-3, LL-S138-1, LL-S149-1, LL-S151-3.
- **Gestrichen, ohne zu prüfen, was es schützt:** LL-S136-2, LL-S144-1, LL-S151-1.
- **Empfehlung an den User, ohne die zuständige Regelung zu lesen:** LL-S134-1, LL-S142-1,
  LL-S148-6 (Abweichung), LL-S151-4. Seit S155 durch die belegte Zeile in der Triage-Vorlage
  behandelt – deckt nur die Triage, nicht Empfehlungen außerhalb.
- **Test-Review-Lücken:** LL-S143-1, LL-S143-2, LL-S147-1, LL-S148-3, LL-S150-1.
- **Ursachen gesamt** (gerechnet über S133–S154, 45 Defekte): IMK die größte Gruppe, gefolgt von
  Lücke; NIK selten, aber nur dort belegbar, wo am Log geprüft wurde.

<a id="HER-aufraeumen"></a>
## Kandidaten zum Aufräumen

- Belegpflicht in implementing-scenario (`IMP-beleg-pflicht`): rund 1100 Zeichen in einem Punkt;
  LL-S153-1 geschah, während sie im Kontext war. Seit S155 erzwingt der Hook den prüfbaren Teil –
  der Text kann vermutlich kürzer werden.
- Netto-Zuwachs seit der letzten Retro nach dem Schritt „Regelbestand aufräumen" des Retro-Ablaufs
  erheben; die letzte Retro ist die mit dem Archiv `session_145_to_148.md`.

<a id="HER-fenster"></a>
## Quer-Blick-Fenster: S133–S147

Die drei vorigen Datenbasen (Archive `session_133_to_139.md`, `session_140_to_144.md`,
`session_145_to_148.md` ohne S148). 28 Defekte (18 DR, 10 G), 6 Umwege, 2 Abweichungen; der User
fand 14 der 28 Defekte.

| Eintrag | Kurztitel | Art | Stufe | Gefunden durch | Ursache | Beleg |
|---|---|---|---|---|---|---|
| LL-S133-1 | Treffer-Bestand per Klasse abgezogen statt gesichtet | D | DR S133 | User | IMK | Prinzip seit 2026-08-27 |
| LL-S133-2 | Alternative mit einem Kostenargument verworfen, das für die eigene Empfehlung genauso galt | D | DR S133 | User | IMK | Log 859f846e: Archiv mit der Regel Z. 67 gelesen, Empfehlung Z. 351 |
| LL-S133-3 | Aus einer einzigen Beobachtung eine Fallklasse gemacht | D | DR S133 | User | IMK (Grenzfall Lücke) | Prinzip |
| LL-S133-4 | Entscheidungsfragen in Werkzeug- und Session-Jargon vorgelegt | U | – | – | – | – |
| LL-S134-1 | Eingetretenen Fälligkeits-Anker mechanisch in jetzt übersetzt | D | DR S134 | User | NIK | Log c7ad81c3: nur TOC der UX-Guideline Z. 50, Auslöser erst Z. 1694 |
| LL-S134-2 | Entscheidungsfragen mit Finding-Kürzeln gestellt | U | – | – | – | – |
| LL-S135-1 | Verstöße gegen „Tiefe je Regel" überstanden drei Prüfrunden | D | DR S135 | User | Lücke | Text |
| LL-S135-2 | Doku eines Auslösers versprach einen Zeitpunkt, den der Code nicht einhielt | D | DR seit S117 | User | Lücke | Git fdb4b6b |
| LL-S136-1 | Regeländerung an einer Stelle, Wiedergaben nicht mitgezogen | D | G | Review | IMK (Grenzfall Lücke) | Prinzip |
| LL-S136-2 | Paket als ungenutzt entfernt, ohne die Tests laufen zu lassen | D | G | Automatik | Lücke | – |
| LL-S137-1 | Werkzeug-Verhalten in einer Erklärung als Tatsache dargestellt | D | DR S137 | Automatik | IMK | Prinzip |
| LL-S137-2 | Schreibender Befehl als Informationsquelle missbraucht | A | – | – | – | – |
| LL-S137-3 | Guard-Änderung ohne Abgleich mit dem Altverhalten | D | G | Review | Lücke | Git: Regel erst 8c1ee92 |
| LL-S138-1 | Auditor-Sperre galt nicht für benannt gestartete Auditoren | D | DR S138 | selbst | Lücke (Grenzfall IMK) | Log 9057b13c: „umgesetzt … belegt" an den User vor der Probe |
| LL-S138-2 | Agenten-Namen für selten erklärt, ohne Logs anzusehen | D | DR S138 | User | IMK | Prinzip |
| LL-S138-3 | Gleichgewicht des Drain-Triggers aus einer Phase ohne Implementierung geschlossen | D | DR S138 | User | Lücke (Grenzfall IMK) | Git: Dimension erst S140 |
| LL-S139-1 | Werkzeugfehler über Sessions umgangen, ohne die Version zu prüfen | U | – | – | – | Grenzfall D |
| LL-S139-2 | Ein nacktes cd verschiebt das Arbeitsverzeichnis | A | – | – | – | Grenzfall U |
| LL-S139-3 | Laufzeitproblem hingenommen, ohne zu messen | U | – | – | – | – |
| LL-S140-1 | Entscheidung in den Drain geschoben, obwohl der Entscheider anwesend war | D | DR seit 82b72d5 | User | Regel falsch | Kurzfassung im kaizen-Skill |
| LL-S140-2 | Maßnahme aufs Erfassen gerichtet, obwohl der eigene Beleg dagegen sprach | D | DR S140 | User | IMK | Prinzip |
| LL-S141-1 | Triage-Vorlage ohne ausgeschriebene Alternativen | U | – | – | – | – |
| LL-S141-2 | Aufschubgrund „User" ohne Entscheidung des Users gesetzt | D | DR S141 | User | IMK | Log e7e1f0f1: Hilfe Z. 2052, Fehler Z. 2298 |
| LL-S141-3 | Freigabe-Anker ohne -w berechnet | D | G | anderer Agent | IMK | Skill geladen |
| LL-S142-1 | Findings mit dem Wortlaut der Regeln verworfen statt mit ihrer Absicht | D | DR S142 | User | NIK | Log 816ed353: Empfehlung Z. 4405, Regel erst Z. 4423 |
| LL-S142-2 | Schnell behebbare Befunde dem User zum Vermerken empfohlen | U | – | – | – | Bewerter uneins (U/A) |
| LL-S143-1 | Review-Fix-Tests ohne Szenario beauftragt | D | G | Review | IMK | Text: Regel im geladenen Skill |
| LL-S143-2 | Fehlende Given-Kommentare im Test-Review nicht gemeldet | D | G | Automatik | IMK | Log 7482cac7: Skill Z. 43, Gate Z. 434 |
| LL-S144-1 | Vom UI-Entwurf geforderte Assertion als Gold-Plating gestrichen | D | G | Automatik | Lücke | Git: Regel erst f97dd9e |
| LL-S144-2 | 100 % Mutation-Score gemeldet, obwohl Timeouts Survivors verdeckten | D | DR seit S142 | Review | IMK | Prinzip |
| LL-S145-1 | Befund per Namens- bzw. Regex-Zählung ausgegeben, ohne die Treffer anzusehen | D | DR S145 | selbst | IMK | Prinzip |
| LL-S145-2 | Guard-Entwurf vorgeschlagen, ohne den Durchgangsweg nachzuverfolgen | D | DR S145 | selbst | IMK | Prinzip vor S145 (git show f97dd9e~1) |
| LL-S146-1 | Ein Test schickte über einen Mutanten SIGHUP an mutmut | D | G | Automatik | Lücke | – |
| LL-S146-2 | LSP-Pilot maß über fünf Runden Nutzung, ohne die Ausführung zu prüfen | D | DR seit ? | selbst | IMK (Grenzfall) | `seit ?`: ab wann die Anweisung falsch war, ungeklärt |
| LL-S147-1 | Vorgabe oder Prüfurteil aus dem Gedächtnis | D | G | Automatik | IMK | Log 9fd1a54c: Checkliste Z. 75, Urteil Z. 1722 |
| LL-S147-2 | Testumfang im Subagenten-Auftrag gegen die Full-State-Regel beschnitten | D | G | Review | NIK | Log 9fd1a54c: Compact Z. 2111, Vorgabe Z. 2934 |

<a id="HER-messung"></a>
## Messung der Einstufung in S155

- **Blindrunde zu S148–S154** (21 Einträge, Rubrik mit Ursache): Stufe unter den Bewertern in allen
  17 Defekten einig, Art in 20 von 21. Bei der Ursache schlossen die Bewerter aus dem Text auf Lücke,
  sobald keine Regel genannt war; die Log-Prüfung warf danach vier von sieben Ursachen-Schätzungen
  um (auch die des Orchestrators). Folge: Ursache wird am Log belegt, nicht blind bewertet.
- **Blindrunde zu S133–S147** (36 Einträge, Rubrik ohne Ursache, Rubrik im Anhang des Retro-Ablaufs): Art 35
  von 36 einig (α ≈ 0,95, von Hand gerechnet), Stufe und Gefunden durch einstimmig. Gegen den
  Orchestrator eine Abweichung (LL-S143-2, übernommen).
- **Vorbehalt:** Alle Bewerter waren Instanzen desselben Modells (`claude-opus-5-5`). Einigkeit belegt
  die Eindeutigkeit der Rubrik für dieses Modell, nicht die Richtigkeit.
