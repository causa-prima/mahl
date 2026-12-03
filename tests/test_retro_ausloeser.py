"""Tests für retro_ausloeser.py – Retro nach 15 Defekten, frühestens nach 5 Sessions; spätestens nach 15.

Regel und Begründung: docs/kaizen/process.md#KPR-retro-trigger. Die Fixtures haben die Form des
Bestands: Datei-Header mit Beispielzeilen, Einträge im alten und im neuen Format, eine
Überschrift ohne Eintrag; im Archiv liegen neben den Perioden auch andere Dateien.
"""
from importlib import import_module
from pathlib import Path

import pytest

from conftest import cli_aufruf
from prozesscode._util import REPO_ROOT

ra = import_module("prozesscode.retro_ausloeser")

KOPF = """# Lessons Learned

<!--
Eintrag-Format:
  ## Session NNN – YYYY-MM-DD

  - **LL-S<NNN>-<n> – Kurztitel**
    Quelle: User | Subagent | Orchestrator
- **[MITTEL] [AGENT] [Doku] LL-S001-1 – Beispiel im Kopf zählt nicht**
-->

---
"""

ALT = "- **[MITTEL] [AGENT] [Doku] LL-S156-{n} – alter Eintrag**\n  Quelle: Orchestrator\n\n"
NEU = "- **LL-S158-{n} – neuer Eintrag**\n  Quelle: Orchestrator\n\n"


def ll_text(alt: int, neu: int) -> str:
    return (KOPF + "\n## Session 156 – 2026-11-28\n\n"
            + "".join(ALT.format(n=i + 1) for i in range(alt))
            + "## Session 157 – 2026-11-30\n\nKeine Defekte.\n\n"
            + "## Session 158 – 2026-12-01\n\n"
            + "".join(NEU.format(n=i + 1) for i in range(neu)))


@pytest.fixture
def archiv(tmp_path):
    ordner = tmp_path / "archive"
    ordner.mkdir()
    for name in ("session_127_to_132.md", "session_149_to_155.md", "session_133_to_139.md",
                 "einstufung_s133_bis_s155.md", "observations_archive.md"):
        (ordner / name).write_text("x\n", encoding="utf-8")
    return ordner


# --- Defekte --------------------------------------------------------------------------------

def test_jeder_ll_eintrag_zaehlt_gleich_welches_format_die_kopfbeispiele_nicht():
    assert ra.defekte(ll_text(alt=4, neu=2)) == 6


def test_eine_ueberschrift_ohne_eintrag_ist_kein_defekt():
    assert ra.defekte(ll_text(alt=0, neu=0)) == 0


# --- Grenze der letzten Retro -----------------------------------------------------------------

def test_letzte_retro_ist_das_groesste_periodenende_im_archiv(archiv):
    # Given – die Perioden stehen nicht in Nummernfolge, andere Dateien liegen daneben
    # When / Then
    assert ra.letzte_retro(archiv) == 155


def test_ohne_archivierte_periode_zaehlen_alle_sessions(tmp_path):
    leer = tmp_path / "archive"
    leer.mkdir()
    assert ra.sessions_seit([1, 2, 3], ra.letzte_retro(leer)) == 3


def test_sessions_zaehlen_nur_nach_der_letzten_retro():
    assert ra.sessions_seit([150, 155, 156, 157], 155) == 2


# --- Verdikt --------------------------------------------------------------------------------

@pytest.mark.parametrize("defekte, sessions, status", [
    (14, 14, "OK"),
    (15, 5, "RETRO FÄLLIG"),
    (0, 15, "RETRO FÄLLIG"),
])
def test_faellig_ab_der_schwelle_in_einer_der_beiden_zaehlungen(defekte, sessions, status):
    assert ra.befund(defekte, sessions) == (
        f"Retro-Auslöser: {defekte}/15 Defekte, {sessions}/15 Sessions  [{status}]")


@pytest.mark.parametrize("sessions", [0, 4])
def test_genug_defekte_vor_der_mindestzahl_an_sessions_wartet_die_retro(sessions):
    # Given – die Defekt-Schwelle ist erreicht, der Mindestabstand von 5 Sessions nicht
    # When / Then – nicht fällig, und der Befund sagt, worauf er wartet
    assert ra.befund(24, sessions) == (
        f"Retro-Auslöser: 24/15 Defekte, {sessions}/15 Sessions"
        "  [WARTET: frühestens nach 5 Sessions]")


def test_ohne_lesbare_git_historie_sagt_der_befund_es_und_urteilt_nach_den_defekten():
    assert ra.befund(15, None) == (
        "Retro-Auslöser: 15/15 Defekte, Sessions unbekannt (git-Historie nicht lesbar)"
        "  [RETRO FÄLLIG]")
    assert ra.befund(3, None).endswith("[OK]")


# --- Aufrufpfad -----------------------------------------------------------------------------

@pytest.mark.aufrufpfad("retro_ausloeser")
def test_aufruf_zaehlt_datei_archiv_und_git_historie(tmp_path, archiv, monkeypatch, capsys):
    # Given – 4 Einträge, abgeschlossen sind 155 (vor der Grenze), 156 und 157
    datei = tmp_path / "lessons_learned.md"
    datei.write_text(ll_text(alt=3, neu=1), encoding="utf-8")
    gelesen = []
    monkeypatch.setattr(ra, "abgeschlossene_sessions",
                        lambda root: gelesen.append(root) or [154, 155, 156, 157])
    # When
    code = cli_aufruf(monkeypatch, ra, "--file", str(datei), "--archive", str(archiv))
    # Then – ein Report meldet seinen Befund im Text, nicht über den Exit-Code
    assert code == 0
    assert capsys.readouterr().out == "Retro-Auslöser: 4/15 Defekte, 2/15 Sessions  [OK]\n"
    assert gelesen == [Path(REPO_ROOT)]


def test_ohne_argumente_gelten_die_pfade_des_repos(tmp_path, archiv, monkeypatch, capsys):
    """So ruft die Session-Agenda das Script auf."""
    # Given
    datei = tmp_path / "lessons_learned.md"
    datei.write_text(ll_text(alt=0, neu=2), encoding="utf-8")
    monkeypatch.setattr(ra, "DEFAULT_FILE", datei)
    monkeypatch.setattr(ra, "DEFAULT_ARCHIVE", archiv)
    monkeypatch.setattr(ra, "abgeschlossene_sessions", lambda root: [155, 156])
    # When
    cli_aufruf(monkeypatch, ra)
    # Then
    assert capsys.readouterr().out == "Retro-Auslöser: 2/15 Defekte, 1/15 Sessions  [OK]\n"


def test_leere_git_historie_wird_als_unbekannt_gemeldet(tmp_path, archiv, monkeypatch, capsys):
    datei = tmp_path / "lessons_learned.md"
    datei.write_text(ll_text(alt=1, neu=0), encoding="utf-8")
    monkeypatch.setattr(ra, "abgeschlossene_sessions", lambda root: [])
    cli_aufruf(monkeypatch, ra, "--file", str(datei), "--archive", str(archiv))
    assert "Sessions unbekannt" in capsys.readouterr().out


def test_fehlende_datei_ist_ein_fehler_und_nennt_den_pfad(tmp_path, archiv, monkeypatch, capsys):
    fehlt = tmp_path / "fehlt.md"
    code = cli_aufruf(monkeypatch, ra, "--file", str(fehlt), "--archive", str(archiv))
    assert code != 0
    assert str(fehlt) in capsys.readouterr().err
