"""Verwandte Stories vorlegen: gleiche oder umgekehrte Operation auf derselben Entität.

    python3 -m prozesscode.verwandte-stories US-303

Liest den fachlichen Index in `docs/stories/user-stories.md` (Anker UST-index-tabelle und
UST-umkehrpaare) und nennt je Zeile der Story die anderen Stories mit derselben Operation und
mit deren Umkehr, jeweils mit Titel und Stufen aus den Szenario-Dateien. Dazu die Abschnitte in
`docs/history/adr.md` und `docs/history/decisions-archive.md`, die die Story-ID nennen – dort
stehen Aufschübe, die ein Workshop sonst still umkehrt. Schritt „Verwandte Stories“ im Skill
`gherkin-workshop`; Anlass CM-S164-1.
"""
import re
import sys
from pathlib import Path

from ._cli import Parser
from ._util import REPO_ROOT
from .next_run import story_stages

INDEX = "docs/stories/user-stories.md"
STORIES = "docs/stories"
QUELLEN = ("docs/history/adr.md", "docs/history/decisions-archive.md")
ANKER_TABELLE = '<a id="UST-index-tabelle"></a>'
ANKER_UMKEHR = '<a id="UST-umkehrpaare"></a>'

KOPF = "Verwandte Stories zu {story}"
ZEILE = "\n{entitaet} · {operation}"
GLEICH = "  dieselbe Operation: {stories}"
UMKEHR = "  Umkehr „{operation}“: {stories}"
KEINE = "–"
STELLEN = "\nStellen in Entscheidungen und Archiv, die {story} nennen:"
KEINE_STELLEN = "  keine"
OHNE_TABELLE = (f"Index-Tabelle nicht gefunden: In {INDEX} fehlt der Anker UST-index-tabelle "
                f"über der Tabelle „Entität | Operation | Stories“ – wiederherstellen.")
UNBEKANNT = (f"{{story}} steht in keiner Inhaltsliste unter {STORIES}/ (Form `- US-NNN (Titel) [STUFE]`) "
             f"– ID prüfen.")
OHNE_ZEILE = (f"{{story}} hat keine Zeile im fachlichen Index – in {INDEX} unter UST-index-tabelle "
              f"mindestens eine Zeile „Entität | Operation | {{story}}“ ergänzen.")
INDEX_UNBEKANNT = (f"Der fachliche Index in {INDEX} nennt Stories ohne Inhaltszeile unter {STORIES}/: "
                   f"{{stories}} – Tippfehler beheben oder die Story anlegen.")

_TITEL_RE = re.compile(r"^- (US-\d+) \((.*)\) \[[A-Z0-9]+\]\s*$", re.MULTILINE)
_ID_RE = re.compile(r"US-\d+")
_UEBERSCHRIFT_RE = re.compile(r"^#{2,4} (.+)$")
_BESCHREIBUNG = __doc__.splitlines()[0]
_HILFE_STORY = "Story-ID, z.B. US-303"


def _lies(pfad: Path) -> str:
    return pfad.read_text(encoding="utf-8")  # pragma: no mutate – UTF-8 ist auch die Vorgabe, äquivalent


def index_text() -> str:
    return _lies(REPO_ROOT / INDEX)


def story_texte() -> list[str]:
    return [_lies(p) for p in sorted((REPO_ROOT / STORIES).glob("szenario_*.md"))]


def titel(texte: list[str]) -> dict[str, str]:
    return {story: name for text in texte for story, name in _TITEL_RE.findall(text)}


def _tabelle(text: str, anker: str) -> list[list[str]]:
    """Zeilen der Markdown-Tabelle direkt unter dem Anker, ohne Kopf und Trennzeile."""
    if anker not in text:
        return []
    zeilen = []
    for zeile in text.partition(anker)[2].splitlines():  # pragma: no mutate – Anker sind eindeutig (anchors check), rpartition äquivalent
        if not zeile.startswith("|"):
            if zeilen:
                break
            continue
        zeilen.append([zelle.strip() for zelle in zeile.split("|")[1:-1]])
    return zeilen[2:]


def index_zeilen(text: str) -> list[tuple[str, str, list[str]]]:
    return [(entitaet, operation, _ID_RE.findall(stories))
            for entitaet, operation, stories in _tabelle(text, ANKER_TABELLE)]


def indizierte_stories(text: str) -> set[str]:
    return {story for _e, _o, stories in index_zeilen(text) for story in stories}


def umkehrpaare(text: str) -> dict[str, list[str]]:
    """Beide Richtungen: Die Tabelle nennt jedes Paar nur einmal."""
    paare: dict[str, list[str]] = {}
    for operation, umkehr in _tabelle(text, ANKER_UMKEHR):
        paare.setdefault(operation, []).append(umkehr)
        paare.setdefault(umkehr, []).append(operation)
    return paare


def _andere(zeilen, entitaet: str, operation: str, story: str) -> list[str]:
    return [s for e, o, stories in zeilen if e == entitaet and o == operation
            for s in stories if s != story]


def verwandte(story: str, zeilen, paare) -> list[tuple[str, str, list[str], list[tuple[str, list[str]]]]]:
    """Je Index-Zeile der Story: (Entität, Operation, gleiche Stories, [(Umkehr, Stories)])."""
    return [(entitaet, operation, _andere(zeilen, entitaet, operation, story),
             [(umkehr, _andere(zeilen, entitaet, umkehr, story)) for umkehr in paare.get(operation, [])])
            for entitaet, operation, stories in zeilen if story in stories]


def stellen(story: str, quellen: dict[str, str]) -> list[str]:
    """`datei:zeile – Überschrift` je Abschnitt, der die ID nennt (Zeile der Überschrift)."""
    muster = re.compile(rf"\b{re.escape(story)}\b")
    gefunden = []
    for datei, text in quellen.items():
        abschnitt = None  # pragma: no mutate – None und "" sind beide falsy, äquivalent
        for nummer, zeile in enumerate(text.splitlines(), start=1):
            treffer = _UEBERSCHRIFT_RE.match(zeile)
            if treffer:
                abschnitt = (nummer, treffer.group(1))
            elif muster.search(zeile) and abschnitt:
                eintrag = f"  {datei}:{abschnitt[0]} – {abschnitt[1]}"
                if eintrag not in gefunden:
                    gefunden.append(eintrag)
    return gefunden


def _bezeichnung(story: str, namen: dict[str, str], stufen: dict[str, tuple[str, ...]]) -> str:
    return f"{story} ({namen[story]}) [{', '.join(stufen[story])}]"


def bericht(story: str) -> str:
    index, texte = index_text(), story_texte()
    namen, stufen = titel(texte), story_stages(texte)
    zeilen = index_zeilen(index)
    if not zeilen:
        raise ValueError(OHNE_TABELLE)
    if story not in namen:
        raise ValueError(UNBEKANNT.format(story=story))
    fremd = sorted(indizierte_stories(index) - namen.keys())
    if fremd:
        raise ValueError(INDEX_UNBEKANNT.format(stories=", ".join(fremd)))
    gruppen = verwandte(story, zeilen, umkehrpaare(index))
    if not gruppen:
        raise ValueError(OHNE_ZEILE.format(story=story))

    def liste(stories: list[str]) -> str:
        return "; ".join(_bezeichnung(s, namen, stufen) for s in stories) or KEINE

    aus = [KOPF.format(story=_bezeichnung(story, namen, stufen))]
    for entitaet, operation, gleich, umkehrungen in gruppen:
        aus += [ZEILE.format(entitaet=entitaet, operation=operation), GLEICH.format(stories=liste(gleich))]
        aus += [UMKEHR.format(operation=u, stories=liste(s)) for u, s in umkehrungen]
    quellen = {datei: _lies(REPO_ROOT / datei) for datei in QUELLEN}
    aus += [STELLEN.format(story=story), *(stellen(story, quellen) or [KEINE_STELLEN])]
    return "\n".join(aus)


def main() -> None:
    parser = Parser(description=_BESCHREIBUNG)
    parser.add_argument("story", help=_HILFE_STORY)
    story = parser.parse_args().story
    try:
        print(bericht(story))
    except ValueError as fehler:
        print(fehler)
        sys.exit(1)


if __name__ == "__main__":
    main()
