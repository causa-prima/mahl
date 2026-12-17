#!/usr/bin/env python3
"""Maßnahmen (Countermeasures) einzeln abrufen und auflisten – lesen statt Volldatei.

Warum (OBS-S136-2): `countermeasures.md` ist mit rund 150 KB größer als die Read-Grenze; ein
Read zeigt nur den Anfang, und die Retro sah so im Maßnahmen-Review keinen BEWÄHRT-Eintrag.
Alle anderen Tracker haben ein Werkzeug mit `list`/`get` (`python3 -m prozesscode.tracker`) –
die Maßnahmen hatten nur einen grep-Sonderweg in closing-session.

**Nur lesend.** Maßnahmen entstehen und ändern sich in der Retro per Edit; ein Schreibweg
käme mit eigenem Format-Risiko und hat bisher keinen Bedarf.

Der Status wird tolerant gelesen (jeder Wert, auch OBSOLET); `retro_report.py` liest die
Maßnahmen über `eintraege`.

Beispiele:
  python3 -m prozesscode.cm list
  python3 -m prozesscode.cm list --status AKTIV
  python3 -m prozesscode.cm get CM-S102-3
"""
import argparse
import re
import sys
from pathlib import Path

from . import lessons_entry
from ._cli import Parser
from ._util import REPO_ROOT

CM_FILE = "docs/kaizen/countermeasures.md"
OBS_DATEIEN = ("docs/kaizen/observations.md", "docs/kaizen/archive/observations_archive.md")
RUECKFAELLE_KOPF = "\n\nRückfälle im Einzelnen:\n"

# Das Feld nennt Rückfälle als IDs; ein selbst gefangener ohne Eintrag steht als Kurzsatz daneben
# und braucht keine Auflösung – er steht ja schon im Feld (process.md, Erfassungsgrenze).
_RUECKFAELLE = re.compile(r"^\*\*Rückfälle:\*\*(.*)$", re.M)
_RUECKFALL_ID = re.compile(r"\b(?:LL|OBS)-S\d+-\d+\b")
_LL_TITEL = re.compile(r"\*\*(?:\[[^\]]+\] )*LL-S\d+-\d+ – (.+?)\*\*")
_LL_FELDER = ("Stufe", "Fehlgriff", "Ursache")
# Die Ursache endet vor dem Beleg in Klammern; ihr Anker gehört dazu.
_OHNE_BELEG = re.compile(r"\s*\((?:geprüft|ungeprüft)\b.*$")

# Ein Eintrag endet vor der nächsten Überschrift jeder Ebene – auch vor dem nächsten
# Status-Abschnitt (`## Bewährte Maßnahmen`), der sonst am letzten Eintrag davor hinge.
_UEBERSCHRIFT = re.compile(r"^#{1,6}\s", re.M)
_KOPF = re.compile(r"^###\s+(?P<id>CM-S\d+-\d+)\s+[–\-]\s+(?P<titel>.+?)\s*$", re.M)
_STATUS = re.compile(r"\*\*Status:\*\*\s*([^|*\n]+?)\s*\|")

_UNBEKANNT = "{cm_id} gibt es nicht. Vorhandene Maßnahmen: python3 -m prozesscode.cm list"
_KEINE = "Keine Maßnahme mit Status {status}."


def cm_path() -> Path:
    return REPO_ROOT / CM_FILE


def eintraege(text: str) -> list[tuple[str, str, str, str]]:
    """(ID, Titel, Status, Volltext) je Maßnahme, in Dateireihenfolge."""
    ergebnis = []
    for kopf in _KOPF.finditer(text):
        naechste = _UEBERSCHRIFT.search(text, kopf.end())
        block = text[kopf.start():naechste.start() if naechste else len(text)].rstrip()
        status = _STATUS.search(block)
        ergebnis.append((kopf.group("id"), kopf.group("titel").strip(),
                         status.group(1) if status else "?", block))
    return ergebnis


def _lesson_zeile(rid: str, eintrag: str) -> str:
    titel = _LL_TITEL.search(eintrag)
    teile = [f"{rid} – {titel.group(1) if titel else '?'}"]
    for name in _LL_FELDER:
        if (wert := re.search(rf"^  {name}: (.+?)[ \t]*$", eintrag, re.M)) is not None:
            teile.append(_OHNE_BELEG.sub("", wert.group(1)))
    return " · ".join(teile)


def _obs_zeile(rid: str, text: str) -> str | None:
    kopf = re.search(rf"^## {re.escape(rid)} – (.+?)[ \t]*$", text, re.M)
    if kopf is None:
        return None
    status = re.search(r"^- Status: (.+?)[ \t]*$", text[kopf.end():], re.M)
    return f"{rid} – {kopf.group(1)}" + (f" · {status.group(1)}" if status else "")


def rueckfall_zeilen(block: str, ll_texte: list[str], obs_texte: list[str]) -> list[str]:
    """Je Rückfall-ID im Feld `Rückfälle:` eine Zeile aus ihrem Eintrag.

    Der Fall steht in der Lesson bzw. Beobachtung, nicht an der Maßnahme – sonst wuchs die
    Maßnahme zum Changelog. Eine Lesson im alten Format (vor S156) trägt nur den Titel.
    """
    feld = _RUECKFAELLE.search(block)
    zeilen = []
    for rid in _RUECKFALL_ID.findall(feld.group(1)) if feld else []:
        if rid.startswith("LL-"):
            eintrag = next((e for t in ll_texte if (e := lessons_entry.get(t, rid))), None)
            zeile = _lesson_zeile(rid, eintrag) if eintrag else None
        else:
            zeile = next((z for t in obs_texte if (z := _obs_zeile(rid, t))), None)
        zeilen.append(f"- {zeile or f'{rid} – nicht gefunden'}")
    return zeilen


def cmd_list(args) -> int:
    alle = eintraege(cm_path().read_text(encoding="utf-8"))
    gewaehlt = [e for e in alle
                if args.status is None or e[2].upper() == args.status.upper()]
    if not gewaehlt:
        print(_KEINE.format(status=args.status), file=sys.stderr)
        return 1
    for cm_id, titel, status, _block in gewaehlt:
        # Breite für den längsten Status, den die Retro vergibt („IN UMSETZUNG").
        print(f"{cm_id:<11} {status:<12} {titel}")
    return 0


def cmd_get(args) -> int:
    for cm_id, _titel, _status, block in eintraege(cm_path().read_text(encoding="utf-8")):
        if cm_id == args.id:
            ll_texte = [p.read_text(encoding="utf-8")
                        for p in (lessons_entry.ll_path(REPO_ROOT),
                                  *lessons_entry.archiv_pfade(REPO_ROOT))]
            obs_texte = [(REPO_ROOT / d).read_text(encoding="utf-8") for d in OBS_DATEIEN
                         if (REPO_ROOT / d).is_file()]
            zeilen = rueckfall_zeilen(block, ll_texte, obs_texte)
            print(block + (RUECKFAELLE_KOPF + "\n".join(zeilen) if zeilen else ""))
            return 0
    print(_UNBEKANNT.format(cm_id=args.id), file=sys.stderr)
    return 1


def main() -> int:
    parser = Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="befehl", required=True)
    p_list = sub.add_parser("list", help="Alle Maßnahmen: ID, Status, Titel")
    p_list.add_argument("--status", help="nur diesen Status (AKTIV, BEWÄHRT, …)")
    p_list.set_defaults(fn=cmd_list)
    p_get = sub.add_parser("get", help="Eine Maßnahme im Volltext")
    p_get.add_argument("id", help="z.B. CM-S102-3")
    p_get.set_defaults(fn=cmd_get)
    args = parser.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
