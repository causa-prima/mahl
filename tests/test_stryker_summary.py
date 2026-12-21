"""Tests für prozesscode/stryker-summary.py – Standard-Mutation-Score + Gate.

Der Score muss dem mutation-testing-elements-Standard entsprechen (wie im HTML-Report):
  detected   = Killed + Timeout
  undetected = Survived + NoCoverage
  score      = detected / (detected + undetected)
Ignored / CompileError / RuntimeError zählen nicht in den Nenner.
"""
import json
import os
from importlib import import_module
from pathlib import Path

import pytest


def _load():
    return import_module("prozesscode.stryker-summary")


ss = _load()


def _files(*statuses):
    return {"Foo.tsx": {"mutants": [{"status": s, "id": str(i)} for i, s in enumerate(statuses)]}}


def test_all_killed_is_100_and_passes():
    m = ss.compute_metrics(_files("Killed", "Killed"))
    assert m["score"] == 100.0
    assert m["undetected"] == 0


def test_nocoverage_lowers_score_below_100():
    # NoCoverage muss in den Nenner: 1 Killed + 1 NoCoverage = 50 %, nicht 100 %.
    m = ss.compute_metrics(_files("Killed", "NoCoverage"))
    assert m["score"] == 50.0
    assert m["undetected"] == 1


def test_survived_lowers_score():
    m = ss.compute_metrics(_files("Killed", "Survived"))
    assert m["score"] == 50.0
    assert m["undetected"] == 1


def test_timeout_counts_as_detected():
    # Timeout = detected (Standard): 1 Killed + 1 Timeout = 100 %.
    m = ss.compute_metrics(_files("Killed", "Timeout"))
    assert m["score"] == 100.0
    assert m["undetected"] == 0


def test_ignored_excluded_from_denominator():
    # Suppressed (Ignored) Mutanten zählen nicht: 1 Killed + 1 Ignored = 100 %.
    m = ss.compute_metrics(_files("Killed", "Ignored"))
    assert m["score"] == 100.0
    assert m["total_valid"] == 1


def test_gate_passes_only_when_no_undetected():
    assert ss.gate_code(ss.compute_metrics(_files("Killed", "Killed"))) == 0
    assert ss.gate_code(ss.compute_metrics(_files("Killed", "Survived"))) == 1
    assert ss.gate_code(ss.compute_metrics(_files("Killed", "NoCoverage"))) == 1


# --- find_latest_report: welcher Report ausgewertet wird ------------------------------------
# `dotnet-stryker` übergibt keinen Pfad, jeder Backend-Lauf geht also hier durch. Die Ordner
# tragen den Zeitstempel des Laufs in der echten Form (StrykerOutput/Backend/2026-11-28.15-15-31).

_JETZT = 1_800_000_000.0  # feste Uhr: die Altersgrenze wird auf die Sekunde geprüft


@pytest.fixture
def uhr(monkeypatch):
    monkeypatch.setattr(ss.time, "time", lambda: _JETZT)


def _report(wurzel: Path, lauf: str, alter_s: float = 0) -> Path:
    report = wurzel / lauf / "reports" / "mutation-report.json"
    report.parent.mkdir(parents=True)
    report.write_text("{}", encoding="utf-8")
    os.utime(report, (_JETZT - alter_s, _JETZT - alter_s))
    return report


def test_ohne_pfad_liest_die_auswertung_dort_wo_dotnet_stryker_ablegt(tmp_path, monkeypatch, uhr):
    """`dotnet-stryker` ruft die Auswertung ohne Pfad auf – der Default muss sein Ablageort sein.
    Das Repo wird nachgebaut: Die Funktion leitet die Wurzel aus `__file__` ab."""
    ds = import_module("prozesscode.dotnet-stryker")
    ablage = tmp_path / ds._BACKEND_OUT.relative_to(ds._REPO_ROOT)
    report = _report(ablage, "2026-11-28.15-15-31")
    monkeypatch.setattr(ss, "__file__", str(tmp_path / "prozesscode" / "stryker-summary.py"))
    assert ss.find_latest_report() == report


def test_der_juengste_lauf_gewinnt_nach_ordnername_nicht_nach_aenderungszeit(tmp_path, uhr):
    juengster = _report(tmp_path, "2026-11-28.15-15-31", alter_s=60)
    _report(tmp_path, "2026-11-25.20-41-44", alter_s=0)  # zuletzt angefasst, aber älterer Lauf
    assert ss.find_latest_report(str(tmp_path)) == juengster


def test_ein_report_genau_an_der_altersgrenze_gilt_noch(tmp_path, uhr):
    report = _report(tmp_path, "2026-11-28.15-15-31", alter_s=ss.MAX_REPORT_AGE_MINUTES * 60)
    assert ss.find_latest_report(str(tmp_path)) == report


def test_eine_sekunde_ueber_der_grenze_bricht_ab_statt_einen_alten_lauf_auszuwerten(
        tmp_path, uhr, capsys):
    report = _report(tmp_path, "2026-11-28.15-15-31", alter_s=ss.MAX_REPORT_AGE_MINUTES * 60 + 1)
    with pytest.raises(SystemExit) as ende:
        ss.find_latest_report(str(tmp_path))
    assert ende.value.code == 1
    assert capsys.readouterr().err == (
        f"⚠️  Neuester Report ist 5 Minuten alt – kein aktueller Stryker-Lauf?\n"
        f"   Report: {report}\n")


def test_ein_lauf_ohne_valide_mutanten_bricht_ueber_main_mit_rot_ab(tmp_path, monkeypatch, capsys):
    """Der Abbruch über `main`, nicht nur über die Hilfsfunktionen.
    Echter Report-Auszug, alle Mutanten auf Ignored – so sieht ein Lauf mit Excluded-Pfad aus."""
    auszug = Path(__file__).parent / "fixtures" / "stryker_backend_auszug.json"
    daten = json.loads(auszug.read_text(encoding="utf-8"))
    for datei in daten["files"].values():
        for mutant in datei["mutants"]:
            mutant["status"] = "Ignored"
    report = tmp_path / "mutation-report.json"
    report.write_text(json.dumps(daten), encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["stryker-summary", str(report)])
    with pytest.raises(SystemExit) as ende:
        ss.main()
    ausgabe = capsys.readouterr()
    assert ende.value.code == 1
    assert "Score: n/a (0 valide Mutanten)" in ausgabe.out
    assert ss.NO_MUTANTS_HINT in ausgabe.err
    assert "Status-Verteilung: Ignored:" in ausgabe.err


@pytest.mark.parametrize("anlegen, meldung", [
    (False, ss.KEIN_VERZEICHNIS.format(base_dir="{basis}")),
    (True, ss.KEIN_REPORT),
])
def test_ohne_verzeichnis_oder_report_bricht_es_mit_meldung_ab(tmp_path, capsys, anlegen, meldung):
    basis = tmp_path / "Backend"
    if anlegen:
        (basis / "2026-11-28.15-15-31" / "reports").mkdir(parents=True)
    with pytest.raises(SystemExit) as ende:
        ss.find_latest_report(str(basis))
    assert ende.value.code == 1
    assert capsys.readouterr().err == meldung.format(basis=basis) + "\n"
