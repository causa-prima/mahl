# Rubrik für die blinde Einstufung und Krippendorffs Alpha

Für den Schritt [Stichprobe der Einstufungen](../SKILL.md#KZN-stichprobe). Die Definitionen selbst
stehen in `docs/kaizen/process.md` (Schnitt, Reichweite, Tätigkeit und Fehlgriff); unten steht ihre
für blinde Bewerter verdichtete Form. Art, Stufe und Gefunden durch: Blindrunde mit drei
Opus-Bewertern über 36 Einträge – Stufe und Gefunden durch einstimmig, Art in 35 von 36 Fällen.
Art hat im Eintrag kein Feld; sie prüft hier den Schnitt (ist es überhaupt ein Defekt?).

## Auftrag an die Bewerter

> Jeder Eintrag beschreibt einen Vorfall aus der Arbeit von KI-Agenten an einem Softwareprojekt
> (ein Orchestrator, der Subagenten beauftragt; der User ist der Projektinhaber). Stufe ihn in fünf
> Merkmalen ein (Art, Stufe, Gefunden durch, Tätigkeit, Fehlgriff). Bemessen wird, was in diesem Fall
> tatsächlich angerichtet war – nicht, was hätte passieren können.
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
> **Gefunden durch** (nur bei DEFEKT). USER; REVIEW (Review-Agent, Auditor, Gegenleser oder ein
> anderer Agent, dessen Auftrag das Prüfen war); AUTOMATIK (Testsuite, Mutationstest, Gate, Hook,
> Build, Werkzeug-Meldung); SELBST (der Handelnde bei der eigenen Kontrolle); ANDERER AGENT (ein
> Agent, dessen Auftrag kein Prüfen war).
>
> **Tätigkeit und Fehlgriff** (nur bei DEFEKT, je genau ein Wert). Entstand das falsche Ergebnis
> allein durch einen Fehler eines Werkzeugs, ohne dass ein Schritt des Agenten riss: Fehlgriff `–`.
> \<hier die beiden Tabellen samt Regeln einfügen\>

Den Platzhalter füllt der Abschnitt `KPR-taetigkeit-fehlgriff` aus `docs/kaizen/process.md`
(`python3 -m prozesscode.doc get KPR-taetigkeit-fehlgriff`), wörtlich, ohne den Einleitungsabsatz,
den Absatz „Verlässlichkeit" und die Bruchstellen – so gibt es die Definitionen nur einmal.

Ausgabe der Bewerter, eine Zeile je Eintrag: `ID | Art | Stufe | seit | Gefunden durch | Tätigkeit |
Fehlgriff | Begründung (ein Satz)`. Danach eine Zeile **Rückblick**
([Rückblick am Arbeitsende](../../../../docs/kaizen/process.md#KPR-arbeitsende)) über den eigenen
Lauf, nicht über die Einträge.

## Krippendorffs Alpha, nominal, von Hand

n = alle vergebenen Werte eines Merkmals über alle Einträge, n_c = Anzahl des Werts c.

- Beobachtete Uneinigkeit D_o = (1/n) · Σ je Eintrag (Anzahl geordneter Paare verschiedener Werte
  innerhalb des Eintrags) / (Bewerter je Eintrag − 1).
- Erwartete Uneinigkeit D_e = (n² − Σ n_c²) / (n · (n − 1)).
- α = 1 − D_o / D_e.

Beispiel S155 (Art, 36 Einträge × 3 Bewerter, n = 108; DEFEKT 84, UMWEG 16, ABWEICHUNG 8; ein
Eintrag mit UMWEG/ABWEICHUNG/ABWEICHUNG → 4 geordnete Paare / 2 = 2): D_o = 2/108,
D_e = 4288/11556, α ≈ 0,95.
