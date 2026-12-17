"""Tests für die Sperrklinke von mutmut-run.py – `--ratchet`.

Die Sperrklinke beantwortet die Frage, die ein einzelner Lauf nicht beantworten kann:
*Überlebt in diesem Modul ein Mutant, der beim letzten Mal nicht überlebte?* Ohne einen
festgehaltenen Vorher-Stand ist ein Lauf nur eine Momentaufnahme – man sieht, dass 34 Mutanten
überleben, aber nicht, ob es gestern 12 waren oder ob dieselben.

Bewusst KEIN Gate (kein Hook, kein Commit-Zwang) – Grund in `docs/process/dev-workflow.md#DEV-python-werkzeuge`.
Die Klinke greift nur, wenn jemand sie zieht.
"""
from importlib import import_module

import pytest

mr =import_module("prozesscode.mutmut-run")


def eintraege(**je_status) -> list[tuple[str, str]]:
    """Baut Ergebnisse eines Moduls: `eintraege(killed=3, survived=1)`."""
    raus = []
    for status, anzahl in je_status.items():
        status = status.replace("_", " ")
        raus += [(f"prozesscode.a.x_f__mutmut_{i}_{status}", status) for i in range(anzahl)]
    return raus


# --- Score: was zählt in den Bruch? ------------------------------------------
def test_score_ist_getoetet_durch_beurteilbare():
    getoetet, relevant = mr.score(eintraege(killed=3, survived=1))
    assert (getoetet, relevant) == (3, 4)


def test_ohne_deckenden_test_zaehlt_als_lücke():
    """`no tests` ist keine Neutralität – die Stelle ist ungeprüft, also ungedeckt."""
    getoetet, relevant = mr.score(eintraege(killed=1, no_tests=3))
    assert (getoetet, relevant) == (1, 4)


def test_timeouts_stehen_ausserhalb_des_bruchs():
    """Ein Timeout sagt nichts über die Tests – im Nenner verschöbe er den Score beliebig."""
    getoetet, relevant = mr.score(eintraege(killed=2, timeout=5, suspicious=3))
    assert (getoetet, relevant) == (2, 2)


def test_nicht_bewertete_stehen_ausserhalb_des_bruchs():
    getoetet, relevant = mr.score(eintraege(killed=2, **{"not_checked": 99}))
    assert (getoetet, relevant) == (2, 2)


def test_ohne_beurteilbare_mutanten_kein_score():
    """Ein Modul ohne einen einzigen bewerteten Mutanten hat keinen Score – 0/0 ist keine
    Null, und als Null berichtet wäre es ein erfundener Befund."""
    assert mr.score(eintraege(**{"not_checked": 10})) == (0, 0)


# --- Gruppierung: die Baseline lebt je Modul ---------------------------------
def test_gruppiert_nach_modul():
    roh = [("prozesscode.a.x_f__mutmut_1", "killed"),
           ("prozesscode.b.x_g__mutmut_1", "survived")]
    assert set(mr.nach_modul(roh)) == {"prozesscode.a", "prozesscode.b"}


def test_das_modul_ist_der_name_ohne_den_mutantenteil():
    roh = [("prozesscode.hooks.check-td-capture.x_pruefe__mutmut_3", "killed")]
    assert list(mr.nach_modul(roh)) == ["prozesscode.hooks.check-td-capture"]


# --- Die Klinke --------------------------------------------------------------
def befunde(*schluessel: str, modul: str = "prozesscode.a") -> dict:
    """Offene Befunde eines Moduls, wie `befunde_je_modul` sie liefert: je Schlüssel ein
    Mutant, benannt nach dem Schlüssel – so steht im Test, welcher gemeldet wird."""
    return {modul: sorted((s, f"{modul}.x_f__mutmut_{s}") for s in schluessel)}


def stand(getoetet: int, beurteilbar: int, *ueberlebend: str) -> dict:
    return {"getoetet": getoetet, "beurteilbar": beurteilbar,
            "ueberlebend": sorted(ueberlebend)}


def test_erstaufnahme_ohne_ueberlebende_ist_kein_befund():
    """Neues Modul, alles getötet: Das ist der Start, und die leere Liste wird festgehalten."""
    zeilen, schlechter, neu = mr.ratchet({"prozesscode.a": (3, 3)}, {}, {})
    assert not schlechter
    assert neu == {"prozesscode.a": stand(3, 3)}
    assert zeilen == ["  prozesscode.a: 100.0 % – neu aufgenommen"]


def test_im_neuen_modul_ueberlebt_keiner():
    """Neuer Code wird vollständig getötet – ein Modul ohne Baseline IST neuer Code (alle
    bestehenden stehen darin)."""
    zeilen, schlechter, neu = mr.ratchet({"prozesscode.a": (3, 4)}, {}, befunde("s1"))
    assert schlechter and neu is None
    assert zeilen == ["  prozesscode.a: 75.0 % – neues Modul, 1 Mutant(en) nicht getötet  "
                      "NEU ÜBERLEBT",
                      "    prozesscode.a.x_f__mutmut_s1"]


def test_gleichstand_geht_durch():
    """Sonst müsste jede Änderung einen Überlebenden töten – das wäre keine Sperrklinke
    mehr, sondern eine Steigerungspflicht für jedes Modul mit Altlast."""
    basis = {"prozesscode.a": stand(3, 4, "s1")}
    zeilen, schlechter, neu = mr.ratchet({"prozesscode.a": (3, 4)}, basis, befunde("s1"))
    assert not schlechter
    assert neu is None  # nichts fortzuschreiben
    assert zeilen == ["  prozesscode.a: 75.0 % – unverändert"]


def test_ein_neuer_ueberlebender_reisst_die_klinke():
    basis = {"prozesscode.a": stand(3, 4, "s1")}
    zeilen, schlechter, neu = mr.ratchet({"prozesscode.a": (3, 5)}, basis, befunde("s1", "s2"))
    assert schlechter
    assert neu is None  # eine gerissene Klinke schreibt NIE fort
    assert zeilen == ["  prozesscode.a: 75.0 % → 60.0 %  NEU ÜBERLEBT: 1",
                      "    prozesscode.a.x_f__mutmut_s2"]


def test_ein_tausch_von_ueberlebenden_reisst_die_klinke():
    """Der Fall, für den die Liste da ist: s1 wird jetzt getötet, s2 überlebt neu. Zahl und
    Score bleiben gleich – an ihnen sähe die Klinke nichts."""
    basis = {"prozesscode.a": stand(3, 4, "s1")}
    _zeilen, schlechter, _neu = mr.ratchet({"prozesscode.a": (3, 4)}, basis, befunde("s2"))
    assert schlechter


def test_dieselbe_mutation_einmal_mehr_reisst_die_klinke():
    """Zwei gleiche Mutationen in einem Modul haben denselben Schlüssel – gezählt wird
    trotzdem jede."""
    basis = {"prozesscode.a": stand(3, 4, "s1")}
    gleich = {"prozesscode.a": [("s1", "prozesscode.a.x_f__mutmut_1"),
                                ("s1", "prozesscode.a.x_g__mutmut_1")]}
    zeilen, schlechter, _neu = mr.ratchet({"prozesscode.a": (3, 5)}, basis, gleich)
    assert schlechter
    assert zeilen[0] == "  prozesscode.a: 75.0 % → 60.0 %  NEU ÜBERLEBT: 1"


def test_weniger_ueberlebende_ziehen_die_baseline_nach():
    """Ohne Fortschreiben deckte ein getöteter Überlebender, der später wieder überlebt,
    seinen Rückfall selbst."""
    basis = {"prozesscode.a": stand(2, 4, "s1", "s2")}
    zeilen, schlechter, neu = mr.ratchet({"prozesscode.a": (3, 4)}, basis, befunde("s1"))
    assert not schlechter
    assert neu == {"prozesscode.a": stand(3, 4, "s1")}
    assert zeilen == ["  prozesscode.a: 50.0 % → 75.0 %  (Baseline nachgezogen)"]


@pytest.mark.parametrize("gemessen", [
    (1171, 1193),  # vier getötete Mutanten mit ihrem Code gelöscht (Bash-Guard)
    (1174, 1196),  # ein getöteter Mutant kippt je nach Testreihenfolge in den Timeout
])
def test_weggefallene_getoetete_mutanten_sind_kein_rueckschritt(gemessen):
    """Der Anteil sinkt, die Überlebenden sind dieselben: Wer gut getesteten Code löscht,
    darf dafür nicht rot sehen. Fortgeschrieben wird trotzdem – der Score in der Datei soll
    den Stand zeigen."""
    alte = [f"s{i}" for i in range(22)]
    basis = {"prozesscode.a": stand(1175, 1197, *alte)}
    zeilen, schlechter, neu = mr.ratchet({"prozesscode.a": gemessen}, basis, befunde(*alte))
    assert not schlechter
    assert neu == {"prozesscode.a": stand(*gemessen, *alte)}
    assert zeilen == ["  prozesscode.a: 98.2 % → 98.2 %  (Baseline nachgezogen)"]


# Einträge aus der Zeit, als die Klinke nur zählte, tragen keine Liste. Bis zum ersten Lauf
# auf ihrem Modul gilt die Zahl.
def test_alter_eintrag_ohne_liste_reisst_bei_mehr_ueberlebenden():
    basis = {"prozesscode.a": {"getoetet": 3, "beurteilbar": 4}}
    zeilen, schlechter, neu = mr.ratchet({"prozesscode.a": (5, 7)}, basis, befunde("s1", "s2"))
    assert schlechter and neu is None
    assert zeilen == ["  prozesscode.a: 1 → 2 offene Befunde  NEU ÜBERLEBT (die Baseline kennt "
                      "nur die Zahl, nicht welche – alle: --ergebnisse)"]


def test_alter_eintrag_ohne_liste_haelt_die_ueberlebenden_erstmals_einzeln_fest():
    basis = {"prozesscode.a": {"getoetet": 3, "beurteilbar": 5}}
    zeilen, schlechter, neu = mr.ratchet({"prozesscode.a": (3, 5)}, basis, befunde("s1", "s2"))
    assert not schlechter
    assert neu == {"prozesscode.a": stand(3, 5, "s1", "s2")}
    assert zeilen == ["  prozesscode.a: 60.0 % → 60.0 %  (Überlebende erstmals einzeln "
                      "festgehalten)"]


def test_unlesbare_mutationen_werden_nicht_verglichen():
    """Ohne Schlüssel lässt sich nicht sagen, welcher Mutant neu ist – „keiner" wäre
    erfunden, „alle" ebenso."""
    basis = {"prozesscode.a": stand(3, 4, "s1")}
    zeilen, schlechter, neu = mr.ratchet({"prozesscode.a": (2, 4)}, basis,
                                         {"prozesscode.a": None})
    assert not schlechter and neu is None
    assert zeilen == ["  prozesscode.a: 50.0 % – Mutationen im Mutantenbaum nicht lesbar, "
                      "kein Vergleich mit der Baseline (Abhilfe: --frisch)"]


def test_ein_modul_ohne_score_wird_uebergangen():
    """0/0 lässt sich mit nichts vergleichen – weder als Rückschritt noch als Fortschritt."""
    basis = {"prozesscode.a": stand(3, 4, "s1")}
    zeilen, schlechter, neu = mr.ratchet({"prozesscode.a": (0, 0)}, basis, {})
    assert not schlechter and neu is None
    assert any("kein bewerteter Mutant" in z for z in zeilen)


def test_module_ausserhalb_des_laufs_bleiben_unberuehrt():
    """GEGENPROBE: Ein Ausschnitt darf die Baseline fremder Module nicht anfassen –
    sonst löschte ein `--mutate` auf ein Modul die Historie aller anderen."""
    basis = {"prozesscode.a": stand(1, 4, "s1", "s2", "s3"),
             "prozesscode.b": stand(2, 4, "t1", "t2")}
    _zeilen, _schlechter, neu = mr.ratchet({"prozesscode.a": (4, 4)}, basis, {})
    assert neu["prozesscode.b"] == stand(2, 4, "t1", "t2")


# --- Wer bestimmt das Verdikt? -----------------------------------------------
_BEFUND = "✗ mutmut: 85 Mutanten bewertet, 31 überlebt, 11 ohne deckenden Test"
_GERISSEN = ("✗ Sperrklinke gerissen – ein Mutant überlebt, der nicht in der Baseline steht "
             "(oben mit NEU ÜBERLEBT). Töten, oder ist er äquivalent: Code so umformen, dass "
             "er nicht entsteht, sonst Pragma mit Grund")


def test_bei_gehaltener_klinke_entscheidet_die_klinke_nicht_der_befund():
    """Sonst meldete `--ratchet` auf jedem Modul mit Altlast dauerhaft rot.

    Ein Modul mit 31 überlebenden Mutanten ist ein bekannter Zustand, kein neuer Fehler –
    die Frage der Klinke ist, ob er SCHLECHTER geworden ist. Ein Werkzeug, das auch bei
    gehaltener Klinke ✗ sagt, gibt kein Signal mehr, das sich vom Rauschen abhebt.
    """
    verdikt, code = mr.klinken_verdikt(_BEFUND, schlechter=False, nachgezogen=False)
    assert verdikt.startswith("✓") and code == 0
    assert "31 überlebt" in verdikt  # der Befund bleibt sichtbar


def test_die_gerissene_klinke_ist_der_befund():
    verdikt, code = mr.klinken_verdikt(_BEFUND, schlechter=True, nachgezogen=False)
    assert verdikt.startswith("✗") and code == 1
    assert "gerissen" in verdikt


def test_das_nachziehen_wird_benannt():
    """Eine still fortgeschriebene Baseline wäre eine Zahl, die sich selbst verändert."""
    verdikt, _code = mr.klinken_verdikt(_BEFUND, schlechter=False, nachgezogen=True)
    assert "nachgezogen" in verdikt


# --- Baseline lesen und schreiben --------------------------------------------
def test_fehlende_baseline_ist_eine_leere(tmp_path, monkeypatch):
    monkeypatch.setattr(mr, "BASELINE", tmp_path / "gibt-es-nicht.json")
    assert mr.lies_baseline() == {}


def test_kaputte_baseline_reisst_den_lauf_nicht_mit(tmp_path, monkeypatch):
    """Fail-open: Eine unlesbare Baseline heißt „kein Vorher", nicht „Abbruch"."""
    pfad = tmp_path / "kaputt.json"
    pfad.write_text("{kein json", encoding="utf-8")
    monkeypatch.setattr(mr, "BASELINE", pfad)
    assert mr.lies_baseline() == {}


def test_geschriebene_baseline_ist_wieder_lesbar(tmp_path, monkeypatch):
    monkeypatch.setattr(mr, "BASELINE", tmp_path / "b.json")
    mr.schreibe_baseline({"prozesscode.a": {"getoetet": 3, "beurteilbar": 4}})
    assert mr.lies_baseline() == {"prozesscode.a": {"getoetet": 3, "beurteilbar": 4}}


# --- Unvollständiger Lauf: zwei Scores, zwei Grundgesamtheiten ----------------
# In S130 meldete die Klinke für `check-bash-permission` 53.5 % → 53.0 % VERSCHLECHTERT.
# Gemessen waren 237 Mutanten, die Baseline hielt 241 fest: verglichen wurden zwei
# verschiedene Grundgesamtheiten. Ursache ist ein Abbruch in mutmut selbst (KeyError bei
# Exit-Code -9 = SIGKILL); der Wrapper rechnet dann mit dem, was vorher durchkam. Ein
# erfundener Rückschritt ist teurer als gar keine Aussage: Er lässt Tests schreiben, die
# keine Lücke schließen, und macht die Klinke unglaubwürdig für den echten Fall.
def test_unvollstaendiger_lauf_meldet_keine_verschlechterung():
    basis = {"prozesscode.a": stand(6, 10, "s1")}
    zeilen, schlechter, _neu = mr.ratchet({"prozesscode.a": (5, 10)}, basis,
                                          befunde("s1", "s2"), offen={"prozesscode.a": 20})
    assert schlechter is False
    assert "unvollständig" in " ".join(zeilen).lower()


def test_unvollstaendiger_lauf_schreibt_auch_eine_verbesserung_nicht_fort():
    """Ein Teillauf darf die Messlatte nicht verschieben – in keine Richtung.

    Sonst würde ein zufällig günstiger Ausschnitt zur neuen Baseline: Die Überlebenden im
    nicht gelaufenen Teil fehlten in der Liste und kämen beim nächsten vollen Lauf als neu.
    """
    basis = {"prozesscode.a": stand(5, 10, "s1", "s2")}
    _zeilen, _schlechter, neu = mr.ratchet({"prozesscode.a": (9, 10)}, basis,
                                           befunde("s1"), offen={"prozesscode.a": 20})
    assert neu is None


def test_vollstaendiger_lauf_meldet_die_verschlechterung_weiterhin():
    """GEGENPROBE: Ohne offene Mutanten bleibt die Klinke scharf."""
    basis = {"prozesscode.a": stand(6, 10, "s1")}
    _zeilen, schlechter, _neu = mr.ratchet({"prozesscode.a": (5, 10)}, basis,
                                           befunde("s1", "s2"), offen={"prozesscode.a": 0})
    assert schlechter is True


def test_unvollstaendiger_lauf_ist_kein_gruenes_verdikt():
    """Real passiert: dreimal 266 von 672 Mutanten, gemeldet als „✓ Sperrklinke gehalten", Exit 0.

    Nicht verglichen ist nicht gehalten: Das grüne Verdikt las sich als Beleg, dass der
    geänderte Guard von Tests gehalten wird – über den nicht gelaufenen Teil sagte es nichts.
    """
    verdikt, code = mr.klinken_verdikt(_BEFUND, schlechter=False, nachgezogen=False,
                                       ohne_aussage=["prozesscode.a"])
    assert not verdikt.startswith("✓") and code == 1
    assert "ohne Aussage" in verdikt and "prozesscode.a" in verdikt


def test_die_gerissene_klinke_geht_dem_teillauf_vor():
    """Ein echter Rückschritt in einem vollständigen Modul darf nicht hinter ⚠ verschwinden."""
    verdikt, code = mr.klinken_verdikt(_BEFUND, schlechter=True, nachgezogen=False,
                                       ohne_aussage=["prozesscode.b"])
    assert verdikt.startswith("✗") and code == 1


def test_vollstaendiger_lauf_bleibt_gruen():
    """GEGENPROBE: Ohne Teillauf hält die Klinke wie bisher."""
    verdikt, code = mr.klinken_verdikt(_BEFUND, schlechter=False, nachgezogen=False,
                                       ohne_aussage=[])
    assert verdikt.startswith("✓") and code == 0


def test_der_aufrufpfad_meldet_den_teillauf(tmp_path, monkeypatch, capsys):
    """Über `main`: Ein Modul mit nicht bewerteten Mutanten führt zu Exit 1, nicht zu ✓."""
    import subprocess
    binaer = tmp_path / "mutmut"
    binaer.touch()
    monkeypatch.setattr(mr, "MUTMUT", binaer)
    monkeypatch.setattr(mr, "BASELINE", tmp_path / "b.json")
    mr.schreibe_baseline({"prozesscode.a": {"getoetet": 1, "beurteilbar": 2}})
    monkeypatch.setattr(mr, "_laufe", lambda *argv, **_: subprocess.CompletedProcess(argv, 0, "", ""))
    monkeypatch.setattr(mr, "lies_ergebnisse", lambda _a=None: [
        ("prozesscode.a.x_f__mutmut_1", "killed"),
        ("prozesscode.a.x_f__mutmut_2", mr.NICHT_BEWERTET)])
    assert mr.main(["--mutate", "prozesscode.a", "--ratchet"]) == 1
    assert "ohne Aussage" in capsys.readouterr().out
    # Die offenen Mutanten kommen auch bei der Klinke an: Der Teilscore 1/1 zieht nichts nach.
    assert mr.lies_baseline() == {"prozesscode.a": {"getoetet": 1, "beurteilbar": 2}}


# --- Wechsel des Messinstruments ---------------------------------------------
# mutmut 3.8 erzeugte für merke-rueckgaben 94 statt 39 Mutanten: Über einen Versionswechsel
# hinweg vergleicht die Klinke zwei Instrumente, nicht zwei Teststände.
def test_andere_messung_setzt_die_baseline_neu_statt_zu_vergleichen():
    """Ein neues mutmut bringt neue Mutatoren mit – deren Überlebende in altem Code sind
    keine neuen."""
    basis = {"prozesscode.a": {**stand(3, 4, "s1"), "messung": "alt"}}
    zeilen, schlechter, neu = mr.ratchet({"prozesscode.a": (2, 4)}, basis, befunde("s1", "s2"),
                                         messung="neu")
    assert not schlechter
    assert neu == {"prozesscode.a": {**stand(2, 4, "s1", "s2"), "messung": "neu"}}
    assert any("neu gesetzt" in z and "alt" in z and "neu" in z for z in zeilen)


def test_baseline_ohne_messung_gilt_als_andere_messung():
    """Die Einträge von vor der Kennung sind alle mit einem älteren mutmut gemessen."""
    basis = {"prozesscode.a": {"getoetet": 3, "beurteilbar": 4}}
    _zeilen, schlechter, neu = mr.ratchet({"prozesscode.a": (2, 4)}, basis, befunde("s1", "s2"),
                                          messung="neu")
    assert not schlechter and neu["prozesscode.a"]["messung"] == "neu"


def test_gleiche_messung_vergleicht_wie_bisher():
    """GEGENPROBE: Bei gleichem Instrument bleibt die Klinke scharf."""
    basis = {"prozesscode.a": {**stand(3, 4, "s1"), "messung": "m"}}
    _zeilen, schlechter, neu = mr.ratchet({"prozesscode.a": (2, 4)}, basis, befunde("s1", "s2"),
                                          messung="m")
    assert schlechter and neu is None


def test_messung_nennt_mutmut_version_und_wertung(tmp_path, monkeypatch):
    (tmp_path / "lib" / "python3.12" / "site-packages" / "mutmut-3.8.0.dist-info").mkdir(
        parents=True)
    monkeypatch.setattr(mr, "MUTMUT", tmp_path / "bin" / "mutmut")
    assert mr.messung() == f"mutmut 3.8.0, Wertung {mr.WERTUNG_STAND}"


def test_der_aufrufpfad_traegt_die_messung_ein(tmp_path, monkeypatch):
    import subprocess
    binaer = tmp_path / "mutmut"
    binaer.touch()
    monkeypatch.setattr(mr, "MUTMUT", binaer)
    monkeypatch.setattr(mr, "BASELINE", tmp_path / "b.json")
    monkeypatch.setattr(mr, "messung", lambda: "m-test")
    monkeypatch.setattr(mr, "_laufe", lambda *argv, **_: subprocess.CompletedProcess(argv, 0, "", ""))
    monkeypatch.setattr(mr, "lies_ergebnisse", lambda _a=None: [
        ("prozesscode.a.x_f__mutmut_1", "killed")])
    assert mr.main(["--mutate", "prozesscode.a", "--ratchet"]) == 0
    assert mr.lies_baseline()["prozesscode.a"]["messung"] == "m-test"


def test_mehrere_offene_im_selben_modul_summieren_sich():
    eintr = [("prozesscode.a.x_f__mutmut_1", mr.NICHT_BEWERTET),
             ("prozesscode.a.x_f__mutmut_2", mr.NICHT_BEWERTET),
             ("prozesscode.a.x_f__mutmut_3", "killed")]
    assert mr.offene_je_modul(eintr) == {"prozesscode.a": 2}


def test_messung_ohne_mutmut_im_venv(tmp_path, monkeypatch):
    """Fail-open: Ohne `dist-info` bleibt die Version offen, der Lauf geht weiter."""
    monkeypatch.setattr(mr, "MUTMUT", tmp_path / "bin" / "mutmut")
    assert mr.messung() == f"mutmut ?, Wertung {mr.WERTUNG_STAND}"


# --- Vollständige Meldungen --------------------------------------------------
def test_jeder_zweig_der_klinke_meldet_sich_und_laesst_die_folgenden_module_zu():
    """Ein Lauf über mehrere Module, je eines pro Zweig, in Sortierreihenfolge – kein Zweig
    darf die Auswertung der übrigen abbrechen, und jede Zeile steht exakt so da."""
    m = {"messung": "m"}
    basis = {"prozesscode.b": {**stand(1, 1), **m},
             "prozesscode.d": {**stand(1, 1), "messung": "alt"},
             "prozesscode.d2": {"getoetet": 1, "beurteilbar": 1},
             "prozesscode.e": {**stand(1, 4, "e1", "e2", "e3"), **m},
             "prozesscode.f": {**stand(1, 2, "f1"), **m},
             "prozesscode.g": {"getoetet": 1, "beurteilbar": 2, **m},
             "prozesscode.z": {**stand(9, 9), **m}}
    gemessen = {"prozesscode.a": (0, 0), "prozesscode.b": (1, 2), "prozesscode.c": (2, 2),
                "prozesscode.d": (1, 4), "prozesscode.d2": (1, 4), "prozesscode.e": (3, 4),
                "prozesscode.f": (2, 4), "prozesscode.g": (1, 2), "prozesscode.b2": (1, 2)}
    gefunden = {**befunde("b1", modul="prozesscode.b"),
                **befunde("d1", "d2", "d3", modul="prozesscode.d"),
                **befunde("d1", "d2", "d3", modul="prozesscode.d2"),
                **befunde("e1", modul="prozesscode.e"),
                **befunde("f1", modul="prozesscode.f"),
                **befunde("g1", modul="prozesscode.g"),
                "prozesscode.b2": None}
    zeilen, schlechter, neu = mr.ratchet(gemessen, basis, gefunden,
                                         offen={"prozesscode.b": 3}, messung="m")
    assert zeilen == [
        "  prozesscode.a: kein bewerteter Mutant – nichts zu vergleichen",
        "  prozesscode.b: 50.0 % über 2 von 5 Mutanten – Lauf unvollständig, kein Vergleich "
        "mit der Baseline",
        "    Erneut laufen lassen; bleibt die Zahl stehen, kommt mutmut auf diesem Modul nicht "
        "durch – dann ist die Klinke hier ohne Aussage, und das Modul braucht eine eigene "
        "Untersuchung.",
        "  prozesscode.b2: 50.0 % – Mutationen im Mutantenbaum nicht lesbar, kein Vergleich "
        "mit der Baseline (Abhilfe: --frisch)",
        "  prozesscode.c: 100.0 % – neu aufgenommen",
        "  prozesscode.d: 25.0 % – Baseline neu gesetzt (Messung alt → m), kein Vergleich",
        "  prozesscode.d2: 25.0 % – Baseline neu gesetzt (Messung ohne Kennung → m), "
        "kein Vergleich",
        "  prozesscode.e: 25.0 % → 75.0 %  (Baseline nachgezogen)",
        "  prozesscode.f: 50.0 % → 50.0 %  (Baseline nachgezogen)",
        "  prozesscode.g: 50.0 % → 50.0 %  (Überlebende erstmals einzeln festgehalten)",
    ]
    assert schlechter is False
    assert neu == {**basis,
                   "prozesscode.c": {**stand(2, 2), **m},
                   "prozesscode.d": {**stand(1, 4, "d1", "d2", "d3"), **m},
                   "prozesscode.d2": {**stand(1, 4, "d1", "d2", "d3"), **m},
                   "prozesscode.e": {**stand(3, 4, "e1"), **m},
                   "prozesscode.f": {**stand(2, 4, "f1"), **m},
                   "prozesscode.g": {**stand(1, 2, "g1"), **m}}


def test_jeder_gerissene_zweig_meldet_sich_und_laesst_die_folgenden_module_zu():
    basis = {"prozesscode.b": stand(1, 2, "b1"),
             "prozesscode.c": {"getoetet": 1, "beurteilbar": 2}}
    gemessen = {"prozesscode.a": (1, 2), "prozesscode.b": (1, 3), "prozesscode.c": (1, 3),
                "prozesscode.d": (1, 1)}
    gefunden = {**befunde("a1", modul="prozesscode.a"),
                **befunde("b1", "b2", modul="prozesscode.b"),
                **befunde("c1", "c2", modul="prozesscode.c")}
    zeilen, schlechter, neu = mr.ratchet(gemessen, basis, gefunden)
    assert zeilen == [
        "  prozesscode.a: 50.0 % – neues Modul, 1 Mutant(en) nicht getötet  NEU ÜBERLEBT",
        "    prozesscode.a.x_f__mutmut_a1",
        "  prozesscode.b: 50.0 % → 33.3 %  NEU ÜBERLEBT: 1",
        "    prozesscode.b.x_f__mutmut_b2",
        "  prozesscode.c: 1 → 2 offene Befunde  NEU ÜBERLEBT (die Baseline kennt nur die Zahl, "
        "nicht welche – alle: --ergebnisse)",
        "  prozesscode.d: 100.0 % – neu aufgenommen",
    ]
    assert schlechter is True and neu is None


def test_ohne_beurteilbare_kein_prozentwert():
    assert mr._prozent(0, 0) == "–"


@pytest.mark.parametrize("schlechter, nachgezogen, ohne_aussage, erwartet", [
    (True, False, ["prozesscode.b"],
     (f"{_GERISSEN}\n  {_BEFUND[2:]}", 1)),
    (False, False, ["prozesscode.a", "prozesscode.b"],
     ("⚠ Sperrklinke ohne Aussage für prozesscode.a, prozesscode.b – kein Vergleich "
      f"(Einzelheiten oben)\n  {_BEFUND[2:]}", 1)),
    (False, True, [], (f"✓ Sperrklinke gehalten (Baseline nachgezogen)\n  {_BEFUND[2:]}", 0)),
    (False, False, None, (f"✓ Sperrklinke gehalten\n  {_BEFUND[2:]}", 0)),
])
def test_klinken_verdikt_vollstaendig(schlechter, nachgezogen, ohne_aussage, erwartet):
    assert mr.klinken_verdikt(_BEFUND, schlechter=schlechter, nachgezogen=nachgezogen,
                              ohne_aussage=ohne_aussage) == erwartet


def test_die_baseline_wird_sortiert_und_eingerueckt_geschrieben(tmp_path, monkeypatch):
    """Die Datei ist getrackt – stabile Form, damit ein Diff nur zeigt, was sich änderte."""
    monkeypatch.setattr(mr, "BASELINE", tmp_path / "b.json")
    mr.schreibe_baseline({"prozesscode.b": {"getoetet": 1, "beurteilbar": 2},
                          "prozesscode.a": {"messung": "m", "beurteilbar": 4, "getoetet": 3}})
    assert (tmp_path / "b.json").read_text(encoding="utf-8") == (
        '{\n'
        '  "prozesscode.a": {\n'
        '    "beurteilbar": 4,\n'
        '    "getoetet": 3,\n'
        '    "messung": "m"\n'
        '  },\n'
        '  "prozesscode.b": {\n'
        '    "beurteilbar": 2,\n'
        '    "getoetet": 1\n'
        '  }\n'
        '}\n')


# --- Aufrufpfad: Klinke über main --------------------------------------------
_HINWEIS_ANFANG = "  „überlebt\" heißt"


def _klinke_ueber_main(tmp_path, monkeypatch, basis, ergebnisse, *zusatz, roh=""):
    import subprocess
    binaer = tmp_path / "mutmut"
    binaer.touch()
    monkeypatch.setattr(mr, "MUTMUT", binaer)
    monkeypatch.setattr(mr, "ROOT", tmp_path)
    monkeypatch.setattr(mr, "BASELINE", tmp_path / "b.json")
    monkeypatch.setattr(mr, "UNTER_MUTMUT_UEBERSPRUNGEN", {})
    monkeypatch.setattr(mr, "messung", lambda: "m")
    mr.schreibe_baseline(basis)
    monkeypatch.setattr(mr, "_laufe", lambda *argv, **_: subprocess.CompletedProcess(argv, 0, roh, ""))
    monkeypatch.setattr(mr, "lies_ergebnisse", lambda _a=None: ergebnisse)
    return mr.main(["--ratchet", *zusatz])


_M = "prozesscode.a.x_f__mutmut_"


def _mutantenbaum(tmp_path, monkeypatch) -> dict[int, str]:
    """Modulkopie in der Form, die mutmut unter `mutants/` schreibt, mit vier Mutanten;
    Rückgabe: Nummer → Schlüssel."""
    funktionen = ["def x_f__mutmut_orig(a):\n    return a + 0\n",
                  *(f"def x_f__mutmut_{i}(a):\n    return a + {i}\n" for i in range(1, 5))]
    pfad = tmp_path / "mutants" / "prozesscode" / "a.py"
    pfad.parent.mkdir(parents=True)
    pfad.write_text("\n\n".join(funktionen), encoding="utf-8")
    monkeypatch.setattr(mr, "ROOT", tmp_path)
    schluessel = mr.mutations_schluessel("prozesscode.a", [f"{_M}{i}" for i in range(1, 5)])
    return {i: schluessel[f"{_M}{i}"] for i in range(1, 5)}


def _ergebnisse(*ueberlebend: int) -> list[tuple[str, str]]:
    return [(f"{_M}{i}", "survived" if i in ueberlebend else "killed") for i in range(1, 5)]


@pytest.mark.aufrufpfad("mutmut-run")
def test_alte_baseline_haelt_ueber_main_die_ueberlebenden_fest(tmp_path, monkeypatch, capsys):
    """Der ganze Weg: Ergebnis → Schlüssel aus der Modulkopie → Klinke → Datei."""
    schluessel = _mutantenbaum(tmp_path, monkeypatch)
    code = _klinke_ueber_main(tmp_path, monkeypatch,
                              {"prozesscode.a": {"getoetet": 1, "beurteilbar": 2, "messung": "m"}},
                              _ergebnisse(1))
    assert code == 0
    ausgabe = capsys.readouterr().out
    vor_hinweis, _, nach_hinweis = ausgabe.partition(_HINWEIS_ANFANG)
    assert vor_hinweis == f"  survived    {_M}1\n"
    assert nach_hinweis.endswith(
        "liest mutmut es nicht).\n"
        "\n"
        "  prozesscode.a: 50.0 % → 75.0 %  (Überlebende erstmals einzeln festgehalten)\n"
        "\n"
        "✓ Sperrklinke gehalten (Baseline nachgezogen)\n"
        "  mutmut: 4 Mutanten bewertet, 1 überlebt\n"
        "   (vollständiger Output: --verbose)\n")
    assert mr.lies_baseline() == {"prozesscode.a": {**stand(3, 4, schluessel[1]),
                                                    "messung": "m"}}


@pytest.mark.aufrufpfad("mutmut-run")
def test_gerissene_klinke_ueber_main(tmp_path, monkeypatch, capsys):
    schluessel = _mutantenbaum(tmp_path, monkeypatch)
    basis = {"prozesscode.a": {**stand(3, 4, schluessel[1]), "messung": "m"}}
    code = _klinke_ueber_main(tmp_path, monkeypatch, basis, _ergebnisse(1, 2))
    assert code == 1
    assert capsys.readouterr().out.endswith(
        "  prozesscode.a: 75.0 % → 50.0 %  NEU ÜBERLEBT: 1\n"
        f"    {_M}2\n"
        "\n"
        f"{_GERISSEN}\n"
        "  mutmut: 4 Mutanten bewertet, 2 überlebt\n"
        "   (vollständiger Output: --verbose)\n")
    assert mr.lies_baseline() == basis


@pytest.mark.aufrufpfad("mutmut-run")
def test_gerissene_klinke_mit_verbose_nennt_das_modul(tmp_path, monkeypatch, capsys):
    """Die Tabelle je Modul entsteht erst nach dem Lauf und steht nicht in dessen Rohausgabe.
    Ohne sie meldet ein Volllauf mit --verbose „gerissen", ohne zu sagen, wo."""
    schluessel = _mutantenbaum(tmp_path, monkeypatch)
    basis = {"prozesscode.a": {**stand(3, 4, schluessel[1]), "messung": "m"}}
    code = _klinke_ueber_main(tmp_path, monkeypatch, basis, _ergebnisse(1, 2),
                              "--verbose", roh="Running mutation testing\n\n")
    assert code == 1
    assert capsys.readouterr().out == (
        "Running mutation testing\n"
        "  prozesscode.a: 75.0 % → 50.0 %  NEU ÜBERLEBT: 1\n"
        f"    {_M}2\n"
        f"{_GERISSEN}\n"
        "  mutmut: 4 Mutanten bewertet, 2 überlebt\n")


@pytest.mark.aufrufpfad("mutmut-run")
def test_unlesbare_modulkopie_ist_ueber_main_ohne_aussage(tmp_path, monkeypatch, capsys):
    """Fehlt die Modulkopie, darf kein ✓ entstehen – „keiner neu" wäre nicht gemessen."""
    monkeypatch.setattr(mr, "ROOT", tmp_path)
    basis = {"prozesscode.a": {**stand(3, 4, "s1"), "messung": "m"}}
    code = _klinke_ueber_main(tmp_path, monkeypatch, basis, _ergebnisse(1))
    assert code == 1
    assert "⚠ Sperrklinke ohne Aussage für prozesscode.a" in capsys.readouterr().out
    assert mr.lies_baseline() == basis


def test_offene_mutanten_werden_je_modul_gezaehlt():
    """Ein Teillauf in Modul a darf die Aussage über Modul b nicht entwerten."""
    eintr = [("prozesscode.a.x_f__mutmut_1", mr.NICHT_BEWERTET),
             ("prozesscode.b.x_g__mutmut_1", "killed")]
    assert mr.offene_je_modul(eintr) == {"prozesscode.a": 1, "prozesscode.b": 0}


def test_die_hilfe_nennt_klinke_und_frischen_baum(capsys):
    """Die Hilfetexte stehen als Konstanten (dort mutiert mutmut nicht) – hier, dass sie ankommen."""
    with pytest.raises(SystemExit):
        mr.main(["--help"])
    hilfe = " ".join(capsys.readouterr().out.split())
    assert f"--ratchet {mr._HILFE_RATCHET}" in hilfe
    assert f"--frisch {mr._HILFE_FRISCH}" in hilfe
