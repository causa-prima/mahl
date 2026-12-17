"""Tests für hooks/stelle-pflichtlektuere-zu.py – Pflichtlektüre im Auftrag zustellen, bevor ein
Subagent startet.

Geprüft wird gegen die echten Quellen (CGP-echtes-artefakt): eine echte ADR, ein echter Anker,
eine echte Datei. Ob ein Stück vollständig ankommt, entscheidet der Bestand, nicht eine Fixture.
"""
import io
import json
import sys
from importlib import import_module
from pathlib import Path

import pytest

hook = import_module("prozesscode.hooks.stelle-pflichtlektuere-zu")
decisions = import_module("prozesscode.decisions")
doc = import_module("prozesscode.doc")
anchors = import_module("prozesscode.anchors")

ROOT = Path(__file__).resolve().parent.parent
ADR = "ADR-S041-1"
ANKER = "KPI-kommunikation"
DATEI = "docs/reference/glossary.md"


def _agent(prompt: str, typ: str = "general-purpose") -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "Agent",
            "tool_input": {"description": "Probe", "prompt": prompt, "subagent_type": typ}}


def _aufruf(monkeypatch, capsys, eingabe: str) -> dict | None:
    """Wie Claude Code den Hook startet: Ereignis-JSON auf stdin, Antwort auf stdout."""
    monkeypatch.setattr(sys, "stdin", io.StringIO(eingabe))
    with pytest.raises(SystemExit) as ende:
        hook.main()
    assert ende.value.code == 0
    out = capsys.readouterr().out
    return json.loads(out)["hookSpecificOutput"] if out.strip() else None


def _zugestellt(monkeypatch, capsys, daten: dict) -> str:
    antwort = _aufruf(monkeypatch, capsys, json.dumps(daten))
    assert antwort["hookEventName"] == "PreToolUse"
    assert antwort["permissionDecision"] == "allow"
    return antwort["updatedInput"]["prompt"]


def _verweigert(monkeypatch, capsys, eingabe: str) -> str:
    antwort = _aufruf(monkeypatch, capsys, eingabe)
    assert antwort["permissionDecision"] == "deny"
    assert "updatedInput" not in antwort
    return antwort["permissionDecisionReason"]


def _adr_text(adr_id: str) -> str:
    eintraege = decisions.parse_entries(decisions.ADR_FILE.read_text(encoding="utf-8"))
    return decisions.find_entry(eintraege, adr_id)["body"]


def _abschnitt(anker: str) -> str:
    bestand = anchors.lies_bestand()
    return doc.abschnitt(anker, bestand[anchors.index(bestand)[anker][0]])


def _datei(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


# --- Ohne Pflichtlektüre bleibt der Hook stumm -------------------------------

@pytest.mark.aufrufpfad("stelle-pflichtlektuere-zu")
def test_ohne_marker_und_ohne_feste_lektuere_antwortet_er_nicht(monkeypatch, capsys):
    assert _aufruf(monkeypatch, capsys, json.dumps(_agent("Such mir X."))) is None


def test_ein_anderes_werkzeug_beruehrt_er_nicht(monkeypatch, capsys):
    daten = {"tool_name": "Bash", "tool_input": {"command": f"echo 'Pflichtlektüre: {ADR}'"}}
    assert _aufruf(monkeypatch, capsys, json.dumps(daten)) is None


# --- Zustellen ---------------------------------------------------------------

@pytest.mark.aufrufpfad("stelle-pflichtlektuere-zu")
def test_der_auftrag_bleibt_vorn_und_die_uebrigen_felder_bleiben_erhalten(monkeypatch, capsys):
    daten = _agent(f"Prüfe den Diff.\nPflichtlektüre: {ADR}\n", typ="code-quality-auditor")
    antwort = _aufruf(monkeypatch, capsys, json.dumps(daten))
    neu = antwort["updatedInput"]
    assert neu["prompt"].startswith(daten["tool_input"]["prompt"])
    assert {k: v for k, v in neu.items() if k != "prompt"} == {
        "description": "Probe", "subagent_type": "code-quality-auditor"}


@pytest.mark.parametrize(("kennung", "quelle"), [
    (ADR, lambda: _adr_text(ADR)),
    (ANKER, lambda: _abschnitt(ANKER)),
    (DATEI, lambda: _datei(DATEI)),
])
def test_jede_art_kommt_vollstaendig_mit_kopfzeile_an(monkeypatch, capsys, kennung, quelle):
    prompt = _zugestellt(monkeypatch, capsys, _agent(f"Auftrag.\nPflichtlektüre: {kennung}"))
    assert f"--- {kennung} ---" in prompt
    assert quelle().strip() in prompt


def test_mehrere_kennungen_kommen_in_der_genannten_reihenfolge(monkeypatch, capsys):
    prompt = _zugestellt(monkeypatch, capsys,
                         _agent(f"Auftrag.\nPflichtlektüre: {DATEI}, {ADR},{ANKER}"))
    stellen = [prompt.index(f"--- {k} ---") for k in (DATEI, ADR, ANKER)]
    assert stellen == sorted(stellen)


def test_der_anhang_hat_kopf_und_je_stueck_eine_kopfzeile(monkeypatch, capsys):
    auftrag = f"Auftrag.\nPflichtlektüre: {ANKER}, {DATEI}"
    prompt = _zugestellt(monkeypatch, capsys, _agent(auftrag))
    assert prompt == (
        f"{auftrag}\n\n"
        f"{hook.KOPF.format(kennungen=f'{ANKER}, {DATEI}')}\n\n"
        f"--- {ANKER} ---\n{_abschnitt(ANKER).strip()}\n\n"
        f"--- {DATEI} ---\n{_datei(DATEI).strip()}\n")


def test_mehrere_marker_zeilen_werden_zusammengefuehrt(monkeypatch, capsys):
    prompt = _zugestellt(monkeypatch, capsys,
                         _agent(f"Pflichtlektüre: {ADR}\nAuftrag.\nPflichtlektüre: {ANKER}"))
    assert f"--- {ADR} ---" in prompt and f"--- {ANKER} ---" in prompt


def test_eine_nicht_mehr_gueltige_adr_kommt_mit_warnung(monkeypatch, capsys):
    monkeypatch.setattr(hook, "_adrs", lambda: [
        {"id": "ADR-S001-1-SUP", "status": "Superseded", "body": "Alter Text"}])
    prompt = _zugestellt(monkeypatch, capsys, _agent("Auftrag.\nPflichtlektüre: ADR-S001-1"))
    assert prompt.endswith(
        "--- ADR-S001-1 ---\n"
        "⚠ ADR-S001-1 ist Superseded – prüfen, ob diese Entscheidung noch gilt.\nAlter Text\n")


def test_eine_gueltige_adr_kommt_ohne_warnung(monkeypatch, capsys):
    prompt = _zugestellt(monkeypatch, capsys, _agent(f"Auftrag.\nPflichtlektüre: {ADR}"))
    assert prompt.endswith(f"--- {ADR} ---\n{_adr_text(ADR).strip()}\n")


def test_ein_auftrag_ohne_text_bekommt_nur_die_feste_lektuere(monkeypatch, capsys):
    daten = _agent("", typ="security-auditor")
    del daten["tool_input"]["prompt"]
    prompt = _zugestellt(monkeypatch, capsys, daten)
    assert prompt.startswith("\n\n" + hook.KOPF.format(kennungen="ARC-auth, NFR-security"))


def test_eine_doppelt_genannte_kennung_kommt_einmal(monkeypatch, capsys):
    prompt = _zugestellt(monkeypatch, capsys,
                         _agent(f"Auftrag.\nPflichtlektüre: {ADR}, {ADR.lower()}"))
    assert prompt.count(_adr_text(ADR).strip()) == 1


@pytest.mark.parametrize("typ", ["backend-layer-implementer", "frontend-layer-implementer"])
def test_feste_lektuere_je_typ_kommt_ohne_marker(monkeypatch, capsys, typ):
    prompt = _zugestellt(monkeypatch, capsys, _agent("Implementiere die Schicht.", typ=typ))
    for rel in ("docs/guidelines/coding-guideline-general.md", DATEI):
        assert _datei(rel).strip() in prompt


@pytest.mark.parametrize("typ", sorted(hook.FEST))
def test_jede_feste_kennung_ist_im_bestand_aufloesbar(typ):
    # Fail-closed: Ein umbenannter Anker sperrte sonst jeden Start dieses Typs.
    _, fehlend = hook._aufloesen(list(hook.FEST[typ]))
    assert fehlend == []


def test_jede_agent_definition_steht_in_fest():
    # Beide Richtungen: ein Eintrag ohne Agent ist toter Code, ein Agent ohne Eintrag bekäme
    # seine feste Lektüre still nicht.
    agenten = {p.stem for p in (ROOT / ".claude" / "agents").glob("*.md")}
    assert set(hook.FEST) == agenten


def test_eine_unaufloesbare_feste_kennung_nennt_den_richtigen_ausweg(monkeypatch, capsys):
    monkeypatch.setitem(hook.FEST, "security-auditor", ("ARC-auth", "ARC-umbenannt"))
    grund = _verweigert(monkeypatch, capsys, json.dumps(
        _agent("Auftrag.\nPflichtlektüre: gibts-nicht", typ="security-auditor")))
    assert grund == hook.UNBEKANNT_FEST.format(liste="  - ARC-umbenannt")


def test_feste_und_genannte_lektuere_werden_zusammengefuehrt(monkeypatch, capsys):
    prompt = _zugestellt(monkeypatch, capsys, _agent(
        f"Auftrag.\nPflichtlektüre: {DATEI}, {ADR}", typ="backend-layer-implementer"))
    assert prompt.count(f"--- {DATEI} ---") == 1
    assert f"--- {ADR} ---" in prompt


# --- Nicht zustellbar → der Agent startet nicht -------------------------------

def test_eine_unbekannte_kennung_verweigert_den_start(monkeypatch, capsys):
    grund = _verweigert(monkeypatch, capsys,
                        json.dumps(_agent(f"Auftrag.\nPflichtlektüre: {ADR}, ADR-S999-99, gibts-nicht")))
    # Nur die unauflösbaren stehen im Befund, je eine Zeile.
    assert grund == hook.UNBEKANNT.format(liste="  - ADR-S999-99\n  - gibts-nicht")


def test_eine_datei_ausserhalb_des_doku_bestands_wird_nicht_zugestellt(monkeypatch, capsys):
    grund = _verweigert(monkeypatch, capsys, json.dumps(_agent("Auftrag.\nPflichtlektüre: .env")))
    assert ".env" in grund


def test_ein_leerer_marker_verweigert_den_start(monkeypatch, capsys):
    grund = _verweigert(monkeypatch, capsys, json.dumps(_agent("Auftrag.\nPflichtlektüre: ")))
    assert grund == hook.LEER


def test_ein_marker_nur_aus_kommas_verweigert_den_start(monkeypatch, capsys):
    grund = _verweigert(monkeypatch, capsys, json.dumps(_agent("Auftrag.\nPflichtlektüre: , ,")))
    assert grund == hook.LEER


def test_ein_fehler_beim_aufloesen_verweigert_den_start(monkeypatch, capsys):
    def kaputt(*_):
        raise OSError("adr.md weg")
    monkeypatch.setattr(hook, "_adrs", kaputt)
    grund = _verweigert(monkeypatch, capsys, json.dumps(_agent(f"Auftrag.\nPflichtlektüre: {ADR}")))
    assert "OSError: adr.md weg" in grund


def test_eine_unlesbare_eingabe_verweigert_den_start(monkeypatch, capsys):
    grund = _verweigert(monkeypatch, capsys, "{kein json")
    assert grund.startswith(hook.FEHLER.split("{", 1)[0])
