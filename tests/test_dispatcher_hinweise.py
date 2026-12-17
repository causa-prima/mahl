"""Der nicht blockierende Dispatcher: was `main()` mit den Ergebnissen seiner Checks macht.

Die Checks selbst haben eigene Tests. Hier stehen Attrappen an ihrer Stelle, damit sichtbar
wird, was der Dispatcher entscheidet: ob nach einem werfenden Check die übrigen noch laufen,
unter welchem Namen eine Auslösung ins Guard-Protokoll geht und wie die Hinweise bei Claude
Code ankommen (`additionalContext`, Exit 0 – nicht Exit 2: Den beschriftet Claude Code als
„blocking error", obwohl der Edit ausgeführt ist, OBS-S166-2).
"""
import io
import json
import sys
from importlib import import_module

import pytest

from prozesscode.hooks.checks import guard_log
from tests.conftest import kontext_hinweis

dispatcher = import_module("prozesscode.hooks.check-code-quality-nonblocking")

EINGABE = {"tool_name": "Write", "tool_input": {"file_path": "docs/probe.md", "content": "x"}}


def _check(modul: str, *, meldet=(), wirft: str | None = None):
    def check(_inp):
        if wirft:
            raise RuntimeError(wirft)
        return list(meldet)
    check.__module__ = modul
    return check


def _lauf(monkeypatch, checks, stdin: str = json.dumps(EINGABE)) -> int:
    monkeypatch.setattr(dispatcher, "CHECKS", checks)
    monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
    try:
        dispatcher.main()
    except SystemExit as ende:
        return ende.code
    return 0


def test_nach_einem_werfenden_check_laufen_die_uebrigen_weiter(monkeypatch, capsys):
    """Sonst fiele mit einem kaputten Check jeder spätere aus – darunter die Werkzeug-Suite."""
    code = _lauf(monkeypatch, [_check("prozesscode.hooks.checks.kaputt", wirft="kein Zugriff"),
                               _check("prozesscode.hooks.checks.spaeter", meldet=["Hinweis"])])
    hinweis = kontext_hinweis(capsys)
    assert code == 0
    assert dispatcher.CHECK_FEHLER.format(modul="prozesscode.hooks.checks.kaputt",
                                    fehler="kein Zugriff") in hinweis
    assert "Hinweis" in hinweis


def test_ein_werfender_check_allein_kommt_als_werkzeugfehler_an(monkeypatch, capsys):
    """Vorher stand der Absturz auf stderr und war nur sichtbar, wenn ein anderer Check meldete.
    Im Kontext des Agenten muss er als Werkzeugfehler erkennbar sein, nicht als Befund zum Edit."""
    _lauf(monkeypatch, [_check("prozesscode.hooks.checks.kaputt", wirft="kein Zugriff")])
    assert kontext_hinweis(capsys) == dispatcher.CHECK_FEHLER.format(
        modul="prozesscode.hooks.checks.kaputt", fehler="kein Zugriff")


def test_protokolliert_eine_ausloesung_unter_dem_letzten_namensteil(monkeypatch):
    """guard-stats ordnet nach diesem Namen zu – `checks.spaeter` wäre ein anderer Guard."""
    _lauf(monkeypatch, [_check("prozesscode.hooks.checks.still"),
                        _check("prozesscode.hooks.checks.spaeter", meldet=["Hinweis"])])
    assert guard_log.zaehlstand() == {"spaeter": 1}


def test_trennt_hinweise_durch_eine_linie(monkeypatch, capsys):
    _lauf(monkeypatch, [_check("prozesscode.hooks.checks.a", meldet=["erster", "zweiter"])])
    assert kontext_hinweis(capsys) == "erster\n" + "─" * 60 + "\nzweiter"


@pytest.mark.parametrize("stdin", [json.dumps(EINGABE), "kein JSON", "[1, 2]"])
def test_ohne_hinweis_gibt_er_nichts_aus(monkeypatch, capsys, stdin):
    assert _lauf(monkeypatch, [_check("prozesscode.hooks.checks.still")], stdin) == 0
    assert capsys.readouterr().out == ""


def test_unlesbare_eingabe_nennt_den_grund_auf_stderr(monkeypatch, capsys):
    """Sonst fiele ein kaputter Aufruf durch Claude Code nie auf."""
    _lauf(monkeypatch, [_check("prozesscode.hooks.checks.still")], "kein JSON")
    ausgabe = capsys.readouterr()
    assert ausgabe.out == ""
    assert ausgabe.err.startswith(dispatcher.JSON_FEHLER)
    assert len(ausgabe.err) > len(dispatcher.JSON_FEHLER) + 1
