"""Werkzeug `verwandte-stories`: legt vor einem Gherkin-Workshop die Stories mit gleicher oder
umgekehrter Operation auf derselben Entität vor, dazu die Stellen in ADR und Archiv, die die
Story nennen (CM-S164-1).

Fixture in Bestandsform: Index mit Einleitung, Umkehrtabelle und mehreren Zeilen, mehrere
Szenario-Dateien mit Inhaltsliste und Detailabschnitten, ADR- und Archivdatei mit Abschnitten.
"""
from importlib import import_module

import pytest

from conftest import cli_aufruf

werkzeug = import_module("prozesscode.verwandte-stories")

INDEX = """# User Stories & Szenarien

## Szenarien

| Datei | Thema | User Stories |
|-------|-------|--------------|
| [Szenario 3](stories/szenario_3_einkauf.md) | Einkauf | US-301 … US-303 |

<a id="UST-index"></a>
## Fachlicher Index (Entität × Operation)

Einleitung mit | einem Strich, der keine Tabelle ist.

<a id="UST-umkehrpaare"></a>
**Umkehrpaare:**

| Operation | Umkehr |
|-----------|--------|
| anlegen | löschen |
| abhaken | zurückholen |

<a id="UST-index-tabelle"></a>
| Entität | Operation | Stories |
|---------|-----------|---------|
| Einkaufslisten-Eintrag | anlegen | US-201, US-301 |
| Einkaufslisten-Eintrag | löschen | US-201 |
| Einkaufslisten-Eintrag | abhaken | US-303, US-201 |
| Einkaufslisten-Eintrag | zurückholen | US-303, US-401 |
| Einkaufslisten-Eintrag | sortieren | US-301 |
| Rezept | anlegen | US-602 |
"""

SZENARIO_2 = """# Szenario 2

- US-201 (Pantry-Check) [SKELETON]

---

*   **US-201 (Pantry-Check) [SKELETON]:** Als Planer …
    *   **Akzeptanzkriterien (SKELETON-Version):**
        *   Liste zeigt alles.
    *   **Akzeptanzkriterien (MVP – Liste folgt den Vormerkungen):**
        *   Vormerken bringt Zutaten.
"""

SZENARIO_3 = """# Szenario 3

- US-301 (Intelligente Artikelerfassung) [MVP]
- US-303 (Artikel abhaken) [SKELETON]

---

*   **US-301 (Intelligente Artikelerfassung) [MVP]:** Als Einkäufer …
    *   **Akzeptanzkriterien:**
        *   Suchfeld.

*   **US-303 (Artikel abhaken) [SKELETON]:** Als Einkäufer …
    *   **Akzeptanzkriterien:**
        *   Abhaken.
"""

SZENARIO_4 = """# Szenario 4

- US-401 (Undo-Funktion) [OBSOLET]

*   **US-401 (Undo-Funktion) [OBSOLET]:** Aufgelöst in US-303.
"""

SZENARIO_6 = """# Szenario 6

- US-602 (Manuelle Erfassung) [SKELETON]
"""

ADR = """# ADR

### ADR-S164-1: Einkaufsliste: Abhaken wirkt sofort

**Entscheidung (SKELETON-Stufe von US-303):** Tippen gewinnt.

### ADR-S153-1: Vormerken ohne If-Match

Betrifft US-803, nicht US-3030.
"""

ARCHIV = """# Archiv

## SKELETON-Scope

### Abhaken-Verhalten: BoughtAt-Timestamp, nicht löschen
US-303 spezifiziert "verschieben". Ermöglicht Undo (US-401, V1).
"""


@pytest.fixture
def repo(tmp_path, monkeypatch):
    stories = tmp_path / "docs" / "stories"
    historie = tmp_path / "docs" / "history"
    stories.mkdir(parents=True)
    historie.mkdir(parents=True)
    (stories / "user-stories.md").write_text(INDEX, encoding="utf-8")
    for name, text in [("szenario_2_vorratscheck.md", SZENARIO_2), ("szenario_3_einkauf.md", SZENARIO_3),
                       ("szenario_4_familien-einkauf.md", SZENARIO_4),
                       ("szenario_6_rezept-erfassung.md", SZENARIO_6)]:
        (stories / name).write_text(text, encoding="utf-8")
    (historie / "adr.md").write_text(ADR, encoding="utf-8")
    (historie / "decisions-archive.md").write_text(ARCHIV, encoding="utf-8")
    monkeypatch.setattr(werkzeug, "REPO_ROOT", tmp_path)
    return tmp_path


def _bericht(repo, monkeypatch, capsys, story):
    code = cli_aufruf(monkeypatch, werkzeug, story)
    return code, capsys.readouterr().out


@pytest.mark.aufrufpfad("verwandte-stories")
def test_legt_gleiche_und_umgekehrte_operation_mit_stufen_vor(repo, monkeypatch, capsys):
    code = cli_aufruf(monkeypatch, werkzeug, "US-303")
    aus = capsys.readouterr().out
    assert code == 0
    assert "US-303 (Artikel abhaken) [SKELETON]" in aus
    abhaken = aus.split("Einkaufslisten-Eintrag · abhaken")[1].split("Einkaufslisten-Eintrag ·")[0]
    assert "US-201 (Pantry-Check) [SKELETON, MVP]" in abhaken
    assert "Umkehr „zurückholen“: US-401 (Undo-Funktion) [OBSOLET]" in abhaken
    zurueck = aus.split("Einkaufslisten-Eintrag · zurückholen")[1]
    assert "US-401 (Undo-Funktion) [OBSOLET]" in zurueck.split("Umkehr")[0]
    assert "Umkehr „abhaken“: US-201 (Pantry-Check) [SKELETON, MVP]" in zurueck


def test_bericht_zeilenweise_mit_kopf_und_mehreren_stories_je_zeile(repo, monkeypatch, capsys):
    _code, aus = _bericht(repo, monkeypatch, capsys, "US-201")
    zeilen = aus.splitlines()
    assert zeilen[0] == "Verwandte Stories zu US-201 (Pantry-Check) [SKELETON, MVP]"
    assert ("  Umkehr „zurückholen“: US-303 (Artikel abhaken) [SKELETON]; US-401 (Undo-Funktion) [OBSOLET]"
            in zeilen)
    assert "Stellen in Entscheidungen und Archiv, die US-201 nennen:" in zeilen


def test_operation_ohne_umkehr_zeigt_nur_dieselbe_operation(repo, monkeypatch, capsys):
    code, aus = _bericht(repo, monkeypatch, capsys, "US-301")
    sortieren = aus.split("Einkaufslisten-Eintrag · sortieren")[1].split("Stellen in")[0]
    assert code == 0
    assert sortieren.strip() == f"dieselbe Operation: {werkzeug.KEINE}"


@pytest.mark.aufrufpfad("verwandte-stories")
def test_hilfe_nennt_zweck_und_argument(monkeypatch, capsys):
    code = cli_aufruf(monkeypatch, werkzeug, "--help")
    aus = capsys.readouterr().out
    assert code == 0
    assert "Verwandte Stories vorlegen:" in aus  # argparse bricht die Beschreibung um
    assert "Story-ID, z.B. US-303" in aus


def test_die_story_selbst_und_fremde_entitaeten_erscheinen_nicht_als_verwandt(repo, monkeypatch, capsys):
    _code, aus = _bericht(repo, monkeypatch, capsys, "US-303")
    rumpf = aus.split("\n", 1)[1].split("Stellen in")[0]
    assert "US-303" not in rumpf
    assert "US-602" not in aus
    assert "US-301" not in aus


def test_umkehr_gilt_in_beide_richtungen(repo, monkeypatch, capsys):
    _code, aus = _bericht(repo, monkeypatch, capsys, "US-301")
    assert "Einkaufslisten-Eintrag · anlegen" in aus
    assert "dieselbe Operation: US-201 (Pantry-Check) [SKELETON, MVP]" in aus
    assert "Umkehr „löschen“: US-201 (Pantry-Check) [SKELETON, MVP]" in aus


def test_nennt_adr_und_archiv_abschnitte_mit_der_id(repo, monkeypatch, capsys):
    _code, aus = _bericht(repo, monkeypatch, capsys, "US-303")
    stellen = aus.split("Stellen in")[1]
    assert "docs/history/adr.md:3 – ADR-S164-1: Einkaufsliste: Abhaken wirkt sofort" in stellen
    assert ("docs/history/decisions-archive.md:5 – Abhaken-Verhalten: BoughtAt-Timestamp, nicht löschen"
            in stellen)
    # Wortgrenze: US-3030 ist eine andere ID.
    assert "ADR-S153-1" not in stellen


def test_ohne_stellen_sagt_es_das(repo, monkeypatch, capsys):
    _code, aus = _bericht(repo, monkeypatch, capsys, "US-301")
    assert werkzeug.KEINE_STELLEN in aus


def test_story_ohne_zeile_im_index_scheitert_laut(repo, monkeypatch, capsys):
    (repo / "docs" / "stories" / "szenario_6_rezept-erfassung.md").write_text(
        SZENARIO_6 + "- US-699 (Neu) [V1]\n", encoding="utf-8")
    code, aus = _bericht(repo, monkeypatch, capsys, "US-699")
    assert code == 1
    assert "US-699" in aus and "UST-index-tabelle" in aus


def test_unbekannte_story_scheitert_laut(repo, monkeypatch, capsys):
    code, aus = _bericht(repo, monkeypatch, capsys, "US-998")
    assert code == 1
    assert "US-998" in aus and "docs/stories/" in aus


def test_index_mit_unbekannter_story_scheitert_laut(repo, monkeypatch, capsys):
    index = repo / "docs" / "stories" / "user-stories.md"
    index.write_text(INDEX + "| Rezept | ändern | US-697, US-696 |\n", encoding="utf-8")
    code, aus = _bericht(repo, monkeypatch, capsys, "US-303")
    assert code == 1
    assert "US-696, US-697" in aus


def test_fehlende_index_tabelle_scheitert_laut(repo, monkeypatch, capsys):
    index = repo / "docs" / "stories" / "user-stories.md"
    index.write_text(INDEX.replace('<a id="UST-index-tabelle"></a>', ""), encoding="utf-8")
    code, aus = _bericht(repo, monkeypatch, capsys, "US-303")
    assert code == 1
    assert "UST-index-tabelle" in aus


def test_echter_bestand_legt_us_401_zu_us_303_vor(monkeypatch, capsys):
    """Der Fall, der CM-S164-1 ausgelöst hat: US-303 nahm das Zurückholen auf, das allein
    US-401 trug, und hob den Aufschub im Archiv auf – beides muss der Schritt vorlegen."""
    code = cli_aufruf(monkeypatch, werkzeug, "US-303")
    aus = capsys.readouterr().out
    assert code == 0
    assert "US-401 (Undo-Funktion) [OBSOLET]" in aus
    assert "docs/history/decisions-archive.md" in aus


def test_echter_bestand_jede_story_steht_im_index(monkeypatch, capsys):
    """Neue Stories bekommen ihre Zeile beim Anlegen – sonst fehlt sie im Workshop-Schritt."""
    texte = werkzeug.story_texte()
    fehlend = sorted(set(werkzeug.titel(texte)) - werkzeug.indizierte_stories(werkzeug.index_text()))
    assert not fehlend, f"Ohne Zeile im fachlichen Index: {fehlend}"
