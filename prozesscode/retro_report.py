"""Kaizen-Retro-Bericht: Gruppen im Fenster, Reichweite und der Zustand der Maßnahmen.

Aufruf:
  python3 -m prozesscode.retro_report [--current <pfad>] [--archive <dir>] [--cm <pfad>]

Das Fenster ist die Datenbasis (`--current`) und die jüngsten Archivperioden
(`session_<X>_to_<Y>.md` in `--archive`) – Umfang und Zweck: Skill kaizen, Quer-Blick-Fenster.

Abschnitte:
  Gruppen im Fenster – die Defekte mit Feldern je Tätigkeit, Fehlgriff, Zelle Tätigkeit ×
    Fehlgriff, Ursache und Ursache-Anker; gelistet wird jede Gruppe ab zwei Fällen mit ihren IDs.
    Ob eine Gruppe eine gemeinsame Maßnahme trägt, entscheidet die Retro (Skill kaizen,
    Quer-Blick). Einträge ohne diese Felder (älteres Format) stehen je Periode gesondert: Sie
    stuft die Retro von Hand ein.
  Reichweite – Stufe × Gefunden durch über das Fenster und die Leitkennzahl je Periode
    (docs/kaizen/process.md, Reichweite).
  AKTIV ohne Wirksamkeitskriterium.
  Eskalierte Maßnahmen – nach zwei Retros noch OFFEN; gezählt an den Archivdateien, deren Start X
    nach der Maßnahme liegt.
"""

import os
import re
import sys
from collections import defaultdict
from dataclasses import dataclass

from . import cm as cm_tracker
from . import lessons_entry as le
from ._cli import Parser
from ._util import REPO_ROOT

DEFAULT_CURRENT = os.path.join(REPO_ROOT, le.LL_FILE)
DEFAULT_ARCHIVE = os.path.join(REPO_ROOT, "docs", "kaizen", "archive")
DEFAULT_CM = os.path.join(REPO_ROOT, cm_tracker.CM_FILE)

MIN_FAELLE = 2
FENSTER_VORPERIODEN = 3
DATENBASIS = "Datenbasis"
LEITKENNZAHL_FUND = "USER"
TRENNER = "═" * 64


# ---------------------------------------------------------------------------
# Defekte
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Defekt:
    lid: str
    stufe: str
    gefunden_durch: str
    taetigkeit: str
    fehlgriff: str | None
    ursache: str
    anker: str | None


_FELD = re.compile(r"^\s+(Stufe|Gefunden durch|Tätigkeit|Fehlgriff|Ursache):\s*(.+?)\s*$", re.M)
_PFLICHT = {"Stufe", "Gefunden durch", "Tätigkeit", "Ursache"}
# `<WERT>[ – <Anker>] (geprüft: …)`; der Wert IM KONTEXT, NICHT ANGEWENDET enthält ein Komma.
_URSACHE = re.compile(r"(?P<wert>[^–(]+?)(?:\s+–\s+(?P<anker>[^\s(]+))?\s*(?:\(|$)")


def lies_defekte(text: str) -> tuple[list[Defekt], list[str]]:
    """(Defekte mit Feldern, IDs der Einträge ohne sie) in Dateireihenfolge."""
    defekte, ohne = [], []
    for lid, (start, ende) in le.entry_spans(text).items():
        felder = dict(_FELD.findall(text[start:ende]))
        if not _PFLICHT <= felder.keys():
            ohne.append(lid)
            continue
        ursache = _URSACHE.match(felder["Ursache"])
        defekte.append(Defekt(
            lid=lid,
            stufe=felder["Stufe"].split()[0],
            gefunden_durch=felder["Gefunden durch"].split(";")[0].strip(),
            taetigkeit=felder["Tätigkeit"],
            fehlgriff=felder.get("Fehlgriff"),
            ursache=ursache["wert"].strip(),
            anker=ursache["anker"],
        ))
    return defekte, ohne


@dataclass(frozen=True)
class Periode:
    name: str                # „S133–S139" oder DATENBASIS
    defekte: list[Defekt]
    ohne: list[str]          # IDs ohne Felder – von Hand einzustufen


_ARCHIV = re.compile(r"session_(\d+)_to_(\d+)\.md$")


def _archivdateien(archive_dir: str) -> list[tuple[int, int, str]]:
    """(Start, Ende, Dateiname) jeder Retro-Archivdatei, nach Start geordnet."""
    if not os.path.isdir(archive_dir):
        return []
    return sorted((int(m.group(1)), int(m.group(2)), f) for f in os.listdir(archive_dir)
                  if (m := _ARCHIV.match(f)))


def lies_fenster(current: str, archive_dir: str) -> list[Periode]:
    """Die jüngsten Archivperioden, älteste zuerst, dann die Datenbasis."""
    perioden = []
    for start, ende, name in _archivdateien(archive_dir)[-FENSTER_VORPERIODEN:]:
        with open(os.path.join(archive_dir, name), encoding="utf-8") as f:
            perioden.append(Periode(f"S{start:03d}–S{ende:03d}", *lies_defekte(f.read())))
    return [*perioden, Periode(DATENBASIS, *lies_defekte(current))]


_PROJEKTIONEN = (
    ("Tätigkeit", lambda d: d.taetigkeit),
    ("Fehlgriff", lambda d: d.fehlgriff),
    ("Tätigkeit × Fehlgriff", lambda d: d.fehlgriff and f"{d.taetigkeit} × {d.fehlgriff}"),
    ("Ursache", lambda d: d.ursache),
    ("Ursache-Anker", lambda d: d.anker),
)


def gruppen(defekte: list[Defekt]) -> list[tuple[str, list[tuple[str, list[str]]]]]:
    """Je Projektion die Gruppen ab MIN_FAELLE Fällen, größte zuerst."""
    ergebnis = []
    for name, schluessel in _PROJEKTIONEN:
        ids: dict[str, list[str]] = defaultdict(list)
        for d in defekte:
            if wert := schluessel(d):
                ids[wert].append(d.lid)
        ergebnis.append((name, sorted(((w, f) for w, f in ids.items() if len(f) >= MIN_FAELLE),
                                      key=lambda gruppe: (-len(gruppe[1]), gruppe[0]))))
    return ergebnis


# ---------------------------------------------------------------------------
# Maßnahmen
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Massnahme:
    cm_id: str
    titel: str
    status: str
    seit: int               # = Session der ID (Kopf von countermeasures.md)
    hat_kriterium: bool     # trägt `**Wirksamkeit prüfen:**` (process.md, KPR-wirksamkeitskriterium)

    def kopf(self, *zusatz: str) -> str:
        """`CM-S082-1 (seit S082[, …]) – Titel` – dieselbe Form in jedem Abschnitt."""
        return f"{self.cm_id} ({', '.join((f'seit S{self.seit:03d}', *zusatz))}) – {self.titel}"


CM_KRITERIUM_MARKER = "**Wirksamkeit prüfen:**"
_SEIT = re.compile(r"CM-S(\d+)-")


def massnahmen(text: str) -> list[Massnahme]:
    return [Massnahme(cm_id=cm_id, titel=titel, status=status,
                      seit=int(_SEIT.match(cm_id).group(1)),
                      hat_kriterium=CM_KRITERIUM_MARKER in block)
            for cm_id, titel, status, block in cm_tracker.eintraege(text)]


def retro_starts(archive_dir: str) -> list[int]:
    """Start-Session jeder Retro-Archivdatei (session_<X>_to_<Y>.md → X)."""
    return [start for start, _, _ in _archivdateien(archive_dir)]


# ---------------------------------------------------------------------------
# Abschnitte
# ---------------------------------------------------------------------------
def abschnitt(titel: str) -> str:
    return f"\n{TRENNER}\n  {titel}\n{TRENNER}"


def _alle(perioden: list[Periode]) -> list[Defekt]:
    return [d for p in perioden for d in p.defekte]


def render_gruppen(perioden: list[Periode]) -> str:
    defekte = _alle(perioden)
    zeilen = [abschnitt(f"Gruppen im Fenster ({len(defekte)} Defekte mit Feldern, "
                        f"{len(perioden)} Perioden)")]
    for name, liste in gruppen(defekte):
        if not liste:
            zeilen.append(f"  {name}: keine Gruppe ab {MIN_FAELLE} Fällen")
            continue
        zeilen.append(f"  {name}")
        zeilen += [f"    {wert} ({len(ids)}): {', '.join(ids)}" for wert, ids in liste]
    zeilen += [f"  Ohne Felder – von Hand einstufen, {p.name}: {', '.join(p.ohne)}"
               for p in perioden if p.ohne]
    return "\n".join(zeilen)


def _leitkennzahl(p: Periode) -> str:
    if not p.defekte:
        return f"    {p.name}: keine Defekte mit Feldern"
    vom_user = sum(d.gefunden_durch == LEITKENNZAHL_FUND for d in p.defekte)
    return (f"    {p.name}: {vom_user} von {len(p.defekte)} Defekten mit Feldern "
            f"({round(100 * vom_user / len(p.defekte))} %)")


def render_reichweite(perioden: list[Periode]) -> str:
    zeilen = [abschnitt("Reichweite im Fenster: Stufe × Gefunden durch")]
    defekte = _alle(perioden)
    if not defekte:
        zeilen.append("  Keine Defekte mit Feldern.")
        return "\n".join(zeilen)
    breite = max(map(len, le.STUFE_WERTE))
    zeilen.append(f"  {'':<{breite}}  " + "  ".join(le.GEFUNDEN_WERTE))
    for stufe in le.STUFE_WERTE:
        zellen = [f"{sum(d.stufe == stufe and d.gefunden_durch == fund for d in defekte):>{len(fund)}}"
                  for fund in le.GEFUNDEN_WERTE]
        zeilen.append(f"  {stufe:<{breite}}  " + "  ".join(zellen))
    zeilen.append(f"  Leitkennzahl – Gefunden durch {LEITKENNZAHL_FUND}, je Periode:")
    zeilen += [_leitkennzahl(p) for p in perioden]
    return "\n".join(zeilen)


OHNE_LUECKE = "  Jede AKTIV-Maßnahme trägt ein Wirksamkeitskriterium."
OHNE_KRITERIUM_AUSWEG = ("  Je Eintrag: `**Wirksamkeit prüfen:**` nachtragen – oder BEWÄHRT bzw. OBSOLET "
                         "(docs/kaizen/process.md, KPR-wirksamkeitskriterium).")


def render_ohne_kriterium(alle: list[Massnahme]) -> str:
    """AKTIV-Maßnahmen ohne Wirksamkeitskriterium: Für sie ist BEWÄHRT nie feststellbar, also
    schriebe jede Retro „unverändert". Nur AKTIV – BEWÄHRT ist entschieden, OFFEN noch nicht live."""
    zeilen = [abschnitt("AKTIV ohne Wirksamkeitskriterium")]
    luecken = [m for m in alle if m.status == "AKTIV" and not m.hat_kriterium]
    if not luecken:
        zeilen.append(OHNE_LUECKE)
        return "\n".join(zeilen)
    zeilen += [f"  {m.kopf()}" for m in luecken]
    zeilen.append(OHNE_KRITERIUM_AUSWEG)
    return "\n".join(zeilen)


def render_eskaliert(alle: list[Massnahme], archive_dir: str) -> str:
    zeilen = [abschnitt("Eskalierte Maßnahmen (≥ 2 Retros OFFEN)")]
    starts = retro_starts(archive_dir)
    eskaliert = [(m, n) for m in alle if m.status == "OFFEN"
                 if (n := sum(s > m.seit for s in starts)) >= 2]
    if not eskaliert:
        zeilen.append("  Keine Maßnahme seit ≥ 2 Retros OFFEN.")
    zeilen += [f"  ESKALIERT {m.kopf(f'{n} Retros OFFEN')}" for m, n in eskaliert]
    return "\n".join(zeilen)


def main() -> int:
    parser = Parser(description="Kaizen-Retro-Bericht.")
    parser.add_argument("--current", default=DEFAULT_CURRENT, help="Datenbasis (lessons_learned.md)")
    parser.add_argument("--archive", default=DEFAULT_ARCHIVE,
                        help="Retro-Archiv (vorige Perioden des Fensters, Eskalation)")
    parser.add_argument("--cm", default=DEFAULT_CM, help="countermeasures.md")
    args = parser.parse_args()

    # Fehlt countermeasures.md, meldete der Bericht sonst „jede AKTIV-Maßnahme trägt ein
    # Kriterium" – eine Aussage über eine Datei, die er nie gelesen hat.
    for pfad in (args.current, args.cm):
        if not os.path.exists(pfad):
            print(f"Fehler: {pfad} nicht gefunden.", file=sys.stderr)
            return 1
    with open(args.current, encoding="utf-8") as f:
        perioden = lies_fenster(f.read(), args.archive)
    with open(args.cm, encoding="utf-8") as f:
        alle = massnahmen(f.read())

    print(render_gruppen(perioden))
    print(render_reichweite(perioden))
    print(render_ohne_kriterium(alle))
    print(render_eskaliert(alle, args.archive))
    return 0


if __name__ == "__main__":
    sys.exit(main())
