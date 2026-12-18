@CROSS-loading
Feature: Querschnittliches Ladeverhalten

  Eine Seite, die ihre Daten noch lädt oder sie nicht laden konnte, behauptet nicht, es gebe
  nichts – sonst glaubt man, die Liste sei leer, und legt Daten doppelt an.

  # @phase: SKELETON
  #
  # Gilt für jede Seite, die Daten lädt: Zutaten-Seite (US-904), Rezept-Liste und Detailansicht
  # (US-602), Vorgemerkt-Seite (US-803), Einkaufsliste (US-201). Die Szenarien nutzen die Rezept-Liste
  # als Vertreter. Dass die anderen Seiten sich gleich verhalten, sichert ADR-S112-5: eine Suite, die
  # je Seite über eine Registry läuft (Client/e2e/pages/loadingPages.ts). Je Seite meldet die
  # Registry, welcher Text nie erscheinen darf – der Leerzustand der Seite, bei der Detailansicht
  # „Rezept nicht gefunden.".
  #
  # Mit leerem Bestand, weil ein Leerzustand, der zu früh oder nach dem Fehler erscheint, nur so
  # sicher auffällt.
  #
  # Den Fehlerhinweis selbst (und den Toast) fordert erst die MVP-Stufe: Szenario „Backend liefert
  # Serverfehler beim Laden einer Seite" in features/resilience.feature.

  Background:
    Given die Anwendung ist gestartet

  # @run-1 · Laden · Full-Stack · braucht:US-602/run-1,US-602/run-4,US-803/run-1,US-201/run-1
  @CROSS-loading-pending
  Scenario: Während des Ladens erscheint kein Leerzustand
    Given es sind keine Rezepte vorhanden
    When ich zur Rezepte-Seite navigiere
    Then sehe ich, solange die Rezept-Liste lädt, nicht den Hinweis "Noch keine Rezepte angelegt."
    And sehe ich danach den Hinweis "Noch keine Rezepte angelegt."

  # @run-2 · Ladefehler · Full-Stack · braucht:CROSS-loading/run-1
  # Braucht einen Testzugang, über den das Backend beim Laden mit einem Serverfehler antwortet
  # (docs/process/e2e-testing.md, „E2E-Treue").
  @CROSS-loading-error
  Scenario: Ein Ladefehler zeigt nie den Leerzustand
    Given es sind keine Rezepte vorhanden
    And das Backend antwortet beim Laden der Rezept-Liste mit einem Serverfehler
    When ich zur Rezepte-Seite navigiere
    Then sehe ich nach der Antwort nicht den Hinweis "Noch keine Rezepte angelegt."
