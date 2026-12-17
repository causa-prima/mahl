@US-303
Feature: Artikel abhaken

  Als eiliger Einkäufer möchte ich Artikel, die ich in den Wagen gelegt habe, abhaken,
  damit die Liste übersichtlich bleibt.

  Nutzungskontext: Mittagspause im Laden, das Handy in einer Hand, die andere am Wagen; Zeitdruck,
  der Empfang ist mitunter schlecht. Liegt die Ware im Wagen, tippt man auf ihre Kachel; fertig ist
  man, wenn oben nichts mehr steht. Gedacht wird wie auf einem Zettel, auf dem man durchstreicht:
  Erledigtes soll aus dem Blick. Dieselbe Mechanik nutzt der Vorrats-Check zuhause (US-201): Wer
  Mehl noch im Schrank hat, hakt es ab, ohne es zu kaufen – deshalb heißt der Zustand neutral
  „Abgehakt", nicht „Gekauft". Vorbild ist Bring! (ADR-S067-1): Ein Tipp verschiebt die Kachel in
  einen Bereich darunter, ein Tipp dort holt sie zurück; der Rückweg ist sichtbar, deshalb gibt es
  keinen Rückgängig-Toast. Verworfen: Abhaken an Ort und Stelle (durchgestrichen stehen lassen) –
  die Liste würde nicht übersichtlicher.

  # @phase: SKELETON
  # @stufen: SKELETON
  # @braucht: US-201/run-3
  #
  # Scope SKELETON: Jede Kachel der Einkaufsliste (features/shopping-lists.feature) wird
  # antippbar. Oben stehen die offenen Einträge, darunter der Bereich mit der Überschrift
  # „Abgehakt". Diese Datei spezifiziert Abhaken, Zurückholen, die beiden Bereiche und die Wirkung
  # des erneuten Übernehmens auf abgehakte Einträge; Erstellen und Anzeigen der Liste stehen in
  # features/shopping-lists.feature.
  #
  # Regeln:
  #   - Ein Tipp auf eine offene Kachel hakt sie ab, ein Tipp auf eine abgehakte holt sie zurück.
  #     Abhaken wandert sofort, ohne auf den Server zu warten (Szenario „Abhaken wartet nicht auf
  #     den Server").
  #   - Auch Zurückholen wandert sofort, ohne auf den Server zu warten (Szenario „Zurückholen
  #     wartet nicht auf den Server").
  #   - Abweichung von der UX-Guideline „Sichtbares Feedback" (Sperren während Pending), vom User
  #     so entschieden: Mehrere Kacheln schnell hintereinander sind im Laden der Normalfall, Warten
  #     wäre irritierend. Andere Kacheln bleiben antippbar, solange eine Anfrage läuft (Szenario
  #     „Abhaken wartet nicht auf den Server").
  #   - Auch dieselbe Kachel bleibt antippbar, solange ihre Anfrage läuft – ein Vertipper lässt sich
  #     sofort zurückholen, auch im Funkloch (Szenario „Ein Vertipper lässt sich zurückholen,
  #     solange seine Anfrage noch läuft").
  #   - Trifft die Antwort einer Anfrage ein, während eine andere noch aussteht, bleibt deren Kachel,
  #     wo sie ist – auch wenn die Liste dabei neu geladen wird und der Server den anderen Tipp noch
  #     nicht kennt (Szenario „Eine eintreffende Antwort verschiebt keine Kachel, deren Anfrage
  #     noch aussteht").
  #   - Abhaken und Zurückholen zeigen keinen Toast und keinen Ladezustand – der Zustandswechsel ist
  #     das Feedback (UX-Guideline „Sichtbares Feedback", Regel 1; Szenarien „… zeigt weder Toast
  #     noch Ladeanzeige").
  #   - Der zuletzt getippte Zustand eines Eintrags gewinnt: Jede Anfrage trägt den Zeitpunkt des
  #     Tipps; der Server übernimmt sie nur, wenn sie nicht älter ist als die zuletzt gespeicherte
  #     Änderung des Eintrags. Eine ältere verwirft er still und antwortet wie bei Erfolg – das
  #     Gerät hat ja schon den neueren Zustand. Zwei schnelle Tipps auf dieselbe Kachel kommen so
  #     auch in vertauschter Reihenfolge richtig an (ADR-S164-1).
  #   - Auch das Gerät zeigt den zuletzt getippten Zustand: Treffen die Antworten zweier Tipps auf
  #     dieselbe Kachel in vertauschter Reihenfolge ein, bleibt die Kachel, wo der letzte Tipp sie
  #     hingestellt hat – nicht erst nach dem Neuladen (vom User so entschieden, S168). Beide
  #     Regeln trägt das Szenario „Treffen die Antworten zweier Tipps vertauscht ein, gilt trotzdem
  #     der letzte".
  #   - Ein durch Übernehmen neu angelegter Eintrag hat noch keinen Änderungszeitpunkt; der erste
  #     Tipp gewinnt immer. Sonst verwürfe der Server einen Tipp kurz nach dem Übernehmen, sobald
  #     die Uhr des Geräts gegenüber dem Server nachgeht – genau beim Vorrats-Check direkt nach dem
  #     Übernehmen (Szenario „Direkt nach dem Übernehmen zählt der erste Tipp, auch wenn die Uhr
  #     des Geräts nachgeht").
  #   - „Abgehakt" zeigt das zuletzt Abgehakte zuerst – maßgeblich ist der Zeitpunkt des Tipps,
  #     auch nach Zurückholen und erneutem Abhaken.
  #   - Ein zurückgeholter Eintrag steht sofort an seiner alphabetischen Stelle (Szenario „Einen
  #     abgehakten Eintrag zurückholen").
  #   - Nach Namen sortiert nur der Server (ADR-S142-1): Er liefert alle Einträge, offene wie
  #     abgehakte, in seiner alphabetischen Reihenfolge; das Gerät teilt sie nur auf die beiden
  #     Bereiche auf, und ein zurückgeholter Eintrag kehrt an die Stelle zurück, die ihm diese
  #     Reihenfolge gibt. Den Bereich „Abgehakt" ordnet das Gerät selbst nach dem Tipp-Zeitpunkt –
  #     die Ausnahme von ADR-S142-1 („das Frontend sortiert nicht selbst") begründet ADR-S164-1:
  #     Beim sofortigen Wandern muss das Gerät ohnehin platzieren, und ein Zeitvergleich braucht
  #     keine Collation.
  #   - Der Bereich „Abgehakt" samt Überschrift fehlt, solange nichts abgehakt ist.
  #   - Sind alle Einträge abgehakt, steht oben der Hinweis „Alles abgehakt 🎉"; er verschwindet,
  #     sobald ein Eintrag wieder offen ist.
  #   - Der Hinweis „Alles abgehakt 🎉" erscheint nie auf einer Liste ohne Einträge (dort bleibt
  #     der Leerzustand aus features/shopping-lists.feature) und nie, solange ein Eintrag offen ist
  #     (Szenarien „Auf einer leeren Einkaufsliste erscheint kein „Alles abgehakt"" und „Ist alles
  #     abgehakt, erscheint ein Hinweis").
  #   - Das Emoji des Hinweises ist für Screenreader ausgeblendet (Szenario „Ist alles abgehakt,
  #     erscheint ein Hinweis").
  #   - Unterscheidbarkeit: Getragen vom eigenen Bereich mit sichtbarer Überschrift „Abgehakt"
  #     (Szenarien).
  #   - Zusätzlich sehen abgehakte Kacheln gedämpft aus (Abgehakt-Farbe, wie sie US-301
  #     voraussetzt) – aus dem UI-Entwurf, ohne Test, weil die Farbe den Zustand nur zusätzlich
  #     trägt.
  #     → keine (unbestimmt erlaubt)
  #
  # Übergangsregeln (gherkin-workshop, „Tiefe je Regel"; spezifiziert ist nur der Gutfall):
  #   - Eine gescheiterte Anfrage bleibt ohne Meldung und ohne Wiederholung – löst US-306 (MVP,
  #     Offline-Sync) ab; das sofortige Wandern bleibt.
  #   - Erneutes Übernehmen verwirft auch abgehakte Einträge, danach ist alles offen – löst
  #     US-301/US-307 (MVP: Übernehmen ergänzt statt zu ersetzen) ab.
  #   - Alphabetische Reihenfolge der offenen Einträge – löst US-302 (V1, Laufweg) ab.
  #
  # Querschnitts-Verträge: Bedienbarkeit per Finger (@NFR-accessibility-touch, ADR-S112-5) – die
  # Anmeldung der Einkaufsliste in Client/e2e/pages/touchTargetPages.ts bekommt die Zustände
  # „gemischt" (offene und abgehakte Kacheln) und „alles abgehakt" dazu. Abhaken gibt es nur auf
  # dieser Seite – kein Vertreter-Szenario für features/interaction.feature.
  #
  # Bekannte Grenzen (SKELETON, vom User so entschieden):
  #   - Scheitert eine Anfrage (Funkloch, Server), ist das Verhalten offen – es gibt keine Meldung
  #     und keine Wiederholung; spätestens Neuladen zeigt den Stand des Servers.
  #     → keine (unbestimmt erlaubt)
  #   - Neuladen, während eine Anfrage noch läuft, kann sie abbrechen; der Tipp ist dann verloren,
  #     die Kachel steht wieder, wo sie vorher war.
  #     → keine (unbestimmt erlaubt)
  #   - Wegnavigieren und Zurückkehren, während eine Anfrage noch läuft, kann den Stand von vor dem
  #     Tipp zeigen, bis zum nächsten Navigieren oder Neuladen.
  #     → keine (unbestimmt erlaubt)
  #   - Nach dem Abhaken rücken die Nachbarn sofort auf; ein schneller zweiter Tipp an dieselbe
  #     Stelle trifft die Nachbarkachel (sichtbar, per Zurückholen korrigierbar). Eine kurze
  #     Animation wie bei Bring! verhindert das – im SKELETON erlaubt, nicht gefordert.
  #     → keine (unbestimmt erlaubt)
  #   - Ohne Empfang lässt sich die Einkaufsliste nicht neu öffnen oder neu laden (US-306).
  # Bekannte Grenzen (SKELETON, im Workshop abgeleitet):
  #   - Kein Live-Abgleich: Was ein anderes Gerät abhakt oder zurückholt, erscheint erst nach
  #     Neuladen oder Navigieren.
  #     → keine (unbestimmt erlaubt)
  #   - Anders als US-803 („inzwischen anderswo vorgemerkt") hat der Fall „anderswo schon
  #     abgehakt" kein Szenario: Der Client tut dabei nichts Eigenes, das Ergebnis regelt „der
  #     zuletzt getippte Zustand gewinnt" (Regel oben).
  #   - Der Zeitpunkt des Tipps kommt von der Uhr des Geräts. Geht sie nach, verliert ihr später
  #     getippter Zustand gegen ein anderes Gerät.
  #     → keine (unbestimmt erlaubt)
  #   - Ein Tipp auf eine Kachel, deren Eintrag inzwischen durch Übernehmen ersetzt wurde (anderes
  #     Gerät, oder dasselbe, solange die Anfrage noch läuft), hat kein spezifiziertes Verhalten:
  #     Die Zutat fehlt danach, oder der neue Eintrag derselben Zutat wird abgehakt, weil er noch
  #     keinen Änderungszeitpunkt hat (selten; sichtbar unter „Abgehakt", per Tipp korrigierbar).
  #     → keine (unbestimmt erlaubt)
  #
  # Für den Workshop von US-306 (Offline-Verfügbarkeit, MVP):
  #   - Postausgang: je Eintrag merken, ob sein Zustand beim Server angekommen ist, und nicht
  #     bestätigte Anfragen wiederholen – auch über ein Neuladen hinweg.
  #   - Uhren verschiedener Geräte beim Vergleich der Tipp-Zeitpunkte.
  #
  # Hinweise für die Step-Implementierung (kein Verhalten): „zeigt die Einkaufsliste genau diese
  # Einträge in dieser Reihenfolge:" aus features/shopping-lists.feature bekommt die optionale
  # Spalte „Bereich" (offen | Abgehakt); Zeilen je Bereich in Anzeigereihenfolge. Fehlt die Spalte,
  # gelten alle Zeilen als offen – ebenso beim Step „zeigt die Einkaufsliste genau den Eintrag "X"
  # mit der Menge "Y"" (US-201): offen, kein Bereich „Abgehakt". Der Step prüft beide Bereiche vollständig: Er findet den Bereich
  # über seine sichtbare Überschrift mit exakt dem Text „Abgehakt"; gibt es keine Zeile „Abgehakt",
  # fehlt der Bereich samt Überschrift; der Leerzustand ist immer ausgeschlossen. „genau dieselben
  # Einträge in derselben Reihenfolge" vergleicht den Bereich mit. Den Hinweis „Alles abgehakt 🎉"
  # prüfen eigene Steps (sichtbarer Text, oberhalb der Überschrift „Abgehakt"). „Given … sind
  # nacheinander … abgehakt" muss streng aufsteigende Tipp-Zeitpunkte erzeugen, die alle vor den
  # späteren Klicks im Browser liegen (nicht in der Zukunft – sonst verwürfe der Server einen
  # späteren Klick als älter). „solange die Antwort für "X" aussteht" hält die Anfrage zum Eintrag
  # X zurück (Client/e2e/holdRequest.ts) – eingerichtet vor dem Klick auf X, freigegeben nach dem
  # Then, das „solange" nennt. Vor „ich die Seite neu lade" und vor einem Klick in der
  # Navigationsleiste wartet der Step, bis keine Abhak-Anfrage mehr aussteht (siehe Bekannte
  # Grenzen).

  Background:
    Given die Anwendung ist gestartet

  # @run-1 · Abhaken·Bereiche · Full-Stack
  @US-303-happy-path
  Scenario: Einen Eintrag abhaken
    Given das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl", "0,5 l Milch" und "Salz" ist vorgemerkt
    And die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    When ich zur Einkaufsliste navigiere
    And ich auf den offenen Eintrag "Mehl" klicke
    Then zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge:
      | Bereich  | Zutat | Menge   |
      | offen    | Eier  | 3 Stück |
      | offen    | Milch | 0,5 l   |
      | offen    | Salz  | –       |
      | Abgehakt | Mehl  | 250 g   |
    When ich in der Navigationsleiste auf "Vorgemerkt" klicke
    And ich in der Navigationsleiste auf "Einkaufsliste" klicke
    Then zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    When ich die Seite neu lade
    Then zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge

  # @run-1 · Abhaken·Bereiche · Full-Stack
  # Abhak-Reihenfolge Eier, Salz, Mehl ist weder alphabetisch noch umgekehrt – eine Sortierung
  # nach Namen statt nach Tipp-Zeitpunkt fiele auf.
  @US-303-happy-path
  Scenario: Zuletzt Abgehaktes steht im Bereich „Abgehakt" zuerst
    Given das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl", "0,5 l Milch" und "Salz" ist vorgemerkt
    And die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    When ich zur Einkaufsliste navigiere
    And ich auf den offenen Eintrag "Eier" klicke
    And ich auf den offenen Eintrag "Salz" klicke
    And ich auf den offenen Eintrag "Mehl" klicke
    Then zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge:
      | Bereich  | Zutat | Menge   |
      | offen    | Milch | 0,5 l   |
      | Abgehakt | Mehl  | 250 g   |
      | Abgehakt | Salz  | –       |
      | Abgehakt | Eier  | 3 Stück |
    When ich die Seite neu lade
    Then zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge

  # @run-3 · Abhaken·Sofort · Frontend-only
  # Ohne dieses Szenario bestünden die übrigen auch mit Warten und Sperre: Playwright wartet von
  # selbst, bis eine Kachel bedienbar ist. Erst „Eier", dann „Mehl": Die erwartete Reihenfolge
  # unter „Abgehakt" ist nicht alphabetisch – sofortiges Einsortieren nach Namen fiele auf.
  @US-303-happy-path
  Scenario: Abhaken wartet nicht auf den Server
    Given das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    And die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    When ich zur Einkaufsliste navigiere
    And ich auf den offenen Eintrag "Eier" klicke
    And ich auf den offenen Eintrag "Mehl" klicke, solange die Antwort für "Eier" aussteht
    Then zeigt die Einkaufsliste, solange die Antwort für "Eier" aussteht, genau diese Einträge in dieser Reihenfolge:
      | Bereich  | Zutat | Menge   |
      | offen    | Milch | 0,5 l   |
      | Abgehakt | Mehl  | 250 g   |
      | Abgehakt | Eier  | 3 Stück |
    When ich die Seite neu lade
    Then zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge

  # @run-4 · Zurückholen · Full-Stack
  # „Salz" kehrt in die Mitte zurück – „hinten anhängen" und „vorne einfügen" fielen beide auf.
  # Unter „Abgehakt" bleiben zwei Einträge in nicht-alphabetischer Reihenfolge – ein Umsortieren
  # des Rests fiele auf.
  @US-303-happy-path
  Scenario: Einen abgehakten Eintrag zurückholen
    Given das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl", "0,5 l Milch", "Salz" und "100 g Zucker" ist vorgemerkt
    And die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    And auf der Einkaufsliste sind nacheinander "Eier", "Salz" und "Milch" abgehakt
    When ich zur Einkaufsliste navigiere
    And ich auf den abgehakten Eintrag "Salz" klicke
    Then zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge:
      | Bereich  | Zutat  | Menge   |
      | offen    | Mehl   | 250 g   |
      | offen    | Salz   | –       |
      | offen    | Zucker | 100 g   |
      | Abgehakt | Milch  | 0,5 l   |
      | Abgehakt | Eier   | 3 Stück |
    When ich die Seite neu lade
    Then zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge

  # @run-5 · Alles abgehakt · Frontend-only
  @US-303-happy-path
  Scenario: Ist alles abgehakt, erscheint ein Hinweis
    Given das Rezept "Pfannkuchen" mit den Zutaten "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    And die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    And auf der Einkaufsliste ist "Mehl" abgehakt
    When ich zur Einkaufsliste navigiere
    And ich auf den offenen Eintrag "Milch" klicke
    Then sehe ich den Hinweis "Alles abgehakt 🎉"
    And liest ein Screenreader den Hinweis als "Alles abgehakt" vor
    And zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge:
      | Bereich  | Zutat | Menge |
      | Abgehakt | Milch | 0,5 l |
      | Abgehakt | Mehl  | 250 g |
    When ich die Seite neu lade
    Then sehe ich den Hinweis "Alles abgehakt 🎉"
    And zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge
    When ich auf den abgehakten Eintrag "Mehl" klicke
    Then sehe ich nicht den Hinweis "Alles abgehakt 🎉"
    And zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge:
      | Bereich  | Zutat | Menge |
      | offen    | Mehl  | 250 g |
      | Abgehakt | Milch | 0,5 l |

  # @run-2 · Übernehmen·Abgehakt · Full-Stack · Singleton
  # Deckt in einem Gutfall ab: abgehakt und wieder benötigt (Mehl, jetzt offen mit neuer Menge),
  # abgehakt und nicht mehr benötigt (Kartoffeln), offen und nicht mehr benötigt (Salz), neu
  # (Butter).
  @US-303-happy-path
  Scenario: Erneutes Übernehmen ersetzt auch abgehakte Einträge
    Given das Rezept "Pfannkuchen" mit den Zutaten "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    And das Rezept "Kartoffelsuppe" mit den Zutaten "1000 g Kartoffeln" und "Salz" ist vorgemerkt
    And das Rezept "Waffeln" mit den Zutaten "300 g Mehl" und "100 g Butter" existiert
    And die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    And auf der Einkaufsliste sind nacheinander "Mehl" und "Kartoffeln" abgehakt
    And danach ist "Kartoffelsuppe" nicht mehr vorgemerkt und "Waffeln" vorgemerkt
    When ich zur Vorgemerkt-Seite navigiere
    And ich auf "Auf die Einkaufsliste" klicke
    Then sehe ich die Einkaufsliste
    And zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge:
      | Zutat  | Menge |
      | Butter | 100 g |
      | Mehl   | 550 g |
      | Milch  | 0,5 l |
    When ich die Seite neu lade
    Then zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge

  # @run-4 · Zurückholen · Full-Stack
  # Fängt einen Abhak-Zeitpunkt ab, der beim zweiten Abhaken nicht neu gesetzt wird.
  @US-303-edge-case
  Scenario: Ein erneut abgehakter Eintrag steht im Bereich „Abgehakt" wieder zuerst
    Given das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    And die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    And auf der Einkaufsliste sind nacheinander "Eier" und "Mehl" abgehakt
    When ich zur Einkaufsliste navigiere
    And ich auf den abgehakten Eintrag "Eier" klicke
    And ich auf den offenen Eintrag "Eier" klicke
    Then zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge:
      | Bereich  | Zutat | Menge   |
      | offen    | Milch | 0,5 l   |
      | Abgehakt | Eier  | 3 Stück |
      | Abgehakt | Mehl  | 250 g   |
    When ich die Seite neu lade
    Then zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge

  # @run-4 · Zurückholen · Full-Stack
  @US-303-edge-case
  Scenario: Wird der letzte abgehakte Eintrag zurückgeholt, verschwindet der Bereich „Abgehakt"
    Given das Rezept "Pfannkuchen" mit den Zutaten "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    And die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    And auf der Einkaufsliste ist "Mehl" abgehakt
    When ich zur Einkaufsliste navigiere
    And ich auf den abgehakten Eintrag "Mehl" klicke
    Then zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge:
      | Zutat | Menge |
      | Mehl  | 250 g |
      | Milch | 0,5 l |
    When ich die Seite neu lade
    Then zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge

  # @run-1 · Abhaken·Bereiche · Full-Stack
  @US-303-edge-case
  Scenario: Abhaken zeigt weder Toast noch Ladeanzeige
    Given das Rezept "Pfannkuchen" mit den Zutaten "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    And die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    When ich zur Einkaufsliste navigiere
    And ich auf den offenen Eintrag "Mehl" klicke
    Then sehe ich, solange die Antwort für "Mehl" aussteht, weder einen Toast noch eine Ladeanzeige
    And sehe ich auch nach der Antwort keinen Toast

  # @run-1 · Abhaken·Bereiche · Full-Stack
  # Ohne die Regel verwürfe der Server den Tipp: Er wäre älter als das Übernehmen.
  @US-303-edge-case
  Scenario: Direkt nach dem Übernehmen zählt der erste Tipp, auch wenn die Uhr des Geräts nachgeht
    Given das Rezept "Pfannkuchen" mit den Zutaten "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    And die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    And die Uhr des Geräts geht fünf Minuten nach
    When ich zur Einkaufsliste navigiere
    And ich auf den offenen Eintrag "Mehl" klicke
    And ich die Seite neu lade
    Then zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge:
      | Bereich  | Zutat | Menge |
      | offen    | Milch | 0,5 l |
      | Abgehakt | Mehl  | 250 g |

  # @run-3 · Abhaken·Sofort · Frontend-only
  # Anders als „Abhaken wartet nicht auf den Server" wartet das Then die Antwort für „Mehl" ab –
  # und mit ihr das Neuladen der Liste, in der der Server „Eier" noch offen führt.
  @US-303-edge-case
  Scenario: Eine eintreffende Antwort verschiebt keine Kachel, deren Anfrage noch aussteht
    Given das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    And die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    When ich zur Einkaufsliste navigiere
    And ich auf den offenen Eintrag "Eier" klicke
    And ich auf den offenen Eintrag "Mehl" klicke, solange die Antwort für "Eier" aussteht
    Then zeigt die Einkaufsliste, nachdem die Antwort für "Mehl" eingetroffen ist und solange die Antwort für "Eier" aussteht, genau diese Einträge in dieser Reihenfolge:
      | Bereich  | Zutat | Menge   |
      | offen    | Milch | 0,5 l   |
      | Abgehakt | Mehl  | 250 g   |
      | Abgehakt | Eier  | 3 Stück |

  # @run-4 · Zurückholen · Full-Stack
  @US-303-edge-case
  Scenario: Zurückholen wartet nicht auf den Server
    Given das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    And die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    And auf der Einkaufsliste ist "Mehl" abgehakt
    When ich zur Einkaufsliste navigiere
    And ich auf den abgehakten Eintrag "Mehl" klicke
    Then zeigt die Einkaufsliste, solange die Antwort für "Mehl" aussteht, genau diese Einträge in dieser Reihenfolge:
      | Zutat | Menge   |
      | Eier  | 3 Stück |
      | Mehl  | 250 g   |
      | Milch | 0,5 l   |
    When ich die Seite neu lade
    Then zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge

  # @run-4 · Zurückholen · Full-Stack
  @US-303-edge-case
  Scenario: Zurückholen zeigt weder Toast noch Ladeanzeige
    Given das Rezept "Pfannkuchen" mit den Zutaten "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    And die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    And auf der Einkaufsliste ist "Mehl" abgehakt
    When ich zur Einkaufsliste navigiere
    And ich auf den abgehakten Eintrag "Mehl" klicke
    Then sehe ich, solange die Antwort für "Mehl" aussteht, weder einen Toast noch eine Ladeanzeige
    And sehe ich auch nach der Antwort keinen Toast

  # @run-4 · Zurückholen · Full-Stack
  @US-303-edge-case
  Scenario: Ein Vertipper lässt sich zurückholen, solange seine Anfrage noch läuft
    Given das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    And die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    When ich zur Einkaufsliste navigiere
    And ich auf den offenen Eintrag "Mehl" klicke
    And ich auf den abgehakten Eintrag "Mehl" klicke, solange die Antwort für "Mehl" aussteht
    Then zeigt die Einkaufsliste, solange die Antwort für "Mehl" aussteht, genau diese Einträge in dieser Reihenfolge:
      | Zutat | Menge   |
      | Eier  | 3 Stück |
      | Mehl  | 250 g   |
      | Milch | 0,5 l   |
    When ich die Seite neu lade
    Then zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge

  # @run-4 · Zurückholen · Full-Stack
  # Die Antworten kommen in umgekehrter Reihenfolge: Nur wenn Server und Gerät den älteren Tipp
  # verwerfen, steht „Mehl" vor und nach dem Neuladen offen.
  @US-303-edge-case
  Scenario: Treffen die Antworten zweier Tipps vertauscht ein, gilt trotzdem der letzte
    Given das Rezept "Pfannkuchen" mit den Zutaten "3 Stück Eier", "250 g Mehl" und "0,5 l Milch" ist vorgemerkt
    And die Zutaten der vorgemerkten Rezepte sind auf die Einkaufsliste übernommen
    When ich zur Einkaufsliste navigiere
    And ich auf den offenen Eintrag "Mehl" klicke
    And ich auf den abgehakten Eintrag "Mehl" klicke, solange die Antwort für "Mehl" aussteht
    And die Antwort auf den zweiten Tipp vor der auf den ersten eintrifft
    Then zeigt die Einkaufsliste genau diese Einträge in dieser Reihenfolge:
      | Zutat | Menge   |
      | Eier  | 3 Stück |
      | Mehl  | 250 g   |
      | Milch | 0,5 l   |
    When ich die Seite neu lade
    Then zeigt die Einkaufsliste genau dieselben Einträge in derselben Reihenfolge

  # @run-5 · Alles abgehakt · Frontend-only
  @US-303-edge-case
  Scenario: Auf einer leeren Einkaufsliste erscheint kein „Alles abgehakt"
    Given die Einkaufsliste ist leer
    When ich zur Einkaufsliste navigiere
    Then sehe ich den Hinweis "Die Einkaufsliste ist leer." und den Link "Zu den vorgemerkten Rezepten"
    And sehe ich nicht den Hinweis "Alles abgehakt 🎉"
