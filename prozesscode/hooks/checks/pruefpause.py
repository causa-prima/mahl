"""Prüfpause: Nach dem ersten Rot von Werkzeug-Suite, ruff oder ESLint ruhen diese drei, bis die
Änderung fertig ist.

Warum: Der Post-Edit-Dispatcher fährt sie nach jedem einzelnen Edit. Besteht eine Änderung aus
mehreren Edits (Funktion anlegen, Aufruf umstellen, Import ergänzen), meldet er ohne Pause jeden
Zwischenstand als rot – dutzendfach je Lauf, jedes Mal mit voller Ausgabe im Kontext und bis zu
45 s Laufzeit. Diese drei reagieren auf Zwischenstände; die übrigen Checks des Dispatchers prüfen
Muster in der einzelnen Änderung und laufen weiter.

Ablauf: Das erste Rot wird gemeldet, mit dem Hinweis auf die Pause. Danach merkt der Dispatcher nur
noch vor, welche Dateien sich ändern. Aufgehoben wird die Pause vom Agenten
(`python3 -m prozesscode.pruefpause <merker>`, prüft sofort, hebt nur bei Grün auf) oder
spätestens am Turn-Ende (`hooks/pruefpause-ende.py`, Stop und SubagentStop). Endet ein Turn ohne
Stop (Abbruch durch den User), hebt der nächste Prompt die Pause des Hauptagenten auf
(UserPromptSubmit); sonst ruhten die Checks still in den nächsten Turn hinein.

Ein Merker je Agent: Hauptagent und Subagenten editieren parallel, und die Hook-Eingabe eines
Subagenten-Aufrufs trägt die `session_id` des Hauptagenten plus eine eigene `agent_id`
(`docs/process/claude-code-anknuepfung.md`, Zeile „PostToolUse-Rückmeldung").
"""
import json
import os
import re
from pathlib import Path

from . import eslint_lint, ruff_lint, tooling_tests
from .common import HookInput, parse_input

ROOT = Path(__file__).resolve().parents[3]
VERZEICHNIS = ROOT / ".claude" / "tmp" / "pruefpause"

HINWEIS = (
    "⏸ Prüfpause: Werkzeug-Suite, ruff und ESLint laufen ab jetzt nicht mehr nach jedem Edit – "
    "Zwischenstände dieser Änderung melden sich so nicht erneut.\n"
    "  Ist die Änderung fertig: python3 -m prozesscode.pruefpause {merker}\n"
    "  (prüft die seitdem geänderten Dateien und hebt die Pause bei Grün auf). "
    "Spätestens am Turn-Ende prüft der Stop-Hook selbst nach."
)

_UNBEDENKLICH = re.compile(r"[^A-Za-z0-9-]")

# Die pausierbaren Checks und wie das Ende der Pause sie nachprüft – EINE Tabelle, damit kein Check
# ruht, ohne nachgeprüft zu werden. `True`: einmal, für die erste betroffene Datei (die Suite prüft
# das ganze Paket, `modul.betrifft` wählt aus); `False`: je Datei (die Linter prüfen nur sie).
_PAUSIERBAR = ((tooling_tests, True), (ruff_lint, False), (eslint_lint, False))


def pausierbar(check) -> bool:
    """Gehört der Check zu denen, die auf Zwischenstände reagieren?

    Zur Laufzeit nachgesehen, nicht beim Import: So gilt, was gerade im Modul steht.
    """
    return any(check is modul.check for modul, _ in _PAUSIERBAR)


def merker(daten: dict) -> str | None:
    """Name der Pause dieses Agenten – `None` ohne Session (dann gibt es keine Pause)."""
    session = _bereinigt(daten.get("session_id"))
    if not session:
        return None
    agent = _bereinigt(daten.get("agent_id"))
    return f"{session}_{agent}" if agent else session


def _bereinigt(wert) -> str:
    return _UNBEDENKLICH.sub("", wert) if isinstance(wert, str) else ""


def _datei(name: str) -> Path:
    # Auch ein Merker von der Kommandozeile wird Dateiname: kein Pfadtrenner, kein `..`.
    return VERZEICHNIS / (re.sub(r"[^A-Za-z0-9_-]", "", name) + ".json")


def dateien(name: str) -> list[str] | None:
    """Die vorgemerkten Dateien – `None`, wenn keine Pause besteht.

    Eine leere Liste heißt beschädigt: `vormerken` schreibt nie eine leere. Die Pause bleibt dann
    bestehen, ihr Ende meldet den Schaden statt Grün.
    """
    try:
        inhalt = _datei(name).read_bytes()  # json.dumps schreibt reines ASCII
    except FileNotFoundError:
        return None
    try:
        liste = json.loads(inhalt)
    except json.JSONDecodeError:
        return []
    return [d for d in liste if isinstance(d, str)] if isinstance(liste, list) else []


def vormerken(name: str, datei: str) -> None:
    """Pause beginnen oder fortführen und `datei` zum Nachprüfen notieren.

    Atomar (eigene Zwischendatei je Prozess, dann `os.replace`): Parallele Werkzeugaufrufe desselben
    Agenten lösen parallele Hooks aus; ein halb geschriebener Merker wäre sonst „beschädigt".
    """
    liste = dateien(name) or []
    if datei not in liste:
        liste.append(datei)
    VERZEICHNIS.mkdir(parents=True, exist_ok=True)
    zwischen = VERZEICHNIS / f"{_datei(name).stem}.{os.getpid()}.tmp"
    zwischen.write_bytes(json.dumps(liste).encode())
    os.replace(zwischen, _datei(name))


def aufheben(name: str) -> None:
    _datei(name).unlink(missing_ok=True)


def _eingabe(datei: str) -> HookInput:
    # Dieselbe Eingabe, die ein Write auf `datei` erzeugte; die pausierbaren Checks lesen nur den
    # Pfad, der Inhalt steht auf der Platte.
    return parse_input({"tool_name": "Write", "tool_input": {"file_path": datei}})


def pruefe(liste: list[str]) -> list[str]:
    """Die pausierten Checks über die vorgemerkten Dateien: Suite einmal, Linter je Datei.

    Gelöschte Dateien fallen heraus – ein Linter auf einem fehlenden Pfad meldete nur sich selbst.
    """
    vorhanden = [d for d in liste if Path(d).is_file()]
    befunde: list[str] = []
    for modul, einmal in _PAUSIERBAR:
        ziele = next(([d] for d in vorhanden if modul.betrifft(d)), []) if einmal else vorhanden
        for datei in ziele:
            befunde += modul.check(_eingabe(datei))
    return befunde
