"""Tests für obs_parse.py – Eintrags-Parsing, Scoring, Status-Filter."""

import pytest

from prozesscode import obs_parse as op


def make(oid, status="NEU", impact="MITTEL", freq="gelegentlich", bezug="", title="T", files="`a.py`"):
    return f"""## {oid} – {title}
- Status: {status}
- Impact: {impact}    Häufigkeit: {freq}
- Beobachtung: irgendwas {files}
- Bezug: {bezug}
"""


def parse(*blocks):
    return op.parse_entries("\n".join(blocks))


def test_fields_parsed():
    e = parse(make("OBS-S091-4", freq="dauerhaft", bezug="OBS-S085-1"))[0]
    assert e["id"] == "OBS-S091-4" and e["session"] == 91 and e["sub"] == 4
    assert e["status"] == "NEU" and e["impact"] == 1 and e["freq"] == 4
    assert e["bezug"] == "OBS-S085-1" and e["files"] == {"a.py"}


def test_impact_range_averaged():
    e = parse(make("OBS-S090-1", impact="MITTEL–HOCH (von GERING revidiert)"))[0]
    assert e["impact"] == 2.0  # MITTEL(1)+HOCH(3) /2, Klammer ignoriert


# --- Score-Skala (S122) -------------------------------------------------------
# Kanonisch: docs/kaizen/process.md#KPR-score ("Score und Behandlungswürdigkeit").
# Die Skala ist NICHT frei gewählt: GERING = 0, weil die Rubrik GERING als "keine
# Qualitäts- oder Prozessfolge" definiert. Was folgenlos ist, bleibt es auch gehäuft –
# und darf in einer Cluster-Summe nichts beitragen.
def test_gering_scores_zero_at_every_frequency():
    for f in ("gelegentlich", "häufig", "dauerhaft"):
        e = parse(make("OBS-S090-1", impact="GERING", freq=f))[0]
        assert op.score(e) == 0, f"GERING × {f} muss 0 sein, nicht {op.score(e)}"


def test_hoch_gelegentlich_beats_mittel_at_any_frequency_below_dauerhaft():
    # Der Defekt der alten Multiplikation (GERING×dauerhaft = HOCH×gelegentlich = 3) ist weg.
    hoch_gel = op.score(parse(make("OBS-S090-1", impact="HOCH", freq="gelegentlich"))[0])
    gering_dau = op.score(parse(make("OBS-S090-2", impact="GERING", freq="dauerhaft"))[0])
    mittel_hae = op.score(parse(make("OBS-S090-3", impact="MITTEL", freq="häufig"))[0])
    assert hoch_gel == 3 and gering_dau == 0 and mittel_hae == 2
    assert hoch_gel > gering_dau and hoch_gel > mittel_hae


def test_kritisch_gelegentlich_outranks_hoch_haeufig():
    krit = op.score(parse(make("OBS-S090-1", impact="KRITISCH", freq="gelegentlich"))[0])
    hoch = op.score(parse(make("OBS-S090-2", impact="HOCH", freq="häufig"))[0])
    assert krit == 9 and hoch == 6 and krit > hoch


def test_behandlungswuerdig_threshold():
    # >= 2: MITTEL×gelegentlich (1) fällt durch, MITTEL×häufig (2) und HOCH×gelegentlich (3) nicht.
    def s(impact, freq):
        return op.score(parse(make("OBS-S090-1", impact=impact, freq=freq))[0])
    assert s("MITTEL", "gelegentlich") == 1 < op.WUERDIG_AB
    assert s("MITTEL", "häufig") == 2 >= op.WUERDIG_AB
    assert s("HOCH", "gelegentlich") == 3 >= op.WUERDIG_AB


# --- Feld `Zusammen-erledigen:` (S122) ----------------------------------------------------
# Cluster-Bildung braucht erfasste Verwandtschaft. `Bezug:` taugt dafür nicht: Es ist ein
# freier Querverweis (LL/CM/OBS) ohne Aussage über gemeinsame Lösbarkeit.
def test_zusammen_parsed_as_id_list():
    e = parse(make("OBS-S090-1") + "- Zusammen-erledigen: OBS-S085-1, OBS-S088-2\n")[0]
    assert e["zusammen"] == ["OBS-S085-1", "OBS-S088-2"]


def test_zusammen_keiner_is_empty():
    # "keiner" ist die explizite Negativ-Angabe – erfasst, aber keine Kante.
    assert parse(make("OBS-S090-1") + "- Zusammen-erledigen: keiner\n")[0]["zusammen"] == []


def test_zusammen_absent_is_empty():
    assert parse(make("OBS-S090-1"))[0]["zusammen"] == []


def test_bezug_is_not_read_as_zusammen():
    # Ein Bezug allein bildet KEIN Cluster (sonst würden LL-Querverweise Scores addieren).
    assert parse(make("OBS-S090-1", bezug="OBS-S085-1"))[0]["zusammen"] == []


def test_unknown_frequency_falls_back(capsys):
    # Unbekannter Häufigkeits-Wert -> niedrigste Stufe (1.0) UND sichtbare Warnung (nicht still).
    e = parse(make("OBS-S090-1", freq="jeder Backend-RED"))[0]
    assert e["freq"] == 1.0
    assert "WARNUNG" in capsys.readouterr().err


def test_status_filters():
    assert op.is_parked("WIEDERVORLAGE S120") and not op.is_parked("NEU")
    assert not op.is_parked("IN BEOBACHTUNG bis S120")  # alte Form: kein Schlüsselwort mehr
    assert op.is_resolved("UMGESETZT (S091)") and op.is_resolved("VERWORFEN (x)")
    assert not op.is_resolved("NEU")



# --- Wiedervorlage (WIEDERVORLAGE S<ab>–S<bis> oder S<bis>): geparkte Items mit Fenster ----

def test_wiedervorlage_parsed():
    e = parse(make("OBS-S085-3", status="WIEDERVORLAGE S096"))[0]
    assert (e["wv_ab"], e["wiedervorlage"]) == (None, 96)


@pytest.mark.parametrize("status", [
    "WIEDERVORLAGE S090–S096",      # Halbgeviertstrich: schreibt obs set
    "WIEDERVORLAGE S090-S096",      # Bindestrich: tippt man
    "WIEDERVORLAGE S090 – S096",
    "Wiedervorlage S090–S096",      # per Hand: Schreibung wie is_parked (upper) – sonst Termin verloren
])
def test_wiedervorlage_fenster_parsed(status):
    e = parse(make("OBS-S085-3", status=status))[0]
    assert (e["wv_ab"], e["wiedervorlage"]) == (90, 96)


def test_wiedervorlage_mit_nachsatz():
    e = parse(make("OBS-S085-4", status="WIEDERVORLAGE S100 (Pilot läuft)"))[0]
    assert (e["wv_ab"], e["wiedervorlage"]) == (None, 100)


def test_wiedervorlage_absent_is_none():
    for status in ("NEU", "WIEDERVORLAGE", "UMGESETZT (S096)"):
        e = parse(make("OBS-S090-1", status=status))[0]
        assert (e["wv_ab"], e["wiedervorlage"]) == (None, None)


def test_is_due_parked_by_date():
    e = parse(make("OBS-S085-3", status="WIEDERVORLAGE S090–S096"))[0]
    assert op.is_due_parked(e, cur=96)        # cur == bis -> fällig
    assert op.is_due_parked(e, cur=97)        # cur > bis  -> fällig
    assert not op.is_due_parked(e, cur=95)    # im Fenster -> noch nicht fällig


def test_is_due_parked_dated_not_due_when_cur_none():
    # cur None (Alter unbestimmbar) -> datiertes Item bleibt geparkt, wird NICHT still fällig.
    e = parse(make("OBS-S085-3", status="WIEDERVORLAGE S096"))[0]
    assert not op.is_due_parked(e, cur=None)


def test_is_due_parked_missing_date_is_due_with_warning(capsys):
    # Geparkt ohne Termin -> sofort fällig (kann nicht still verschwinden) + Warnung.
    e = parse(make("OBS-S085-12", status="WIEDERVORLAGE"))[0]
    assert op.is_due_parked(e, cur=None)
    assert "OBS-S085-12" in capsys.readouterr().err


@pytest.mark.parametrize("status", ["IN BEOBACHTUNG bis S096", "NUE", ""])
def test_unbekannter_status_ist_faellig(status, capsys):
    # Ein Status ohne Schlüsselwort (alte Form per Hand, Vertipper) fiele sonst aus Pool und
    # Wiedervorlage zugleich heraus. Fällig heißt: Er löst den Drain aus und erscheint dort.
    e = parse(make("OBS-S085-5", status=status))[0]
    assert op.is_due_parked(e, cur=None)
    assert op.is_unknown(e["status"])
    assert "OBS-S085-5" in capsys.readouterr().err


@pytest.mark.parametrize("status", ["NEU", "WIEDERVORLAGE S096", "UMGESETZT (S096)", "VERWORFEN (x)"])
def test_bekannte_status_sind_nicht_unbekannt(status):
    assert not op.is_unknown(status)


def test_is_due_parked_false_for_neu_and_resolved():
    for status in ("NEU", "UMGESETZT (S091)", "VERWORFEN (x)"):
        e = parse(make("OBS-S090-1", status=status))[0]
        assert not op.is_due_parked(e, cur=999)


# --- Robustheit (von FuncReview4 angefragt) ----------------------------------------------

def test_separate_line_impact_freq_degrades_freq(capsys):
    # Impact/Häufigkeit auf SEPARATEN Zeilen: Impact bleibt korrekt, Häufigkeit fällt auf 1.0 + Warnung.
    block = ("## OBS-S090-1 – T\n- Status: NEU\n- Impact: HOCH\n"
             "- Häufigkeit: dauerhaft\n- Bezug:\n")
    e = op.parse_entries(block)[0]
    assert e["impact"] == 3.0 and e["freq"] == 1.0
    assert "WARNUNG" in capsys.readouterr().err


def test_files_tokenizer_paths_and_non_files():
    # Backtick-Tokens: Pfade/Dateinamen werden erkannt, Nicht-Dateien (kein '/' / keine Endung) nicht.
    e = parse(make("OBS-S090-1", files="`docs/x.md` und `FooClass` und `b.py`"))[0]
    assert e["files"] == {"docs/x.md", "b.py"}
