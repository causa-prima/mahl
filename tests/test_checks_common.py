"""Tests für checks/common.py – Pfad ab Repo-Wurzel und Vorher-Stand aus git.

Beide nutzen die PostToolUse-Checks (Primitive, Mengenangaben): Dort ist eine mit Write ersetzte
Datei schon überschrieben, der Vorher-Stand kommt aus HEAD.
"""
import subprocess

from prozesscode import anchors
from prozesscode.hooks.checks import common

_ECHTE_DATEI = "docs/guidelines/coding-guideline-general.md"


def test_stand_in_git_liest_den_commit_stand_auch_aus_fremdem_arbeitsverzeichnis(tmp_path, monkeypatch):
    """Hooks laufen nicht zwingend im Repo-Root."""
    monkeypatch.chdir(tmp_path)
    assert "KISS" in common.stand_in_git(_ECHTE_DATEI)


def test_stand_in_git_ist_leer_fuer_unversionierte_dateien():
    assert common.stand_in_git("docs/gibt-es-nicht.md") == ""


def test_stand_in_git_ist_leer_ausserhalb_des_repos():
    assert common.stand_in_git(None) == ""


def test_stand_in_git_ist_leer_wenn_git_scheitert(monkeypatch):
    def run(*_args, **_kwargs):
        return subprocess.CompletedProcess([], returncode=128, stdout="fatal: kein Stand", stderr="")

    monkeypatch.setattr(common.subprocess, "run", run)
    assert common.stand_in_git(_ECHTE_DATEI) == ""


def test_stand_in_git_ist_leer_wenn_git_fehlt(monkeypatch):
    def run(*_args, **_kwargs):
        raise OSError("git nicht gefunden")

    monkeypatch.setattr(common.subprocess, "run", run)
    assert common.stand_in_git(_ECHTE_DATEI) == ""


def test_repo_relativ_kuerzt_den_absoluten_pfad_und_ist_none_ausserhalb(tmp_path):
    assert common.repo_relativ(str(anchors.REPO_ROOT / "Server" / "A.cs")) == "Server/A.cs"
    assert common.repo_relativ(str(tmp_path / "A.cs")) is None
