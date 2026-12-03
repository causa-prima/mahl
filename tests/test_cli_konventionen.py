"""Jeder Parser unter prozesscode/ lehnt abgekürzte und wiederholte Einzelwert-Optionen ab.

argparse nimmt standardmäßig jedes eindeutige Präfix einer Option an. Kommt eine Option hinzu,
deren Name Präfix einer bestehenden ist, oder vertippt man sich zu einem Präfix, läuft der Aufruf
still als die längere Option – bei den Tracker-Werkzeugen landet das in den Dateien. Darum baut
jedes Werkzeug seinen Parser über `prozesscode._cli.Parser`, nie direkt über `ArgumentParser`.
"""
import argparse
import ast
from pathlib import Path

import pytest

from conftest import cli_aufruf
from prozesscode._cli import Parser

ROOT = Path(__file__).resolve().parent.parent


def _direkte_parser(quelltext: str) -> list[int]:
    return [k.lineno for k in ast.walk(ast.parse(quelltext))
            if isinstance(k, ast.Call)
            and (getattr(k.func, "attr", None) or getattr(k.func, "id", None)) == "ArgumentParser"]


def test_kein_werkzeug_baut_seinen_parser_direkt():
    funde = [f"{pfad.relative_to(ROOT)}:{zeile}"
             for pfad in sorted((ROOT / "prozesscode").rglob("*.py"))
             if "__pycache__" not in pfad.parts
             for zeile in _direkte_parser(pfad.read_text(encoding="utf-8"))]
    assert funde == [], ("Parser über prozesscode._cli.Parser bauen – ArgumentParser ergänzt "
                         "abgekürzte Optionen still:\n  " + "\n  ".join(funde))


# Werkzeuge, die bewusst ohne Parser laufen – je mit Grund.
OHNE_PARSER = {
    "prozesscode/commit_msg.py": "git-Hook: git übergibt genau den Pfad der Nachricht, main prüft die Anzahl",
    "prozesscode/user-message.py": "ruft der Harness ohne Argumente auf; fail-open, ein Abbruch "
                                   "an einem Argument bräche das",
}


def test_jedes_werkzeug_mit_aufruf_baut_einen_parser():
    """Ohne Parser nimmt ein Werkzeug jedes Argument still hin: `guard-stats --help` gab den
    Bericht aus, `check-atdd-gate @US-1 run-3 run-4` lief still als run-3. Hooks lesen stdin
    und sind ausgenommen."""
    funde = [rel for pfad in sorted((ROOT / "prozesscode").rglob("*.py"))
             if "hooks" not in pfad.parts and "__pycache__" not in pfad.parts
             if '__name__ == "__main__"' in (text := pfad.read_text(encoding="utf-8"))
             if "Parser(" not in text
             if (rel := pfad.relative_to(ROOT).as_posix()) not in OHNE_PARSER]
    assert funde == [], "Parser über prozesscode._cli.Parser bauen:\n  " + "\n  ".join(funde)


def test_ausnahmen_ohne_parser_gibt_es_noch():
    """Gegenprobe gegen eine veraltete Liste: Jede Ausnahme steht für eine echte Datei."""
    assert all((ROOT / rel).exists() for rel in OHNE_PARSER)


@pytest.mark.parametrize("modul, argumente", [
    ("prozesscode.guard-stats", ["--gibt-es-nicht"]),
    ("prozesscode.ordinale", ["--gibt-es-nicht"]),
    ("prozesscode.check-atdd-gate", ["@US-904", "run-3", "run-4"]),
])
def test_werkzeug_weist_unbekannte_argumente_ab(modul, argumente, monkeypatch, capsys):
    from importlib import import_module
    assert cli_aufruf(monkeypatch, import_module(modul), *argumente) == 2
    assert "unrecognized arguments" in capsys.readouterr().err


@pytest.mark.parametrize("quelltext, erwartet", [
    ("argparse.ArgumentParser(description='x')", [1]),
    ("ArgumentParser()", [1]),
    # Gegenprobe: der eigene Parser und andere Aufrufe bleiben unbeanstandet.
    ("Parser(description='x')", []),
    ("sub.add_parser('get', help='x')", []),
])
def test_pruefung_erkennt_direkte_parser(quelltext, erwartet):
    assert _direkte_parser(quelltext) == erwartet


def _mit_unterbefehl(klasse) -> argparse.ArgumentParser:
    parser = klasse(prog="werkzeug")
    parser.add_argument("--beobachtung-anhaengen")
    setzen = parser.add_subparsers(dest="befehl").add_parser("set")
    setzen.add_argument("--titel-neu")
    return parser


@pytest.mark.parametrize("argumente", [
    ["--beobachtung=x"],
    ["set", "--titel=x"],  # Unterbefehl-Parser erben die Einstellung
])
def test_parser_lehnt_abgekuerzte_optionen_ab(argumente, capsys):
    with pytest.raises(SystemExit) as ende:
        _mit_unterbefehl(Parser).parse_args(argumente)
    assert ende.value.code == 2
    assert "unrecognized arguments" in capsys.readouterr().err


@pytest.mark.parametrize("argumente", [["--beobachtung=x"], ["set", "--titel=x"]])
def test_argparse_selbst_ergaenzt_die_abkuerzung(argumente):
    """Gegenprobe: Ohne den eigenen Parser liefe derselbe Aufruf still durch."""
    assert _mit_unterbefehl(argparse.ArgumentParser).parse_args(argumente)


@pytest.mark.parametrize("argumente, option", [
    (["--beobachtung-anhaengen", "a", "--beobachtung-anhaengen", "b"], "--beobachtung-anhaengen"),
    (["--beobachtung-anhaengen=a", "--beobachtung-anhaengen=b"], "--beobachtung-anhaengen"),
    (["set", "--titel-neu", "a", "--titel-neu", "b"], "--titel-neu"),  # auch im Unterbefehl
])
def test_parser_lehnt_wiederholte_einzelwert_optionen_ab(argumente, option, capsys):
    with pytest.raises(SystemExit) as ende:
        _mit_unterbefehl(Parser).parse_args(argumente)
    assert ende.value.code == 2
    assert f"{option} mehrfach angegeben" in capsys.readouterr().err


def test_argparse_selbst_laesst_den_letzten_wert_still_gewinnen():
    """Gegenprobe: Ohne den eigenen Parser ersetzte das zweite --filter das erste still."""
    parser = _mit_unterbefehl(argparse.ArgumentParser)
    argumente = parser.parse_args(["--beobachtung-anhaengen", "a", "--beobachtung-anhaengen", "b"])
    assert argumente.beobachtung_anhaengen == "b"


def test_wiederholbare_optionen_bleiben_wiederholbar():
    parser = Parser(prog="werkzeug")
    parser.add_argument("--mutate", action="append")
    parser.add_argument("--verbose", action="store_true")
    argumente = parser.parse_args(["--mutate", "a", "--mutate", "b", "--verbose", "--verbose"])
    assert (argumente.mutate, argumente.verbose) == (["a", "b"], True)


def test_derselbe_parser_nimmt_jeden_aufruf_einzeln():
    """Die Zählung gilt je Aufruf von parse_args, nicht über die Lebensdauer des Parsers."""
    parser = _mit_unterbefehl(Parser)
    assert parser.parse_args(["--beobachtung-anhaengen", "a"]).beobachtung_anhaengen == "a"
    assert parser.parse_args(["--beobachtung-anhaengen", "b"]).beobachtung_anhaengen == "b"
