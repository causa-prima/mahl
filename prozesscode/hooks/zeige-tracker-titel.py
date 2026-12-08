#!/usr/bin/env python3
"""MessageDisplay: In der Anzeige einer Antwort trägt jede Tracker-ID ihren Titel.

Schutzziel: Der User muss keine Tracker-ID nachschlagen, um sie einzuordnen – gegen das Versehen,
eine ID ohne Titel zu nennen (Regel „Eine Tracker-ID nie unerklärt nennen" in principles.md). Gegen eine
gezielte Umgehung schützt er nicht und muss es nicht: Er ändert nur die Anzeige, nicht das Gespräch.

Nur die Anzeige: Das gespeicherte Gespräch und was das Modell sieht, bleiben unberührt
(Vertrag von MessageDisplay). Was ersetzt wird und was nicht, steht in `tracker_titel`.

Die Antwort kommt in Schüben ganzer Zeilen; ein Code-Block kann über mehrere reichen (belegt
S163). Den offenen Code-Zaun merkt sich der Hook je Antwort in einer Datei, die der letzte
Schub (`final`) wieder abräumt. Bricht eine Antwort ab, bleibt eine kleine Datei liegen – sie
stört nicht, weil jede Antwort eine eigene `message_id` hat.

Ein Fehler (unlesbare Quelle, gestörte Ablage) bricht den Hook laut ab, statt still die
unveränderte Anzeige zu liefern: Ein Leser, der ein Format nicht mehr kennt, fiele sonst nie auf.
"""
import json
import re
import sys
from pathlib import Path

from ..tracker_titel import ID_RE, anreichern, titel_index

ROOT = Path(__file__).resolve().parents[2]
VERZEICHNIS = ROOT / ".claude" / "tmp" / "tracker-titel"


def _ablage(message_id: str) -> Path:
    return VERZEICHNIS / (re.sub(r"[^A-Za-z0-9_-]", "", message_id) + ".json")


def ausgabe(daten: dict) -> str | None:
    """Die Hook-Antwort – `None` heißt: Anzeige unverändert."""
    if daten.get("hook_event_name") != "MessageDisplay":
        return None
    delta = daten.get("delta") or ""  # pragma: no mutate – jeder Ersatz ohne ID wirkt wie ""
    ablage = _ablage(str(daten.get("message_id")))
    zaun = json.loads(ablage.read_bytes()) if ablage.is_file() else None
    index = titel_index() if ID_RE.search(delta) else {}
    neu, zaun = anreichern(delta, index, zaun)
    if daten.get("final") or zaun is None:
        ablage.unlink(missing_ok=True)
    else:
        VERZEICHNIS.mkdir(parents=True, exist_ok=True)
        ablage.write_bytes(json.dumps(zaun).encode())
    if neu == delta:
        return None
    return json.dumps({"hookSpecificOutput": {"hookEventName": "MessageDisplay",
                                              "displayContent": neu}})


def main() -> None:
    text = ausgabe(json.load(sys.stdin))
    if text is not None:
        print(text)


if __name__ == "__main__":
    main()
