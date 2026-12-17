"""Tests für cm.py – Maßnahmen einzeln abrufen und auflisten (OBS-S136-2).

Gegen das echte Artefakt (CGP-echtes-artefakt): `countermeasures.md` hat Kopf, Vorlage im
Eintragsformat und drei Status-Abschnitte – genau die Form, an der ein Parser scheitern kann.
Die erwarteten IDs werden aus der Datei selbst gelesen, damit eine Retro die Tests nicht bricht.
"""
import re
from importlib import import_module

import pytest

from conftest import cli_aufruf

cm = import_module("prozesscode.cm")

_KOPFZEILE = re.compile(r"^### (CM-S\d{3}-\d+) ", re.M)


def _bestand() -> str:
    return cm.cm_path().read_text(encoding="utf-8")


def _status_von(text: str, cm_id: str) -> str:
    block = text[text.index(f"### {cm_id} "):]
    return re.search(r"\*\*Status:\*\*\s*([^|*]+?)\s*\|", block).group(1)


def _gelistete_ids(ausgabe: str) -> list[str]:
    return re.findall(r"^(CM-S\d{3}-\d+)\s", ausgabe, re.M)


@pytest.mark.aufrufpfad("cm")
def test_list_nennt_jede_massnahme_der_datei_genau_einmal(monkeypatch, capsys):
    # // Given die echte Maßnahmen-Datei
    erwartet = _KOPFZEILE.findall(_bestand())
    # // When alle Maßnahmen gelistet werden
    assert cli_aufruf(monkeypatch, cm, "list") == 0
    # // Then steht jede ID genau einmal da, auch die mit seltenem Status (OBSOLET)
    assert _gelistete_ids(capsys.readouterr().out) == erwartet


def test_list_zeigt_status_und_titel(monkeypatch, capsys):
    # // Given eine Maßnahme der echten Datei
    text = _bestand()
    cm_id = _KOPFZEILE.findall(text)[0]
    titel = re.search(rf"^### {cm_id} [–-] (.+)$", text, re.M).group(1).strip()
    # // When gelistet wird
    cli_aufruf(monkeypatch, cm, "list")
    # // Then trägt ihre Zeile Status und Titel
    [zeile] = [z for z in capsys.readouterr().out.splitlines() if z.startswith(cm_id)]
    assert _status_von(text, cm_id) in zeile
    assert zeile.endswith(titel)


def test_list_filtert_nach_status(monkeypatch, capsys):
    # // Given die echte Datei mit aktiven und bewährten Maßnahmen
    text = _bestand()
    aktiv = [i for i in _KOPFZEILE.findall(text) if _status_von(text, i) == "AKTIV"]
    # // When nur die aktiven gelistet werden (Groß-/Kleinschreibung egal)
    cli_aufruf(monkeypatch, cm, "list", "--status", "aktiv")
    # // Then stehen genau sie da
    assert _gelistete_ids(capsys.readouterr().out) == aktiv


def test_get_liefert_den_eintrag_bis_vor_die_naechste_ueberschrift(monkeypatch, capsys):
    # // Given zwei aufeinanderfolgende Maßnahmen
    erste, zweite = _KOPFZEILE.findall(_bestand())[:2]
    # // When die erste abgerufen wird
    assert cli_aufruf(monkeypatch, cm, "get", erste) == 0
    ausgabe = capsys.readouterr().out
    # // Then beginnt die Ausgabe mit ihrer Kopfzeile und endet vor der nächsten
    assert ausgabe.startswith(f"### {erste} ")
    assert f"### {zweite} " not in ausgabe
    assert "**Status:**" in ausgabe
    #   und ohne die Leerzeilen, die in der Datei vor der nächsten Überschrift stehen
    assert not ausgabe.endswith("\n\n")


def test_list_ohne_treffer_nennt_den_status_und_scheitert(monkeypatch, capsys):
    # // When nach einem Status gefiltert wird, den keine Maßnahme trägt
    assert cli_aufruf(monkeypatch, cm, "list", "--status", "VERTIPPT") == 1
    # // Then bleibt die Ausgabe leer, und die Fehlermeldung nennt den Status
    ausgabe = capsys.readouterr()
    assert ausgabe.out == ""
    assert "VERTIPPT" in ausgabe.err


def test_ohne_befehl_zeigt_die_befehle_statt_abzustuerzen(monkeypatch, capsys):
    # // When das Werkzeug ohne Befehl aufgerufen wird
    # // Then endet es als Bedienfehler (argparse), der die Befehle nennt
    assert cli_aufruf(monkeypatch, cm) == 2
    assert "list" in capsys.readouterr().err


def test_eintrag_ohne_statuszeile_wird_mit_fragezeichen_gelistet():
    # // Given ein Eintrag, dem die Statuszeile fehlt (Tippfehler in der Retro)
    text = "### CM-S001-1 – Ohne Status\n\nNur Text.\n"
    # // When er gelesen wird
    [(cm_id, titel, status, _block)] = cm.eintraege(text)
    # // Then bleibt er in der Liste, mit sichtbar unbekanntem Status
    assert (cm_id, titel, status) == ("CM-S001-1", "Ohne Status", "?")


_LL_NEU = (
    "## Session 160\n\n"
    "- **LL-S160-2 – Kausalaussage ungemessen weitergegeben**\n"
    "  Quelle: Orchestrator\n"
    "  Stufe: DURCHGERUTSCHT seit S160 (an den User)\n"
    "  Fehlgriff: UNGEPRÜFT\n"
    "  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Log)\n"
    "  CM-Bezug: CM-S064-1\n"
)
_LL_ALT = (
    "## Session 85\n\n"
    "- **[MITTEL] [PROZESS] [Doku] LL-S085-1 – Doku-Form am Zielort ausrichten**\n"
    "  Quelle: User\n"
    "  Was: …\n"
)
_OBS = (
    "## OBS-S154-2 – Guard blockt git rm\n"
    "- Quelle: Subagent\n"
    "- Status: UMGESETZT (S169)\n"
)
_MASSNAHME = (
    "### CM-S064-1 – Tool-Verhalten als Wissen\n"
    "**Status:** AKTIV | **Seit:** S064\n"
    "**Rückfälle:** LL-S160-2, LL-S085-1, OBS-S154-2, S169 selbst gefangen – Satz, mit Komma\n"
)


def test_rueckfaelle_werden_aus_lesson_und_beobachtung_aufgeloest():
    # // Given eine Maßnahme mit Rückfällen aus neuer Lesson, alter Lesson und Beobachtung
    # // When ihre Rückfälle aufgelöst werden
    zeilen = cm.rueckfall_zeilen(_MASSNAHME, [_LL_ALT, _LL_NEU], [_OBS])
    # // Then steht je ID eine Zeile da – mit den Merkmalen, die der Eintrag trägt
    assert zeilen == [
        "- LL-S160-2 – Kausalaussage ungemessen weitergegeben · DURCHGERUTSCHT seit S160 "
        "(an den User) · UNGEPRÜFT · IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation",
        "- LL-S085-1 – Doku-Form am Zielort ausrichten",
        "- OBS-S154-2 – Guard blockt git rm · UMGESETZT (S169)",
    ]


def test_unbekannter_rueckfall_wird_genannt_statt_abzubrechen():
    # // Given ein Rückfall, dessen Eintrag nirgends steht
    block = "### CM-S001-1 – X\n**Rückfälle:** LL-S999-9, OBS-S999-9\n"
    # // When aufgelöst
    # // Then bleibt die Zeile, mit dem Hinweis, dass der Eintrag fehlt
    assert cm.rueckfall_zeilen(block, [_LL_NEU], [_OBS]) == ["- LL-S999-9 – nicht gefunden",
                                                             "- OBS-S999-9 – nicht gefunden"]


def test_eintraege_ohne_titel_oder_status_werden_trotzdem_genannt():
    # // Given eine Lesson, deren Kopf den Titel nicht mit Gedankenstrich trägt, und eine
    # // Beobachtung ohne Status-Zeile
    lesson = "## Session 70\n\n- **LL-S070-1** Titel ohne Gedankenstrich\n  Quelle: User\n"
    obs = "## OBS-S070-2 – Ohne Status\n- Quelle: User\n"
    block = "### CM-S001-1 – X\n**Rückfälle:** LL-S070-1, OBS-S070-2\n"
    # // Then steht der Titel als ? da, der Status fehlt ohne Trenner
    assert cm.rueckfall_zeilen(block, [lesson], [obs]) == ["- LL-S070-1 – ?", "- OBS-S070-2 – Ohne Status"]


def test_massnahme_ohne_rueckfaelle_hat_keine_zeilen():
    # // Given eine Maßnahme ohne Feld Rückfälle, die aber im Text eine Lesson nennt
    block = "### CM-S001-1 – X\n**Problem:** wie LL-S160-2\n"
    # // Then wird nichts aufgelöst – nur das Feld zählt
    assert cm.rueckfall_zeilen(block, [_LL_NEU], [_OBS]) == []


def test_get_haengt_die_aufgeloesten_rueckfaelle_an(monkeypatch, capsys):
    # // Given eine Maßnahme des Bestands, deren Feld Rückfälle auch eine Beobachtung nennt
    text = _bestand()
    mit_feld = [cm_id for cm_id, _t, _s, block in cm.eintraege(text)
                if re.search(r"^\*\*Rückfälle:\*\*.*OBS-", block, re.M)]
    assert mit_feld, "Bestand ohne OBS im Feld Rückfälle – Test braucht einen solchen Eintrag"
    # // When sie abgerufen wird
    assert cli_aufruf(monkeypatch, cm, "get", mit_feld[0]) == 0
    ausgabe = capsys.readouterr().out
    # // Then folgt dem Eintrag je Rückfall eine Zeile, keine davon unaufgelöst
    eintrag, _, anhang = ausgabe.partition(cm.RUECKFAELLE_KOPF)
    assert eintrag.startswith(f"### {mit_feld[0]} ")
    zeilen = anhang.strip().splitlines()
    assert zeilen and all(z.startswith("- ") for z in zeilen)
    assert [z for z in zeilen if z.startswith("- OBS-")]
    assert not [z for z in zeilen if z.endswith("nicht gefunden")]


def test_get_einer_unbekannten_id_nennt_den_weg_zur_liste(monkeypatch, capsys):
    # // When eine ID abgerufen wird, die es nicht gibt
    assert cli_aufruf(monkeypatch, cm, "get", "CM-S000-0") == 1
    # // Then sagt die Meldung, wie man die vorhandenen findet
    fehler = capsys.readouterr().err
    assert "CM-S000-0" in fehler
    assert "prozesscode.cm list" in fehler
