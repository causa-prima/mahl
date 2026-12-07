"""Kaizen-Retro-Bericht: Gruppen im Fenster, Reichweite und der Zustand der Maßnahmen.

Aufruf:
  python3 -m prozesscode.retro_report [--current <pfad>] [--archive <dir>] [--cm <pfad>]

Das Fenster ist die Datenbasis (`--current`) und die jüngsten Archivperioden
(`session_<X>_to_<Y>.md` in `--archive`) – Umfang und Zweck: Skill kaizen, Quer-Blick-Fenster.

Abschnitte:
  Gruppen im Fenster – die Defekte mit Feldern je Tätigkeit, Fehlgriff, Zelle Tätigkeit ×
    Fehlgriff, Ursache und Ursache-Anker; gelistet wird jede Gruppe ab zwei Fällen mit ihren IDs.
    Ob eine Gruppe eine gemeinsame Maßnahme trägt, entscheidet die Retro (Skill kaizen,
    Quer-Blick). Perioden ganz im alten Format fallen unter den bewussten Bruch
    (docs/kaizen/process.md, KPR-bruch-altformat) und stehen nur mit ihrer Zahl da; einzelne
    Einträge ohne Felder in einer Periode mit Feldern stuft die Retro von Hand ein.
  Reichweite – Stufe × Gefunden durch über das Fenster und die Leitkennzahl je Periode
    (docs/kaizen/process.md, Reichweite).
  AKTIV ohne Wirksamkeitskriterium.
  Eskalierte Maßnahmen – nach zwei Retros noch OFFEN; gezählt an den Archivdateien, deren Start X
    nach der Maßnahme liegt.
"""

import math
import os
import re
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from . import anchors
from . import cm as cm_tracker
from . import lessons_entry as le
from . import repo_kontext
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
    seit: int | None = None  # Session, seit der der Fehler bestand (nur DURCHGERUTSCHT)


_FELD = re.compile(r"^\s+(Stufe|Gefunden durch|Tätigkeit|Fehlgriff|Ursache):\s*(.+?)\s*$", re.M)
_PFLICHT = {"Stufe", "Gefunden durch", "Tätigkeit", "Ursache"}
# `<WERT>[ – <Anker>] (geprüft: …)`; der Wert IM KONTEXT, NICHT ANGEWENDET enthält ein Komma.
_SEIT_STUFE = re.compile(r"seit S(\d+)")
_LL_SESSION = re.compile(r"LL-S(\d+)-")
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
            seit=int(m.group(1)) if (m := _SEIT_STUFE.search(felder["Stufe"])) else None,
        ))
    return defekte, ohne


@dataclass(frozen=True)
class Periode:
    name: str                # „S133–S139" oder DATENBASIS
    defekte: list[Defekt]
    ohne: list[str]          # IDs ohne Felder – von Hand einzustufen
    start: int | None = None  # erste und letzte Session; None, wenn unbekannt
    ende: int | None = None

    @property
    def sessions(self) -> int | None:
        return None if self.start is None or self.ende is None else self.ende - self.start + 1

    @property
    def altformat(self) -> bool:
        """Nur Einträge ohne Felder: fällt unter den bewussten Bruch, wird nicht eingestuft."""
        return not self.defekte and bool(self.ohne)


# Bewusster Bruch (docs/kaizen/process.md, KPR-bruch-altformat).
ALTFORMAT = "altes Format, nicht eingestuft"
ALTFORMAT_ZEILE = "  Altes Format, nicht eingestuft (docs/kaizen/process.md#KPR-bruch-altformat): {perioden}"


_ARCHIV = re.compile(r"session_(\d+)_to_(\d+)\.md$")


def _archivdateien(archive_dir: str) -> list[tuple[int, int, str]]:
    """(Start, Ende, Dateiname) jeder Retro-Archivdatei, nach Start geordnet."""
    if not os.path.isdir(archive_dir):
        return []
    return sorted((int(m.group(1)), int(m.group(2)), f) for f in os.listdir(archive_dir)
                  if (m := _ARCHIV.match(f)))


def lies_fenster(current: str, archive_dir: str, *, datenbasis: tuple[int, int] | None = None,
                 verlauf: bool = False) -> list[Periode]:
    """Die jüngsten Archivperioden (mit `verlauf` alle), älteste zuerst, dann die Datenbasis.
    `datenbasis` ist deren erste und letzte Session, soweit bekannt."""
    archiv = _archivdateien(archive_dir)
    perioden = []
    for start, ende, name in (archiv if verlauf else archiv[-FENSTER_VORPERIODEN:]):
        with open(os.path.join(archive_dir, name), encoding="utf-8") as f:
            perioden.append(Periode(f"S{start:03d}–S{ende:03d}", *lies_defekte(f.read()),
                                    start=start, ende=ende))
    return [*perioden, Periode(DATENBASIS, *lies_defekte(current), *(datenbasis or (None, None)))]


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
               for p in perioden if p.ohne and not p.altformat]
    if alt := [f"{p.name} ({len(p.ohne)})" for p in perioden if p.altformat]:
        zeilen.append(ALTFORMAT_ZEILE.format(perioden=", ".join(alt)))
    return "\n".join(zeilen)


def _leitkennzahl(p: Periode) -> str:
    if p.altformat:
        return f"    {p.name}: {ALTFORMAT}"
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


# ---------------------------------------------------------------------------
# Kennzahlen je Periode
# ---------------------------------------------------------------------------
KONFIDENZ = 0.95


def _poisson_cdf(k: int, lam: float) -> float:
    """P(X ≤ k) für X ~ Poisson(lam)."""
    if lam == 0:
        return 1.0
    summand = summe = math.exp(-lam)
    for i in range(1, k + 1):
        summand *= lam / i
        summe += summand
    return summe


def _bisektion(f, unten: float, oben: float) -> float:
    """Nullstelle der monoton fallenden Funktion f zwischen unten und oben."""
    for _ in range(200):
        mitte = (unten + oben) / 2
        if f(mitte) > 0:
            unten = mitte
        else:
            oben = mitte
    return (unten + oben) / 2


def poisson_intervall(k: int) -> tuple[float, float]:
    """Exaktes Intervall (Garwood) für den Erwartungswert einer Poisson-Zählung k."""
    rand = (1 - KONFIDENZ) / 2
    grenze = k + 20 * math.sqrt(k + 1) + 20
    unten = 0.0 if k == 0 else _bisektion(lambda lam: rand - (1 - _poisson_cdf(k - 1, lam)),
                                          0.0, grenze)
    oben = _bisektion(lambda lam: _poisson_cdf(k, lam) - rand, 0.0, grenze)
    return unten, oben


def p_gleiche_rate(k1: int, s1: int, k2: int, s2: int) -> float:
    """Zweiseitiger exakter Test, ob k1 in s1 Sessions und k2 in s2 Sessions dieselbe Rate haben.

    Bedingt auf k1 + k2 ist k2 binomialverteilt mit p = s2 / (s1 + s2); summiert werden alle
    Ausgänge, die nicht wahrscheinlicher sind als der beobachtete."""
    n, p = k1 + k2, s2 / (s1 + s2)
    wahrscheinlichkeit = [math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(n + 1)]
    beobachtet = wahrscheinlichkeit[k2]
    return min(1.0, sum(w for w in wahrscheinlichkeit if w <= beobachtet * (1 + 1e-9)))


def latenz(d: Defekt) -> int | None:
    """Sessions vom Entstehen bis zum Fund eines durchgerutschten Defekts; None ohne `seit`."""
    if d.seit is None:
        return None
    return int(_LL_SESSION.match(d.lid).group(1)) - d.seit


def umfang(root: Path) -> dict[int, tuple[int, int]]:
    """Je abgeschlossener Session: (Commits, geänderte Zeilen) aus der Git-Historie.

    Ein Commit gehört zu der Session, deren Marke als nächste folgt – Trailer `Session-Ende`,
    in der Alt-Historie der Betreff `Session <N>:`. Commits nach der letzten Marke gehören zur
    laufenden Session und fehlen. Generierte Dateien (`anchors.GENERIERT`) zählen nicht: Eine
    Lock-Datei brächte tausende Zeilen ohne Arbeit daran."""
    lauf = subprocess.run(["git", "log", "--reverse", "--format=%x00%B%x01", "--numstat"],
                          cwd=str(root), capture_output=True, text=True, timeout=60)
    if lauf.returncode != 0:
        raise RuntimeError(UMFANG_FEHLER.format(root=root, grund=lauf.stderr.strip()))
    ergebnis: dict[int, tuple[int, int]] = {}
    commits = zeilen = 0
    for block in lauf.stdout.split("\0")[1:]:
        nachricht, _, numstat = block.partition("\x01")
        commits += 1
        for zeile in numstat.strip().splitlines():
            plus, minus, pfad = zeile.split("\t", 2)
            if plus != "-" and not pfad.startswith(anchors.GENERIERT):
                zeilen += int(plus) + int(minus)
        marke = (re.search(repo_kontext.TRAILER_RE, nachricht, re.M)
                 or re.match(repo_kontext.BETREFF_RE, nachricht))
        if marke:
            alt = ergebnis.get(int(marke.group(1)), (0, 0))
            ergebnis[int(marke.group(1))] = (alt[0] + commits, alt[1] + zeilen)
            commits = zeilen = 0
    return ergebnis


UMFANG_FEHLER = "Umfang aus Git nicht lesbar in {root}: {grund}"
KEIN_VERGLEICH = "  Kein Vergleich: keine frühere Periode mit Feldern."


def _zahl(x: float, stellen: int = 2) -> str:
    return f"{x:,.{stellen}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _rate(k: int, sessions: int) -> str:
    unten, oben = poisson_intervall(k)
    return f"{_zahl(k / sessions)} [{_zahl(unten / sessions)}–{_zahl(oben / sessions)}]"


def _anteile(name: str, werte: list[str | None]) -> str:
    zaehlung = Counter(w for w in werte if w)
    gesamt = sum(zaehlung.values())
    teile = sorted(zaehlung.items(), key=lambda e: (-e[1], e[0]))
    return f"    {name}: " + ", ".join(f"{w} {n} ({round(100 * n / gesamt)} %)" for w, n in teile)


def _kopf(p: Periode, umfang_: dict[int, tuple[int, int]] | None) -> str:
    name = p.name if p.name != DATENBASIS else f"{DATENBASIS} (S{p.start:03d}–S{p.ende:03d})"
    if umfang_ is None:
        return f"  {name}: {p.sessions} Sessions, Umfang aus Git nicht ermittelt"
    commits = sum(umfang_.get(s, (0, 0))[0] for s in range(p.start, p.ende + 1))
    zeilen = sum(umfang_.get(s, (0, 0))[1] for s in range(p.start, p.ende + 1))
    return (f"  {name}: {p.sessions} Sessions, {commits} Commits, "
            f"{_zahl(zeilen, 0)} geänderte Zeilen")


def _je_umfang(p: Periode, umfang_: dict[int, tuple[int, int]] | None) -> str:
    if umfang_ is None:
        return ""
    commits = sum(umfang_.get(s, (0, 0))[0] for s in range(p.start, p.ende + 1))
    zeilen = sum(umfang_.get(s, (0, 0))[1] for s in range(p.start, p.ende + 1))
    k = len(p.defekte)
    teile = ([f"{_zahl(10 * k / commits, 1)} je 10 Commits"] if commits else []) + (
        [f"{_zahl(1000 * k / zeilen, 1)} je 1.000 Zeilen"] if zeilen else [])
    return "".join(f"  {t}" for t in teile)


def _periode_kennzahlen(p: Periode, umfang_: dict[int, tuple[int, int]] | None) -> list[str]:
    if p.altformat:
        return [f"  {p.name}: {ALTFORMAT}"]
    if not p.defekte or not p.sessions:
        return [f"  {p.name}: keine Defekte mit Feldern" if not p.defekte
                else f"  {p.name}: Sessionzahl unbekannt"]
    s, k = p.sessions, len(p.defekte)
    zeilen = [_kopf(p, umfang_),
              f"    {'Defekte':<18}{k:>3}  {_rate(k, s).replace(' [', ' je Session [', 1)}"
              + _je_umfang(p, umfang_)]
    for stufe in le.STUFE_WERTE:
        je_stufe = [d for d in p.defekte if d.stufe == stufe]
        if not je_stufe:
            continue
        zeilen.append(f"    {stufe:<18}{len(je_stufe):>3}  {_rate(len(je_stufe), s)}"
                      f"  {round(100 * len(je_stufe) / k)} %")
        for fund in le.GEFUNDEN_WERTE:
            n = sum(d.gefunden_durch == fund for d in je_stufe)
            if n:
                zeilen.append(f"      {fund:<16}{n:>3}  {_rate(n, s)}  {round(100 * n / k)} %")
    zeilen += [_anteile("Tätigkeit", [d.taetigkeit for d in p.defekte]),
               _anteile("Fehlgriff", [d.fehlgriff for d in p.defekte]),
               _anteile("Ursache", [d.ursache for d in p.defekte])]
    durch = [d for d in p.defekte if d.stufe == "DURCHGERUTSCHT"]
    bekannt = [n for d in durch if (n := latenz(d)) is not None]
    if durch:
        zeilen.append(
            "    Latenz durchgerutscht: "
            + (f"Median {_zahl(statistics.median(bekannt), 0)} Sessions, höchstens {max(bekannt)} "
               if bekannt else "")
            + f"({len(bekannt)} Fälle, ohne seit: {len(durch) - len(bekannt)})")
    return zeilen


def _vergleich(perioden: list[Periode]) -> str:
    *frueher, jetzt = perioden
    davor = [p for p in frueher if p.defekte and p.sessions]
    if not davor or not jetzt.sessions:
        return KEIN_VERGLEICH
    k1, s1 = sum(len(p.defekte) for p in davor), sum(p.sessions for p in davor)
    k2, s2 = len(jetzt.defekte), jetzt.sessions
    return (f"  {jetzt.name} gegen die Perioden davor: {_zahl(k2 / s2)} gegen {_zahl(k1 / s1)} "
            f"Defekte je Session, p = {_zahl(p_gleiche_rate(k1, s1, k2, s2), 3)} "
            f"(exakter Test auf gleiche Rate)")


def render_kennzahlen(perioden: list[Periode], umfang_: dict[int, tuple[int, int]] | None) -> str:
    zeilen = [abschnitt("Kennzahlen je Periode – je Session, [95-%-Intervall, Poisson exakt]")]
    for p in perioden:
        zeilen += _periode_kennzahlen(p, umfang_)
    zeilen.append(_vergleich(perioden))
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
    parser.add_argument("--repo", type=Path, default=Path(REPO_ROOT),
                        help="Git-Repo für die Sessions der Datenbasis und den Umfang je Periode")
    parser.add_argument("--verlauf", action="store_true",
                        help="alle Archivperioden statt der jüngsten drei (Kennzahlen über lange Zeit)")
    args = parser.parse_args()

    # Fehlt countermeasures.md, meldete der Bericht sonst „jede AKTIV-Maßnahme trägt ein
    # Kriterium" – eine Aussage über eine Datei, die er nie gelesen hat.
    for pfad in (args.current, args.cm):
        if not os.path.exists(pfad):
            print(f"Fehler: {pfad} nicht gefunden.", file=sys.stderr)
            return 1
    letzte = max((ende for _, ende, _ in _archivdateien(args.archive)), default=0)
    seit_retro = [s for s in repo_kontext.abgeschlossene_sessions(args.repo) if s > letzte]
    with open(args.current, encoding="utf-8") as f:
        perioden = lies_fenster(f.read(), args.archive, verlauf=args.verlauf,
                                datenbasis=(letzte + 1, max(seit_retro)) if seit_retro else None)
    with open(args.cm, encoding="utf-8") as f:
        alle = massnahmen(f.read())

    print(render_gruppen(perioden))
    print(render_reichweite(perioden))
    print(render_kennzahlen(perioden, umfang(args.repo)))
    print(render_ohne_kriterium(alle))
    print(render_eskaliert(alle, args.archive))
    return 0


if __name__ == "__main__":
    sys.exit(main())
