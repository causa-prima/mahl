"""Tests für regel-inventur.py – welche Scheibe des Regelbestands die Retro prüft, mit Rohdaten.

Die Inventur prüft reihum den ganzen Bestand auf Kosten und Nutzen (Kaizen-Skill, Schritt
„Regelbestand aufräumen"). Das Werkzeug liefert nur Rohdaten: welche Scheibe fällig ist, wie oft
jede Datei geladen wurde, Zeichen und Bezüge je Abschnitt. Die Log-Records stehen in der Form des
Bestands; der Session-Start-Block ist ein echter Record (tests/fixtures/regelquellen_sessionstart.jsonl).
"""
import json
import os
import subprocess
from importlib import import_module
from pathlib import Path

import pytest

from tests.conftest import cli_aufruf, git_repo

ri = import_module("prozesscode.regel-inventur")

REPO = "/home/u/repos/mahl/"
SESSIONSTART = Path(__file__).parent / "fixtures" / "regelquellen_sessionstart.jsonl"
NAMEN = list(ri.SCHEIBEN)


# --- Bestand und Scheiben -----------------------------------------------------------------------

def test_jede_datei_des_echten_bestands_liegt_in_genau_einer_scheibe():
    # Given – der echte Bestand; eine neue Datei ohne Scheibe macht diesen Test rot
    dateien = ri.repo_kontext.dateien(ri.repo_kontext.repo_root())
    # When
    zuordnung = ri.zuordnung(dateien)
    # Then
    assert sorted(d for liste in zuordnung.values() for d in liste) == sorted(ri.bestand(dateien))


def test_bestand_sind_regeltexte_nicht_archive_referenz_oder_code():
    dateien = [".claude/skills/kaizen/SKILL.md", ".claude/skills/kaizen/references/rubrik.md",
               ".claude/agents/gegenleser.md", "docs/kaizen/archive/session_1_to_2.md",
               "docs/reference/glossary.md", "prozesscode/doc.py", "AGENTS.md",
               "docs/kaizen/lessons_learned.md", "docs/process/nfr.md"]
    assert ri.bestand(dateien) == [".claude/skills/kaizen/SKILL.md", ".claude/skills/kaizen/references/rubrik.md",
                                   ".claude/agents/gegenleser.md", "AGENTS.md", "docs/process/nfr.md"]


def test_dateien_ohne_scheibe_scheitern_laut_mit_ausweg():
    with pytest.raises(ri.Unvollstaendig) as fehler:
        ri.zuordnung(["docs/process/neu.md", "docs/process/auch-neu.md"])
    assert str(fehler.value) == ri.OHNE_SCHEIBE.format(dateien="docs/process/neu.md, docs/process/auch-neu.md")


def test_dateien_in_zwei_scheiben_scheitern_laut(monkeypatch):
    monkeypatch.setattr(ri, "SCHEIBEN", {"a": ("docs/process/*",), "b": ("docs/process/n*",)})
    with pytest.raises(ri.Unvollstaendig) as fehler:
        ri.zuordnung(["docs/process/nfr.md", "docs/process/neu.md"])
    assert str(fehler.value) == ri.MEHRFACH.format(dateien="docs/process/nfr.md (a, b), docs/process/neu.md (a, b)")


# --- Welche Scheibe fällig ist ------------------------------------------------------------------

@pytest.mark.parametrize("nachrichten, faellig, zuletzt", [
    (["Session 1: x"], NAMEN[0], None),
    ([f"Retro S1: x\n\nRegel-Inventur: {NAMEN[0]} (Modell m)", "Session 2: y"], NAMEN[1], NAMEN[0]),
    ([f"Retro S1: x\n\nRegel-Inventur: {NAMEN[0]}", f"Retro S2: x\n\nRegel-Inventur: {NAMEN[1]}"],
     NAMEN[2], NAMEN[1]),
    ([f"Retro S9: x\n\nRegel-Inventur: {NAMEN[-1]} (Modell m)"], NAMEN[0], NAMEN[-1]),
    # Auch als Betreff gefunden – `--format=%b` läse nur den Rumpf
    ([f"Regel-Inventur: {NAMEN[0]}"], NAMEN[1], NAMEN[0]),
])
def test_faellig_ist_die_scheibe_nach_der_zuletzt_geprueften(tmp_path, nachrichten, faellig, zuletzt):
    git_repo(tmp_path, nachrichten)
    assert ri.faellige_scheibe(tmp_path) == (faellig, zuletzt)


def test_unbekannte_scheibe_in_der_commit_nachricht_scheitert_laut(tmp_path):
    git_repo(tmp_path, ["Retro S1: x\n\nRegel-Inventur: umbenannt"])
    with pytest.raises(ri.Unvollstaendig) as fehler:
        ri.faellige_scheibe(tmp_path)
    assert str(fehler.value) == ri.UNBEKANNTE_SCHEIBE.format(name="umbenannt", namen=", ".join(NAMEN))


# --- Was als geladen zählt ----------------------------------------------------------------------

def _log(pfad: Path, *records) -> Path:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    return pfad


def _read(tid: str, datei: str, text: str) -> list[dict]:
    return [{"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": tid, "name": "Read", "input": {"file_path": REPO + datei}}]}},
            {"type": "user", "uuid": f"u-{tid}", "message": {"content": [
                {"type": "tool_result", "tool_use_id": tid, "content": text}]}}]


def _skill(name: str) -> dict:
    return {"type": "user", "isMeta": True, "uuid": f"s-{name}", "message": {"content": [
        {"type": "text", "text": f"Base directory for this skill: {REPO}.claude/skills/{name}\n\n# Skill"}]}}


def _bash(tid: str, text: str) -> list[dict]:
    return [{"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": tid, "name": "Bash", "input": {"command": "grep -n x"}}]}},
            {"type": "user", "uuid": f"u-{tid}", "message": {"content": [
                {"type": "tool_result", "tool_use_id": tid, "content": text}]}}]


ANKER_DATEI = {"KPI-doku-referenzen": "docs/kaizen/principles.md", "KPR-drain": "docs/kaizen/process.md"}


def test_geladen_ueber_read_skill_und_anker_nicht_ueber_grep_treffer(tmp_path):
    # Given – Read einer ankerlosen Datei, Skill-Aufruf, Session-Start (echt) mit Prinzipien-Anker,
    # dazu ein grep-Treffer auf einen Anker, der den Abschnitt nicht mitbringt
    log = _log(tmp_path / "s.jsonl", json.loads(SESSIONSTART.read_text(encoding="utf-8")),
               *_read("t1", ".claude/agents/backend-layer-implementer.md", "# ohne Anker"),
               _skill("closing-session"),
               *_bash("t2", 'docs/kaizen/process.md:9:<a id="KPR-drain"></a>'))
    # When / Then
    assert ri.geladene_dateien(log, ANKER_DATEI) == {
        "docs/kaizen/principles.md", ".claude/agents/backend-layer-implementer.md",
        ".claude/skills/closing-session/SKILL.md"}


def test_auch_vor_dem_compact_geladenes_zaehlt(tmp_path):
    log = _log(tmp_path / "s.jsonl", *_bash("t1", '<a id="KPR-drain"></a>\n## Drain'),
               {"type": "system", "subtype": "compact_boundary", "compactMetadata": {}})
    assert ri.geladene_dateien(log, ANKER_DATEI) == {"docs/kaizen/process.md"}


def test_eigener_text_mit_skill_kopf_laedt_keinen_skill(tmp_path):
    log = _log(tmp_path / "s.jsonl", {"type": "assistant", "message": {"content": [
        {"type": "text", "text": f"Base directory for this skill: {REPO}.claude/skills/kaizen"}]}})
    assert ri.geladene_dateien(log, ANKER_DATEI) == set()


def test_inhaltsblock_als_reiner_text_bricht_nichts_ab(tmp_path):
    # Auch im selben Inhalt: Der Block danach wird noch gelesen
    lesen = _read("t1", "docs/process/nfr.md", "x")
    lesen[0]["message"]["content"].insert(0, "nur Text")
    log = _log(tmp_path / "s.jsonl", {"type": "user", "message": {"content": ["nur Text"]}}, *lesen)
    assert ri.geladene_dateien(log, ANKER_DATEI) == {"docs/process/nfr.md"}


def test_read_ohne_pfad_zaehlt_keine_datei(tmp_path):
    lesen = _read("t1", "docs/process/nfr.md", "x")
    del lesen[0]["message"]["content"][0]["input"]["file_path"]
    assert ri.geladene_dateien(_log(tmp_path / "s.jsonl", *lesen), ANKER_DATEI) == set()


def test_subagent_laedt_seine_agentendefinition(tmp_path):
    log = _log(tmp_path / "s" / "subagents" / "agent-a1.jsonl",
               {"type": "user", "isSidechain": True, "message": {"content": "Auftrag"}})
    (log.parent / "agent-a1.meta.json").write_text(json.dumps({"agentType": "gegenleser"}), encoding="utf-8")
    assert ri.geladene_dateien(log, ANKER_DATEI) == {".claude/agents/gegenleser.md"}


def test_subagent_ohne_agententyp_laedt_keine_definition(tmp_path):
    log = _log(tmp_path / "s" / "subagents" / "agent-a1.jsonl",
               {"type": "user", "isSidechain": True, "message": {"content": "Auftrag"}})
    (log.parent / "agent-a1.meta.json").write_text(json.dumps({}), encoding="utf-8")
    assert ri.geladene_dateien(log, ANKER_DATEI) == set()


def test_log_im_alten_format_ohne_rendered_ist_kein_beleg(tmp_path):
    log = _log(tmp_path / "s.jsonl", {"type": "attachment", "attachment": {"type": "hook"}})
    assert ri.geladene_dateien(log, ANKER_DATEI) is None


ALTES_FORMAT = {"type": "attachment", "attachment": {"type": "hook"}}


def test_ladung_zaehlt_je_log_einmal_ueber_die_juengsten_sessions(tmp_path):
    # Given – fünf Sessions, nach Alter umgekehrt alphabetisch benannt; die älteste fällt aus dem
    # Fenster von vier. Zwei Hauptlogs im alten Format zählen nicht, ihre Subagenten schon.
    nfr = _read("t1", "docs/process/nfr.md", "x")
    logs = [_log(tmp_path / "z_alt.jsonl", *nfr),
            _log(tmp_path / "y_ohne.jsonl", ALTES_FORMAT),
            _log(tmp_path / "x_ok.jsonl", *nfr),
            _log(tmp_path / "w_ohne.jsonl", ALTES_FORMAT),
            _log(tmp_path / "a_neu.jsonl", *nfr, *_read("t2", "docs/process/nfr.md", "x"),
                 *_bash("t3", '<a id="KPR-drain"></a>'))]
    _log(tmp_path / "w_ohne" / "subagents" / "agent-a1.jsonl", *nfr)
    _log(tmp_path / "a_neu" / "subagents" / "agent-a2.jsonl", *nfr)
    for nr, pfad in enumerate(logs):
        os.utime(pfad, (1000 + nr, 1000 + nr))
    # When
    ladung = ri.ladung(tmp_path, 4, ANKER_DATEI)
    # Then
    assert ladung == ri.Ladung(haupt={"docs/process/nfr.md": 2, "docs/kaizen/process.md": 1},
                               sub={"docs/process/nfr.md": 2}, n_haupt=2, n_sub=2, ausgelassen=2)


# --- Bezüge je Abschnitt ------------------------------------------------------------------------

LL_TEXT = """## Session 160 – 2026-12-03

- **LL-S160-1 – Erster Fall**
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPR-drain (geprüft: Log)

- **LL-S160-2 – Zweiter Fall**
  Ursache: NICHT IM KONTEXT – KPR-drain-alt
"""
CM_TEXT = """### CM-S100-1 – Maßnahme
**Status:** AKTIV | gegen KPR-drain
"""


def test_bezuege_zaehlen_eintraege_die_den_anker_nennen_nicht_nur_seinen_anfang():
    # Given – die Inhaltstabelle der eigenen Datei verweist auch auf den Abschnitt; sie zählt nicht
    bezuege = ri.Bezuege([LL_TEXT], CM_TEXT, {"docs/a.md": "[Drain](process.md#KPR-drain)\n" * 2,
                                              "docs/process.md": "[Drain](#KPR-drain)\n"})
    assert bezuege.je_anker("KPR-drain", "docs/process.md") == (["LL-S160-1"], 1, 2)
    assert bezuege.je_anker("KPR-drain-alt", "docs/process.md") == (["LL-S160-2"], 0, 0)


@pytest.mark.parametrize("ll, cm_text", [([""], CM_TEXT), ([LL_TEXT], "")])
def test_bezuege_ohne_jeden_eintrag_scheitern_laut(ll, cm_text):
    # Ein geändertes Format ergäbe sonst still überall 0 – das Signal, das zum Streichen verführt
    with pytest.raises(ri.Unvollstaendig) as fehler:
        ri.Bezuege(ll, cm_text, {})
    assert str(fehler.value) == ri.KEINE_EINTRAEGE


def test_bezuege_finden_eintraege_im_echten_bestand():
    root = ri.repo_kontext.repo_root()
    _anker_datei, bezuege = ri._kontext(root)
    assert bezuege.je_anker("KPI-kommunikation", "docs/kaizen/principles.md")[0]


# --- Änderungsgeschichte je Abschnitt (Modell aus Co-Authored-By) -------------------------------

SONNET = "Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>"
OPUS = "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
REGEL_V1 = '# Regeln\n\n<a id="RGL-a"></a>\n## A\n\nZeile eins\nZeile zwei\n\n## B\n\nanderes\n'


def _commit(repo: Path, text: str, nachricht: str, datum: str) -> str:
    (repo / "regel.md").write_text(text, encoding="utf-8")
    zeit = {**os.environ, "GIT_AUTHOR_DATE": f"{datum}T12:00:00", "GIT_COMMITTER_DATE": f"{datum}T12:00:00"}
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", nachricht], cwd=repo, check=True, env=zeit)
    return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=repo, check=True,
                          capture_output=True, text=True).stdout.strip()


@pytest.fixture
def regelrepo(tmp_path):
    """Fünf Commits: Abschnitt A unter Sonnet angelegt, ohne Trailer und unter Opus geändert;
    der letzte Commit ohne Trailer ändert nur Abschnitt B."""
    repo = git_repo(tmp_path, [])
    v2 = REGEL_V1.replace("Zeile eins", "Zeile 1")
    v3 = v2.replace("Zeile 1\nZeile zwei", "Zeile 1b\nZeile 2")
    v4 = v3.replace("Zeile 2\n", "Zeile 2\nZeile drei\n")
    commits = [_commit(repo, REGEL_V1, f"S3: a\n\nSession-Ende: 3\n\n{SONNET}", "2026-04-10"),
               _commit(repo, v2, "S4: ohne Trailer", "2026-05-01"),
               _commit(repo, v3, f"S6: b\n\n{OPUS}", "2026-06-01"),
               _commit(repo, v4, f"S7: c\n\nSession-Ende: 7\n\n{OPUS}", "2026-06-02"),
               _commit(repo, v4.replace("anderes", "anders"), "S8: nur B", "2026-07-01")]
    return repo, commits


def test_historie_nennt_je_commit_des_abschnitts_modell_und_zeilen(regelrepo):
    repo, (c1, c2, c3, c4, _c5) = regelrepo
    # Der letzte Commit berührt nur Abschnitt B – er fehlt in der Geschichte von A
    assert ri.historie(repo, "regel.md") == {"RGL-a": [
        ri.Aenderung(c4, "2026-06-02", "Opus 5.5", 1, 0),
        ri.Aenderung(c3, "2026-06-01", "Opus 5.5", 2, 2),
        ri.Aenderung(c2, "2026-05-01", ri.OHNE_TRAILER, 1, 1),
        ri.Aenderung(c1, "2026-04-10", "Sonnet 4.6", 6, 0)]}


def test_historie_rechnet_mit_den_zeilen_aus_head_nicht_aus_dem_arbeitsbaum(regelrepo):
    # Given – uncommittete Zeilen vor dem Abschnitt und ein neuer, uncommitteter Abschnitt
    repo, _commits = regelrepo
    vorher = ri.historie(repo, "regel.md")
    text = (repo / "regel.md").read_text(encoding="utf-8")
    (repo / "regel.md").write_text("neu\nneu\n" + text + '\n<a id="RGL-neu"></a>\n## Neu\n', encoding="utf-8")
    # Then – A unverändert, der neue Abschnitt hat keine Geschichte; eine neue Datei auch nicht
    assert list(vorher) == ["RGL-a"]
    assert ri.historie(repo, "regel.md") == vorher
    (repo / "fremd.md").write_text('<a id="RGL-f"></a>\n## F\n', encoding="utf-8")
    assert ri.historie(repo, "fremd.md") == {}


def test_heutiges_modell_seit_dem_ersten_commit_mit_ihm_samt_session(regelrepo):
    # Session: die nächste Session-Ende-Marke ab diesem Commit (S7), nicht die ältere (S3)
    repo, (_c1, _c2, c3, _c4, _c5) = regelrepo
    assert ri.modell_seit(repo) == ri.Modellstand("Opus 5.5", c3, "2026-06-01", "S7")


def test_ohne_jeden_trailer_ist_das_heutige_modell_unbekannt(tmp_path):
    assert ri.modell_seit(git_repo(tmp_path, ["Session 1: x"])) is None


@pytest.mark.parametrize("trailer, modelle", [
    ("Claude Opus 5.5 <noreply@anthropic.com>", "Opus 5.5"),
    ("Claude Opus 5.5 <a@b>;Claude Sonnet 4.6 <a@b>", "Opus 5.5+Sonnet 4.6"),
    ("Claude Opus 5.5 <a@b>;Claude Opus 5.5 <a@b>", "Opus 5.5"),
    ("Jane Doe <j@x>", "Jane Doe"),
    ("", ri.OHNE_TRAILER),
])
def test_modelle_aus_dem_trailer(trailer, modelle):
    assert ri._modelle(trailer) == modelle


# --- Aufruf über die Kommandozeile --------------------------------------------------------------

@pytest.fixture
def projekt(tmp_path, monkeypatch):
    repo, logs = tmp_path / "repo", tmp_path / "logs"
    # AGENTS.md verweist auf sich selbst – das zählt nicht als Verweis; tdd-process.md lädt niemand
    dateien = {"AGENTS.md": '<a id="FXT-ablage"></a>\n## Ablage\n\nText [s](#FXT-ablage)\n',
               "docs/process/nfr.md": "# NFR\n\nohne Anker\n",
               "docs/process/tdd-process.md": "# TDD\n",
               "docs/kaizen/lessons_learned.md": LL_TEXT.replace("KPR-drain", "FXT-ablage"),
               "docs/kaizen/archive/session_150_to_155.md": LL_TEXT.replace("S160", "S150").replace(
                   "KPR-drain", "FXT-ablage"),
               "docs/kaizen/countermeasures.md": CM_TEXT.replace("KPR-drain", "FXT-ablage")}
    for rel, text in dateien.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    git_repo(repo, ["Session 1: x"])
    # Zwei Sessions: eine im alten Format, eine mit Subagent
    os.utime(_log(logs / "s0.jsonl", ALTES_FORMAT), (1000, 1000))
    _log(logs / "s1.jsonl", *_read("t1", "docs/process/nfr.md", "x"), *_bash("t2", '<a id="FXT-ablage"></a>'))
    _log(logs / "s1" / "subagents" / "agent-a1.jsonl", *_read("t1", "docs/process/nfr.md", "x"))
    monkeypatch.setattr(ri.repo_kontext, "repo_root", lambda: repo)
    monkeypatch.setattr(ri._session_logs, "project_log_dir", lambda: logs)
    return repo


def _inventur_commit(repo: Path, scheibe: str) -> None:
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", f"Retro S2: x\n\nRegel-Inventur: {scheibe} (Modell m)"],
                   cwd=repo, check=True)


@pytest.mark.aufrufpfad("regel-inventur")
def test_cli_nennt_die_faellige_scheibe_mit_rohdaten(projekt, monkeypatch, capsys):
    # Given – AGENTS.md gehört zur ersten Scheibe
    assert cli_aufruf(monkeypatch, ri) == 0
    ausgabe = capsys.readouterr().out.splitlines()
    assert ausgabe[:2] == [ri.KOPF.format(name=NAMEN[0], nr=1, gesamt=len(NAMEN), zuletzt="–"),
                           ri.LADUNG.format(n=ri.SESSIONS_VORGABE, ausgelassen=ri.AUSGELASSEN.format(n=1))]
    assert ausgabe[2] == ri.MODELL_UNBEKANNT
    assert ri.DATEI.format(pfad="AGENTS.md", zeichen=57, haupt="1/1", sub="0/1") in ausgabe
    # Je ein LL aus Datei und Archiv; der zweite LL je Datei nennt nur FXT-ablage-alt
    abschnitt = ausgabe.index(ri.ABSCHNITT.format(anker="FXT-ablage", zeichen=57, cm=1, verweise=0,
                                                  ll="LL-S150-1, LL-S160-1"))
    # Darunter die Geschichte: ein Commit ohne Trailer, der den Abschnitt anlegt
    commit, datum = _git(projekt, "log", "-1", "--format=%h %ad", "--date=short").split()
    assert ausgabe[abschnitt + 1] == ri.AENDERUNG.format(commit=commit, datum=datum, modelle=ri.OHNE_TRAILER,
                                                         plus=4, minus=0) + ri.EINSTIEG


def test_cli_mit_modell_im_jungsten_commit_und_mehrzeiliger_geschichte(projekt, monkeypatch, capsys):
    # Given – der jüngste Commit trägt einen Trailer, aber noch keine Session-Ende-Marke
    alt = _git(projekt, "log", "-1", "--format=%h %ad", "--date=short").split()
    text = (projekt / "AGENTS.md").read_text(encoding="utf-8")
    (projekt / "AGENTS.md").write_text(text.replace("Text", "Neuer Text"), encoding="utf-8")
    _git(projekt, "commit", "-q", "-am", f"S2: x\n\n{OPUS}")
    neu = _git(projekt, "log", "-1", "--format=%h %ad", "--date=short").split()
    assert cli_aufruf(monkeypatch, ri) == 0
    ausgabe = capsys.readouterr().out.splitlines()
    # Then – Kopf mit Modell, Session offen; die Geschichte jüngster zuerst, Einstieg nur am ältesten
    assert ausgabe[2] == ri.MODELL.format(modell="Opus 5.5", commit=neu[0], datum=neu[1], session="–")
    abschnitt = next(i for i, z in enumerate(ausgabe) if z.startswith("  FXT-ablage "))
    assert ausgabe[abschnitt + 1:abschnitt + 3] == [
        ri.AENDERUNG.format(commit=neu[0], datum=neu[1], modelle="Opus 5.5", plus=1, minus=1),
        ri.AENDERUNG.format(commit=alt[0], datum=alt[1], modelle=ri.OHNE_TRAILER, plus=4, minus=0)
        + ri.EINSTIEG]


def test_cli_abschnitt_ohne_commit_hat_keine_geschichte(projekt, monkeypatch, capsys):
    with (projekt / "AGENTS.md").open("a", encoding="utf-8") as datei:
        datei.write('\n<a id="FXT-neu"></a>\n## Neu\n')
    assert cli_aufruf(monkeypatch, ri) == 0
    ausgabe = capsys.readouterr().out.splitlines()
    abschnitt = ausgabe.index(ri.ABSCHNITT.format(anker="FXT-neu", zeichen=28, cm=0, verweise=0, ll="–"))
    assert ausgabe[abschnitt + 1] == ri.NICHT_COMMITTET


def _git(repo: Path, *argumente: str) -> str:
    return subprocess.run(["git", *argumente], cwd=repo, check=True, capture_output=True, text=True).stdout


def test_cli_ohne_ausgelassene_logs_und_mit_kleinstem_fenster(projekt, monkeypatch, capsys):
    assert cli_aufruf(monkeypatch, ri, "--sessions", "1") == 0
    assert capsys.readouterr().out.splitlines()[1] == ri.LADUNG.format(n=1, ausgelassen="")


def test_cli_bestimmte_scheibe(projekt, monkeypatch, capsys):
    scheibe = next(n for n, d in ri.zuordnung(["docs/process/nfr.md"]).items() if d)
    assert cli_aufruf(monkeypatch, ri, "--scheibe", scheibe) == 0
    ausgabe = capsys.readouterr().out.splitlines()
    assert ri.DATEI.format(pfad="docs/process/nfr.md", zeichen=18, haupt="1/1", sub="1/1") in ausgabe
    assert ri.DATEI.format(pfad="docs/process/tdd-process.md", zeichen=6, haupt="0/1", sub="0/1") in ausgabe


def test_cli_nach_einer_inventur_ist_die_naechste_scheibe_faellig(projekt, monkeypatch, capsys):
    _inventur_commit(projekt, NAMEN[0])
    assert cli_aufruf(monkeypatch, ri) == 0
    assert capsys.readouterr().out.splitlines()[0] == ri.KOPF.format(
        name=NAMEN[1], nr=2, gesamt=len(NAMEN), zuletzt=NAMEN[0])
    assert cli_aufruf(monkeypatch, ri, "--uebersicht") == 0
    assert capsys.readouterr().out.splitlines()[:3] == [
        ri.UEBERSICHT.format(name=NAMEN[0], dateien=1, zeichen=57, marke=ri.ZULETZT),
        ri.UEBERSICHT.format(name=NAMEN[1], dateien=0, zeichen=0, marke=ri.FAELLIG),
        ri.UEBERSICHT.format(name=NAMEN[2], dateien=0, zeichen=0, marke="")]


def test_hilfe_nennt_die_grenzen_des_werkzeugs(monkeypatch, capsys):
    assert cli_aufruf(monkeypatch, ri, "--help") == 0
    hilfe = capsys.readouterr().out
    assert hilfe.startswith("usage:") and ri.__doc__.splitlines()[0] in hilfe and "Grenzen (bewusst):" in hilfe
    # Erste Zeile oben, der Rest des Docstrings nach den Optionen; jede Option mit ihrem Text
    optionen = hilfe.index("options:")
    assert hilfe.index(ri.__doc__.splitlines()[0]) < optionen < hilfe.index("Grenzen (bewusst):")
    flach = " ".join(hilfe.split())
    for text in (ri.HILFE_SCHEIBE, ri.HILFE_SESSIONS, ri.HILFE_UEBERSICHT):
        assert text in flach


@pytest.mark.parametrize("argumente, meldung", [
    (["--scheibe", "gibtsnicht"], "gibtsnicht"),
    (["--sessions", "0"], ri.NICHT_POSITIV.format(wert="0")),
    (["--sessions", "x"], "--sessions"),
])
def test_cli_scheitert_laut_bei_unbedachter_eingabe(projekt, monkeypatch, capsys, argumente, meldung):
    assert cli_aufruf(monkeypatch, ri, *argumente) == 2
    assert meldung in capsys.readouterr().err


def test_cli_scheitert_laut_bei_datei_ohne_scheibe(projekt, monkeypatch, capsys):
    (projekt / "docs/process/neu.md").write_text("# neu\n", encoding="utf-8")
    assert cli_aufruf(monkeypatch, ri) == 2
    assert capsys.readouterr().err.strip() == ri.OHNE_SCHEIBE.format(dateien="docs/process/neu.md")
