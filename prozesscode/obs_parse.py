#!/usr/bin/env python3
"""obs_parse.py – geteiltes Parsing für das OBS-Backlog (docs/kaizen/observations.md).

Konsument: obs-drain.py (Session-Start-Drain). Eigenes Modul, damit das Format-Parsing
unabhängig vom Drain-Algorithmus testbar bleibt und ein zweiter Konsument es ohne
Copy-Paste nutzen könnte.

Eintrags-Format (kanonisch im Header von observations.md): `## OBS-S<NNN>-<n> – Titel`,
dann die Feld-Zeilen `- Status:` / `- Impact: … Häufigkeit: …` / `- Bezug:` … Geparkte
Items tragen ihr Wiedervorlage-Fenster in der Status-Zeile: `WIEDERVORLAGE S<ab>–S<bis>` oder
kurz `WIEDERVORLAGE S<bis>` (Fenster dann nach obs-drain.VORGRIFF).
"""
import re
import sys

OBS_FILE = "docs/kaizen/observations.md"
ARCHIVE_FILE = "docs/kaizen/archive/observations_archive.md"

# Score = Impact × Häufigkeit (Gesamtschaden = Schaden je Vorfall × Vorfälle). GERING = 0, weil
# die Rubrik es als "keine Prozessfolge" definiert – folgenlos bleibt folgenlos, auch gehäuft und
# auch in einer Cluster-Summe. Herleitung der Werte: process.md, "Score und Behandlungswürdigkeit".
IMPACT = {"KRITISCH": 9, "HOCH": 3, "MITTEL": 1, "GERING": 0}
FREQ = {"dauerhaft": 4, "häufig": 2, "gelegentlich": 1}

# Ab hier lohnt die Einzelbehandlung: 2 = MITTEL × häufig, die kleinste Kombination, in der beide
# Dimensionen über der Bagatellstufe liegen. Darunter führt die Alters-Lane den Eintrag ab.
WUERDIG_AB = 2

PARKEN = "WIEDERVORLAGE"
# Fenster frühestens–spätestens; Bindestrich und Halbgeviertstrich gelten gleich (getippt vs.
# geschrieben), die Schreibung ebenso wie in is_parked – sonst ginge ein per Hand geschriebener
# Termin verloren. Eine Quelle für Parser und Schreibprüfung (eintrag_felder), damit nie etwas
# angenommen wird, das hier nicht lesbar ist.
WIEDERVORLAGE_RE = re.compile(rf"^{PARKEN}\s+S0*(\d+)(?:\s*[–-]\s*S0*(\d+))?\b", re.I)


def score_from_keywords(text: str, table: dict, field: str = "Wert") -> float:
    """Mittel der gefundenen Schlüsselwörter (vor einer Klammer); Ranges werden so gemittelt.
    Unbekannter/fehlender Wert → 1.0 (niedrigste Stufe) + Warnung, statt still falsch zu priorisieren."""
    head = text.split("(")[0]
    found = [v for k, v in table.items() if k in head]
    if found:
        return sum(found) / len(found)
    print(f"WARNUNG: unbekannter {field}-Wert '{head.strip()[:40]}' → als 1.0 gewertet.", file=sys.stderr)
    return 1.0


def score(entry: dict) -> float:
    """Score eines einzelnen Eintrags: Impact × Häufigkeit (Skala oben)."""
    return entry["impact"] * entry["freq"]


def parse_entries(text: str):
    parts = re.split(r"^## (OBS-S\d+-\d+)", text, flags=re.M)
    entries = []
    for i in range(1, len(parts), 2):
        oid, body = parts[i], parts[i + 1]
        m_sess = re.match(r"OBS-S0*(\d+)-(\d+)", oid)
        session, sub = int(m_sess.group(1)), int(m_sess.group(2))

        # noqa B023: `field` fängt `body` aus der Schleife, wird aber ausschließlich innerhalb
        # derselben Iteration aufgerufen und nirgends gespeichert – der Fallstrick der Regel
        # (später aufgerufene Closure sieht den letzten Wert) tritt nicht ein. Geprüft in S128.
        def field(name):
            mm = re.search(rf"^- {name}:\s*(.+)", body, flags=re.M)  # noqa: B023
            return mm.group(1).strip() if mm else ""

        status = field("Status")
        impact = field("Impact").split("Häufigkeit")[0]
        freq_m = re.search(r"Häufigkeit:\s*(.+)", field("Impact"))
        freq = freq_m.group(1) if freq_m else ""
        bezug = field("Bezug")
        title = body.splitlines()[0].lstrip("– ").strip()

        # Wiedervorlage: Fenster aus 'WIEDERVORLAGE S<ab>–S<bis>' bzw. nur S<bis> (wv_ab None).
        wv_ab, wiedervorlage = _fenster(status)

        # Datei-Token für Kolokation: Backtick-Tokens, die wie Dateinamen/Pfade aussehen.
        files = set()
        for tok in re.findall(r"`([^`]+)`", body):
            for word in re.split(r"[\s,()]+", tok):
                if re.search(r"\.(py|md|cs|ts|tsx|json|sh|js|yml|yaml|editorconfig)$", word) or "/" in word:
                    files.add(word.strip(".,"))

        # Verwandt: erfasste Verwandtschaft für die Cluster-Bildung (S122). Bewusst NICHT
        # `Bezug:` mitbenutzt – das ist ein freier Querverweis (LL/CM/OBS) und sagt nichts
        # über gemeinsame Lösbarkeit. "keiner" ist die explizite Negativ-Angabe: erfasst,
        # aber keine Kante.
        verwandt = re.findall(r"OBS-S\d+-\d+", field("Zusammen-erledigen"))

        entries.append({
            "id": oid, "session": session, "sub": sub, "status": status,
            "title": title, "bezug": bezug, "files": files, "zusammen": verwandt,
            "wiedervorlage": wiedervorlage, "wv_ab": wv_ab,
            # Nur die Existenz, nicht der Inhalt: Das Feld ist beim Standardzugriff bewusst
            # verborgen (OBS-S112-8), damit es die Kandidatenbildung nicht prägt. Genau
            # deshalb braucht der Drain-Satz einen Hinweis darauf – sonst wird es vergessen.
            "vorpraegung": bool(re.search(r"^- Vorprägung:", body, flags=re.M)),
            "impact": score_from_keywords(impact, IMPACT, "Impact"),
            "freq": score_from_keywords(freq, FREQ, "Häufigkeit"),
            "impact_raw": impact.split("(")[0].strip(), "freq_raw": freq.split("(")[0].strip(),
        })
    return entries


def _fenster(status: str) -> tuple[int | None, int | None]:
    treffer = WIEDERVORLAGE_RE.match(status)
    if not treffer:
        return None, None
    if treffer.group(2) is None:
        return None, int(treffer.group(1))
    return int(treffer.group(1)), int(treffer.group(2))


def is_parked(status: str) -> bool:
    return status.upper().startswith(PARKEN)


def is_resolved(status: str) -> bool:
    s = status.upper()
    return s.startswith("UMGESETZT") or s.startswith("VERWORFEN")


def is_unknown(status: str) -> bool:
    """Status ohne Schlüsselwort (alte Form per Hand, Vertipper): weder Pool noch geparkt noch erledigt."""
    return not (status.upper().startswith("NEU") or is_parked(status) or is_resolved(status))


def is_due_parked(entry: dict, cur) -> bool:
    """Geparktes Item, dessen Wiedervorlage erreicht ist → zurück in den Drain.

    Sofort fällig (+ Warnung) sind ein geparktes Item ohne Termin und ein Item mit unbekanntem
    Status: Beide fielen sonst still aus Pool und Wiedervorlage zugleich. Fällig heißt, sie lösen
    den Drain aus und erscheinen dort – eine Warnung allein erreicht die Session-Agenda nicht, die
    nur stdout liest. cur None (Alter unbestimmbar) → datierte bleiben geparkt."""
    if is_unknown(entry["status"]):
        print(f"WARNUNG: {entry['id']} hat einen unbekannten Status '{entry['status']}' "
              f"→ als fällig behandelt.", file=sys.stderr)
        return True
    if not is_parked(entry["status"]):
        return False
    wv = entry.get("wiedervorlage")
    if wv is None:
        print(f"WARNUNG: {entry['id']} ist {PARKEN} ohne Termin "
              f"→ sofort fällig (Termin nachtragen).", file=sys.stderr)
        return True
    return cur is not None and cur >= wv
