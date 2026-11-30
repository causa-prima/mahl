#!/usr/bin/env python3
"""Stop/SubagentStop: Beendet die Prüfpause des endenden Agenten und prüft nach.
UserPromptSubmit: hebt eine liegengebliebene Pause des Hauptagenten still auf.

Schutzziel: Eine Prüfpause (`checks/pruefpause.py`) endet spätestens mit dem Turn. Ein roter
Endstand von Werkzeug-Suite, ruff oder ESLint bleibt nicht stumm, nur weil der Agent die Freigabe
nicht aufgerufen hat. Ein Hinweis, der blockt – keine Sperre: Weil die Pause VOR dem Nachprüfen
aufgehoben wird, blockt der nächste Stop nur, wenn seither wieder eine Pause begonnen hat, also
nach neuen Edits mit neuem Rot. Gewolltes Rot (RED-Phase, Rückfrage) endet beim zweiten Versuch.

Endet ein Turn ohne Stop (Abbruch durch den User), bliebe die Pause liegen und die Checks ruhten
still in den nächsten Turn hinein; der nächste Prompt hebt sie deshalb auf, ohne nachzuprüfen –
das übernimmt der nächste Edit, der wieder ungebremst prüft.

Gegen eine `agent_id`-lose SubagentStop-Eingabe abgesichert – ihr Merker wäre der des Hauptagenten.
Ein Ausfall der Ablage blockt einmal (`stop_hook_active`), nie in Schleife.
"""
import json
import sys

from .checks import guard_log, pruefpause

STOP_TEXT = ("Prüfpause beendet – Endstand der seit dem ersten Rot geänderten Dateien "
             "(Werkzeug-Suite, ruff, ESLint):\n")
STOP_NACHSATZ = ("\nBeheben – oder, ist das Rot gewollt (RED-Phase, Rückfrage an den User), den "
                 "Turn erneut beenden: Ohne weitere Edits blockt dieser Hook kein zweites Mal.")
AUSFALL = ("Prüfpause beendet, Nachprüfen gescheitert ({fehler}). Selbst prüfen: "
           "python3 -m pytest tests/, python3 -m prozesscode.ruff-run, "
           "python3 -m prozesscode.eslint-run")
UNLESBAR = "Liste der geänderten Dateien unlesbar"
_TRENNER = "\n" + "─" * 60 + "\n"


def _block(grund: str) -> str:
    return json.dumps({"decision": "block", "reason": grund})


def _nachpruefen(merker: str) -> list[str] | None:
    """Pause aufheben und nachprüfen. `None`: keine Pause. Wirft bei gestörter Ablage."""
    liste = pruefpause.dateien(merker)
    if liste is None:
        return None
    pruefpause.aufheben(merker)
    if not liste:
        raise ValueError(UNLESBAR)
    return pruefpause.pruefe(liste)


def ausgabe(daten: dict) -> str | None:
    """Was der Hook ausgibt – `None` heißt: Turn darf enden bzw. Prompt geht durch."""
    ereignis = daten.get("hook_event_name")
    if ereignis == "SubagentStop" and not daten.get("agent_id"):
        return None
    merker = pruefpause.merker(daten)
    if merker is None:
        return None
    if ereignis == "UserPromptSubmit":
        try:
            pruefpause.aufheben(merker)
        except OSError:
            pass  # nur Aufräumen; ein Fehler hier darf keinen Prompt aufhalten
        return None
    try:
        befunde = _nachpruefen(merker)
    except Exception as e:  # noqa: BLE001 – ein Ausfall wird gemeldet, nie verschluckt
        return None if daten.get("stop_hook_active") else _block(AUSFALL.format(fehler=e))
    if not befunde:
        return None
    guard_log.protokolliere("pruefpause-ende")
    return _block(STOP_TEXT + _TRENNER.join(befunde) + STOP_NACHSATZ)


def main() -> None:
    try:
        daten = json.load(sys.stdin)
    except ValueError:
        return
    text = ausgabe(daten) if isinstance(daten, dict) else None
    if text is not None:
        print(text)


if __name__ == "__main__":
    main()
