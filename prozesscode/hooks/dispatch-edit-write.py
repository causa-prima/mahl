#!/usr/bin/env python3
"""PreToolUse-Dispatcher für den Matcher `Edit|Write` (OBS-S088-1).

Schutzziel: keines eigenen – er verteilt nur. Die Schutzziele stehen in den Checks der
`CHECKS`-Liste; hier zählt, dass ein Check sich ohne Reload hinzufügen und entfernen lässt.

Warum: Bis S113 stand jeder Check einzeln in `settings.json`. Einen Check
hinzuzufügen oder zu entfernen erforderte damit eine `settings.json`-Änderung –
und die greift erst nach einem Claude-Code-Reload. Über diesen Dispatcher ändert
sich nur noch die `CHECKS`-Liste unten: sofort wirksam, ohne Reload.

Vertrag je Check-Modul: eine Funktion `check(data: dict) -> str | None`.
`data` ist der rohe, bereits geparste Hook-Input (stdin wird hier EINMAL gelesen
und ist danach konsumiert – deshalb bekommt jeder Check das Dict übergeben,
statt selbst zu lesen). Rückgabe `None` = kein Einwand, ein String = Blockier-Grund.
Die Module behalten daneben ihr eigenes `main()` und bleiben standalone lauffähig
(nützlich für manuelles Testen); der Dispatcher nutzt es nicht.

Fail-open: Wirft ein Check, wird sein Fehler nach stderr gemeldet und der Check
übersprungen – ein defekter Check darf nie einen Edit blockieren. Das gilt je
Check einzeln, damit ein Fehler nicht die übrigen mitreißt.

Alle Checks laufen immer; ihre Gründe werden gesammelt ausgegeben statt beim
ersten Treffer abzubrechen (sonst sieht man Verletzung 2 erst, nachdem man 1
behoben hat).
"""
import json
import sys
from importlib import import_module

from .checks import guard_log

# Die Reihenfolge bestimmt, in welcher Folge mehrere Blockier-Gründe ausgegeben werden – rein
# kosmetisch, kein Vertrag: die Checks sind untereinander unabhängig, und `collect_reasons`
# führt sie alle aus. Deshalb prüft der Registry-Test auf Mengen-, nicht auf Listengleichheit.
# Hinzufügen/Entfernen wirkt sofort, ohne settings.json-Änderung und ohne Reload.
# Die Checks sind Paketmodule (S129). Der Präfix steht als Konstante, damit Tests denselben
# Namensraum ansprechen können, ohne ihn ein zweites Mal zu tippen – eine getippte Kopie
# ginge beim nächsten Umzug still auseinander.
PAKET = "prozesscode.hooks."

CHECKS = [
    "check-dependency-allowlist",
    "check-code-quality-blocking",
    "check-e2e-scenario-ref",
    "check-test-spec-ref",
    "check-feature-plan",
    "check-ref-direction",
    "check-obs-capture",
    "check-td-capture",
    "check-adr-capture",
    "check-oq-capture",
    "check-dangling-refs",
    "check-anchors",
    "check-ordinale",
    "check-edit-leerraum",
]


def collect_reasons(data: dict, ohne: frozenset[str] = frozenset()) -> list[str]:
    """Führt alle Checks aus und sammelt ihre Blockier-Gründe (fail-open je Check).

    `ohne`: Checks, die ein ausdrücklicher Schalter des Aufrufers abbestellt hat – genutzt von
    `tracker_diff` für `oq remove --trotz-verweisen`; der Hook selbst lässt nie etwas aus.
    Ein Name, den es nicht gibt, ist ein Programmierfehler und wirft: Still ignoriert liefe die
    Auslassung nach einer Umbenennung ins Leere.
    """
    unbekannt = ohne - set(CHECKS)
    if unbekannt:
        raise ValueError(f"Auszulassende Checks gibt es nicht: {', '.join(sorted(unbekannt))}")
    reasons: list[str] = []
    for name in (n for n in CHECKS if n not in ohne):
        try:
            reason = import_module(PAKET + name).check(data)
        except Exception as exc:  # noqa: BLE001 – defekter Check darf nie blockieren
            print(f"dispatch-edit-write: Fehler in {name} ({exc}) – Check übersprungen.",
                  file=sys.stderr)
            continue
        if reason:
            # Wer blockiert hat, wird protokolliert. Ein Guard, der nie feuert, ist entweder
            # kaputt oder überflüssig – und ohne Protokoll fällt beides nie auf, weil der
            # Ausfall eines Prüfmechanismus per Definition nichts auslöst. (S128)
            guard_log.protokolliere(name)
            reasons.append(reason)
    return reasons


def main() -> None:
    try:
        data = json.load(sys.stdin)
    except Exception:
        return  # kein parsbarer Input → nichts blocken

    if data.get("tool_name") not in ("Edit", "Write"):
        return

    reasons = collect_reasons(data)
    if reasons:
        separator = "\n" + "─" * 60 + "\n"
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": separator.join(reasons),
            }
        }))


if __name__ == "__main__":
    main()
