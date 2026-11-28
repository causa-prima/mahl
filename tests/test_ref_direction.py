"""Tests für check-ref-direction.py – PreToolUse-Poka-Yoke gegen volatil→stabil-Referenzen.

Regel: Eine stabile Datei (docs/**, .claude/skills/**, .claude/agents/**, AGENTS.md) darf
kein volatiles ID-Schema (OBS-/OQ-/LL-/TD-S…) referenzieren. Ausnahmen: die kaizen-Bookkeeping-
Dateien, Archive/Session-Logs, volatile Tracker (tech-debt/open-questions/AGENT_MEMORY),
der kaizen-Skill – sowie einzelne Zeilen mit `ref-ok`-Marker.
"""
from importlib import import_module

import pytest

hook = import_module("prozesscode.hooks.check-ref-direction")


# --- is_protected ------------------------------------------------------------
def test_protects_docs_guidelines_and_reference():
    assert hook.is_protected("docs/guidelines/coding-guideline-typescript.md")
    assert hook.is_protected("docs/reference/architecture.md")
    assert hook.is_protected("docs/history/adr.md")


def test_protects_principles_despite_kaizen_folder():
    # principles.md ist eine stabile Leitplanke – trotz kaizen/ geschützt
    assert hook.is_protected("docs/kaizen/principles.md")


def test_protects_skills_agents_and_root_agentsmd():
    assert hook.is_protected(".claude/skills/review-code/SKILL.md")
    assert hook.is_protected(".claude/agents/code-quality-auditor.md")
    assert hook.is_protected("AGENTS.md")


def test_exempts_kaizen_bookkeeping_files():
    assert not hook.is_protected("docs/kaizen/observations.md")
    assert not hook.is_protected("docs/kaizen/countermeasures.md")
    assert not hook.is_protected("docs/kaizen/lessons_learned.md")
    assert not hook.is_protected("docs/kaizen/process.md")


def test_exempts_volatile_trackers():
    assert not hook.is_protected("docs/tech-debt.md")
    assert not hook.is_protected("docs/open-questions.md")
    assert not hook.is_protected("docs/AGENT_MEMORY.md")


def test_konzept_und_entwurf_der_kaizen_neuordnung_bleiben_geschuetzt():
    """Die Handliste der ersten Retro liegt im (ausgenommenen) Archiv und braucht keine eigene
    Ausnahme mehr; ihr alter Pfad ist wieder geschützt. Konzept und Entwurf waren nie ausgenommen."""
    assert hook.is_protected("docs/kaizen/handliste_erste_retro.md")
    assert hook.is_protected("docs/kaizen/entwurf_retro_ablauf.md")
    assert hook.is_protected("docs/kaizen/konzept_kaizen_neu.md")


def test_exempts_archive_and_kaizen_skill():
    assert not hook.is_protected("docs/kaizen/archive/observations_archive.md")
    assert not hook.is_protected(".claude/skills/kaizen/references/lessons_learned_template.md")


def test_does_not_protect_source_code():
    assert not hook.is_protected("Server/Domain/Ingredient.cs")
    assert not hook.is_protected("Client/src/pages/IngredientsPage.tsx")
    assert not hook.is_protected("README.md")


# --- find_volatile_refs ------------------------------------------------------
def test_finds_volatile_id_schemes():
    content = "Siehe TD-S089-1 und LL-S092-1.\nAuch OBS-S100-2 sowie OQ-S042-3."
    refs = hook.find_volatile_refs(content)
    found = {r[1] for r in refs}
    assert found == {"TD-S089-1", "LL-S092-1", "OBS-S100-2", "OQ-S042-3"}


def test_ignores_stable_adr_ids():
    # ADR ist stabil → kein Verstoß
    assert hook.find_volatile_refs("Begründung in ADR-S041-7 und ADR-S084-4.") == []


def test_ref_ok_marker_exempts_the_line():
    content = (
        "Status/Trigger: TD-S089-1 <!-- ref-ok -->\n"
        "Aber hier nicht: LL-S092-1\n"
    )
    refs = hook.find_volatile_refs(content)
    assert {r[1] for r in refs} == {"LL-S092-1"}


def test_reports_line_numbers():
    content = "sauber\nnoch sauber\nhier TD-S090-2 drin"
    refs = hook.find_volatile_refs(content)
    assert refs == [(3, "TD-S090-2")]


def test_clean_content_yields_no_refs():
    assert hook.find_volatile_refs("Nur normaler Text ohne IDs.\nZweite Zeile.") == []


# --- Einstieg über den Dispatcher-Weg ---------------------------------------
def _write(pfad: str, inhalt: str) -> dict:
    return {"tool_name": "Write", "tool_input": {"file_path": pfad, "content": inhalt}}


@pytest.mark.aufrufpfad("check-ref-direction")
def test_check_blockt_volatile_id_in_einer_guideline():
    grund = hook.check(_write("docs/guidelines/aufrufpfad-probe.md", "Siehe TD-S999-1.\n"))
    assert grund and "TD-S999-1" in grund


def test_check_laesst_dieselbe_id_im_volatilen_tracker_durch():
    """Gegenprobe: Der Block oben liegt an der stabilen Zieldatei, nicht an der ID."""
    assert hook.check(_write("docs/tech-debt.md", "Siehe TD-S999-1.\n")) is None


def test_check_nennt_jede_fundstelle_auf_eigener_zeile():
    grund = hook.check(_write("docs/guidelines/aufrufpfad-probe.md", "TD-S999-1\nOBS-S998-2\n"))
    assert grund.split("\n")[:3] == [hook._KOPF.rstrip("\n"), "  - Zeile 1: TD-S999-1",
                                     "  - Zeile 2: OBS-S998-2"]


# --- Absolute und Windows-Pfade ----------------------------------------------------
def test_absoluter_pfad_im_repo_ist_geschuetzt():
    assert hook.is_protected(str(hook._REPO_ROOT / "docs" / "history" / "adr.md"))


def test_absoluter_pfad_ausserhalb_des_repos_ist_nicht_geschuetzt(tmp_path):
    assert not hook.is_protected(str(tmp_path / "docs" / "history" / "adr.md"))


def test_relativer_pfad_mit_backslash_ist_geschuetzt():
    assert hook.is_protected("docs\\history\\adr.md")
    assert not hook.is_protected("docs\\tech-debt.md")


def test_relativer_pfad_haengt_nicht_am_arbeitsverzeichnis(tmp_path, monkeypatch):
    """Der Dispatcher liefert repo-relative Pfade unabhängig davon, wo der Prozess steht."""
    monkeypatch.chdir(tmp_path)
    assert hook.is_protected("docs/history/adr.md")


# Die compute_post_content-Tests standen bis S128 hier und prüften eine LOKALE Kopie mit
# eigener Signatur (tool, file_path, tool_input) – die 18-Zeilen-Duplikation, die jscpd als
# größten Python-Clone meldete. Die Kopie ist entfallen, der Hook nutzt `_hook_io.edit_zustand`;
# geprüft wird die Simulation jetzt in test_hook_io.py.
