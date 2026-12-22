#!/usr/bin/env python3
"""Volltext eines Eintrags für die Anzeige: Tracker-Eintrag, User Story oder Doku-Abschnitt.

Warum: Ein Mod zeigt nach dem Klick auf eine ID oder einen Doku-Verweis den ganzen Text im
Seitenbereich. Er soll weder die Fundorte kennen noch die Titel selbst ergänzen – beides steht
hier an einer Stelle: Einträge holt das Werkzeug des jeweiligen Trackers, die Titel ergänzt
`tracker_titel.anreichern`, derselbe Code wie im Anzeige-Hook `zeige-tracker-titel`.

Für den User, nicht für den Agenten: Die Vorprägung einer Beobachtung kommt mit, und jede ID
trägt ihren Titel. Der Agent nimmt `obs get`, `cm get`, `doc get` usw.

Beispiele:
  python3 -m prozesscode.eintrag-anzeige CM-S116-1
  python3 -m prozesscode.eintrag-anzeige US-303
  python3 -m prozesscode.eintrag-anzeige KPI-kommunikation
"""
import argparse
import re
import subprocess
import sys

from . import anchors, doc
from ._cli import Parser
from .tracker_titel import ID_RE, ROOT, anreichern, titel_index

ABRUF = {
    "OBS": ("obs", "get", "--vorprägung"),
    "LL": ("lessons", "get"),
    "CM": ("cm", "get"),
    "TD": ("td", "get"),
    "OQ": ("oq", "get"),
    "ADR": ("decisions", "get"),
}
STORIES = "docs/stories/szenario_*.md"
HILFE_ZIEL = "Tracker-ID, Story-ID (US-303) oder Doku-Anker (KPI-kommunikation)"
UNBEKANNT = ("{ziel} gibt es nicht. Einträge zeigt `list` des jeweiligen Trackers (python3 -m "
             "prozesscode.tracker), Anker zeigt python3 -m prozesscode.anchors list.")

_ANKER_ZEILE = re.compile(r'^<a id="[^"]*"></a>\n?', re.M)


def story_block(text: str, story: str) -> str | None:
    """Die Story samt eingerückten Unterpunkten – bis zur nächsten Zeile ohne Einrückung."""
    m = re.search(rf"^\* +\*\*{re.escape(story)} \(.*(?:\n(?:[ \t].*)?)*", text, re.M)
    return m.group(0).rstrip() if m else None


def _story(story: str) -> str | None:
    texte = (p.read_text(encoding="utf-8") for p in sorted(ROOT.glob(STORIES)))  # pragma: no mutate – UTF-8 ist auch die Vorgabe, äquivalent
    return next((b for t in texte if (b := story_block(t, story))), None)


def _tracker(eid: str) -> str | None:
    modul, *argumente = ABRUF[eid.split("-")[0]]
    lauf = subprocess.run([sys.executable, "-m", f"prozesscode.{modul}", *argumente, eid],
                          cwd=ROOT, capture_output=True, text=True)
    return lauf.stdout if lauf.returncode == 0 else None


def _abschnitt(anker: str) -> str | None:
    bestand = anchors.lies_bestand()
    dateien = anchors.index(bestand).get(anker)
    if not dateien:
        return None
    text = _ANKER_ZEILE.sub("", doc.abschnitt(anker, bestand[dateien[0]]))
    return f"`{dateien[0]}`\n\n{text}"


def volltext(ziel: str) -> str | None:
    """Der Text zu einer ID oder einem Anker, noch ohne ergänzte Titel; `None`, wenn es ihn nicht gibt."""
    if not ID_RE.fullmatch(ziel):
        return _abschnitt(ziel)
    return _story(ziel) if ziel.startswith("US-") else _tracker(ziel)


def main() -> int:
    parser = Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("ziel", help=HILFE_ZIEL)
    ziel = parser.parse_args().ziel
    text = volltext(ziel)
    if text is None:
        print(UNBEKANNT.format(ziel=ziel), file=sys.stderr)
        return 1
    print(anreichern(text.strip(), titel_index(), None)[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
