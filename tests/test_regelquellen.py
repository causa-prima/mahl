"""Tests für regelquellen.py – welche Regeln seit dem letzten Compact im Kontext waren.

Gebraucht beim Erfassen eines Defekts: Die Ursache NICHT IM KONTEXT oder IM KONTEXT, NICHT
ANGEWENDET wird am Session-Log belegt (process.md, KPR-ursache), von Hand rund zehn Aufrufe je
Eintrag.

Die Records stehen in der Form des Bestands (Claude Code 2.1.285–2.1.337): Anhänge tragen, was
das Modell sah, in `rendered`; der Compact als `system`/`compact_boundary` mit
`preservedMessages`, danach die Zusammenfassung mit `isCompactSummary`; Skills als
`isMeta`-Nachricht, nach einem Compact als Anhang `invoked_skills`. Der Session-Start-Block ist
ein echter Record aus einem Log (tests/fixtures/regelquellen_sessionstart.jsonl) – er enthält
ein eingerücktes Anker-Beispiel, das nicht als geladen zählen darf (CGP-echtes-artefakt).
"""
import json
from pathlib import Path

import pytest

from prozesscode import regelquellen as rq
from tests.conftest import cli_aufruf

REPO = "/home/u/repos/mahl/"
SESSIONSTART = Path(__file__).parent / "fixtures" / "regelquellen_sessionstart.jsonl"


def _tool_use(tid: str, name: str, **eingabe) -> dict:
    return {"type": "assistant", "uuid": f"a-{tid}",
            "message": {"content": [{"type": "tool_use", "id": tid, "name": name, "input": eingabe}]}}


def _tool_result(tid: str, text: str) -> dict:
    return {"type": "user", "uuid": f"u-{tid}",
            "message": {"content": [{"type": "tool_result", "tool_use_id": tid, "content": text}]}}


def _skill(name: str, text: str) -> dict:
    return {"type": "user", "isMeta": True, "uuid": f"s-{name}", "message": {"content": [
        {"type": "text", "text": f"Base directory for this skill: {REPO}.claude/skills/{name}\n\n{text}"}]}}


def _anhang(art: str, gerendert: str | None, **felder) -> dict:
    record = {"type": "attachment", "uuid": f"h-{art}", "attachment": {"type": art, **felder}}
    if gerendert is not None:
        record["rendered"] = [{"content": f"<system-reminder>\n{gerendert}\n</system-reminder>"}]
    return record


def _nachricht(text: str, **felder) -> dict:
    return {"type": "user", "uuid": f"n-{abs(hash(text))}", "message": {"content": text}, **felder}


def _compact(*erhalten: str) -> list[dict]:
    return [{"type": "system", "subtype": "compact_boundary", "content": "Conversation compacted",
             "compactMetadata": {"preservedMessages": {"allUuids": list(erhalten)}}},
            {"type": "user", "isCompactSummary": True,
             "message": {"content": "This session is being continued from a previous conversation"}}]


def _log(tmp_path, *records, name="session.jsonl") -> Path:
    pfad = tmp_path / name
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    return pfad


def _sessionstart() -> dict:
    return json.loads(SESSIONSTART.read_text(encoding="utf-8"))


def _anker_je_quelle(pfad: Path, bis: int | None = None) -> list[tuple[int, str, list[str]]]:
    return [(q.zeile, q.art, rq.geladene_anker(q.text))
            for q in rq.auswerten(pfad, bis).quellen if rq.geladene_anker(q.text)]


# --- Was als geladen zählt ----------------------------------------------------------------------

def test_session_start_block_laedt_seine_anker_aber_nicht_das_eingerueckte_beispiel(tmp_path):
    # Given – echter Record; der Block zeigt `<a id="CGT-result">` als eingerücktes Beispiel
    pfad = _log(tmp_path, _sessionstart())
    # When / Then
    assert _anker_je_quelle(pfad) == [(1, "Hook SessionStart:startup", ["KPI-doku-referenzen"])]


def test_read_ergebnis_mit_zeilennummern_laedt_anker_und_nennt_pfad_und_bereich(tmp_path):
    pfad = _log(tmp_path,
                _tool_use("t1", "Read", file_path=REPO + "docs/kaizen/process.md", offset=40, limit=20),
                _tool_result("t1", '42\t<a id="KPR-reichweite"></a>\n43\t## Stufe eines Defekts'))
    assert _anker_je_quelle(pfad) == [(2, "Read docs/kaizen/process.md Z. 40–59", ["KPR-reichweite"])]


def test_bash_ausgabe_laedt_anker_am_zeilenanfang_grep_treffer_nicht(tmp_path):
    # Given – `doc get` liefert den Abschnitt samt Anker-Zeile; `grep -n` nur die Fundstelle
    pfad = _log(tmp_path,
                _tool_use("t1", "Bash", command="python3 -m prozesscode.doc get KPR-ursache"),
                _tool_result("t1", '<a id="KPR-ursache"></a>\n## Ursache eines Defekts'),
                _tool_use("t2", "Bash", command="grep -n 'a id' docs/kaizen/process.md"),
                _tool_result("t2", 'docs/kaizen/process.md:12:<a id="KPR-schnitt"></a>'))
    assert _anker_je_quelle(pfad) == [
        (2, "Bash `python3 -m prozesscode.doc get KPR-ursache`", ["KPR-ursache"])]


@pytest.mark.parametrize("bereich, art", [
    ({"limit": 20}, "Read d.md Z. 1–20"),
    ({"offset": 40}, "Read d.md Z. 40–"),
    ({}, "Read d.md"),
])
def test_read_nennt_den_gelesenen_bereich(tmp_path, bereich, art):
    pfad = _log(tmp_path, _tool_use("t1", "Read", file_path=REPO + "d.md", **bereich),
                _tool_result("t1", '1\t<a id="KPR-drain"></a>'))
    assert _anker_je_quelle(pfad) == [(2, art, ["KPR-drain"])]


@pytest.mark.parametrize("laenge, gekuerzt", [(80, False), (81, True)])
def test_befehl_ueber_80_zeichen_wird_gekuerzt(tmp_path, laenge, gekuerzt):
    befehl = ("cat docs/kaizen/process.md " + "x" * 80)[:laenge]
    pfad = _log(tmp_path, _tool_use("t1", "Bash", command=befehl), _tool_result("t1", '<a id="KPR-drain"></a>'))
    assert _anker_je_quelle(pfad)[0][1] == (f"Bash `{befehl[:80]}…`" if gekuerzt else f"Bash `{befehl}`")


def test_ergebnis_ohne_bekannten_aufruf_und_defekte_zeile_brechen_nichts_ab(tmp_path):
    # Given – eine abgeschnittene Zeile mitten im Log (Absturz beim Schreiben)
    pfad = _log(tmp_path, _tool_result("t9", '<a id="KPR-drain"></a>'))
    with open(pfad, "a", encoding="utf-8") as log:
        log.write('{"type": "user", "mess\n')
        log.write(json.dumps(_skill("kaizen", '<a id="KZN-takt"></a>')) + "\n")
    assert _anker_je_quelle(pfad) == [(1, "?", ["KPR-drain"]), (3, "Skill kaizen", ["KZN-takt"])]


def test_skill_laden_nennt_den_skill(tmp_path):
    pfad = _log(tmp_path, _skill("write-code", '# Skill\n\n<a id="WRC-prozess-code"></a>\n### Prozess-Code'))
    assert _anker_je_quelle(pfad) == [(1, "Skill write-code", ["WRC-prozess-code"])]


def test_anhang_zaehlt_nur_mit_dem_was_das_modell_sah(tmp_path):
    # Given – prompt_snapshot trägt Text, wird aber nicht gerendert; der Hook-Anhang schon
    pfad = _log(tmp_path,
                _anhang("prompt_snapshot", None, text='<a id="KPR-drain"></a>'),
                _anhang("hook_additional_context", '<a id="CGP-gegenprobe"></a>',
                        hookName="PostToolUse:Edit", content=['<a id="KPR-score"></a>']))
    assert _anker_je_quelle(pfad) == [(2, "Hook PostToolUse:Edit", ["CGP-gegenprobe"])]


def test_eigener_text_und_wiederholte_anfragen_laden_nichts(tmp_path):
    pfad = _log(tmp_path,
                {"type": "assistant", "message": {"content": [
                    {"type": "text", "text": '<a id="KPR-andon"></a>'}]}},
                {"type": "api-request-blob", "message": {"content": [
                    {"type": "text", "text": '<a id="KPR-andon"></a>'}]}})
    assert _anker_je_quelle(pfad) == []


# --- Compact und Zeitpunkt ----------------------------------------------------------------------

def test_vor_dem_compact_geladenes_zaehlt_nicht_erhaltene_nachrichten_schon(tmp_path):
    # Given – vor dem Compact zwei Skills und ein Hook-Hinweis; erhalten bleiben laut
    # preservedMessages ein Skill und der Hinweis. Der Turn-Record davor setzt nichts zurück.
    pfad = _log(tmp_path,
                _skill("kaizen", '<a id="KZN-takt"></a>'),
                _skill("committing", '<a id="CMT-gesamtpruefung"></a>'),
                _anhang("hook_additional_context", '<a id="CGP-gegenprobe"></a>', hookName="PostToolUse:Edit"),
                {"type": "system", "subtype": "turn_duration"},
                *_compact("s-committing", "h-hook_additional_context"))
    assert _anker_je_quelle(pfad) == [(2, "Skill committing", ["CMT-gesamtpruefung"]),
                                      (3, "Hook PostToolUse:Edit", ["CGP-gegenprobe"])]


def test_ueber_den_ganzen_log_zaehlt_auch_vor_dem_compact_geladenes(tmp_path):
    # Given – die Regel-Inventur fragt, ob eine Regel in der Session überhaupt geladen wurde
    pfad = _log(tmp_path, _skill("kaizen", '<a id="KZN-takt"></a>'), *_compact(),
                _skill("committing", '<a id="CMT-gesamtpruefung"></a>'))
    # When
    auswertung = rq.auswerten(pfad, None, seit_compact=False)
    # Then – beide Skills; die Zusammenfassung lädt keinen Anker
    assert [rq.geladene_anker(q.text) for q in auswertung.quellen if rq.geladene_anker(q.text)] == [
        ["KZN-takt"], ["CMT-gesamtpruefung"]]


def test_zusammenfassung_nach_der_grenze_setzt_nicht_noch_einmal_zurueck(tmp_path):
    # Given – zwischen Grenze und Zusammenfassung spielt Claude Code schon Anhänge ein
    grenze, zusammenfassung = _compact()
    pfad = _log(tmp_path, grenze, _anhang("file", '<a id="KPR-drain"></a>'), zusammenfassung)
    assert _anker_je_quelle(pfad) == [(2, "Anhang file", ["KPR-drain"])]


def test_nach_dem_compact_wieder_eingespielte_skills_zaehlen_soweit_sie_reichen(tmp_path):
    # Given – Claude Code spielt Skills nach dem Compact gekappt wieder ein; was hinter der Kappung
    # stand, fehlt im gerenderten Text
    pfad = _log(tmp_path,
                _skill("kaizen", '<a id="KZN-takt"></a>\n<a id="KZN-spaet"></a>'),
                *_compact(),
                _anhang("invoked_skills", '### Skill: kaizen\n<a id="KZN-takt"></a>\n…',
                        skills=[{"name": "kaizen", "content": '<a id="KZN-spaet"></a>'}]))
    assert _anker_je_quelle(pfad) == [(4, "Anhang invoked_skills", ["KZN-takt"])]


def test_zusammenfassung_ohne_compact_grenze_setzt_ebenfalls_zurueck(tmp_path):
    # Given – ältere Logs kennen nur den Record mit isCompactSummary
    pfad = _log(tmp_path, _skill("kaizen", '<a id="KZN-takt"></a>'), _compact()[1])
    assert _anker_je_quelle(pfad) == []


def test_zweiter_compact_im_alten_format_setzt_wieder_zurueck(tmp_path):
    zusammenfassung = _compact()[1]
    pfad = _log(tmp_path, zusammenfassung, _skill("kaizen", '<a id="KZN-takt"></a>'), zusammenfassung,
                _skill("committing", '<a id="CMT-gesamtpruefung"></a>'))
    assert _anker_je_quelle(pfad) == [(4, "Skill committing", ["CMT-gesamtpruefung"])]


def test_bis_laesst_spaeter_geladenes_weg(tmp_path):
    pfad = _log(tmp_path, _skill("kaizen", '<a id="KZN-takt"></a>'),
                _skill("committing", '<a id="CMT-gesamtpruefung"></a>'))
    assert _anker_je_quelle(pfad, bis=1) == [(1, "Skill kaizen", ["KZN-takt"])]


# --- Befund je Anker ---------------------------------------------------------------------------

def test_befund_geladen_nennt_die_letzte_ladestelle(tmp_path):
    pfad = _log(tmp_path, _sessionstart(), _skill("kaizen", '<a id="KPI-doku-referenzen"></a>'))
    assert rq.befund("KPI-doku-referenzen", rq.auswerten(pfad, None), "s.jsonl") == rq.GELADEN.format(
        anker="KPI-doku-referenzen", stelle="s.jsonl:2 Skill kaizen", weitere=rq.WEITERE.format(n=1))


def test_befund_nicht_geladen_nennt_compact_und_blosse_nennung(tmp_path):
    # Given – der Auftrag nennt den Anker nur, ohne seinen Abschnitt mitzugeben
    pfad = _log(tmp_path, _skill("kaizen", '<a id="KZN-takt"></a>'), *_compact(),
                _nachricht("Prüfe nach KZN-takt."))
    assert rq.befund("KZN-takt", rq.auswerten(pfad, None), "s.jsonl") == rq.NICHT_GELADEN.format(
        anker="KZN-takt", seit=rq.SEIT_COMPACT.format(zeile=2),
        genannt=rq.GENANNT.format(stelle="s.jsonl:4 Nachricht"))


def test_befund_ohne_jede_spur_und_zusammenfassung_als_quelle(tmp_path):
    # Given – altes Format: die Zusammenfassung ist der Compact und zugleich die erste Quelle danach
    pfad = _log(tmp_path, _compact()[1])
    auswertung = rq.auswerten(pfad, None)
    assert [q.art for q in auswertung.quellen] == ["Compact-Zusammenfassung"]
    assert rq.befund("KZN-takt", auswertung, "s.jsonl") == rq.NICHT_GELADEN.format(
        anker="KZN-takt", seit=rq.SEIT_COMPACT.format(zeile=1), genannt="")


def test_nur_die_erste_nachricht_eines_subagenten_ist_der_auftrag(tmp_path):
    pfad = _log(tmp_path, _nachricht("Auftrag", isSidechain=True), _nachricht("Rückfrage", isSidechain=True))
    assert [q.art for q in rq.auswerten(pfad, None).quellen] == ["Auftrag", "Nachricht"]


@pytest.mark.parametrize("records, warnung", [
    ([], False),
    ([_anhang("hook_success", None), _anhang("file", "x")], False),
])
def test_warnung_nur_wenn_kein_anhang_gerendert_ist(tmp_path, records, warnung):
    assert rq.auswerten(_log(tmp_path, _nachricht("a"), *records), None).ohne_rendered is warnung


def test_bekannte_anker_kommen_aus_dem_repo():
    assert {"KPR-ursache", "CGP-echtes-artefakt"} <= rq.bekannte_anker()


# --- Aufrufpfad --------------------------------------------------------------------------------

@pytest.fixture
def projekt(tmp_path, monkeypatch):
    monkeypatch.setattr(rq, "project_log_dir", lambda: tmp_path)
    monkeypatch.setattr(rq, "bekannte_anker", lambda: {"KZN-takt", "KPI-doku-referenzen"})
    return tmp_path


@pytest.mark.aufrufpfad("regelquellen")
def test_cli_findet_session_ueber_praefix_und_bewertet_anker(projekt, monkeypatch, capsys):
    _log(projekt, _skill("kaizen", '<a id="KZN-takt"></a>'), name="abc123-ef.jsonl")
    code = cli_aufruf(monkeypatch, rq, "abc", "--anker", "KZN-takt")
    assert (code, capsys.readouterr().out) == (0, rq.KOPF.format(
        datei="abc123-ef.jsonl", seit=rq.SEIT_BEGINN, bis="") + "\n" + rq.GELADEN.format(
        anker="KZN-takt", stelle="abc123-ef.jsonl:1 Skill kaizen", weitere="") + "\n")


def test_cli_liste_nennt_quellen_mit_ankern(projekt, monkeypatch, capsys):
    _log(projekt, _nachricht("hallo"), _skill("kaizen", '<a id="KZN-takt"></a>\n<a id="KZN-user"></a>'),
         _skill("committing", '<a id="CMT-gesamtpruefung"></a>'), name="abc.jsonl")
    code = cli_aufruf(monkeypatch, rq, "abc", "--bis", "2")
    assert (code, capsys.readouterr().out) == (0, rq.KOPF.format(
        datei="abc.jsonl", seit=rq.SEIT_BEGINN, bis=rq.BIS.format(zeile=2)) + "\n" + rq.QUELLE.format(
        zeile=2, art="Skill kaizen", anker="KZN-takt, KZN-user") + "\n")


def test_cli_nimmt_auch_den_pfad_einer_logdatei(projekt, monkeypatch, capsys):
    pfad = _log(projekt / "anderswo", _skill("kaizen", '<a id="KZN-takt"></a>'), name="x.jsonl")
    code = cli_aufruf(monkeypatch, rq, str(pfad), "--anker", "KZN-takt")
    assert code == 0
    assert "x.jsonl:1 Skill kaizen" in capsys.readouterr().out


def test_cli_subagent_ueber_agent_praefix(projekt, monkeypatch, capsys):
    _log(projekt, _nachricht("haupt"), name="abc.jsonl")
    _log(projekt, _nachricht('Auftrag\n<a id="KZN-takt"></a>', isSidechain=True),
         name="abc/subagents/agent-a77.jsonl")
    code = cli_aufruf(monkeypatch, rq, "abc", "--agent", "a7", "--anker", "KZN-takt")
    assert code == 0
    assert "agent-a77.jsonl:1 Auftrag" in capsys.readouterr().out


@pytest.mark.parametrize("argumente, meldung", [
    (("zzz",), rq.KEINE_SESSION.format(muster="zzz")),
    (("ab",), rq.MEHRDEUTIG.format(muster="ab", treffer="ab1.jsonl, ab2.jsonl")),
    (("ab1", "--anker", "KZN-tackt"), rq.UNBEKANNT.format(anker="KZN-tackt")),
    (("ab1", "--agent", "x"), rq.KEINE_SESSION.format(muster="ab1/subagents/agent-x")),
])
def test_cli_scheitert_laut_bei_unbedachter_eingabe(projekt, monkeypatch, capsys, argumente, meldung):
    _log(projekt, _nachricht("a"), name="ab1.jsonl")
    _log(projekt, _nachricht("b"), name="ab2.jsonl")
    code = cli_aufruf(monkeypatch, rq, *argumente)
    assert (code, capsys.readouterr().err.strip()) == (2, meldung)


def test_cli_warnt_bei_log_ohne_gerenderte_anhaenge(projekt, monkeypatch, capsys):
    # Given – vor `rendered` ist nicht erkennbar, was ein Anhang dem Modell zeigte
    _log(projekt, _anhang("hook_success", None, content='<a id="KZN-takt"></a>'), name="alt.jsonl")
    cli_aufruf(monkeypatch, rq, "alt")
    assert rq.OHNE_RENDERED in capsys.readouterr().out


def test_hilfe_nennt_die_grenzen_des_werkzeugs(monkeypatch, capsys):
    """process.md (KPR-ursache) verweist für die Grenzen auf die Hilfe."""
    code = cli_aufruf(monkeypatch, rq, "--help")
    ausgabe = capsys.readouterr().out
    assert code == 0
    assert "\nGrenzen: Ein Abschnitt, der nur teilweise gelesen wurde" in ausgabe
