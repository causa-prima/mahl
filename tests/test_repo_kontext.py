"""Tests für repo_kontext – welche Session läuft gerade?

Die Nummer kommt aus der Git-Historie: Abgeschlossen ist eine Session mit ihrem
Abschluss-Commit, und der trägt den Trailer `Session-Ende: <NNN>`. Der Fall, der eine
Ableitung über die Betreffzeile bricht: Eine Session darf mehrfach committen, aber nur einer
dieser Commits beendet sie – „Betreff + 1" nennt ab dem ersten Zwischen-Commit die
FOLGE-Session, und jeder neue Tracker-Eintrag bekäme eine falsche ID.
"""
import pytest
from conftest import git_repo
from prozesscode import repo_kontext


@pytest.fixture(autouse=True)
def _warnung_zuruecksetzen():
    """Der Rückfall warnt nur einmal je Prozess – für den Test je Testfall neu."""
    repo_kontext._betreff_gewarnt = False


def _abschluss(nummer: int, titel: str = "Titel") -> str:
    return f"Session {nummer}: {titel}\n\nRumpf.\n\nSession-Ende: {nummer}\n"


# --- Regelfall: der Trailer des Abschluss-Commits -----------------------------
def test_running_session_is_the_last_closed_one_plus_one(tmp_path):
    root = git_repo(tmp_path, [_abschluss(112), _abschluss(113)])
    assert repo_kontext.current_session(root) == 114


def test_intermediate_commits_do_not_advance_the_number(tmp_path):
    """Zwischen-Commits tragen die Session-Nummer im Betreff, aber keinen Trailer –
    die Session läuft weiter (Bestandsbeleg: zwei Commits „Session 124: …")."""
    root = git_repo(tmp_path, [_abschluss(123), "Session 124: Zwischenstand\n\nRumpf.\n"])
    assert repo_kontext.current_session(root) == 124


def test_highest_trailer_wins_regardless_of_commit_order(tmp_path):
    """Ein Nachtrag (Doku-Fix, Revert) hinter dem Abschluss darf die Nummer nicht senken."""
    root = git_repo(tmp_path, [_abschluss(113), "Tippfehler\n"])
    assert repo_kontext.current_session(root) == 114


def test_trailer_must_stand_on_its_own_line(tmp_path):
    """Prosa über den Trailer ist kein Abschluss – sonst verschiebt jede Erwähnung die Nummer."""
    root = git_repo(tmp_path, [_abschluss(113), "Session 114: x\n\nsiehe Session-Ende: 114 oben\n"])
    assert repo_kontext.current_session(root) == 114


# --- Rückfall auf die Betreff-Konvention --------------------------------------
def test_falls_back_to_the_subject_line_and_warns(tmp_path, capsys):
    """Ohne jeden Trailer (Alt-Historie, oder ein Abschluss ohne closing-session) trägt
    die Betreff-Konvention – hörbar, weil sie den Zwischen-Commit-Fall nicht kennt."""
    root = git_repo(tmp_path, ["Session 124: Umbau\n", "Session 125: Umbau\n"])
    assert repo_kontext.current_session(root) == 126
    assert "WARNUNG" in capsys.readouterr().err


def test_subject_fallback_ignores_the_body(tmp_path, capsys):
    """Der Rückfall liest nur Betreffzeilen – ein zitierter Betreff im Rumpf zählt nicht."""
    root = git_repo(tmp_path, ["Session 124: Umbau\n\nWie in Session 200: dort beschrieben.\n"])
    assert repo_kontext.current_session(root) == 125
    capsys.readouterr()


def test_the_fallback_warns_once_per_process(tmp_path, capsys):
    """`session-agenda.py` fragt die Nummer mehrfach an – viermal dieselbe Zeile liest sich
    wie vier Befunde."""
    root = git_repo(tmp_path, ["Session 125: Umbau\n"])
    repo_kontext.current_session(root)
    capsys.readouterr()
    repo_kontext.current_session(root)
    assert capsys.readouterr().err == ""


def test_none_without_any_session_commit(tmp_path, capsys):
    """Kein Session-Commit -> Nummer unbestimmbar (None), kein 0-Sentinel."""
    root = git_repo(tmp_path, ["init\n"])
    assert repo_kontext.current_session(root) is None
    capsys.readouterr()


def test_none_outside_a_git_repository(tmp_path, capsys):
    """git-Aufruf schlägt fehl -> None statt Absturz."""
    assert repo_kontext.current_session(tmp_path / "kein-repo") is None
    capsys.readouterr()


# --- Dateien des Repos ---------------------------------------------------------------
# Was ein Bestandsscan liest, entscheidet git: getrackt oder ungetrackt, aber nicht ignoriert.
# So pflegt .gitignore die Ausnahmen für alle Werkzeuge an einer Stelle.
def _datei(wurzel, rel, text="x"):
    pfad = wurzel / rel
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(text, encoding="utf-8")


def test_dateien_nennt_getrackte_und_ungetrackte_aber_keine_ignorierten(tmp_path):
    git_repo(tmp_path, ["Start"])  # trackt datei_0.txt
    _datei(tmp_path, ".gitignore", "node_modules/\n*.log\n")
    _datei(tmp_path, ".claude/skills/x/SKILL.md")
    _datei(tmp_path, "node_modules/paket/README.md")
    _datei(tmp_path, "lauf.log")
    assert sorted(repo_kontext.dateien(tmp_path)) == [
        ".claude/skills/x/SKILL.md", ".gitignore", "datei_0.txt"]


def test_dateien_laesst_geloeschte_getrackte_dateien_weg(tmp_path):
    git_repo(tmp_path, ["Start"])
    (tmp_path / "datei_0.txt").unlink()
    assert repo_kontext.dateien(tmp_path) == []


def test_dateien_einer_kopie_im_repo_folgen_dem_repo(tmp_path):
    """mutmut kopiert Teile des Repos in einen ignorierten Ordner und läuft dort. Gelesen wird
    dann, was das Repo kennt und in der Kopie liegt – nicht, was in der Kopie nur entstand."""
    git_repo(tmp_path, ["Start"])
    _datei(tmp_path, ".gitignore", "mutants/\n")
    _datei(tmp_path, "docs/a.md")
    _datei(tmp_path, "mutants/docs/a.md")
    _datei(tmp_path, "mutants/mutmut-stats.json")
    assert repo_kontext.dateien(tmp_path / "mutants") == ["docs/a.md"]


def test_dateien_ausserhalb_eines_repos_scheitern_laut(tmp_path):
    """Ein leerer Bestand sähe aus wie ein sauberer – der Scan meldete grün, ohne zu lesen."""
    with pytest.raises(RuntimeError) as fehler:
        repo_kontext.dateien(tmp_path)
    vorher, nachher = repo_kontext.KEIN_REPO.format(wurzel=tmp_path, grund="§").split("§")
    assert str(fehler.value).startswith(vorher) and str(fehler.value).endswith(nachher)
    assert "not a git repository" in str(fehler.value)  # der Grund von git, nicht verschluckt


def test_dateien_ohne_lauffaehiges_git_scheitern_laut(tmp_path, monkeypatch):
    def kein_git(*_a, **_k):
        raise FileNotFoundError("git")
    monkeypatch.setattr(repo_kontext.subprocess, "run", kein_git)
    with pytest.raises(RuntimeError) as fehler:
        repo_kontext.dateien(tmp_path)
    assert str(fehler.value) == repo_kontext.KEIN_REPO.format(wurzel=tmp_path, grund="git")
    assert isinstance(fehler.value.__cause__, FileNotFoundError)
