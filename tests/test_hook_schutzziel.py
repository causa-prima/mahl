"""Jeder Hook nennt im Docstring sein Schutzziel – in einer Zeile `Schutzziel: …`.

Warum: Wer einen Guard ändert, braucht dessen Absicht. Fehlt sie, wird sie aus dem Moment
erschlossen – etwa eine Sperre gegen gezielte Umgehung gehärtet, die nur Versehen abfangen soll.
Den Docstring liest, wer den Hook ändert. Geprüft wird nur, dass die Zeile da ist, nicht ob sie
stimmt.
"""
import ast
import re
from pathlib import Path

import pytest

_HOOKS = sorted(p for p in (Path(__file__).parent.parent / "prozesscode" / "hooks").glob("*.py")
                if not p.name.startswith("_"))
_ZEILE = re.compile(r"^Schutzziel: \S", re.MULTILINE)


def test_der_bestand_wird_gefunden():
    """Gegenprobe für den Glob: Fände er nichts, wäre der Test unten stumm grün."""
    assert len(_HOOKS) >= 20


@pytest.mark.parametrize("hook", _HOOKS, ids=lambda p: p.name)
def test_jeder_hook_nennt_sein_schutzziel(hook):
    docstring = ast.get_docstring(ast.parse(hook.read_text(encoding="utf-8"))) or ""
    assert _ZEILE.search(docstring), (
        f"{hook.name}: Docstring ohne Zeile „Schutzziel: …\" – was schützt der Hook, und wovor "
        f"(Versehen oder gezielte Umgehung)? Unklar → beim User nachfragen, nicht erschließen.")
