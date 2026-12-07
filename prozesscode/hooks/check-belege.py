#!/usr/bin/env python3
"""PreToolUse-Hook für Agent und SendMessage: „(geprüft: …)" gegen den Session-Verlauf prüfen.

Schutzziel: Ein Subagent bekommt kein „geprüft", hinter dem im Verlauf keine Lektüre steht. Das
fängt das gewohnheitsmäßig angehängte Kennzeichen, nicht jede ungeprüfte Aussage.

Warum (LL-S153-1): Die Belegpflicht für Nachrichten an Subagenten (Skill implementing-scenario,
Anker IMP-beleg-pflicht) wurde befolgt, das Kennzeichen war aber falsch – „(geprüft: Datei
gelesen)", gelesen waren nur das Testinventar und ein Diff-Ausschnitt. Eine Anweisung mehr hätte
daran nichts geändert, die Regel war im Kontext. Dieser Hook prüft, was sich prüfen lässt.

Je Kennzeichen, seit dem letzten Compact im Verlauf (nur eigene `assistant`-Aufrufe):
- **Datei** (Pfad oder Dateiname): gelesen per Read, Edit/Write oder einem lesenden Bash-Befehl
  auf den Pfad. Inventar, `git diff --stat` und bloßes Nennen zählen nicht.
- **Befehl** in Backticks, der mit einem bekannten Werkzeug beginnt: steht in einem Bash-Aufruf.
- **ADR-ID**: per `decisions get` abgerufen.
- **Vage** ohne Stelle („Datei gelesen", „Code", „Zeilen 34–37"): abgewiesen. Das ist ein
  Filter auf die Formen, die im Bestand vorkamen (S155 erhoben, 127 Kennzeichen-Texte) – neue
  vage Formen gehen durch.
- **Alles andere** (ein Lauf ohne Befehl, eine Rückmeldung, eine Hook-Meldung) passiert: Es ist
  aus dem Verlauf nicht prüfbar.

Grenzen: Ungekennzeichnete Aussagen, falsch gelesene Zeilen und Quellen außerhalb des Verlaufs
fängt der Hook nicht. Fail-open: Fehlt der Verlauf oder ist die Eingabe unlesbar, passiert der
Aufruf. Zu streng nach einem Compact: Aufrufe, die er behält (`preservedMessages`), und danach
wieder eingespielte Dateien zählen nicht als gelesen – folgenlos außer einem erneuten Lesen; kein
Block in den Logs bis S161 ging darauf zurück.
"""
import json
import re
import sys
from pathlib import Path

from .._session_logs import content_blocks, load_records
from .checks import guard_log

_OEFFNER = "(geprüft:"
_PFAD = re.compile(r"(?<![\w/.-])((?:[\w.-]+/)*[\w-]+\.(?:cs|tsx?|jsx?|py|md|json|feature|ya?ml))\b")
_ADR = re.compile(r"\bADR-S\d+-\d+\b")
_BACKTICK = re.compile(r"`([^`]+)`")
_WERKZEUG = re.compile(
    r"^(?:python3|git|grep|sed|cat|head|tail|awk|od|ls|find|wc|npm|dotnet|"
    r"decisions|doc|td|obs|oq|cm|lessons|anchors|[a-z]+-(?:run|test|check|stats))\b"
)
_ZEILENANGABE = re.compile(r",?\s*(?:Z\.|Zeilen?)\s*~?[\d–-]+")
_VAGE = re.compile(
    r"^(?:(?:beide |die )?(?:[\w-]*datei(?:en)?|code|abschnitt|quelle)(?: gelesen)?"
    r"|(?:gelesen|lesen)(?: (?:der|des) \w+)?(?: in dieser session)?)?$"
)
_LESEND = re.compile(r"(?:^|[|;&\s])(?:cat|sed|head|tail|grep|awk|od|git show)\s")


def _kennzeichen(text: str) -> list[str]:
    """Inhalt jedes „(geprüft: …)" – bis zur passenden schließenden Klammer."""
    funde = []
    start = text.find(_OEFFNER)
    while start != -1:
        tiefe, i = 1, start + len(_OEFFNER)
        while i < len(text) and tiefe:
            tiefe += {"(": 1, ")": -1}.get(text[i], 0)
            i += 1
        ende = i - 1 if tiefe == 0 else len(text)  # nicht geschlossen: bis zum Textende
        funde.append(text[start + len(_OEFFNER):ende].strip())
        start = text.find(_OEFFNER, i)
    return funde


def _aufrufe_seit_compact(verlauf: Path) -> list[tuple[str, dict]]:
    seit: list[dict] = []
    for record in load_records(verlauf):
        if record.get("isCompactSummary"):
            seit = []
        else:
            seit.append(record)
    # Ein abgelehnter oder gescheiterter Aufruf steht als tool_use im Log, gelaufen ist er nicht
    # (Gegenprobe am echten Verlauf, S155).
    gescheitert = {b.get("tool_use_id") for r in seit for b in content_blocks(r)
                   if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("is_error")}
    return [(b["name"], b.get("input") or {})
            for r in seit if r.get("type") == "assistant"
            for b in content_blocks(r) if isinstance(b, dict) and b.get("type") == "tool_use"
            and b.get("id") not in gescheitert]


# Ohne Ersatzwerte beim Zugriff auf die Eingaben: Claude Code schreibt `file_path` bzw. `command`
# bei diesen Werkzeugen immer; fehlt eines, wirft der Zugriff, und main() lässt durch (fail-open).
def _gelesen(stelle: str, aufrufe) -> bool:
    return any(
        (name in ("Read", "Edit", "Write") and eingabe["file_path"].endswith(stelle))
        or (name == "Bash" and stelle in eingabe["command"] and _LESEND.search(eingabe["command"]))
        for name, eingabe in aufrufe)


def _ausgefuehrt(befehl: str, aufrufe) -> bool:
    return any(name == "Bash" and befehl in eingabe["command"] for name, eingabe in aufrufe)


def _befund(kennzeichen: str, aufrufe) -> str | None:
    pfade = _PFAD.findall(kennzeichen)
    befehle = [b for b in _BACKTICK.findall(kennzeichen) if _WERKZEUG.match(b)]
    adrs = _ADR.findall(kennzeichen)
    if not (pfade or befehle or adrs):
        rest = _ZEILENANGABE.sub("", kennzeichen).strip().lower()
        return VAGE if _VAGE.match(rest) else None
    for befehl in befehle:
        if not _ausgefuehrt(befehl, aufrufe):
            return NICHT_AUSGEFUEHRT.format(stelle=befehl)
    # Ein Pfad in einem Befehl ist damit nicht gelesen (`test-inventory <datei>`); ein lesender
    # Befehl belegt ihn über _gelesen ohnehin.
    for pfad in pfade:
        if not _gelesen(pfad, aufrufe):
            return NICHT_GELESEN.format(stelle=pfad)
    for adr in adrs:
        if not _ausgefuehrt(f"decisions get {adr}", aufrufe):
            return NICHT_ABGERUFEN.format(stelle=adr)
    return None


def grund(daten: dict) -> str | None:
    """Der Deny-Grund – oder None, wenn jedes prüfbare Kennzeichen belegt ist."""
    if daten["tool_name"] == "Agent":
        text = daten["tool_input"]["prompt"]
    elif daten["tool_name"] == "SendMessage":
        # str() statt json.dumps: lässt „geprüft" unverändert (kein ü), auch in strukturierten
        # Nachrichten.
        text = str(daten["tool_input"]["message"])
    else:
        return None
    alle = _kennzeichen(text)
    verlauf = daten.get("transcript_path")
    if not alle or not verlauf or not Path(verlauf).is_file():
        return None
    aufrufe = _aufrufe_seit_compact(Path(verlauf))
    befunde = [BEFUND.format(kennzeichen=k, grund=g) for k in alle if (g := _befund(k, aufrufe))]
    return MELDUNG.format(befunde="\n".join(befunde)) if befunde else None


def main() -> None:
    try:
        text = grund(json.load(sys.stdin))
    except Exception as fehler:  # noqa: BLE001 – fail-open: ein Hook-Fehler blockt keinen Auftrag
        print(f"check-belege: übersprungen ({type(fehler).__name__}: {fehler})", file=sys.stderr)
        sys.exit(0)
    if text:
        guard_log.protokolliere("check-belege")
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": text}}))
    sys.exit(0)


VAGE = "nennt keine Stelle – Datei, Befehl in Backticks oder ADR-ID angeben"
NICHT_GELESEN = "{stelle} ist seit dem letzten Compact nicht gelesen (Read, Edit oder sed/grep/cat darauf)"
NICHT_AUSGEFUEHRT = "`{stelle}` steht seit dem letzten Compact in keinem Bash-Aufruf"
NICHT_ABGERUFEN = "{stelle} ist seit dem letzten Compact nicht per `decisions get` abgerufen"
BEFUND = "  - „{kennzeichen}“: {grund}"
MELDUNG = (
    "⛔ „(geprüft: …)“ ohne Beleg im Session-Verlauf:\n{befunde}\n"
    "Die Stelle jetzt lesen bzw. den Befehl ausführen – oder das Kennzeichen ehrlich auf "
    "„(ungeprüft)“ setzen. Regel: .claude/skills/implementing-scenario/SKILL.md#IMP-beleg-pflicht"
)


if __name__ == "__main__":
    main()
