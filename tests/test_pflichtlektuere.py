"""Tests für hooks/spiele-pflichtlektuere-ein.py – Guideline und Glossar beim Start eines
Layer-Implementers in seinen Kontext.

Geprüft wird gegen die echten Quelldateien (CGP-echtes-artefakt): Ob die Teile unter den Cap
passen und den ganzen Text tragen, entscheidet der Bestand, nicht eine Fixture.
"""
import io
import json
import re
import sys
from importlib import import_module
from pathlib import Path

import pytest

from prozesscode._injektion import CAP, VORSCHAU, u16

hook = import_module("prozesscode.hooks.spiele-pflichtlektuere-ein")

ROOT = Path(__file__).resolve().parent.parent
MODUL = "prozesscode.hooks.spiele-pflichtlektuere-ein"


def _start(agent_type: str) -> str:
    return json.dumps({"hook_event_name": "SubagentStart", "agent_id": "a1",
                       "agent_type": agent_type, "session_id": "s1"})


def _aufruf(monkeypatch, capsys, teil: int, eingabe: str) -> str:
    """Wie Claude Code den Hook startet: argv mit `--teil`, Ereignis-JSON auf stdin."""
    monkeypatch.setattr(sys, "stdin", io.StringIO(eingabe))
    monkeypatch.setattr(sys, "argv", [MODUL, "--teil", str(teil)])
    hook.main()
    return capsys.readouterr().out


def _kontext(ausgabe: str) -> str:
    daten = json.loads(ausgabe)
    assert daten["hookSpecificOutput"]["hookEventName"] == "SubagentStart"
    return daten["hookSpecificOutput"]["additionalContext"]


def _alle_teile(monkeypatch, capsys, agent_type="frontend-layer-implementer") -> list[str]:
    """Alle registrierten Teile nacheinander, wie die parallel gestarteten Commands.

    Ruft `hook.main()` selbst statt über `_aufruf`: test_aufrufpfad sieht nur eine Ebene
    Hilfsfunktion."""
    ausgaben = []
    for teil in range(1, hook.TEILE + 1):
        monkeypatch.setattr(sys, "stdin", io.StringIO(_start(agent_type)))
        monkeypatch.setattr(sys, "argv", [MODUL, "--teil", str(teil)])
        hook.main()
        ausgaben.append(capsys.readouterr().out)
    return ausgaben


@pytest.mark.aufrufpfad("spiele-pflichtlektuere-ein")
@pytest.mark.parametrize("agent_type", sorted(hook.EMPFAENGER))
def test_implementer_bekommt_guideline_und_glossar_vollstaendig(monkeypatch, capsys, agent_type):
    zeilen = {z for a in _alle_teile(monkeypatch, capsys, agent_type) if a
              for z in _kontext(a).splitlines()}
    for quelle in hook.QUELLEN:
        for zeile in (ROOT / quelle).read_text(encoding="utf-8").splitlines():
            assert zeile in zeilen, f"{quelle}: Zeile fehlt im Eingespielten: {zeile!r}"


@pytest.mark.aufrufpfad("spiele-pflichtlektuere-ein")
def test_jeder_teil_bleibt_unter_dem_cap(monkeypatch, capsys):
    ausgaben = _alle_teile(monkeypatch, capsys)
    for nummer, ausgabe in enumerate(ausgaben, start=1):
        assert u16(ausgabe) <= CAP, f"Teil {nummer}: {u16(ausgabe)} u16 > {CAP}"
    # Umlaute roh, nicht als ä – das kostete sechs units je Zeichen am Cap.
    assert "ä" in ausgaben[0]


@pytest.mark.aufrufpfad("spiele-pflichtlektuere-ein")
def test_genau_ausgeschoepfte_teile_melden_keinen_ueberlauf(monkeypatch, capsys):
    monkeypatch.setattr(hook, "TEILE", len(hook.verteile(hook._abschnitte())))
    assert not any("!!!" in _kontext(a) for a in _alle_teile(monkeypatch, capsys))


@pytest.mark.aufrufpfad("spiele-pflichtlektuere-ein")
def test_teile_unterscheiden_sich_und_nennen_sich(monkeypatch, capsys):
    teile = [_kontext(a) for a in _alle_teile(monkeypatch, capsys) if a]
    assert len(teile) >= 2
    assert len(set(teile)) == len(teile)
    for nummer, text in enumerate(teile, start=1):
        assert text.startswith(f"=== Pflichtlektüre {nummer}/{len(teile)}")
        assert f"--teil {nummer}" in text


@pytest.mark.aufrufpfad("spiele-pflichtlektuere-ein")
def test_andere_agenten_bekommen_nichts(monkeypatch, capsys):
    assert _aufruf(monkeypatch, capsys, 1, _start("code-quality-auditor")) == ""


@pytest.mark.aufrufpfad("spiele-pflichtlektuere-ein")
def test_von_hand_ohne_eingabe_kommt_der_teil_als_text(monkeypatch, capsys):
    ausgabe = _aufruf(monkeypatch, capsys, 1, "")
    assert ausgabe.startswith("=== Pflichtlektüre 1/")
    assert "## KISS – Keep It Simple" in ausgabe or "Glossar" in ausgabe


@pytest.mark.aufrufpfad("spiele-pflichtlektuere-ein")
def test_jeder_teil_nennt_die_quelle_seines_textes_einmal(monkeypatch, capsys):
    teile = [_kontext(a) for a in _alle_teile(monkeypatch, capsys) if a]
    allgemein, glossar = (f"--- {q} ---" for q in hook.QUELLEN)
    assert teile[0].partition("\n\n")[2].startswith(allgemein)
    assert [t.count(allgemein) for t in teile] == [1] + [0] * (len(teile) - 1)
    assert all(t.count(glossar) == 1 for t in teile)


@pytest.mark.aufrufpfad("spiele-pflichtlektuere-ein")
def test_ueberzaehlige_teile_melden_den_ueberlauf_nur_im_letzten(monkeypatch, capsys):
    monkeypatch.setattr(hook, "BUDGET", 3_000)
    gebraucht = len(hook.verteile(hook._abschnitte()))
    assert gebraucht > hook.TEILE
    teile = [_kontext(a) for a in _alle_teile(monkeypatch, capsys)]
    meldung = teile[-1].splitlines()[1]
    assert meldung.startswith(f"!!! Die Pflichtlektüre braucht {gebraucht} Teile, "
                              f"registriert sind {hook.TEILE}: Teil {hook.TEILE + 1} bis "
                              f"{gebraucht} fehlt")
    assert f"--teil {hook.TEILE + 1} usw." in meldung
    assert not any("!!!" in t for t in teile[:-1])
    assert u16(teile[-1].partition("\n\n")[0]) < VORSCHAU


def test_ein_teil_darf_das_budget_genau_ausschoepfen(monkeypatch):
    stuecke = [("a.md", "x" * 40), ("a.md", "y" * 40)]
    monkeypatch.setattr(hook, "BUDGET", u16(hook._rumpf(stuecke)))
    assert hook.verteile(stuecke) == [stuecke]
    monkeypatch.setattr(hook, "BUDGET", u16(hook._rumpf(stuecke)) - 1)
    assert hook.verteile(stuecke) == [stuecke[:1], stuecke[1:]]


@pytest.mark.aufrufpfad("spiele-pflichtlektuere-ein")
def test_teil_ueber_dem_cap_meldet_es_im_kopf(monkeypatch, capsys):
    monkeypatch.setattr(hook, "CAP", 1_000)
    zeile = _kontext(_aufruf(monkeypatch, capsys, 1, _start("backend-layer-implementer"))
                     ).splitlines()[1]
    groesse = re.search(r"\((\d+) von 1000 u16\)", zeile)
    assert zeile.startswith("!!! Dieser Teil überschreitet den Cap")
    assert groesse and int(groesse.group(1)) > 1_000
    assert "--teil 1." in zeile


@pytest.mark.aufrufpfad("spiele-pflichtlektuere-ein")
def test_teil_ohne_inhalt_gibt_nichts_aus(monkeypatch, capsys):
    monkeypatch.setattr(hook, "BUDGET", 50_000)
    assert _aufruf(monkeypatch, capsys, 2, _start("backend-layer-implementer")) == ""


@pytest.mark.aufrufpfad("spiele-pflichtlektuere-ein")
@pytest.mark.parametrize("teil", [0, -1])
def test_teil_unter_eins_gibt_nichts_aus_statt_von_hinten_zu_zaehlen(monkeypatch, capsys, teil):
    assert _aufruf(monkeypatch, capsys, teil, _start("backend-layer-implementer")) == ""


@pytest.mark.aufrufpfad("spiele-pflichtlektuere-ein")
@pytest.mark.parametrize("eingabe", ["{kaputt", "[1, 2]"])
def test_unlesbare_eingabe_laesst_den_start_durch(monkeypatch, capsys, eingabe):
    monkeypatch.setattr(sys, "stdin", io.StringIO(eingabe))
    monkeypatch.setattr(sys, "argv", [MODUL, "--teil", "1"])
    hook.main()
    ausgabe = capsys.readouterr()
    assert ausgabe.out == ""
    if eingabe.startswith("{"):
        assert ausgabe.err.startswith("spiele-pflichtlektuere-ein: unlesbare Hook-Eingabe (Expecting")


@pytest.mark.aufrufpfad("spiele-pflichtlektuere-ein")
def test_von_hand_ohne_inhalt_kommt_nur_eine_leerzeile(monkeypatch, capsys):
    assert _aufruf(monkeypatch, capsys, hook.TEILE, "") == "\n"


@pytest.mark.aufrufpfad("spiele-pflichtlektuere-ein")
def test_fehlende_quelle_nennt_den_ausweg_statt_still_auszufallen(monkeypatch, capsys):
    monkeypatch.setattr(hook, "QUELLEN", ("docs/gibt-es-nicht.md",))
    text = _kontext(_aufruf(monkeypatch, capsys, 1, _start("backend-layer-implementer")))
    assert text.startswith("Pflichtlektüre nicht eingespielt (FileNotFoundError: ")
    assert text.endswith("). Bitte selbst lesen: docs/gibt-es-nicht.md")
    assert _aufruf(monkeypatch, capsys, 2, _start("backend-layer-implementer")) == ""


def test_jeder_teil_ist_in_den_settings_registriert():
    """Aufrufpfad Konfiguration: Fehlt ein `--teil N`, fehlt sein Text lautlos."""
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    befehle = [h["command"] for eintrag in settings["hooks"]["SubagentStart"]
               for h in eintrag["hooks"]]
    registriert = sorted(b.rpartition("--teil ")[2] for b in befehle if MODUL in b)
    assert registriert == [str(n) for n in range(1, hook.TEILE + 1)]
