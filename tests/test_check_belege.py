"""Tests für check-belege.py – „(geprüft: …)" in Aufträgen an Subagenten gegen den Session-Verlauf.

LL-S153-1: Im Auftrag an einen Fix-Subagenten stand „(geprüft: Datei gelesen)" – gelesen waren nur
das Testinventar und ein Diff-Ausschnitt, die Aussage war falsch. Der Hook verlangt bei jedem
Kennzeichen eine nennbare Stelle und sucht sie seit dem letzten Compact im Verlauf.

Der Verlauf steht als Fixture in Bestandsform: Records vom Typ `assistant` mit `tool_use`-Blöcken,
der Compact als `user`-Record mit `isCompactSummary`, dazu ein `api-request-blob`, der frühere
Aufrufe nur wiederholt (CGP-echtes-artefakt).
"""
import io
import json
from importlib import import_module

import pytest

hook = import_module("prozesscode.hooks.check-belege")

REPO = "/home/u/repos/mahl/"
PUT_TEST = "Server.Tests/Api/IngredientPutTests.cs"


def _aufruf(name: str, **eingabe) -> dict:
    return {"type": "assistant",
            "message": {"content": [{"type": "tool_use", "name": name, "input": eingabe}]}}


COMPACT = {"type": "user", "isCompactSummary": True,
           "message": {"content": [{"type": "text", "text": "Zusammenfassung"}]}}


def _verlauf(tmp_path, *records) -> str:
    pfad = tmp_path / "session.jsonl"
    pfad.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    return str(pfad)


def _agent(prompt: str, verlauf: str) -> dict:
    return {"tool_name": "Agent", "transcript_path": verlauf,
            "tool_input": {"subagent_type": "backend-layer-implementer", "prompt": prompt}}


def test_vages_kennzeichen_ohne_stelle_wird_abgewiesen(tmp_path):
    # Given – der Wortlaut aus LL-S153-1
    verlauf = _verlauf(tmp_path, _aufruf("Read", file_path=REPO + PUT_TEST))
    prompt = "Der PUT-Test prüft ebenfalls nur DB-Zustand (geprüft: Datei gelesen)."
    # When
    grund = hook.grund(_agent(prompt, verlauf))
    # Then
    assert grund == hook.MELDUNG.format(
        befunde=hook.BEFUND.format(kennzeichen="Datei gelesen", grund=hook.VAGE))


@pytest.mark.parametrize("kennzeichen", [
    "Code gelesen", "gelesen", "Zeilen 34–37", "Datei gelesen, Z. 49–55",
    "Lesen des Codes in dieser Session", "Abschnitt gelesen",
])
def test_weitere_vage_formen(tmp_path, kennzeichen):
    grund = hook.grund(_agent(f"Aussage (geprüft: {kennzeichen}).", _verlauf(tmp_path)))
    assert grund is not None and hook.VAGE in grund


@pytest.mark.parametrize("aufruf", [
    _aufruf("Read", file_path=REPO + PUT_TEST),
    _aufruf("Bash", command=f"sed -n '40,60p' {PUT_TEST}"),
    _aufruf("Bash", command=f"grep -n GET {PUT_TEST}"),
    _aufruf("Edit", file_path=REPO + PUT_TEST, old_string="a", new_string="b"),
    _aufruf("Write", file_path=REPO + PUT_TEST, content="x"),
])
def test_gelesene_datei_gilt_als_beleg(tmp_path, aufruf):
    # Given – ein erfolgreicher Aufruf mit Ergebnis, danach noch ein weiterer Record
    aufruf["message"]["content"][0]["id"] = "toolu_ok"
    ergebnis = {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": "toolu_ok", "content": "Inhalt"}]}}
    verlauf = _verlauf(tmp_path, COMPACT, aufruf, ergebnis, _aufruf("Bash", command="ls"))
    # Then
    assert hook.grund(_agent(f"Aussage (geprüft: {PUT_TEST}, Z. 41).", verlauf)) is None


def test_ohne_compact_zaehlt_der_ganze_verlauf(tmp_path):
    verlauf = _verlauf(tmp_path, _aufruf("Read", file_path=REPO + PUT_TEST),
                       _aufruf("Bash", command="ls"))
    assert hook.grund(_agent(f"Aussage (geprüft: {PUT_TEST}).", verlauf)) is None


def test_ein_pfad_im_ausgefuehrten_inventarbefehl_ist_nicht_gelesen(tmp_path):
    befehl = f"python3 -m prozesscode.test-inventory {PUT_TEST}"
    verlauf = _verlauf(tmp_path, _aufruf("Bash", command=befehl))
    grund = hook.grund(_agent(f"Aussage (geprüft: `{befehl}`).", verlauf))
    assert grund is not None and hook.NICHT_GELESEN.format(stelle=PUT_TEST) in grund


def test_der_dateiname_allein_genuegt_als_stelle(tmp_path):
    verlauf = _verlauf(tmp_path, _aufruf("Read", file_path=REPO + PUT_TEST))
    assert hook.grund(_agent("Aussage (geprüft: IngredientPutTests.cs).", verlauf)) is None


@pytest.mark.parametrize("aufruf", [
    _aufruf("Bash", command=f"python3 -m prozesscode.test-inventory {PUT_TEST}"),
    _aufruf("Bash", command=f"git diff --stat {PUT_TEST}"),
    _aufruf("Read", file_path=REPO + "Server.Tests/Api/IngredientDeleteTests.cs"),
])
def test_inventar_diffstatistik_oder_andere_datei_belegen_nichts(tmp_path, aufruf):
    # Given – Inventar und Diff-Statistik nennen den Pfad, zeigen aber nicht die Zeilen
    verlauf = _verlauf(tmp_path, aufruf)
    # When
    grund = hook.grund(_agent(f"Aussage (geprüft: {PUT_TEST}).", verlauf))
    # Then
    assert grund == hook.MELDUNG.format(befunde=hook.BEFUND.format(
        kennzeichen=PUT_TEST, grund=hook.NICHT_GELESEN.format(stelle=PUT_TEST)))


def test_vor_dem_letzten_compact_gelesen_zaehlt_nicht(tmp_path):
    verlauf = _verlauf(tmp_path, _aufruf("Read", file_path=REPO + PUT_TEST), COMPACT)
    grund = hook.grund(_agent(f"Aussage (geprüft: {PUT_TEST}).", verlauf))
    assert grund is not None and hook.NICHT_GELESEN.format(stelle=PUT_TEST) in grund


def test_wiederholung_im_api_request_blob_zaehlt_nicht(tmp_path):
    """Seit 2.1.300 wiederholen `api-request-blob`-Einträge frühere Nachrichten – auch solche
    von vor dem Compact. Nur `assistant`-Records sind eigene Aufrufe."""
    kopie = dict(_aufruf("Read", file_path=REPO + PUT_TEST), type="api-request-blob")
    verlauf = _verlauf(tmp_path, COMPACT, kopie)
    assert hook.grund(_agent(f"Aussage (geprüft: {PUT_TEST}).", verlauf)) is not None


def test_abgelehnter_oder_gescheiterter_aufruf_belegt_nichts(tmp_path):
    """Gegenprobe am echten Verlauf (S155): Ein vom Bash-Hook abgelehnter Befehl steht als
    `tool_use` im Log – gelaufen ist er nicht. Erkennbar am `tool_result` mit `is_error`."""
    lesen = _aufruf("Bash", command=f"sed -n '1,9p' {PUT_TEST}")
    lesen["message"]["content"][0]["id"] = "toolu_1"
    abgelehnt = {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": "toolu_1", "is_error": True, "content": "Abgelehnt"}]}}
    verlauf = _verlauf(tmp_path, lesen, abgelehnt)
    assert hook.grund(_agent(f"Aussage (geprüft: {PUT_TEST}).", verlauf)) is not None


def test_befehl_in_backticks_muss_im_verlauf_stehen(tmp_path):
    lauf = _aufruf("Bash", command="python3 -m prozesscode.decisions get ADR-S135-4")
    prompt = "Die ADR sagt X (geprüft: `decisions get ADR-S135-4`)."
    assert hook.grund(_agent(prompt, _verlauf(tmp_path, lauf))) is None
    nur_gelesen = _aufruf("Read", file_path=REPO + "docs/history/adr.md")
    grund = hook.grund(_agent(prompt, _verlauf(tmp_path, nur_gelesen)))
    assert grund == hook.MELDUNG.format(befunde=hook.BEFUND.format(
        kennzeichen="`decisions get ADR-S135-4`",
        grund=hook.NICHT_AUSGEFUEHRT.format(stelle="decisions get ADR-S135-4")))


def test_adr_ohne_backticks_braucht_ihren_abruf(tmp_path):
    prompt = "Die ADR sagt X (geprüft: ADR-S135-4)."
    abruf = _aufruf("Bash", command="python3 -m prozesscode.decisions get ADR-S135-4")
    assert hook.grund(_agent(prompt, _verlauf(tmp_path, abruf))) is None
    grund = hook.grund(_agent(prompt, _verlauf(tmp_path)))
    assert grund is not None and hook.NICHT_ABGERUFEN.format(stelle="ADR-S135-4") in grund


@pytest.mark.parametrize("prompt", [
    "Aussage (geprüft: dein Hinweis).",
    "Aussage (geprüft: vitest-Lauf dieses Laufs).",
    "Aussage (geprüft: E2E-Snapshot, `alertdialog „Eingaben verwerfen?“` offen).",
    "Aussage (ungeprüft).",
    "Aussage ohne Kennzeichen.",
])
def test_nicht_pruefbare_oder_fehlende_kennzeichen_passieren(tmp_path, prompt):
    assert hook.grund(_agent(prompt, _verlauf(tmp_path))) is None


def test_klammern_im_kennzeichen_beenden_es_nicht(tmp_path):
    # Given – ein belegtes Kennzeichen mit Klammern, dahinter ein vages
    prompt = "A (geprüft: `grep -n 'f(x)' Server/A.cs`, danach weiter). B (geprüft: gelesen)."
    lauf = _aufruf("Bash", command="grep -n 'f(x)' Server/A.cs")
    # When
    grund = hook.grund(_agent(prompt, _verlauf(tmp_path, lauf)))
    # Then – nur das zweite meldet sich; das erste endet an seiner eigenen Klammer
    assert grund == hook.MELDUNG.format(
        befunde=hook.BEFUND.format(kennzeichen="gelesen", grund=hook.VAGE))
    # Gegenprobe – ohne den grep im Verlauf meldet sich auch das erste, samt Befehl in Klammern
    ohne = hook.grund(_agent(prompt, _verlauf(tmp_path)))
    assert hook.NICHT_AUSGEFUEHRT.format(stelle="grep -n 'f(x)' Server/A.cs") in ohne


def test_jedes_kennzeichen_wird_geprueft_und_jeder_befund_genannt(tmp_path):
    # Given – belegt, vage, belegt, vage
    verlauf = _verlauf(tmp_path, _aufruf("Read", file_path=REPO + PUT_TEST))
    prompt = (f"A (geprüft: {PUT_TEST}). B (geprüft: Code). "
              f"C (geprüft: {PUT_TEST}). D (geprüft: Datei gelesen).")
    # When
    grund = hook.grund(_agent(prompt, verlauf))
    # Then
    assert grund == hook.MELDUNG.format(befunde="\n".join([
        hook.BEFUND.format(kennzeichen="Code", grund=hook.VAGE),
        hook.BEFUND.format(kennzeichen="Datei gelesen", grund=hook.VAGE)]))


def test_nicht_geschlossenes_kennzeichen_reicht_bis_zum_textende(tmp_path):
    grund = hook.grund(_agent("Aussage (geprüft: Datei gelesen", _verlauf(tmp_path)))
    assert grund == hook.MELDUNG.format(
        befunde=hook.BEFUND.format(kennzeichen="Datei gelesen", grund=hook.VAGE))


@pytest.mark.parametrize("nachricht", [
    "Weiter (geprüft: Datei gelesen).",
    {"type": "text", "text": "Weiter (geprüft: Datei gelesen)."},
])
def test_sendmessage_wird_ebenso_geprueft(tmp_path, nachricht):
    """Auch eine strukturierte Nachricht – als Text ohne \\u-Escapes, sonst fände sich „geprüft"
    darin nicht."""
    daten = {"tool_name": "SendMessage", "transcript_path": _verlauf(tmp_path),
             "tool_input": {"to": "x", "message": nachricht}}
    assert hook.grund(daten) == hook.MELDUNG.format(
        befunde=hook.BEFUND.format(kennzeichen="Datei gelesen", grund=hook.VAGE))


def test_andere_werkzeuge_und_fehlender_verlauf_passieren(tmp_path):
    assert hook.grund({"tool_name": "Bash", "tool_input": {"command": "(geprüft: gelesen)"}}) is None
    ohne = {"tool_name": "Agent", "transcript_path": str(tmp_path / "fehlt.jsonl"),
            "tool_input": {"prompt": f"(geprüft: {PUT_TEST})"}}
    assert hook.grund(ohne) is None
    ohne_feld = {"tool_name": "Agent", "tool_input": {"prompt": f"(geprüft: {PUT_TEST})"}}
    assert hook.grund(ohne_feld) is None


@pytest.mark.aufrufpfad("check-belege")
def test_main_gibt_ein_deny_aus(tmp_path, monkeypatch, capsys):
    daten = _agent("Aussage (geprüft: Datei gelesen).", _verlauf(tmp_path))
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(daten)))
    protokoll = []
    monkeypatch.setattr(hook.guard_log, "protokolliere", protokoll.append)
    with pytest.raises(SystemExit) as ende:
        hook.main()
    ausgabe = json.loads(capsys.readouterr().out)["hookSpecificOutput"]
    assert ende.value.code == 0
    assert protokoll == ["check-belege"]
    assert ausgabe == {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                       "permissionDecisionReason": hook.grund(daten)}


def test_main_laesst_bei_unlesbarer_eingabe_durch(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO("kein json"))
    with pytest.raises(SystemExit) as ende:
        hook.main()
    ausgabe = capsys.readouterr()
    assert ende.value.code == 0
    assert ausgabe.out == ""
    assert ausgabe.err.startswith("check-belege: übersprungen (JSONDecodeError")


def test_main_ohne_befund_gibt_nichts_aus(tmp_path, monkeypatch, capsys):
    daten = _agent("Aussage (ungeprüft).", _verlauf(tmp_path))
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(daten)))
    with pytest.raises(SystemExit) as ende:
        hook.main()
    assert ende.value.code == 0
    assert capsys.readouterr().out == ""
