"""Tests für retro_report.py – Gruppen im Fenster, Reichweite und der Zustand der Maßnahmen."""
import textwrap
from importlib import import_module
from pathlib import Path

import pytest

from prozesscode import lessons_entry as le
from prozesscode import retro_ausloeser as ra
from prozesscode import retro_report as rr
from prozesscode._util import REPO_ROOT

from conftest import cli_aufruf, git_repo


def _eintrag(lid, *, taetigkeit="DOKU", fehlgriff="UNGEPRÜFT", ursache="LÜCKE", anker=None,
             stufe="GEFANGEN", seit=None, grenze=None, gefunden="SELBST", durchgelassen=None):
    """Ein Eintrag in Bestandsform – gebaut vom selben Schreiber wie `lessons add`."""
    return le.format_entry(
        lid, titel="Titel", quelle="Orchestrator", stufe=stufe, seit=seit, grenze=grenze,
        gefunden_durch=gefunden, durchgelassen_von=durchgelassen, taetigkeit=taetigkeit,
        fehlgriff=fehlgriff, ursache=ursache, anker=anker, beleg="Log", was="w", warum="w",
        behandelt="begründet keine: kein zuverlässiger Fix (gefangen)")


def _datei(*eintraege: str) -> str:
    return "# Lessons Learned\n\n## Session 200 – 2026-12-01\n\n" + "\n".join(eintraege)


_ALT = ("- **[MITTEL] [AGENT] [Doku] LL-S199-1 – Eintrag im älteren Format**\n"
        "  Quelle: Orchestrator\n  Was: w\n  Warum: w\n")


# --- lies_defekte: die Felder je Eintrag -------------------------------------------

def test_liest_jedes_feld_eines_durchgerutschten_eintrags():
    # Given – Ursache mit Komma im Wert und Anker, Fundstelle mit Zusatz
    text = _datei(_eintrag("LL-S200-1", taetigkeit="AUSSAGE", fehlgriff="UNVOLLSTÄNDIG",
                           ursache="IM KONTEXT, NICHT ANGEWENDET", anker="KPI-kommunikation",
                           stufe="DURCHGERUTSCHT", seit="S195", grenze="an den User",
                           gefunden="USER", durchgelassen="REVIEW"))
    # When
    defekte, ohne = rr.lies_defekte(text)
    # Then
    assert defekte == [rr.Defekt(lid="LL-S200-1", stufe="DURCHGERUTSCHT", gefunden_durch="USER",
                                 taetigkeit="AUSSAGE", fehlgriff="UNVOLLSTÄNDIG",
                                 ursache="IM KONTEXT, NICHT ANGEWENDET",
                                 anker="KPI-kommunikation", seit=195)]
    assert ohne == []


def test_ursache_werkzeug_hat_weder_fehlgriff_noch_anker():
    text = _datei(_eintrag("LL-S200-1", fehlgriff=None, ursache="WERKZEUG"))
    (defekt,), _ = rr.lies_defekte(text)
    assert (defekt.fehlgriff, defekt.ursache, defekt.anker) == (None, "WERKZEUG", None)


def test_eintrag_ohne_die_felder_landet_bei_den_von_hand_einzustufenden():
    defekte, ohne = rr.lies_defekte(_datei(_ALT, _eintrag("LL-S200-1")))
    assert ([d.lid for d in defekte], ohne) == (["LL-S200-1"], ["LL-S199-1"])


def test_kein_eintrag_des_echten_bestands_faellt_still_heraus():
    """Gegen die echte Datei: Was der Auslöser als Defekt zählt, steht im Bericht – mit Feldern
    oder als von Hand einzustufen. Ein Eintrag, an dem ein Muster scheitert, fiele sonst still aus."""
    text = (Path(REPO_ROOT) / le.LL_FILE).read_text(encoding="utf-8")
    defekte, ohne = rr.lies_defekte(text)
    assert len(defekte) + len(ohne) == ra.defekte(text)


# --- gruppen: jede Gruppe ab zwei Fällen, je Projektion ----------------------------

def _gruppen_von(*eintraege):
    return dict(rr.gruppen(rr.lies_defekte(_datei(*eintraege))[0]))


def test_gruppe_ab_zwei_faellen_nennt_ihre_ids_einzelfaelle_fehlen():
    # Given – DOKU zweimal, PROZESSCODE einmal
    gruppen = _gruppen_von(_eintrag("LL-S200-1"), _eintrag("LL-S200-2"),
                           _eintrag("LL-S200-3", taetigkeit="PROZESSCODE"))
    # Then
    assert gruppen["Tätigkeit"] == [("DOKU", ["LL-S200-1", "LL-S200-2"])]


def test_zelle_braucht_dieselbe_taetigkeit_und_denselben_fehlgriff():
    # Given – Tätigkeit gleich, Fehlgriff gleich, aber nie beides zugleich bei zwei Fällen
    gruppen = _gruppen_von(_eintrag("LL-S200-1", taetigkeit="DOKU", fehlgriff="UNGEPRÜFT"),
                           _eintrag("LL-S200-2", taetigkeit="DOKU", fehlgriff="AUSFÜHRUNG"),
                           _eintrag("LL-S200-3", taetigkeit="AUSSAGE", fehlgriff="UNGEPRÜFT"),
                           _eintrag("LL-S200-4", taetigkeit="AUSSAGE", fehlgriff="UNGEPRÜFT"))
    assert gruppen["Tätigkeit × Fehlgriff"] == [("AUSSAGE × UNGEPRÜFT", ["LL-S200-3", "LL-S200-4"])]


def test_ursache_und_anker_gruppieren_getrennt():
    gruppen = _gruppen_von(
        _eintrag("LL-S200-1", ursache="REGEL FALSCH", anker="KPR-ursache"),
        _eintrag("LL-S200-2", ursache="NICHT IM KONTEXT", anker="KPR-ursache"),
        _eintrag("LL-S200-3", ursache="REGEL FALSCH", anker="KPR-schnitt"))
    assert gruppen["Ursache"] == [("REGEL FALSCH", ["LL-S200-1", "LL-S200-3"])]
    assert gruppen["Ursache-Anker"] == [("KPR-ursache", ["LL-S200-1", "LL-S200-2"])]


def test_groessere_gruppe_steht_zuerst():
    gruppen = _gruppen_von(*(_eintrag(f"LL-S200-{n}", taetigkeit="AUSSAGE") for n in (1, 2)),
                           *(_eintrag(f"LL-S200-{n}") for n in (3, 4, 5)))
    assert [wert for wert, _ in gruppen["Tätigkeit"]] == ["DOKU", "AUSSAGE"]


def test_ohne_fehlgriff_fehlt_der_eintrag_in_fehlgriff_und_zelle():
    gruppen = _gruppen_von(*(_eintrag(f"LL-S200-{n}", fehlgriff=None, ursache="WERKZEUG")
                             for n in (1, 2)))
    assert (gruppen["Fehlgriff"], gruppen["Tätigkeit × Fehlgriff"]) == ([], [])


def _periode(text: str, name: str = "Datenbasis") -> "rr.Periode":
    return rr.Periode(name, *rr.lies_defekte(text))


def test_bericht_meldet_eine_leere_projektion_ausdruecklich():
    """Gegenprobe – eine leere Zeile wäre nicht von „prüft nichts" zu unterscheiden."""
    ausgabe = rr.render_gruppen([_periode(_datei(_eintrag("LL-S200-1"), _ALT))])
    assert "Tätigkeit: keine Gruppe ab 2 Fällen" in ausgabe
    assert "Ursache-Anker: keine Gruppe ab 2 Fällen" in ausgabe  # eine leere bricht nicht ab
    assert "Ohne Felder – von Hand einstufen, Datenbasis: LL-S199-1" in ausgabe


# --- Fenster: die Datenbasis und die vorigen Perioden --------------------------------

def _archiv_mit(tmp_path, inhalt: dict[int, str]) -> str:
    """Archivdateien session_<X>_to_<X+8>.md mit Inhalt, dazu eine fremde Datei im Ordner."""
    d = tmp_path / "archive"
    d.mkdir()
    for start, text in inhalt.items():
        (d / f"session_{start:03d}_to_{start + 8:03d}.md").write_text(text, encoding="utf-8")
    (d / "einstufung_s133_bis_s155.md").write_text(_datei(_eintrag("LL-S140-9")), encoding="utf-8")
    return str(d)


def test_fenster_sind_die_drei_juengsten_archivperioden_und_die_datenbasis(tmp_path):
    # Given – vier Archivperioden, numerisch statt alphabetisch zu ordnen (S99 vor S100)
    archiv = _archiv_mit(tmp_path, {s: _datei(_eintrag(f"LL-S{s:03d}-1"))
                                    for s in (99, 100, 120, 110)})
    # When
    perioden = rr.lies_fenster(_datei(_eintrag("LL-S200-1")), archiv)
    # Then – die älteste Periode und die fremde Datei fallen heraus
    assert [(p.name, [d.lid for d in p.defekte]) for p in perioden] == [
        ("S100–S108", ["LL-S100-1"]), ("S110–S118", ["LL-S110-1"]),
        ("S120–S128", ["LL-S120-1"]), ("Datenbasis", ["LL-S200-1"])]


def test_gruppe_reicht_ueber_die_perioden_und_von_hand_steht_je_periode(tmp_path):
    archiv = _archiv_mit(tmp_path, {120: _datei(_eintrag("LL-S120-1"), _ALT)})
    ausgabe = rr.render_gruppen(rr.lies_fenster(_datei(_eintrag("LL-S200-1")), archiv))
    assert "DOKU (2): LL-S120-1, LL-S200-1" in ausgabe
    assert "Ohne Felder – von Hand einstufen, S120–S128: LL-S199-1" in ausgabe
    assert "Datenbasis:" not in ausgabe  # Gegenprobe: ohne Fälle keine Zeile


def test_perioden_nur_im_alten_format_stehen_in_einer_zeile_ohne_ids(tmp_path):
    """Bewusster Bruch (process.md, KPR-bruch-altformat): nicht mehr von Hand einstufen."""
    archiv = _archiv_mit(tmp_path, {100: _datei(_ALT), 110: _datei(_ALT, _ALT.replace("-1 ", "-2 ")),
                                    120: _datei(_eintrag("LL-S120-1"))})
    ausgabe = rr.render_gruppen(rr.lies_fenster(_datei(_eintrag("LL-S200-1")), archiv))
    assert ("  Altes Format, nicht eingestuft (docs/kaizen/process.md#KPR-bruch-altformat): "
            "S100–S108 (1), S110–S118 (2)") in ausgabe.splitlines()
    assert "von Hand einstufen" not in ausgabe


# --- Reichweite: Stufe × Gefunden durch und die Leitkennzahl -------------------------

def test_reichweite_zaehlt_stufe_mal_fundstelle_und_den_anteil_des_users():
    # Given
    defekte, _ = rr.lies_defekte(_datei(
        _eintrag("LL-S200-1", gefunden="USER"),
        _eintrag("LL-S200-2", stufe="DURCHGERUTSCHT", seit="S199", grenze="committet",
                 gefunden="USER"),
        _eintrag("LL-S200-3", gefunden="USER"),
        _eintrag("LL-S200-4", gefunden="SELBST")))
    # When
    zeilen = rr.render_reichweite([rr.Periode("Datenbasis", defekte, [])]).splitlines()
    # Then – 3 von 4: Ein Rechenfehler im Prozentwert verschöbe 75 sichtbar
    gefangen = next(z for z in zeilen if z.strip().startswith("GEFANGEN"))
    durch = next(z for z in zeilen if z.strip().startswith("DURCHGERUTSCHT"))
    assert gefangen.split()[1:] == ["2", "0", "0", "1", "0"]
    assert durch.split()[1:] == ["1", "0", "0", "0", "0"]
    assert "    Datenbasis: 3 von 4 Defekten mit Feldern (75 %)" in zeilen


def test_reichweite_zaehlt_ueber_das_fenster_und_nennt_die_leitkennzahl_je_periode():
    # Given – eine Vorperiode nur im alten Format, eine mit einem Fund durch den User
    alt = rr.Periode("S100–S108", [], ["LL-S100-1"])
    vor = _periode(_datei(_eintrag("LL-S110-1", gefunden="USER")), "S110–S118")
    jetzt = _periode(_datei(_eintrag("LL-S200-1")))
    # When
    zeilen = rr.render_reichweite([alt, vor, jetzt]).splitlines()
    # Then
    assert next(z for z in zeilen if z.strip().startswith("GEFANGEN")).split()[1:] == [
        "1", "0", "0", "1", "0"]
    assert zeilen[-3:] == ["    S100–S108: altes Format, nicht eingestuft",
                           "    S110–S118: 1 von 1 Defekten mit Feldern (100 %)",
                           "    Datenbasis: 0 von 1 Defekten mit Feldern (0 %)"]


def test_reichweite_ohne_defekte_mit_feldern_rechnet_keine_quote():
    assert "Keine Defekte mit Feldern" in rr.render_reichweite([rr.Periode("Datenbasis", [], [])])


# --- Kennzahlen je Periode: Raten, Intervalle, Anteile, Latenz ----------------------
# Tabellenwerte des exakten Poisson-Intervalls (Garwood) zu 95 %.
@pytest.mark.parametrize("k, unten, oben", [
    (0, 0.0, 3.689), (1, 0.0253, 5.572), (10, 4.795, 18.39), (24, 15.38, 35.71)])
def test_poisson_intervall_trifft_die_tabellenwerte(k, unten, oben):
    lo, hi = rr.poisson_intervall(k)
    assert lo == pytest.approx(unten, abs=0.01)
    assert hi == pytest.approx(oben, abs=0.01)


def test_gleiche_raten_sind_nicht_unterscheidbar():
    assert rr.p_gleiche_rate(4, 2, 4, 2) == pytest.approx(1.0)


def test_deutlich_verschiedene_raten_sind_es():
    # 6 je Session gegen 1 je Session, je 4 Sessions: exakt 2·(1/2)^28·Σ… – deutlich unter 1 %
    assert rr.p_gleiche_rate(4, 4, 24, 4) < 0.01
    assert rr.p_gleiche_rate(4, 4, 24, 4) == pytest.approx(rr.p_gleiche_rate(24, 4, 4, 4))


def test_latenz_ist_der_abstand_von_seit_zur_session_des_eintrags():
    defekte, _ = rr.lies_defekte(_datei(
        _eintrag("LL-S200-1", stufe="DURCHGERUTSCHT", seit="S195", grenze="committet"),
        _eintrag("LL-S200-2")))
    assert [rr.latenz(d) for d in defekte] == [5, None]


def _kennzahlen_periode():
    defekte, _ = rr.lies_defekte(_datei(
        _eintrag("LL-S200-1", stufe="DURCHGERUTSCHT", seit="S199", grenze="committet",
                 gefunden="USER", taetigkeit="PROZESSCODE"),
        _eintrag("LL-S200-2", stufe="DURCHGERUTSCHT", seit="S197", grenze="committet",
                 gefunden="SELBST", taetigkeit="PROZESSCODE"),
        _eintrag("LL-S200-3", gefunden="SELBST"),
        _eintrag("LL-S200-4", gefunden="SELBST")))
    return rr.Periode("Datenbasis", defekte, [], start=199, ende=200)


def test_kennzahlen_nennen_rate_intervall_anteil_und_latenz():
    zeilen = rr.render_kennzahlen([_kennzahlen_periode()], {199: (3, 100), 200: (5, 300)})
    text = "\n".join(zeilen.splitlines())
    assert "  Datenbasis (S199–S200): 2 Sessions, 8 Commits, 400 geänderte Zeilen" in text
    assert "    Defekte             4  2,00 je Session [0,54–5,12]  5,0 je 10 Commits  10,0 je 1.000 Zeilen" in text
    assert "    DURCHGERUTSCHT      2  1,00 [0,12–3,61]  50 %" in text
    assert "      USER              1  0,50 [0,01–2,79]  25 %" in text
    assert "    GEFANGEN            2  1,00 [0,12–3,61]  50 %" in text
    assert "    Tätigkeit: DOKU 2 (50 %), PROZESSCODE 2 (50 %)" in text
    assert "    Latenz durchgerutscht: Median 2 Sessions, höchstens 3 (2 Fälle, ohne seit: 0)" in text


def test_kennzahlen_ohne_umfang_und_ohne_felder():
    alt = rr.Periode("S100–S108", [], ["LL-S100-1"], start=100, ende=108)
    leer = rr.Periode("S110–S118", [], [], start=110, ende=118)
    text = rr.render_kennzahlen([alt, leer, _kennzahlen_periode()], None)
    assert "  S100–S108: altes Format, nicht eingestuft" in text
    assert "  S110–S118: keine Defekte mit Feldern" in text
    assert "  Datenbasis (S199–S200): 2 Sessions, Umfang aus Git nicht ermittelt" in text
    assert "Kein Vergleich: keine frühere Periode mit Feldern." in text


def test_kennzahlen_vergleichen_die_datenbasis_mit_den_perioden_davor():
    vor_defekte, _ = rr.lies_defekte(_datei(_eintrag("LL-S110-1")))
    vor = rr.Periode("S110–S113", vor_defekte, [], start=110, ende=113)
    text = rr.render_kennzahlen([vor, _kennzahlen_periode()], None)
    p = rr.p_gleiche_rate(1, 4, 4, 2)
    assert (f"  Datenbasis gegen die Perioden davor: 2,00 gegen 0,25 Defekte je Session, "
            f"p = {p:.3f}".replace(".", ",")) in text


def test_umfang_ordnet_jeden_commit_der_naechsten_session_marke_zu(tmp_path):
    # Given – Trailer und alte Betreffzeile als Marke, ein Commit nach der letzten Marke
    git_repo(tmp_path, ["a", "Session 4: alt", "b", "c\n\nSession-Ende: 5", "d"])
    # When
    umfang = rr.umfang(tmp_path)
    # Then – je Commit eine Zeile; „d" gehört zur laufenden Session und fehlt
    assert umfang == {4: (2, 2), 5: (2, 2)}


def test_umfang_zaehlt_generierte_dateien_nicht(tmp_path):
    git_repo(tmp_path, [])
    (tmp_path / "Client").mkdir()
    (tmp_path / "Client" / "package-lock.json").write_text("x\n" * 50, encoding="utf-8")
    (tmp_path / "a.md").write_text("x\n", encoding="utf-8")
    import subprocess
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "x\n\nSession-Ende: 7"], cwd=tmp_path, check=True)
    assert rr.umfang(tmp_path) == {7: (1, 1)}


def test_verlauf_liest_alle_archivperioden(tmp_path):
    archiv = _archiv_mit(tmp_path, {s: _datei(_eintrag(f"LL-S{s:03d}-1"))
                                    for s in (99, 100, 120, 110)})
    perioden = rr.lies_fenster(_datei(_eintrag("LL-S200-1")), archiv, verlauf=True)
    assert [(p.name, p.start, p.ende) for p in perioden][:2] == [
        ("S099–S107", 99, 107), ("S100–S108", 100, 108)]
    assert len(perioden) == 5


# --- Maßnahmen: ohne Wirksamkeitskriterium, eskaliert ------------------------------
_CM = textwrap.dedent("""\
    ## Aktive Maßnahmen

    ### CM-S140-1 – Mit Kriterium
    **Status:** AKTIV | **Seit:** S140
    **Problem:** P
    **Maßnahme:** M. **Wirksamkeit prüfen:** BEWÄHRT, wenn …

    ### CM-S082-1 – Ohne Kriterium
    **Status:** AKTIV | **Seit:** S082
    **Problem:** P
    **Maßnahme:** M ohne Kriterium

    ### CM-S100-1 – Lange offen
    **Status:** OFFEN | **Seit:** S100
    **Problem:** P

    ## Bewährte Maßnahmen

    ### CM-S124-3 – Bewährt ohne Kriterium
    **Status:** BEWÄHRT | **Seit:** S124
    **Problem:** P
    **Maßnahme:** M
    """)


def test_nur_aktive_massnahmen_ohne_kriterium_werden_gelistet():
    ausgabe = rr.render_ohne_kriterium(rr.massnahmen(_CM))
    # BEWÄHRT braucht keins mehr, OFFEN ist noch nicht live, die mit Kriterium bleibt draußen
    assert "CM-S082-1 (seit S082) – Ohne Kriterium" in ausgabe
    for fremd in ("CM-S140-1", "CM-S124-3", "CM-S100-1"):
        assert fremd not in ausgabe


def test_ohne_luecke_meldet_die_liste_das_ausdruecklich():
    """Gegenprobe – ein leerer Abschnitt wäre nicht von „prüft nichts" zu unterscheiden."""
    assert rr.OHNE_LUECKE in rr.render_ohne_kriterium(rr.massnahmen(_CM.split("### CM-S082-1")[0]))


def _archiv(tmp_path, *starts: int) -> str:
    d = tmp_path / "archive"
    d.mkdir()
    for s in starts:
        (d / f"session_{s:03d}_to_{s + 8:03d}.md").write_text("x", encoding="utf-8")
    (d / "einstufung_s133_bis_s155.md").write_text("x", encoding="utf-8")  # zählt nicht
    return str(d)


@pytest.mark.parametrize(("starts", "eskaliert"), [
    ((101, 110), True),     # zwei Retros nach S100
    ((90, 101), False),     # nur eine danach
    ((100, 101), False),    # Grenze: Archiv ab S100 lag nicht nach der Maßnahme
])
def test_offen_nach_zwei_retros_eskaliert(tmp_path, starts, eskaliert):
    ausgabe = rr.render_eskaliert(rr.massnahmen(_CM), _archiv(tmp_path, *starts))
    assert ("ESKALIERT CM-S100-1 (seit S100, 2 Retros OFFEN) – Lange offen" in ausgabe) is eskaliert
    assert "CM-S082-1" not in ausgabe  # AKTIV eskaliert nie


# --- Aufrufpfad ---------------------------------------------------------------------

@pytest.mark.aufrufpfad("retro_report")
def test_bericht_ueber_main_verdrahtet_jeden_abschnitt(tmp_path, monkeypatch, capsys):
    # Given – Bestand in echter Form
    ll = tmp_path / "lessons_learned.md"
    ll.write_text(_datei(_eintrag("LL-S200-1"), _eintrag("LL-S200-2"), _ALT), encoding="utf-8")
    cm = tmp_path / "countermeasures.md"
    cm.write_text(_CM, encoding="utf-8")
    # When
    (tmp_path / "repo").mkdir()
    repo = git_repo(tmp_path / "repo", ["x\n\nSession-Ende: 199"])
    code = cli_aufruf(monkeypatch, import_module("prozesscode.retro_report"), "--current", str(ll),
                      "--archive", _archiv(tmp_path, 101, 110), "--cm", str(cm),
                      "--repo", str(repo))
    # Then
    ausgabe = capsys.readouterr().out
    assert code == 0
    assert "DOKU (2): LL-S200-1, LL-S200-2" in ausgabe
    assert "Ohne Felder – von Hand einstufen, Datenbasis: LL-S199-1" in ausgabe
    assert "Datenbasis: 0 von 2 Defekten mit Feldern" in ausgabe
    assert "CM-S082-1 (seit S082) – Ohne Kriterium" in ausgabe
    assert "ESKALIERT CM-S100-1" in ausgabe
    assert "Datenbasis (S119–S199): 81 Sessions, 1 Commits" in ausgabe


def test_fehlende_datenbasis_bricht_mit_meldung_ab(tmp_path, monkeypatch, capsys):
    code = cli_aufruf(monkeypatch, import_module("prozesscode.retro_report"),
                      "--current", str(tmp_path / "fehlt.md"))
    assert code == 1
    assert "fehlt.md nicht gefunden" in capsys.readouterr().err
