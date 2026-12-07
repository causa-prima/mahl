# Allgemeine Coding-Guideline (sprachunabhängig)

<!--
wann-lesen: Vor jedem Schreiben von Produktionscode (C# oder TypeScript) – Pflichtlektüre, kurz
kritische-regeln:
  - KISS: Keine Abstraktion für hypothetische Zukunft
  - Nur Begriffe aus docs/reference/glossary.md für Domänenkonzepte
  - Max. ~20 Zeilen pro Methode/Funktion
  - Kein toter Code (auskommentiert, ungenutzte Importe)
-->

<a id="CGG-inhalt"></a>
## Inhalt

| Abschnitt | Inhalt | Wann lesen |
|-----------|--------|------------|
| [Code-Beispiele lesen](#CGG-code-beispiele) | Beispiele zeigen Regeln, nicht den Bestand und keinen Bauauftrag | Bevor du ein Beispiel aus einer Guideline übernimmst |
| [KISS](#CGG-kiss) | Einfachste Lösung wählen, keine vorzeitigen Abstraktionen | Immer – vor jedem Feature |
| [Naming](#CGG-naming) | Glossar-Begriffe, selbsterklärende Namen, Kommentare = Warum, keine Magic Values | Immer – beim Benennen von Typen/Methoden |
| [Komplexität & Refactoring](#CGG-komplexitaet) | Max. ~20 Zeilen/Methode, max. 3 Verschachtelungsebenen, kein toter Code | Bei Umstrukturierung oder wachsenden Methoden |
| [Übergreifende Paradigmen](#CGG-paradigmen) | Tabelle: Immutability, Value Objects, ROP, Pure Functions – C# vs. TypeScript | Als Orientierung vor dem Lesen der sprachspezifischen Guideline |
---

Diese Grundprinzipien gelten für **alle** Sprachen im Projekt (C# und TypeScript/React).
Sprachspezifische Umsetzungen: `docs/guidelines/coding-guideline-csharp.md` · `docs/guidelines/coding-guideline-typescript.md`

---

<a id="CGG-code-beispiele"></a>
## Wie Code-Beispiele in Guidelines zu lesen sind

Ein Code-Beispiel in einer Guideline zeigt eine **Regel** – nicht den Bestand und nicht einen
Bauauftrag. Drei Dinge folgen daraus, alle drei sind im Projekt schon schiefgegangen:

1. **Ein Beispiel beschreibt nicht, was existiert.** Guidelines und ADRs nennen regelmäßig
   Typen, die es im Code (noch) nicht oder nicht in dieser Form gibt – normal, weil eine Regel
   früher entsteht als ihre Anwendung und länger lebt als eine einzelne Implementierung. Aus
   einem Beispiel folgt also kein Anspruch auf Vorhandensein. Ein eigener Prüfschritt ist dafür
   nicht nötig: Fehlt etwas, zeigen es Compiler und Tests von selbst.

2. **Ein Beispiel ist ein möglicher Zielzustand, keine Umsetzungsanweisung.** Es 1:1 nachzubauen
   kann gegen andere, vorrangige Regeln verstoßen: KISS („Abstraktionen nur für bewiesenen,
   gegenwärtigen Bedarf"), und vor allem die Regel, dass jeder Zweig ein ausübendes Szenario
   braucht – vorgezogener Code erzeugt Stryker-Survivors und damit Suppressions außerhalb des
   treibenden Szenarios. Gebaut wird, was das aktuelle Szenario fordert; das Beispiel sagt, in
   welche **Richtung**.

3. **Ein Beispiel kann überholt oder vereinfacht sein.** Es wird nicht kompiliert und nicht
   getestet, also driftet es. Real vorgekommen (S119): Ein als „kanonisch" bezeichnetes Beispiel
   verstieß gegen eine Regel derselben Datei, und ein zweites zitierte eine Signatur, die die
   Guideline an anderer Stelle bereits verbot. Widerspricht ein Beispiel einer ausformulierten
   Regel, **gilt die Regel** – und das Beispiel gehört korrigiert.

Kurz: Regeltext schlägt Beispiel, Bestand schlägt Annahme, Szenario schlägt Zielbild.

---

<a id="CGG-kiss"></a>
## KISS – Keep It Simple

Wähle immer die einfachste Lösung, die den Anforderungen genügt.

- Abstraktionen nur für bewiesenen, gegenwärtigen Bedarf anlegen.
- Jede Abstraktion löst genau eine Aufgabe.
- Drei ähnliche Code-Stellen sind besser als eine voreilige Abstraktion.
- Wenn eine Lösung erklärt werden muss, weil sie clever ist: Vereinfachen.
- Die richtige Menge Komplexität ist das Minimum, das für die aktuelle Aufgabe nötig ist.

---

<a id="CGG-naming"></a>
## Naming

- Verwende ausschließlich Begriffe aus `docs/reference/glossary.md` für Domänenkonzepte.
- Variablen-, Methoden- und Typnamen sollen selbsterklärend sein – kein Name, der einen erklärenden Kommentar benötigt.
- Kommentare beschreiben das **Warum**, nicht das **Was**. Code erklärt das Was.
- **Keine Magic Values:** Ein Literal, dessen Bedeutung sich nicht aus ihm selbst ergibt – ein
  technischer Bezeichner (Collation-, Header-, Format-Name) oder ein Grenzwert –, bekommt eine
  benannte Konstante, auch wenn es nur an einer Stelle steht. Der Name sagt, *was* der Wert ist
  (`Collations.German`), der Wert selbst bleibt das *Wie*. Gilt die Vereinbarung an mehreren
  Stellen, ist die Konstante deren einzige Quelle. Stryker.NET mutiert keine `const`-Felder: Der Wert
  einer Konstante braucht deshalb einen Test, der ihn über das Verhalten pinnt, und eine Gegenprobe
  (Wert brechen → Test rot) – ein Mutation-Score von 100 % belegt ihn nicht. Ausgenommen sind Literale, die wörtlich die
  Spec wiedergeben: Testdaten und Erwartungswerte in Tests (spiegeln das Szenario) und
  Meldungstexte, die ein Szenario festlegt.
- **Unsichtbare Zeichen als Codepunkt-Ausdruck:** Leerraum außer dem ASCII-Leerzeichen, unsichtbare
  und kombinierende Zeichen stehen im Quelltext als Codepunkt (`String.fromCodePoint(0x00A0)`,
  `char.ConvertFromUtf32(0x00A0)` oder ein `int`-Codepunkt), nie als Literal und nie als `\u`-Escape.
  Ein Literal ist unsichtbar und übersteht kein Editor-Normalisieren; einen `\u`-Escape löst die
  Werkzeugkette des Agenten schon beim Schreiben der Datei zum Literal auf (an Write und Edit
  nachgewiesen; schon der PreToolUse-Hook sieht das Literal, aufgelöst wird also beim Verarbeiten
  des Tool-Aufrufs – wo genau, ist nicht geprüft). Sichtbare
  Buchstaben wie ein vorkomponiertes „ä" bleiben Literal: Geht es verloren, wird der Test laut rot.

---

<a id="CGG-komplexitaet"></a>
## Komplexität & Refactoring

- Eine Methode / Funktion hat maximal ~20 Zeilen. Größer → Refactoring-Kandidat.
- Verschachtelung tiefer als 3 Ebenen → Pattern Matching oder Extraktion erwägen.
- Wenige Parameter (Richtwert ≤ 4); mehr → Parameter-Objekt / Value Object erwägen.
- Duplikate oder Copy-Paste-Code → gemeinsamen Helper extrahieren.
- Toten Code (auskommentierter Code, ungenutzte Variablen/Importe) sofort entfernen.

Diese Zahlen sind Design-Ziele; der Linter erzwingt nur loosere Backstops (Lint ≥ Guideline) – sie einzuhalten heißt nicht, die Aspiration erreicht zu haben. Konkrete Schwellen: `Client/eslint.config.js` (TS/React) bzw. Analyzer/`.editorconfig` (C#).

---

<a id="CGG-abhaengigkeiten"></a>
## Abhängigkeiten

Externe Pakete (npm, NuGet) nur hinzufügen wenn sie in `docs/reference/dependencies.md` gelistet sind. Vor jeder Erweiterung der Allowlist: User konsultieren (5-Punkte-Begründung laut `docs/reference/dependencies.md`). Hooks erzwingen diese Regel automatisch.

---

<a id="CGG-paradigmen"></a>
## Übergreifende Paradigmen

Diese Prinzipien gelten für den gesamten Produktionscode. Die sprachspezifischen Guidelines beschreiben die konkrete Umsetzung:

| Prinzip | C# | TypeScript |
|---|---|---|
| Immutability | `readonly record struct`, `init;` | `readonly`, `as const`, Spreading |
| Keine Primitive Obsession | Value Objects (`NonEmptyNormalizedString` etc.) | Branded Types |
| Make Illegal States Unrepresentable | Private Konstruktoren + `Create()` Factory | Discriminated Unions |
| Railway-Oriented Programming | `Result<T, TError>` + `.Match()` | `neverthrow` `Result<T, E>` + `.match()` |
| Pure Functions | Extension Methods, keine Seiteneffekte | `src/domain/`, `src/services/` |

