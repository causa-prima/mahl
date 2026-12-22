# User Stories & Szenarien

Dieses Dokument ist der **Index**: Vision, Personas, Priorisierung – plus Navigation zu den per-Szenario-Dateien in `docs/stories/`.
Einzelne User-Story-Beschreibungen und Akzeptanzkriterien stehen in der jeweiligen Szenario-Datei.

## Vision & Mission

**Vision (Das Zielbild)**
> "Mahl befreit den Familienalltag von der mentalen Last der Essensplanung und macht gesunde, abwechslungsreiche Ernährung zum stressfreien Selbstläufer."

**Mission (Der Auftrag)**
> "Wir entwickeln einen intelligenten Assistenten, der die Lücke zwischen Planung, Einkauf und Kochen schließt. Wir eliminieren Entscheidungsmüdigkeit durch smarte Vorschläge, optimieren den Einkauf durch Kontext-Wissen und führen entspannt durch die Zubereitung - immer mit dem Ziel, Zeit zu sparen und Verschwendung zu vermeiden."

## Priorisierung (Tags)

*   **[SKELETON]:** Technischer Durchstich – Architektur End-to-End beweisbar, noch kein echter Nutzer-Nutzen. Legt die Grundlage für alle weiteren Phasen.
*   **[MVP]:** App ist für den primären Use Case nutzbar: Wochenplan von Hand erstellen (vormerken, auf Tage verteilen), Einkaufsliste erstellen, Einkaufen gehen. Ohne MVP-Features kann Mahl nicht ernsthaft genutzt werden.
*   **[V1]:** App ist komfortabel nutzbar. Ohne V1-Features ist Mahl mühsam aber nicht kaputt. Enthält u.a. Planungs-Wizard mit automatischen Vorschlägen und Regeln, Kochmodus, Rezept-Suche und Tagesregeln.
*   **[V2]:** App ist poliert und vollständig. Seltene aber wertvolle Szenarien sind abgedeckt – kein Alltags-Blocker, aber echter Mehrwert.
*   **[PARKING]:** Gute Idee, kein Commitment. Kohärent mit der Vision, aber ohne definierten Implementierungszeitpunkt. Wird aufgenommen wenn der konkrete Bedarf entsteht.

---

## Personas

Basierend auf den Szenarien haben wir folgende Rollen identifiziert:

*   **Der Feierabend-Planer (Planung):** Plant abends, wenn die Energie niedrig ist. Braucht Automatisierung und intelligente Vorschläge, um Entscheidungen zu minimieren.
*   **Der eilige Einkäufer (Einkauf Single):** Kauft unter Zeitdruck (Mittagspause). Braucht Kontextinformationen ("Wofür ist das?") für schnelle Entscheidungen im Laden.
*   **Der Familien-Einkäufer (Einkauf Gruppe):** Kauft mit Kindern ein. Braucht Robustheit gegen Fehlbedienung (Undo) und Übersicht.
*   **Der pragmatische Koch (Zubereitung):** Kocht unter Zeitdruck und mit Ablenkungen. Braucht klare Führung und schnelle Entscheidungshilfen.
*   **Der Rezept-Sammler (Verwaltung):** Pflegt die Datenbank. Braucht Import-Tools und einfache Pflege für hohe Datenqualität.

---

## Szenarien

Jedes Szenario hat eine eigene Datei unter `docs/stories/`. US-ID-Präfix korreliert mit der Szenario-Nummer (US-1xx → Szenario 1, …, US-9xx → Szenario 9; Ausnahme: US-001 in Szenario 0).

| Datei | Thema | User Stories |
|-------|-------|--------------|
| [Szenario 0 – App-Start](stories/szenario_0_app-start.md) | Kontext, Geräte-spezifische Startseite | US-001 |
| [Szenario 1 – Planung](stories/szenario_1_planung.md) | Feierabend-Planung mit Wizard | US-101 … US-110 |
| [Szenario 2 – Vorrats-Check](stories/szenario_2_vorratscheck.md) | Pantry-Check, Mengen-Anpassung, Fix-Einträge, Ziel-Mengen | US-201 … US-204 |
| [Szenario 3 – Einkauf](stories/szenario_3_einkauf.md) | Eiliger Einkauf, Non-Food, Offline | US-301 … US-307 |
| [Szenario 4 – Familien-Einkauf](stories/szenario_4_familien-einkauf.md) | Undo (aufgelöst in US-303), Live-Sync | US-401, US-402 |
| [Szenario 5 – Kochen](stories/szenario_5_kochen.md) | Kochmodus, Skalierung, Bewertung | US-501 … US-519 |
| [Szenario 6 – Rezept-Erfassung](stories/szenario_6_rezept-erfassung.md) | Import, Pflege, Sub-Rezepte | US-601 … US-622 |
| [Szenario 7 – Regeln & Setup](stories/szenario_7_regeln-setup.md) | Harte/Weiche Regeln, Fallback | US-701, US-702, US-703 |
| [Szenario 8 – Resteverwertung](stories/szenario_8_resteverwertung.md) | Rezept-Liste, Suche, Plan-Anpassung | US-801 … US-804 |
| [Szenario 9 – Datenpflege](stories/szenario_9_datenpflege.md) | Stammdaten, Einheiten, Backup, Tag-Hierarchie | US-901 … US-910 |

**Story → Szenario-Datei finden:** US-Präfix nehmen und die passende Zeile in der Tabelle wählen. Alternativ: `Grep "US-904" docs/stories/` liefert die Datei direkt.

---

<a id="UST-index"></a>
## Fachlicher Index (Entität × Operation)

Die Szenario-Dateien ordnen Stories nach Erzählung; dieselbe Operation auf derselben Sache steht so oft in mehreren Dateien und Stufen. Dieser Index ordnet sie nach dem, was sie tun: Jede Zeile nennt eine Entität (Glossar-Begriff), eine Operation und alle Stories, die sie ausführen – auch obsolete, deren Grabstein sagt, wohin der Inhalt ging. Die Stufe steht nur in der Szenario-Datei, nicht hier.

**Wozu:** Vor einem Gherkin-Workshop legt der Schritt „Verwandte Stories" (Skill `gherkin-workshop`) die Stories mit gleicher oder umgekehrter Operation auf derselben Entität vor – damit eine Story nicht still das Kriterium einer anderen übernimmt oder einen bewussten Aufschub aufhebt.

**Pflege:** Jede neue Story bekommt mindestens eine Zeile; ändert sich der Schnitt einer Story, ändern sich ihre Zeilen mit. Operationen nur aus dieser Liste: anlegen, ändern, löschen, archivieren, wiederherstellen, abhaken, zurückholen, zuordnen, erzeugen (automatisch), zusammenführen, sortieren, filtern, anzeigen, messen, exportieren, importieren.

<a id="UST-umkehrpaare"></a>
**Umkehrpaare** (eine Operation macht die andere rückgängig):

| Operation | Umkehr |
|-----------|--------|
| anlegen | löschen |
| erzeugen | löschen |
| archivieren | wiederherstellen |
| löschen | wiederherstellen |
| abhaken | zurückholen |
| exportieren | importieren |

<a id="UST-index-tabelle"></a>
| Entität | Operation | Stories |
|---------|-----------|---------|
| Rezept | anlegen | US-602, US-601, US-622, US-621 |
| Rezept | ändern | US-614, US-612, US-622 |
| Rezept | archivieren | US-616 |
| Rezept | wiederherstellen | US-616, US-615 |
| Rezept | löschen | US-616 |
| Rezept | anzeigen | US-801, US-804 |
| Rezept | filtern | US-802, US-804, US-102 |
| Schritt | anlegen | US-602, US-605, US-614, US-606 |
| Schritt | ändern | US-614, US-605, US-606, US-617, US-618 |
| Schritt | löschen | US-614, US-605, US-606 |
| Schritt | sortieren | US-606 |
| Schritt | zusammenführen | US-606 |
| Rezept-Zutat | anlegen | US-602, US-607, US-604, US-603, US-622 |
| Rezept-Zutat | ändern | US-607, US-614, US-604, US-619, US-620 |
| Rezept-Zutat | löschen | US-607, US-614 |
| Rezept-Zutat | anzeigen | US-509, US-505, US-618, US-613 |
| Quelle | anlegen | US-510, US-602, US-601 |
| Quelle | ändern | US-510, US-614 |
| Quelle | anzeigen | US-510 |
| Zubereitungszeit | ändern | US-610, US-611, US-617 |
| Zubereitungszeit | messen | US-517 |
| Zutat | anlegen | US-904, US-607, US-622 |
| Zutat | ändern | US-904, US-906, US-204 |
| Zutat | löschen | US-904, US-602, US-616, US-908 |
| Zutat | zusammenführen | US-908 |
| Zutaten-Alias | anlegen | US-905, US-604, US-908 |
| Zutaten-Alias | ändern | US-905 |
| Zutaten-Alias | löschen | US-905 |
| Umrechnungsfaktor | anlegen | US-902 |
| Umrechnungsfaktor | ändern | US-902 |
| Rezept-Tag | anlegen | US-609 |
| Rezept-Tag | ändern | US-609 |
| Rezept-Tag | löschen | US-609 |
| Rezept-Tag | zuordnen | US-609, US-608 |
| Rezept-Tag | erzeugen | US-608 |
| Zutaten-Tag | anlegen | US-904 |
| Zutaten-Tag | ändern | US-904, US-901 |
| Zutaten-Tag | löschen | US-904 |
| Zutaten-Tag | zuordnen | US-904, US-302 |
| Laufweg-Gruppe | anlegen | US-302, US-907 |
| Laufweg-Gruppe | sortieren | US-302, US-907 |
| Vormerkung | anlegen | US-803, US-101, US-105, US-110 |
| Vormerkung | ändern | US-803, US-110, US-103, US-106 |
| Vormerkung | löschen | US-803, US-506, US-507 |
| Vormerkung | wiederherstellen | US-506, US-512 |
| Vormerkung | anzeigen | US-803, US-501, US-001, US-504, US-518, US-503 |
| Vormerkung | sortieren | US-502 |
| Planungs-Entwurf | erzeugen | US-101, US-105, US-102, US-107, US-104, US-103, US-109 |
| Planungs-Entwurf | ändern | US-101, US-110 |
| Planungs-Entwurf | löschen | US-101 |
| Planungs-Entwurf | anzeigen | US-503 |
| Regel | anlegen | US-701, US-702, US-703, US-107, US-104, US-108 |
| Regel | ändern | US-701, US-702, US-104 |
| Regel | löschen | US-701, US-702, US-104, US-109 |
| Einkaufslisten-Eintrag | anlegen | US-201, US-301, US-307, US-203, US-603, US-906, US-204 |
| Einkaufslisten-Eintrag | ändern | US-202, US-301, US-201, US-204, US-306 |
| Einkaufslisten-Eintrag | löschen | US-201, US-202 |
| Einkaufslisten-Eintrag | abhaken | US-303, US-201, US-306, US-402, US-203 |
| Einkaufslisten-Eintrag | zurückholen | US-303, US-401, US-203 |
| Einkaufslisten-Eintrag | anzeigen | US-301, US-304, US-305, US-504 |
| Einkaufslisten-Eintrag | sortieren | US-302, US-907 |
| Kochmodus | anlegen | US-506, US-507 |
| Kochmodus | anzeigen | US-508, US-509, US-511, US-516, US-519, US-514, US-603, US-505 |
| Kochmodus | messen | US-517 |
| Koch-Historie | anlegen | US-506, US-507 |
| Koch-Historie | löschen | US-506, US-512 |
| Koch-Historie | anzeigen | US-512 |
| Bewertung | anlegen | US-513 |
| Bewertung | ändern | US-513 |
| Bewertung | anzeigen | US-513, US-515 |
| Profil | anlegen | US-903 |
| Startseite | anzeigen | US-001, US-501 |
| Backup | exportieren | US-909 |
| Backup | importieren | US-910 |
