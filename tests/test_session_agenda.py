"""Tests für session-agenda.py – Rangfolge, Stubs und Ausfall-Isolation.

Vier Zusagen, die der Session-Start hält:
  1. GENAU EINE „Nächste Aufgabe", nach fester Rangfolge (retro > abhaengigkeiten > obs-drain >
     priorities > next-run), und ihr Text ist BUCHSTÄBLICH die Ausgabe von `--only <name>` – keine
     zusammenfassende Kopfzeile davor, die den Inhalt darunter doppelte.
  2. Jeder unterdrückte Kandidat bleibt als Stub MIT MESSWERT sichtbar – man kann nicht
     anfordern, wovon man nicht weiß, dass es existiert, und der User übersteuert regelmäßig.
  3. Zustand, Aufgabe und Einzeiler stehen zusammenhängend am SCHLUSS, hinter dem
     unveränderlichen Rahmen (principles, Allow-Liste).
  4. Ein ausgefallenes Modul reißt die Agenda nicht mit, sondern meldet sich als Warnzeile.
     Ein leerer Session-Start wäre von „nichts zu tun" ununterscheidbar.
"""
import functools
import json
import subprocess
import sys
from datetime import date
from importlib import import_module
from pathlib import Path

import pytest
from conftest import git_repo

agenda = import_module("prozesscode.session-agenda")

REPO_ROOT = Path(__file__).resolve().parents[1]


_BESTANDSSCANS = ("anker-defekt", "ordinale")


@pytest.fixture(autouse=True, scope="module")
def _bestand_nur_einmal_pruefen():
    """Die Module `anker-defekt` und `ordinale` prüfen je ~1,7 s den ganzen Repo-Bestand, und
    elf Tests fuhren beide neu – zusammen rund 36 s, gut 90 % der Werkzeug-Suite (S133
    gemessen). Innerhalb eines Laufs ändert sich der Bestand nicht; geprüft wird er daher
    einmal. Gecacht wird der Eintrag in `MODULE`, nicht die Funktion: Tests, die
    `modul_anker_defekt()` direkt mit ersetztem Bestand rufen, bleiben unberührt.
    Subprozess-Tests (echter CLI-Pfad) erreicht der Cache bewusst nicht."""
    mp = pytest.MonkeyPatch()
    mp.setattr(agenda, "MODULE", [(n, a, functools.cache(f) if n in _BESTANDSSCANS else f)
                                  for n, a, f in agenda.MODULE])
    yield
    mp.undo()
# Als Modul starten, nicht als Datei: die Agenda nutzt paketinterne Importe und findet ihren
# Paketkontext nur so. `cwd` macht `prozesscode` für den Subprozess auffindbar.
CLI = ["-m", "prozesscode.session-agenda"]


def blocks(**beansprucht: bool) -> dict:
    """Blöcke für alle Module; genannte beanspruchen den Aufgaben-Slot."""
    return {
        name: agenda.Block(stub=f"{name}-stub", inhalt=f"{name}-inhalt",
                           beansprucht=beansprucht.get(name, False))
        for name, _art, _f in agenda.MODULE
    }


# --- Rangfolge ---------------------------------------------------------------
def test_retro_outranks_the_drain():
    assert agenda.waehle_aufgabe(blocks(retro=True, **{"obs-drain": True})) == "retro"


def test_drain_wins_when_no_retro_is_due():
    gewaehlt = agenda.waehle_aufgabe(blocks(**{"obs-drain": True, "priorities": True}))
    assert gewaehlt == "obs-drain"


def test_priorities_outrank_the_next_run():
    gewaehlt = agenda.waehle_aufgabe(blocks(priorities=True, **{"next-run": True}))
    assert gewaehlt == "priorities"


def test_next_run_is_the_last_resort():
    assert agenda.waehle_aufgabe(blocks(**{"next-run": True})) == "next-run"


def test_nothing_claims_yields_no_task():
    assert agenda.waehle_aufgabe(blocks()) is None


def test_stub_only_modules_never_claim():
    """Fällige Fragen, TD oder ungeplante Szenarien verlangen eine Entscheidung, keinen
    Arbeitstag – sonst verdrängte eine 34 Sessions alte Frage eine laufende Story."""
    alle_stubs = {name: True for name, art, _ in agenda.MODULE
                  if art in (agenda.STUB, agenda.VORLAGE)}
    assert {"td-due", "open-questions"} <= alle_stubs.keys()
    assert agenda.waehle_aufgabe(blocks(**alle_stubs)) is None


# --- Überblick für den User (Mod naechste-aufgabe) ----------------------------
ZUSTAND = ("**Phase:** SKELETON 🔄\n**Aktuelle Story:** US-602 (Rezept-Erfassung)\n"
           "**Nächster Lauf:** `run-9` „Anlegen·Validierung Titel und Anweisung\" (Full-Stack): "
           "„Ungültiger Titel\", „Schritt-Anweisung mit mehr als 1000 Zeichen\"\n"
           "  **Teil dieses Laufs** – Einträge …\n  - TD-S144-4 „…\"")


def _mit_zustand(bloecke: dict) -> dict:
    bloecke["memory-state"] = agenda.Block(stub="", inhalt=ZUSTAND)
    return bloecke


def test_ueberblick_nennt_aufgabe_mit_ausweg_story_und_lauf_ohne_szenarienliste():
    # Given – Retro fällig, Inhalt in der echten Form von modul_retro
    bloecke = _mit_zustand(blocks(retro=True))
    befund = "Retro-Auslöser: 15/15 Defekte, 3/15 Sessions  [RETRO FÄLLIG]"
    bloecke["retro"] = agenda.Block(stub=befund, beansprucht=True,
                                    inhalt=f"Retro – {befund}\n→ Session mit Skill `kaizen` beginnen.")
    # When
    ue = agenda.ueberblick(bloecke)
    # Then
    assert ue == {
        "aufgabe": befund,
        "weg": "Session mit Skill `kaizen` beginnen.",
        "phase": "SKELETON 🔄",
        "story": "US-602 (Rezept-Erfassung)",
        "lauf": "`run-9` „Anlegen·Validierung Titel und Anweisung\" (Full-Stack)",
        # Die Einzeiler in Rangfolge, nicht die Modulnamen: `ordinale` sagt dem User nichts.
        "befunde": [f"{n}-stub" for n, art, _ in agenda.MODULE if art == agenda.BEFUND],
        "vorlagen": [f"{n}-stub" for n, art, _ in agenda.MODULE if art == agenda.VORLAGE],
        "danach": [],
        "stand": [f"{n}-stub" for n, art, _ in agenda.MODULE
                  if art in (agenda.AUFGABE, agenda.STUB) and n != "retro"],
    }


def test_ueberblick_trennt_verdraengte_aufgaben_vom_stand():
    """Fällig, aber hinter der Aufgabe eingereiht, ist etwas anderes als ein Zählerstand unter
    seiner Schwelle – beides unter „Außerdem offen" las sich gleich."""
    ue = agenda.ueberblick(blocks(retro=True, priorities=True))
    assert ue["danach"] == ["priorities-stub"]
    assert "priorities-stub" not in ue["stand"] and "obs-drain-stub" in ue["stand"]


def test_ueberblick_ohne_aufgabe_und_ohne_weg():
    # Given – nichts beansprucht; ein Aufgabeninhalt ohne „→"-Zeile
    ue = agenda.ueberblick(_mit_zustand(blocks()))
    # Then
    assert (ue["aufgabe"], ue["weg"]) == (None, None)


def test_ueberblick_laesst_ausgefallenen_zustand_leer_statt_zu_raten():
    bloecke = blocks(retro=True)
    bloecke["memory-state"] = agenda.Block(stub="", inhalt="(kein Zustand lesbar)")
    ue = agenda.ueberblick(bloecke)
    assert (ue["phase"], ue["story"], ue["lauf"]) == (None, None, None)


def test_ueberblick_uebersteht_ein_ausgefallenes_zustandsmodul():
    """`sammle` lässt ein Modul, das wirft, aus den Blöcken weg – der Überblick bleibt lesbar."""
    bloecke = blocks(retro=True)
    del bloecke["memory-state"]
    ue = agenda.ueberblick(bloecke)
    assert (ue["aufgabe"], ue["story"]) == ("retro-stub", None)


@pytest.mark.aufrufpfad("session-agenda")
def test_ueberblick_ueber_die_cli_ist_json(monkeypatch, capsys):
    # Given – Module ersetzt, damit der Test nicht den ganzen Bestand prüft
    bloecke = _mit_zustand(blocks(retro=True))
    monkeypatch.setattr(agenda, "sammle", lambda: (bloecke, []))
    monkeypatch.setattr(sys, "argv", ["session-agenda", "--ueberblick"])
    # When
    code = agenda.main()
    # Then
    assert code == 0
    assert json.loads(capsys.readouterr().out)["aufgabe"] == "retro-stub"


# --- Rendern -----------------------------------------------------------------
def test_the_task_is_rendered_in_full():
    out = agenda.rendere(blocks(retro=True), [])
    assert "--- Nächste Aufgabe ---" in out
    assert "retro-inhalt" in out


def test_the_task_carries_no_summarising_headline():
    """Der Aufgabentext IST die `--only`-Ausgabe. Eine Kopfzeile aus dem Stub davor wäre
    dieselbe Information zweimal – genau die Doppelung, die S117 beanstandet wurde."""
    out = agenda.rendere(blocks(retro=True), [])
    assert "retro-stub" not in out


VERDRAENGT = {"retro": True, "priorities": True, "obs-drain": True}


def test_suppressed_candidates_stay_visible_as_stubs():
    out = agenda.rendere(blocks(**VERDRAENGT), [])
    assert "obs-drain-stub" in out and "priorities-stub" in out
    assert "obs-drain-inhalt" not in out  # unterdrückt heißt: nur der Einzeiler


def test_der_stand_unter_der_schwelle_erreicht_den_agenten_nicht():
    """Ein Zählerstand vor seinem Auslöser ist kein Auftrag; der User sieht ihn im Band,
    der Agent holt ihn bei Bedarf per `--only`."""
    out = agenda.rendere(blocks(retro=True, priorities=True), [])
    assert "priorities-stub" in out
    assert "obs-drain-stub" not in out and "ungeclusterte-szenarien-stub" not in out


def test_the_retrieval_command_is_offered_once():
    out = agenda.rendere(blocks(**VERDRAENGT), [])
    assert out.count(agenda.ABRUF) == 1


def test_the_retrieval_command_explains_its_placeholder():
    """`--only <name>` allein sagt nicht, welche Werte gültig sind (S117-Rückmeldung)."""
    out = agenda.rendere(blocks(**VERDRAENGT), [])
    assert "<name> = das Wort vor dem Doppelpunkt" in out


def test_vorlagen_stehen_voll_nach_den_befunden_mit_auftrag_zum_vorlegen():
    """Fällige Schuld und fällige Fragen verlangen eine Entscheidung des Users. Als Einzeiler
    blieben sie liegen, bis er sie bemerkte – vorgelegt werden sie nur, wenn der Agent es tut."""
    out = agenda.rendere(blocks(**VERDRAENGT), [])
    kopf = f"--- {agenda.VORLAGE_LABEL} ---"
    assert out.index(f"--- {agenda.BEFUND_LABEL} ---") < out.index(kopf)
    assert out.index(kopf) < out.index("open-questions-inhalt") < out.index("td-due-inhalt")
    assert out.index("td-due-inhalt") < out.index(f"--- {agenda.NACHRANG} ---")
    assert "vorlegen" in agenda.VORLAGE_LABEL


def test_silent_modules_produce_no_stub_line():
    """Ein Modul ohne Meldung (leerer Stub) darf keine leere Zeile erzeugen."""
    b = blocks()
    b["td-due"] = agenda.Block(stub="")
    assert "td-due" not in agenda.rendere(b, [])


def test_befunde_stehen_voll_zwischen_aufgabe_und_nachrang_mit_auftrag_an_den_agenten():
    """„Nachrangig, außer der User sagt es an" ließ Befunde liegen: Der User hätte sie sehen
    und ansprechen müssen. Ein Befund heißt, dass eine Prüfung umgangen wurde – der Agent
    nennt ihn deshalb selbst und fragt nach."""
    out = agenda.rendere(blocks(**VERDRAENGT), [])
    kopf = f"--- {agenda.BEFUND_LABEL} ---"
    assert out.index("retro-inhalt") < out.index(kopf) < out.index("ordinale-inhalt")
    assert out.index("ordinale-inhalt") < out.index(f"--- {agenda.NACHRANG} ---")
    assert "ordinale-stub" not in out  # voll, nicht zusätzlich als Einzeiler
    assert "fragen" in agenda.BEFUND_LABEL


def test_ein_befund_ohne_inhalt_erscheint_mit_seinem_einzeiler():
    """Fällt eine Prüfung aus, steht der Grund im Einzeiler – er darf nicht verschwinden."""
    b = blocks()
    b["ordinale"] = agenda.Block(stub="⚠️ Ordinal-Prüfung fiel aus: kaputt")
    assert "⚠️ Ordinal-Prüfung fiel aus: kaputt" in agenda.rendere(b, [])


def test_ohne_befund_kein_befund_abschnitt():
    b = blocks()
    for name, art, _f in agenda.MODULE:
        if art == agenda.BEFUND:
            b[name] = agenda.Block(stub="")
    assert agenda.BEFUND_LABEL not in agenda.rendere(b, [])


def test_the_task_slot_stays_filled_without_a_claim():
    out = agenda.rendere(blocks(), [])
    assert "Nächste Aufgabe: keine erzwungen" in out


def test_the_agenda_no_longer_carries_the_frame():
    """Seit S128 sind die Rahmen EIGENE Injektionsblöcke, nicht Teil der Agenda.

    Bis dahin rendete `rendere()` principles.md und Allow-Liste mit – zusammen 23.123
    UTF-16 units, also weit über dem 10.000er-Cap, an dem der Runtime den GESAMTEN
    Block gegen eine 2.000er-Vorschau tauscht. Die Agenda stand am Ende und kam damit
    in keiner Session an. Ein Rahmen HIER wäre der Rückfall in genau diesen Zustand.
    """
    out = agenda.rendere(blocks(retro=True), [])
    assert "principles-inhalt" not in out
    assert "bash-allowlist-inhalt" not in out


def test_the_frame_is_never_suppressed_but_lives_in_its_own_blocks():
    """Die Zusage bleibt – sie wandert nur auf die Block-Ebene."""
    namen = {name for name, _t, _f in agenda.INJEKTIONS_BLOECKE}
    assert {"verhalten", "doku", "kommunikation", "bash-allowlist"} <= namen


# --- Anordnung ---------------------------------------------------------------
# Über BLOCKgrenzen hinweg gibt es keine Anordnung mehr: Hooks eines Events laufen
# parallel und kommen gemischt an. Was ANORDNUNG heißt, gilt nur noch INNERHALB eines
# Blocks; die Identität über Blöcke hinweg trägt die Kopfzeile, nicht die Position.

def test_state_task_and_stubs_are_contiguous():
    """Zustand, Aufgabe und Einzeiler gehören zusammen – bis S117 lag der Zustand hinter
    130 Zeilen principles.md und war vom Rest getrennt."""
    out = agenda.rendere(blocks(**VERDRAENGT), [])
    assert out.index("memory-state-inhalt") < out.index("--- Nächste Aufgabe ---")
    assert out.index("--- Nächste Aufgabe ---") < out.index(agenda.NACHRANG)


def test_the_subordinate_section_states_its_rank_in_its_label():
    """Der Rang gehört ins LABEL, nicht in die Trennerform.

    Zwischenstand in S117: Der Trenner wurde weggelassen, damit der Abschnitt nicht
    gleichrangig wirkt – dann lief er optisch in der Aufgabe weiter, weil ihr die untere
    Grenze fehlte. Ein neutrales Label („Ebenfalls offen") war das eigentliche Problem.
    """
    out = agenda.rendere(blocks(**VERDRAENGT), [])
    assert f"--- {agenda.NACHRANG} ---" in out
    assert "Ebenfalls offen" not in out


def test_the_task_section_is_bounded_at_the_bottom():
    """Gegenprobe: Ohne folgenden Trenner endete der Aufgabentext nirgends sichtbar."""
    out = agenda.rendere(blocks(retro=True), [])
    nach_aufgabe = out[out.index("retro-inhalt") + len("retro-inhalt"):]
    assert nach_aufgabe.lstrip().startswith("--- ")


def test_the_state_block_gets_no_title_of_its_own():
    """Sein Titel war die Aneinanderreihung derselben drei Zeilen (S117-Rückmeldung)."""
    out = agenda.rendere(blocks(retro=True), [])
    assert "=== memory-state" not in out
    assert out.count("memory-state-inhalt") == 1


def test_the_state_block_is_never_a_stub_line():
    b = blocks()
    b["memory-state"] = agenda.Block(stub="", inhalt="Phase: X")
    assert "  - memory-state:" not in agenda.rendere(b, [])


# --- Ausfall-Isolation (Gegenprobe) ------------------------------------------
def test_a_failing_module_does_not_take_down_the_agenda(monkeypatch):
    kaputt = [(name, art, (lambda: (_ for _ in ()).throw(RuntimeError("kaputt")))
               if name == "retro" else f)
              for name, art, f in agenda.MODULE]
    monkeypatch.setattr(agenda, "MODULE", kaputt)
    bloecke, warnungen = agenda.sammle()
    assert "retro" not in bloecke
    assert any("retro" in w and "kaputt" in w for w in warnungen)
    assert "obs-drain" in bloecke  # der Rest lief weiter


def test_the_warning_names_the_single_module_retrieval(monkeypatch):
    kaputt = [(name, art, (lambda: (_ for _ in ()).throw(RuntimeError("x")))
               if name == "td-due" else f)
              for name, art, f in agenda.MODULE]
    monkeypatch.setattr(agenda, "MODULE", kaputt)
    _, warnungen = agenda.sammle()
    assert any("--only td-due" in w for w in warnungen)


def test_warnings_are_rendered_into_the_agenda():
    out = agenda.rendere(blocks(), ["WARNUNG: Modul `x` ausgefallen"])
    assert "WARNUNG: Modul `x` ausgefallen" in out


# --- Der Retro-Anspruch hängt am Befund, nicht am Exit-Code ------------------
# Ein Agenda-Modul wertet ausschließlich das stdout seines Scripts aus; Exit ≠ 0 heißt
# einheitlich „ausgefallen". Ein Auslöser-Script, das seinen Befund über den Exit-Code
# meldete, fiele deshalb GENAU DANN aus, wenn eine Retro fällig ist – der lauteste Fall
# würde der stummste.
def _ausloeser_ausgabe(text: str, aufrufe: list | None = None):
    """Ersetzt `_modulausgabe` durch eine feste Antwort und merkt sich das gerufene Modul."""
    def _antwort(modul, *argv):
        if aufrufe is not None:
            aufrufe.append(modul)
        return text
    return _antwort


def test_retro_is_claimed_when_the_trigger_report_says_it_is_due(monkeypatch):
    # Given – der Befund in der echten Form von retro_ausloeser
    befund = "Retro-Auslöser: 15/15 Defekte, 3/15 Sessions  [RETRO FÄLLIG]"
    aufrufe = []
    monkeypatch.setattr(agenda, "_modulausgabe", _ausloeser_ausgabe(befund, aufrufe))
    # When
    block = agenda.modul_retro()
    # Then – der Befund steht unverändert als Kurzfassung, er nennt die Schwellen selbst
    assert aufrufe == ["retro_ausloeser"]
    assert block.beansprucht
    assert block.stub == befund
    assert block.inhalt == f"Retro – {befund}\n→ Session mit Skill `kaizen` beginnen."


def test_retro_is_not_claimed_below_both_thresholds(monkeypatch):
    monkeypatch.setattr(agenda, "_modulausgabe",
                        _ausloeser_ausgabe("Retro-Auslöser: 4/15 Defekte, 2/15 Sessions  [OK]"))
    assert not agenda.modul_retro().beansprucht


def test_a_crash_of_the_score_script_still_fails_the_module(monkeypatch):
    """Gegenprobe: Der Ausfallpfad muss weiterhin greifen, sonst prüft der Rest nichts."""
    def _kracht(modul, *argv):
        raise RuntimeError(f"prozesscode.{modul} → Exit 1")

    monkeypatch.setattr(agenda, "_modulausgabe", _kracht)
    try:
        agenda.modul_retro()
    except RuntimeError:
        return
    raise AssertionError("Exit 1 muss als Ausfall gelten")


# --- Ungeclusterte Szenarien -------------------------------------------------
# Seit der Resolver über Phase und `braucht:`-Kanten auflöst, fällt kein Szenario mehr aus dem
# Plan, nur weil seine Datei keinen `@US-`Tag trägt. Offen bleibt allein das Clustering: Ohne
# `# @run-N` legt der Resolver jedes Szenario als Einzel-Lauf vor – ohne Label, Schicht und Batch.
STORY_FEATURE = (
    "@US-904\nFeature: Zutaten\n\n  # @phase: SKELETON\n\n"
    "  # @run-7 · Liste · Full-Stack\n  Scenario: Geplant\n    Given x\n"
)
CROSS_FEATURE = (
    "@CROSS-interaction\nFeature: Querschnitt\n\n  # @phase: V1\n\n"
    "  Scenario: Waise\n    Given x\n"
)


def test_uncluster_scenario_is_reported_regardless_of_story_tag():
    anzahl, befunde = agenda.ungeclusterte_szenarien([("cross.feature", CROSS_FEATURE)], set(), "V1")
    assert anzahl == 1
    assert any("Waise" in z for z in befunde)
    assert any("nie geclustert" in z for z in befunde)


def test_clustered_story_scenario_is_not_unplanned():
    assert agenda.ungeclusterte_szenarien([("s.feature", STORY_FEATURE)], set(), "V1")[0] == 0


def test_story_scenario_without_a_run_tag_is_unplanned():
    ohne_run = "@US-904\nFeature: Zutaten\n\n  # @phase: SKELETON\n\n  Scenario: Ungeclustert\n    Given x\n"
    anzahl, befunde = agenda.ungeclusterte_szenarien([("s.feature", ohne_run)], set(), "SKELETON")
    assert anzahl == 1
    assert any("nie geclustert" in z for z in befunde)


def test_implemented_scenarios_are_not_reported():
    """Erledigtes ist kein offener Plan – sonst stünde die Meldung für immer da."""
    assert agenda.ungeclusterte_szenarien([("cross.feature", CROSS_FEATURE)], {"Waise"}, "V1")[0] == 0


def test_no_findings_yields_no_stub():
    assert callable(agenda.modul_ungeclusterte_szenarien)  # Modul existiert
    anzahl, befunde = agenda.ungeclusterte_szenarien([], set(), "V1")
    assert anzahl == 0 and befunde == []


# OBS-S164-1: In SKELETON meldete der Stub acht Szenarien aus V1 und MVP, der User las sie als
# anstehende Arbeit. Gemeldet wird nur, was das Projekt erreicht hat – derselbe Schnitt wie im
# Resolver (`next_run.next_run_global`): ohne Phase gilt ein Szenario als erreicht.
MVP_FEATURE = "@CROSS-resilience\nFeature: Fehlerfälle\n\n  # @phase: MVP\n\n  Scenario: Später\n    Given x\n"
OHNE_PHASE = "@CROSS-x\nFeature: Ohne Phase\n\n  Scenario: Phasenlos\n    Given x\n"


@pytest.mark.parametrize(("projektphase", "erwartet"), [
    ("SKELETON", 0),  # Phase noch nicht erreicht → kein Befund
    ("MVP", 1),       # genau erreicht
    ("V1", 1),        # überschritten
    (None, 1),        # Projektphase unbekannt → nichts zurückhalten, wie der Resolver
])
def test_scenarios_of_an_unreached_phase_are_not_reported(projektphase, erwartet):
    anzahl, befunde = agenda.ungeclusterte_szenarien([("r.feature", MVP_FEATURE)], set(), projektphase)
    assert anzahl == erwartet
    assert any("Später" in z for z in befunde) == bool(erwartet)


def test_scenario_without_phase_counts_as_reached():
    anzahl, _ = agenda.ungeclusterte_szenarien([("x.feature", OHNE_PHASE)], set(), "SKELETON")
    assert anzahl == 1


def test_reached_and_unreached_files_are_separated():
    dateien = [("r.feature", MVP_FEATURE), ("x.feature", OHNE_PHASE)]
    anzahl, befunde = agenda.ungeclusterte_szenarien(dateien, set(), "SKELETON")
    assert anzahl == 1
    assert not any("r.feature" in z for z in befunde)


def test_open_scenarios_of_several_files_add_up():
    dateien = [("r.feature", MVP_FEATURE), ("x.feature", OHNE_PHASE)]
    anzahl, _ = agenda.ungeclusterte_szenarien(dateien, set(), "V1")
    assert anzahl == 2


def _repo_mit_features(tmp_path, monkeypatch, phase: str, **features: str) -> None:
    """Echter Aufrufpfad des Moduls: Feature-Dateien und AGENT_MEMORY im Bestandsformat."""
    (tmp_path / "features").mkdir()
    for name, text in features.items():
        (tmp_path / "features" / f"{name}.feature").write_text(text, encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "AGENT_MEMORY.md").write_text(
        f"# Agent Memory\n\n**Phase:** {phase} 🔄\n**Aktuelle Story:** US-602 (Rezepte)\n", encoding="utf-8")
    monkeypatch.setattr(agenda, "ROOT", tmp_path)
    monkeypatch.setattr(import_module("prozesscode.next_run"), "_gather_implemented", lambda: set())


def test_modul_reads_the_project_phase_from_agent_memory(tmp_path, monkeypatch):
    _repo_mit_features(tmp_path, monkeypatch, "SKELETON", r=MVP_FEATURE, x=OHNE_PHASE)
    block = agenda.modul_ungeclusterte_szenarien()
    assert block.stub == "Ungeclusterte Szenarien: 1 offen, ohne `# @run-N` – je ein Einzel-Lauf"
    assert block.inhalt.splitlines()[-2:] == [
        "  x.feature (kein `# @run-N` – nie geclustert):",
        "    - „Phasenlos\"",
    ]


def test_modul_is_silent_when_only_unreached_phases_are_open(tmp_path, monkeypatch):
    _repo_mit_features(tmp_path, monkeypatch, "SKELETON", r=MVP_FEATURE)
    assert agenda.modul_ungeclusterte_szenarien().stub == ""


def test_der_drain_block_traegt_den_drain_satz_als_inhalt():
    """Der Inhalt ist die `obs-drain`-Ausgabe, gleich ob der Drain den Slot gerade beansprucht.
    Am echten Bestand: Bis S169 prüfte das nur die gerenderte Agenda – und nur, solange der
    Backlog den Drain auslöste."""
    block = agenda.modul_obs_drain()
    assert block.inhalt == agenda._modulausgabe("obs-drain")
    assert block.inhalt.startswith("OBS-Drain – Backlog:")


# --- Nächster Lauf und Phasenstand -------------------------------------------
# Ist die Story fertig, hat sie keine offenen Läufe mehr – das Modul schwieg dann, auch wenn
# die Phase noch Stories ohne Feature-Datei hatte oder selbst abgeschlossen war.
LUECKE = "(kein Lauf fällig – Stories bis Phase SKELETON ohne Feature-Datei: US-602)"


def _next_run_ausgabe(faelliger_lauf: str, phasenstand: str):
    def ausgabe(modul, *argv):
        assert modul == "next_run"
        assert argv[1].endswith("AGENT_MEMORY.md")
        return {"--due": faelliger_lauf, "--phase-status": phasenstand}[argv[0]]
    return ausgabe


# Form des Bestands: `next_run --due` liefert genau die Zeile, die {{NEXT_RUN}} im Zustandskopf
# zeigt – oder nichts. Offene Läufe der Story sind nicht dasselbe: Läufe einer späteren Phase oder
# mit offener Kante sind offen, aber nicht fällig, und ein fälliger Lauf kann in einer
# Querschnittsdatei liegen. Die Aufgabe nennte sonst einen anderen Lauf als der Zustandskopf.
FAELLIGER_LAUF = "`run-2` „Navigationsleiste·aus der Detailansicht\" (Full-Stack · Singleton): „Von …\"\n"


def test_faelliger_lauf_beansprucht_die_aufgabe(monkeypatch):
    monkeypatch.setattr(agenda, "_modulausgabe", _next_run_ausgabe(FAELLIGER_LAUF, LUECKE))
    block = agenda.modul_next_run()
    assert block.beansprucht
    assert block.inhalt == ("Nächster fälliger Lauf (wie im Zustandskopf):\n  " + FAELLIGER_LAUF.strip()
                            + "\n→ Skill `implementing-scenario` (ein Lauf pro Durchlauf, "
                              "vermerkte Bündel gemeinsam).")
    assert block.stub == "Nächster Lauf: fällig"


def test_phasenstand_beansprucht_die_aufgabe_ohne_faelligen_lauf(monkeypatch):
    monkeypatch.setattr(agenda, "_modulausgabe", _next_run_ausgabe("", LUECKE + "\n"))
    block = agenda.modul_next_run()
    assert block.beansprucht
    assert block.inhalt == f"Phasenstand:\n{LUECKE}"
    assert block.stub == f"Phasenstand: {LUECKE}"


def test_ohne_faelligen_lauf_und_phasenbefund_bleibt_die_aufgabe_frei(monkeypatch):
    # Etwa: Läufe der Phase warten nur auf ihre Kante – weder ein Lauf noch ein Phasenbefund.
    monkeypatch.setattr(agenda, "_modulausgabe", _next_run_ausgabe("", ""))
    block = agenda.modul_next_run()
    assert not block.beansprucht
    assert block.stub == ("Nächster Lauf: keiner fällig, kein Phasenbefund "
                          "(`python3 -m prozesscode.next_run --open` zeigt, worauf offene Läufe warten)")


def test_aufgabe_nennt_ueber_den_echten_aufruf_denselben_lauf_wie_der_zustandskopf(tmp_path, monkeypatch):
    # Naht ohne Attrappe: Agenda → `next_run --due` im selben Prozess. Bestand: Die aktuelle Story
    # hat nur noch einen MVP-Lauf offen, fällig ist ein Querschnittslauf der Phase SKELETON.
    from test_next_run import ALL_TEXTS, MEMORY
    nr = import_module("prozesscode.next_run")
    features = tmp_path / "features"
    features.mkdir()
    for i, text in enumerate(ALL_TEXTS):
        (features / f"f{i}.feature").write_text(text, encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "AGENT_MEMORY.md").write_text(MEMORY, encoding="utf-8")
    erledigt = {"Zutat anlegen", "Zutat löschen"}
    monkeypatch.setattr(agenda, "ROOT", tmp_path)
    monkeypatch.setattr(nr, "_FEATURES_DIR", features)
    monkeypatch.setattr(nr, "_gather_implemented", lambda: erledigt)

    zustandskopf = nr.render(MEMORY, feature_texts=ALL_TEXTS, implemented=erledigt)
    lauf = next(z.removeprefix("- ") for z in zustandskopf.splitlines() if z.startswith("- "))
    assert "Der Undo-Toast" in lauf  # Vorbedingung: der Querschnittslauf ist der fällige
    assert agenda.modul_next_run().inhalt.splitlines()[1] == f"  {lauf}"


# --- Prioritäten: oberster voll, Rest kurz -----------------------------------
# Neun Punkte im Volltext wären wieder die konkurrierenden Aufträge, gegen die die Rangfolge
# gebaut ist; alle nur als Kurzform machte die Aufgabe unbearbeitbar.
LISTE = (
    "- **Erster** — `Fällig: Phase:MVP` · Quelle: q1 · Done: d1\n"
    "  Zusatzzeile zum ersten.\n"
    "\n"
    "- **Zweiter** — `Fällig: jetzt` · Quelle: q2 · Done: d2\n"
    "\n"
    "- **Dritter** — `Fällig: jetzt` · Quelle: q3 · Done: d3\n"
)


def test_entries_keep_their_continuation_lines():
    eintraege = agenda.prioritaets_eintraege(LISTE)
    assert [e[0].split(" — ")[0] for e in eintraege] == ["- **Erster**", "- **Zweiter**",
                                                         "- **Dritter**"]
    assert eintraege[0][1].strip() == "Zusatzzeile zum ersten."


def test_the_first_due_now_entry_is_shown_in_full():
    """`jetzt` ist der Auslöser – nicht die Dokumentreihenfolge."""
    out = agenda.rendere_prioritaeten(agenda.prioritaets_eintraege(LISTE))
    assert "- **Zweiter** — `Fällig: jetzt` · Quelle: q2 · Done: d2" in out


def test_the_remaining_entries_are_shortened_to_title_and_due_date():
    out = agenda.rendere_prioritaeten(agenda.prioritaets_eintraege(LISTE))
    assert "- **Dritter** — `Fällig: jetzt`" in out
    assert "q3" not in out and "d3" not in out       # Quelle/Done fallen weg
    assert "Zusatzzeile zum ersten." not in out      # Prosa der Kurzform ebenfalls


def test_the_shortened_entries_point_at_their_full_text():
    """Sonst wäre der Volltext von Punkt 3 nirgends erreichbar."""
    assert "docs/AGENT_MEMORY.md" in agenda.rendere_prioritaeten(
        agenda.prioritaets_eintraege(LISTE))


def test_without_a_due_now_entry_the_first_one_is_shown_in_full():
    """`--only priorities` ist der Übersteuerungs-Pfad und muss auch ohne `jetzt` etwas zeigen."""
    ohne = "- **Einziger** — `Fällig: Phase:MVP` · Quelle: q · Done: d\n"
    assert "Quelle: q" in agenda.rendere_prioritaeten(agenda.prioritaets_eintraege(ohne))


def test_an_empty_list_says_so_instead_of_rendering_nothing():
    assert agenda.rendere_prioritaeten([]) == "(keine Prioritäten notiert)"


# --- Eingetretener Anker steht an wie `jetzt` -------------------------------
# Ein erreichter Session-Anker, der nur in der Kurzform steht, würde nie zur Aufgabe.
ANKERLISTE = (
    "- **Später** — `Fällig: S175` · Quelle: q1 · Done: d1\n"
    "- **Erreicht** — `Fällig: S167` · Quelle: q2 · Done: d2\n"
    "- **Phase** — `Fällig: Phase:MVP` · Quelle: q3 · Done: d3\n"
)
SESSION_170 = agenda.td_anchors.Kontext(session=170, phase="SKELETON")


def test_a_reached_session_anchor_counts_as_due():
    eintrag = agenda.prioritaets_eintraege(ANKERLISTE)[1]
    assert agenda.anstehend_gruende(eintrag, SESSION_170) == ["Spätestens-Termin S167 ist erreicht"]


def test_an_unreached_anchor_is_not_due():
    spaeter, _, phase = agenda.prioritaets_eintraege(ANKERLISTE)
    assert agenda.anstehend_gruende(spaeter, SESSION_170) == []
    assert agenda.anstehend_gruende(phase, SESSION_170) == []


def test_jetzt_stays_due_without_a_context():
    """`faellig_gruende` gibt für `jetzt` bewusst keinen Grund – hier muss er einen tragen."""
    eintrag = agenda.prioritaets_eintraege(LISTE)[1]
    assert agenda.anstehend_gruende(eintrag, agenda.td_anchors.Kontext()) != []


def test_the_first_reached_entry_is_shown_in_full_with_its_reason():
    out = agenda.rendere_prioritaeten(agenda.prioritaets_eintraege(ANKERLISTE), SESSION_170)
    assert "- **Erreicht** — `Fällig: S167` · Quelle: q2 · Done: d2" in out
    assert "Spätestens-Termin S167 ist erreicht" in out
    assert "q1" not in out


def test_all_reasons_of_the_shown_entry_are_listed_under_the_count():
    liste = ("- **Zwei Gründe** — `Fällig: S167, Phase:SKELETON` · Quelle: q1 · Done: d1\n"
             "- **Später** — `Fällig: S175` · Quelle: q2 · Done: d2\n")
    out = agenda.rendere_prioritaeten(agenda.prioritaets_eintraege(liste), SESSION_170)
    assert out == (
        "Nächste Priorität (1 von 2 stehen an – `jetzt` oder Anker eingetreten):\n"
        "\n"
        "- **Zwei Gründe** — `Fällig: S167, Phase:SKELETON` · Quelle: q1 · Done: d1\n"
        "  Steht an, weil: Spätestens-Termin S167 ist erreicht; Phase SKELETON ist erreicht\n"
        "\n"
        "Danach (Kurzform; Volltext: docs/AGENT_MEMORY.md → Nächste Prioritäten):\n"
        "  - **Später** — `Fällig: S175`")


def test_modul_priorities_claims_the_slot_for_a_reached_anchor(monkeypatch):
    """Über den echten Modulpfad: AGENT_MEMORY-Abschnitt → Block, Kontext aus dem Repo."""
    text = "## Nächste Prioritäten\n" + ANKERLISTE
    monkeypatch.setattr(agenda, "_modulausgabe", lambda *_a: text)
    monkeypatch.setattr(agenda.td_anchors, "lade_kontext",
                        lambda root: SESSION_170 if root == agenda.ROOT else None)
    block = agenda.modul_priorities()
    assert block.beansprucht
    assert block.stub == ("Prioritäten: 3 offen, davon 1 anstehend "
                          "(`jetzt` oder Anker eingetreten – wartet auf kein Ereignis mehr)")
    assert "  Steht an, weil: Spätestens-Termin S167 ist erreicht" in block.inhalt


def test_modul_priorities_leaves_the_slot_free_before_any_anchor_is_reached(monkeypatch):
    text = "## Nächste Prioritäten\n" + ANKERLISTE
    monkeypatch.setattr(agenda, "_modulausgabe", lambda *_a: text)
    monkeypatch.setattr(agenda.td_anchors, "lade_kontext",
                        lambda _root: agenda.td_anchors.Kontext(session=166, phase="SKELETON"))
    assert not agenda.modul_priorities().beansprucht


# --- HTML-Kommentare ---------------------------------------------------------
def test_maintenance_comments_are_stripped():
    """`wann-lesen`/`wann-schreiben` richten sich an den Schreibenden, nicht an den Leser."""
    text = "# Principles\n\n<!--\nwann-lesen: …\n-->\n\n## Abschnitt\n- Regel\n"
    assert agenda.ohne_kommentare(text) == "# Principles\n\n## Abschnitt\n- Regel"


def test_text_without_comments_is_untouched_apart_from_trailing_space():
    assert agenda.ohne_kommentare("# T\n\n- Regel\n") == "# T\n\n- Regel"


# --- Abschnitts-Extraktion ---------------------------------------------------
def test_extracts_a_section_up_to_the_next_heading():
    text = "# T\n\n## A\nzeile a\n\n## B\nzeile b\n"
    assert agenda._abschnitt(text, "## A") == "zeile a"


def test_missing_section_yields_empty_string():
    assert agenda._abschnitt("# T\n", "## Fehlt") == ""


# --- Anker-Prüfung am Session-Start ------------------------------------------
# Der PreToolUse-Hook sieht nur Edit/Write. Verschwindet eine ganze Datei (rm, mv, ein Merge,
# eine Änderung von Hand), sterben ihre Anker lautlos und die Verweise darauf werden tot,
# ohne dass irgendetwas anschlägt. Dieses Modul ist das Auffangnetz dafür.
def test_anker_modul_schweigt_wenn_alles_aufloesbar(monkeypatch):
    monkeypatch.setattr(agenda.anchors, "lies_bestand", lambda _root=None: {})
    assert agenda.modul_anker_defekt().stub == ""


def test_anker_modul_meldet_toten_verweis(monkeypatch):
    monkeypatch.setattr(agenda.anchors, "lies_bestand", lambda _root=None: {
        "a.md": "Siehe [CGT-weg](b.md#CGT-weg).\n"})
    block = agenda.modul_anker_defekt()
    assert "CGT-weg" in block.inhalt and block.stub


def test_anker_modul_faellt_nie_still_aus(monkeypatch):
    """Ein Prüfer, der stumm ausfällt, meldet für immer „alles gut" – und sein Ausfall löst
    per Definition nichts aus (CM-S116-1). Deshalb wird der Fehler selbst zur Meldung."""
    def kracht(_root=None):
        raise OSError("Bestand nicht lesbar")
    monkeypatch.setattr(agenda.anchors, "lies_bestand", kracht)
    assert "Bestand nicht lesbar" in agenda.modul_anker_defekt().stub


# --- Gliederungsnummern am Session-Start -------------------------------------
# Dieselbe Lücke wie oben, andere Klasse: `check-ordinale.py` sieht nur Edit/Write. Kommt eine
# Datei per Merge oder `mv` herein, bringt sie ihre Nummern ungeprüft mit.
def test_ordinal_modul_schweigt_bei_sauberem_bestand(monkeypatch):
    monkeypatch.setattr(agenda.ordinale, "bestand", lambda _root=None: [])
    assert agenda.modul_ordinale().stub == ""


def test_ordinal_modul_meldet_fundstelle(monkeypatch):
    monkeypatch.setattr(agenda.ordinale, "bestand",
                        lambda _root=None: [("docs/a.md", 5, "## 5. Findings", "Überschrift")])
    block = agenda.modul_ordinale()
    assert "docs/a.md" in block.inhalt and block.stub


def test_ordinal_modul_faellt_nie_still_aus(monkeypatch):
    """Gleiche Begründung wie beim Anker-Modul: CM-S116-1."""
    def kracht(_root=None):
        raise OSError("Bestand nicht lesbar")
    monkeypatch.setattr(agenda.ordinale, "bestand", kracht)
    assert "Bestand nicht lesbar" in agenda.modul_ordinale().stub


def test_auffangnetze_melden_befunde_und_beanspruchen_den_aufgaben_slot_nicht():
    """Ein defekter Verweis ist ein Befund, kein Arbeitsauftrag für die Session – aber auch
    nichts Nachrangiges: Er belegt, dass eine Prüfung umgangen wurde oder aus ist."""
    arten = {name: art for name, art, _f in agenda.MODULE}
    befunde = {"anker-defekt", "ordinale", "commit-hook"}
    assert {n for n, a in arten.items() if a == agenda.BEFUND} == befunde
    assert agenda.waehle_aufgabe(blocks(**dict.fromkeys(befunde, True))) is None


# --- Repo-Zustand ------------------------------------------------------------
def _git_antworten(monkeypatch, status: str, log: str = "abc1234 letzter Commit") -> None:
    monkeypatch.setattr(agenda, "_laufe",
                        lambda *befehl: status if "status" in befehl else log)


def test_ein_sauberer_arbeitsbaum_wird_als_sauber_gemeldet(monkeypatch):
    _git_antworten(monkeypatch, "")
    assert "sauber" in agenda.modul_repo_state().inhalt


def test_uncommittete_dateien_werden_gezaehlt_und_benannt(monkeypatch):
    _git_antworten(monkeypatch, " M a.py\n M b.py")
    inhalt = agenda.modul_repo_state().inhalt
    assert "2 Datei(en) uncommitted" in inhalt
    assert "a.py" in inhalt and "b.py" in inhalt


def test_eine_lange_dateiliste_wird_gedeckelt(monkeypatch):
    """Bei einem großen Umbau ersetzte die Liste sonst die Agenda – im selben Block."""
    _git_antworten(monkeypatch, "\n".join(f" M datei{i}.py" for i in range(20)))
    inhalt = agenda.modul_repo_state().inhalt
    assert "20 Datei(en) uncommitted" in inhalt
    assert "und 12 weitere" in inhalt
    assert "datei19.py" not in inhalt


MEMORY_GERENDERT = (
    "# Agent Memory\n\n**Phase:** SKELETON 🔄\n**Aktuelle Story:** US-602 (Rezepte)\n"
    "**Nächster Lauf:** `run-2` „Anlegen·Success\" (Full-Stack · Singleton): „Rezept anlegen\"\n"
    "  **Teil dieses Laufs** – Einträge, deren Fälligkeit an einem seiner Szenarien hängt. …\n"
    "  - TD-S120-4 „Builder fehlt\" – an „Rezept anlegen\"\n"
    "\n---\n\n<!--\n  eingerückter Kommentar, gehört nicht dazu\n-->\n"
)


def test_der_zustand_traegt_den_block_unter_dem_naechsten_lauf_mit(monkeypatch):
    """Der Laufanhang von next_run ist eingerückt; ein Filter nur auf die Kopfzeilen ließe ihn
    lautlos fallen – genau die Einträge, die der Lauf mitnehmen soll."""
    monkeypatch.setattr(agenda, "_modulausgabe", lambda *_: MEMORY_GERENDERT)
    inhalt = agenda.modul_memory_state().inhalt
    assert "**Teil dieses Laufs**" in inhalt
    assert "TD-S120-4 „Builder fehlt\"" in inhalt
    assert "eingerückter Kommentar" not in inhalt  # nur, was direkt unter dem Lauf steht
    assert inhalt.splitlines()[0].startswith("**Phase:")


def test_die_letzten_commits_stehen_je_in_einer_zeile(monkeypatch):
    """Ohne --oneline liefert git log Kopf, Autor und Rumpf – die Zeile liefe über den Block."""
    monkeypatch.setattr(agenda, "_laufe", lambda *befehl: (
        "" if "status" in befehl
        else "abc1234 erster\ndef5678 zweiter" if "--oneline" in befehl
        else "commit abc1234\nAuthor: x\n\n    erster"))
    inhalt = agenda.modul_repo_state().inhalt
    assert inhalt.splitlines()[-1] == "**Letzte Commits:** abc1234 erster | def5678 zweiter"


def test_der_repo_zustand_erzeugt_keine_stub_zeile(monkeypatch):
    """Wie `memory-state`: klein und immer relevant – eine Kurzfassung daneben wäre
    dieselbe Information ein zweites Mal."""
    _git_antworten(monkeypatch, "")
    assert agenda.modul_repo_state().stub == ""


# --- Abhängigkeits-Durchsicht: monatlich, Gedächtnis im Commit-Trailer -------
# Fällig ist sie, solange im laufenden Monat kein Commit die Zeile
# `Dependency-Check: JJJJ-MM` trägt. Ein Auslöser „erste Session des Monats" verfiele
# still, sobald diese Session die Durchsicht nicht macht – der Trailer hält sie fällig, bis
# sie gemacht ist. Geprüft gegen ein echtes Repo, weil die Zusage am `--grep` von git hängt.
def _mit_trailer(monat: str) -> str:
    return (f"Session 140: Updates\n\nRumpf.\n\n{agenda.DURCHSICHT_TRAILER}: {monat}\n"
            "Session-Ende: 140\n")


def test_git_liest_die_marke_als_trailer(tmp_path):
    """Ein Trailer-Schlüssel darf nur ASCII-Buchstaben, Ziffern und `-` tragen. Ein Schlüssel mit
    Umlaut macht den ganzen Absatz für git zu Fließtext, `Session-Ende` eingeschlossen."""
    root = git_repo(tmp_path, [_mit_trailer("2026-10")])
    trailer = subprocess.run(
        ["git", "log", "-1", f"--format=%(trailers:key={agenda.DURCHSICHT_TRAILER},valueonly=true)"
                             "%(trailers:key=Session-Ende,valueonly=true)"],
        cwd=root, capture_output=True, text=True, check=True).stdout.split()
    assert trailer == ["2026-10", "140"]


def test_die_durchsicht_ist_ohne_trailer_faellig(tmp_path):
    root = git_repo(tmp_path, ["Session 1: Start\n"])
    block = agenda.modul_abhaengigkeiten(root, date(2026, 10, 14))
    assert block.beansprucht
    assert "2026-10" in block.inhalt
    assert "DEV-abhaengigkeiten-durchsicht" in block.inhalt


def test_ein_trailer_des_laufenden_monats_erledigt_sie(tmp_path):
    root = git_repo(tmp_path, [_mit_trailer("2026-10"), "Session 141: danach\n"])
    block = agenda.modul_abhaengigkeiten(root, date(2026, 10, 30))
    assert not block.beansprucht
    assert block.stub == ""


def test_ein_trailer_eines_frueheren_monats_zaehlt_nicht(tmp_path):
    """Auch über den Jahreswechsel und nach einer Pause: Maßgeblich ist der laufende Monat,
    nicht der Abstand zum letzten Commit."""
    root = git_repo(tmp_path, [_mit_trailer("2026-12")])
    assert agenda.modul_abhaengigkeiten(root, date(2027, 1, 3)).beansprucht


def test_nur_eine_eigene_zeile_zaehlt_als_trailer(tmp_path):
    """Gegenprobe zum Zeilenanker: Ein Rumpf, der über den Trailer SPRICHT, ist keine
    erledigte Durchsicht."""
    root = git_repo(tmp_path, [
        f"Session 140: x\n\nNoch offen: {agenda.DURCHSICHT_TRAILER}: 2026-10\n",
        f"Session 141: y\n\n{agenda.DURCHSICHT_TRAILER}: 2026-10 verschoben\n"])
    assert agenda.modul_abhaengigkeiten(root, date(2026, 10, 14)).beansprucht


def test_der_stub_nennt_faelligkeit_und_monat(tmp_path):
    root = git_repo(tmp_path, ["Session 1: Start\n"])
    stub = agenda.modul_abhaengigkeiten(root, date(2026, 10, 14)).stub
    assert "fällig" in stub and "2026-10" in stub


def test_ohne_repo_faellt_das_modul_mit_ursache_aus(tmp_path):
    """Weder „nicht fällig" noch stumm: Der Rahmen macht aus dem Fehler eine Warnzeile, und
    die soll sagen, woran es lag – deshalb über `_laufe`, das stderr mitgibt."""
    with pytest.raises(RuntimeError, match="Exit 128: .+"):
        agenda.modul_abhaengigkeiten(tmp_path, date(2026, 10, 14))


def test_die_durchsicht_rangiert_zwischen_retro_und_drain():
    """Vor dem Drain, weil erledigt die Durchsicht für den Monat verschwindet, der Drain sie
    aber beliebig lange verdrängen könnte. Die Retro bleibt vorn."""
    assert agenda.waehle_aufgabe(blocks(abhaengigkeiten=True, **{"obs-drain": True})) \
        == "abhaengigkeiten"
    assert agenda.waehle_aufgabe(blocks(abhaengigkeiten=True, retro=True)) == "retro"


# --- Injektions-Blöcke: der 10.000-u16-Cap -----------------------------------
# Der Runtime verwirft zu große Hook-Ausgaben kommentarlos; Mechanik, Einheit und Quellen
# stehen an `CAP` in _injektion.py (Messgröße u16: tests/test_injektion.py). Hier wird
# geprüft, was daraus folgt.

def test_jeder_injektionsblock_bleibt_unter_dem_cap():
    """Am ECHTEN Bestand, nicht an Fixtures – der Cap greift auf die reale Ausgabe."""
    for name, _titel, _f in agenda.INJEKTIONS_BLOECKE:
        groesse = agenda.u16(agenda.rendere_block(name))
        assert groesse <= agenda.CAP, f"Block {name}: {groesse} u16 > {agenda.CAP}"


def test_jeder_injektionsblock_haelt_das_budget_mit_luft():
    """Unter dem Cap reicht nicht: principles.md wächst mit jeder Retro.

    Reißt ein Block das Budget, ist das eine Aufforderung zum Nachschneiden, solange
    noch Luft ist – nicht erst, wenn der Block bereits stumm verschwunden ist.
    """
    for name, _titel, _f in agenda.INJEKTIONS_BLOECKE:
        groesse = agenda.u16(agenda.rendere_block(name))
        assert groesse <= agenda.BUDGET, (
            f"Block {name}: {groesse} u16 > Budget {agenda.BUDGET} "
            f"({groesse / agenda.CAP:.0%} des Caps) – neu schneiden")


def test_kein_abschnitt_von_principles_faellt_zwischen_die_bloecke():
    """Vollständigkeit gegen den Zuschnitt: Jeder Anker landet in genau einem Block.

    Der Zuschnitt nennt Anker beim Namen. Ohne diesen Test verschwände ein NEU
    hinzugefügter Abschnitt lautlos – derselbe stumme Ausfall, den die Aufteilung
    gerade behebt, eine Ebene tiefer.
    """
    verteilt = agenda.principles_zuschnitt()
    zugeordnet = [a for anker in verteilt.values() for a in anker]
    assert sorted(zugeordnet) == sorted(agenda.principles_anker())
    assert len(zugeordnet) == len(set(zugeordnet)), "ein Anker in mehreren Blöcken"


def test_ein_neuer_abschnitt_landet_im_auffangblock(monkeypatch):
    """Gegenprobe: Ein Anker, den der Zuschnitt nicht kennt, darf nicht verschwinden."""
    monkeypatch.setattr(agenda, "principles_anker",
                        lambda: ["KPI-review-prozess", "KPI-brandneu"])
    verteilt = agenda.principles_zuschnitt()
    assert "KPI-brandneu" in verteilt[agenda.AUFFANGBLOCK]


def test_jeder_block_nennt_sich_selbst():
    """Hooks eines Events laufen PARALLEL – die Ankunftsreihenfolge ist zufällig.

    In #84021 gemessen: vier Teile kamen als 2,1,4,3 an. Wer auf die Position vertraut,
    setzt falsch zusammen – schlimmer als Truncation, weil nichts zu fehlen scheint.
    """
    anzahl = len(agenda.INJEKTIONS_BLOECKE)
    for i, (name, titel, _f) in enumerate(agenda.INJEKTIONS_BLOECKE, start=1):
        kopf = agenda.rendere_block(name).splitlines()[0]
        assert titel in kopf
        assert f"{i}/{anzahl}" in kopf


def test_jeder_block_warnt_vor_der_ankunftsreihenfolge():
    for name, _titel, _f in agenda.INJEKTIONS_BLOECKE:
        assert "Reihenfolge" in agenda.rendere_block(name)


def test_jeder_block_nennt_seinen_eigenen_abrufbefehl():
    """Rückfall, falls ein Block DOCH spillt: Die Vorschau umfasst die ersten 2.000
    units, der Kopf überlebt sie also. Er nennt den GEZIELTEN Abruf – „lies die
    Datei" führte zur Volldatei zurück und damit zum Problem, das wir gerade lösen.
    """
    for name, _titel, _f in agenda.INJEKTIONS_BLOECKE:
        kopf = agenda.rendere_block(name)[:2000]
        assert f"--block {name}" in kopf


def test_ein_zu_grosser_block_warnt_innerhalb_der_vorschau(monkeypatch):
    """Die Gegenprobe zum Guard: Wird er ausgelöst, wenn der Fall wirklich eintritt?

    Ohne diesen Test prüft der Guard nur, dass der heutige Bestand passt – und fiele
    beim einzigen Fall, für den er gebaut ist, selbst lautlos aus.
    """
    monkeypatch.setattr(agenda, "modul_bash_allowlist",
                        lambda: agenda.Block(stub="x", inhalt="A" * 12_000))
    kopf = agenda.rendere_block("bash-allowlist")[:2000]
    assert "ÜBERSCHREITET" in kopf


def test_kein_agenda_modul_startet_einen_subprozess_auf_eigenen_code(monkeypatch):
    """`_laufe` ist für fremde Programme da (git) – eigene Module werden importiert.

    Der Subprozess stammt aus der Zeit vor dem Paket-Umzug. Er kostet je Session-Start
    einen Interpreterstart pro Modul, und im Mutantenbaum von mutmut lädt er den
    instrumentierten Code ohne dessen Laufzeit und reißt den Lauf mit – fünf Agenda-Module
    fielen dort aus, bevor ein einziger Mutant bewertet war.
    """
    gesehen: list[tuple[str, ...]] = []
    echt = agenda._laufe
    monkeypatch.setattr(agenda, "_laufe",
                        lambda *befehl, **kw: (gesehen.append(befehl), echt(*befehl, **kw))[1])
    agenda.sammle()
    eigen = [b for b in gesehen if b[0] != "git"]
    assert not eigen, f"Subprozess auf eigenen Code: {eigen}"


def test_die_allow_liste_kommt_ohne_subprozess(monkeypatch):
    """Der Block holt die Liste als Funktionsaufruf, nicht über `python3 -m …`.

    Der Hook ist importierbar, ein Subprozess kostete nur einen Prozessstart je Session-Start.
    """
    monkeypatch.setattr(agenda, "_laufe", lambda *b: pytest.fail(f"Subprozess: {b}"))
    block = agenda.modul_bash_allowlist()
    assert "Allow-Liste" in block.inhalt


def test_unbekannter_blockname_wird_abgewiesen():
    with pytest.raises(KeyError):
        agenda.rendere_block("gibt-es-nicht")


@pytest.mark.aufrufpfad("session-agenda")
def test_die_cli_liefert_je_blockname_verschiedene_bloecke():
    """Geprüft wird der Pfad, den der HOOK nimmt – die CLI, nicht die Funktion.

    Beim Bau war `--block` geparst, aber nie ausgewertet: Jeder der fünf Hooks hätte
    dieselbe Agenda injiziert, principles.md und Allow-Liste wären ersatzlos
    verschwunden. Alle 59 Funktionstests waren dabei grün, weil sie `rendere_block()`
    direkt aufriefen. Ein Test der Funktion ist kein Test der Wirkung.
    """
    ausgaben = {}
    for name, _titel, _f in agenda.INJEKTIONS_BLOECKE:
        fertig = subprocess.run(
            [sys.executable, *CLI, "--block", name],
            capture_output=True, text=True, cwd=str(REPO_ROOT))
        assert fertig.returncode == 0, fertig.stderr
        ausgaben[name] = fertig.stdout
    assert len(set(ausgaben.values())) == len(ausgaben), "Blöcke liefern denselben Text"
    for name, text in ausgaben.items():
        assert f"--block {name}" in text


def test_die_cli_weist_einen_unbekannten_block_ab():
    """Gegenprobe: Ein Tippfehler in settings.json muss laut scheitern, nicht leer
    durchlaufen – ein leerer Block ist von einem fehlenden nicht zu unterscheiden."""
    fertig = subprocess.run(
        [sys.executable, *CLI, "--block", "gibt-es-nicht"],
        capture_output=True, text=True, cwd=str(REPO_ROOT))
    assert fertig.returncode == 1
    assert not fertig.stdout.strip()


def test_jeder_block_endet_auf_genau_einer_abschlussmarke():
    """S128, beim Prüflauf gefunden: Der Agenda-Block trug zwei ineinander liegende Rahmen,
    weil `rendere()` und `rendere_block()` beide eine Marke setzten."""
    for name, _titel, _f in agenda.INJEKTIONS_BLOECKE:
        zeilen = [z for z in agenda.rendere_block(name).splitlines() if z.strip()]
        marken = [z for z in zeilen if set(z.strip()) == {"="} and len(z.strip()) > 8]
        # Eine am Anfang (Kopfzeile zählt nicht, die trägt Text), eine am Schluss.
        assert marken == [zeilen[-1]], f"Block {name}: {len(marken)} Abschlussmarken"


def test_settings_registriert_genau_die_definierten_bloecke():
    """Die Kopplung, an der die Aufteilung sonst lautlos zerfällt.

    Ein Block ohne Registrierung wird nie injiziert; eine Registrierung ohne Block
    scheitert bei jedem Session-Start. Beides bliebe unbemerkt – der Session-Start
    meldet weder das eine noch das andere, und das ist die Ausgangslage von S128.
    """
    settings = json.loads(
        (REPO_ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    befehle = [h["command"]
               for eintrag in settings["hooks"]["SessionStart"]
               for h in eintrag["hooks"]]
    registriert = [b.split("--block", 1)[1].strip() for b in befehle if "--block" in b]
    definiert = [name for name, _t, _f in agenda.INJEKTIONS_BLOECKE]
    assert sorted(registriert) == sorted(definiert)

    # Nicht jeder SessionStart-Hook ist ein Agenda-Block – aber jeder muss hier stehen, sonst
    # fiele ein versehentlich hinzugefügter Fremd-Eintrag nicht mehr auf.
    #   user-message: gibt JSON mit `systemMessage` aus (erreicht den USER, nicht den Agenten)
    #     und darf deshalb kein Agenda-Block sein – Blöcke geben Plain-Text aus, und sobald ein
    #     Hook JSON ausgibt, wird es als JSON statt als Kontext gelesen.
    #   merke-rueckgaben: derselbe Einstieg wie für PostToolUse und Stop – die offenen
    #     Rückgaben der Session gehören zu ihm, nicht zur Agenda (prozesscode/rueckgaben.py).
    erlaubt_ohne_block = {"prozesscode.user-message", "prozesscode.hooks.merke-rueckgaben"}
    fremd = [b for b in befehle
             if "--block" not in b and not any(e in b for e in erlaubt_ohne_block)]
    assert fremd == [], f"unbekannter SessionStart-Hook ohne --block: {fremd}"


def test_die_bloecke_zusammen_ergeben_die_gesamtausgabe(monkeypatch):
    """Eine Quelle, zwei Sichten: Der Gesamtmodus setzt dieselben Blöcke zusammen.

    Sonst driften Injektion und manueller Aufruf auseinander, und der Bestand, den ein
    Mensch prüft, wäre nicht der, den der Agent bekommt. Beide Sichten lesen denselben
    Repo-Stand: Ein paralleler Lauf ändert den Arbeitsbaum zwischen den Aufrufen, und der
    Vergleich würde rot, ohne dass sich die Zusammensetzung unterscheidet.
    """
    echt = agenda._laufe
    stand: dict = {}

    def einmal(*befehl, **kwargs):
        schluessel = (befehl, tuple(sorted(kwargs.items())))
        if schluessel not in stand:
            stand[schluessel] = echt(*befehl, **kwargs)
        return stand[schluessel]

    monkeypatch.setattr(agenda, "_laufe", einmal)
    einzeln = "\n".join(agenda.rendere_block(n)
                        for n, _t, _f in agenda.INJEKTIONS_BLOECKE)
    assert agenda.rendere_alles() == einzeln
