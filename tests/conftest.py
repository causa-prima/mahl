"""Gemeinsame Hilfsfunktionen für die Tests des Prozess-Codes.

Die Tests liegen bewusst NEBEN dem Paket, nicht darin: mutmut mutiert `source_paths`,
und läge `tests/` unter `prozesscode/`, mutierte es die Tests gleich mit – ein Mutant im
Test, der den Test grün lässt, wäre als „überlebt" gezählt und sähe aus wie eine Lücke im
Produktivcode.
"""
import itertools
import subprocess
import sys
import os
from pathlib import Path

import pytest

# Repo-Root, damit `prozesscode` als Paket importierbar ist. Zentral hier statt in jeder
# Testdatei: conftest.py lädt pytest vor jedem Testmodul, und 58 Kopien derselben Zeile
# wären genau die Bootstrap-Duplikation, die jscpd im Produktivcode bereits anmahnt.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from prozesscode._mutmut_ausnahmen import UNTER_MUTMUT_UEBERSPRUNGEN
from prozesscode._run_lock import RunLock
from prozesscode._util import REPO_ROOT
from prozesscode.hooks.checks import guard_log, pruefpause
from prozesscode.hooks.checks.common import HookInput, CS_FILE, TS_FILE, TEST_FILE, DOMAIN_EXCLUDED


def pytest_collection_modifyitems(config, items):
    """Überspringt die gelisteten Tests, sobald der Lauf von mutmut kommt.

    `MUTANT_UNDER_TEST` setzt mutmut in jeder seiner Phasen (Stats, Generierung, Bewertung);
    ein gewöhnlicher pytest-Lauf kennt sie nicht.
    """
    del config  # von pytest übergeben, hier ohne Belang
    if "MUTANT_UNDER_TEST" not in os.environ:
        return
    for item in items:
        grund = UNTER_MUTMUT_UEBERSPRUNGEN.get(item.nodeid)
        if grund:
            item.add_marker(pytest.mark.skip(reason=f"unter mutmut: {grund}"))


@pytest.fixture(scope="session")
def _guard_log_verzeichnis(tmp_path_factory):
    return tmp_path_factory.mktemp("guard-log")


_LAUFENDE_NUMMER = itertools.count()


@pytest.fixture(autouse=True)
def _guard_log_ins_leere(_guard_log_verzeichnis, monkeypatch):
    """Kein Test schreibt je ins echte Auslöse-Protokoll.

    Die Dispatcher-Tests rufen `collect_reasons` mit Fixture-Daten auf; seit die Dispatcher
    protokollieren, landete jeder Lauf im Produktionslog. In S128 direkt beobachtet: Der
    Report wies `a`, `c` und `working` als Guards mit je fünf Auslösungen aus. Ein
    Messinstrument, das die eigenen Tests mitzählt, misst sich selbst.

    Ein Verzeichnis je Lauf, eine Datei je Test: Bis S133 bekam jeder Test ein eigenes
    `tmp_path` – bei über 1.400 Tests ein spürbarer Anteil der Laufzeit, nur für einen Pfad.
    """
    monkeypatch.setattr(guard_log, "LOG",
                        _guard_log_verzeichnis / f"guard-{next(_LAUFENDE_NUMMER)}.jsonl")


_ECHTE_LOCKS = REPO_ROOT / ".claude" / "tmp"
_RUN_LOCK_INIT = RunLock.__init__


@pytest.fixture(autouse=True)
def _kein_echter_lauf_lock(tmp_path_factory, monkeypatch):
    """Kein Test nimmt den Lock eines echten Laufs (E2E, Backend-Tests, Stryker).

    Ruft ein Test einen Wrapper über main() auf, griffe er sonst nach dem Lock des Arbeitsbaums: Hält ein
    echter Lauf ihn gerade, bricht der Test ab oder wartet. Unter mutmut kommt dazu, dass also_copy den
    Lock eines laufenden Laufs in den Mutantenbaum kopiert. Tests mit eigenem Lock unter tmp_path bleiben
    unberührt. Umgeleitet wird an der Klasse statt je Modulkonstante, damit es auch für künftige Wrapper gilt.
    """
    ersatz = tmp_path_factory.mktemp("run-locks")

    def umgeleitet(self, target, *args, **kwargs):
        if Path(target).is_relative_to(_ECHTE_LOCKS):
            target = ersatz / Path(target).relative_to(_ECHTE_LOCKS)
        _RUN_LOCK_INIT(self, target, *args, **kwargs)

    monkeypatch.setattr(RunLock, "__init__", umgeleitet)


@pytest.fixture(autouse=True)
def _pruefpause_ins_leere(tmp_path_factory, monkeypatch):
    """Kein Test legt eine echte Prüfpause an: Sie schaltete Suite und Linter der laufenden
    Session stumm, bis zum nächsten Stop."""
    monkeypatch.setattr(pruefpause, "VERZEICHNIS", tmp_path_factory.mktemp("pruefpause") / "p")


def git_repo(verzeichnis, nachrichten: list[str]):
    """Minimales git-Repo in `verzeichnis` mit je einem Commit pro Nachricht.

    Für Werkzeuge, die ihre Zusage an der echten git-Historie festmachen (Trailer, `--grep`) –
    ein nachgebauter `git log`-Output prüfte den eigenen Parser, nicht git.
    """
    def git(*argumente: str) -> None:
        subprocess.run(["git", *argumente], cwd=verzeichnis, check=True)

    git("init", "-q")
    git("config", "user.email", "t@t")
    git("config", "user.name", "T")
    for i, nachricht in enumerate(nachrichten):
        (verzeichnis / f"datei_{i}.txt").write_text(str(i), encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", nachricht)
    return verzeichnis


@pytest.fixture
def tmp_path_als_repo(request):
    """Macht `tmp_path` zum leeren git-Repo, sofern der Test es nutzt.

    Bestandsscans lesen ihre Dateiliste aus git (`repo_kontext.dateien`); ungetrackte Dateien
    zählen mit, ein Commit ist also nicht nötig. Modulweise einzuschalten über
    `pytestmark = pytest.mark.usefixtures("tmp_path_als_repo")`.
    """
    if "tmp_path" in request.fixturenames:
        git_repo(request.getfixturevalue("tmp_path"), [])


def cli_aufruf(monkeypatch, modul, *argumente) -> int:
    """Startet `modul.main()` mit diesen Argumenten; `sys.exit` wird zum Rückgabewert.

    Der gemeinsame Weg der Aufrufpfad-Tests (tests/test_aufrufpfad.py erkennt ihn als Aufruf
    von `main`). In-process statt Subprozess: derselbe Weg ohne Prozessstart je Aufruf.
    """
    monkeypatch.setattr(sys, "argv", [modul.__name__, *argumente])
    try:
        code = modul.main()
    except SystemExit as ende:
        code = ende.code
    return code or 0


def kontext_hinweis(capsys) -> str:
    """Der Hinweis, den ein PostToolUse-Hook per `additionalContext` an das Modell gibt – leer,
    wenn er nichts ausgab. Prüft den Ereignisnamen mit: Er gehört zum Format, das am Modell
    ankommt (docs/process/claude-code-anknuepfung.md, Zeile „PostToolUse-Rückmeldung")."""
    import json

    ausgabe = capsys.readouterr().out
    if not ausgabe:
        return ""
    spezifisch = json.loads(ausgabe)["hookSpecificOutput"]
    assert spezifisch["hookEventName"] == "PostToolUse"
    return spezifisch["additionalContext"]


def make_input(
    file_path: str,
    new_content: str,
    old_content: str = "",
    tool: str = "Edit",
) -> HookInput:
    """Erstellt ein HookInput-Objekt mit automatisch abgeleiteten Flags."""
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
