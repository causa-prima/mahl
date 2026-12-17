#!/usr/bin/env python3
"""
next_run.py – Lauf-Resolver für AGENT_MEMORY.md.

Löst den Platzhalter `{{NEXT_RUN}}` zum nächsten **fälligen** Implementierungs-Lauf auf. Ein Lauf
ist ein oder mehrere Szenarien mit demselben `# @run-N`-Kommentar-Tag (Algorithmus + Format:
`.claude/skills/gherkin-workshop/references/scenario-clustering.md`). Szenarien ohne Run-Tag bilden
ihren eigenen Einzel-Lauf – rückwärtskompatibel zu Storys, die noch nicht per
gherkin-workshop-Szenario-Clustering geclustert wurden. Mapping Feature-Datei ↔ E2E-Test über
`// Szenario: <Titel>`-Kommentare in den Playwright-Specs (ADR-S041-7, Bidirektionale
Traceability).

Fälligkeit hat zwei Bedingungen (ADR-S131-1):
  - **Phase** – der Lauf trägt eine Phase (`# @phase:` im Feature-Header, `· Phase:<P>` am
    Run-Tag), und das Projekt hat sie laut `**Phase:**` in AGENT_MEMORY erreicht.
  - **Kanten** – alle in `· braucht:<refs>` genannten Vorgänger-Läufe sind vollständig
    implementiert, ebenso jeder kleiner nummerierte Lauf derselben Datei (gleicher oder früherer
    Phase): Die Nummer ist die Build-Reihenfolge innerhalb der Datei und steht deshalb nicht
    eigens als `braucht:` da. Die Phase allein kann die Reihenfolge nicht leisten: Sie hat drei
    Stufen, in denen praktisch alles gleichzeitig liegt.
Die Auflösung geht über **alle** Feature-Dateien, nicht nur die der aktuellen Story – sonst
erreicht sie querschnittliche Dateien (`@CROSS-…`, `@NFR-…`) strukturell nie. Die aktuelle Story
kommt in der Sortierung trotzdem zuerst, damit eine Story am Stück gebaut wird.

Ist kein Lauf fällig, blickt der Resolver eine Ebene höher, auf die Phase: Stories bis zur
erreichten Phase (Phasen-Tag in der Inhaltsliste von `docs/stories/szenario_*.md`), die noch
keine Feature-Datei haben, brauchen einen Workshop – ebenso jede erreichte **Stufe** einer Story
(Kopf eines Akzeptanzkriterien-Blocks, z. B. `(MVP – …)`), die ihre Feature-Datei nicht per
`# @stufen:` als spezifiziert nennt (ohne Direktive gilt `# @phase:`). Fehlt nichts und ist kein
Lauf der Phase offen, ist die Phase abgeschlossen. Nur Läufe zu kennen hieße, beim Wechsel zur nächsten Story
„nichts fällig" zu melden.

Modi:
  --render <memory.md>   Liest AGENT_MEMORY, ersetzt {{NEXT_RUN}} durch den aufgelösten
                         Lauf und gibt den vollständigen Text auf stdout aus. Darunter,
                         eingerückt als „Teil dieses Laufs": TD, OQ und Prioritäten, deren
                         `Szenario:`-Anker auf ein Szenario dieses Laufs zeigt.
                         Bricht nie ab – bei Problemen Platzhalter→lesbare Notiz + stderr-Warnung.
  --phase-status <memory.md>
                         Nur der Befund über die Phase (Stories/Stufen ohne Workshop bzw.
                         abgeschlossene Phase); leer, solange ein Lauf fällig ist oder nur
                         eine Kante wartet. Für die Session-Agenda.
  --due <memory.md>      Nur der fällige Lauf als eine Zeile – derselbe wie in {{NEXT_RUN}},
                         ohne Anhang; leer, wenn keiner fällig ist. Für die Session-Agenda.
  --check                Mapping-Integritäts-Guard: jeder // Szenario:-Kommentar matcht genau
                         einen Feature-Titel, keine Duplikate; jede Run-Tag-Zeile ist syntaktisch
                         gültig; alle Szenarien derselben Run-Nummer tragen identische Metadaten
                         (Label/Schicht/Singleton/Phase/Kanten); jeder Lauf hat eine Phase, jede
                         braucht:-Kante ein Ziel, keine Kante bildet einen Zyklus.
                         Exit 1 bei Verstoß. Manuelle Bestandsprüfung – im Moment der
                         Entstehung greift der Hook `check-feature-plan.py`.
  --open / --done         Offene bzw. erledigte Läufe je Feature-Datei listen (ein Lauf gilt als
                         "erledigt", wenn alle seine Szenarien implementiert sind). Ein offener
                         Lauf mit offenem Vorgänger trägt den Zusatz „wartet auf `run-N`"
                         bzw. „wartet auf `braucht:…`".
  --story US-NNN          Nur mit --open/--done: auf die Feature-Datei(en) dieser Story
                         eingrenzen (z.B. Sibling-Läufe-Überblick ohne Rauschen aus anderen
                         Storys/NFR-Features). Die Kanten prüft es weiter über alle Dateien.

Story-Bestimmung: `Aktuelle Story: US-NNN` aus AGENT_MEMORY → Feature-Datei mit Top-Level-Tag
`@US-NNN`. „Nächster offener Lauf" = der Lauf mit der **niedrigsten Run-Nummer** (= vorgesehene
Build-Reihenfolge, siehe scenario-clustering.md – NICHT die Position in der Feature-Datei, die
der Erzähl-/Lesereihenfolge folgt), der mindestens ein nicht-implementiertes, nicht-
ausgeschlossenes Szenario enthält.
"""
import argparse
import re
import sys
from pathlib import Path

from ._cli import Parser
from ._feature import (
    PHASEN,
    find_malformed_run_comments,
    parse_directives,
    parse_feature,
    parse_stufen,
    phasen_rang,
)

_REPO_ROOT = Path(__file__).resolve().parent.parent
_FEATURES_DIR = _REPO_ROOT / "features"
_E2E_DIR = _REPO_ROOT / "Client" / "e2e"
_STORIES_DIR = _REPO_ROOT / "docs" / "stories"
_TD_FILE = _REPO_ROOT / "docs" / "tech-debt.md"
_OQ_FILE = _REPO_ROOT / "docs" / "open-questions.md"

_TOKEN = "{{NEXT_RUN}}"
_STORY_RE = re.compile(r"Aktuelle Story:\*\*\s*(US-\d+)")
# Inhaltsliste einer Story-Datei: `- US-803 (Manuelle Plan-Anpassung) [SKELETON]`
_STORY_LINE_RE = re.compile(r"^- (US-\d+) \(.*\) \[([A-Z0-9]+)\]\s*$", re.MULTILINE)
_STORY_ID_LINE_RE = re.compile(r"^- US-\d+.*$", re.MULTILINE)
# Detailabschnitt einer Story: `*   **US-602 (Titel) [SKELETON]:** …` bis zum nächsten.
_STORY_SECTION_RE = re.compile(r"^\*\s+\*\*(US-\d+)\b", re.MULTILINE)
# Kopf eines Akzeptanzkriterien-Blocks. Die Stufe steht vorn in der Klammer – `(MVP – Upload)`,
# `(SKELETON-Version)`, `(V1-Erweiterung – …)`; ohne Klammer gilt die Phase der Story.
_AC_HEADER_LOOSE_RE = re.compile(r"\*\*Akzeptanzkriterien\b[^*\n]*\*\*")
_AC_HEADER_RE = re.compile(r"\*\*Akzeptanzkriterien(?: \(([A-Z0-9]+)(?:[ -][^)]*)?\))?:\*\*")
_US_TAG_RE = re.compile(r"@(US-\d+)")
_SCENARIO_COMMENT_RE = re.compile(r"^\s*//\s*Szenario:\s*(.+?)\s*$", re.MULTILINE)
# Akzeptanztest unterhalb von E2E: `// Ebene: <Komponente|Integration> – <Grund>` direkt unter
# seiner `// Szenario:`-Zeile (Regel und Gründe: docs/process/e2e-testing.md).
_EBENE_RE = re.compile(r"^\s*//\s*Ebene:\s*(.*?)\s*$")
_EBENE_FORM_RE = re.compile(r"^(?:Komponente|Integration) – \S")
# Wo Akzeptanztests stehen: E2E-Specs und die Testdateien von Frontend und Backend.
_E2E_SPEC_PFAD_RE = re.compile(r"^Client/e2e/.*\.spec\.ts$")
_TESTDATEI_PFAD_RE = re.compile(r"^(?:Client/src/.*\.test\.tsx?|Server\.Tests/.*\.cs)$")
_EBENE_OHNE_SZENARIO = (
    "Zeile {zeile}: `// Ebene:` steht nicht direkt unter einer `// Szenario:`-Zeile "
    "(die Ebene gehört zum Szenario darüber; Reihenfolge: Szenario, Ebene, ggf. Beispiel)."
)
_EBENE_FORM = (
    "Zeile {zeile}: `// Ebene: {ebene}` hat nicht die Form "
    "`// Ebene: <Komponente|Integration> – <Grund>` (Gedankenstrich, dann der Grund, "
    "warum das Szenario nicht als E2E-Test umsetzbar ist)."
)
_EBENE_OHNE_FEATURE = (
    "// Szenario: „{titel}“ mit `// Ebene:` matcht kein Szenario in features/ "
    "(Titel exakt aus der Feature-Datei übernehmen)."
)
_EBENE_UND_E2E = (
    "„{titel}“ hat einen E2E-Test und zugleich einen Test mit `// Ebene:` – ein Szenario hat "
    "genau einen Akzeptanztest; ist der E2E-Test da, verweist der andere nur mit `// Szenario:`."
)
_EBENE_DOPPELT = (
    "„{titel}“ trägt `// Ebene:` doppelt (an mehr als einem Test) – die Zeile steht nur am "
    "Akzeptanztest; "
    "weitere Tests verweisen nur mit `// Szenario:`."
)
# Punkt der „Nächsten Prioritäten" in AGENT_MEMORY: `- **Titel** — `Fällig: <Anker>` · …`
_PRIORITAET_RE = re.compile(r"^- \*\*(.+?)\*\* — `Fällig: ([^`]+)`", re.MULTILINE)
_LAUFANHANG_KOPF = (
    "  **Teil dieses Laufs** – Einträge, deren Fälligkeit an einem seiner Szenarien hängt. "
    "Im Lauf erledigen (Schuld beheben, Frage klären) oder begründet auf ein anderes Szenario "
    "umhängen:"
)


# ---------------------------------------------------------------------------
# Reine Funktionen (textbasiert, ohne Dateisystem)
# ---------------------------------------------------------------------------

def extract_story(memory_text: str) -> str | None:
    """Liest die aktuelle Story-ID (z.B. 'US-904') aus dem AGENT_MEMORY-Text."""
    match = _STORY_RE.search(memory_text)
    return match.group(1) if match else None


def feature_tags(text: str) -> set[str]:
    """Top-Level-Tags der Feature (vor der `Feature:`-Zeile)."""
    return parse_feature(text)[0]


def parse_scenarios(text: str) -> list[dict]:
    """Geordnete Szenario-Liste; jedes {'tags': set[str], 'title': str, 'run': dict|None}."""
    return parse_feature(text)[2]


def scenario_comment_titles(text: str) -> list[str]:
    """Alle `// Szenario: <Titel>`-Titel eines Texts in Reihenfolge (inkl. Duplikate)."""
    return [m.strip() for m in _SCENARIO_COMMENT_RE.findall(text)]


def implemented_titles_from_text(spec_text: str) -> set[str]:
    """Szenario-Titel aus `// Szenario: <Titel>`-Kommentaren eines Spec-Texts (dedupliziert)."""
    return set(scenario_comment_titles(spec_text))


def _ebenen_zeilen(text: str) -> list[tuple[int, str | None, str]]:
    """Jede `// Ebene:`-Zeile als (Zeilennummer, Titel der `// Szenario:`-Zeile direkt darüber
    oder None, Ebene-Text)."""
    zeilen = text.splitlines()
    treffer = []
    for i, zeile in enumerate(zeilen):
        if ebene := _EBENE_RE.match(zeile):
            szenario = _SCENARIO_COMMENT_RE.match(zeilen[i - 1]) if i else None
            treffer.append((i + 1, szenario.group(1) if szenario else None, ebene.group(1)))
    return treffer


def ebenen_titel(text: str) -> list[str]:
    """Titel der Szenarien, deren Akzeptanztest in diesem Text unterhalb von E2E steht: eine
    gültige `// Ebene:`-Zeile direkt unter der `// Szenario:`-Zeile (inkl. Duplikate)."""
    return [titel for _, titel, ebene in _ebenen_zeilen(text)
            if titel is not None and _EBENE_FORM_RE.match(ebene)]


def ebenen_verstoesse(text: str) -> list[str]:
    """`// Ebene:`-Zeilen, die nicht zählen: ohne Szenario-Zeile direkt darüber oder in falscher
    Form. Ohne diese Meldung fiele ein solcher Test lautlos aus der Erkennung."""
    verstoesse = []
    for zeile, titel, ebene in _ebenen_zeilen(text):
        if titel is None:
            verstoesse.append(_EBENE_OHNE_SZENARIO.format(zeile=zeile))
        elif not _EBENE_FORM_RE.match(ebene):
            verstoesse.append(_EBENE_FORM.format(zeile=zeile, ebene=ebene))
    return verstoesse


def group_runs(scenarios: list[dict]) -> list[dict]:
    """Gruppiert Szenarien zu Läufen, sortiert nach **Run-Nummer** (= vorgesehene Build-
    Reihenfolge laut scenario-clustering.md), NICHT nach der Position in der Feature-Datei
    (die folgt der Erzähl-/Lesereihenfolge, nicht der Implementierungsreihenfolge – z.B. steht
    der Lese-Lauf oft ganz oben, obwohl er erst nach dem Anlegen-Endpoint sinnvoll ist).

    Jede Gruppe: {"number": int|None, "label": str|None, "layer": str|None,
    "singleton": bool, "scenarios": [scenario, ...]}. Ein Szenario ohne `run`-Tag
    bildet einen eigenen Einzel-Lauf ("number": None) statt in einen gemeinsamen
    Rest-Cluster zu fallen – das entspricht der Clustering-Regel, dass ungetaggte
    Läufe (z.B. bei noch nicht geclusterten Storys) je für sich stehen. Ungetaggte
    Einzel-Läufe behalten ihre Datei-Reihenfolge und werden hinter alle getaggten
    Läufe einsortiert (Anomalie-Fall: eigentlich sollte in einer geclusterten Story
    jedes Szenario einen Run-Tag tragen).
    """
    numbered: dict[int, dict] = {}
    untagged: list[dict] = []
    order: list[int] = []
    for scenario in scenarios:
        run = scenario["run"]
        if run is None:
            untagged.append({
                "number": None, "label": None, "layer": None, "singleton": True,
                "scenarios": [scenario],
            })
            continue
        group = numbered.get(run["number"])
        if group is None:
            group = {
                "number": run["number"], "label": run["label"], "layer": run["layer"],
                "singleton": run["singleton"], "scenarios": [],
            }
            numbered[run["number"]] = group
            order.append(run["number"])
        group["scenarios"].append(scenario)
    return [numbered[n] for n in sorted(order)] + untagged


def _group_is_open(group: dict, implemented: set[str], exclude_tags: frozenset[str]) -> bool:
    return any(
        s["title"] not in implemented and not (s["tags"] & set(exclude_tags))
        for s in group["scenarios"]
    )


def collect_runs(feature_texts: list[str]) -> list[dict]:
    """Alle Läufe **aller** Feature-Dateien, angereichert um Phase, Kanten und Herkunft.

    Der dateiübergreifende Blick ist nötig, weil Run-Nummern datei-lokal vergeben werden und eine
    `braucht:`-Kante über Dateigrenzen zeigen darf (`US-904/run-8`). Phase und Kanten stehen je
    Szenario schon aufgelöst im Parser (Run-Tag schlägt Datei-Direktive); ein Lauf übernimmt sie
    von seinem ersten Szenario – dass alle Szenarien eines Laufs darin übereinstimmen, prüft
    check_run_consistency().
    """
    groups: list[dict] = []
    for file_index, text in enumerate(feature_texts):
        tags = feature_tags(text)
        for group in group_runs(parse_scenarios(text)):
            first = group["scenarios"][0]
            groups.append({
                **group, "tags": tags, "file_index": file_index,
                "phase": first["phase"], "needs": first["needs"],
            })
    return groups


def run_label(group: dict) -> str:
    """Kurzbezeichnung eines Laufs für Meldungen (`US-904/run-8` bzw. Titel bei ungetaggtem Lauf)."""
    tag = sorted(group["tags"])[0].lstrip("@") if group["tags"] else "?"
    if group["number"] is None:
        return f'{tag}/„{group["scenarios"][0]["title"]}"'
    return f'{tag}/run-{group["number"]}'


def matches_ref(group: dict, ref: str, from_file_index: int) -> bool:
    """Trifft `ref` (`run-8` datei-intern, `US-904/run-8` datei-übergreifend) diesen Lauf?"""
    if "/" in ref:
        tag, run_part = ref.split("/", 1)
        if f"@{tag}" not in group["tags"]:
            return False
    else:
        run_part = ref
        if group["file_index"] != from_file_index:
            return False
    return group["number"] is not None and run_part == f"run-{group['number']}"


def _is_done(group: dict, implemented: set[str]) -> bool:
    return all(s["title"] in implemented for s in group["scenarios"])


def unmet_needs(group: dict, groups: list[dict], implemented: set[str]) -> list[str]:
    """Die `braucht:`-Verweise dieses Laufs, deren Vorgänger noch offen sind.

    Ein Verweis ohne Ziel gilt als **nicht** erfüllt: Ein Vertipper soll den Lauf sichtbar
    zurückhalten (check_dependencies nennt ihn), statt still durchzulassen – ein durchgelassener
    toter Verweis wäre genau der stumme Ausfall, den niemand bemerkt.
    """
    def erfuellt(ref: str) -> bool:
        targets = [g for g in groups if matches_ref(g, ref, group["file_index"])]
        return bool(targets) and all(_is_done(t, implemented) for t in targets)
    return [ref for ref in group["needs"] if not erfuellt(ref)]


def _rang(phase: str | None) -> int:
    return phasen_rang(phase) if phase else len(PHASEN)


def vorlaeufer(group: dict, groups: list[dict]) -> list[dict]:
    """Die kleiner nummerierten Läufe derselben Datei – Vorgänger ohne eigene `braucht:`-Kante.

    Die Nummer ist die Build-Reihenfolge innerhalb einer Datei (scenario-clustering.md); der
    Workshop notiert deshalb nur Kanten, die sie nicht schon ausdrückt. Ohne diese Regel zöge
    ein Lauf an seinem Vorgänger vorbei, sobald der an einer Kante in eine andere Datei hängt.
    Ein Vorläufer aus einer späteren Phase zählt nicht: Er wird vorher nie fällig und hielte den
    Lauf bis dahin fest.
    """
    if group["number"] is None:
        return []
    return [g for g in groups
            if g["file_index"] == group["file_index"] and g["number"] is not None
            and g["number"] < group["number"] and _rang(g["phase"]) <= _rang(group["phase"])]


def offene_vorlaeufer(group: dict, groups: list[dict], implemented: set[str]) -> list[str]:
    return [f"run-{g['number']}" for g in vorlaeufer(group, groups) if not _is_done(g, implemented)]


def _needs_satisfied(group: dict, groups: list[dict], implemented: set[str]) -> bool:
    """Sind alle Vorgänger dieses Laufs erledigt – die Kanten und die Vorläufer der Datei?"""
    return not (unmet_needs(group, groups, implemented)
                or offene_vorlaeufer(group, groups, implemented))


def waiting_note(group: dict, groups: list[dict], implemented: set[str]) -> str:
    """Zusatz für die Lauf-Liste, solange ein Vorgänger offen ist – sonst leer.

    Wer aus `--open` den nächsten Lauf wählt, soll einen zurückgehaltenen Lauf erkennen, ohne die
    Kanten im Feature-File nachzulesen.
    """
    teile = [f"`{ref}`" for ref in offene_vorlaeufer(group, groups, implemented)]
    kanten = unmet_needs(group, groups, implemented)
    if kanten:
        teile.append(f"`braucht:{','.join(kanten)}`")
    return f" · wartet auf {', '.join(teile)}" if teile else ""


def next_run_global(
    groups: list[dict],
    implemented: set[str],
    phase: str | None,
    story: str | None,
    exclude_tags: frozenset[str] = frozenset(),
) -> dict | None:
    """Nächster fälliger Lauf über alle Feature-Dateien.

    Fällig ist ein Lauf, dessen Phase das Projekt erreicht hat und dessen Vorgänger erledigt sind.
    Sortierung: aktuelle Story zuerst (erhält die Arbeitsweise „eine Story am Stück"), dann
    Phasen-Rang, dann Feature-Datei. Die Run-Nummer braucht keinen eigenen Schlüssel: Innerhalb
    einer Datei und Phase ist nur der kleinste offene nummerierte Lauf Kandidat (`vorlaeufer`),
    und bei Gleichstand nimmt `min` den ersten – `collect_runs` liefert nummerierte Läufe vor
    ungetaggten.
    """
    max_rang = _rang(phase)
    candidates = [
        g for g in groups
        if _group_is_open(g, implemented, exclude_tags)
        and (g["phase"] is None or phasen_rang(g["phase"]) <= max_rang)
        and _needs_satisfied(g, groups, implemented)
    ]
    if not candidates:
        return None
    story_tag = f"@{story}" if story else None
    return min(candidates, key=lambda g: (
        0 if story_tag and story_tag in g["tags"] else 1,
        _rang(g["phase"]),
        g["file_index"],
    ))


def _check_story_lines(story_texts: list[str]) -> None:
    unreadable = [line for text in story_texts for line in _STORY_ID_LINE_RE.findall(text)
                  if not _STORY_LINE_RE.fullmatch(line)]
    if unreadable:
        raise ValueError(
            f"Story-Zeile ohne lesbares Phasen-Tag – Form `- US-NNN (Titel) [PHASE]` "
            f"in docs/stories/ herstellen: {unreadable[0]!r}")


def story_stages(story_texts: list[str]) -> dict[str, tuple[str, ...]]:
    """Stufen je Story, in Dokumentreihenfolge: aus den Köpfen ihrer Akzeptanzkriterien-Blöcke.

    Ein Block ohne Stufe in der Klammer und eine Story ohne Detailabschnitt haben die Phase aus der
    Inhaltsliste. Mehrere Blöcke derselben Stufe sind eine Stufe.
    """
    stages: dict[str, tuple[str, ...]] = {}
    for text in story_texts:
        listed = dict(_STORY_LINE_RE.findall(text))
        stages.update({story: (phase,) for story, phase in listed.items()})
        sections = list(_STORY_SECTION_RE.finditer(text))
        for index, section in enumerate(sections):
            story = section.group(1)
            end = sections[index + 1].start() if index + 1 < len(sections) else len(text)
            found: list[str] = []
            for header in _AC_HEADER_LOOSE_RE.findall(text[section.start():end]):
                match = _AC_HEADER_RE.fullmatch(header)
                if match is None:
                    raise ValueError(
                        f"{story}: Akzeptanzkriterien-Kopf ohne lesbare Stufe – Form "
                        f"`**Akzeptanzkriterien (MVP – …):**` oder `**Akzeptanzkriterien:**` "
                        f"herstellen: {header!r}")
                found.append(match.group(1) or listed.get(story, ""))
            if found and story in listed:
                stages[story] = tuple(dict.fromkeys(found))
    return stages


def _covered_stages(feature_texts: list[str], stages: dict[str, tuple[str, ...]]) -> dict[str, set[str]]:
    """Stufen je Story, die eine Feature-Datei abdeckt: `@stufen`, sonst `@phase`, sonst die erste."""
    covered: dict[str, set[str]] = {}
    for text in feature_texts:
        stories = {m.group(1) for tag in feature_tags(text) if (m := _US_TAG_RE.fullmatch(tag))}
        stufen = parse_stufen(text)
        file_phase, _ = parse_directives(text)
        for story in stories:
            if stufen is not None:
                abgedeckt = set(stufen)
            elif file_phase:
                abgedeckt = {file_phase}
            else:
                abgedeckt = set(stages.get(story, ())[:1])
            covered.setdefault(story, set()).update(abgedeckt)
    return covered


def open_story_stages(
    story_texts: list[str], feature_texts: list[str], phase: str | None
) -> list[str]:
    """Stories und Stufen bis zur erreichten Phase, für die noch kein Workshop lief.

    Eine Story ohne Feature-Datei erscheint als `US-NNN`, eine spätere Stufe einer Story mit
    Feature-Datei als `US-NNN (MVP)`. Beide hätten keine Läufe und wären für den Resolver sonst
    unsichtbar: Er meldete „kein Lauf fällig", obwohl die Phase noch Akzeptanzkriterien offen hat.
    Stufen außerhalb der Projekt-Phasen (V2, PARKING) werden nie erreicht.
    """
    if phase is None:
        return []
    _check_story_lines(story_texts)
    reached = PHASEN[: phasen_rang(phase) + 1]
    stages = story_stages(story_texts)
    covered = _covered_stages(feature_texts, stages)
    result: list[str] = []
    for story in sorted(stages):
        offen = [stufe for stufe in stages[story] if stufe in reached]
        if not offen:
            continue
        if story not in covered:
            result.append(story)
            continue
        fehlend = [stufe for stufe in offen if stufe not in covered[story]]
        if fehlend:
            result.append(f"{story} ({', '.join(fehlend)})")
    return result


def check_stufen(feature_texts: list[str], story_texts: list[str]) -> list[str]:
    """`@stufen` darf nur Stufen nennen, die die Story laut ihren Akzeptanzkriterien hat."""
    stages = story_stages(story_texts)
    violations: list[str] = []
    for text in feature_texts:
        stufen = parse_stufen(text)
        if stufen is None:
            continue
        for tag in sorted(feature_tags(text)):
            match = _US_TAG_RE.fullmatch(tag)
            if not match:
                continue
            story = match.group(1)
            fremd = [stufe for stufe in stufen if stufe not in stages.get(story, ())]
            if fremd:
                violations.append(
                    f"{story}: `@stufen` nennt {', '.join(fremd)}, die Story hat laut "
                    f"docs/stories/ nur {', '.join(stages.get(story, ())) or 'keine Stufe'} – "
                    f"`@stufen` oder den Akzeptanzkriterien-Kopf korrigieren.")
    return violations


def open_runs(
    groups: list[dict], implemented: set[str], exclude_tags: frozenset[str] = frozenset()
) -> list[dict]:
    """Die Läufe mit mindestens einem offenen Szenario, in Reihenfolge."""
    return [g for g in groups if _group_is_open(g, implemented, exclude_tags)]


def done_runs(groups: list[dict], implemented: set[str]) -> list[dict]:
    """Die Läufe, deren Szenarien vollständig implementiert sind, in Reihenfolge."""
    return [g for g in groups if _is_done(g, implemented)]


def format_run(group: dict) -> str:
    """Formatiert einen Lauf für die Prioritätenliste.

    Ohne Run-Tag (number None): wie das bisherige Einzel-Szenario-Format, damit
    ungeclusterte Storys unverändert lesbar bleiben.
    """
    if group["number"] is None:
        scenario = group["scenarios"][0]
        tags = " ".join(sorted(scenario["tags"]))
        return f'`{tags}` „{scenario["title"]}"'

    titles = ", ".join(f'„{s["title"]}"' for s in group["scenarios"])
    singleton_note = " · Singleton" if group["singleton"] else ""
    return f'`run-{group["number"]}` „{group["label"]}" ({group["layer"]}{singleton_note}): {titles}'


def tracker_eintraege(td_text: str, oq_text: str, memory_text: str) -> list[tuple[str, str, str]]:
    """(Kennung, Titel, roher `Fällig:`-Wert) aller Einträge, die eine Fälligkeit tragen.

    Drei Quellen mit derselben Anker-Grammatik (`td_anchors.py`): technische Schuld, offene
    Fragen und die „Nächsten Prioritäten" in AGENT_MEMORY.
    """
    from . import open_questions, td_anchors, td_entry  # lokal: td_anchors importiert next_run

    eintraege = [(tid, td_entry.titel(td_text, tid) or "", faellig)
                 for tid, faellig in td_anchors.td_faelligkeiten(td_text).items()]
    eintraege += [(f["id"], f["title"], f["faellig"])
                  for f in open_questions.parse(oq_text) if f["faellig"]]
    eintraege += [("Priorität", titel, faellig)
                  for titel, faellig in _PRIORITAET_RE.findall(memory_text)]
    return eintraege


def laufanhang(group: dict, eintraege: list[tuple[str, str, str]]) -> str:
    """Block unter dem nächsten Lauf: Einträge, deren `Szenario:`-Anker auf diesen Lauf zeigt.

    Gehört sichtbar zum Lauf (eingerückt unter dessen Zeile), statt neben anderen Fälligkeiten
    zu stehen: Ohne ihn meldete die Agenda einen solchen Eintrag erst, wenn das Szenario schon
    implementiert war (`td_anchors._szenario_gruende`) – zu spät, um ihn im Lauf mitzunehmen.
    Andere Anker (Phase, Session, TD-Kette) laufen weiter über `td-due` bzw. die OQ-Vorlage.
    Leer ohne Treffer, damit der Block nicht zum überlesenen Dauerrauschen wird.
    """
    from .td_anchors import SZENARIO, parse  # lokal: td_anchors importiert next_run seinerseits

    titel = {s["title"] for s in group["scenarios"]}
    zeilen = []
    for kennung, name, faellig in eintraege:
        anker, _ = parse(faellig)
        treffer = [a.wert for a in anker if a.art == SZENARIO and a.wert in titel]
        if treffer:
            an = ", ".join(f"„{t}\"" for t in treffer)
            zeilen.append(f"  - {kennung} „{name}\" – an {an}")
    return "\n".join([_LAUFANHANG_KOPF, *zeilen]) if zeilen else ""


def check_integrity(
    feature_texts: list[str], spec_texts: list[str], test_texts: list[str] | tuple = (),
) -> list[str]:
    """Prüft die Mapping-Integrität. Gibt eine Liste von Verstoß-Meldungen zurück (leer = ok).

    (i)   Jeder `// Szenario:`-Kommentar einer E2E-Spec matcht genau einen Feature-Titel.
    (ii)  Kein Titel doppelt über alle Specs hinweg.
    (iii) Jeder Ebene-Test (`test_texts`) nennt einen Feature-Titel.
    (iv)  Kein Titel hat einen E2E-Test und zugleich einen Ebene-Test.
    (v)   Kein Titel trägt `// Ebene:` an mehr als einem Test; jede Ebene-Zeile ist wohlgeformt.
    Bloße `// Szenario:`-Verweise in Testdateien (Unterbau) prüft check-test-spec-ref beim Schreiben.
    """
    violations = _check_e2e(feature_texts, spec_texts)
    alle = _alle_titel(feature_texts)
    e2e = {t for spec in spec_texts for t in scenario_comment_titles(spec)}
    gesehen: set[str] = set()
    for text in test_texts:
        violations.extend(ebenen_verstoesse(text))
        for titel in ebenen_titel(text):
            if titel not in alle:
                violations.append(_EBENE_OHNE_FEATURE.format(titel=titel))
            if titel in e2e:
                violations.append(_EBENE_UND_E2E.format(titel=titel))
            if titel in gesehen:
                violations.append(_EBENE_DOPPELT.format(titel=titel))
            gesehen.add(titel)
    return violations


def _alle_titel(feature_texts: list[str]) -> set[str]:
    return {s["title"] for text in feature_texts for s in parse_scenarios(text)}


def _check_e2e(feature_texts: list[str], spec_texts: list[str]) -> list[str]:
    """(i) und (ii) aus `check_integrity`."""
    all_titles = _alle_titel(feature_texts)
    violations: list[str] = []
    seen: set[str] = set()
    for spec_text in spec_texts:
        for title in scenario_comment_titles(spec_text):
            if title not in all_titles:
                violations.append(
                    f"// Szenario: „{title}“ matcht kein Szenario in features/ "
                    f"(Titel exakt aus der Feature-Datei übernehmen)."
                )
            if title in seen:
                violations.append(f"// Szenario: „{title}“ ist doppelt über E2E-Specs vergeben.")
            seen.add(title)
    return violations


def check_run_consistency(scenarios: list[dict]) -> list[str]:
    """Prüft, dass alle Szenarien derselben Run-Nummer identische Metadaten (Label/Schicht/
    Singleton) tragen. Ohne diesen Check übernimmt die Gruppierung stillschweigend nur die
    Metadaten des ERSTEN Treffers (z.B. wenn beim Umbenennen eines Laufs nicht alle Kommentare
    aktualisiert wurden)."""
    seen: dict[int, tuple] = {}
    violations: list[str] = []
    for scenario in scenarios:
        run = scenario["run"]
        if run is None:
            continue
        meta = (run["label"], run["layer"], run["singleton"], scenario["phase"], scenario["needs"])
        if run["number"] not in seen:
            seen[run["number"]] = meta
        elif seen[run["number"]] != meta:
            violations.append(
                f'run-{run["number"]}: uneinheitliche Metadaten – „{scenario["title"]}“ hat '
                f'{meta}, ein früheres Szenario dieses Laufs hatte {seen[run["number"]]}.'
            )
    return violations


def _edge_map(groups: list[dict]) -> dict[int, list[int]]:
    """Index eines Laufs → Indizes der Läufe, die er voraussetzt: laut `braucht:` und als
    Vorläufer derselben Datei."""
    def voraus(group: dict) -> list[int]:
        vor = vorlaeufer(group, groups)
        return [j for j, target in enumerate(groups)
                if any(matches_ref(target, ref, group["file_index"]) for ref in group["needs"])
                or any(target is v for v in vor)]
    return {i: voraus(g) for i, g in enumerate(groups)}


def _find_cycles(groups: list[dict]) -> list[str]:
    """Läufe, die sich über ihre `braucht:`-Kanten selbst voraussetzen (je Teilnehmer eine
    Meldung – wer im Zyklus steckt, ist die eigentliche Information)."""
    edges = _edge_map(groups)
    violations: list[str] = []
    for start, direct in edges.items():
        seen: set[int] = set()
        stack = list(direct)
        while stack:
            current = stack.pop()
            if current == start:
                violations.append(
                    f"{run_label(groups[start])}: Zyklus in den Kanten – keiner der beteiligten "
                    f"Läufe kann je fällig werden (als Kante zählt neben `braucht:` auch die "
                    f"Nummer: jeder kleinere Lauf derselben Datei). Eine Kante entfernen oder "
                    f"umnummerieren; setzen "
                    f"sich zwei Läufe gegenseitig voraus, gehören sie zusammengelegt "
                    f"(scenario-clustering.md, Schritt Zustands-Abhängigkeiten auflösen)."
                )
                break
            if current not in seen:
                seen.add(current)
                stack.extend(edges[current])
    return violations


def check_dependencies(groups: list[dict]) -> list[str]:
    """Prüft Phasen-Anker und Abhängigkeitskanten über alle Feature-Dateien.

    Drei Verstöße, alle sonst still: ein Lauf ohne Phase wird nie durch einen Phasenwechsel
    fällig, ein Verweis ohne Ziel hält seinen Lauf dauerhaft zurück, und ein Zyklus lässt keinen
    seiner Teilnehmer je an die Reihe kommen.
    """
    violations: list[str] = []
    for group in groups:
        if group["phase"] is None:
            violations.append(
                f"{run_label(group)}: ohne Phase – ergänze `# @phase: <PHASE>` im Feature-Header "
                f"oder `· Phase:<PHASE>` am Run-Tag."
            )
        for ref in group["needs"]:
            if not any(matches_ref(t, ref, group["file_index"]) for t in groups):
                violations.append(
                    f"{run_label(group)}: `braucht:{ref}` zeigt auf keinen existierenden Lauf."
                )
    return violations + _find_cycles(groups)


def render(
    memory_text: str,
    feature_texts: list[str],
    implemented: set[str],
    exclude_tags: frozenset[str] = frozenset(),
    story_texts: list[str] = (),
    eintraege: list[tuple[str, str, str]] = (),
) -> str:
    """Ersetzt {{NEXT_RUN}} im Memory-Text. Bricht nie ab – Fallback = lesbare Notiz.

    `eintraege` (aus `tracker_eintraege`): Was an einem Szenario des Laufs hängt, erscheint
    als eingerückter Block unter dessen Zeile (`laufanhang`).
    """
    if _TOKEN not in memory_text:
        return memory_text

    replacement = _resolve_replacement(
        memory_text, feature_texts, implemented, exclude_tags, story_texts, eintraege)
    return memory_text.replace(_TOKEN, replacement)


def phase_status(
    memory_text: str,
    feature_texts: list[str],
    implemented: set[str],
    story_texts: list[str],
    exclude_tags: frozenset[str] = frozenset(),
) -> str | None:
    """Befund über die Phase, sobald kein Lauf mehr fällig ist – sonst None.

    Zwei Befunde: Stories/Stufen ohne Workshop (→ Workshop) oder die abgeschlossene Phase
    (→ Phasen-Review). Wartet ein Lauf der Phase nur auf seine Kante, ist das keiner von beiden.
    """
    from .td_anchors import phase_aus_memory  # lokal: td_anchors importiert next_run seinerseits

    phase = phase_aus_memory(memory_text)
    groups = collect_runs(feature_texts)
    if next_run_global(groups, implemented, phase, None, exclude_tags) is not None:
        return None
    missing = open_story_stages(story_texts, feature_texts, phase)
    return _phase_note(groups, implemented, phase, missing, exclude_tags)


def due_run(
    memory_text: str,
    feature_texts: list[str],
    implemented: set[str],
    exclude_tags: frozenset[str] = frozenset(),
) -> dict | None:
    """Der fällige Lauf für Phase und Story aus AGENT_MEMORY – None, wenn keiner fällig ist."""
    from .td_anchors import phase_aus_memory  # lokal: td_anchors importiert next_run seinerseits

    return next_run_global(collect_runs(feature_texts), implemented,
                           phase_aus_memory(memory_text), extract_story(memory_text), exclude_tags)


def _resolve_replacement(
    memory_text: str,
    feature_texts: list[str],
    implemented: set[str],
    exclude_tags: frozenset[str],
    story_texts: list[str],
    eintraege: list[tuple[str, str, str]] = (),
) -> str:
    from .td_anchors import phase_aus_memory  # lokal: td_anchors importiert next_run seinerseits

    group = due_run(memory_text, feature_texts, implemented, exclude_tags)
    if group is not None:
        anhang = laufanhang(group, eintraege)
        return format_run(group) + (f"\n{anhang}" if anhang else "")
    phase = phase_aus_memory(memory_text)
    groups = collect_runs(feature_texts)
    missing = open_story_stages(story_texts, feature_texts, phase)
    return (_phase_note(groups, implemented, phase, missing, exclude_tags)
            or _blocked_note(groups, implemented, exclude_tags))


def _phase_note(
    groups: list[dict],
    implemented: set[str],
    phase: str | None,
    missing_stories: list[str],
    exclude_tags: frozenset[str],
) -> str | None:
    """Notiz auf Phasen-Ebene, wenn kein Lauf fällig ist – None, solange die Phase offene Läufe hat.

    Setzt voraus, dass der Aufrufer schon festgestellt hat, dass kein Lauf fällig ist.
    """
    if phase is None:
        return None
    if missing_stories:
        return (
            f"(kein Lauf fällig – Stories/Stufen bis Phase {phase} ohne Workshop: "
            f"{', '.join(missing_stories)} → Skill `gherkin-workshop`, "
            f"danach `**Aktuelle Story:**` umstellen)"
        )
    offen = [g for g in groups if _group_is_open(g, implemented, exclude_tags)]
    if any(not g["phase"] or phasen_rang(g["phase"]) <= phasen_rang(phase) for g in offen):
        return None
    spaeter = ""
    if offen:
        naechste = min((g["phase"] for g in offen), key=phasen_rang)
        spaeter = f"; {len(offen)} Läufe offen, frühester ab Phase {naechste}"
    return (
        f"(Phase {phase} abgeschlossen – jede Stufe hat einen Workshop, kein Lauf der Phase "
        f"offen{spaeter} → Phasen-Review nach `docs/process/nfr.md#NFR-periodisches-review` "
        f"(Skill `review-code` über das Phasen-Delta), dann `**Phase:**` umstellen)"
    )


def _blocked_note(groups: list[dict], implemented: set[str], exclude_tags: frozenset[str]) -> str:
    """Notiz, wenn kein Lauf fällig ist und die Phase nichts meldet – mit dem **Grund**, nicht
    mit einem Befehl.

    Ein Verweis auf `--check` wäre hier irreführend: Ein Lauf, den eine erfüllte Kante korrekt
    zurückhält, ist kein Verstoß, der Guard bliebe also grün.
    """
    offen = [g for g in groups if _group_is_open(g, implemented, exclude_tags)]
    if not offen:
        return "(alle Läufe implementiert)"
    kanten = sorted({ref for g in offen for ref in g["needs"]})
    return (
        f"(kein Lauf fällig – {len(offen)} offen, warten auf "
        f"`braucht:{','.join(kanten)}`)"
    )


# ---------------------------------------------------------------------------
# Dateisystem-Anbindung
# ---------------------------------------------------------------------------

def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _read_optional(path: Path) -> str:
    """Inhalt oder "" – ein fehlender Tracker heißt „keine Einträge", nicht Abbruch."""
    return _read(path) if path.is_file() else ""


def _feature_files() -> list[Path]:
    if not _FEATURES_DIR.exists():
        return []
    return sorted(_FEATURES_DIR.glob("**/*.feature"))


def _feature_texts() -> list[str]:
    return [_read(p) for p in _feature_files()]


def _spec_texts() -> list[str]:
    if not _E2E_DIR.exists():
        return []
    return [_read(p) for p in sorted(_E2E_DIR.glob("**/*.spec.ts"))]


def _story_texts() -> list[str]:
    # Nur die Story-Dateien: der Index `user-stories.md` trägt keine Inhaltsliste im Story-Format.
    return [_read(p) for p in sorted(_STORIES_DIR.glob("szenario_*.md"))]


def _akzeptanztest_texte(root: Path, pfad_re: re.Pattern) -> list[str]:
    """Texte der Dateien unter `root`, deren repo-relativer Pfad `pfad_re` trifft – ohne
    Wegwerf-Proben. Die Liste kommt aus git (`repo_kontext.dateien`): Ignoriertes wie
    Stryker-Sandboxen oder Build-Ordner trüge sonst fremde Kopien der Tests ein."""
    from ._test_struktur import PROBE_RE
    from .repo_kontext import dateien

    return [_read(root / rel) for rel in sorted(dateien(root))
            if pfad_re.match(rel) and not PROBE_RE.search(rel)]


def implementiert_in(root: Path) -> set[str]:
    """Titel aller Szenarien mit Akzeptanztest: per E2E-Spec oder per Ebene-Test.

    Die eine Stelle, an der „implementiert" bestimmt wird – Lauf-Resolver, Session-Agenda und
    Tracker-Anker (`td_anchors`) lesen sie alle von hier. Wirft, wenn `root` kein git-Repo ist."""
    titel = ebenen_titel_in(root)
    for spec in _akzeptanztest_texte(root, _E2E_SPEC_PFAD_RE):
        titel |= implemented_titles_from_text(spec)
    return titel


def ebenen_titel_in(root: Path) -> set[str]:
    """Titel aller Szenarien, deren Akzeptanztest unter `root` auf einer tieferen Ebene steht."""
    return {t for text in _akzeptanztest_texte(root, _TESTDATEI_PFAD_RE) for t in ebenen_titel(text)}


def _test_texts() -> list[str]:
    return _akzeptanztest_texte(_REPO_ROOT, _TESTDATEI_PFAD_RE)


def _gather_implemented() -> set[str]:
    return implementiert_in(_REPO_ROOT)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _cmd_render(memory_path: str) -> int:
    path = Path(memory_path)
    try:
        memory_text = _read(path)
    except OSError as exc:
        print(f"WARNUNG: AGENT_MEMORY ({memory_path}) nicht lesbar: {exc}", file=sys.stderr)
        return 1
    try:
        out = render(memory_text, _feature_texts(), _gather_implemented(),
                     story_texts=_story_texts(),
                     eintraege=tracker_eintraege(
                         _read_optional(_TD_FILE), _read_optional(_OQ_FILE), memory_text))
    except Exception as exc:  # noqa: BLE001 – Memory darf nie wegen Resolver wegbrechen
        print(f"⚠️  next_run: unerwarteter Fehler ({exc}); Memory unverändert.", file=sys.stderr)
        out = memory_text
    sys.stdout.write(out)
    return 0


def _cmd_phase_status(memory_path: str) -> int:
    status = phase_status(
        _read(Path(memory_path)), _feature_texts(), _gather_implemented(), _story_texts())
    if status:
        print(status)
    return 0


def _cmd_due(memory_path: str) -> int:
    group = due_run(_read(Path(memory_path)), _feature_texts(), _gather_implemented())
    if group is not None:
        print(format_run(group))
    return 0


def matches_story(text: str, story: str) -> bool:
    """True, wenn die Feature-Datei den Top-Level-Tag der gegebenen Story trägt (z.B. 'US-904')."""
    story_tag = story if story.startswith("@") else f"@{story}"
    return story_tag in feature_tags(text)


def _phase_suffix(group: dict) -> str:
    """Die Phase eines offenen Laufs – daran erkennt das Design-Review das Ende einer Story-Stufe.

    Ohne Phase nichts: Das meldet `--check` als Fehler, hier wäre es nur ein zweiter Ort dafür."""
    return f" · Phase:{group['phase']}" if group["phase"] else ""


def _cmd_list(only_open: bool, story: str | None = None) -> int:
    """Listet offene bzw. erledigte Läufe je Feature-Datei – ohne die Datei öffnen zu müssen.

    Mit `story` auf die Feature-Datei(en) dieser Story eingegrenzt (z.B. für den Sibling-Läufe-
    Überblick im Architektur-Check von `implementing-scenario` – andere Storys/NFR-Features sind dort nur
    Rauschen und unnötige Tokenkosten)."""
    implemented = _gather_implemented()
    label = "offene" if only_open else "erledigte"
    paths = _feature_files()
    texts = [_read(p) for p in paths]
    # Kanten über alle Dateien auflösen, auch wenn --story die Ausgabe eingrenzt: Ein Vorgänger
    # darf in einer ausgeblendeten Datei liegen.
    all_groups = collect_runs(texts)
    any_output = False
    for file_index, (path, text) in enumerate(zip(paths, texts, strict=True)):
        if story is not None and not matches_story(text, story):
            continue
        file_groups = [g for g in all_groups if g["file_index"] == file_index]
        groups = open_runs(file_groups, implemented) if only_open else done_runs(file_groups, implemented)
        if not groups:
            continue
        any_output = True
        ftags = " ".join(sorted(feature_tags(text)))
        header = f"=== {path.name}" + (f" ({ftags})" if ftags else "") + " ==="
        print(header)
        for g in groups:
            note = _phase_suffix(g) + waiting_note(g, all_groups, implemented) if only_open else ""
            print(f"  {format_run(g)}{note}")
    if not any_output:
        print(f"(keine {label}n Läufe)")
    return 0


def _cmd_check() -> int:
    violations = check_integrity(_feature_texts(), _spec_texts(), _test_texts())

    run_violations: list[str] = []
    for path in _feature_files():
        text = _read(path)
        for v in find_malformed_run_comments(text):
            run_violations.append(f"{path.name}: {v}")
        for v in check_run_consistency(parse_scenarios(text)):
            run_violations.append(f"{path.name}: {v}")
    run_violations.extend(check_dependencies(collect_runs(_feature_texts())))
    run_violations.extend(check_stufen(_feature_texts(), _story_texts()))

    if violations or run_violations:
        print("❌  E2E-Szenario-Mapping verletzt:", file=sys.stderr)
        for v in violations:
            print(f"   - {v}", file=sys.stderr)
        for v in run_violations:
            print(f"   - {v}", file=sys.stderr)
        return 1
    print("✅  E2E-Szenario-Mapping konsistent.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = Parser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--render", metavar="MEMORY_MD", help="Platzhalter im Memory-Text auflösen")
    group.add_argument("--phase-status", metavar="MEMORY_MD",
                       help="Befund über die Phase, wenn kein Lauf fällig ist")
    group.add_argument("--due", metavar="MEMORY_MD", help="nur der fällige Lauf, sonst nichts")
    group.add_argument("--check", action="store_true", help="Mapping-Integritäts-Guard")
    group.add_argument("--open", action="store_true", help="offene Läufe je Feature listen")
    group.add_argument("--done", action="store_true", help="erledigte Läufe je Feature listen")
    parser.add_argument("--story", metavar="US-NNN", help="nur diese Story (mit --open/--done)")
    args = parser.parse_args(argv)

    if args.render:
        return _cmd_render(args.render)
    if args.phase_status:
        return _cmd_phase_status(args.phase_status)
    if args.due:
        return _cmd_due(args.due)
    if args.open:
        return _cmd_list(only_open=True, story=args.story)
    if args.done:
        return _cmd_list(only_open=False, story=args.story)
    return _cmd_check()


if __name__ == "__main__":
    sys.exit(main())
