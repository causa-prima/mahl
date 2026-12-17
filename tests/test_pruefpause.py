"""Prüfpause: nach dem ersten Rot von Suite, ruff oder ESLint pausieren, bis die Änderung fertig ist.

Drei Einstiege, alle über ihren echten Aufrufpfad: der Post-Edit-Dispatcher (stdin wie von Claude
Code), der Stop-/SubagentStop-Hook (stdin) und der Freigabebefehl (argv). Die pausierbaren
Checks sind Attrappen – ihre eigene Logik hat eigene Tests; hier zählt, wann sie laufen.
"""
import io
import json
import sys
from importlib import import_module

import pytest

from prozesscode.hooks.checks import eslint_lint, guard_log, pruefpause, ruff_lint, tooling_tests
from tests.conftest import cli_aufruf, kontext_hinweis

dispatcher = import_module("prozesscode.hooks.check-code-quality-nonblocking")
stop_hook = import_module("prozesscode.hooks.pruefpause-ende")
freigabe = import_module("prozesscode.pruefpause")

SESSION = "0f1e2d3c-aaaa-bbbb-cccc-1234567890ab"
AGENT = "a59973e3b182d6e9e"


class Attrappen:
    """Die pausierbaren Checks plus ein gewöhnlicher; jeder protokolliert seine Aufrufe."""

    def __init__(self, monkeypatch):
        self.aufrufe: list[tuple[str, str]] = []
        self.rot: set[str] = set()
        for name, modul in (("suite", tooling_tests), ("ruff", ruff_lint), ("eslint", eslint_lint)):
            monkeypatch.setattr(modul, "check", self._check(name))
        # Gewöhnliche Checks vor und hinter den pausierbaren: Eine Pause darf keinen auslassen.
        monkeypatch.setattr(dispatcher, "CHECKS", [self._check("andere"), tooling_tests.check,
                                                   ruff_lint.check, eslint_lint.check,
                                                   self._check("danach")])

    def _check(self, name):
        def check(inp):
            self.aufrufe.append((name, inp.file_path))
            return [f"{name} rot: {inp.file_path}"] if name in self.rot else []
        return check

    def gelaufen(self, name: str) -> list[str]:
        return [datei for n, datei in self.aufrufe if n == name]


@pytest.fixture
def attrappen(monkeypatch):
    return Attrappen(monkeypatch)


@pytest.fixture
def datei(tmp_path):
    """Eine Python-Datei, die die Suite betrifft (sie liegt unter `prozesscode/`)."""
    def anlegen(name: str = "a.py"):
        pfad = tmp_path / "prozesscode" / name
        pfad.parent.mkdir(exist_ok=True)
        pfad.write_text("x = 1\n", encoding="utf-8")
        return str(pfad)
    return anlegen


def _edit(pfad: str, agent: str | None = None) -> dict:
    daten = {"session_id": SESSION, "hook_event_name": "PostToolUse", "tool_name": "Edit",
             "tool_input": {"file_path": pfad, "old_string": "a", "new_string": "b"}}
    if agent:
        daten["agent_id"] = agent
    return daten


def _stdin(monkeypatch, modul, daten) -> int:
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(daten)))
    try:
        modul.main()
    except SystemExit as ende:
        return ende.code or 0
    return 0


def _stop(agent: str | None = None, ereignis: str = "Stop") -> dict:
    daten = {"session_id": SESSION, "hook_event_name": ereignis, "stop_hook_active": False}
    if agent:
        daten["agent_id"] = agent
    return daten


# --- Dispatcher: wann die Pause beginnt und was sie auslässt -----------------------------------

@pytest.mark.aufrufpfad("check-code-quality-nonblocking")
def test_erstes_rot_meldet_einmal_und_startet_die_pause(monkeypatch, capsys, attrappen, datei):
    a = datei()
    attrappen.rot = {"ruff"}
    code = _stdin(monkeypatch, dispatcher, _edit(a))
    fehler = kontext_hinweis(capsys)
    assert code == 0
    assert f"ruff rot: {a}" in fehler
    assert f"python3 -m prozesscode.pruefpause {SESSION}" in fehler
    assert pruefpause.dateien(SESSION) == [a]


def test_in_der_pause_laufen_nur_die_nicht_pausierbaren_checks(monkeypatch, capsys, attrappen,
                                                               datei):
    a, b = datei("a.py"), datei("b.py")
    attrappen.rot = {"suite"}
    _stdin(monkeypatch, dispatcher, _edit(a))
    attrappen.aufrufe.clear()
    capsys.readouterr()

    code = _stdin(monkeypatch, dispatcher, _edit(b))

    assert code == 0
    assert kontext_hinweis(capsys) == ""
    assert attrappen.aufrufe == [("andere", b), ("danach", b)]
    assert pruefpause.dateien(SESSION) == [a, b]


def test_in_der_pause_meldet_ein_gewoehnlicher_check_weiter(monkeypatch, capsys, attrappen, datei):
    """Die Pause gilt den zwischenstandsempfindlichen Checks, nicht allen Hinweisen."""
    attrappen.rot = {"suite"}
    _stdin(monkeypatch, dispatcher, _edit(datei("a.py")))
    capsys.readouterr()
    attrappen.rot = {"suite", "andere"}
    b = datei("b.py")
    assert _stdin(monkeypatch, dispatcher, _edit(b)) == 0
    fehler = kontext_hinweis(capsys)
    assert f"andere rot: {b}" in fehler
    assert "Prüfpause" not in fehler


def test_eine_datei_wird_in_der_pause_nur_einmal_vorgemerkt(monkeypatch, attrappen, datei):
    a = datei()
    attrappen.rot = {"suite"}
    _stdin(monkeypatch, dispatcher, _edit(a))
    _stdin(monkeypatch, dispatcher, _edit(a))
    assert pruefpause.dateien(SESSION) == [a]


@pytest.mark.parametrize("rot", [set(), {"andere"}])
def test_ohne_rot_der_pausierbaren_checks_keine_pause(monkeypatch, attrappen, datei, rot):
    attrappen.rot = rot
    _stdin(monkeypatch, dispatcher, _edit(datei()))
    assert pruefpause.dateien(SESSION) is None


def test_ohne_session_id_laeuft_alles_wie_ohne_pause(monkeypatch, capsys, attrappen, datei):
    """Ohne Session kein Merker – dann bleibt es bei der Meldung je Edit."""
    a = datei()
    attrappen.rot = {"suite"}
    daten = _edit(a)
    del daten["session_id"]
    assert _stdin(monkeypatch, dispatcher, daten) == 0
    hinweis = kontext_hinweis(capsys)
    assert "suite rot" in hinweis and "Prüfpause" not in hinweis
    assert not pruefpause.VERZEICHNIS.exists()


def test_subagent_und_hauptagent_pausieren_getrennt(monkeypatch, capsys, attrappen, datei):
    """Beide editieren parallel; die Pause des einen darf den anderen nicht stumm schalten."""
    a, b = datei("a.py"), datei("b.py")
    attrappen.rot = {"suite"}
    _stdin(monkeypatch, dispatcher, _edit(a, agent=AGENT))
    capsys.readouterr()

    assert _stdin(monkeypatch, dispatcher, _edit(b)) == 0
    assert f"suite rot: {b}" in kontext_hinweis(capsys)
    assert pruefpause.dateien(f"{SESSION}_{AGENT}") == [a]
    assert pruefpause.dateien(SESSION) == [b]


def test_merker_nimmt_nur_unbedenkliche_zeichen():
    """Der Merker wird Dateiname – kein Pfadtrenner, kein `..` darf durch."""
    assert pruefpause.merker({"session_id": "../x/y", "agent_id": "a/../b"}) == "xy_ab"
    assert pruefpause.merker({"agent_id": AGENT}) is None
    assert pruefpause.merker({"session_id": 7}) is None


# --- Nachprüfen: Suite einmal, Linter je Datei -------------------------------------------------

def test_pruefe_faehrt_die_suite_einmal_und_die_linter_je_datei(attrappen, datei, tmp_path):
    a, b = datei("a.py"), datei("b.py")
    ts = tmp_path / "Client" / "x.tsx"
    ts.parent.mkdir()
    ts.write_text("", encoding="utf-8")
    pruefpause.pruefe([a, b, str(ts)])
    assert attrappen.gelaufen("suite") == [a]
    assert attrappen.gelaufen("ruff") == [a, b, str(ts)]
    assert attrappen.gelaufen("eslint") == [a, b, str(ts)]


def test_pruefe_laesst_geloeschte_dateien_aus(attrappen, datei, tmp_path):
    weg = str(tmp_path / "prozesscode" / "weg.py")
    a = datei()
    pruefpause.pruefe([weg, a])
    assert attrappen.gelaufen("ruff") == [a]
    assert attrappen.gelaufen("suite") == [a]


def test_pruefe_ohne_suite_datei_faehrt_keine_suite(attrappen, tmp_path):
    md = tmp_path / "notiz.md"
    md.write_text("", encoding="utf-8")
    pruefpause.pruefe([str(md)])
    assert attrappen.gelaufen("suite") == []


def test_pruefe_sammelt_die_befunde_aller_checks(attrappen, datei):
    a = datei()
    attrappen.rot = {"suite", "eslint"}
    assert pruefpause.pruefe([a]) == [f"suite rot: {a}", f"eslint rot: {a}"]


@pytest.mark.parametrize("inhalt", ["{kaputt", '{"a.py": 1}', '["a.py", 3]'])
def test_kaputter_merker_gilt_als_pause_ohne_fremde_eintraege(inhalt):
    pruefpause.VERZEICHNIS.mkdir(parents=True, exist_ok=True)
    (pruefpause.VERZEICHNIS / f"{SESSION}.json").write_text(inhalt, encoding="utf-8")
    assert pruefpause.dateien(SESSION) == (["a.py"] if inhalt.startswith("[") else [])


def test_merker_von_der_kommandozeile_bleibt_im_verzeichnis():
    """Der Freigabebefehl reicht seinen Merker ungeprüft weiter – `..` darf nicht hinausführen."""
    assert pruefpause._datei("../Ab/c") == pruefpause.VERZEICHNIS / "Abc.json"


def test_vormerken_legt_fehlende_verzeichnisse_an(monkeypatch, tmp_path):
    monkeypatch.setattr(pruefpause, "VERZEICHNIS", tmp_path / "gibt" / "es" / "nicht")
    pruefpause.vormerken(SESSION, "a.py")
    assert pruefpause.dateien(SESSION) == ["a.py"]


def test_aufheben_ohne_pause_ist_kein_fehler():
    pruefpause.aufheben(SESSION)
    assert pruefpause.dateien(SESSION) is None


def test_pruefe_gibt_den_checks_die_eingabe_eines_writes(monkeypatch, datei):
    """Die Checks bekommen, was der Dispatcher ihnen bei einem Write gäbe – nicht einen Ersatz."""
    a = datei()
    gesehen = []
    monkeypatch.setattr(ruff_lint, "check", lambda inp: gesehen.append(inp) or [])
    monkeypatch.setattr(tooling_tests, "check", lambda inp: [])
    monkeypatch.setattr(eslint_lint, "check", lambda inp: [])
    pruefpause.pruefe([a])
    assert gesehen == [dispatcher.parse_input({"tool_name": "Write",
                                                "tool_input": {"file_path": a}})]


# --- Stop / SubagentStop ------------------------------------------------------------------------

@pytest.mark.aufrufpfad("pruefpause-ende")
def test_stop_prueft_nach_und_blockt_bei_rot(monkeypatch, capsys, attrappen, datei):
    a = datei()
    pruefpause.vormerken(SESSION, a)
    attrappen.rot = {"ruff"}
    assert _stdin(monkeypatch, stop_hook, _stop()) == 0
    antwort = json.loads(capsys.readouterr().out)
    assert antwort["decision"] == "block"
    assert f"ruff rot: {a}" in antwort["reason"]
    assert antwort["reason"].startswith(stop_hook.STOP_TEXT)
    assert antwort["reason"].endswith(stop_hook.STOP_NACHSATZ)
    assert guard_log.zaehlstand() == {"pruefpause-ende": 1}


def test_stop_ohne_session_still(monkeypatch, capsys, attrappen):
    daten = _stop()
    del daten["session_id"]
    assert _stdin(monkeypatch, stop_hook, daten) == 0
    assert capsys.readouterr().out == ""


def test_stop_hebt_die_pause_auf_auch_bei_rot(monkeypatch, capsys, attrappen, datei):
    """Sonst blockte jeder weitere Stop erneut – gewolltes Rot (RED-Phase) käme nie zum Ende."""
    pruefpause.vormerken(SESSION, datei())
    attrappen.rot = {"suite"}
    _stdin(monkeypatch, stop_hook, _stop())
    capsys.readouterr()
    assert pruefpause.dateien(SESSION) is None
    _stdin(monkeypatch, stop_hook, _stop())
    assert capsys.readouterr().out == ""


def test_stop_bei_gruen_still(monkeypatch, capsys, attrappen, datei):
    pruefpause.vormerken(SESSION, datei())
    assert _stdin(monkeypatch, stop_hook, _stop()) == 0
    assert capsys.readouterr().out == ""
    assert pruefpause.dateien(SESSION) is None


def test_stop_ohne_pause_prueft_nichts(monkeypatch, capsys, attrappen):
    _stdin(monkeypatch, stop_hook, _stop())
    assert capsys.readouterr().out == ""
    assert attrappen.aufrufe == []


def test_subagent_stop_trifft_nur_die_pause_des_subagenten(monkeypatch, capsys, attrappen, datei):
    a, b = datei("a.py"), datei("b.py")
    pruefpause.vormerken(SESSION, a)
    pruefpause.vormerken(f"{SESSION}_{AGENT}", b)
    attrappen.rot = {"suite"}
    _stdin(monkeypatch, stop_hook, _stop(agent=AGENT, ereignis="SubagentStop"))
    assert json.loads(capsys.readouterr().out)["decision"] == "block"
    assert pruefpause.dateien(f"{SESSION}_{AGENT}") is None
    assert pruefpause.dateien(SESSION) == [a]


def test_subagent_stop_ohne_agent_id_laesst_die_pause_des_hauptagenten_stehen(
        monkeypatch, capsys, attrappen, datei):
    """Fehlte die agent_id, wäre der Merker der des Hauptagenten – der Subagent bekäme dessen
    Befund und höbe dessen Pause auf."""
    a = datei()
    pruefpause.vormerken(SESSION, a)
    _stdin(monkeypatch, stop_hook, _stop(ereignis="SubagentStop"))
    assert capsys.readouterr().out == ""
    assert pruefpause.dateien(SESSION) == [a]


def test_stop_meldet_einen_ausfall_beim_nachpruefen(monkeypatch, capsys, attrappen, datei):
    """Ein stummer Ausfall ließe den roten Endstand unbemerkt."""
    pruefpause.vormerken(SESSION, datei())

    def kaputt(_liste):
        raise OSError("kein Zugriff")
    monkeypatch.setattr(pruefpause, "pruefe", kaputt)
    _stdin(monkeypatch, stop_hook, _stop())
    antwort = json.loads(capsys.readouterr().out)
    assert antwort == {"decision": "block",
                       "reason": stop_hook.AUSFALL.format(fehler="kein Zugriff")}
    assert pruefpause.dateien(SESSION) is None


@pytest.mark.parametrize("stdin", ["kein JSON", "[1, 2]"])
def test_stop_mit_unbrauchbarer_eingabe_still(monkeypatch, capsys, stdin):
    monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
    stop_hook.main()
    assert capsys.readouterr().out == ""


# --- Freigabebefehl -----------------------------------------------------------------------------

@pytest.mark.aufrufpfad("pruefpause")
def test_freigabe_bei_gruen_hebt_auf(monkeypatch, capsys, attrappen, datei):
    pruefpause.vormerken(SESSION, datei())
    assert cli_aufruf(monkeypatch, freigabe, SESSION) == 0
    assert capsys.readouterr().out == freigabe.GRUEN + "\n"
    assert pruefpause.dateien(SESSION) is None


def test_freigabe_bei_rot_behaelt_die_pause(monkeypatch, capsys, attrappen, datei):
    a = datei()
    pruefpause.vormerken(SESSION, a)
    attrappen.rot = {"eslint"}
    assert cli_aufruf(monkeypatch, freigabe, SESSION) == 1
    assert capsys.readouterr().out == f"eslint rot: {a}\n{freigabe.BLEIBT}\n"
    assert pruefpause.dateien(SESSION) == [a]


def test_freigabe_ohne_pause(monkeypatch, capsys, attrappen):
    assert cli_aufruf(monkeypatch, freigabe, SESSION) == 0
    assert capsys.readouterr().out == freigabe.KEINE.format(merker=SESSION) + "\n"
    assert attrappen.aufrufe == []


# --- Registrierung ------------------------------------------------------------------------------

@pytest.mark.parametrize("ereignis", ["Stop", "SubagentStop", "UserPromptSubmit"])
def test_stop_hook_ist_registriert(ereignis):
    """Ohne Registrierung endete eine Pause nie – Suite und Linter blieben für den Rest der
    Session stumm."""
    from tests.test_rueckgaben import _registriert
    assert _registriert(ereignis, "pruefpause-ende") == [None]


def test_jeder_pausierbare_check_steht_im_dispatcher():
    """Am echten Bestand, ohne Attrappen: Ein Check, der hier als pausierbar gilt, aber im
    Dispatcher fehlt, würde am Turn-Ende nachgeprüft, obwohl er nie lief – und umgekehrt ein
    umbenannter Check still nie pausiert."""
    pausierbare = [c for c in dispatcher.CHECKS if pruefpause.pausierbar(c)]
    assert pausierbare == [tooling_tests.check, ruff_lint.check, eslint_lint.check]


# --- Störungen der Ablage -----------------------------------------------------------------------

def _kaputte_ablage(monkeypatch, wo: str):
    def wirft(*_args):
        raise PermissionError("kein Zugriff")
    monkeypatch.setattr(pruefpause, wo, wirft)


@pytest.mark.parametrize("wo", ["dateien", "vormerken"])
def test_gestoerte_ablage_laesst_alle_checks_laufen_und_meldet(monkeypatch, capsys, attrappen,
                                                              datei, wo):
    """Ein Abbruch des Dispatchers schaltete auch die nicht pausierbaren Checks stumm."""
    a = datei()
    pruefpause.vormerken(SESSION, a)  # eine laufende Pause, die nicht mehr lesbar ist
    _kaputte_ablage(monkeypatch, wo)
    attrappen.rot = {"andere"}
    assert _stdin(monkeypatch, dispatcher, _edit(a)) == 0
    fehler = kontext_hinweis(capsys)
    assert dispatcher.ABLAGE_FEHLER.format(fehler="kein Zugriff") in fehler
    assert [n for n, _ in attrappen.aufrufe] == ["andere", "suite", "ruff", "eslint", "danach"]


def test_gestoerte_ablage_beim_pausenbeginn_meldet_statt_hinweis(monkeypatch, capsys, attrappen,
                                                                datei):
    attrappen.rot = {"suite"}
    _kaputte_ablage(monkeypatch, "vormerken")
    assert _stdin(monkeypatch, dispatcher, _edit(datei())) == 0
    fehler = kontext_hinweis(capsys)
    assert dispatcher.ABLAGE_FEHLER.format(fehler="kein Zugriff") in fehler
    assert "⏸" not in fehler


def test_beschaedigte_pause_meldet_beim_stop_statt_gruen(monkeypatch, capsys, attrappen):
    pruefpause.VERZEICHNIS.mkdir(parents=True, exist_ok=True)
    (pruefpause.VERZEICHNIS / f"{SESSION}.json").write_text("{kaputt", encoding="utf-8")
    _stdin(monkeypatch, stop_hook, _stop())
    assert json.loads(capsys.readouterr().out) == {
        "decision": "block", "reason": stop_hook.AUSFALL.format(fehler=stop_hook.UNLESBAR)}
    assert pruefpause.dateien(SESSION) is None


def test_ausfall_blockt_nicht_in_schleife(monkeypatch, capsys, attrappen):
    """Bleibt die Ablage gestört, blockte sonst jeder Stop erneut – der Turn endete nie."""
    _kaputte_ablage(monkeypatch, "dateien")
    daten = _stop()
    daten["stop_hook_active"] = True
    _stdin(monkeypatch, stop_hook, daten)
    assert capsys.readouterr().out == ""


def test_freigabe_mit_unlesbarer_pause(monkeypatch, capsys, attrappen):
    pruefpause.VERZEICHNIS.mkdir(parents=True, exist_ok=True)
    (pruefpause.VERZEICHNIS / f"{SESSION}.json").write_text("{kaputt", encoding="utf-8")
    assert cli_aufruf(monkeypatch, freigabe, SESSION) == 1
    assert capsys.readouterr().out == freigabe.UNLESBAR + "\n"
    assert pruefpause.dateien(SESSION) is None
    assert attrappen.aufrufe == []


# --- Nächster Prompt ----------------------------------------------------------------------------

def _prompt(agent: str | None = None) -> dict:
    daten = {"session_id": SESSION, "hook_event_name": "UserPromptSubmit", "prompt": "weiter"}
    if agent:
        daten["agent_id"] = agent
    return daten


def test_naechster_prompt_hebt_liegengebliebene_pause_still_auf(monkeypatch, capsys, attrappen,
                                                                datei):
    """Ein abgebrochener Turn feuert keinen Stop – die Pause ruhte sonst in den nächsten hinein."""
    pruefpause.vormerken(SESSION, datei())
    attrappen.rot = {"suite"}
    assert _stdin(monkeypatch, stop_hook, _prompt()) == 0
    assert capsys.readouterr().out == ""
    assert pruefpause.dateien(SESSION) is None
    assert attrappen.aufrufe == []


def test_naechster_prompt_ohne_session_still(monkeypatch, capsys):
    daten = _prompt()
    del daten["session_id"]
    assert _stdin(monkeypatch, stop_hook, daten) == 0
    assert capsys.readouterr().out == ""


def test_naechster_prompt_mit_gestoerter_ablage_still(monkeypatch, capsys, datei):
    pruefpause.vormerken(SESSION, datei())
    _kaputte_ablage(monkeypatch, "aufheben")
    assert _stdin(monkeypatch, stop_hook, _prompt()) == 0
    assert capsys.readouterr().out == ""


def test_vormerken_hinterlaesst_keine_zwischendatei(datei):
    pruefpause.vormerken(SESSION, datei())
    assert [p.name for p in pruefpause.VERZEICHNIS.iterdir()] == [f"{SESSION}.json"]
