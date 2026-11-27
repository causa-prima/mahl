"""Berechnet den Jenga-Score aus docs/kaizen/lessons_learned.md.

Aufruf: python prozesscode/jenga_score.py [--file <pfad>]
Output: Jenga-Score + Zähltabelle (Impact × Kategorie × Kontext)

Formel (Start 100):
  -5  pro Session
  -25 pro KRITISCH-Finding
  -10 pro HOCH-Finding
  -3  pro MITTEL-Finding
  -1  pro GERING-Finding
"""

import os
import re
import sys
from collections import defaultdict

from ._cli import Parser
from .kaizen_constants import FINDING_PREFIX_RE, IMPACT_WEIGHTS
from ._util import REPO_ROOT

DEFAULT_FILE = os.path.join(REPO_ROOT, "docs", "kaizen", "lessons_learned.md")
SESSION_DEDUCTION = 5
START_SCORE = 100

# Passt auf: - **[IMPACT] [KATEGORIE] [KONTEXT] Kurztitel**
# Zählt jeden Kontext-Tag mit, auch einen ungültigen: Die Tag-Prüfung liegt bewusst nur in
# retro_report.unbekannte_tags – ein Score, der Einträge verwirft, verliert sie still.
FINDING_RE = re.compile(FINDING_PREFIX_RE)
SESSION_RE = re.compile(r"^##\s+Session\s+\d+")
# Der Datei-Header dokumentiert das Eintrags-Format mit einem Beispiel-Finding.
# Ohne dieses Strippen zählt es als echter Eintrag mit (Periodenstart 90 statt 100).
KOMMENTAR_RE = re.compile(r"<!--.*?-->", re.DOTALL)


def parse(path: str) -> tuple[int, list[dict]]:
    """Gibt (session_count, findings) zurück."""
    sessions = 0
    findings: list[dict] = []

    with open(path, encoding="utf-8") as f:
        inhalt = KOMMENTAR_RE.sub("", f.read())

    for line in inhalt.splitlines():
        if SESSION_RE.match(line):
            sessions += 1
            continue
        m = FINDING_RE.match(line)
        if m:
            findings.append({
                "impact": m.group("impact"),
                "kategorie": m.group("kategorie"),
                "kontext": m.group("kontext"),
            })

    return sessions, findings


def compute_score(sessions: int, findings: list[dict]) -> int:
    score = START_SCORE
    score -= sessions * SESSION_DEDUCTION
    for f in findings:
        score -= IMPACT_WEIGHTS[f["impact"]]
    return score


def render_table(findings: list[dict]) -> str:
    """Zähltabelle: Impact × Kategorie × Kontext."""
    if not findings:
        return "  (keine Findings)\n"

    # Zählen
    by_impact: dict[str, int] = defaultdict(int)
    by_kategorie: dict[str, int] = defaultdict(int)
    by_kontext: dict[str, int] = defaultdict(int)
    cross: dict[tuple, int] = defaultdict(int)  # (impact, kontext)

    for f in findings:
        by_impact[f["impact"]] += 1
        by_kategorie[f["kategorie"]] += 1
        by_kontext[f["kontext"]] += 1
        cross[(f["impact"], f["kontext"])] += 1

    lines = []

    # Impact-Zusammenfassung
    impact_order = ["KRITISCH", "HOCH", "MITTEL", "GERING"]
    parts = [f"{s}: {by_impact[s]}" for s in impact_order if by_impact[s]]
    lines.append("  Impact:    " + "  |  ".join(parts))

    # Kategorie-Zusammenfassung
    kat_parts = sorted(by_kategorie.items(), key=lambda x: -x[1])
    lines.append("  Kategorie: " + "  |  ".join(f"{k}: {v}" for k, v in kat_parts))

    # Kontext-Zusammenfassung
    ctx_parts = sorted(by_kontext.items(), key=lambda x: -x[1])
    lines.append("  Kontext:   " + "  |  ".join(f"{k}: {v}" for k, v in ctx_parts))

    # Kreuz-Tabelle wenn > 1 Impact-Stufe vorhanden
    active_impact = [s for s in impact_order if by_impact[s]]
    active_kontext = sorted(by_kontext.keys())
    if len(active_impact) > 1 and len(active_kontext) > 1:
        lines.append("")
        col_w = max(len(k) for k in active_kontext) + 2
        header = "  " + " " * 10 + "".join(k.ljust(col_w) for k in active_kontext)
        lines.append(header)
        for s in active_impact:
            row = f"  {s:<10}" + "".join(
                str(cross.get((s, k), 0)).ljust(col_w) for k in active_kontext
            )
            lines.append(row)

    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = Parser(description="Berechnet den Jenga-Score.")
    parser.add_argument("--file", default=DEFAULT_FILE, help="Pfad zur lessons_learned.md")
    parser.add_argument("--verbose", action="store_true",
                        help="Zeigt Details: Sessions, Findings, Zähltabelle")
    args = parser.parse_args(argv)

    if not os.path.exists(args.file):
        print(f"Fehler: Datei nicht gefunden: {args.file}", file=sys.stderr)
        return 1

    sessions, findings = parse(args.file)
    score = compute_score(sessions, findings)

    status = "RETRO FÄLLIG" if score <= 0 else "OK"
    print(f"Jenga-Score: {score} / {START_SCORE}  [{status}]")

    if args.verbose:
        print(f"  Sessions: {sessions} × -{SESSION_DEDUCTION} = -{sessions * SESSION_DEDUCTION}")
        print(f"  Findings: {len(findings)} gesamt")
        print()
        print("Zähltabelle:")
        print(render_table(findings))

    return 0  # Report, kein Gate: Der Befund steht oben im stdout, nicht im Exit-Code


if __name__ == "__main__":
    sys.exit(main())
