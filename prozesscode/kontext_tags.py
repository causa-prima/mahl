#!/usr/bin/env python3
"""Erlaubte Kontext-Tags – die Liste für den Schreibpfad der OBS.

Die Tag-Liste lebt in `docs/kaizen/process.md`, Abschnitt `## Kontext-Tags`, und wird von
dort **gelesen** statt im Code dupliziert: `obs.py` validiert neue Einträge gegen sie (Meldung
im Moment der Entstehung). Ein neuer Tag entsteht damit durch Ergänzen der Tabelle, nicht
durch einen Code-Edit.

Warum überhaupt geprüft wird: Ein Tag außerhalb der Liste fällt mit keinem anderen zusammen –
wer OBS nach Kontext sichtet, sieht den Eintrag nie neben seinesgleichen. Der Ausfall wäre
still: Nichts schlägt fehl, es fehlt nur ein Treffer.
"""
import re
from pathlib import Path


from .repo_kontext import repo_root  # noqa: E402

PROCESS_FILE = "docs/kaizen/process.md"
_ABSCHNITT = re.compile(r"^## Kontext-Tags\s*$(.*?)^## ", re.M | re.S)
_ZEILE = re.compile(r"^\|\s*`([^`]+)`\s*\|", re.M)

# Platzhalter aus Format-Vorlagen (Datei-Header, Archiv-Header). Sie stehen in den
# Dokumenten als Ausfüllhilfe und sind keine Verstöße.
PLATZHALTER = frozenset({"KONTEXT", "–", "-", "", "<Tags oder –>",
                         "<Kontext-Tag aus process.md>"})


class TabelleFehlt(RuntimeError):
    """Die Tag-Tabelle ist nicht auffindbar oder leer.

    Eigener Fehler statt einer leeren Liste: Ein Prüfer, der nichts zu prüfen hat, meldet
    nie einen Verstoß und fällt damit lautlos aus – genau der Zustand, den er verhindern soll.
    """


def process_path(root: Path | None = None) -> Path:
    return (root or repo_root()) / PROCESS_FILE


def erlaubte(root: Path | None = None) -> tuple[str, ...]:
    """Die Tags aus der Tabelle in `process.md`, in Dokumentreihenfolge."""
    pfad = process_path(root)
    try:
        text = pfad.read_text(encoding="utf-8")
    except OSError as fehler:
        raise TabelleFehlt(f"{pfad} nicht lesbar: {fehler}") from fehler

    abschnitt = _ABSCHNITT.search(text)
    if abschnitt is None:
        raise TabelleFehlt(f"Abschnitt '## Kontext-Tags' fehlt in {pfad}")
    tags = tuple(_ZEILE.findall(abschnitt.group(1)))
    if not tags:
        raise TabelleFehlt(f"Abschnitt '## Kontext-Tags' in {pfad} enthält keine Tag-Zeilen")
    return tags


def zerlege(rohwert: str) -> list[str]:
    """Kontext-Feld → einzelne Tags. Mehrfach-Tags sind kommasepariert (CM-Format)."""
    return [t.strip() for t in rohwert.split(",") if t.strip()]


def unbekannte(rohwert: str, erlaubt: tuple[str, ...]) -> list[str]:
    """Die Tags aus `rohwert`, die weder erlaubt noch Platzhalter sind."""
    return [t for t in zerlege(rohwert) if t not in erlaubt and t not in PLATZHALTER]
