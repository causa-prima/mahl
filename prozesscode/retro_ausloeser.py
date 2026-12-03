"""Retro-Auslöser: Retro nach 15 Defekten, frühestens nach 5 Sessions; spätestens nach 15 Sessions.

Regel und Begründung: docs/kaizen/process.md#KPR-retro-trigger.

Defekte sind die LL-Einträge der aktuellen `lessons_learned.md`, gleich in welchem Format – die
Datei kann beim Formatwechsel beide enthalten. Sessions zählt die Git-Historie
(Session-Ende-Trailer), nicht die Datei: Eine Session ohne Defekt hat dort keine Überschrift.
Die Grenze ist das Ende der jüngsten archivierten Periode (`session_<X>_to_<Y>.md` → Y).
"""
import re
import sys
from pathlib import Path

from ._cli import Parser
from ._util import REPO_ROOT
from .repo_kontext import abgeschlossene_sessions

DEFEKT_SCHWELLE = 15
SESSION_SCHWELLE = 15
# Hält den gemeinten Abstand, auch wenn dichter erfasst wird und die Defekte schneller kommen.
MINDEST_SESSIONS = 5

DEFAULT_FILE = Path(REPO_ROOT) / "docs" / "kaizen" / "lessons_learned.md"
DEFAULT_ARCHIVE = Path(REPO_ROOT) / "docs" / "kaizen" / "archive"

# Ein Eintrag beginnt mit `- **`, in jedem Format: mit oder ohne Tags davor, mit oder ohne ID
# (die ältesten Archive haben keine). Andere Zeilen dieser Form stehen nur im Kopf-Kommentar.
LL_EINTRAG_RE = re.compile(r"^- \*\*", re.M)
# Der Kopf dokumentiert das Format mit Beispielzeilen; sie sind keine Einträge.
KOMMENTAR_RE = re.compile(r"<!--.*?-->", re.S)
PERIODE_RE = re.compile(r"^session_\d+_to_(\d+)\.md$")

OK = "OK"
FAELLIG = "RETRO FÄLLIG"
WARTET = "WARTET: frühestens nach {n} Sessions"
SESSIONS_UNBEKANNT = "Sessions unbekannt (git-Historie nicht lesbar)"
DATEI_FEHLT = "Fehler: {pfad} nicht gefunden – Pfad über --file angeben."
BESCHREIBUNG = "Zählt Defekte und Sessions seit der letzten Retro."
HILFE_FILE = "Pfad zur lessons_learned.md"
HILFE_ARCHIVE = "Archiv-Ordner mit den Perioden session_<X>_to_<Y>.md"


def defekte(text: str) -> int:
    return len(LL_EINTRAG_RE.findall(KOMMENTAR_RE.sub("", text)))


def letzte_retro(archiv: Path) -> int:
    """Ende der jüngsten archivierten Periode; 0, wenn es keine gibt."""
    enden = [int(m.group(1)) for p in archiv.iterdir() if (m := PERIODE_RE.match(p.name))]
    return max(enden, default=0)


def sessions_seit(abgeschlossen: list[int], grenze: int) -> int:
    return sum(1 for nummer in abgeschlossen if nummer > grenze)


def _status(anzahl_defekte: int, anzahl_sessions: int | None) -> str:
    if anzahl_sessions is None:
        # Ohne Git-Historie ist der Mindestabstand nicht prüfbar – lieber zu früh als still.
        return FAELLIG if anzahl_defekte >= DEFEKT_SCHWELLE else OK
    if anzahl_sessions >= SESSION_SCHWELLE:
        return FAELLIG
    if anzahl_defekte < DEFEKT_SCHWELLE:
        return OK
    return FAELLIG if anzahl_sessions >= MINDEST_SESSIONS else WARTET.format(n=MINDEST_SESSIONS)


def befund(anzahl_defekte: int, anzahl_sessions: int | None) -> str:
    sessions = (SESSIONS_UNBEKANNT if anzahl_sessions is None
                else f"{anzahl_sessions}/{SESSION_SCHWELLE} Sessions")
    return (f"Retro-Auslöser: {anzahl_defekte}/{DEFEKT_SCHWELLE} Defekte, {sessions}"
            f"  [{_status(anzahl_defekte, anzahl_sessions)}]")


def main(argv: list[str] | None = None) -> int:
    parser = Parser(description=BESCHREIBUNG)
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE, help=HILFE_FILE)
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE, help=HILFE_ARCHIVE)
    args = parser.parse_args(argv)

    if not args.file.exists():
        print(DATEI_FEHLT.format(pfad=args.file), file=sys.stderr)
        return 1
    abgeschlossen = abgeschlossene_sessions(Path(REPO_ROOT))
    # Leer heißt: git lief nicht. Null Sessions zu melden, verschwiege den Ausfall.
    anzahl_sessions = (sessions_seit(abgeschlossen, letzte_retro(args.archive))
                       if abgeschlossen else None)
    print(befund(defekte(args.file.read_text(encoding="utf-8")), anzahl_sessions))
    return 0  # Report, kein Gate: Der Befund steht im stdout, nicht im Exit-Code


if __name__ == "__main__":
    sys.exit(main())
