"""Welche Regeln waren seit dem letzten Compact im Kontext? – Beleg für die Ursache eines Defekts.

Beim Erfassen eines Defekts wird die Ursache am Session-Log belegt, nicht geschätzt
(`docs/kaizen/process.md`, KPR-ursache): NICHT IM KONTEXT gegenüber IM KONTEXT, NICHT ANGEWENDET.
Von Hand kostete das rund zehn Aufrufe je Eintrag. Dieses Werkzeug liest den Log eines Agenten
(Hauptsession oder Subagent) und nennt je Regel-Anker, ob und wo sein Abschnitt in den Kontext kam.

Geladen heißt: Die Anker-Zeile `<a id="…"></a>` stand am Zeilenanfang in einem Text, den das
Modell zu sehen bekam – ein Werkzeug-Ergebnis (Read, `doc get`, cat …), ein geladener Skill, eine
Nachricht oder ein Anhang (Session-Start-Blöcke, Hook-Hinweise, nach einem Compact wieder
eingespielte Skills und Dateien). Nicht am Zeilenanfang steht sie in `grep -n`-Treffern und in
eingerückten Beispielen; beide bringen den Abschnitt nicht mit.

Was als Text des Modells zählt (gemessen an Logs von Claude Code 2.1.285 bis 2.1.337):
- Anhänge nur mit `rendered`. Andere Felder sehen dem Inhalt ähnlich, erreichen das Modell aber
  nicht – `prompt_snapshot` trägt bis zu 86 KB, ohne gerendert zu werden. Nach einem Compact
  spielt Claude Code Skills gekappt wieder ein (rund 20.000 Zeichen); was dahinter stand, fehlt
  in `rendered` und gilt zu Recht als nicht geladen.
- Werkzeug-Ergebnisse, wie sie im Log stehen. Lagert Claude Code eine große Ausgabe aus, steht
  dort nur die Vorschau – so viel sah auch das Modell.
- Eigener Text des Agenten lädt nichts, ebenso `api-request-blob` (wiederholt nur Nachrichten).

Compact: Ab `system`/`compact_boundary` zählt nur, was danach kam, und die Nachrichten, die
Claude Code laut `preservedMessages` behielt. Ältere Logs kennen nur den Record mit
`isCompactSummary`; dann setzt er zurück.

Grenzen: Ein Abschnitt, der nur teilweise gelesen wurde, gilt als geladen, sobald seine
Anker-Zeile dabei war – die Ausgabe nennt dafür bei Read den Zeilenbereich. Eine Regel, die ein
Auftrag in eigenen Worten wiedergibt, erkennt das Werkzeug nicht; nennt er den Anker, steht das
als „nur genannt" da.

Beispiele:
  python3 -m prozesscode.regelquellen 953d2ef2 --anker KZN-takt --bis 1394
  python3 -m prozesscode.regelquellen 953d2ef2 --agent a0386 --anker CGP-echtes-artefakt
  python3 -m prozesscode.regelquellen 953d2ef2 --bis 1394          # alle Quellen mit Ankern
"""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import NamedTuple

from . import anchors
from ._cli import Parser
from ._session_logs import block_text, project_log_dir, relative_path

_GELADEN_RE = re.compile(rf'^(?:[ \t]*\d+(?:\t|→))?<a id="({anchors._ANKER})"></a>', re.M)
_SKILL_KOPF = "Base directory for this skill:"
_BEFEHL_MAX = 80


class Quelle(NamedTuple):
    zeile: int
    art: str
    text: str


class Auswertung(NamedTuple):
    compact: int | None
    quellen: list[Quelle]
    ohne_rendered: bool


def geladene_anker(text: str) -> list[str]:
    """Anker, deren Zeile am Zeilenanfang steht – in Reihenfolge, ohne Wiederholung."""
    return list(dict.fromkeys(_GELADEN_RE.findall(text)))


def genannt(anker: str, text: str) -> bool:
    """Nennt der Text den Anker ganz – `KPR-drain` nicht in `KPR-drain-alt`."""
    return re.search(rf"(?<![\w-]){re.escape(anker)}(?![\w-])", text) is not None


def skill_name(record: dict, text: str) -> str | None:
    """Name des Skills, den diese Nachricht lädt – None, wenn sie keinen lädt."""
    if record.get("isMeta") and text.startswith(_SKILL_KOPF):
        return Path(text[len(_SKILL_KOPF):].splitlines()[0].strip()).name
    return None


def _records(pfad: Path, bis: int | None):
    with open(pfad, encoding="utf-8", errors="replace") as handle:
        for nr, zeile in enumerate(handle, start=1):
            if bis is not None and nr > bis:
                return
            try:
                record = json.loads(zeile)
            except json.JSONDecodeError:
                continue
            if isinstance(record, dict):
                yield nr, record


def _werkzeug_art(name: str, eingabe: dict) -> str:
    if name == "Read":
        art = f"Read {relative_path(eingabe.get('file_path', '?'))}"
        offset, limit = eingabe.get("offset"), eingabe.get("limit")
        if offset or limit:
            von = offset or 1
            art += f" Z. {von}–{von + limit - 1}" if limit else f" Z. {von}–"
        return art
    if name == "Bash":
        befehl = eingabe.get("command", "")
        return f"Bash `{befehl if len(befehl) <= _BEFEHL_MAX else befehl[:_BEFEHL_MAX] + '…'}`"
    return name


def _text_art(record: dict, text: str, auftrag_offen: bool) -> str:
    if record.get("isCompactSummary"):
        return "Compact-Zusammenfassung"
    if (skill := skill_name(record, text)) is not None:
        return f"Skill {skill}"
    return "Auftrag" if record.get("isSidechain") and auftrag_offen else "Nachricht"


def _aus_nachricht(nr: int, record: dict, werkzeuge: dict, auftrag_offen: bool) -> list[Quelle]:
    inhalt = (record.get("message") or {}).get("content") or []
    bloecke = [{"type": "text", "text": inhalt}] if isinstance(inhalt, str) else inhalt
    quellen = [Quelle(nr, _werkzeug_art(*werkzeuge.get(b.get("tool_use_id"), ("?", {}))), block_text(b))
               for b in bloecke if isinstance(b, dict) and b.get("type") == "tool_result"]
    text = "\n".join(block_text(b) for b in bloecke if isinstance(b, dict) and b.get("type") == "text")
    if text:
        quellen.append(Quelle(nr, _text_art(record, text, auftrag_offen), text))
    return quellen


def _aus_anhang(nr: int, record: dict) -> Quelle:
    anhang = record.get("attachment") or {}
    art = f"Hook {anhang['hookName']}" if anhang.get("hookName") else f"Anhang {anhang.get('type')}"
    text = "\n".join(r["content"] for r in record["rendered"]
                     if isinstance(r, dict) and isinstance(r.get("content"), str))
    return Quelle(nr, art, text)


def _ist_grenze(record: dict) -> bool:
    return record.get("type") == "system" and record.get("subtype") == "compact_boundary"


def _erhalten(grenze: dict) -> set[str]:
    return set(((grenze.get("compactMetadata") or {}).get("preservedMessages") or {}).get("allUuids") or [])


def auswerten(pfad: Path, bis: int | None, seit_compact: bool = True) -> Auswertung:
    """Was seit dem letzten Compact (bis zur Zeile `bis`) in den Kontext des Agenten kam.

    `seit_compact=False`: alles, was die Session über in den Kontext kam – die Frage der
    Regel-Inventur („wurde die Regel überhaupt geladen?") statt der eines Defekts.
    """
    records = list(_records(pfad, bis))
    # Logs mit Compact-Grenze tragen danach auch die Zusammenfassung; nur ältere Logs ohne Grenze
    # markieren den Compact allein mit ihr.
    mit_grenze = any(_ist_grenze(r) for _, r in records)
    compact, auftrag_offen, anhang_gesehen, gerendert_gesehen = None, True, False, False
    seit: list[tuple[str | None, Quelle]] = []
    werkzeuge: dict[str, tuple[str, dict]] = {}
    for nr, record in records:
        art = record.get("type")
        if seit_compact and (_ist_grenze(record) if mit_grenze else record.get("isCompactSummary")):
            erhalten = _erhalten(record)
            seit, compact = [(uuid, q) for uuid, q in seit if uuid in erhalten], nr
        if art == "assistant":
            for b in (record.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    werkzeuge[b.get("id")] = (b.get("name"), b.get("input") or {})
        elif art == "user":
            neu = _aus_nachricht(nr, record, werkzeuge, auftrag_offen)
            auftrag_offen = auftrag_offen and not any(q.art == "Auftrag" for q in neu)
            seit += [(record.get("uuid"), q) for q in neu]
        elif art == "attachment":
            anhang_gesehen = True
            if isinstance(record.get("rendered"), list):
                gerendert_gesehen = True
                seit.append((record.get("uuid"), _aus_anhang(nr, record)))
    return Auswertung(compact, [q for _, q in seit], anhang_gesehen and not gerendert_gesehen)


def befund(anker: str, auswertung: Auswertung, datei: str) -> str:
    """Eine Zeile: geladen (mit letzter Ladestelle) oder nicht (mit Compact und bloßer Nennung)."""
    laden = [q for q in auswertung.quellen if anker in geladene_anker(q.text)]
    if laden:
        letzte = laden[-1]
        weitere = WEITERE.format(n=len(laden) - 1) if len(laden) > 1 else ""
        return GELADEN.format(anker=anker, stelle=f"{datei}:{letzte.zeile} {letzte.art}", weitere=weitere)
    nennung = next((q for q in auswertung.quellen if genannt(anker, q.text)), None)
    nennung_text = GENANNT.format(stelle=f"{datei}:{nennung.zeile} {nennung.art}") if nennung else ""
    return NICHT_GELADEN.format(anker=anker, seit=_seit(auswertung), genannt=nennung_text)


def _seit(auswertung: Auswertung) -> str:
    return SEIT_COMPACT.format(zeile=auswertung.compact) if auswertung.compact else SEIT_BEGINN


def bekannte_anker() -> set[str]:
    return set(anchors.index(anchors.lies_bestand()))


class _Abbruch(Exception):
    pass


def _eindeutig(verzeichnis: Path, praefix: str, muster: str) -> Path:
    treffer = sorted(verzeichnis.glob(f"{praefix}*.jsonl"))
    if not treffer:
        raise _Abbruch(KEINE_SESSION.format(muster=muster))
    if len(treffer) > 1:
        raise _Abbruch(MEHRDEUTIG.format(muster=muster, treffer=", ".join(t.name for t in treffer)))
    return treffer[0]


def _log_pfad(session: str, agent: str | None) -> Path:
    haupt = Path(session) if Path(session).is_file() else _eindeutig(project_log_dir(), session, session)
    if agent is None:
        return haupt
    return _eindeutig(haupt.parent / haupt.stem / "subagents", f"agent-{agent}",
                      f"{haupt.stem}/subagents/agent-{agent}")


def _ausgabe(pfad: Path, args) -> list[str]:
    auswertung = auswerten(pfad, args.bis)
    bis = BIS.format(zeile=args.bis) if args.bis is not None else ""
    zeilen = [KOPF.format(datei=pfad.name, seit=_seit(auswertung), bis=bis)]
    if args.anker:
        zeilen += [befund(a, auswertung, pfad.name) for a in args.anker]
    else:
        zeilen += [QUELLE.format(zeile=q.zeile, art=q.art, anker=", ".join(geladene_anker(q.text)))
                   for q in auswertung.quellen if geladene_anker(q.text)]
    if auswertung.ohne_rendered:
        zeilen.append(OHNE_RENDERED)
    return zeilen


def main() -> int:
    kopf, rest = __doc__.split("\n", 1)
    # Der Rest des Docstrings trägt die Grenzen des Werkzeugs – process.md verweist auf --help.
    parser = Parser(description=kopf, epilog=rest,
                    formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("session", help="Session-ID oder ihr Anfang, oder Pfad zu einer .jsonl")
    parser.add_argument("--agent", help="Subagent: Anfang seiner ID (agent-<id>.jsonl unter der Session)")
    parser.add_argument("--bis", type=int, help="nur bis zu dieser Log-Zeile (z.B. die Zeile des Defekts)")
    parser.add_argument("--anker", action="append", help="Regel-Anker bewerten (wiederholbar)")
    args = parser.parse_args()
    try:
        unbekannt = [a for a in args.anker or [] if a not in bekannte_anker()]
        if unbekannt:
            raise _Abbruch(UNBEKANNT.format(anker=unbekannt[0]))
        print("\n".join(_ausgabe(_log_pfad(args.session, args.agent), args)))
    except _Abbruch as abbruch:
        print(abbruch, file=sys.stderr)
        return 2
    return 0


KOPF = "{datei} – Regelquellen seit {seit}{bis}:"
SEIT_BEGINN = "Session-Beginn (kein Compact)"
SEIT_COMPACT = "dem Compact in Zeile {zeile}"
BIS = " bis Zeile {zeile}"
QUELLE = "  :{zeile:<6} {art} — {anker}"
GELADEN = "{anker}: geladen – {stelle}{weitere}"
WEITERE = " (davor {n}× geladen)"
NICHT_GELADEN = "{anker}: nicht geladen seit {seit}{genannt}"
GENANNT = "; nur genannt: {stelle}"
OHNE_RENDERED = (
    "⚠ Kein Anhang dieses Logs trägt `rendered` (älteres Format) – Session-Start-Blöcke, Hook-Hinweise "
    "und wieder eingespielte Skills sind nicht ausgewertet; „nicht geladen“ ist hier kein Beleg.")
KEINE_SESSION = ("Kein Log zu „{muster}“ – Sessions: python3 ~/.claude/skills/recall-session/scripts/"
                 "recall.py sessions")
MEHRDEUTIG = "„{muster}“ ist mehrdeutig: {treffer} – mehr Zeichen der ID angeben."
UNBEKANNT = "Anker {anker} ist im Repo nicht definiert – Schreibweise prüfen: python3 -m prozesscode.anchors list"


if __name__ == "__main__":
    sys.exit(main())
