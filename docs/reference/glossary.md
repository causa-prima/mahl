# Glossar & Fachliches Domänenmodell

<!--
wann-lesen: Bei jedem Benennen von Typen, Variablen, Methoden oder Endpoints – Begriffe aus diesem Glossar sind im Code bindend
kritische-regeln:
  - Nur die hier definierten deutschen/englischen Begriffe verwenden (Ubiquitous Language)
  - Synonyme (z.B. "Möhre" statt "Karotte") sind kein gültiger Code-Name
-->

<a id="GLO-inhalt"></a>
## Inhalt

| Abschnitt | Domäne | Enthaltene Begriffe |
|-----------|--------|---------------------|
| [Zutaten & Einheiten](#GLO-zutaten-einheiten) | Stammdaten | Zutat, Zutaten-Modifizierer, Zutaten-Alias, Basiseinheit, Umrechnungsfaktor, Non-Food-Item |
| [Rezepte](#GLO-domaene-rezepte) | Rezeptverwaltung | Rezept, Rezept-Variante, Zubereitungszeit, Rezept-Zutat, Zutatenzeile, Sub-Rezept, Schritt (Anweisung), Basis-Portion, Planungs-Portion, Import-Pool, Koch-Historie, Kochmodus, Quelle, Bewertung |
| [Planung](#GLO-domaene-planung) | Wochenplanung | Planungs-Entwurf, Vormerkung, Harte Regel, Sortier-Regel, Fallback-Strategie, Esser-Profil, Slot, Globale/Tages-/Session-Regel |
| [Einkauf](#GLO-domaene-einkauf) | Einkaufsliste | Einkaufsliste, Einkaufslisten-Eintrag, Fix-Eintrag, Laufweg-Gruppe |
| [Klassifizierung](#GLO-domaene-klassifizierung) | Taxonomie | Tag (Rezept-Tag, Zutaten-Tag; DAG-Struktur ab US-901) |
| [Betrieb](#GLO-betrieb) | Datensicherung | Backup |
| [Oberfläche](#GLO-oberflaeche) | Seiten & Bedienelemente | Zutaten-/Rezepte-/Vorgemerkt-Seite, Zutaten-/Rezept-Liste, Detailansicht, Direktlink, Navigationsleiste, Startseite, Leerzustand, Zutatenfeld, Schrittfeld, Pflichtangabe, Nachfrage, Sperrmeldung |

Dieses Dokument definiert die **Ubiquitäre Sprache** (Ubiquitous Language) für das Projekt "Mahl". Diese Begriffe sind in allen Anforderungen, User Stories und im Code bindend zu verwenden.

**Sprach-Konvention:** In Dokumentation und User Stories: Deutsch. In Code-Identifiern (Klassen, DTOs, Endpoints, Variablen): Englisch. Format der Einträge: `Deutscher Begriff (EnglishIdentifier)` – der englische Term ist der Code-Name.

<a id="GLO-zutaten-einheiten"></a>
## Kern-Domäne: Zutaten & Einheiten

<a id="GLO-zutat"></a>
### Zutat (Ingredient)
Die abstrakte Stammdaten-Repräsentation eines Lebensmittels.
*   **Eigenschaften:** Eindeutiger *Hauptname*, definierte *Basiseinheit*, Liste von *Tags*, Liste erlaubter *Modifizierer*.
*   **Flag "Immer vorrätig":** Markierung für Artikel, die standardmäßig nicht auf die *Einkaufsliste* kommen (z.B. Salz, Öl), es sei denn, sie werden explizit gefordert.
*   **Beispiel:** "Weizenmehl Type 405".

<a id="GLO-zutaten-modifizierer"></a>
### Zutaten-Modifizierer (Ingredient Modifier)
Eine Eigenschaft, die den Zustand oder die Verarbeitungsform einer *Zutat* konkretisiert.
*   **Zweck:** Ermöglicht die Unterscheidung von Varianten ohne separate Stammdaten-Einträge.
*   **Beispiel:** Zutat "Tomaten (Dose)" -> Modifizierer: "stückig", "passiert", "ganz".
*   **Zwei Arten:** Ein *Produkt-Modifizierer* bezeichnet einen anderen Artikel im Laden ("stückig", "TK", "getrocknet") und trennt Einträge auf der *Einkaufsliste*. Ein *Zubereitungshinweis* beschreibt, wie die Zutat ins Rezept geht ("weich", "geschmolzen", "gehackt"), und trennt nicht.

<a id="GLO-zutaten-alias"></a>
### Zutaten-Alias (Ingredient Alias)
Ein alternativer Suchbegriff, der auf genau eine *Zutat* verweist.
*   **Zweck:** Mapping beim Import und Fehlertoleranz bei der Suche.
*   **Beispiel:** "Karotte", "Möhre" -> mappen beide auf Zutat "Karotte".

<a id="GLO-basiseinheit"></a>
### Basiseinheit (Base Unit)
Die kanonische Einheit, in der eine *Zutat* systemintern gespeichert und auf der *Einkaufsliste* aggregiert wird.
*   **Regel:** Alle *Rezept-Zutaten* müssen in diese Einheit umrechenbar sein.
*   **UI-Label:** Im Nutzer-Interface heißt das Feld „Einheit“ (nicht „Basiseinheit“). Solange es im UI keine Einheiten-Umrechnung gibt (SKELETON/MVP), hat „Basis-“ keinen Kontrast und verwirrt eher; „Einheit“ ist für Rezept-Sammler der erwartbare Alltagsbegriff. Bei Einführung der Umrechnung (V1, *Umrechnungsfaktor*) erneut prüfen, ob „Basiseinheit“ zur Abgrenzung nötig wird.

<a id="GLO-umrechnungsfaktor"></a>
### Umrechnungsfaktor (Conversion Factor)
Definiert das Verhältnis einer beliebigen *Einheit* zur *Basiseinheit*.
*   **Typen:**
    *   *Global:* Gilt für alle Zutaten (z.B. 1 kg = 1000 g).
    *   *Zutatenspezifisch:* Gilt nur für eine Zutat (z.B. "1 EL Mehl" = 12g).

<a id="GLO-non-food-item"></a>
### Non-Food-Item
Ein Artikel, der keine *Zutat* ist (z.B. "Toilettenpapier"), aber auf der *Einkaufsliste* stehen kann.
*   **Verwaltung:** Werden in einer separaten Liste für Autocomplete-Vorschläge gespeichert.

---

<a id="GLO-domaene-rezepte"></a>
## Domäne: Rezepte

<a id="GLO-rezept"></a>
### Rezept (Recipe)
Eine persistierte Anleitung zur Zubereitung eines Gerichts.
*   **Bestandteile:** Metadaten (Titel, Bild, Quelle), Liste von *Rezept-Zutaten*, Liste von *Schritten*, *Basis-Portion*, *Tags*, *Notizen* (für Varianten), *Zubereitungszeiten*.

<a id="GLO-rezept-variante"></a>
### Rezept-Variante (Recipe Variant)
Eine explizite Abwandlung eines *Rezepts* (z.B. "Vegetarisch" vs. "Mit Fleisch").
*   **Implementierung:** Freitext-Notiz oder strukturierte Abweichung von Zutaten/Schritten.

<a id="GLO-zubereitungszeit"></a>
### Zubereitungszeit (Preparation Time)
Die zeitliche Aufwandsabschätzung für ein *Rezept*.
*   **Komponenten:** Vorbereitungszeit, Kochzeit, Backzeit, Ruhezeit.
*   **Gesamtzeit:** Summe aller Komponenten.

<a id="GLO-quantity"></a>
### Quantity (Menge)
Eine Mengenangabe, bestehend aus einer positiven Zahl und einer Einheit – oder keine Angabe.
*   **Varianten:** `Specified(value: decimal > 0, unit: NonEmptyNormalizedString)` | `Unspecified`
*   **Verwendung:** Rezept-Zutaten, Einkaufslisten-Einträge, Basis-Portion.
*   **Code-Typ:** `Quantity` (Sum-Type im Domain-Layer)
*   **In der Rezept-Zutat:** Die Einheit ist die Basiseinheit der Zutat (ADR-S135-2); der Code-Typ trägt dort nur den Zahlwert (ADR-S020-1, Addendum S141).

<a id="GLO-rezept-zutat"></a>
### Rezept-Zutat (Recipe Ingredient)
Die Verwendung einer *Zutat* in einem spezifischen *Rezept*.
*   **Datenstruktur:** Referenz auf *Zutat* (oder *Sub-Rezept*), *Quantity*, gewählter *Modifizierer* (optional).
*   **Beispiel:** "500g" (*Quantity*) "Tomaten" (Zutat) "stückig" (Modifizierer).

<a id="GLO-zutatenzeile"></a>
### Zutatenzeile (Ingredient Line)
Die Textform einer *Rezept-Zutat* beim Erfassen: eine Zeile im *Zutatenfeld* der Form „Menge Einheit Zutat" („250 g Mehl") oder nur „Zutat" („Salz"). Der Server zerlegt sie beim Speichern in eine *Rezept-Zutat*; Grammatik: ADR-S135-2.

<a id="GLO-sub-rezept"></a>
### Sub-Rezept (Sub-Recipe)
Ein *Rezept*, das in einem anderen Rezept als *Rezept-Zutat* referenziert wird.
*   **Auflösung:** Wird auf der *Einkaufsliste* rekursiv in seine elementaren *Zutaten* zerlegt, skaliert auf die benötigte Menge.

<a id="GLO-schritt"></a>
### Schritt (Step)
Ein atomarer Teil der Zubereitungsanleitung.
*   **Anweisung (Instruction):** Der Text eines Schritts. In Meldungen heißt sie „Schritt-Anweisung", damit klar ist, welches Feld gemeint ist.
*   **Nummer:** Ergibt sich aus der Position im Rezept, lückenlos ab 1 (ADR-S027-1).
*   **Zubereitung:** Überschrift der Schrittliste in der Detailansicht eines Rezepts. Sie benennt den Abschnitt, nicht den einzelnen Schritt – in Feldern, Buttons und Meldungen heißt es weiter „Schritt".
*   **Verknüpfung:** Kann mit einer Teilmenge der *Rezept-Zutaten* verknüpft sein (für "Kochmodus").

<a id="GLO-basis-portion"></a>
### Basis-Portion (Base Portion)
Die Referenzmenge, für die das *Rezept* ursprünglich erstellt wurde.
*   **Format:** Menge + Einheit (z.B. "4 Personen", "12 Stück", "1 Blech").

<a id="GLO-planungs-portion"></a>
### Planungs-Portion (Planning Portion)
Die absolute Zielmenge, für die ein Rezept an einem bestimmten Tag gekocht wird.
*   **Verwendung:** Basis für die Skalierung der Zutaten auf der *Einkaufsliste*.
*   **Beispiel:** Rezept ist für "4 Personen" (Basis), gekocht wird aber für "6 Personen" (Planung).

<a id="GLO-import-pool"></a>
### Import-Pool (Import Pool)
Ein temporärer Arbeitsbereich für neu importierte Rezepte, deren *Zutaten* noch nicht vollständig auf *Stammdaten-Zutaten* gemappt sind.

<a id="GLO-koch-historie"></a>
### Koch-Historie (Cooking History)
Ein unveränderliches Protokoll aller gekochten Gerichte.
*   **Eintrag:** Datum, *Rezept*, *Planungs-Portion*.
*   **Zweck:** Auswertungen ("Wann zuletzt gekocht?"), Statistik.

<a id="GLO-kochmodus"></a>
### Kochmodus (Cooking Mode)
Eine dedizierte Ansicht zur schrittweisen Führung durch die Zubereitung.
*   **Funktion:** Zeigt *Schritte* einzeln an, filtert *Rezept-Zutaten* pro Schritt, verhindert Standby des Geräts.

<a id="GLO-quelle"></a>
### Quelle (Source)
Woher ein *Rezept* stammt – zum Nachlesen im Original (US-510).
*   **Bestandteile:** Freitext (z.B. „Blitzrezepte, S. 106", „Rezept von Marc"), keine, eine oder mehrere URLs, angehängte Bilder. Jeder Teil ist optional.

<a id="GLO-bewertung"></a>
### Bewertung (Rating)
Wie ein *Rezept* einem *Esser-Profil* geschmeckt hat (US-513).
*   **Stufen:** drei – „schmeckt nicht", „schmeckt", „schmeckt sehr" (wie bei Netflix), keine Sterne.

---

<a id="GLO-domaene-planung"></a>
## Domäne: Planung

<a id="GLO-planungs-entwurf"></a>
### Planungs-Entwurf (Planning Draft)
Ein isolierter, temporärer Arbeitsbereich während des Planungs-Wizards.
*   **Zweck:** Ermöglicht Simulation und Anpassung eines Plans, ohne die aktiven *Vormerkungen* zu beeinflussen.
*   **Transition:** Wird bei Abschluss ("Commit") in *Vormerkungen* überführt.

<a id="GLO-vormerkung"></a>
### Vormerkung (Planned Recipe)
Ein *Rezept*, das für die kommenden Tage eingeplant ist – eingeplant, nicht verbindlich: Nichts zwingt dazu, es zu kochen. Alle Vormerkungen zeigt die Seite „Vorgemerkt“.
*   **Eigenschaften:** das *Rezept*; ab MVP optional Tag, *Slot* und *Planungs-Portion*. Ein Tag ist eine zusätzliche Eigenschaft, kein eigenes Konzept: Vormerkungen mit und ohne Tag stehen in derselben Ansicht.
*   **Zustand:** Ohne Tag wartet eine Vormerkung auf Zuweisung zu einem Tag oder auf "Sofort Kochen".
*   **Abgelöste Begriffe:** Wochen-Pool (kurz Pool), Wochenplan, Plan-Eintrag.

<a id="GLO-harte-regel"></a>
### Harte Regel (Hard Constraint)
Ein Ausschlusskriterium für die Plan-Generierung.
*   **Effekt:** Rezepte, die diese Regel verletzen, werden strikt ignoriert.
*   **Beispiel:** "Max. 2x Fleisch pro Woche", "Kein Schwein".

<a id="GLO-sortier-regel"></a>
### Sortier-Regel (Soft Constraint / Preference)
Ein Kriterium zur Priorisierung von gültigen Kandidaten.
*   **Effekt:** Beeinflusst die Reihenfolge der Vorschläge (Score), schließt aber nichts aus.
*   **Beispiel:** "Bevorzuge hohe Bewertung", "Lange nicht gekocht".

<a id="GLO-fallback-strategie"></a>
### Fallback-Strategie (Fallback Strategy)
Eine definierte *Sortier-Regel*, die angewendet wird, wenn eine *Harte Regel* zu einer leeren Ergebnismenge führt (oder als Alternative definiert ist).

<a id="GLO-esser-profil"></a>
### Esser-Profil (Eater Profile)
Ein virtueller Benutzer zur Erfassung von Geschmacksvorlieben.
*   **Daten:** Name, *Bewertungen* pro Rezept, Ausschlusskriterien (Tags).

<a id="GLO-slot"></a>
### Slot (Time Slot)
Ein definierter Zeitpunkt für eine Mahlzeit (z.B. "Montag Abend").

<a id="GLO-globale-regel"></a>
### Globale Regel (Global Rule)
Eine Regel, die standardmäßig für jede Planung gilt (z.B. "Vegetarisch"). Sie ist in den Nutzereinstellungen hinterlegt.

<a id="GLO-tagesregel"></a>
### Tagesregel (Day Rule)
Eine Regel, die an einen spezifischen Wochentag oder ein Datum gebunden ist (z.B. "Dienstags max. 30 min", "jeden ersten Sonntag im Monat Pfannkuchen").

<a id="GLO-session-regel"></a>
### Session-Regel (Session Rule)
Eine temporäre Regel, die nur für den aktuellen Lauf des Planungs-Wizards gilt (z.B. "Heute mal Ausnahme bei Fleisch").

---

<a id="GLO-domaene-einkauf"></a>
## Domäne: Einkauf

<a id="GLO-einkaufsliste"></a>
### Einkaufsliste (Shopping List)
Eine aggregierte Liste von *Einkaufslisten-Einträgen* für einen definierten Zeitraum.
*   **Übernehmen (generate):** Die Zutaten aller *Vormerkungen* auf die Einkaufsliste schreiben – je Zutat ein Eintrag mit der **Gesamtmenge** (Summe aller Bedarfe). Ausgelöst auf der Vorgemerkt-Seite (US-201).

<a id="GLO-einkaufslisten-eintrag"></a>
### Einkaufslisten-Eintrag (Shopping List Item)
Eine Position auf der Einkaufsliste.
*   **Typen:**
    *   *Zutat:* Referenziert eine *Zutat*. Menge ist die Summe aller Bedarfe aus den *Vormerkungen*.
    *   *Freitext:* Ein manueller Eintrag (siehe *Non-Food-Item*).
*   **Zustand:** Offen / Abgehakt. Neutral „abgehakt", nicht „gekauft": Beim Vorrats-Check zuhause hakt man auch ab, was noch vorrätig ist (US-201, US-303).
*   **Abhaken / Zurückholen:** Ein Tipp auf den Eintrag wechselt zwischen Offen und Abgehakt; abgehakte Einträge stehen im Bereich „Abgehakt" unter den offenen.

<a id="GLO-fix-eintrag"></a>
### Fix-Eintrag (Pinned Item)
Ein *Einkaufslisten-Eintrag*, der als "permanent" markiert ist.
*   **Verhalten:** Kommt nach dem Abhaken über einen Hinweis beim Öffnen der Einkaufsliste wieder auf die Liste (US-203). Einen festen Einkaufs-Zyklus gibt es nicht.

<a id="GLO-laufweg-gruppe"></a>
### Laufweg-Gruppe (Aisle Group)
Ein *Zutaten-Tag*, der in den Einstellungen für die Sortierung der *Einkaufsliste* ausgewählt ist; die Reihenfolge der Gruppen entspricht dem Weg durch den Laden (US-302).
*   **Zuordnung:** Ein Eintrag steht in der ersten Gruppe der Reihenfolge, zu der einer seiner *Zutaten-Tags* passt; ohne passenden Tag unter „Nicht zugeordnet".

---

<a id="GLO-domaene-klassifizierung"></a>
## Domäne: Klassifizierung

<a id="GLO-tag"></a>
### Tag
Ein Schlagwort in einer von zwei getrennten Listen:
*   **Rezept-Tag:** was für ein Gericht ein *Rezept* ist (z.B. „Hauptgericht", „Salat"); von Hand am Rezept vergeben (US-609).
*   **Zutaten-Tag:** was für eine Ware eine *Zutat* oder ein *Non-Food-Item* ist (z.B. „Gemüse", „Fleisch", „Drogerie"; US-904). Ein Rezept *enthält* einen Zutaten-Tag, wenn eine seiner Zutaten ihn trägt – darüber wirken Filter (US-802) und Regeln (US-701).
*   **Struktur (ab US-901):** Zutaten-Tags bilden einen gerichteten azyklischen Graphen (DAG); ein Tag kann mehrere Eltern haben (z.B. „Rind" ist Kind von „Fleisch").

---

<a id="GLO-betrieb"></a>
## Betrieb

<a id="GLO-backup"></a>
### Backup
Eine vollständige Sicherung aller Anwendungsdaten – Rezepte, Zutaten, Bilder, Einstellungen –, die sich auf demselben oder einem neuen Server wiederherstellen lässt (US-909, US-910).

---

<a id="GLO-oberflaeche"></a>
## Oberfläche: Seiten & Bedienelemente

Begriffe, mit denen Gherkin-Szenarien die Oberfläche beschreiben. Sie benennen, was der Nutzer sieht – nicht die Komponente im Code.

<a id="GLO-seiten"></a>
### Seite, Liste, Detailansicht
*   **Zutaten-Seite / Rezepte-Seite / Vorgemerkt-Seite / Einkaufsliste:** Die Hauptseiten, erreichbar über die *Navigationsleiste*. Die Rezepte-Seite zeigt die **Rezept-Liste**, die Zutaten-Seite die **Zutaten-Liste** – „Liste" meint immer diese Bestandsliste, nie das *Zutatenfeld* eines Rezepts. Die Vorgemerkt-Seite zeigt die *Vormerkungen*. Die Seite „Einkaufsliste" heißt wie die *Einkaufsliste*, die sie zeigt.
*   **Detailansicht:** Die Ansicht eines einzelnen Rezepts mit Zutaten und nummerierten Schritten.
*   **Direktlink:** Die eigene Adresse einer Ansicht, die sich direkt aufrufen lässt (Lesezeichen, neues Fenster). Nur Rezepte haben einen (ADR-S135-5).
*   **Navigationsleiste:** Die immer sichtbare Leiste mit den Hauptseiten.
*   **Startseite:** Was die Anwendung beim Öffnen ohne Adresse zeigt. Heute die Rezepte-Seite; ab MVP das für heute vorgemerkte Rezept, sonst die Vorgemerkt-Seite (US-001).
*   **Leerzustand:** Was eine Liste ohne Einträge zeigt – Erklärung und nächste Aktion (UX-Guideline „Leerer Zustand").

<a id="GLO-formular"></a>
### Formular
*   **Zutatenfeld:** Das mehrzeilige Eingabefeld für die Zutaten eines Rezepts, eine *Zutatenzeile* je Zeile.
*   **Schrittfeld:** Das Eingabefeld für die *Anweisung* eines Schritts; jedes zeigt seine Nummer.
*   **Pflichtangabe:** Ein Feld oder Abschnitt, ohne den nicht gespeichert werden kann; als solche markiert, bevor etwas eingegeben ist.
*   **Nachfrage:** Die Rückfrage „Eingaben verwerfen?" beim Verlassen eines Formulars mit Eingaben, mit „Verwerfen" und „Weiter bearbeiten" (ADR-S135-4).
*   **Sperrmeldung:** Die Meldung an der Zeile einer Zutat, die sich nicht löschen lässt, weil Rezepte sie verwenden (ADR-S135-7).