"""Tests für obs_entry.py – einzelne OBS-Einträge lesen, erfassen, ändern.

Der Kern ist die **Form-Garantie**: Über `add()` darf kein Eintrag entstehen, den
`check-obs-capture.py` blocken würde. Das Entscheidungsfeld ist deshalb nicht setzbar, und die
Aufzählungswerte werden geprüft statt übernommen.
"""
from importlib import import_module

import pytest

from conftest import cli_aufruf
from prozesscode import obs_entry as oe

capture = import_module("prozesscode.hooks.check-obs-capture")

BESTAND = """# Observations

<!-- Header -->

## OBS-S110-1 – Erster
- Quelle: User
- Status: NEU
- Impact: MITTEL    Häufigkeit: dauerhaft
- Beobachtung: irgendwas
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten

---

## OBS-S110-2 – Zweiter
- Quelle: Orchestrator
- Status: NEU
- Impact: GERING    Häufigkeit: gelegentlich
- Beobachtung: noch was
- Entscheidung/Maßnahme: offen
- Bezug: OBS-S110-1
"""

FELDER = dict(
    titel="Ein Titel",
    quelle="User",
    impact="MITTEL",
    haeufigkeit="dauerhaft",
    beobachtung="Etwas fiel auf.",
    bezug=None,
    zusammen="keiner",
    aufschubgrund="User – eigener Umbau, auf später gelegt",
)


# --- Lesen -------------------------------------------------------------------
def test_get_returns_only_the_requested_entry():
    eintrag = oe.get(BESTAND, "OBS-S110-1")
    assert eintrag.startswith("## OBS-S110-1")
    assert "OBS-S110-2" not in eintrag
    assert "- Beobachtung: irgendwas" in eintrag


def test_get_returns_none_for_unknown_ids():
    assert oe.get(BESTAND, "OBS-S999-9") is None


def test_spans_cover_every_entry():
    assert sorted(oe.entry_spans(BESTAND)) == ["OBS-S110-1", "OBS-S110-2"]


# --- ID-Vergabe --------------------------------------------------------------
def test_next_id_continues_the_session_series():
    assert oe.next_id(BESTAND, 110) == "OBS-S110-3"


def test_next_id_starts_at_one_for_a_fresh_session():
    assert oe.next_id(BESTAND, 114) == "OBS-S114-1"


def test_next_id_pads_the_session_number():
    assert oe.next_id("", 99) == "OBS-S099-1"


# --- Erfassen ----------------------------------------------------------------
def test_add_appends_and_reports_the_new_id():
    neu, oid = oe.add(BESTAND, 114, **FELDER)
    assert oid == "OBS-S114-1"
    assert neu.startswith(BESTAND.rstrip("\n")[:40])
    assert oe.get(neu, oid) is not None


def test_add_keeps_existing_entries_untouched():
    neu, _ = oe.add(BESTAND, 114, **FELDER)
    assert oe.get(neu, "OBS-S110-1") == oe.get(BESTAND, "OBS-S110-1")


# --- Zusammen-erledigen: Pflichtangabe (S122) ------------------------------------------
# Cluster-Bildung im Drain braucht erfasste Verwandtschaft. Sie entsteht nur bei der Erfassung
# verlässlich – dort ist der Kontext frisch. Deshalb Pflichtfeld mit expliziter Negativ-Angabe
# ("keiner") statt optionalem Feld, das schweigend entfällt: Ein fehlendes Feld ist von
# "geprüft, es gibt keine" nicht unterscheidbar.
def test_zusammen_is_written():
    eintrag = oe.format_entry("OBS-S114-1", **{**FELDER, "zusammen": "OBS-S110-1"})
    assert "- Zusammen-erledigen: OBS-S110-1" in eintrag


def test_zusammen_keiner_is_written_explicitly():
    eintrag = oe.format_entry("OBS-S114-1", **{**FELDER, "zusammen": "keiner"})
    assert "- Zusammen-erledigen: keiner" in eintrag


def test_zusammen_is_required():
    import pytest
    with pytest.raises(ValueError, match="Zusammen-erledigen"):
        oe.format_entry("OBS-S114-1", **{**FELDER, "zusammen": ""})


def test_zusammen_rejects_unparseable_value():
    # Freitext wie "vielleicht sowas wie das andere" wäre für den Drain unlesbar und
    # fiele still auf "keine Kante" zurück – also blocken statt verschlucken.
    import pytest
    with pytest.raises(ValueError, match="Zusammen-erledigen"):
        oe.format_entry("OBS-S114-1", **{**FELDER, "zusammen": "das mit den Scripten"})


def test_set_writes_zusammen_into_an_existing_entry():
    # Der Drain muss die Kanten korrigieren können (Skill: „beider Seiten korrigieren") – und
    # Bestands-Einträge ohne das Feld brauchen es nachgetragen. Beides ginge sonst nur per Edit.
    neu = oe.set_fields(BESTAND, "OBS-S110-1", zusammen="OBS-S110-2")
    assert "- Zusammen-erledigen: OBS-S110-2" in oe.get(neu, "OBS-S110-1")


def test_set_inserts_the_field_when_missing():
    # Migrationsfall: Der Eintrag stammt aus der Zeit vor dem Pflichtfeld.
    assert "Zusammen-erledigen" not in BESTAND
    neu = oe.set_fields(BESTAND, "OBS-S110-1", zusammen="keiner")
    eintrag = oe.get(neu, "OBS-S110-1")
    zeilen = [z.split(":")[0] for z in eintrag.splitlines() if z.startswith("- ")]
    # Position wie bei neuen Einträgen: nach Beobachtung, vor der Entscheidung.
    assert zeilen.index("- Beobachtung") < zeilen.index("- Zusammen-erledigen") \
        < zeilen.index("- Entscheidung/Maßnahme")


def test_set_validates_zusammen_like_the_capture_does():
    import pytest
    with pytest.raises(ValueError, match="Zusammen-erledigen"):
        oe.set_fields(BESTAND, "OBS-S110-1", zusammen="irgendwas Unlesbares")


# --- Referenzielle Integrität der Kanten -------------------------------------
# Bewusst KEINE Spiegelung (A<->B): `cluster()` macht die Kante beim Lesen ohnehin ungerichtet,
# eine zweite Kopie könnte nur auseinanderlaufen. Was fehlt, ist die Prüfung, dass das Ziel
# überhaupt existiert – ein Vertipper fällt sonst lautlos aus, weil unbekannte Ziele im Cluster
# stillschweigend verworfen werden.
def test_add_rejects_an_unknown_target():
    import pytest
    with pytest.raises(ValueError, match="OBS-S999-9"):
        oe.add(BESTAND, 114, **{**FELDER, "zusammen": "OBS-S999-9"})


def test_add_accepts_an_existing_target():
    neu, oid = oe.add(BESTAND, 114, **{**FELDER, "zusammen": "OBS-S110-1"})
    assert "- Zusammen-erledigen: OBS-S110-1" in oe.get(neu, oid)


def test_set_rejects_an_unknown_target():
    import pytest
    with pytest.raises(ValueError, match="OBS-S999-9"):
        oe.set_fields(BESTAND, "OBS-S110-1", zusammen="OBS-S999-9")


def test_an_entry_cannot_point_at_itself():
    import pytest
    with pytest.raises(ValueError, match="sich selbst"):
        oe.set_fields(BESTAND, "OBS-S110-1", zusammen="OBS-S110-1")


def test_incoming_edges_are_shown_when_reading_an_entry():
    # Ersetzt die Spiegelung: Wer B liest, sieht die Kante von A – ohne sie zu duplizieren.
    # Auf den Marker prüfen, nicht auf die nackte ID: OBS-S110-2 trägt bereits `Bezug: OBS-S110-1`,
    # ein ID-Vergleich wäre also auch ohne jede Funktion grün.
    text = oe.set_fields(BESTAND, "OBS-S110-1", zusammen="OBS-S110-2")
    gelesen = oe.get(text, "OBS-S110-2")
    assert oe.EINGEHEND_MARKER in gelesen and "OBS-S110-1" in gelesen.split(oe.EINGEHEND_MARKER)[1]


def test_no_incoming_note_without_edges():
    assert oe.EINGEHEND_MARKER not in oe.get(BESTAND, "OBS-S110-1")


def test_bezug_is_omitted_when_not_given():
    eintrag = oe.format_entry("OBS-S114-1", **FELDER)
    assert "- Bezug:" not in eintrag


def test_bezug_is_included_when_given():
    eintrag = oe.format_entry("OBS-S114-1", **{**FELDER, "bezug": "LL-S114-1"})
    assert "- Bezug: LL-S114-1" in eintrag


# --- Form-Garantie: der Erfassungs-Hook darf nie greifen ---------------------
def test_generated_entry_passes_the_capture_hook():
    """Die eigentliche Zusage dieses Moduls: Was hier entsteht, ist nicht blockierbar."""
    neu, oid = oe.add(BESTAND, 114, **FELDER)
    assert capture.find_violations(BESTAND, neu) == []


def test_generated_entry_passes_even_with_a_solution_sounding_observation():
    """Der Hook blockt Lösungs-Ansagen im Text – dieselbe Prüfung gilt hier."""
    felder = {**FELDER, "beobachtung": "X ist langsam. Das Risiko: es könnte schlimmer werden."}
    neu, _ = oe.add(BESTAND, 114, **felder)
    assert capture.find_violations(BESTAND, neu) == []


def test_decision_field_is_not_settable():
    """Es gibt bewusst kein Argument dafür – der Drain entscheidet, nicht die Erfassung."""
    import inspect
    assert "entscheidung" not in inspect.signature(oe.format_entry).parameters


# --- Validierung -------------------------------------------------------------
def test_rejects_unknown_impact():
    try:
        oe.format_entry("OBS-S114-1", **{**FELDER, "impact": "SEHR HOCH"})
    except ValueError as fehler:
        assert "Impact" in str(fehler)
    else:
        raise AssertionError("ungültiger Impact wurde akzeptiert")


# --- Struktur-Invariante nach dem Ändern (OBS-S121-1) ------------------------
# Beim ANLEGEN garantiert `format_entry` die Form per Konstruktion; beim ÄNDERN tat das
# nichts. Genau dort entstand der Schaden (LL-S121-1): Ein einmal in eine andere Zeile
# gerutschtes Feld macht jeden weiteren Anhang zum Strukturbruch, und weil nichts fehlschlägt,
# fiel es erst zehn Sessions später auf. Geprüft wird deshalb nicht Vollständigkeit (die
# Altbestand bräche), sondern dass ein Schreibvorgang kein Feld verliert oder verdoppelt.
KAPUTT = BESTAND.replace(
    "- Beobachtung: irgendwas\n- Entscheidung/Maßnahme:",
    "- Beobachtung: irgendwas - Entscheidung/Maßnahme:")


def test_verrutschtes_feld_wird_beim_aendern_erkannt():
    try:
        oe.set_fields(KAPUTT, "OBS-S110-1", status="UMGESETZT (S124)")
    except ValueError as fehler:
        assert "Entscheidung/Maßnahme" in str(fehler)
    else:
        raise AssertionError("Strukturbruch beim Ändern wurde nicht erkannt")


def test_intakter_eintrag_laesst_sich_weiter_aendern():
    """Gegenprobe: Ohne sie könnte der Check alles ablehnen und wäre trotzdem grün."""
    neu = oe.set_fields(BESTAND, "OBS-S110-1", status="UMGESETZT (S124)")
    assert "- Status: UMGESETZT (S124)" in neu


def test_anhaengen_an_kaputten_eintrag_bricht_ab():
    try:
        oe.append_beobachtung(KAPUTT, "OBS-S110-1", "Zusatz")
    except ValueError:
        return
    raise AssertionError("Anhängen an einen strukturell kaputten Eintrag wurde zugelassen")


def test_feldzeile_im_wert_verdoppelt_kein_feld():
    """Ein Wert, der wie eine Feldzeile aussieht, darf die Struktur nicht kapern."""
    try:
        oe.set_fields(BESTAND, "OBS-S110-1",
                      entscheidung="fertig\n- Status: HEIMLICH")
    except ValueError:
        return
    raise AssertionError("Feldzeile im Wert wurde nicht abgewiesen")


def test_entry_consists_of_exactly_these_fields():
    """Kategorie und Kontext-Tag gehören nicht dazu – kein Werkzeug und kein Skill wertet sie aus."""
    zeilen = oe.format_entry("OBS-S114-1", **FELDER).splitlines()[1:]
    assert [z.split(":")[0] for z in zeilen] == [
        "- Quelle", "- Status", "- Impact", "- Beobachtung", "- Zusammen-erledigen",
        "- Aufschubgrund", "- Entscheidung/Maßnahme"]


def test_rejects_unknown_frequency():
    try:
        oe.format_entry("OBS-S114-1", **{**FELDER, "haeufigkeit": "immer"})
    except ValueError as fehler:
        assert "Häufigkeit" in str(fehler)
    else:
        raise AssertionError("ungültige Häufigkeit wurde akzeptiert")


def test_rejects_empty_title_or_observation():
    for feld in ("titel", "beobachtung"):
        try:
            oe.format_entry("OBS-S114-1", **{**FELDER, feld: "   "})
        except ValueError:
            continue
        raise AssertionError(f"leeres {feld} wurde akzeptiert")


# --- Ändern ------------------------------------------------------------------
def test_set_replaces_status_only():
    neu = oe.set_fields(BESTAND, "OBS-S110-1", status="UMGESETZT (S114)")
    assert "- Status: UMGESETZT (S114)" in oe.get(neu, "OBS-S110-1")
    assert oe.get(neu, "OBS-S110-2") == oe.get(BESTAND, "OBS-S110-2")


def test_set_replaces_decision_only():
    neu = oe.set_fields(BESTAND, "OBS-S110-2", entscheidung="Verworfen, weil …")
    eintrag = oe.get(neu, "OBS-S110-2")
    assert "- Entscheidung/Maßnahme: Verworfen, weil …" in eintrag
    assert "- Status: NEU" in eintrag


def test_set_replaces_the_title():
    """Der Titel ist der Kurztitel, unter dem der Eintrag im Gespräch läuft – taugt er nicht,
    wird er korrigiert statt ein zweiter Name danebengestellt."""
    neu = oe.set_fields(BESTAND, "OBS-S110-1", titel="Sinnhaftigkeit von Session-Dateien")
    assert "## OBS-S110-1 – Sinnhaftigkeit von Session-Dateien" in neu
    assert "## OBS-S110-1 – Erster" not in neu
    assert "- Status: NEU" in oe.get(neu, "OBS-S110-1")


def test_set_rejects_an_empty_title():
    try:
        oe.set_fields(BESTAND, "OBS-S110-1", titel="   ")
    except ValueError:
        return
    raise AssertionError("leerer Titel wurde akzeptiert")


def test_set_keeps_the_bezug_line():
    neu = oe.set_fields(BESTAND, "OBS-S110-2", status="VERWORFEN (Grund)")
    assert "- Bezug: OBS-S110-1" in oe.get(neu, "OBS-S110-2")


# --- Vorprägung (OBS-S112-8) -------------------------------------------------
# Die Erfassungsregel verlangt ein lösungsfreies `Entscheidung/Maßnahme`. Kommt eine
# Beobachtung aber vom User und nennt schon eine Maßnahme, blieben nur zwei Wege: tilgen
# (Informationsverlust) oder Ausnahme-Marker (wird zur Routine). Beides trat in S112 zweimal
# und in S115 erneut auf.
#
# Kern der Lösung: Die Information wird nicht getilgt, sondern beim Standardzugriff NICHT
# ausgegeben – denn eine Verifikationspflicht *nach* dem Lesen kommt zu spät. Wer den Volltext
# sieht, ist geprägt, egal was die Regel danach fordert.
VORPRAEGUNG_BESTAND = """## OBS-S115-9 – Etwas ist nicht ideal
- Quelle: User
- Status: NEU
- Impact: MITTEL    Häufigkeit: häufig
- Beobachtung: Das Ding klemmt in Fall X.
- Vorprägung: Der User halt Ansatz Z für den richtigen Weg.
- Entscheidung/Maßnahme: offen - beim Drain Kandidaten erstellen und bewerten
"""


def test_format_entry_writes_the_field_when_given():
    eintrag = oe.format_entry("OBS-S115-1", "T", "User", "MITTEL", "häufig",
                              "Beobachtet.", None, "keiner", vorpraegung="Ansatz Z.",
                              aufschubgrund=FELDER["aufschubgrund"])
    assert "- Vorprägung: Ansatz Z." in eintrag


def test_format_entry_omits_the_field_when_absent():
    eintrag = oe.format_entry("OBS-S115-1", "T", "User", "MITTEL", "häufig",
                              "Beobachtet.", None, "keiner",
                              aufschubgrund=FELDER["aufschubgrund"])
    assert "Vorprägung" not in eintrag


def test_field_sits_between_observation_and_decision():
    """Reihenfolge ist Teil des Formats – und macht beim Lesen der Datei die Trennung sichtbar."""
    eintrag = oe.format_entry("OBS-S115-1", "T", "User", "MITTEL", "häufig",
                              "Beobachtet.", None, "keiner", vorpraegung="Ansatz Z.",
                              aufschubgrund=FELDER["aufschubgrund"])
    zeilen = [z.split(":")[0] for z in eintrag.splitlines() if z.startswith("- ")]
    assert zeilen.index("- Beobachtung") < zeilen.index("- Vorprägung") < zeilen.index("- Entscheidung/Maßnahme")


def test_get_hides_the_field_by_default():
    ausgabe = oe.get(VORPRAEGUNG_BESTAND, "OBS-S115-9")
    assert "Ansatz Z" not in ausgabe
    assert "Beobachtung: Das Ding klemmt" in ausgabe


def test_get_points_to_the_retrieval_command():
    """Verbergen ohne Hinweis wäre stilles Tilgen – der Hinweis ist der Ersatz für das Feld."""
    ausgabe = oe.get(VORPRAEGUNG_BESTAND, "OBS-S115-9")
    assert "Vorprägung" in ausgabe
    assert "--vorprägung" in ausgabe
    assert "OBS-S115-9" in ausgabe


def test_get_reveals_the_field_on_request():
    ausgabe = oe.get(VORPRAEGUNG_BESTAND, "OBS-S115-9", mit_vorpraegung=True)
    assert "Ansatz Z" in ausgabe
    assert "--vorprägung" not in ausgabe


def test_get_stays_silent_for_entries_without_the_field():
    assert "Vorprägung" not in oe.get(BESTAND, "OBS-S110-1")


def test_append_extends_the_observation_in_place():
    """Konsolidierung: Der Drain-Skill verlangt, den tragenden Eintrag zu ERWEITERN.

    Ohne diesen Weg landet jede Konsolidierung im Hand-Edit der ganzen Datei – also im
    Pfad, den die Script-Pflicht gerade vermeiden soll (S115).
    """
    neu = oe.append_beobachtung(BESTAND, "OBS-S110-1", "Zweite Ausprägung (S115): auch bei X.")
    eintrag = oe.get(neu, "OBS-S110-1")
    assert "Zweite Ausprägung (S115): auch bei X." in eintrag
    # Der bestehende Text bleibt vollständig davor stehen.
    alt = oe.get(BESTAND, "OBS-S110-1")
    alte_beobachtung = [z for z in alt.splitlines() if z.startswith("- Beobachtung:")][0]
    assert alte_beobachtung[:-1] in eintrag


def test_append_keeps_the_other_fields_untouched():
    neu = oe.append_beobachtung(BESTAND, "OBS-S110-2", "Nachtrag.")
    eintrag = oe.get(neu, "OBS-S110-2")
    assert "- Status: NEU" in eintrag
    assert "- Bezug: OBS-S110-1" in eintrag


def test_append_stays_on_one_line():
    """Die Beobachtung ist EIN Feld – ein Zeilenumbruch würde das Format brechen."""
    neu = oe.append_beobachtung(BESTAND, "OBS-S110-1", "Nachtrag.")
    zeilen = [z for z in neu.splitlines() if z.startswith("- Beobachtung:")]
    assert len(zeilen) == 2  # unverändert: je Eintrag genau eine
    assert all("Nachtrag." not in z or z.startswith("- Beobachtung:") for z in neu.splitlines())


def test_append_takes_the_text_literally():
    text = r"Muster `//\s*ADR-` und Gruppe \1."
    neu = oe.append_beobachtung(BESTAND, "OBS-S110-1", text)
    assert text in oe.get(neu, "OBS-S110-1")


def test_append_rejects_unknown_ids():
    try:
        oe.append_beobachtung(BESTAND, "OBS-S999-9", "x")
    except ValueError as fehler:
        assert "OBS-S999-9" in str(fehler)
    else:
        raise AssertionError("unbekannte ID wurde akzeptiert")


def test_set_takes_the_value_literally_not_as_regex_template():
    """Der Wert ist Text, kein Ersetzungs-Template.

    In S115 blockierte das eine Drain-Eintragung: Ein Wert mit `\\s` (aus einem zitierten
    Regex) brach mit „bad escape“ ab. Der stillere Fall ist schlimmer – `\\1` wäre klanglos
    durch eine Regex-Gruppe ersetzt worden, also Datenkorruption statt Fehler.
    """
    wert = r"Muster war `//\s*ADR-` und Gruppe \1, Pfad C:\temp"
    neu = oe.set_fields(BESTAND, "OBS-S110-1", entscheidung=wert)
    assert f"- Entscheidung/Maßnahme: {wert}" in oe.get(neu, "OBS-S110-1")


def test_set_rejects_unknown_ids():
    try:
        oe.set_fields(BESTAND, "OBS-S999-9", status="X")
    except ValueError as fehler:
        assert "OBS-S999-9" in str(fehler)
    else:
        raise AssertionError("unbekannte ID wurde akzeptiert")


def test_set_changes_both_fields_at_once():
    neu = oe.set_fields(BESTAND, "OBS-S110-1", status="VERWORFEN (Gegenstand entfallen)",
                        entscheidung="Der betroffene Code existiert nicht mehr.")
    eintrag = oe.get(neu, "OBS-S110-1")
    assert "VERWORFEN (Gegenstand entfallen)" in eintrag
    assert "existiert nicht mehr" in eintrag


# --- Aufschubgrund und feste Wertebereiche (S133) ---------------------------------
def test_neuer_eintrag_traegt_den_aufschubgrund_als_eigene_zeile():
    eintrag = oe.format_entry("OBS-S114-1", **FELDER)
    assert "\n- Aufschubgrund: User – eigener Umbau, auf später gelegt\n" in eintrag
    oe.pruefe_wohlgeformt("OBS-S114-1", eintrag)


def test_ohne_tragenden_aufschubgrund_entsteht_kein_eintrag():
    with pytest.raises(ValueError):
        oe.format_entry("OBS-S114-1", **{**FELDER, "aufschubgrund": "User"})


def test_unbekannte_quelle_wird_abgewiesen():
    """LL-S131-1 trug 'Agent' – ein Wert ohne definierte Bedeutung kam durch den Freitext."""
    with pytest.raises(ValueError):
        oe.format_entry("OBS-S114-1", **{**FELDER, "quelle": "Agent"})


def test_kombinierte_quelle_bleibt_bei_obs_zulaessig():
    eintrag = oe.format_entry("OBS-S114-1", **{**FELDER, "quelle": "User + Orchestrator"})
    assert "- Quelle: User + Orchestrator" in eintrag


def test_set_schreibt_das_fenster_mit_halbgeviertstrich():
    neu = oe.set_fields(BESTAND, "OBS-S110-1", status="WIEDERVORLAGE S120-S125")
    assert "- Status: WIEDERVORLAGE S120–S125" in oe.get(neu, "OBS-S110-1")


def test_set_weist_ein_umgekehrtes_fenster_ab():
    with pytest.raises(ValueError, match="'WIEDERVORLAGE S125–S120' – das Fenster endet vor seinem Anfang"):
        oe.set_fields(BESTAND, "OBS-S110-1", status="WIEDERVORLAGE S125–S120")


def test_set_weist_status_ohne_bekanntes_schluesselwort_ab():
    with pytest.raises(ValueError):
        oe.set_fields(BESTAND, "OBS-S110-1", status="ERLEDIGT")


# --- Korrektur ohne Hand-Edit ---------------------------------------------------
def _feldfolge(eintrag: str) -> list[str]:
    return [z.split(":")[0] for z in eintrag.splitlines() if z.startswith("- ")]


def test_set_ersetzt_die_beobachtung_statt_sie_zu_erweitern():
    neu = oe.set_fields(BESTAND, "OBS-S110-1", beobachtung="korrigierter Text")
    eintrag = oe.get(neu, "OBS-S110-1")
    assert "- Beobachtung: korrigierter Text" in eintrag
    assert "irgendwas" not in eintrag
    assert oe.get(neu, "OBS-S110-2") == oe.get(BESTAND, "OBS-S110-2")


def test_set_weist_eine_leere_beobachtung_ab():
    with pytest.raises(ValueError):
        oe.set_fields(BESTAND, "OBS-S110-1", beobachtung="  ")


def test_set_fuegt_die_vorpraegung_hinter_der_beobachtung_ein():
    neu = oe.set_fields(BESTAND, "OBS-S110-1", vorpraegung="User denkt an Lösung X")
    eintrag = oe.get(neu, "OBS-S110-1", mit_vorpraegung=True)
    assert "- Vorprägung: User denkt an Lösung X" in eintrag
    folge = _feldfolge(eintrag)
    assert folge.index("- Beobachtung") + 1 == folge.index("- Vorprägung")


def test_set_ersetzt_eine_vorhandene_vorpraegung():
    text = oe.set_fields(BESTAND, "OBS-S110-1", vorpraegung="alt")
    neu = oe.set_fields(text, "OBS-S110-1", vorpraegung="neu")
    eintrag = oe.get(neu, "OBS-S110-1", mit_vorpraegung=True)
    assert "- Vorprägung: neu" in eintrag and "- Vorprägung: alt" not in eintrag


def test_der_fall_aus_s125_laesst_sich_in_einem_aufruf_korrigieren():
    """Die Zielvorstellung des Users stand in der Beobachtung statt in der Vorprägung."""
    falsch = oe.set_fields(BESTAND, "OBS-S110-1",
                           beobachtung="irgendwas. Der User will Lösung X.")
    neu = oe.set_fields(falsch, "OBS-S110-1", beobachtung="irgendwas.",
                        vorpraegung="Der User will Lösung X.")
    assert "Lösung X" not in oe.get(neu, "OBS-S110-1")  # Standardzugriff: neutral
    assert "Lösung X" in oe.get(neu, "OBS-S110-1", mit_vorpraegung=True)


def test_set_fuegt_den_aufschubgrund_vor_der_entscheidung_ein():
    neu = oe.set_fields(BESTAND, "OBS-S110-1", zusammen="keiner",
                        aufschubgrund="User – eigener Umbau, auf später gelegt")
    folge = _feldfolge(oe.get(neu, "OBS-S110-1"))
    # Position wie bei neuen Einträgen: Zusammen-erledigen, Aufschubgrund, Entscheidung.
    assert folge.index("- Zusammen-erledigen") + 1 == folge.index("- Aufschubgrund") \
        == folge.index("- Entscheidung/Maßnahme") - 1


def test_set_ersetzt_einen_vorhandenen_aufschubgrund():
    text = oe.set_fields(BESTAND, "OBS-S110-1", aufschubgrund="User – eigener Umbau, auf später gelegt")
    neu = oe.set_fields(text, "OBS-S110-1", aufschubgrund="User – später entschieden")
    eintrag = oe.get(neu, "OBS-S110-1")
    assert "- Aufschubgrund: User – später entschieden" in eintrag
    assert "eigener Umbau" not in eintrag


def test_set_prueft_den_aufschubgrund_wie_die_erfassung():
    with pytest.raises(ValueError):
        oe.set_fields(BESTAND, "OBS-S110-1", aufschubgrund="später")


# --- Abruf aus dem Archiv ---------------------------------------------------------------

def test_get_findet_einen_archivierten_eintrag(monkeypatch, capsys):
    """Entschiedene Beobachtungen werden weiter genannt, also muss `get` sie auch finden."""
    obs = import_module("prozesscode.obs")
    assert cli_aufruf(monkeypatch, obs, "get", "OBS-S160-1") == 0
    aus = capsys.readouterr().out
    assert aus.startswith("## OBS-S160-1 – ") and "- Status: UMGESETZT" in aus


def test_get_meldet_was_weder_offen_noch_archiviert_ist(monkeypatch, capsys):
    obs = import_module("prozesscode.obs")
    assert cli_aufruf(monkeypatch, obs, "get", "OBS-S999-1") == 1
    assert "Archiv): OBS-S999-1" in capsys.readouterr().err


def test_get_nimmt_den_offenen_vor_dem_archivierten(monkeypatch, capsys, tmp_path):
    obs = import_module("prozesscode.obs")
    offen, archiv = tmp_path / "o.md", tmp_path / "a.md"
    offen.write_text("## OBS-S001-1 – Offen\n- Status: NEU\n", encoding="utf-8")
    archiv.write_text("## OBS-S001-1 – Alt\n- Status: VERWORFEN\n", encoding="utf-8")
    monkeypatch.setattr(obs, "obs_path", lambda: offen)
    monkeypatch.setattr(obs, "archiv_path", lambda: archiv)
    assert cli_aufruf(monkeypatch, obs, "get", "OBS-S001-1") == 0
    assert capsys.readouterr().out.startswith("## OBS-S001-1 – Offen")
