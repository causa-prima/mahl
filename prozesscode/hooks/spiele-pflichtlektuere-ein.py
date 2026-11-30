#!/usr/bin/env python3
"""Spielt beim Start eines Layer-Implementers die allgemeine Guideline und das Glossar ein.

Schutzziel: Jeder Layer-Implementer hat die allgemeine Coding-Guideline und das Glossar im
Kontext, ohne sie lesen zu müssen – die Lese-Anweisung im Agent-Prompt befolgte 1 von 33 Läufen
(gemessen S154), Verstöße fanden erst die Reviews. Ein Angebot, keine Sperre: Ob der
Agent die Regeln anwendet, prüft weiter das Review; der Hook nimmt nur das Nicht-Lesen weg.

Ereignis **SubagentStart**, ohne Matcher registriert – welche Agenten etwas bekommen, steht
allein in `EMPFAENGER`. Claude Code tauscht eine Hook-Ausgabe über `CAP` still gegen eine
Vorschau (`_injektion.py`), und der Text ist größer. Deshalb verteilt der Hook die Abschnitte
(Überschriften zweiter Ebene) beider Dateien der Reihe nach auf Teile von höchstens `BUDGET`;
je Teil ist ein Command mit `--teil N` registriert. Wächst der Text über `TEILE` Teile, meldet
es der letzte registrierte Teil in seinem Kopf, der die Vorschau übersteht.

Ohne Hook-Eingabe (Aufruf von Hand) gibt er den Teil als Text aus – der Nachladeweg, den der
Kopf jedes Teils nennt. **Fail-open:** Fehlt eine Quelle, sagt Teil 1, was selbst zu lesen ist.
"""
import json
import re
import sys
from pathlib import Path

from .._cli import Parser
from .._injektion import CAP, u16

ROOT = Path(__file__).resolve().parent.parent.parent
QUELLEN = ("docs/guidelines/coding-guideline-general.md", "docs/reference/glossary.md")
EMPFAENGER = frozenset({"backend-layer-implementer", "frontend-layer-implementer"})
# Registrierte Teile in .claude/settings.json – beide Stellen ändern sich nur gemeinsam
# (test_jeder_teil_ist_in_den_settings_registriert). Der heutige Text braucht drei Teile; der
# vierte ist Luft für Wachstum.
TEILE = 4
# Unter CAP, weil der Kopf und die JSON-Hülle dazukommen.
BUDGET = 9_000

_ABSCHNITT = re.compile(r'^(?=<a id="[^"]+"></a>\n## )', re.MULTILINE)
_BEFEHL = "python3 -m prozesscode.hooks.spiele-pflichtlektuere-ein --teil {nummer}"
_KOPF = "=== Pflichtlektüre {nummer}/{gesamt} – vom Hook eingespielt, nicht erneut lesen ==="
_HINWEIS = ("(Die Teile treffen in beliebiger Reihenfolge ein. Fehlt hier Text oder siehst du "
            "nur eine „saved to\"-Vorschau: {befehl})")
_UEBERLAUF = ("!!! Die Pflichtlektüre braucht {gesamt} Teile, registriert sind {teile}: Teil "
              "{naechster} bis {gesamt} fehlt im Kontext. Von Hand nachladen: {befehl} usw. "
              "Dauerhaft: TEILE im Hook und die Einträge in .claude/settings.json erhöhen.")
_ZU_GROSS = ("!!! Dieser Teil überschreitet den Cap ({groesse} von {cap} u16) – im Kontext steht "
             "nur eine Vorschau. Von Hand nachladen: {befehl}. Dauerhaft: den zu großen "
             "Abschnitt in der Quelle teilen.")
_AUSFALL = "Pflichtlektüre nicht eingespielt ({fehler}). Bitte selbst lesen: {quellen}"
_UNLESBAR = "spiele-pflichtlektuere-ein: unlesbare Hook-Eingabe ({fehler}) – nichts eingespielt"


def _abschnitte() -> list[tuple[str, str]]:
    """(Quelle, Abschnitt) in Lesereihenfolge; ein Abschnitt endet vor dem nächsten `## `."""
    return [(quelle, stueck)
            for quelle in QUELLEN
            for stueck in _ABSCHNITT.split((ROOT / quelle).read_text(encoding="utf-8"))
            if stueck.strip()]


def _rumpf(stuecke: list[tuple[str, str]]) -> str:
    zeilen, vorige = [], None
    for quelle, stueck in stuecke:
        if quelle != vorige:
            zeilen.append(f"--- {quelle} ---")
            vorige = quelle
        zeilen.append(stueck.rstrip("\n"))
    return "\n".join(zeilen)


def verteile(stuecke: list[tuple[str, str]]) -> list[list[tuple[str, str]]]:
    """Füllt Teil um Teil bis BUDGET; ein Abschnitt wird nie zerschnitten."""
    teile: list[list[tuple[str, str]]] = [[]]
    for stueck in stuecke:
        if teile[-1] and u16(_rumpf([*teile[-1], stueck])) > BUDGET:
            teile.append([])
        teile[-1].append(stueck)
    return teile


def _text(kopfzeilen: list[str], rumpf: str) -> str:
    return "\n".join(kopfzeilen) + "\n\n" + rumpf


def rendere(nummer: int) -> str | None:
    """Text des Teils `nummer`, None wenn er leer ist."""
    teile = verteile(_abschnitte())
    if not 1 <= nummer <= len(teile):
        return None
    gesamt = len(teile)
    befehl = _BEFEHL.format(nummer=nummer)
    kopf = [_KOPF.format(nummer=nummer, gesamt=gesamt)]
    if nummer == TEILE and gesamt > TEILE:
        kopf.append(_UEBERLAUF.format(gesamt=gesamt, teile=TEILE, naechster=TEILE + 1,
                                      befehl=_BEFEHL.format(nummer=TEILE + 1)))
    kopf.append(_HINWEIS.format(befehl=befehl))
    rumpf = _rumpf(teile[nummer - 1])
    groesse = u16(_hook_ausgabe(_text(kopf, rumpf)))
    if groesse > CAP:
        kopf.insert(1, _ZU_GROSS.format(groesse=groesse, cap=CAP, befehl=befehl))
    return _text(kopf, rumpf)


def _hook_ausgabe(text: str) -> str:
    # ensure_ascii=False: Ein Umlaut als JSON-Escape kostete sechs units statt einer am Cap.
    return json.dumps({"hookSpecificOutput": {"hookEventName": "SubagentStart",
                                              "additionalContext": text}}, ensure_ascii=False)


def _sicher(nummer: int) -> str | None:
    try:
        return rendere(nummer)
    except Exception as fehler:  # noqa: BLE001 – fail-open, siehe Modul-Docstring
        if nummer != 1:
            return None
        return _AUSFALL.format(fehler=f"{type(fehler).__name__}: {fehler}",
                               quellen=", ".join(QUELLEN))


def main() -> None:
    ap = Parser(description=(__doc__ or "").partition("\n")[0])
    ap.add_argument("--teil", type=int, required=True, help="welcher Teil (1 bis TEILE)")
    nummer = ap.parse_args().teil
    eingabe = "" if sys.stdin.isatty() else sys.stdin.read()
    if not eingabe.strip():
        print(_sicher(nummer) or "")
        return
    try:
        daten = json.loads(eingabe)
    except ValueError as fehler:
        print(_UNLESBAR.format(fehler=fehler), file=sys.stderr)
        return
    if not isinstance(daten, dict) or daten.get("agent_type") not in EMPFAENGER:
        return
    text = _sicher(nummer)
    if text:
        print(_hook_ausgabe(text))


if __name__ == "__main__":
    main()
