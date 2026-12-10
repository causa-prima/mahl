"""Der Titel jeder Tracker-ID – und eine Zeile Anzeige, in der jede ID ihren Titel trägt.

Warum: Den Volltext eines Eintrags hat der Agent, nicht der User. Die Regel „Eine
Tracker-ID nie unerklärt nennen" (principles.md) reichte dem User nicht; der Hook
`zeige-tracker-titel` ergänzt den Titel deshalb in der Anzeige, unabhängig davon, ob der Agent
die Regel befolgt. Das Modell sieht davon nichts – ein Titel, den es vorgesetzt bekäme, zöge
zur unbesehenen Übernahme.

Gelesen werden alle Tracker samt Archiven, denn auch erledigte Einträge werden genannt. Kommt
eine ID mehrfach vor (ein LL wandert mit jeder Retro in ein Archiv), gilt der aktuellste Ort:
erst die laufende Datei, dann die Archive vom jüngsten zum ältesten.

User Stories (`US-NNN`) gehören dazu; ihr Titel kommt aus der Inhaltsliste der Szenario-Dateien.

Grenzen: Nur die Formen `PRÄFIX-S<NNN>-<n>` und `US-NNN` werden erkannt, keine Kurzformen
(„S148-5"). Ein
Titel gilt als schon genannt, wenn er irgendwo in derselben Zeile steht – eine andere
Formulierung des Agenten bekommt den echten Titel dazu.
"""
import re
from pathlib import Path

from . import decisions, oq_entry, td_entry

ROOT = Path(__file__).resolve().parents[1]

ID_RE = re.compile(r"\b(?:(?:OBS|LL|CM|TD|OQ)-S\d{3}-\d+|ADR-S\d{3}-\d+(?:-(?:DEP|SUP))?|US-\d{3})\b")

_OBS = re.compile(r"^## (OBS-S\d{3}-\d+) – (.+?)\s*$", re.M)
_LL = re.compile(r"^\s*- \*\*(?:\[[^\]]+\] )*(LL-S\d{3}-\d+) – (.+?)\*\*\s*$", re.M)
_CM = re.compile(r"^### (CM-S\d{3}-\d+) – (.+?)\s*$", re.M)
_ADR = re.compile(decisions.ENTRY_HEADER_RE.pattern, re.M)
# Inhaltsliste einer Szenario-Datei: `- US-303 (Artikel abhaken) [SKELETON]`
_US = re.compile(r"^- (US-\d{3}) \((.+?)\) \[", re.M)

# Reihenfolge = Vorrang: die laufende Datei vor ihrem Archiv; Archive jüngstes zuerst.
QUELLEN = (
    ("docs/kaizen/observations.md", _OBS),
    ("docs/kaizen/archive/observations_archive.md", _OBS),
    ("docs/kaizen/lessons_learned.md", _LL),
    ("docs/kaizen/archive/session_*.md", _LL),
    ("docs/kaizen/countermeasures.md", _CM),
    ("docs/tech-debt.md", td_entry.SPEC.kopf),
    ("docs/open-questions.md", oq_entry.SPEC.kopf),
    ("docs/history/adr.md", _ADR),
    ("docs/stories/szenario_*.md", _US),
)

_ZAUN = re.compile(r"^\s*(```|~~~)")
_INLINE = re.compile(r"(`[^`\n]*`)")


def titel_index(root: Path = ROOT) -> dict[str, str]:
    """ID → Titel über alle Quellen. Fehlt eine Quelle, scheitert der Aufruf laut."""
    index: dict[str, str] = {}
    for muster, kopf in QUELLEN:
        pfade = sorted(root.glob(muster), reverse=True)
        if not pfade:
            raise FileNotFoundError(f"Tracker-Quelle fehlt: {muster}")
        for pfad in pfade:
            text = pfad.read_text(encoding="utf-8")  # pragma: no mutate – UTF-8 ist auch die Vorgabe, äquivalent
            for m in kopf.finditer(text):
                index.setdefault(m.group(1), m.group(m.lastindex).strip())
    return index


def _als_code(text: str) -> str:
    """Inline-Code: Die Anzeige hebt ihn farbig ab, und man sieht, wo der Titel endet (Wunsch
    des Users). Ein Titel mit Backticks bekommt einen längeren Begrenzer – sonst endete
    der Code mitten im Titel."""
    zaeune = re.findall(r"`+", text)
    if not zaeune:
        return f"`{text}`"
    zaun = "`" * (max(map(len, zaeune)) + 1)
    return f"{zaun} {text} {zaun}"


def _zeile(zeile: str, index: dict[str, str]) -> str:
    klein = zeile.casefold()

    def ersetzen(m: re.Match[str]) -> str:
        titel = index.get(m.group(0))
        if titel is None or titel.casefold() in klein:
            return m.group(0)
        return _als_code(f"{m.group(0)} «{titel}»")

    teile = _INLINE.split(zeile)
    return "".join(t if i % 2 else ID_RE.sub(ersetzen, t) for i, t in enumerate(teile))


def anreichern(text: str, index: dict[str, str], zaun: str | None) -> tuple[str, str | None]:
    """Jede bekannte ID außerhalb von Code wird zu Inline-Code `ID «Titel»`.

    `zaun` ist der offene Code-Zaun (```` ``` ```` oder `~~~`) vom vorigen Schub, `None` außerhalb
    von Code; zurück kommt der Zaun nach diesem Text.
    """
    aus = []
    for zeile in text.splitlines(keepends=True):
        m = _ZAUN.match(zeile)
        if m and zaun is None:
            zaun = m.group(1)
        elif m and m.group(1) == zaun:
            zaun = None
        elif zaun is None:
            zeile = _zeile(zeile, index)
        aus.append(zeile)
    return "".join(aus), zaun
