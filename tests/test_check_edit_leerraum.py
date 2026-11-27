"""Tests für check-edit-leerraum.py – Edit, dessen new_string auf Leerzeichen oder Tab endet.

LL-S154-4: Claude Code schreibt den Leerraum am Ende von `new_string` nicht in die Datei,
`old_string` vergleicht dagegen exakt (gemessen S154 und S155). Aus `"Items" (` wurde so
`"Items"(`. Der Check blockt genau diesen Fall: Leerraum ganz am Ende, der an den folgenden Text
stoßen würde. Leerraum am Ende innerer Zeilen geht ebenfalls verloren, steht aber vor einem
Zeilenumbruch und richtet dort keinen Schaden an.
"""
from importlib import import_module

import pytest

hook = import_module("prozesscode.hooks.check-edit-leerraum")


def _edit(new_string: str, old_string: str = "alt") -> dict:
    return {"tool_name": "Edit",
            "tool_input": {"file_path": "Infrastructure/Migrations/X.cs",
                           "old_string": old_string, "new_string": new_string}}


@pytest.mark.aufrufpfad("check-edit-leerraum")
@pytest.mark.parametrize("new_string", ['"ShoppingListItems" ', "wert\t", "a\nb  "])
def test_leerraum_am_ende_von_new_string_blockt(new_string):
    assert hook.check(_edit(new_string)) == hook.MELDUNG


@pytest.mark.parametrize("new_string", [
    '"ShoppingListItems" (',
    "zeile\n",
    "\teingerueckt",
    "innen  \nende",
    "",
])
def test_ohne_leerraum_am_ende_passiert(new_string):
    assert hook.check(_edit(new_string)) is None


@pytest.mark.parametrize("old_string, new_string", [
    ('"Alt" ', '"ShoppingListItems"'),
    ("wert\t", "neu"),
])
def test_verschluckter_leerraum_aus_old_string_blockt(old_string, new_string):
    """Der Leerraum am Ende von new_string ist schon im Hook-Input weg (Live-Gegenprobe S155);
    sichtbar bleibt er nur im exakt verglichenen old_string – der Fall von LL-S154-4."""
    assert hook.check(_edit(new_string, old_string=old_string)) == hook.MELDUNG


@pytest.mark.parametrize("old_string, new_string", [
    ("weg ", ""),
    ('"Alt" (', '"Neu" ('),
    ("a", "b"),
])
def test_loeschen_oder_ohne_leerraum_im_alten_text_passiert(old_string, new_string):
    assert hook.check(_edit(new_string, old_string=old_string)) is None


def test_leerraum_im_hook_input_meldet_sich_fuer_die_durchsicht(monkeypatch):
    """Heute kommt er nie an (Live-Gegenprobe S155). Kommt er doch, hat Claude Code sein
    Verhalten geändert – der eigene Protokollname macht das in guard-stats sichtbar."""
    gemeldet = []
    monkeypatch.setattr(hook.guard_log, "protokolliere", gemeldet.append)
    hook.check(_edit("wert "))
    hook.check(_edit('"Neu"', old_string='"Alt" '))
    assert gemeldet == ["check-edit-leerraum:leerraum-im-hook-input"]


def test_write_ist_nicht_betroffen():
    """Am Dateiende stößt nichts an – der Verlust schadet dort nicht."""
    daten = {"tool_name": "Write",
             "tool_input": {"file_path": "x.md", "content": "text "}}
    assert hook.check(daten) is None


def test_ist_im_dispatcher_registriert():
    """Aufrufpfad: ohne Eintrag in dispatch-edit-write.CHECKS liefe der Check nie."""
    dispatcher = import_module("prozesscode.hooks.dispatch-edit-write")
    assert hook.MELDUNG in dispatcher.collect_reasons(_edit("wert "))
