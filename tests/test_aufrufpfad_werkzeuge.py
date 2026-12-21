"""Aufrufpfad der schreibenden und auswertenden Werkzeuge: Argumente → `main()` → Wirkung.

Schreibende Werkzeuge laufen gegen Dateien in `tmp_path` – nie gegen die echten Tracker.
Hintergrund und Maßgabe: tests/test_aufrufpfad.py, CGP-echtes-artefakt.
"""
import json
from datetime import date
from importlib import import_module

import pytest

from conftest import cli_aufruf
from prozesscode import obs_entry
from test_lessons_entry import ARCHIV_NEU, BESTAND


def _obs_eintrag(oid: str, status: str = "NEU") -> str:
    text = obs_entry.format_entry(
        oid, titel="Probe", quelle="User", impact="MITTEL", haeufigkeit="häufig",
        beobachtung="Etwas fiel auf.", bezug=None,
        zusammen="keiner", aufschubgrund="User – eigener Umbau, auf später gelegt")
    return text.replace("- Status: NEU", f"- Status: {status}")


# --- lessons ------------------------------------------------------------------------
LL_ARGUMENTE = ["add", "--titel", "Probe", "--stufe", "DURCHGERUTSCHT", "--seit", "S998",
                "--grenze", "an den User", "--gefunden-durch", "USER",
                "--durchgelassen-von", "review-code", "--taetigkeit", "AUSSAGE",
                "--fehlgriff", "UNVOLLSTÄNDIG", "--ursache", "IM KONTEXT, NICHT ANGEWENDET",
                "--anker", "KPI-kommunikation", "--beleg", "Session-Start-Block 3",
                "--was", "W.", "--warum", "U.", "--behandelt", "B.", "--session", "999"]


@pytest.fixture
def ll_datei(tmp_path, monkeypatch):
    datei = tmp_path / "lessons_learned.md"
    datei.write_text("# Lessons Learned\n\n---\n", encoding="utf-8")
    monkeypatch.setattr(import_module("prozesscode.lessons"), "ll_path", lambda: datei)
    monkeypatch.setattr(import_module("prozesscode.lessons"), "archiv_pfade", lambda: [])
    return datei


@pytest.fixture
def ll_mit_archiven(tmp_path, monkeypatch):
    """Aktuelle Datei und zwei Archive in Bestandsform: eins im alten, eins im neuen Format."""
    alt = tmp_path / "session_112_to_114.md"
    alt.write_text(BESTAND, encoding="utf-8")
    neu = tmp_path / "session_156_to_159.md"
    neu.write_text(ARCHIV_NEU, encoding="utf-8")
    aktuell = tmp_path / "lessons_learned.md"
    aktuell.write_text("# Lessons Learned\n\n---\n", encoding="utf-8")
    modul = import_module("prozesscode.lessons")
    monkeypatch.setattr(modul, "ll_path", lambda: aktuell)
    monkeypatch.setattr(modul, "archiv_pfade", lambda: [alt, neu])
    return modul


@pytest.mark.aufrufpfad("lessons")
def test_lessons_add_schreibt_den_eintrag_mit_allen_argumenten(ll_datei, monkeypatch):
    code = cli_aufruf(monkeypatch, import_module("prozesscode.lessons"),
                *LL_ARGUMENTE, "--quelle", "Orchestrator")
    inhalt = ll_datei.read_text(encoding="utf-8")
    assert code == 0
    assert inhalt.endswith(
        "## Session 999 – " + date.today().isoformat() + "\n\n"
        "- **LL-S999-1 – Probe**\n"
        "  Quelle: Orchestrator\n"
        "  Stufe: DURCHGERUTSCHT seit S998 (an den User)\n"
        "  Gefunden durch: USER; durchgelassen von: review-code\n"
        "  Tätigkeit: AUSSAGE\n"
        "  Fehlgriff: UNVOLLSTÄNDIG\n"
        "  Ursache: IM KONTEXT, NICHT ANGEWENDET – KPI-kommunikation"
        " (geprüft: Session-Start-Block 3)\n"
        "  Was: W.\n"
        "  Warum: U.\n"
        "  Behandelt: B.\n")


def test_lessons_add_nennt_die_massnahme_der_bruchstelle_ohne_cm_bezug(ll_datei, monkeypatch,
                                                                      capsys):
    """Ohne den Hinweis bleibt ein Rückfall an der Maßnahme der Bruchstelle leicht unvermerkt.
    Gelesen wird die echte Tabelle in process.md."""
    modul = import_module("prozesscode.lessons")
    argumente = [a if a != "UNVOLLSTÄNDIG" else "PRÜFUNG UNTAUGLICH" for a in LL_ARGUMENTE]
    code = cli_aufruf(monkeypatch, modul, *argumente, "--quelle", "Orchestrator")
    ausgabe = capsys.readouterr().out
    assert code == 0                                  # Hinweis, keine Sperre
    assert "LL-S999-1" in ll_datei.read_text(encoding="utf-8")
    # Zwei Maßnahmen an einer Bruchstelle: alle genannt, die erste als Sprungziel.
    assert modul.BRUCHSTELLE_HINWEIS.format(
        fehlgriff="PRÜFUNG UNTAUGLICH", ids="CM-S116-1, CM-S133-1", erste="CM-S116-1") in ausgabe


def test_bruchstellen_tabelle_im_bestand_ordnet_alle_vier_fehlgriffe_zu():
    """Gegen die echte process.md – nach einem Umbau der Tabelle wird das hier rot."""
    from prozesscode import lessons_entry as le
    zuordnung = le.bruchstellen_massnahmen(le.process_path().read_text(encoding="utf-8"))
    assert zuordnung == {"UNGEPRÜFT": ["CM-S064-1"],
                         "PRÜFUNG UNTAUGLICH": ["CM-S116-1", "CM-S133-1"],
                         "UNVOLLSTÄNDIG": ["CM-S095-2"], "ANDERE GRÖSSE": ["CM-S127-1"]}


def test_lessons_add_meldet_eine_unlesbare_bruchstellen_tabelle(ll_datei, tmp_path, monkeypatch,
                                                              capsys):
    """Leer heißt hier nicht „kein Rückfall" – sonst fiele der Hinweis still aus."""
    leer = tmp_path / "process.md"
    leer.write_text("# Prozess\n", encoding="utf-8")
    modul = import_module("prozesscode.lessons")
    monkeypatch.setattr(modul, "process_path", lambda: leer)
    code = cli_aufruf(monkeypatch, modul, *LL_ARGUMENTE, "--quelle", "Orchestrator")
    assert code == 0
    assert modul.BRUCHSTELLEN_UNLESBAR in capsys.readouterr().out


def test_lessons_add_schweigt_mit_cm_bezug(ll_datei, monkeypatch, capsys):
    """Mit Bezug ist der Vermerk schon geprüft (`_pruefe_massnahmen`) – der Hinweis wäre Rauschen."""
    modul = import_module("prozesscode.lessons")
    monkeypatch.setattr(modul, "_pruefe_massnahmen", lambda *_a: None)
    cli_aufruf(monkeypatch, modul, *LL_ARGUMENTE, "--quelle", "Orchestrator",
               "--cm-bezug", "CM-S095-2")
    assert "Hinweis" not in capsys.readouterr().out


def test_lessons_add_schweigt_ohne_bruchstellen_fehlgriff(ll_datei, monkeypatch, capsys):
    argumente = [a if a != "UNVOLLSTÄNDIG" else "REGEL VERFEHLT" for a in LL_ARGUMENTE]
    cli_aufruf(monkeypatch, import_module("prozesscode.lessons"),
               *argumente, "--quelle", "Orchestrator")
    assert "CM-" not in capsys.readouterr().out


def test_lessons_add_weist_einen_anker_ab_den_es_nicht_gibt(ll_datei, monkeypatch, capsys):
    """Die Form allein trüge nichts: Ein erfundener Anker sähe aus wie ein echter."""
    argumente = [a if a != "KPI-kommunikation" else "KPI-gibt-es-nicht" for a in LL_ARGUMENTE]
    code = cli_aufruf(monkeypatch, import_module("prozesscode.lessons"),
                      *argumente, "--quelle", "Orchestrator")
    assert code == 1
    assert "KPI-gibt-es-nicht" in capsys.readouterr().err
    assert "LL-S999" not in ll_datei.read_text(encoding="utf-8")


def test_lessons_add_ohne_fehlgriff_bei_werkzeug(ll_datei, monkeypatch):
    """Fehlgriff und Anker sind optional im Parser – ihre Pflicht prüft das Modul je Ursache."""
    weg = {"--fehlgriff", "--anker"}
    argumente, i = [], 0
    while i < len(LL_ARGUMENTE):
        if LL_ARGUMENTE[i] in weg:
            i += 2
            continue
        argumente.append(LL_ARGUMENTE[i])
        i += 1
    argumente[argumente.index("IM KONTEXT, NICHT ANGEWENDET")] = "WERKZEUG"
    code = cli_aufruf(monkeypatch, import_module("prozesscode.lessons"),
                      *argumente, "--quelle", "Orchestrator")
    assert code == 0
    assert "  Ursache: WERKZEUG (geprüft: Session-Start-Block 3)\n" in ll_datei.read_text(
        encoding="utf-8")


def test_lessons_get_liefert_den_eintrag_und_meldet_fehlende(ll_datei, monkeypatch, capsys):
    """Mutationssichtung S133: `set_defaults(func=cmd_get)` → None überlebte – der ganze
    `get`-Unterbefehl lief über keinen Test."""
    modul = import_module("prozesscode.lessons")
    cli_aufruf(monkeypatch, modul, *LL_ARGUMENTE, "--quelle", "Orchestrator")
    capsys.readouterr()
    code = cli_aufruf(monkeypatch, modul, "get", "LL-S999-1", "LL-S999-9")
    ausgabe = capsys.readouterr()
    assert "LL-S999-1 – Probe" in ausgabe.out
    assert "LL-S999-9" in ausgabe.err
    assert code == 1


@pytest.mark.aufrufpfad("lessons")
def test_lessons_get_findet_archivierte_eintraege_beider_formate(ll_mit_archiven, monkeypatch,
                                                                 capsys):
    code = cli_aufruf(monkeypatch, ll_mit_archiven, "get", "LL-S156-3", "LL-S113-2")
    ausgabe = capsys.readouterr().out
    assert code == 0
    assert ausgabe.startswith("- **LL-S156-3 – Aussage eines Skills")
    assert "\n\n- **[MITTEL] [TOOLING] [Hook/Script] LL-S113-2 – Zweiter Titel**" in ausgabe


def test_lessons_get_liefert_nach_einer_fehlenden_id_die_uebrigen(ll_mit_archiven, monkeypatch,
                                                                  capsys):
    code = cli_aufruf(monkeypatch, ll_mit_archiven, "get", "LL-S999-8", "LL-S156-3", "LL-S999-9")
    ausgabe = capsys.readouterr()
    assert code == 1
    assert "LL-S156-3 – Aussage eines Skills" in ausgabe.out
    assert ausgabe.err == "Nicht gefunden (lessons_learned.md und Archive): LL-S999-8, LL-S999-9\n"


@pytest.mark.aufrufpfad("lessons")
def test_lessons_list_nennt_die_treffer_und_was_durchsucht_wurde(ll_mit_archiven, monkeypatch,
                                                                 capsys):
    code = cli_aufruf(monkeypatch, ll_mit_archiven, "list", "--anker", "KPI-kommunikation",
                      "--fehlgriff", "UNGEPRÜFT", "--taetigkeit", "DOKU")
    assert code == 0
    assert capsys.readouterr().out == (
        "LL-S156-3 – Aussage eines Skills über ein Werkzeug ungeprüft in einen anderen Skill "
        "übernommen  [DOKU · UNGEPRÜFT · KPI-kommunikation]\n"
        "Durchsucht: 3 Einträge im neuen Format (S114–S159) aus lessons_learned.md und den "
        "Archiven; 3 ältere Einträge ohne diese Felder nicht durchsucht.\n")


@pytest.mark.parametrize("filter_, erwartet", [
    (["--anker", "KPI-kommunikation"], ["LL-S156-3"]),
    (["--fehlgriff", "SCHUTZ ENTFERNT"], ["LL-S159-8"]),
    (["--taetigkeit", "DOKU"], ["LL-S156-3", "LL-S159-8"]),
])
def test_lessons_list_wendet_jeden_filter_an(ll_mit_archiven, monkeypatch, capsys, filter_,
                                            erwartet):
    cli_aufruf(monkeypatch, ll_mit_archiven, "list", *filter_)
    zeilen = capsys.readouterr().out.splitlines()
    assert [z.split(" ")[0] for z in zeilen if z.startswith("LL-")] == erwartet


def test_lessons_list_ohne_filter_zeigt_fehlende_merkmale_als_strich(ll_mit_archiven,
                                                                     monkeypatch, capsys):
    cli_aufruf(monkeypatch, ll_mit_archiven, "list")
    assert "LL-S114-1 – Vierter Titel  [– · – · –]\n" in capsys.readouterr().out


def test_lessons_list_ohne_treffer_sagt_es(ll_mit_archiven, monkeypatch, capsys):
    code = cli_aufruf(monkeypatch, ll_mit_archiven, "list", "--anker", "KPR-gibt-es-nicht")
    ausgabe = capsys.readouterr().out
    assert code == 0
    assert ausgabe.startswith("Keine Treffer.\nDurchsucht: 3 Einträge")


def test_lessons_list_ohne_eintraege_im_neuen_format(ll_datei, monkeypatch, capsys):
    code = cli_aufruf(monkeypatch, import_module("prozesscode.lessons"), "list")
    assert code == 0
    assert capsys.readouterr().out == (
        "Keine Treffer.\nDurchsucht: keine Einträge im neuen Format; 0 ältere Einträge ohne "
        "diese Felder nicht durchsucht.\n")


def test_lessons_list_weist_einen_unbekannten_fehlgriff_ab(ll_mit_archiven, monkeypatch, capsys):
    code = cli_aufruf(monkeypatch, ll_mit_archiven, "list", "--fehlgriff", "UNGEPRUEFT")
    assert code == 2
    assert "UNGEPRÜFT" in capsys.readouterr().err


# --- lessons: Anschluss an die Maßnahme (CM-S078-2) -----------------------------------
CM_BESTAND = (
    "# Countermeasures\n\n## Aktive Maßnahmen\n\n"
    "### CM-S116-1 – Erste\n**Status:** AKTIV |\n**Maßnahme:** … {vermerk}\n\n"
    "### CM-S140-3 – Zweite\n**Status:** AKTIV |\n**Maßnahme:** … {vermerk_danach}\n\n"
    "## Bewährte Maßnahmen\n\nRückfall (LL-S999-1) unter einer anderen Überschrift.\n"
)


@pytest.fixture
def cm_datei(tmp_path, monkeypatch):
    datei = tmp_path / "countermeasures.md"
    monkeypatch.setattr(import_module("prozesscode.lessons"), "cm_path", lambda: datei)
    return datei


def _add(monkeypatch, *zusatz, behandelt="B."):
    argumente = [behandelt if a == "B." else a for a in LL_ARGUMENTE]
    return cli_aufruf(monkeypatch, import_module("prozesscode.lessons"),
                      *argumente, "--quelle", "Orchestrator", *zusatz)


def test_cm_bezug_gilt_erst_wenn_die_massnahme_den_neuen_eintrag_nennt(
        ll_datei, cm_datei, monkeypatch):
    """Vermerk vor Eintrag (process.md, Reaktion auf einen Defekt): Die Maßnahme nennt die ID,
    die das Script gleich vergibt – sonst behauptete der Bezug einen Vermerk, den es nicht gibt."""
    cm_datei.write_text(CM_BESTAND.format(vermerk="Rückfall (LL-S999-1).", vermerk_danach=""),
                        encoding="utf-8")
    assert _add(monkeypatch, "--cm-bezug", "CM-S116-1") == 0
    assert "  CM-Bezug: CM-S116-1\n" in ll_datei.read_text(encoding="utf-8")


@pytest.mark.parametrize("vermerk, vermerk_danach", [
    ("", ""),
    ("", "Rückfall (LL-S999-1)."),
    ("Rückfall (LL-S999-12).", ""),
], ids=["nirgends vermerkt", "an der Nachbar-CM", "andere ID mit gleichem Anfang"])
def test_cm_bezug_ohne_vermerk_nennt_die_zu_vermerkende_id(
        ll_datei, cm_datei, monkeypatch, capsys, vermerk, vermerk_danach):
    cm_datei.write_text(CM_BESTAND.format(vermerk=vermerk, vermerk_danach=vermerk_danach),
                        encoding="utf-8")
    vorher = ll_datei.read_text(encoding="utf-8")
    assert _add(monkeypatch, "--cm-bezug", "CM-S116-1") == 1
    assert capsys.readouterr().err == (
        "✗ CM-Bezug: CM-S116-1 nennt LL-S999-1 noch nicht. Erst dort vermerken – Rückfall oder "
        "neue Maßnahme, mit der ID LL-S999-1 (docs/kaizen/process.md, Reaktion auf einen "
        "Defekt) –, dann erneut erfassen.\n")
    assert ll_datei.read_text(encoding="utf-8") == vorher


def test_cm_bezug_auf_eine_unbekannte_massnahme_wird_abgewiesen(
        ll_datei, cm_datei, monkeypatch, capsys):
    """Gegenprobe: Die Fließtext-Erwähnung unter „Bewährte Maßnahmen" ist kein Eintrag."""
    cm_datei.write_text(CM_BESTAND.format(vermerk="", vermerk_danach="CM-S777-7"),
                        encoding="utf-8")
    assert _add(monkeypatch, "--cm-bezug", "CM-S777-7") == 1
    assert capsys.readouterr().err == (
        "✗ CM-Bezug: 'CM-S777-7' existiert nicht in docs/kaizen/countermeasures.md. Die richtige "
        "ID nennen; fehlt die Maßnahme noch, zuerst anlegen (Status OFFEN mit Termin, wenn sie "
        "nicht bis Session-Ende steht).\n")


def test_cm_id_im_text_von_behandelt_muss_es_geben(ll_datei, cm_datei, monkeypatch, capsys):
    cm_datei.write_text(CM_BESTAND.format(vermerk="", vermerk_danach=""), encoding="utf-8")
    assert _add(monkeypatch, behandelt="Rückfall an CM-S777-7, CM-S888-8 und CM-S116-1") == 1
    assert capsys.readouterr().err == (
        "✗ Behandelt: CM-S777-7, CM-S888-8 gibt es nicht in docs/kaizen/countermeasures.md. "
        "Vorhandene Maßnahmen: python3 -m prozesscode.cm list\n")


def test_erwaehnte_massnahme_ohne_cm_bezug_braucht_keinen_vermerk(ll_datei, cm_datei, monkeypatch):
    """Gegenprobe: Eine bloße Erwähnung („reiht sich in die Klasse von … ein“) behauptet keinen
    Vermerk – nur der CM-Bezug tut das."""
    cm_datei.write_text(CM_BESTAND.format(vermerk="", vermerk_danach=""), encoding="utf-8")
    assert _add(monkeypatch, behandelt="begründet keine: kein zuverlässiger Fix (gefangen); "
                                       "vgl. CM-S116-1") == 0


def test_ohne_genannte_massnahme_wird_die_massnahmen_datei_nicht_gebraucht(
        ll_datei, cm_datei, monkeypatch):
    """Die Datei gibt es hier nicht – ein Lesen schlüge fehl."""
    assert _add(monkeypatch) == 0
    assert not cm_datei.exists()


def test_cm_bezug_neu_wird_abgewiesen(ll_datei, cm_datei, monkeypatch, capsys):
    """Eine noch fehlende Maßnahme wird angelegt, bevor der Eintrag sie nennt – kein Platzhalter,
    den später niemand mehr einlöst."""
    vorher = ll_datei.read_text(encoding="utf-8")
    assert _add(monkeypatch, "--cm-bezug", "neu") == 1
    assert "CM-Bezug: 'neu' ist keine CM-ID" in capsys.readouterr().err
    assert ll_datei.read_text(encoding="utf-8") == vorher


def test_lessons_add_weist_eine_unbekannte_quelle_ab(ll_datei, monkeypatch, capsys):
    """D1 (S133) über den echten Weg: `--quelle Agent` darf nicht mehr durchkommen."""
    code = cli_aufruf(monkeypatch, import_module("prozesscode.lessons"), *LL_ARGUMENTE, "--quelle", "Agent")
    assert code == 1
    assert "Quelle" in capsys.readouterr().err
    assert "LL-S999" not in ll_datei.read_text(encoding="utf-8")


# --- obs-archive / obs-drain --------------------------------------------------------
@pytest.mark.aufrufpfad("obs-archive")
def test_obs_archive_dry_run_nennt_den_aufgeloesten_eintrag_und_schreibt_nichts(
        tmp_path, monkeypatch, capsys):
    obs = tmp_path / "observations.md"
    obs.write_text("# Beobachtungen\n\n" + _obs_eintrag("OBS-S100-1", "UMGESETZT (S101)")
                   + "\n" + _obs_eintrag("OBS-S100-2"), encoding="utf-8")
    archiv = tmp_path / "archiv.md"
    archiv.write_text("# Archiv\n", encoding="utf-8")
    vorher = obs.read_text(encoding="utf-8")
    code = cli_aufruf(monkeypatch, import_module("prozesscode.obs-archive"),
                "--file", str(obs), "--archive", str(archiv), "--dry-run")
    ausgabe = capsys.readouterr().out
    assert code == 0
    assert "OBS-S100-1" in ausgabe and "OBS-S100-2" not in ausgabe
    assert obs.read_text(encoding="utf-8") == vorher


@pytest.mark.aufrufpfad("obs-drain")
def test_obs_drain_liest_die_uebergebene_datei(tmp_path, capsys):
    obs = tmp_path / "observations.md"
    obs.write_text("# Beobachtungen\n\n" + _obs_eintrag("OBS-S100-1"), encoding="utf-8")
    code = import_module("prozesscode.obs-drain").main(["--file", str(obs)])
    assert code == 0
    assert "OBS-Drain" in capsys.readouterr().out


def test_obs_drain_meldet_fehlende_datei_statt_leer_zu_bleiben(tmp_path, capsys):
    code = import_module("prozesscode.obs-drain").main(["--file", str(tmp_path / "fehlt.md")])
    assert code == 1
    assert "nicht gefunden" in capsys.readouterr().err


# --- next_run -----------------------------------------------------------------------
@pytest.mark.aufrufpfad("next_run")
def test_next_run_check_prueft_das_echte_mapping(capsys):
    assert import_module("prozesscode.next_run").main(["--check"]) == 0
    assert "konsistent" in capsys.readouterr().out


# --- read-breakdown -----------------------------------------------------------------
@pytest.mark.aufrufpfad("read-breakdown")
def test_read_breakdown_since_ohne_sessions_meldet_sich(tmp_path, monkeypatch, capsys):
    modul = import_module("prozesscode.read-breakdown")
    monkeypatch.setattr(modul, "project_log_dir", lambda: tmp_path)
    code = cli_aufruf(monkeypatch, modul, "--since", "2999-01-01")
    assert code == 1
    assert "2999-01-01" in capsys.readouterr().err


# --- stryker-summary ----------------------------------------------------------------
@pytest.mark.aufrufpfad("stryker-summary")
def test_stryker_summary_liest_den_uebergebenen_report(tmp_path, monkeypatch, capsys):
    ort = {"start": {"line": 7, "column": 1}, "end": {"line": 7, "column": 5}}
    report = tmp_path / "lauf" / "reports" / "mutation-report.json"
    report.parent.mkdir(parents=True)
    report.write_text(json.dumps({"files": {"Server/Domain/A.cs": {"mutants": [
        {"id": "1", "status": "Killed", "mutatorName": "x", "location": ort},
        {"id": "2", "status": "Survived", "mutatorName": "Equality", "replacement": "!=",
         "location": ort}]}}}), encoding="utf-8")
    code = cli_aufruf(monkeypatch, import_module("prozesscode.stryker-summary"), str(report))
    ausgabe = capsys.readouterr().out
    assert code == 1  # ein Survivor ist kein bestandener Lauf
    assert "Score: 50.0%" in ausgabe and "Equality" in ausgabe
