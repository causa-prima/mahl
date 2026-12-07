"""Tests für lessons_entry.py – einzelne Learnings lesen und erfassen.

Die Struktur ist parse-kritisch: `retro_report.py` liest dieselben Bullets. Deshalb prüfen die
Tests die exakte Form und dass bestehende Einträge beim Anhängen unberührt bleiben. Der Bestand
mischt beide Formate, wie die Datei nach der Umstellung: Einträge im alten Format mit Tags
bleiben bis zur nächsten Retro stehen.
"""
import pytest

from prozesscode import lessons_entry as le

BESTAND = """# Lessons Learned

<!-- Header
  - **LL-S<NNN>-<n> – Kurztitel**
-->

## Session 113 – 2026-08-01

- **[HOCH] [PROZESS] [Doku] LL-S113-1 – Erster Titel**
  Quelle: User
  Was: Etwas passierte.
  Warum: Ursache.
  Regel: Mach es anders.

- **[MITTEL] [TOOLING] [Hook/Script] LL-S113-2 – Zweiter Titel**
  Quelle: Orchestrator
  Was: Noch etwas.
  Warum: Andere Ursache.
  Regel: Mach es so.

## Session 112 – 2026-07-31

- **[GERING] [AGENT] [Review] LL-S112-1 – Dritter Titel**
  Quelle: Subagent
  Was: Drittens.
  Warum: Weil.
  Regel: Denk dran.

## Session 114 – 2026-08-02

- **LL-S114-1 – Vierter Titel**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: SELBST
  Ursache: WERKZEUG (geprüft: Lauf zeigt den Fehler)
  Was: Viertens.
  Warum: Das Werkzeug.
  Behandelt: Fix in abc1234
"""

FELDER = dict(
    titel="Neuer Titel",
    quelle="Orchestrator",
    stufe="GEFANGEN",
    gefunden_durch="REVIEW",
    taetigkeit="DOKU",
    fehlgriff="UNGEPRÜFT",
    ursache="IM KONTEXT, NICHT ANGEWENDET",
    anker="KPI-kommunikation",
    beleg="principles.md per Session-Start geladen",
    was="Es geschah dies.",
    warum="Weil jenes.",
    behandelt="Fix in abc1234",
)


def _mit(**abweichung) -> dict:
    return {**FELDER, **abweichung}


# --- Lesen -------------------------------------------------------------------
def test_get_returns_only_the_requested_entry():
    eintrag = le.get(BESTAND, "LL-S113-1")
    assert "Erster Titel" in eintrag
    assert "Zweiter Titel" not in eintrag
    assert "Regel: Mach es anders." in eintrag


def test_get_stops_before_the_next_session_heading():
    eintrag = le.get(BESTAND, "LL-S113-2")
    assert "Session 112" not in eintrag
    assert "LL-S112-1" not in eintrag


def test_get_reads_the_last_entry_of_the_file():
    eintrag = le.get(BESTAND, "LL-S112-1")
    assert "Dritter Titel" in eintrag
    assert "Regel: Denk dran." in eintrag


def test_get_returns_none_for_unknown_ids():
    assert le.get(BESTAND, "LL-S999-9") is None


def test_spans_cover_every_entry_of_both_formats_but_not_the_header():
    assert sorted(le.entry_spans(BESTAND)) == ["LL-S112-1", "LL-S113-1", "LL-S113-2", "LL-S114-1"]


def test_get_reads_an_entry_in_the_new_format():
    eintrag = le.get(BESTAND, "LL-S114-1")
    assert eintrag.startswith("- **LL-S114-1 – Vierter Titel**")
    assert eintrag.endswith("Behandelt: Fix in abc1234")


# --- ID-Vergabe --------------------------------------------------------------
def test_next_id_continues_the_session_series():
    assert le.next_id(BESTAND, 113) == "LL-S113-3"


def test_next_id_continues_after_an_entry_in_the_new_format():
    assert le.next_id(BESTAND, 114) == "LL-S114-2"


def test_next_id_starts_at_one_for_a_fresh_session():
    assert le.next_id(BESTAND, 115) == "LL-S115-1"


# --- Format ------------------------------------------------------------------
def test_bullet_has_the_canonical_form():
    assert le.format_entry("LL-S115-1", **FELDER) == (
        "- **LL-S115-1 – Neuer Titel**\n"
        "  Quelle: Orchestrator\n"
        "  Stufe: GEFANGEN\n"
        "  Gefunden durch: REVIEW\n"
        "  Tätigkeit: DOKU\n"
        "  Fehlgriff: UNGEPRÜFT\n"
        "  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation"
        " (geprüft: principles.md per Session-Start geladen)\n"
        "  Was: Es geschah dies.\n"
        "  Warum: Weil jenes.\n"
        "  Behandelt: Fix in abc1234\n"
    )


def test_generated_bullet_is_found_by_the_own_parser():
    """Rundlauf: Was `format_entry` schreibt, muss `entry_spans` wiederfinden."""
    neu, lid = le.add(BESTAND, 115, **FELDER)
    assert le.get(neu, lid) == le.format_entry(lid, **FELDER).rstrip()


# --- Stufe ---------------------------------------------------------------------
@pytest.mark.parametrize("seit, grenze, zeile", [
    ("S110", "committet", "  Stufe: DURCHGERUTSCHT seit S110 (committet)"),
    ("?", "an den User", "  Stufe: DURCHGERUTSCHT seit ? (an den User)"),
    ("S099", "in Betrieb", "  Stufe: DURCHGERUTSCHT seit S099 (in Betrieb)"),
])
def test_durchgerutscht_nennt_seit_und_grenze(seit, grenze, zeile):
    bullet = le.format_entry("LL-S115-1", **_mit(stufe="DURCHGERUTSCHT", seit=seit, grenze=grenze))
    assert zeile in bullet.splitlines()


@pytest.mark.parametrize("abweichung", [
    dict(stufe="DURCHGERUTSCHT"),
    dict(stufe="DURCHGERUTSCHT", seit="S110"),
    dict(stufe="DURCHGERUTSCHT", grenze="committet"),
    dict(stufe="GEFANGEN", seit="S110", grenze="committet"),
    dict(stufe="GEFANGEN", grenze="committet"),
    dict(stufe="DURCHGERUTSCHT", seit="110", grenze="committet"),
    dict(stufe="DURCHGERUTSCHT", seit="S110", grenze="gepusht"),
], ids=["ohne beides", "ohne grenze", "ohne seit", "gefangen mit beidem",
        "gefangen mit grenze", "seit ohne S", "unbekannte grenze"])
def test_seit_und_grenze_genau_bei_durchgerutscht(abweichung):
    with pytest.raises(ValueError) as fehler:
        le.format_entry("LL-S115-1", **_mit(**abweichung))
    assert str(fehler.value) == le.STUFE_FEHLER.format(
        grenzen="committet | in Betrieb | an den User")


# --- Gefunden durch --------------------------------------------------------------
def test_durchgelassen_von_steht_in_der_zeile_gefunden_durch():
    bullet = le.format_entry("LL-S115-1", **_mit(gefunden_durch="USER",
                                                 durchgelassen_von="review-code"))
    assert "  Gefunden durch: USER; durchgelassen von: review-code" in bullet.splitlines()


# --- Aufzählungen ------------------------------------------------------------------
@pytest.mark.parametrize("feld, wert, meldung", [
    ("stufe", "GEFUNDEN", "Stufe: 'GEFUNDEN' ist nicht zulässig. Erlaubt: GEFANGEN, DURCHGERUTSCHT"),
    ("gefunden_durch", "AGENT", "Gefunden durch: 'AGENT' ist nicht zulässig. Erlaubt: USER, "
                                "REVIEW, AUTOMATIK, SELBST, ANDERER AGENT"),
    ("taetigkeit", "CODE", "Tätigkeit: 'CODE' ist nicht zulässig. Erlaubt: AUSSAGE, AUFTRAG, "
                           "PRÜFURTEIL, PROZESSCODE, PRODUKTCODE, DOKU, BETRIEB"),
    ("fehlgriff", "WERKZEUG", "Fehlgriff: 'WERKZEUG' ist nicht zulässig. Erlaubt: SCHUTZ ENTFERNT, "
                              "PRÜFUNG UNTAUGLICH, UNGEPRÜFT, UNVOLLSTÄNDIG, ANDERE GRÖSSE, "
                              "REGEL VERFEHLT, AUSFÜHRUNG, SONSTIGES"),
    ("ursache", "UNBEKANNT", "Ursache: 'UNBEKANNT' ist nicht zulässig. Erlaubt: WERKZEUG, LÜCKE, "
                             "REGEL FALSCH, NICHT IM KONTEXT, IM KONTEXT, NICHT ANGEWENDET, "
                             "SONSTIGES"),
])
def test_wert_ausserhalb_der_aufzaehlung_wird_mit_feld_und_liste_abgewiesen(feld, wert, meldung):
    with pytest.raises(ValueError) as fehler:
        le.format_entry("LL-S115-1", **_mit(**{feld: wert}))
    assert str(fehler.value) == meldung


def test_fehlgriffe_stehen_in_pruefreihenfolge():
    """Die Reihenfolge ist die Entscheidungsregel (process.md), nicht Dekoration: Die Hilfe
    nennt die Werte in dieser Folge, und der erste zutreffende gilt."""
    assert le.FEHLGRIFF_WERTE == (
        "SCHUTZ ENTFERNT", "PRÜFUNG UNTAUGLICH", "UNGEPRÜFT", "UNVOLLSTÄNDIG",
        "ANDERE GRÖSSE", "REGEL VERFEHLT", "AUSFÜHRUNG", "SONSTIGES")


@pytest.mark.parametrize("feld, name", [("titel", "Titel"), ("was", "Was"), ("warum", "Warum"),
                                        ("behandelt", "Behandelt"), ("beleg", "Beleg")])
def test_rejects_empty_required_texts_naming_the_field(feld, name):
    with pytest.raises(ValueError, match=f"^{name} darf nicht leer sein"):
        le.format_entry("LL-S115-1", **_mit(**{feld: "  "}))


# --- Fehlgriff und Ursache ---------------------------------------------------------
def test_bei_ursache_werkzeug_entfaellt_der_fehlgriff():
    bullet = le.format_entry("LL-S115-1", **_mit(ursache="WERKZEUG", fehlgriff=None, anker=None,
                                                 beleg="Lauf zeigt den Absturz"))
    zeilen = bullet.splitlines()
    assert not any(z.startswith("  Fehlgriff:") for z in zeilen)
    assert "  Ursache: WERKZEUG (geprüft: Lauf zeigt den Absturz)" in zeilen


def test_bei_ursache_werkzeug_wird_ein_fehlgriff_abgewiesen():
    """Kein Denkfehler beteiligt – ein Fehlgriff behauptete einen."""
    with pytest.raises(ValueError, match="Fehlgriff"):
        le.format_entry("LL-S115-1", **_mit(ursache="WERKZEUG", anker=None))


def test_werkzeug_ist_keine_ursache_wenn_das_falsche_erzeugnis_eigener_prozesscode_ist():
    """Dann ist das Werkzeug das Erzeugnis, nicht die Ursache: beim Bau riss ein Schritt."""
    with pytest.raises(ValueError, match="PROZESSCODE") as fehler:
        le.format_entry("LL-S115-1", **_mit(ursache="WERKZEUG", fehlgriff=None, anker=None,
                                            taetigkeit="PROZESSCODE"))
    assert "Fehlgriff" in str(fehler.value)


def test_eigener_prozesscode_mit_fehlgriff_und_anderer_ursache_ist_zulaessig():
    bullet = le.format_entry("LL-S115-1", **_mit(ursache="LÜCKE", fehlgriff="UNVOLLSTÄNDIG",
                                                 anker=None, taetigkeit="PROZESSCODE"))
    assert "  Tätigkeit: PROZESSCODE" in bullet.splitlines()


@pytest.mark.parametrize("ursache", ["LÜCKE", "SONSTIGES", "IM KONTEXT, NICHT ANGEWENDET"])
def test_sonst_ist_der_fehlgriff_pflicht_und_die_meldung_nennt_die_werte(ursache):
    anker = "KPI-kommunikation" if ursache.startswith("IM KONTEXT") else None
    with pytest.raises(ValueError) as fehler:
        le.format_entry("LL-S115-1", **_mit(ursache=ursache, anker=anker, fehlgriff=None))
    assert str(fehler.value) == le.FEHLGRIFF_PFLICHT.format(
        werte="SCHUTZ ENTFERNT, PRÜFUNG UNTAUGLICH, UNGEPRÜFT, UNVOLLSTÄNDIG, ANDERE GRÖSSE, "
              "REGEL VERFEHLT, AUSFÜHRUNG, SONSTIGES")


@pytest.mark.parametrize("ursache", ["REGEL FALSCH", "NICHT IM KONTEXT",
                                     "IM KONTEXT, NICHT ANGEWENDET"])
def test_ursache_mit_regel_verlangt_den_anker(ursache):
    with pytest.raises(ValueError) as fehler:
        le.format_entry("LL-S115-1", **_mit(ursache=ursache, anker=None))
    assert str(fehler.value) == le.ANKER_PFLICHT.format(ursache=ursache)


@pytest.mark.parametrize("ursache", ["LÜCKE", "SONSTIGES"])
def test_ursache_ohne_regel_traegt_keinen_anker(ursache):
    """Gegenprobe zur Pflicht: Bei LÜCKE gibt es die Regel nicht, die der Anker nennte."""
    with pytest.raises(ValueError) as fehler:
        le.format_entry("LL-S115-1", **_mit(ursache=ursache))
    assert str(fehler.value) == le.ANKER_VERBOTEN.format(
        ursache=ursache, mit_anker="REGEL FALSCH, NICHT IM KONTEXT, IM KONTEXT, NICHT ANGEWENDET")


def test_anker_muss_die_form_eines_ankers_haben():
    with pytest.raises(ValueError) as fehler:
        le.format_entry("LL-S115-1", **_mit(anker="principles.md"))
    assert str(fehler.value) == le.ANKER_FORM.format(anker="principles.md")


def test_prinzip_ist_bei_nicht_im_kontext_kein_zulaessiger_anker():
    """Prinzipien lädt jeder Session-Start – sie waren im Kontext."""
    with pytest.raises(ValueError, match="KPI-"):
        le.format_entry("LL-S115-1", **_mit(ursache="NICHT IM KONTEXT"))


def test_bei_nicht_im_kontext_steht_die_konkrete_regel():
    bullet = le.format_entry("LL-S115-1", **_mit(ursache="NICHT IM KONTEXT",
                                                 anker="CGP-echtes-artefakt"))
    assert "  Ursache: NICHT IM KONTEXT – CGP-echtes-artefakt (geprüft: " in bullet


# --- Anhängen ----------------------------------------------------------------
def test_add_appends_into_the_existing_session_section():
    neu, lid = le.add(BESTAND, 113, **FELDER)
    assert lid == "LL-S113-3"
    abschnitt_start, abschnitt_ende = le.session_heading_span(neu, 113)
    assert lid in neu[abschnitt_start:abschnitt_ende]


def test_add_does_not_disturb_the_following_session():
    neu, _ = le.add(BESTAND, 113, **FELDER)
    assert le.get(neu, "LL-S112-1") == le.get(BESTAND, "LL-S112-1")
    assert "## Session 112 – 2026-07-31" in neu


def test_add_keeps_existing_entries_of_the_same_session():
    neu, _ = le.add(BESTAND, 113, **FELDER)
    assert le.get(neu, "LL-S113-1") == le.get(BESTAND, "LL-S113-1")


def test_add_creates_the_section_when_the_session_is_new():
    neu, lid = le.add(BESTAND, 115, heute="2026-08-03", **FELDER)
    assert "## Session 115 – 2026-08-03" in neu
    assert lid == "LL-S115-1"
    assert le.get(neu, lid) is not None


def test_new_section_is_appended_at_the_end():
    neu, _ = le.add(BESTAND, 115, heute="2026-08-03", **FELDER)
    assert neu.index("## Session 115") > neu.index("## Session 114")


def test_blank_line_separates_appended_entries():
    neu, lid = le.add(BESTAND, 113, **FELDER)
    vorher = neu.split(f"{lid} –")[0]
    assert vorher.endswith("Regel: Mach es so.\n\n- **")


# --- Session-Abschnitt -------------------------------------------------------
def test_session_span_is_none_for_an_unknown_session():
    assert le.session_heading_span(BESTAND, 999) is None


def test_session_span_ends_before_the_next_heading():
    start, ende = le.session_heading_span(BESTAND, 113)
    abschnitt = BESTAND[start:ende]
    assert "LL-S113-2" in abschnitt
    assert "LL-S112-1" not in abschnitt


# --- CM-Bezug ----------------------------------------------------------------
def test_cm_reference_is_optional():
    assert "CM-Bezug" not in le.format_entry("LL-S115-1", **FELDER)


def test_cm_reference_appears_as_the_last_body_line():
    zeilen = le.format_entry("LL-S115-1", **_mit(cm_bezug="CM-S116-1")).splitlines()
    assert zeilen[-1] == "  CM-Bezug: CM-S116-1"


@pytest.mark.parametrize("wert", ["neu", "irgendwas", "siehe oben", "CM", "S116-1"])
def test_cm_reference_rejects_free_text(wert):
    """Gegenprobe: Ohne Formprüfung bliebe der Bezug eine Formalie – jeder String ginge durch."""
    with pytest.raises(ValueError, match="CM-Bezug"):
        le.format_entry("LL-S115-1", **_mit(cm_bezug=wert))


def test_known_cm_ids_are_read_from_the_measures_file():
    """Ein Bezug auf eine nicht existierende CM wäre form-gültig und inhaltlich leer –
    eine tote Referenz. Deshalb kennt das Modul den Bestand."""
    bestand = (
        "# Countermeasures\n\n## Aktive Maßnahmen\n\n"
        "### CM-S116-1 – Titel\n**Status:** AKTIV | **Seit:** S116\n\n"
        "### CM-S078-2 – Anderer Titel\n**Status:** BEWÄHRT | **Seit:** S078\n"
    )
    assert le.cm_ids(bestand) == {"CM-S116-1", "CM-S078-2"}


def test_cm_nennt_liest_auch_die_letzte_massnahme_der_datei():
    """Ohne folgende Überschrift reicht der Eintrag bis zum Dateiende."""
    bestand = "### CM-S116-1 – Titel\n**Maßnahme:** …\n\n### CM-S140-3 – Letzte\nRückfall (LL-S158-1).\n"
    assert le.cm_nennt(bestand, "CM-S140-3", "LL-S158-1")
    assert not le.cm_nennt(bestand, "CM-S116-1", "LL-S158-1")


def test_cm_nennt_nichts_fuer_eine_unbekannte_massnahme():
    assert not le.cm_nennt("### CM-S116-1 – Titel\nLL-S158-1\n", "CM-S999-9", "LL-S158-1")


def test_cm_ids_ignores_mentions_outside_headings():
    """Gegenprobe: Eine im Fließtext erwähnte ID ist kein Eintrag – sonst gälte jede
    Erwähnung als Existenznachweis und die Prüfung liefe faktisch leer."""
    bestand = "### CM-S116-1 – Titel\n**Maßnahme:** vgl. CM-S999-9 und CM-S888-8.\n"
    assert le.cm_ids(bestand) == {"CM-S116-1"}


@pytest.mark.parametrize("quelle", ["Agent", "User + Orchestrator"])
def test_quelle_ausserhalb_des_wertebereichs_wird_abgewiesen(quelle):
    """LL-S131-1 trug 'Agent'. Ein LL hat genau eine Herkunft – kombiniert nur bei OBS."""
    with pytest.raises(ValueError):
        le.format_entry("LL-S115-1", **_mit(quelle=quelle))


# --- Früherer gleicher Fall: Merkmale und Filter -------------------------------------
# Bestandsform des Archivs ab S156 – zwei echte Einträge, Was/Warum/Behandelt gekürzt.
# LL-S159-8 trägt in der Ursache einen Retro-Vermerk, der den früheren Anker nennt: Der gehört
# nicht zum Eintrag.
ARCHIV_NEU = """# Lessons Learned

<!--
  - **LL-S<NNN>-<n> – Kurztitel**
    Ursache: <…>[ – <Anker>] (geprüft: <Beleg am Log>)
-->

---

## Session 156 – 2026-11-28

- **LL-S156-3 – Aussage eines Skills über ein Werkzeug ungeprüft in einen anderen Skill übernommen**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: SELBST
  Tätigkeit: DOKU
  Fehlgriff: UNGEPRÜFT
  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation (geprüft: Log c604b8e3 ohne Compact; Edit am Skill committing in c604b8e3.jsonl:2185, Nachprüfung am Code ab c604b8e3.jsonl:2199, vor dem Commit; Prinzipien im Kontext)
  Was: Im Skill committing begründete ich etwas.
  Warum: Die Vorschrift eines Skills wurde als Beschreibung des Werkzeugs genommen.
  Behandelt: korrigiert; Rückfall an CM-S064-1 vermerkt
  CM-Bezug: CM-S064-1

## Session 159 – 2026-12-02

- **LL-S159-8 – Behebung von TD-S150-1 neu geschrieben – Belegsatz verloren, Reihenfolge widersprüchlich**
  Quelle: Orchestrator
  Stufe: GEFANGEN
  Gefunden durch: SELBST
  Tätigkeit: DOKU
  Fehlgriff: SCHUTZ ENTFERNT
  Ursache: LÜCKE (Retro S160: vorher IM KONTEXT, NICHT ANGEWENDET – CMT-gesamtpruefung; die Gesamtprüfung ist aber die Prüfung, die den Fehler fing)
  Was: Beim Zusammenführen fiel das Done-Kriterium aus der Behebung.
  Warum: Das Feld wurde als Ganzes neu formuliert.
  Behandelt: vor dem Commit 15a3d89 korrigiert
"""


def _merkmale(lid: str, text: str = ARCHIV_NEU) -> le.Merkmale:
    return le.merkmale(le.get(text, lid))


def test_merkmale_liest_titel_taetigkeit_fehlgriff_und_anker():
    assert _merkmale("LL-S156-3") == le.Merkmale(
        lid="LL-S156-3",
        titel="Aussage eines Skills über ein Werkzeug ungeprüft in einen anderen Skill übernommen",
        taetigkeit="DOKU", fehlgriff="UNGEPRÜFT", anker="KPI-kommunikation")


def test_ein_anker_im_retro_vermerk_ist_nicht_der_anker_des_eintrags():
    assert _merkmale("LL-S159-8").anker is None
    assert _merkmale("LL-S159-8").fehlgriff == "SCHUTZ ENTFERNT"


def test_ohne_taetigkeit_und_fehlgriff_bleiben_die_felder_leer():
    """Die Zeilen fehlen etwa bei Ursache WERKZEUG – der Eintrag zählt trotzdem zum neuen Format."""
    assert _merkmale("LL-S114-1", BESTAND) == le.Merkmale(
        lid="LL-S114-1", titel="Vierter Titel", taetigkeit=None, fehlgriff=None, anker=None)


def test_ein_eintrag_im_alten_format_hat_keine_merkmale():
    assert _merkmale("LL-S113-1", BESTAND) is None


def test_merkmale_aller_texte_in_reihenfolge_und_zahl_der_alten():
    neu, alt = le.merkmale_aller([BESTAND, ARCHIV_NEU])
    assert [m.lid for m in neu] == ["LL-S114-1", "LL-S156-3", "LL-S159-8"]
    assert alt == 3


@pytest.mark.parametrize("filter_, erwartet", [
    ({}, ["LL-S114-1", "LL-S156-3", "LL-S159-8"]),
    ({"anker": "KPI-kommunikation"}, ["LL-S156-3"]),
    ({"fehlgriff": "SCHUTZ ENTFERNT"}, ["LL-S159-8"]),
    ({"taetigkeit": "DOKU"}, ["LL-S156-3", "LL-S159-8"]),
    ({"taetigkeit": "DOKU", "fehlgriff": "UNGEPRÜFT"}, ["LL-S156-3"]),
    ({"anker": "KPI-kommunikation", "fehlgriff": "SCHUTZ ENTFERNT"}, []),
    ({"anker": "KPI-kommunikation", "taetigkeit": "AUSSAGE"}, []),
    # Der Anker im Retro-Vermerk trifft nicht.
    ({"anker": "CMT-gesamtpruefung"}, []),
])
def test_filter_verknuepft_alle_angegebenen_merkmale(filter_, erwartet):
    neu, _ = le.merkmale_aller([BESTAND, ARCHIV_NEU])
    assert [m.lid for m in le.filtere(neu, **filter_)] == erwartet


def test_archiv_pfade_sind_die_session_archive_in_namensfolge(tmp_path):
    archiv = tmp_path / "docs/kaizen/archive"
    archiv.mkdir(parents=True)
    for name in ("session_156_to_159.md", "session_048_to_055.md", "observations_archive.md",
                 "einstufung_s133_bis_s155.md", "session_001_to_046.legacy"):
        (archiv / name).write_text("", encoding="utf-8")
    assert [p.name for p in le.archiv_pfade(tmp_path)] == ["session_048_to_055.md",
                                                          "session_156_to_159.md"]
