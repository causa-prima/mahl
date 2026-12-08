"""Gemeinsame Hilfsfunktionen für alle Code-Quality-Checks."""
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from ... import anchors

BLOCKING_DISCUSSION_NOTE = (
    "Falls eine der blockierten Änderungen nach den Guidelines korrekt sein sollte, "
    "bitte Rücksprache mit dem Aufrufer halten."
)

JSON_FEHLER = "check-code-quality: JSON-Parsing fehlgeschlagen: "

CS_FILE = re.compile(r'\.cs$')
TS_FILE = re.compile(r'\.(ts|tsx)$')

TEST_FILE = re.compile(
    r'[/\\](?:Tests?|test|__tests__)[/\\]'
    r'|\.Tests[/\\]'          # e.g. Server.Tests/foo.cs
    r'|Tests\.cs$'
    r'|\.Tests\.'
    r'|\.test\.(ts|tsx)$'
    r'|\.spec\.(ts|tsx)$'
)

# Pfade, die von Domain-Checks (Primitive, Konstruktoren) ausgenommen sind. Nur, was es im Repo gibt:
# Ein Eintrag ohne Datei ist ein Ausweg, den niemand braucht. Testdateien schließen beide Checks
# zusätzlich über `is_test` aus.
DOMAIN_EXCLUDED = re.compile(
    # Server referenziert Infrastructure, nicht umgekehrt – die Domänentypen (internal in Server) sind
    # dort unerreichbar. Enthält DbTypes, Migrationen und die Postgres-spezifischen Helfer.
    r'(?:^|[/\\])Infrastructure[/\\]'
    r'|[/\\]Dtos[/\\]'
    r'|\wAttribute\.cs$'      # Attribut-Argumente sind Konstanten (string/int), keine Domänentypen
)


# Pfade, die von Immutability-Checks ausgenommen sind (DTOs bewusst NICHT ausgenommen)
IMMUTABILITY_EXCLUDED = re.compile(
    r'[/\\](?:Migrations|DatabaseTypes)[/\\]'
    r'|DbContext\.cs$'            # EF DbContext muss class sein – kein record
    r'|(?:^|[/\\])Program\.cs$'  # public partial class Program für WebApplicationFactory
    r'|\wAttribute\.cs$'          # Records dürfen nicht von System.Attribute erben (CS8864)
    r'|[/\\](?:Tests?|test)[/\\]'
    r'|\.Tests[/\\]'          # e.g. Server.Tests/foo.cs
    r'|Tests\.cs$'
    r'|\.Tests\.'
)


@dataclass
class HookInput:
    tool: str
    file_path: str
    new_content: str
    old_content: str  # nur bei Edit befüllt, sonst ""
    is_cs: bool
    is_ts: bool
    is_test: bool
    is_domain_excluded: bool


# Feste Optionen für `git show`. Das Zeitlimit (Sekunden) hält einen Hook davon ab zu hängen, ist aber
# kein beobachtbares Verhalten – als Konstante erzeugt mutmut daraus keine äquivalenten Mutanten.
_GIT_OPTIONEN = {"capture_output": True, "text": True, "timeout": 5}


def repo_relativ(file_path: str) -> str | None:
    """Pfad ab Repo-Wurzel mit `/` – None außerhalb des Repos."""
    try:
        return Path(file_path).resolve().relative_to(anchors.REPO_ROOT.resolve()).as_posix()
    except ValueError:
        return None


def stand_in_git(rel: str | None) -> str:
    """Vorher-Stand für Write: Im PostToolUse-Hook ist die Datei schon überschrieben. Unversioniert
    oder außerhalb des Repos (`rel` None) → leer (alles neu)."""
    if rel is None:
        return ""
    try:
        lauf = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=anchors.REPO_ROOT, **_GIT_OPTIONEN)
    except (OSError, subprocess.SubprocessError):
        return ""
    return lauf.stdout if lauf.returncode == 0 else ""


def parse_input(data: dict | None = None) -> HookInput | None:
    """Parsed den Hook-Input. Ohne `data` wird von stdin gelesen (Standalone-Aufruf);
    mit `data` wird das bereits gelesene Dict verwendet (Dispatcher-Aufruf – stdin
    ist dann schon konsumiert und kann nicht erneut gelesen werden)."""
    if data is None:
        try:
            data = json.load(sys.stdin)
        except Exception as e:
            print(f"{JSON_FEHLER}{e}", file=sys.stderr)
            return None

    tool = data.get("tool_name", "")
    tool_input = data.get("tool_input", {})
    file_path = tool_input.get("file_path", "")

    if tool == "Edit":
        new_content = tool_input.get("new_string", "")
        old_content = tool_input.get("old_string", "")
    elif tool == "Write":
        new_content = tool_input.get("content", "")
        old_content = ""
    else:
        return None  # kein Edit/Write – nichts zu prüfen

    return HookInput(
        tool=tool,
        file_path=file_path,
        new_content=new_content,
        old_content=old_content,
        is_cs=bool(CS_FILE.search(file_path)),
        is_ts=bool(TS_FILE.search(file_path)),
        is_test=bool(TEST_FILE.search(file_path)),
        is_domain_excluded=bool(DOMAIN_EXCLUDED.search(file_path)),
    )
