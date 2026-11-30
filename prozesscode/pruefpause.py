"""Prüfpause aufheben: prüft die seit dem ersten Rot geänderten Dateien sofort nach.

    python3 -m prozesscode.pruefpause <merker>

Den Merker nennt der Hinweis, mit dem die Pause beginnt. Grün → Pause aufgehoben, Exit 0. Rot →
Befund, die Pause bleibt (weitere Edits werden weiter vorgemerkt), Exit 1. Ohne Aufruf hebt der
Stop-Hook die Pause am Turn-Ende auf. Mechanik: `prozesscode/hooks/checks/pruefpause.py`.
"""
import sys

from prozesscode.hooks.checks import pruefpause

from ._cli import Parser

GRUEN = "✓ Suite, ruff und ESLint grün – Prüfpause aufgehoben."
BLEIBT = "Prüfpause bleibt. Nach dem Beheben erneut aufrufen; sonst prüft der Stop-Hook am Turn-Ende."
KEINE = "Keine Prüfpause unter {merker} – nichts zu tun."
UNLESBAR = ("Prüfpause aufgehoben, ihre Dateiliste war unlesbar. Selbst prüfen: "
            "python3 -m pytest tests/, python3 -m prozesscode.ruff-run, "
            "python3 -m prozesscode.eslint-run")
_TRENNER = "\n" + "─" * 60 + "\n"
_BESCHREIBUNG = __doc__.splitlines()[0]
_HILFE_MERKER = "Name der Pause, steht im Hinweis bei ihrem Beginn"


def main() -> None:
    parser = Parser(description=_BESCHREIBUNG)
    parser.add_argument("merker", help=_HILFE_MERKER)
    merker = parser.parse_args().merker

    liste = pruefpause.dateien(merker)
    if liste is None:
        print(KEINE.format(merker=merker))
        return
    if not liste:
        pruefpause.aufheben(merker)
        print(UNLESBAR)
        sys.exit(1)
    befunde = pruefpause.pruefe(liste)
    if befunde:
        print(_TRENNER.join(befunde))
        print(BLEIBT)
        sys.exit(1)
    pruefpause.aufheben(merker)
    print(GRUEN)


if __name__ == "__main__":
    main()
