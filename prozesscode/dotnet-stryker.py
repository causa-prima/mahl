#!/usr/bin/env python3
"""
dotnet stryker (nativ) + automatische Auswertung via stryker-summary.py.

Verwendung:
  python3 -m prozesscode.dotnet-stryker
  python3 -m prozesscode.dotnet-stryker --mutate Domain/Foo.cs
  python3 -m prozesscode.dotnet-stryker --mutate Domain/Foo.cs,Endpoints/Bar.cs
  python3 -m prozesscode.dotnet-stryker --verbose

Pfade für --mutate: relativ zu Server/ (z.B. Endpoints/Foo.cs) – NICHT repo-root-relativ.
Mehrere Ziele als Kommaliste. Ein Muster ohne Treffer bricht den Lauf ab, statt still über
null Dateien zu laufen.

Stryker startet im Testprojekt (Server.Tests/), nicht im Repo-Root: Dort läge `mahl.slnx`, und
Stryker.NET ab 5.0 wechselte in den Solution-Modus, der `project` ab 5.1 mit Abbruch quittiert.
Im Testprojekt bleibt es im Projektmodus – der dokumentierte Weg dorthin.

Output wird von Server.Tests/StrykerOutput/ nach StrykerOutput/Backend/<timestamp>/reports/
verschoben.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from ._cli import Parser
from ._run_lock import RunLock
from ._stryker_grenzen import PARALLELITAET_BACKEND, begrenzt, mit_parallelitaet
from ._stryker_target import resolve_mutate
from ._wrapper_output import error_lines

_REPO_ROOT        = Path(__file__).resolve().parent.parent
_TMP_FILE         = _REPO_ROOT / ".claude" / "tmp" / "stryker_out.txt"
_CONFIG           = _REPO_ROOT / "stryker-config.json"
_TEST_PROJECT_DIR = _REPO_ROOT / "Server.Tests"
_LAUF_OUT         = _TEST_PROJECT_DIR / "StrykerOutput"
_BACKEND_OUT      = _REPO_ROOT / "StrykerOutput" / "Backend"
_PROJECT_DIR      = _REPO_ROOT / "Server"
_REPORT           = Path("reports") / "mutation-report.json"


def _snapshot_run_dirs() -> set[Path]:
    """Gibt alle aktuellen Timestamp-Ordner unter Server.Tests/StrykerOutput/ zurück."""
    if not _LAUF_OUT.exists():
        return set()
    return {p for p in _LAUF_OUT.iterdir() if p.is_dir()}


def _move_new_run(before: set[Path]) -> Path | None:
    """Verschiebt den neu angelegten Timestamp-Ordner nach StrykerOutput/Backend/ – nur, wenn er
    einen Report enthält. Einen leeren legt Stryker.NET 5.2 auch bei einem Abbruch an."""
    after = _snapshot_run_dirs()
    new_dirs = after - before
    if not new_dirs:
        return None
    # Stryker benennt die Ordner nach Zeitstempel (yyyy-MM-dd.HH-mm-ss): lexikographisch ist
    # chronologisch, der größte Name ist der jüngste Lauf.
    src = max(new_dirs)
    if not (src / _REPORT).is_file():
        return None
    _BACKEND_OUT.mkdir(parents=True, exist_ok=True)
    dest = _BACKEND_OUT / src.name
    shutil.move(str(src), dest)
    return dest


def main() -> None:
    parser = Parser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    # append: Ein wiederholtes Flag ergänzt, statt das vorige still zu überschreiben.
    parser.add_argument("--mutate", metavar="GLOB[,GLOB…]", action="append",
                        help="Datei(en) mutieren, relativ zu Server/ (z.B. Domain/Foo.cs "
                             "oder Domain/Foo.cs,Endpoints/Bar.cs); wiederholbar")
    parser.add_argument("--verbose", action="store_true",
                        help="Alle nicht-getöteten Mutanten (Survived/Ignored/Timeout/NoCoverage) "
                             "mit Status, StatusReason, Zeile, Spalte")
    args = parser.parse_args()

    stryker_args = mit_parallelitaet(["dotnet", "stryker"], PARALLELITAET_BACKEND)
    stryker_args += ["--config-file", str(_CONFIG)]
    if args.mutate:
        for pattern in resolve_mutate(",".join(args.mutate), _PROJECT_DIR, _REPO_ROOT):
            stryker_args += ["--mutate", pattern]

    _TMP_FILE.parent.mkdir(parents=True, exist_ok=True)

    print(f"Starte: {' '.join(stryker_args)}")
    print(f"Live-Output (Fortschritt während des Laufs) → {_TMP_FILE}")
    # Erzwungen, weil stryker-summary.py als Subprozess denselben stdout ungepuffert beschreibt:
    # ohne Flush erscheint dessen Score VOR dieser Startzeile (OBS-S108-4 c).
    sys.stdout.flush()

    before = _snapshot_run_dirs()
    # Binär: Stryker schreibt über den Dateideskriptor, eine Textkodierung griffe hier nie.
    with RunLock(_TMP_FILE), open(_TMP_FILE, "wb") as out:
        result = subprocess.run(begrenzt(stryker_args), cwd=str(_TEST_PROJECT_DIR), stdout=out,
                                stderr=subprocess.STDOUT)

    # Rohoutput nur zeigen, wenn er zur Analyse gebraucht wird: bei Erfolg trägt er nichts bei,
    # was die Auswertung unten nicht besser sagt. Datei bewusst NICHT löschen – sie ist der
    # einzige Weg, einen laufenden Lauf zu beobachten, und erlaubt danach das vollständige
    # Nachlesen. Der nächste Lauf überschreibt sie ohnehin ("wb"); sie existiert, weil sie oben
    # eben angelegt wurde.
    if result.returncode != 0 or args.verbose:
        lines = _TMP_FILE.read_text(encoding="utf-8", errors="replace").splitlines()
        print("\n".join(error_lines(lines, verbose=args.verbose)))

    # Stryker.NET schreibt den Report vor dem Threshold-Check, daher existiert er auch bei
    # Below-Threshold-Exit. Nur wenn kein neuer Report angelegt wurde, ist es ein echter Lauf-Fehler.
    run_dir = _move_new_run(before)
    if run_dir is None:
        print(f"\nStryker hat keinen neuen Report erzeugt (Exit {result.returncode}) – Lauf-Fehler.", file=sys.stderr)
        sys.exit(result.returncode or 1)
    print(f"\nReport verschoben → {run_dir}")
    sys.stdout.flush()

    # stryker-summary ist das maßgebliche Gate (Score < 100 % → exit 1) und deckt sich mit
    # Strykers eigenem break-Threshold. Bei Abweichung gewinnt das Fail.
    # `-m` statt Dateipfad: das Modul nutzt paketinterne Importe und läuft nur mit Paketkontext.
    summary_args = [sys.executable, "-m", "prozesscode.stryker-summary"]
    if args.verbose:
        summary_args.append("--verbose")
    summary_result = subprocess.run(summary_args, cwd=str(_REPO_ROOT))
    sys.exit(summary_result.returncode or (1 if result.returncode != 0 else 0))


if __name__ == "__main__":
    main()
