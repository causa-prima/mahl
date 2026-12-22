# Szenario 5 – Das Kochen am Abend

> Teil von [docs/stories/user-stories.md](../docs/stories/user-stories.md).

## Inhalt

- Szenario-Narrativ (Auswahl, Kochmodus, Skalierung, Bewertung)
- US-501 (Vorgemerkt als Startseite) [OBSOLET]
- US-502 (Smarte Sortierung) [V1]
- US-503 (Entscheidungs-Hilfe) [V2]
- US-504 (Einkaufs-Warnung) [V2]
- US-505 (Zutaten-Übersicht) [OBSOLET]
- US-506 (Kochen starten) [V1]
- US-507 (Koch-Start aus Suche) [OBSOLET]
- US-508 (Kochmodus) [V1]
- US-509 (Schritt-Zutaten) [V1]
- US-510 (Quelle erfassen und öffnen) [MVP]
- US-511 (Ad-Hoc Skalierung) [V1]
- US-512 (Koch-Historie & Undo) [V2]
- US-513 (Rezept-Bewertung) [PARKING]
- US-514 (Sub-Rezepte) [OBSOLET]
- US-515 (Bewertungs-Historie & Erinnerung) [PARKING]
- US-516 (Intelligenter Wach-Modus) [V1]
- US-517 (Zeit-Tracking & Optimierung) [PARKING]
- US-518 (Vorlauf-Hinweis) [PARKING]
- US-519 (Schritt-Timer) [PARKING]

---

### Szenario 5: Das Kochen am Abend
> "Endlich Feierabend. Doch schon spät geworden, da muss ich gleich anfangen zu kochen. War für heute irgendetwas spezielles eingeplant? Ich schau mal die Liste durch.. mhm, gestern gab's schon Nudeln, also heute nicht nochmal. Dann bleibt nur Flammkuchen oder das Chili - für den Flammkuchen ist es jetzt aber schon zu spät, also das Chili. Okay, erstmal schauen, ob wir alles da haben. Ja, sieht gut aus, also los geht's! Erstmal Zwiebeln und Knoblauch schneiden, dann in Öl anbraten. Wie? Nein, ich koche gerade, da kann ich nicht mit Uno spielen. Du willst helfen? Du darfst hier umrühren, aber pass bitte auf, dass nichts daneben geht. Okay, wo war ich? Ach ja, Bohnen und Mais abgießen und in den Topf. Jetzt soll es erstmal köcheln. Da kann ich schonmal etwas aufräumen. So, erledigt. Nächster Schritt? Ah ja, nochmal abschmecken und Petersilie dazugeben. Schmeckt soweit, dann kann ja der Tisch gedeckt werden. Kinder, das Essen ist fertig!"

**Abgeleitete User Stories:**

*   **US-501 (Vorgemerkt als Startseite) [OBSOLET]:** Aufgelöst in US-001 und US-803. Ursprünglich: Als *pragmatischer Koch* möchte ich als Startseite die aktuellen *Vormerkungen* als einfache Liste sehen, um schnell Zugriff auf die geplanten Gerichte zu haben – Akzeptanzkriterium „Dashboard zeigt Rezepte des aktuellen Zeitraums".
    *   **Verbleib:** Die Startseite (Rezept für heute, sonst die Vorgemerkt-Seite) ist die MVP-Stufe von US-001. Die Vormerkungen des aktuellen Zeitraums zeigt die Wochendarstellung der MVP-Stufe von US-803.

*   **US-502 (Smarte Sortierung) [V1]:** Als *pragmatischer Koch* möchte ich, dass die Vorgemerkt-Seite automatisch nach Eignung für heute sortiert ist.
    *   **Akzeptanzkriterien:**
        *   Sortierung priorisiert Rezepte, die *Tagesregeln* erfüllen, VOR Rezepten, die nur *Globale Regeln* erfüllen.

*   **US-503 (Entscheidungs-Hilfe) [V2]:** Als *pragmatischer Koch* möchte ich auf Wunsch sehen, warum ein Gericht vorgeschlagen wird (z.B. "Muss weg", "Passt zur Zeit"), um die Entscheidung besser nachvollziehen zu können.
    *   **Akzeptanzkriterien:**
        *   Info-Icon oder Text erklärt den Grund für die Sortierung.

*   **US-504 (Einkaufs-Warnung) [V2]:** Als *pragmatischer Koch* möchte ich bei meinen *Vormerkungen* gewarnt werden, wenn für ein geplantes Rezept noch Zutaten auf der Einkaufsliste offen sind, damit ich nicht anfange zu kochen und dann Zutaten fehlen.
    *   **Akzeptanzkriterien:**
        *   Visueller Indikator an der *Vormerkung*, falls zugehörige Items auf der Einkaufsliste noch nicht "erledigt" sind.
        *   Warnung beim Starten des Kochmodus, falls Zutaten fehlen.

*   **US-505 (Zutaten-Übersicht) [OBSOLET]:** Aufgelöst in US-602, US-607 und US-508. Ursprünglich: Als *pragmatischer Koch* möchte ich vor dem Kochen (im Rezept-View und als erste Seite im Kochmodus) eine Gesamtliste aller Zutaten sehen, um sicherzustellen, dass alles bereitsteht.
    *   **Verbleib:** Die Detailansicht zeigt die Zutatenliste seit US-602 (SKELETON); als Aggregat der Schritt-Zutaten ist sie Akzeptanzkriterium von US-607 (MVP). Die Zutaten-Übersicht als erste Seite des Kochmodus ist Akzeptanzkriterium von US-508 (V1).

*   **US-506 (Kochen starten) [V1]:** Als *pragmatischer Koch* möchte ich aus einer *Vormerkung* oder spontan aus der Rezept-Detailansicht heraus den Kochmodus starten, wobei das Gericht als "gekocht" festgehalten wird.
    *   **Akzeptanzkriterien:**
        *   Button "Jetzt kochen" an jeder *Vormerkung* und in der Rezept-Detailansicht (auch ohne *Vormerkung*).
        *   Startet Kochmodus.
        *   Beim Start aus einer *Vormerkung* wird diese entfernt.
        *   Ein neuer Eintrag in der globalen *Koch-Historie* wird angelegt (Datum + Rezept).
        *   Ein versehentlicher Start lässt sich in derselben Stufe rückgängig machen: Die *Vormerkung* kommt samt Tag und *Planungs-Portion* zurück, der Eintrag in der *Koch-Historie* entfällt.
    *   **Im Workshop zu klären (gemeinsam mit US-512):** Tendenz des Users: beim Start als gekocht festhalten, Umkehr z.B. als Rückgängig-Hinweis wie beim Entfernen einer Vormerkung. Alternative: erst beim Abschließen des Kochmodus festhalten („Kochen abschließen", US-517) – dann braucht der Start keine Umkehr, aber wer den Kochmodus nie abschließt, hinterlässt weder Historie noch eine entfernte Vormerkung. Außerdem: Welche Portion hält die *Koch-Historie* fest? Laut Glossar enthält der Eintrag die *Planungs-Portion*, das Kriterium oben nennt nur Datum und Rezept; wer im Kochmodus umrechnet (US-511, nur Anzeige), kocht eine andere Menge als geplant.

*   **US-507 (Koch-Start aus Suche) [OBSOLET]:** Aufgelöst in US-506. Ursprünglich: Als *pragmatischer Koch* möchte ich auch aus der allgemeinen Rezept-Liste/Suche heraus den Kochmodus starten können (z.B. für spontanes Kochen ohne Planung).
    *   **Verbleib:** Der Start aus der Rezept-Detailansicht ohne *Vormerkung* ist Akzeptanzkriterium von US-506 (V1).

*   **US-508 (Kochmodus) [V1]:** Als *pragmatischer Koch* möchte ich eine Schritt-für-Schritt-Ansicht haben, die mir genau sagt, was ich jetzt tun muss ("Zwiebeln schneiden"), damit ich auch nach Unterbrechungen (Uno spielen) sofort weiß, wo ich war.
    *   **Akzeptanzkriterien:**
        *   Vollbild-Modus.
        *   Erste Seite ist die Zutaten-Übersicht (Gesamtliste aller Zutaten), damit vor dem Start alles bereitsteht.
        *   Navigation zwischen Schritten (Vor/Zurück).
        *   Aktueller Schritt ist hervorgehoben.

*   **US-509 (Schritt-Zutaten) [V1]:** Als *pragmatischer Koch* möchte ich bei jedem Schritt sehen, welche Zutaten *genau jetzt* benötigt werden, damit ich nicht in der langen Gesamtliste suchen muss.
    *   **Akzeptanzkriterien:**
        *   Pro Schritt werden nur die zugeordneten Zutaten angezeigt.
        *   Mengen sind auf die *Planungs-Portion* skaliert.

*   **US-510 (Quelle erfassen und öffnen) [MVP]:** Als *Rezept-Sammler* möchte ich die Quelle eines Rezepts festhalten, und als *pragmatischer Koch* möchte ich sie direkt öffnen können, um im Zweifel Details im Original nachzulesen.
    *   **Akzeptanzkriterien:**
        *   Die Quelle besteht aus einem Freitext (z.B. „Blitzrezepte, S. 106", „Rezept von Marc", „Ricotta-Packung"), keiner, einer oder mehreren URLs und angehängten Bildern – jeder Teil ist optional.
        *   Beim Anlegen (US-602) und Bearbeiten (US-614) eines Rezepts lassen sich Freitext und URLs eintragen und Bilder hochladen oder mit der Kamera aufnehmen.
        *   Link zur Quell-URL öffnet sich in einem neuen Browser-Tab.
        *   Angehängte Dateien/Bilder können in einer Vorschau geöffnet werden.

*   **US-511 (Ad-Hoc Skalierung) [V1]:** Als *pragmatischer Koch* möchte ich die Portionsanzahl (Standard: "Personen") direkt im Kochmodus ändern können (z.B. "heute essen 5 statt 4 Personen"), wobei alle Mengen sofort umgerechnet werden.
    *   **Akzeptanzkriterien:**
        *   Eingabefeld für die Portion im Kochmodus (Default-Einheit: "Personen"); Startwert ist die *Planungs-Portion* der *Vormerkung* (US-803), ohne Vormerkung die *Basis-Portion*.
        *   Alle Zutatenmengen aktualisieren sich sofort.
        *   Die Änderung gilt nur für die Anzeige im Kochmodus – gespeichert wird nichts; Planung und Einkauf sind dann schon erledigt.

*   **US-512 (Koch-Historie & Undo) [V2]:** Als *pragmatischer Koch* möchte ich ein versehentlich als "gekocht" markiertes Gericht wieder als *Vormerkung* zurückholen können, falls sich der Plan spontan geändert hat.
    *   **Akzeptanzkriterien:**
        *   Liste der gekochten Gerichte des aktuellen Tages einsehbar.
        *   Funktion "Nicht gekocht" merkt ein Rezept wieder vor (*Vormerkung*).
    *   **Abgrenzung:** Die Umkehr unmittelbar nach einem versehentlichen Start gehört zu US-506 (V1); hier geht es um den späteren Weg über die Liste des Tages. Gemeinsamer Workshop mit US-506.

*   **US-513 (Rezept-Bewertung) [PARKING]:** Als *pragmatischer Koch* möchte ich nach dem Essen das Rezept für einzelne Profile bewerten (z.B. "Kind 1: schmeckt nicht"; drei Stufen statt Sterne, siehe Glossar *Bewertung*), damit die App beim nächsten Mal bessere Vorschläge macht.
    *   **Akzeptanzkriterien:**
        *   Bewertungs-Dialog über Button am Rezept aufrufbar.
        *   Bewertung in drei Stufen pro *Esser-Profil*.
        *   Anzeige einer Zusammenfassung der vergebenen Bewertungen (wie sie aus drei Stufen gebildet wird, klärt der Workshop).
        *   Einzelne Bewertungen über Button anzeig- und änderbar.
        *   Die Bewertung wird ein Faktor der *Sortier-Regeln* (US-702), z.B. „Bevorzuge hohe Bewertung".

*   **US-514 (Sub-Rezepte) [OBSOLET]:** Aufgelöst in US-603. Ursprünglich: Als *pragmatischer Koch* möchte eingebettete Rezepte einfach zubereitet. – Akzeptanzkriterien „Schritte von als "Zutat" ausgewählten Rezepten können optional im Kochmodus als Teil des aktuellen Rezepts angezeigt werden."
    *   **Verbleib:** Die Anzeige der Sub-Rezept-Schritte im Kochmodus ist Akzeptanzkriterium von US-603 (V2).

*   **US-515 (Bewertungs-Historie & Erinnerung) [PARKING]:** Als *pragmatischer Koch* möchte ich an die Bewertung erinnert werden und eine Historie der Bewertungen pro Profil sehen, um schwankende Vorlieben (z.B. bei Kindern) besser einschätzen zu können.
    *   **Akzeptanzkriterien:**
        *   Speicherung einer Bewertungshistorie (Datum + Wertung) pro *Esser-Profil*.
        *   Push-Benachrichtigung zur ca. 30 Min. nach Beenden des Kochmodus (oder Display-Aus).
        *   Klick auf Benachrichtigung öffnet Dialog zur schnellen Bewertung für alle Profile.
        *   Auswertung zeigt Verlauf/Trend anstatt nur Durchschnitt.

*   **US-516 (Intelligenter Wach-Modus) [V1]:** Als *pragmatischer Koch* möchte ich, dass das Display während der aktiven Zubereitung an bleibt, damit ich es nicht mit schmutzigen Händen entsperren muss.
    *   **Akzeptanzkriterien:**
        *   Wake-Lock ist im Kochmodus aktiv.
        *   Dauer des Wake-Locks beschränkt auf `Vorbereitungszeit + Kochzeit` (oder `Gesamtzeit`), danach System-Timeout (Akku-Schutz).
    *   **Offen:** Welche Zeitfelder es gibt, klärt die offene Frage zum Zeitmodell in `docs/open-questions.md` – auch, ob das Display während der Wartezeiten an bleibt.

*   **US-517 (Zeit-Tracking & Optimierung) [PARKING]:** Als *pragmatischer Koch* möchte ich, dass die App misst, wie lange ich für ein Rezept brauche, damit die Zeitangabe stimmt, ohne dass ich sie pflege.
    *   **Akzeptanzkriterien:**
        *   Der Kochmodus misst je Kochvorgang die Zeit, in der man arbeitet – vom Start bis zum Abschluss. Der letzte Schritt trägt statt „Weiter" gut sichtbar „Kochen abschließen", damit das Ende nicht vergessen wird.
        *   Wartezeiten, in denen etwas ohne Aufsicht backt, gart oder geht (oft am Ende, wenn niemand mehr die App öffnet), werden nicht gemessen, sondern von Hand erfasst; sie zählen nicht zur gemessenen Zeit, stehen aber daneben.
        *   Ab genug Messungen zeigt das Rezept die Zeit als „ca. X Minuten" (Median) samt Spanne; bis dahin gilt die von Hand erfasste Zeit (US-610).
        *   Weicht eine neue Messung stark vom Median ab, warnt die App sofort und bietet passende Aktionen an (verwerfen, korrigieren, übernehmen), damit die Datenbasis sauber bleibt.
        *   Eine Historie der Messungen je Rezept lässt sich bearbeiten: ein Kochvorgang mit Unterbrechung wird korrigiert oder gelöscht.
        *   Begriffe, Zusammenspiel mit US-610/US-611/US-617 und Wartezeiten mitten im Rezept: offene Frage zum Zeitmodell in `docs/open-questions.md`, fällig im Workshop von US-610.
        *   Bewusst nicht je Schritt gemessen: Schritte laufen oft parallel („In der Zwischenzeit …" – in 18 von 114 Rezepten der bisherigen Sammlung). Die Verweildauer eines Schritts sagt dann nichts über seine Dauer – während des Backens steht man längst beim nächsten Schritt –, die Summe aller Verweildauern ist aber genau die Gesamtdauer.

*   **US-518 (Vorlauf-Hinweis) [PARKING]:** Als *Feierabend-Planer* möchte ich sehen, welche vorgemerkten Rezepte schon am Vortag oder Stunden vorher begonnen werden müssen (Teig über Nacht, Kühlzeit), damit ich rechtzeitig anfange.
    *   **Akzeptanzkriterien:**
        *   Ein Rezept kann einen Vorlauf tragen (z.B. „am Vortag", „12 Stunden").
        *   Rezepte mit Vorlauf sind auf der Vorgemerkt-Seite hervorgehoben. Eine Erinnerung zu einem Zeitpunkt ist nicht vorgesehen.
    *   **Im Workshop zu klären:** Ab MVP können *Vormerkungen* einen Tag tragen – ob damit eine Erinnerung zum Beginn des Vorlaufs sinnvoll wird.
    *   **Anlass:** In der bisherigen Sammlung u.a. Pizzateig (24 h), Coleslaw (12 h), Cheesecake und Frankfurter Kranz (über Nacht bzw. am Vorabend).

*   **US-519 (Schritt-Timer) [PARKING]:** Als *pragmatischer Koch* möchte ich bei einem Schritt mit Wartezeit („20 Minuten backen") einen Timer im Kochmodus starten, damit ich währenddessen etwas anderes tun kann.
    *   **Akzeptanzkriterien:**
        *   Timer startbar aus dem Kochmodus; nach Ablauf ein deutliches Signal.
    *   **Abwägung:** Meist stellt man den Timer direkt an Herd oder Ofen – ein eigener Timer lohnt nur in manchen Fällen.
