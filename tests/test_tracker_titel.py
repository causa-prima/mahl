"""Tests für tracker_titel und den Anzeige-Hook zeige-tracker-titel.

Der Hook reichert jede Tracker-ID in der ANZEIGE einer Antwort mit ihrem Titel an – das Modell
und der gespeicherte Verlauf bleiben unberührt. Zwei Fehlerarten zählen: eine ID ohne Titel,
obwohl der Eintrag existiert (der Leser kennt ein Format nicht), und ein verfälschter Befehl,
weil in Code ersetzt wurde. Die Antwort kommt in Schüben ganzer Zeilen (belegt S163: ein
Code-Block über drei Schübe), deshalb muss der Hook sich den offenen Code-Zaun merken.
"""
import io
import json
import re
import sys
from importlib import import_module

import pytest

from prozesscode import tracker_titel as tt

hook = import_module("prozesscode.hooks.zeige-tracker-titel")

INDEX = {"OBS-S160-1": "Tracker-IDs sind schwer einzuordnen",
         "ADR-S041-1-SUP": "Hexagonal, abgelöst",
         "LL-S160-1": "Takt-Urteil"}
OBS = "`OBS-S160-1 «Tracker-IDs sind schwer einzuordnen»`"


# --- Titel-Index am echten Bestand ----------------------------------------------------------

@pytest.fixture(scope="module")
def echter_index():
    return tt.titel_index()


@pytest.mark.parametrize("eid, titel", [
    ("OBS-S125-1", "Nackte Tracker-IDs im Gespräch"),                    # OBS-Archiv
    ("LL-S156-1", "Rückfall- und Behandlungsvermerke gemeldet, die es nicht gab"),  # LL-Archiv
    ("CM-S160-1", "Eigene Werkzeuge nehmen unbedachte Eingaben still an"),
    ("TD-S044-1", "STJ/Deserialisierung"),
    ("OQ-S094-1", "Client-seitige Validierung (Instant-Feedback) einführen?"),
    ("ADR-S041-1", "Hexagonal Architecture / Ports & Adapters"),
    ("US-303", "Artikel abhaken"),
    ("US-401", "Undo-Funktion"),                                         # obsolete Story
])
def test_jeder_tracker_liefert_titel(echter_index, eid, titel):
    assert echter_index[eid] == titel


def test_jede_story_der_inhaltslisten_hat_einen_titel(echter_index):
    """Die Inhaltsliste jeder Szenario-Datei nennt ihre Stories als `- US-NNN (Titel) [Stufe]`;
    jede davon muss im Index landen."""
    zeile = re.compile(r"^- (US-\d{3}) \(", re.M)
    stories = {m.group(1) for pfad in tt.ROOT.glob("docs/stories/szenario_*.md")
               for m in zeile.finditer(pfad.read_text(encoding="utf-8"))}
    assert len(stories) > 50
    assert stories <= echter_index.keys()


def test_jede_kopfzeile_im_bestand_hat_einen_titel(echter_index):
    """Vollständigkeit statt Stichprobe: Jede Zeile, die wie ein Eintragskopf beginnt, muss im
    Index landen – sonst kennt ein Leser ein Format nicht, und die ID bleibt still nackt."""
    kopf = re.compile(r"^(?:#{2,3} |\s*- \*\*(?:\[[^\]]+\] )*)(" + tt.ID_RE.pattern + ")", re.M)
    fehlend = set()
    for muster, _ in tt.QUELLEN:
        for pfad in tt.ROOT.glob(muster):
            fehlend |= {m.group(1) for m in kopf.finditer(pfad.read_text(encoding="utf-8"))
                        if m.group(1) not in echter_index}
    assert not fehlend
    assert len(echter_index) > 500  # alle Tracker samt Archiven, nicht nur eine Datei


def _bestand(root, dateien: dict[str, str]):
    for rel, text in dateien.items():
        pfad = root / rel
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(text, encoding="utf-8")


def _volle_quellen(root, **ueberschreiben):
    leer = {muster.replace("*", "1"): "" for muster, _ in tt.QUELLEN}
    _bestand(root, {**leer, **ueberschreiben})


def test_der_aktuelle_titel_schlaegt_den_archivierten(tmp_path):
    """Ein LL wandert bei jeder Retro mit altem Titel in ein Archiv; gilt der neue."""
    _volle_quellen(tmp_path, **{
        "docs/kaizen/lessons_learned.md": "- **LL-S160-1 – Neu**\n",
        "docs/kaizen/archive/session_1.md": "- **[HOCH] [AGENT] [x] LL-S160-1 – Alt**\n"})
    assert tt.titel_index(tmp_path)["LL-S160-1"] == "Neu"


def test_das_juengere_archiv_schlaegt_das_aeltere(tmp_path):
    _volle_quellen(tmp_path, **{
        "docs/kaizen/archive/session_140_to_144.md": "  - **LL-S084-1 – Jünger**\n",
        "docs/kaizen/archive/session_123_to_126.md": "  - **LL-S084-1 – Älter**\n"})
    assert tt.titel_index(tmp_path)["LL-S084-1"] == "Jünger"


def test_eine_fehlende_quelle_scheitert_laut(tmp_path):
    """Eine verschobene Datei ließe sonst einen ganzen Tracker still ohne Titel."""
    _volle_quellen(tmp_path)
    (tmp_path / "docs/tech-debt.md").unlink()
    with pytest.raises(FileNotFoundError, match="docs/tech-debt.md"):
        tt.titel_index(tmp_path)


# --- Anreichern ---------------------------------------------------------------------------

def test_fliesstext_bekommt_den_titel():
    assert tt.anreichern("Siehe OBS-S160-1 und LL-S160-1.\n", INDEX, None) == (
        f"Siehe {OBS} und `LL-S160-1 «Takt-Urteil»`.\n", None)


def test_eine_story_bekommt_ihren_titel():
    index = {"US-303": "Artikel abhaken"}
    assert tt.anreichern("Weiter mit US-303, nicht US-3031.\n", index, None) == (
        "Weiter mit `US-303 «Artikel abhaken»`, nicht US-3031.\n", None)


def test_der_titel_einer_story_kommt_aus_ihrer_inhaltszeile(tmp_path):
    _volle_quellen(tmp_path, **{"docs/stories/szenario_4_x.md":
        "# Szenario 4\n\n- US-401 (Undo-Funktion) [OBSOLET – aufgelöst in US-303]\n"
        "- US-402 (Live-Sync) [PARKING]\n\n*   **US-402 (Live-Sync) [PARKING]:** Als …\n"})
    index = tt.titel_index(tmp_path)
    assert (index["US-401"], index["US-402"]) == ("Undo-Funktion", "Live-Sync")
    assert "US-303" not in index


def test_unbekannte_und_laengere_ids_bleiben_wie_sie_sind():
    text = "OBS-S999-1, OBS-S160-12 und XOBS-S160-1\n"
    assert tt.anreichern(text, INDEX, None) == (text, None)


def test_adr_mit_zusatz_wird_als_ganzes_erkannt():
    assert tt.anreichern("ADR-S041-1-SUP\n", INDEX, None)[0] == "`ADR-S041-1-SUP «Hexagonal, abgelöst»`\n"


def test_ein_titel_mit_backticks_bekommt_einen_laengeren_begrenzer():
    """Sonst endete der Inline-Code mitten im Titel, und der Rest stünde als Fließtext da."""
    index = {"TD-S080-1": "Frontend Deps: `qs`-DoS ``x``"}
    assert tt.anreichern("TD-S080-1\n", index, None)[0] == (
        "``` TD-S080-1 «Frontend Deps: `qs`-DoS ``x``» ```\n")


def test_steht_der_titel_schon_in_der_zeile_kommt_er_nicht_doppelt():
    """Belegt in S163: Die Probe ohne diese Ausnahme zeigte den Titel zweimal."""
    text = "OBS-S160-1 „Tracker-IDs sind schwer einzuordnen“, dann OBS-S160-1\n"
    assert tt.anreichern(text, INDEX, None) == (text, None)


def test_der_titel_einer_zeile_schuetzt_nur_seine_id():
    text = "OBS-S160-1 „Tracker-IDs sind schwer einzuordnen“ und LL-S160-1\n"
    assert tt.anreichern(text, INDEX, None)[0] == (
        "OBS-S160-1 „Tracker-IDs sind schwer einzuordnen“ und `LL-S160-1 «Takt-Urteil»`\n")


def test_inline_code_bleibt_unberuehrt():
    text = "Aufruf `obs get OBS-S160-1` für OBS-S160-1\n"
    assert tt.anreichern(text, INDEX, None)[0] == f"Aufruf `obs get OBS-S160-1` für {OBS}\n"


@pytest.mark.parametrize("zaun", ["```", "~~~", "  ```bash"])
def test_code_block_bleibt_unberuehrt(zaun):
    text = f"vor OBS-S160-1\n{zaun}\nobs get OBS-S160-1\n{zaun.strip()[:3]}\nnach OBS-S160-1\n"
    assert tt.anreichern(text, INDEX, None) == (
        f"vor {OBS}\n{zaun}\nobs get OBS-S160-1\n{zaun.strip()[:3]}\nnach {OBS}\n", None)


def test_ein_offener_zaun_reicht_in_den_naechsten_schub():
    text, zaun = tt.anreichern("```\nobs get OBS-S160-1\n", INDEX, None)
    assert (text, zaun) == ("```\nobs get OBS-S160-1\n", "```")
    assert tt.anreichern("OBS-S160-1\n```\nOBS-S160-1\n", INDEX, zaun) == (
        f"OBS-S160-1\n```\n{OBS}\n", None)


def test_ein_anderer_zaun_schliesst_nicht():
    """Ein ``` innerhalb eines ~~~-Blocks ist Inhalt, kein Ende."""
    assert tt.anreichern("```\nOBS-S160-1\n", INDEX, "~~~") == ("```\nOBS-S160-1\n", "~~~")


def test_die_letzte_zeile_ohne_umbruch_wird_angereichert():
    assert tt.anreichern("Ende OBS-S160-1", INDEX, None) == (f"Ende {OBS}", None)


# --- Hook ----------------------------------------------------------------------------------

@pytest.fixture
def ablage(monkeypatch, tmp_path):
    """Zwei Ebenen, die es noch nicht gibt: Auf einem frischen Klon fehlt `.claude/tmp`."""
    verzeichnis = tmp_path / "tmp" / "zustand"
    monkeypatch.setattr(hook, "VERZEICHNIS", verzeichnis)
    monkeypatch.setattr(hook, "titel_index", lambda: INDEX)
    return verzeichnis


def _schub(delta, index=0, final=False, message_id="m-1"):
    return {"hook_event_name": "MessageDisplay", "message_id": message_id, "index": index,
            "final": final, "delta": delta, "session_id": "s"}


def _lauf(monkeypatch, capsys, daten) -> str:
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(daten)))
    hook.main()
    return capsys.readouterr().out


def _anzeige(monkeypatch, capsys, daten) -> str:
    """Die Anzeige, wie der Harness sie aus der Antwort liest."""
    return json.loads(_lauf(monkeypatch, capsys, daten))["hookSpecificOutput"]["displayContent"]


@pytest.mark.aufrufpfad("zeige-tracker-titel")
def test_hook_ersetzt_die_anzeige(monkeypatch, capsys, ablage):
    aus = json.loads(_lauf(monkeypatch, capsys, _schub("Siehe OBS-S160-1\n")))
    assert aus == {"hookSpecificOutput": {"hookEventName": "MessageDisplay",
                                          "displayContent": f"Siehe {OBS}\n"}}


def test_hook_ohne_aenderung_gibt_nichts_aus(monkeypatch, capsys, ablage):
    assert _lauf(monkeypatch, capsys, _schub("nichts\n")) == ""


def test_hook_ohne_id_laedt_keinen_index(monkeypatch, capsys, ablage):
    """Die meisten Schübe nennen keine ID – sie sollen nicht die Tracker lesen."""
    def verboten():
        raise AssertionError("Index geladen")
    monkeypatch.setattr(hook, "titel_index", verboten)
    assert _lauf(monkeypatch, capsys, _schub("```\nnichts\n")) == ""


def test_hook_merkt_den_zaun_ueber_schuebe(monkeypatch, capsys, ablage):
    _lauf(monkeypatch, capsys, _schub("```\n"))
    assert _lauf(monkeypatch, capsys, _schub("obs get OBS-S160-1\n", index=1)) == ""
    _lauf(monkeypatch, capsys, _schub("```\n", index=2))
    assert _anzeige(monkeypatch, capsys, _schub("OBS-S160-1\n", index=3)) == f"{OBS}\n"


def test_eine_neue_antwort_beginnt_ausserhalb_von_code(monkeypatch, capsys, ablage):
    _lauf(monkeypatch, capsys, _schub("```\n"))
    assert _anzeige(monkeypatch, capsys,
                    _schub("OBS-S160-1\n", message_id="m-2")) == f"{OBS}\n"


def test_der_letzte_schub_raeumt_den_zustand_ab(monkeypatch, capsys, ablage):
    _lauf(monkeypatch, capsys, _schub("```\n"))
    assert list(ablage.iterdir())
    _lauf(monkeypatch, capsys, _schub("", index=1, final=True))
    assert not list(ablage.iterdir())


def test_hook_ignoriert_fremde_ereignisse(monkeypatch, capsys, ablage):
    assert _lauf(monkeypatch, capsys, {"hook_event_name": "Stop", "delta": "OBS-S160-1"}) == ""


def test_message_id_wird_zum_sicheren_dateinamen(monkeypatch, capsys, ablage):
    _lauf(monkeypatch, capsys, _schub("```\n", message_id="../../Ab-1_c"))
    assert [p.name for p in ablage.iterdir()] == ["Ab-1_c.json"]
