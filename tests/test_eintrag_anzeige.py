"""Werkzeug `eintrag-anzeige`: der Text, den der Mod nach einem Klick im Pane zeigt.

Geprüft am echten Bestand: Zählen tut, dass jede Form von ID, die in einer Antwort klickbar ist,
auch einen Volltext liefert – samt Titeln aus demselben Code wie die Anzeige der Antworten.
"""
import re
from importlib import import_module

import pytest

from conftest import cli_aufruf
from prozesscode import tracker_titel as tt

werkzeug = import_module("prozesscode.eintrag-anzeige")


def _zeige(monkeypatch, capsys, ziel) -> str:
    assert cli_aufruf(monkeypatch, werkzeug, ziel) == 0
    return capsys.readouterr().out


@pytest.mark.aufrufpfad("eintrag-anzeige")
@pytest.mark.parametrize("ziel, kopf", [
    ("CM-S116-1", "### CM-S116-1 – "),
    ("ADR-S164-1", "### ADR-S164-1: "),
    ("LL-S156-1", "LL-S156-1 – "),                 # LL-Archiv
    ("OBS-S160-1", "## OBS-S160-1 – "),            # OBS-Archiv
    ("TD-S044-1", "TD-S044-1"),
    ("OQ-S094-1", "OQ-S094-1"),
    ("US-303", "**US-303 (Artikel abhaken)"),
])
def test_jede_art_von_eintrag_kommt_mit_volltext(monkeypatch, capsys, ziel, kopf):
    assert cli_aufruf(monkeypatch, werkzeug, ziel) == 0
    aus = capsys.readouterr().out
    assert kopf in "\n".join(aus.splitlines()[:3])
    assert len(aus.splitlines()) > 2


def test_genannte_ids_tragen_ihren_titel(monkeypatch, capsys):
    aus = _zeige(monkeypatch, capsys, "CM-S116-1")
    titel = tt.titel_index()["CM-S127-1"]
    assert f"CM-S127-1 «{titel}»" in aus


def test_die_beobachtung_kommt_samt_vorpraegung(monkeypatch, capsys):
    """Die Vorprägung wird nur dem Agenten vorenthalten; der User sieht den ganzen Eintrag."""
    aus = _zeige(monkeypatch, capsys, "OBS-S160-1")
    assert "- Vorprägung: Idee des Users" in aus


def test_ein_anker_liefert_seinen_abschnitt_mit_fundort(monkeypatch, capsys):
    aus = _zeige(monkeypatch, capsys, "KPI-kommunikation")
    assert aus.startswith("`docs/kaizen/principles.md`\n\n## Kommunikation & Argumentation\n")
    assert '<a id="' not in aus


@pytest.mark.parametrize("ziel", ["CM-S999-1", "US-999", "KPI-gibt-es-nicht", "quatsch"])
def test_unbekanntes_scheitert_laut(monkeypatch, capsys, ziel):
    assert cli_aufruf(monkeypatch, werkzeug, ziel) == 1
    aus = capsys.readouterr()
    assert (aus.out, aus.err) == ("", werkzeug.UNBEKANNT.format(ziel=ziel) + "\n")


def test_der_aufruf_haengt_nicht_am_arbeitsverzeichnis(monkeypatch, capsys, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert "### CM-S116-1 – " in _zeige(monkeypatch, capsys, "CM-S116-1")


def test_die_hilfe_erklaert_ziel_und_beispiele(monkeypatch, capsys):
    monkeypatch.setenv("COLUMNS", "200")  # sonst bricht argparse am Bindestrich um
    aus = _zeige(monkeypatch, capsys, "--help")
    assert werkzeug.__doc__.strip() in aus
    assert " ".join(werkzeug.HILFE_ZIEL.split()) in " ".join(aus.split())


STORIES = """# Szenario 9

- US-901 (Eins) [MVP]
- US-902 (Zwei) [OBSOLET – aufgelöst in US-901]

*   **US-901 (Eins) [MVP]:** Als Koch …
    *   **Akzeptanzkriterien:**

        *   Nach einer Leerzeile.

*   **US-902 (Zwei) [OBSOLET]:** Aufgelöst.

## Nächster Abschnitt
"""


def test_eine_story_endet_vor_der_naechsten_und_vor_der_ueberschrift():
    assert werkzeug.story_block(STORIES, "US-901") == (
        "*   **US-901 (Eins) [MVP]:** Als Koch …\n    *   **Akzeptanzkriterien:**\n\n"
        "        *   Nach einer Leerzeile.")
    assert werkzeug.story_block(STORIES, "US-902") == "*   **US-902 (Zwei) [OBSOLET]:** Aufgelöst."
    assert werkzeug.story_block(STORIES, "US-903") is None


def test_jede_story_der_inhaltslisten_hat_einen_block():
    texte = [p.read_text(encoding="utf-8") for p in tt.ROOT.glob("docs/stories/szenario_*.md")]
    stories = {m for t in texte for m in re.findall(r"^- (US-\d{3}) \(", t, re.M)}
    assert len(stories) > 50
    assert not {s for s in stories if not any(werkzeug.story_block(t, s) for t in texte)}
