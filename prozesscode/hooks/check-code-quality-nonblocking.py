#!/usr/bin/env python3
"""PostToolUse-Dispatcher (nicht-blockierend): Heuristische Hinweise und Test-Pattern-Checks.

Schutzziel: Befunde, die ein Urteil brauchen (Lint, Test-Muster, rote Werkzeug-Suite), erscheinen
gleich nach dem Edit statt erst im Gate. Ein Hinweis, keine Sperre.

Kanal: `additionalContext`, Exit 0. Exit 2 + stderr kam zwar ebenso an, Claude Code beschriftete es
aber als „PostToolUse:Edit hook blocking error" – Subagenten hielten Zwischenstände deshalb für
einen gescheiterten Edit.

Werkzeug-Suite, ruff und ESLint reagieren auf Zwischenstände einer Änderung aus mehreren Edits:
Nach ihrem ersten Rot ruhen sie, bis die Änderung fertig ist (`checks/pruefpause.py`).
"""
import json
import sys

from .checks.common import JSON_FEHLER, parse_input
from .checks import eslint_lint, guard_log, mengenangaben, pruefpause, ruff_lint, test_patterns
from .checks import tooling_tests
from .checks.primitives import check_nonblocking as primitives_nonblocking

# Kein Check, der schon im blockierenden Dispatcher steht: Der läuft vor dem Schreiben, ein
# Verstoß kommt hier also nie an (tests/test_dispatcher_listen.py).
CHECKS = [test_patterns.check, primitives_nonblocking,
          tooling_tests.check, ruff_lint.check, eslint_lint.check, mengenangaben.check]


ABLAGE_FEHLER = ("⚠️ Prüfpause gestört ({fehler}) – Werkzeug-Suite, ruff und ESLint laufen ohne "
                 "Pause nach jedem Edit. Ablage prüfen: .claude/tmp/pruefpause/")
CHECK_FEHLER = ("check-code-quality-nonblocking: Werkzeugfehler in {modul}, kein Befund zu deinem "
                "Edit: {fehler} – dieser Check lief nicht. Prüfen: python3 -m pytest "
                "tests/test_dispatcher_hinweise.py; liegt es nicht an deiner Änderung, dem User melden.")
TRENNER = "\n" + "─" * 60 + "\n"


def _kontext(text: str) -> str:
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                              "additionalContext": text}})


def _pause(merker: str | None, datei: str) -> tuple[bool, str | None]:
    """Läuft eine Pause? Dann `datei` vormerken. Fail-open: Eine gestörte Ablage heißt „keine
    Pause" plus Meldung – nie, dass der Dispatcher abbricht und alle Checks ausfallen."""
    if merker is None:
        return False, None
    try:
        if pruefpause.dateien(merker) is None:
            return False, None
        pruefpause.vormerken(merker, datei)
    except OSError as e:
        return False, ABLAGE_FEHLER.format(fehler=e)
    return True, None


def _pause_beginnen(merker: str | None, datei: str) -> str | None:
    """Nach dem ersten Rot: Pause anlegen. Die Meldung dazu – Hinweis oder Störung."""
    if merker is None:
        return None
    try:
        pruefpause.vormerken(merker, datei)
    except OSError as e:
        return ABLAGE_FEHLER.format(fehler=e)
    return pruefpause.HINWEIS.format(merker=merker)


def _laufe(inp, pausiert: bool) -> tuple[list[str], bool]:
    """Die Hinweise der Checks – und ob ein pausierbarer darunter rot war."""
    warnings: list[str] = []
    rote = []
    for check_fn in CHECKS:
        if pausiert and pruefpause.pausierbar(check_fn):
            continue
        try:
            treffer = check_fn(inp)
        except Exception as e:
            warnings.append(CHECK_FEHLER.format(modul=check_fn.__module__, fehler=e))
            continue
        if treffer:
            # Wer gefeuert hat, wird protokolliert – ein Guard ohne jede Auslösung ist
            # entweder kaputt oder überflüssig, und ohne Protokoll fiele beides nie auf.
            guard_log.protokolliere(check_fn.__module__.rpartition(".")[2])
            rote.append(check_fn)
        warnings.extend(treffer)
    return warnings, any(pruefpause.pausierbar(c) for c in rote)


def main() -> None:
    try:
        daten = json.load(sys.stdin)
    except ValueError as e:
        print(f"{JSON_FEHLER}{e}", file=sys.stderr)
        return
    inp = parse_input(daten) if isinstance(daten, dict) else None
    if inp is None:
        return

    merker = pruefpause.merker(daten)
    pausiert, zur_pause = _pause(merker, inp.file_path)
    warnings, pausierbar_rot = _laufe(inp, pausiert)
    if zur_pause is None and pausierbar_rot:  # pausierbar_rot setzt voraus: nicht pausiert
        zur_pause = _pause_beginnen(merker, inp.file_path)
    if zur_pause is not None:
        warnings.append(zur_pause)

    if warnings:
        print(_kontext(TRENNER.join(warnings)))


if __name__ == "__main__":
    main()
