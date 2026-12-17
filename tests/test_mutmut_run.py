"""Tests für mutmut-run.py – Wrapper um den Mutationslauf des Prozess-Codes.

Geprüft wird, was der Wrapper aus den Ergebnissen macht: Verdikt, Deckelung und die
Ausweisung der Ausnahmeliste. Das Lesen der Ergebnisse selbst steht in
`test_mutmut_meta.py`, die Sperrklinke in `test_mutmut_ratchet.py`.
Ein echter Mutationslauf kommt hier nicht vor – er dauert Minuten bis Stunden und liefe
pytest aus pytest heraus.
"""
import json
import os
import shutil
import subprocess
import sys
from importlib import import_module
from pathlib import Path

import pytest

mr = import_module("prozesscode.mutmut-run")


# --- Prozessstart ----------------------------------------------------------------
def test_mutmut_laeuft_ohne_core_dumps(monkeypatch):
    """Ein Timeout endet per SIGXCPU, und das schreibt einen Core-Dump – unter WSL über
    `core_pattern` als Datei nach Windows, je Mutant einige hundert MB. Am echten
    Prozessstart geprüft: Das Limit muss beim Kind ankommen."""
    monkeypatch.setattr(mr, "MUTMUT", Path(sys.executable))
    lauf = mr._laufe("-c", "import resource; print(resource.getrlimit(resource.RLIMIT_CORE)[0])")
    assert lauf.stdout.strip() == "1"


# --- Eine Stelle ansehen (S133) ------------------------------------------------
def test_das_verdikt_zeigt_auf_den_erlaubten_weg_zur_stelle():
    """Bis S133 empfahl es `.venv/bin/mutmut show` – den Befehl blockt der Bash-Hook."""
    _, details = mr.baue_verdikt([("a.x__mutmut_1", "survived")])
    hinweis = "\n".join(details)
    assert "mutmut-run --show" in hinweis
    assert ".venv/bin/mutmut show" not in hinweis


@pytest.mark.aufrufpfad("mutmut-run")
def test_show_gibt_die_mutation_aus_statt_einen_lauf_zu_starten(tmp_path, monkeypatch, capsys):
    binaer = tmp_path / "mutmut"
    binaer.touch()
    monkeypatch.setattr(mr, "MUTMUT", binaer)
    aufrufe = []

    def fake_laufe(*argv):
        aufrufe.append(argv)
        return subprocess.CompletedProcess(argv, 0, stdout="- alt\n+ neu\n", stderr="")

    monkeypatch.setattr(mr, "_laufe", fake_laufe)
    assert mr.main(["--show", "prozesscode.anchors.x_f__mutmut_3"]) == 0
    assert aufrufe == [("show", "prozesscode.anchors.x_f__mutmut_3")]
    assert "+ neu" in capsys.readouterr().out


@pytest.mark.aufrufpfad("mutmut-run")
def test_tests_for_nennt_die_tests_eines_mutanten_statt_einen_lauf_zu_starten(
        tmp_path, monkeypatch, capsys):
    """Ein Mutant, der zwischen zwei Läufen umspringt, wird von einem selbst wackelnden Test
    bewertet – welcher Test das ist, sagt nur mutmut. Der Rohaufruf ist per Hook gesperrt."""
    binaer = tmp_path / "mutmut"
    binaer.touch()
    monkeypatch.setattr(mr, "MUTMUT", binaer)
    aufrufe = []

    def fake_laufe(*argv):
        aufrufe.append(argv)
        return subprocess.CompletedProcess(argv, 0, stdout="tests/test_a.py::test_b\n", stderr="")

    monkeypatch.setattr(mr, "_laufe", fake_laufe)
    assert mr.main(["--tests-for", "prozesscode.anchors.x_f__mutmut_3"]) == 0
    assert aufrufe == [("tests-for-mutant", "prozesscode.anchors.x_f__mutmut_3")]
    assert "tests/test_a.py::test_b" in capsys.readouterr().out


@pytest.mark.parametrize("ausschnitt, filter_", [
    ("prozesscode.anchors", "prozesscode.anchors.*"),
    ("prozesscode.anchors.x_f__mutmut_3", "prozesscode.anchors.x_f__mutmut_3"),
])
def test_ein_voller_mutantenname_laeuft_ohne_platzhalter(tmp_path, monkeypatch, ausschnitt, filter_):
    """Mit angehängtem `.*` träfe mutmut keinen Mutanten und bräche ab."""
    binaer = tmp_path / "mutmut"
    binaer.touch()
    monkeypatch.setattr(mr, "MUTMUT", binaer)
    aufrufe = []

    def fake_laufe(*argv, **_):
        aufrufe.append(argv)
        return subprocess.CompletedProcess(argv, 0, stdout="", stderr="")

    monkeypatch.setattr(mr, "_laufe", fake_laufe)
    monkeypatch.setattr(mr, "lies_ergebnisse", lambda _m: [(f"{ausschnitt}.x__mutmut_1", "killed")])
    mr.main(["--mutate", ausschnitt])
    assert aufrufe == [("run", "--max-children", str(mr.WORKER), filter_)]


# --- Speicher eines Laufs (S151) ------------------------------------------------
# Ohne Grenze startete mutmut je CPU-Kern einen Worker (20), jeder mit 1–3 GB RAM und Swap. Der
# Speicher der WSL-VM lief voll, ein OOM-Kill in der Gruppe von claude beendete die Distro.
@pytest.mark.parametrize("argv, in_gruppe", [
    (("run", "--max-children", "4", "a.*"), True),
    (("show", "a.x__mutmut_1"), False),
    (("tests-for-mutant", "a.x__mutmut_1"), False),
])
def test_nur_der_lauf_startet_in_eigener_speichergruppe(argv, in_gruppe):
    befehl = mr._befehl(argv)
    assert (befehl[:len(mr.SPEICHERGRENZE)] == list(mr.SPEICHERGRENZE)) is in_gruppe
    assert befehl[-len(argv) - 1:] == [str(mr.MUTMUT), *argv]


def test_die_worker_sind_begrenzt():
    assert 1 <= mr.WORKER <= 4


@pytest.mark.skipif(shutil.which("systemd-run") is None, reason="ohne systemd keine Speichergruppe")
def test_die_speichergrenze_kommt_beim_kind_an():
    """Am echten Prozessstart: Das Kind läuft in einer eigenen cgroup mit `memory.max`."""
    lauf = subprocess.run(
        [*mr.SPEICHERGRENZE, sys.executable, "-c",
         "import pathlib; g = pathlib.Path('/proc/self/cgroup').read_text().strip().split('::')[1]; "
         "print(pathlib.Path('/sys/fs/cgroup' + g + '/memory.max').read_text().strip())"],
        capture_output=True, text=True, timeout=60)
    assert lauf.stdout.strip() == str(12 * 1024 ** 3), lauf.stderr


# --- Abgebrochener Lauf --------------------------------------------------------
# Schluss einer echten Ausgabe von mutmut 3.8.1 unter pytest 9.2: Sammelfehler beim Testimport.
_ABBRUCH_SAMMELN = """\
E   ModuleNotFoundError: No module named 'gibt_es_nicht'
=========================== short test summary info ============================
ERROR tests/test_zz_gegenprobe_kaputt.py
!!!!!!!!!!!!!!!!!!!!!!!!!! stopping after 1 failures !!!!!!!!!!!!!!!!!!!!!!!!!!!
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
2758 tests collected, 1 error in 2.23s
Failed to collect list of tests
"""


def _main_mit_lauf(monkeypatch, tmp_path, lauf, *argv):
    binaer = tmp_path / "mutmut"
    binaer.touch()
    monkeypatch.setattr(mr, "MUTMUT", binaer)
    monkeypatch.setattr(mr, "_laufe", lambda *a, **_: lauf)
    # Ergebnisse eines früheren, grünen Laufs liegen noch im Mutantenbaum.
    monkeypatch.setattr(mr, "lies_ergebnisse", lambda _m: [("a.x__mutmut_1", "killed")])
    monkeypatch.setattr(mr, "lies_baseline", lambda: {})
    monkeypatch.setattr(mr, "schreibe_baseline", lambda _s: None)
    return mr.main(list(argv))


@pytest.mark.aufrufpfad("mutmut-run")
def test_abgebrochener_lauf_meldet_den_abbruch_statt_alter_ergebnisse(
        tmp_path, monkeypatch, capsys):
    lauf = subprocess.CompletedProcess([], 1, stdout=_ABBRUCH_SAMMELN, stderr="")
    assert _main_mit_lauf(monkeypatch, tmp_path, lauf, "--ratchet") == 1
    ausgabe = capsys.readouterr().out
    assert ausgabe.startswith("✗")
    assert "Failed to collect list of tests" in ausgabe
    assert "Sperrklinke gehalten" not in ausgabe


@pytest.mark.aufrufpfad("mutmut-run")
@pytest.mark.parametrize("code", [-9, 137])
def test_ein_vom_kernel_beendeter_lauf_nennt_die_speichergrenze(tmp_path, monkeypatch, capsys, code):
    """SIGKILL heißt hier fast immer: Die Speichergruppe war voll. Ohne den Hinweis sucht man die
    Ursache im Testcode."""
    lauf = subprocess.CompletedProcess([], code, stdout="", stderr="")
    assert _main_mit_lauf(monkeypatch, tmp_path, lauf) == 1
    ausgabe = capsys.readouterr().out
    assert "Speichergrenze" in ausgabe and "dmesg" in ausgabe


# --- Speicher der Gruppe (S169) -----------------------------------------------------
# Ob ein Lauf an MemoryHigh stößt, zeigte bisher nur der Zähler von app.slice – und der zählt die
# Stryker-Gruppen mit. Deshalb misst der Wrapper die Gruppe seines eigenen Laufs.
def test_die_gruppe_steht_in_der_v2_zeile_von_proc_cgroup():
    text = "0::/user.slice/user-1000.slice/user@1000.service/app.slice/run-r1.scope\n"
    assert mr._gruppenpfad(text) == Path(
        "/sys/fs/cgroup/user.slice/user-1000.slice/user@1000.service/app.slice/run-r1.scope")


def test_ohne_v2_zeile_gibt_es_keine_gruppe():
    assert mr._gruppenpfad("1:name=systemd:/x\n") is None


def test_die_gruppe_liefert_spitze_und_drosselungen(tmp_path):
    (tmp_path / "memory.peak").write_text("3758096384\n")
    (tmp_path / "memory.events").write_text("low 0\nhigh 17\nmax 0\noom 0\noom_kill 0\n")
    assert mr._lies_speicher(tmp_path) == (3758096384, 17)


def test_eine_verschwundene_gruppe_liefert_nichts(tmp_path):
    assert mr._lies_speicher(tmp_path / "weg.scope") is None


def test_ereignisse_ohne_drosselzaehler_liefern_nichts(tmp_path):
    (tmp_path / "memory.peak").write_text("1\n")
    (tmp_path / "memory.events").write_text("low 0\n")
    assert mr._lies_speicher(tmp_path) is None


def _proc(monkeypatch, inhalte):
    def text(pfad):
        if str(pfad) not in inhalte:
            raise FileNotFoundError(pfad)
        return inhalte[str(pfad)]
    monkeypatch.setattr(mr, "_text", text)


def test_ein_kind_in_eigener_gruppe_liefert_deren_pfad(monkeypatch):
    _proc(monkeypatch, {"/proc/42/cgroup": "0::/app.slice/run-r1.scope\n",
                        "/proc/self/cgroup": "0::/app.slice/claude.scope\n"})
    assert mr._gruppe_des_laufs(42) == Path("/sys/fs/cgroup/app.slice/run-r1.scope")


def test_ein_kind_in_der_gruppe_des_aufrufers_liefert_keine(monkeypatch):
    _proc(monkeypatch, {"/proc/42/cgroup": "0::/app.slice/claude.scope\n",
                        "/proc/self/cgroup": "0::/app.slice/claude.scope\n"})
    assert mr._gruppe_des_laufs(42) is None


def test_ein_beendetes_kind_liefert_keine_gruppe(monkeypatch):
    _proc(monkeypatch, {"/proc/self/cgroup": "0::/app.slice/claude.scope\n"})
    assert mr._gruppe_des_laufs(42) is None


def test_der_eigene_prozess_hat_keine_fremde_gruppe():
    """Am echten /proc: Der Testprozess teilt seine Gruppe mit sich selbst."""
    assert mr._gruppe_des_laufs(os.getpid()) is None


def _gemessen(code, spitze, gedrosselt):
    lauf = mr.Lauf([], code, stdout="", stderr="")
    lauf.speicher = (spitze, gedrosselt)
    return lauf


@pytest.mark.aufrufpfad("mutmut-run")
def test_das_verdikt_nennt_spitze_und_drosselungen_der_gruppe(tmp_path, monkeypatch, capsys):
    assert _main_mit_lauf(monkeypatch, tmp_path, _gemessen(0, 3 * 2**30, 0)) == 0
    ausgabe = capsys.readouterr().out
    assert mr.SPEICHER.format(spitze=3.0, gedrosselt=0) in ausgabe
    assert mr.GEBREMST not in ausgabe


@pytest.mark.aufrufpfad("mutmut-run")
def test_nur_der_mutationslauf_wird_gemessen(tmp_path, monkeypatch):
    aufrufe = []
    _main_mit_lauf(monkeypatch, tmp_path, subprocess.CompletedProcess([], 0, "", ""))
    monkeypatch.setattr(mr, "_laufe", lambda *a, **kw: aufrufe.append((a[0], kw))
                        or subprocess.CompletedProcess([], 0, "", ""))
    mr.main([])
    assert aufrufe == [("run", {"messen": True})]


@pytest.mark.aufrufpfad("mutmut-run")
def test_ein_gedrosselter_lauf_sagt_dass_er_gebremst_wurde(tmp_path, monkeypatch, capsys):
    assert _main_mit_lauf(monkeypatch, tmp_path, _gemessen(0, 10 * 2**30, 412)) == 0
    ausgabe = capsys.readouterr().out
    assert mr.SPEICHER.format(spitze=10.0, gedrosselt=412) + mr.GEBREMST in ausgabe


@pytest.mark.aufrufpfad("mutmut-run")
def test_ein_gekillter_lauf_nennt_auch_die_spitze(tmp_path, monkeypatch, capsys):
    assert _main_mit_lauf(monkeypatch, tmp_path, _gemessen(-9, 12 * 2**30, 3)) == 1
    ausgabe = capsys.readouterr().out
    assert mr.SPEICHER.format(spitze=12.0, gedrosselt=3) in ausgabe and "dmesg" in ausgabe


@pytest.mark.aufrufpfad("mutmut-run")
def test_ohne_messung_steht_keine_speicherzeile_da(tmp_path, monkeypatch, capsys):
    lauf = subprocess.CompletedProcess([], 0, stdout="", stderr="")
    assert _main_mit_lauf(monkeypatch, tmp_path, lauf) == 0
    assert "Speicher:" not in capsys.readouterr().out


def test_der_lauf_misst_die_gruppe_seines_kindes(monkeypatch, tmp_path):
    """Am echten Prozessstart: Das Kind läuft länger als ein Abfrageintervall; die Messung liest
    die Gruppe, die /proc/<pid>/cgroup des Kindes nennt – hier auf eine Fixture umgebogen,
    weil das Kind ohne systemd-run in der Gruppe des Tests bleibt."""
    (tmp_path / "memory.peak").write_text("1073741824\n")
    (tmp_path / "memory.events").write_text("high 2\n")
    monkeypatch.setattr(mr, "MUTMUT", Path(sys.executable))
    monkeypatch.setattr(mr, "ABFRAGE_S", 0.05)
    monkeypatch.setattr(mr, "_gruppe_des_laufs", lambda pid: tmp_path if pid else None)
    lauf = mr._laufe("-c", "import time; time.sleep(0.3)", messen=True)
    assert lauf.speicher == (1073741824, 2)


def test_ohne_messauftrag_bleibt_der_lauf_ungemessen(monkeypatch, tmp_path):
    """`show` und `tests-for-mutant` laufen ohne Speichergruppe – dort gäbe es nichts zu messen."""
    (tmp_path / "memory.peak").write_text("1\n")
    (tmp_path / "memory.events").write_text("high 0\n")
    monkeypatch.setattr(mr, "MUTMUT", Path(sys.executable))
    monkeypatch.setattr(mr, "ABFRAGE_S", 0.05)
    monkeypatch.setattr(mr, "_gruppe_des_laufs", lambda pid: tmp_path)
    assert mr._laufe("-c", "import time; time.sleep(0.3)").speicher is None


def test_ohne_eigene_gruppe_bleibt_der_lauf_ungemessen(monkeypatch):
    """Ohne systemd-run teilt das Kind die Gruppe des Aufrufers – deren Zahlen wären fremd."""
    monkeypatch.setattr(mr, "MUTMUT", Path(sys.executable))
    monkeypatch.setattr(mr, "ABFRAGE_S", 0.05)
    lauf = mr._laufe("-c", "import time; time.sleep(0.3)", messen=True)
    assert lauf.speicher is None


@pytest.mark.aufrufpfad("mutmut-run")
def test_durchgelaufener_lauf_wertet_die_ergebnisse_aus(tmp_path, monkeypatch, capsys):
    lauf = subprocess.CompletedProcess([], 0, stdout="Running mutation testing\n", stderr="")
    assert _main_mit_lauf(monkeypatch, tmp_path, lauf, "--ratchet") == 0
    assert "Sperrklinke gehalten" in capsys.readouterr().out


# --- Verdikt -----------------------------------------------------------------
def test_verdikt_ohne_befund_ist_gruen():
    eintraege = [(f"a.x__mutmut_{i}", "killed") for i in range(130)]
    verdikt, details = mr.baue_verdikt(eintraege)
    assert verdikt.startswith("✓")
    assert "130" in verdikt
    assert details is None


def test_das_verdikt_nennt_die_noch_offenen_mutanten():
    """Ein Lauf über ein großes Modul kommt nicht in einem Durchgang durch.

    Real gemessen: `check-bash-permission` hat 646 Mutanten, nach einem Lauf waren 242
    bewertet und 339 offen. „242 Mutanten bewertet" allein liest sich wie ein
    abgeschlossenes Ergebnis – der Rest verschwindet still, und der Score gilt für einen
    Ausschnitt, dessen Größe niemand kennt.
    """
    eintraege = ([("a.x__mutmut_1", "killed")]
                 + [(f"a.x__mutmut_{i}", "not checked") for i in range(2, 100)])
    verdikt, _ = mr.baue_verdikt(eintraege)
    assert "98 offen" in verdikt


def test_ohne_offene_kein_nachsatz():
    """GEGENPROBE: Ist ein Modul durch, soll die Zeile nicht mit einer Null zumüllen."""
    verdikt, _ = mr.baue_verdikt([("a.x__mutmut_1", "killed")])
    assert "offen" not in verdikt


def test_nicht_bewertete_zaehlen_nicht_in_den_nenner():
    """`not checked` heißt: der Mutant lag außerhalb des Ausschnitts.

    Real gemessen meldete der Wrapper zunächst „11606 Mutanten" für einen Lauf, der 130
    bewertet hatte – der Nenner war der Bestand des ganzen Baums, nicht das Gemessene.
    """
    eintraege = [("a.x__mutmut_1", "killed")] + [
        (f"a.x__mutmut_{i}", "not checked") for i in range(2, 100)]
    verdikt, _ = mr.baue_verdikt(eintraege)
    assert "1 Mutant" in verdikt and "100" not in verdikt


def test_verdikt_nennt_ueberlebende_und_ungetestete_getrennt():
    """Beides ist eine Lücke, aber eine andere: `survived` heißt, ein Test lief und merkte
    nichts; `no tests` heißt, kein Test deckt die Stelle überhaupt ab."""
    eintraege = [("a.x__mutmut_1", "survived"), ("b.y__mutmut_2", "no tests"),
                 ("c.z__mutmut_3", "killed")]
    verdikt, details = mr.baue_verdikt(eintraege)
    assert verdikt.startswith("✗")
    assert "1 überlebt" in verdikt and "1 ohne deckenden Test" in verdikt
    assert any("a.x__mutmut_1" in z for z in details)


def test_getoetete_stehen_nicht_in_der_liste():
    """Der Normalfall ist kein Befund – 130 grüne Zeilen wären reines Rauschen."""
    eintraege = [("a.x__mutmut_1", "survived"), ("c.z__mutmut_3", "killed")]
    _verdikt, details = mr.baue_verdikt(eintraege)
    assert not any("c.z__mutmut_3" in z for z in details)


def test_verdikt_deckelt_die_liste():
    """Bei hunderten Befunden ist die Liste keine Analysehilfe mehr, sondern Rauschen."""
    eintraege = [(f"a.x__mutmut_{i}", "survived") for i in range(50)]
    _verdikt, details = mr.baue_verdikt(eintraege)
    assert len(details) <= mr.MAX_ZEILEN + 2  # + Sammelzeile + Erklärung
    assert any("weitere" in z for z in details)


def test_verdikt_ohne_jeden_eintrag():
    """Ein Filter ohne Treffer: kein Befund, aber auch keine Messung – das muss auffallen."""
    verdikt, _ = mr.baue_verdikt([])
    assert "0 Mutanten" in verdikt
    # S133: Bis dahin stand hier ✓ – ein Filter wie `…x_main` traf keinen Mutanten (die heißen
    # `x_main__mutmut_N`), und der Lauf meldete „keiner überlebt" über eine leere Menge.
    assert verdikt.startswith("✗")
    assert "__mutmut_" in verdikt  # nennt die Namensform, an der der Filter vorbeiging


def test_nur_nicht_bewertete_zaehlen_ebenfalls_als_leere_messung():
    verdikt, _ = mr.baue_verdikt([("a.x__mutmut_1", "not checked")])
    assert verdikt.startswith("✗")


# --- Frischer Baum -----------------------------------------------------------
def test_frisch_raeumt_den_mutantenbaum(tmp_path, monkeypatch):
    """`--frisch` wirft `mutants/` weg, bevor der Lauf beginnt.

    Normalerweise unnötig: mutmut vergleicht die mtime und mutiert eine geänderte Datei neu
    (`create_mutants_for_file`). Nur die Test-zu-Funktion-Zuordnung in `mutmut-stats.json`
    wird beim Laden mit `|=` ergänzt und nie bereinigt – ein GEÄNDERTER (nicht neuer) Test
    behält dort seine alte Zuordnung und kann einen längst getöteten Mutanten weiter als
    überlebend melden.
    """
    baum = tmp_path / "mutants"
    baum.mkdir()
    (baum / "alt.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(mr, "ROOT", tmp_path)

    mr.raeume_baum()
    assert not baum.exists()


def test_raeumen_ohne_baum_ist_kein_fehler(tmp_path, monkeypatch):
    """Der erste Lauf hat keinen Baum – das darf nicht knallen."""
    monkeypatch.setattr(mr, "ROOT", tmp_path)
    mr.raeume_baum()


# --- Ausnahmeliste im Verdikt ------------------------------------------------
def test_das_verdikt_nennt_die_uebersprungenen_tests(monkeypatch):
    """Eine Ausnahme, die nur in einer Datei steht, wird zur Formalie (OBS-S112-8)."""
    monkeypatch.setattr(mr, "UNTER_MUTMUT_UEBERSPRUNGEN", {"tests/x.py::test_a": "Grund"})
    nachsatz = mr.ausnahmen_nachsatz()
    assert "1 Test" in nachsatz and "_mutmut_ausnahmen.py" in nachsatz


def test_ohne_ausnahmen_kein_nachsatz(monkeypatch):
    monkeypatch.setattr(mr, "UNTER_MUTMUT_UEBERSPRUNGEN", {})
    assert mr.ausnahmen_nachsatz() == ""


def test_genau_ein_bewerteter_mutant_steht_im_singular():
    assert mr.baue_verdikt([("m.x_f__mutmut_1", "killed")], pragmas=1) == (
        "✓ mutmut: 1 Mutant bewertet, 1 Zeile per Pragma ausgenommen, keiner überlebt", None)


def test_zwei_bewertete_mutanten_stehen_im_plural():
    assert mr.baue_verdikt([("m.x_f__mutmut_1", "killed"), ("m.x_f__mutmut_2", "killed")],
                           pragmas=2) == (
        "✓ mutmut: 2 Mutanten bewertet, 2 Zeilen per Pragma ausgenommen, keiner überlebt", None)


def test_genau_so_viele_befunde_wie_zeilen_brauchen_keine_sammelzeile():
    eintraege = [(f"a.x__mutmut_{i}", "timeout") for i in range(mr.MAX_ZEILEN)]
    _verdikt, details = mr.baue_verdikt(eintraege)
    assert len(details) == mr.MAX_ZEILEN
    assert not any("weitere" in z for z in details)


def test_die_sammelzeile_nennt_den_rest():
    eintraege = [(f"a.x__mutmut_{i}", "timeout") for i in range(mr.MAX_ZEILEN + 1)]
    _verdikt, details = mr.baue_verdikt(eintraege)
    assert details[-1] == ("  … und 1 weitere – alle ohne neuen Lauf: "
                           "python3 -m prozesscode.mutmut-run --ergebnisse [--mutate …]")


def test_ohne_grenze_stehen_alle_befunde_in_der_liste():
    eintraege = [(f"a.x__mutmut_{i}", "survived") for i in range(mr.MAX_ZEILEN + 5)]
    _verdikt, details = mr.baue_verdikt(eintraege, grenze=None)
    assert sum(1 for z in details if "a.x__mutmut_" in z) == mr.MAX_ZEILEN + 5
    assert not any("weitere" in z for z in details)


# --- Ergebnisse des letzten Laufs ansehen -------------------------------------
def _mutantenbaum(tmp_path, codes: dict[str, int], modul="beispiel"):
    """Ein `.meta` wie mutmut es schreibt: Exit-Code je Mutant."""
    pfad = tmp_path / "mutants" / "prozesscode" / f"{modul}.py.meta"
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps({"exit_code_by_key": {
        f"prozesscode.{modul}.{name}": code for name, code in codes.items()}}),
        encoding="utf-8")
    return tmp_path


@pytest.mark.aufrufpfad("mutmut-run")
def test_ein_lauf_deckelt_die_liste(tmp_path, monkeypatch, capsys):
    lauf = subprocess.CompletedProcess([], 0, stdout="", stderr="")
    binaer = tmp_path / "mutmut"
    binaer.touch()
    monkeypatch.setattr(mr, "MUTMUT", binaer)
    monkeypatch.setattr(mr, "_laufe", lambda *a, **_: lauf)
    monkeypatch.setattr(mr, "ROOT", _mutantenbaum(
        tmp_path, {f"x_f__mutmut_{i}": 0 for i in range(mr.MAX_ZEILEN + 1)}))
    assert mr.main(["--mutate", "prozesscode.beispiel"]) == 1
    assert "… und 1 weitere" in capsys.readouterr().out


@pytest.mark.aufrufpfad("mutmut-run")
def test_ergebnisse_beschraenkt_sich_auf_den_ausschnitt(tmp_path, monkeypatch, capsys):
    _mutantenbaum(tmp_path, {"x_f__mutmut_1": 0}, modul="anderes")
    monkeypatch.setattr(mr, "ROOT", _mutantenbaum(tmp_path, {"x_f__mutmut_1": 0}))
    mr.main(["--ergebnisse", "--mutate", "prozesscode.beispiel"])
    ausgabe = capsys.readouterr().out
    assert "prozesscode.beispiel.x_f__mutmut_1" in ausgabe
    assert "prozesscode.anderes" not in ausgabe


@pytest.mark.aufrufpfad("mutmut-run")
def test_ergebnisse_ohne_ueberlebende_ist_gruen(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(mr, "ROOT", _mutantenbaum(tmp_path, {"x_f__mutmut_1": 1}))
    assert mr.main(["--ergebnisse", "--mutate", "prozesscode.beispiel"]) == 0
    assert capsys.readouterr().out.startswith("✓ mutmut: 1 Mutant bewertet, keiner überlebt")


@pytest.mark.aufrufpfad("mutmut-run")
def test_ergebnisse_ohne_baum_und_ausschnitt(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(mr, "ROOT", tmp_path)
    assert mr.main(["--ergebnisse"]) == 1
    assert capsys.readouterr().out.startswith("✗ Kein Ergebnis für den Prozess-Code im")


@pytest.mark.aufrufpfad("mutmut-run")
def test_ergebnisse_listet_alle_befunde_des_letzten_laufs_ohne_neuen_lauf(
        tmp_path, monkeypatch, capsys):
    """Die Liste im Verdikt ist gedeckelt; `--verbose` zeigt den Rest nur über einen neuen
    Lauf (über zehn Minuten bei einem großen Modul)."""
    anzahl = mr.MAX_ZEILEN + 3
    monkeypatch.setattr(mr, "ROOT", _mutantenbaum(
        tmp_path, {f"x_f__mutmut_{i}": 0 for i in range(anzahl)} | {"x_f__mutmut_99": 1}))

    def kein_lauf(*argv, **_):
        raise AssertionError(f"neuer Lauf gestartet: {argv}")

    monkeypatch.setattr(mr, "_laufe", kein_lauf)
    assert mr.main(["--ergebnisse", "--mutate", "prozesscode.beispiel"]) == 1
    ausgabe = capsys.readouterr().out
    assert all(f"prozesscode.beispiel.x_f__mutmut_{i}\n" in ausgabe for i in range(anzahl))
    assert "weitere" not in ausgabe
    assert f"{anzahl + 1} Mutanten bewertet, {anzahl} überlebt" in ausgabe
    assert "Stand des letzten Laufs" in ausgabe


@pytest.mark.aufrufpfad("mutmut-run")
def test_ergebnisse_ohne_bewertung_nennt_den_geraeumten_baum(tmp_path, monkeypatch, capsys):
    """Jeder Lauf mit `--frisch` räumt die Ergebnisse aller übrigen Module, ihre Mutanten
    stehen danach als nicht bewertet da. Die Meldung für einen Filter ohne Treffer riete
    dann zur falschen Namensform."""
    monkeypatch.setattr(mr, "ROOT", _mutantenbaum(tmp_path, {"x_f__mutmut_1": None}))
    assert mr.main(["--ergebnisse", "--mutate", "prozesscode.beispiel"]) == 1
    ausgabe = capsys.readouterr().out
    assert ausgabe.startswith("✗ Kein Ergebnis für prozesscode.beispiel")
    assert "--frisch" in ausgabe
    assert "__mutmut_" not in ausgabe


@pytest.mark.parametrize("dazu", ["--ratchet", "--frisch"])
def test_ergebnisse_laesst_sich_nicht_mit_einem_lauf_kombinieren(dazu, capsys):
    """Ohne Lauf hält keine Klinke und räumt kein Baum – still übergangen läse sich das
    Verdikt, als wäre beides geschehen."""
    with pytest.raises(SystemExit) as abbruch:
        mr.main(["--ergebnisse", dazu])
    assert abbruch.value.code == 2
    assert f"--ergebnisse startet keinen Lauf – {dazu} entfällt" in capsys.readouterr().err


def test_ein_zweites_mutate_bricht_ab_statt_das_erste_still_zu_ersetzen(capsys):
    """argparse ließ das letzte gewinnen: `--mutate a --mutate b --ratchet` maß nur b und
    meldete „Sperrklinke gehalten" – für a war nie gemessen worden."""
    with pytest.raises(SystemExit) as abbruch:
        mr.main(["--mutate", "prozesscode.a", "--mutate", "prozesscode.b", "--ratchet"])
    assert abbruch.value.code == 2
    assert ("--mutate nimmt einen Namensraum je Aufruf – für prozesscode.a und prozesscode.b "
            "je einen eigenen Aufruf") in capsys.readouterr().err


# --- Aufrufpfad: vollständige Ausgabe ----------------------------------------
_HINWEIS_BEFUND = (
    "  „überlebt\" heißt: die Änderung an dieser Stelle bricht keinen Test – die Lücke "
    "liegt im Test.\n"
    "  „ohne deckenden Test\" heißt: kein Test berührt die Stelle überhaupt.\n"
    "  Eine Stelle ansehen: python3 -m prozesscode.mutmut-run --show <name>\n"
    "  Liegt sie in einem Meldungstext: als Modulkonstante auslagern (dort mutiert mutmut "
    "nicht) oder eigene Anweisung mit `# pragma: no mutate – <Grund>` am Ende (mitten "
    "in einem mehrzeiligen Ausdruck liest mutmut es nicht)."
)
_HINT = "   (vollständiger Output: --verbose)"


def _lauf_mit(monkeypatch, tmp_path, ergebnisse, *argv,
              lauf=None, quelle=None, ausnahmen=None):
    """Startet `main` gegen einen ersetzten mutmut-Prozess und feste Ergebnisse.

    `quelle` wird als `prozesscode/a.py` unter einem eigenen ROOT abgelegt – dort zählt
    `pragma_zeilen` die Ausnahmen. Rückgabe: (Exit-Code, Ausschnitte an `lies_ergebnisse`).
    """
    binaer = tmp_path / "mutmut"
    binaer.touch()
    monkeypatch.setattr(mr, "MUTMUT", binaer)
    monkeypatch.setattr(mr, "ROOT", tmp_path)
    if quelle is not None:
        (tmp_path / "prozesscode").mkdir()
        (tmp_path / "prozesscode" / "a.py").write_text(quelle, encoding="utf-8")
    lauf = lauf or subprocess.CompletedProcess([], 0, stdout="", stderr="")
    monkeypatch.setattr(mr, "_laufe", lambda *a, **_: lauf)
    ausschnitte = []

    def fake_lies(ausschnitt):
        ausschnitte.append(ausschnitt)
        return ergebnisse

    monkeypatch.setattr(mr, "lies_ergebnisse", fake_lies)
    monkeypatch.setattr(mr, "UNTER_MUTMUT_UEBERSPRUNGEN", ausnahmen or {})
    return mr.main(list(argv)), ausschnitte


@pytest.mark.aufrufpfad("mutmut-run")
def test_befund_im_ausschnitt_vollstaendige_ausgabe(tmp_path, monkeypatch, capsys):
    """Das ganze Verdikt über `main`: Liste, Erklärung, Zählung, Pragma, Ausschnitt,
    Ausnahmen – und der Ausschnitt geht an `lies_ergebnisse` weiter (sonst meldete ein Lauf
    auf Modul B die Überlebenden von Modul A mit)."""
    ergebnisse = [("prozesscode.a.x_f__mutmut_1", "survived"),
                  ("prozesscode.a.x_f__mutmut_2", "killed"),
                  ("prozesscode.a.x_f__mutmut_3", "no tests"),
                  ("prozesscode.a.x_f__mutmut_4", "timeout")]
    code, ausschnitte = _lauf_mit(
        monkeypatch, tmp_path, ergebnisse, "--mutate", "prozesscode.a",
        quelle="X = 1  # pragma: no mutate – Text\n",
        ausnahmen={"tests/x.py::test_a": "Grund"})
    assert code == 1
    assert ausschnitte == ["prozesscode.a"]
    assert capsys.readouterr().out == (
        "  survived    prozesscode.a.x_f__mutmut_1\n"
        "  no tests    prozesscode.a.x_f__mutmut_3\n"
        "  timeout     prozesscode.a.x_f__mutmut_4\n"
        f"{_HINWEIS_BEFUND}\n"
        "\n"
        "✗ mutmut: 4 Mutanten bewertet, 1 Zeile per Pragma ausgenommen, 1 überlebt, "
        "1 ohne deckenden Test\n"
        "  (Ausschnitt: prozesscode.a)\n"
        "  (1 Test(e) unter mutmut übersprungen – Begründungen in "
        "prozesscode/_mutmut_ausnahmen.py)\n"
        f"{_HINT}\n")


@pytest.mark.aufrufpfad("mutmut-run")
def test_gruener_volllauf_vollstaendige_ausgabe(tmp_path, monkeypatch, capsys):
    """Ohne `--mutate` kein Ausschnitt-Filter; Timeouts sind genannt, aber kein Befund."""
    ergebnisse = [("prozesscode.a.x_f__mutmut_1", "killed"),
                  ("prozesscode.a.x_f__mutmut_2", "timeout"),
                  ("prozesscode.a.x_f__mutmut_3", "not checked")]
    code, ausschnitte = _lauf_mit(
        monkeypatch, tmp_path, ergebnisse,
        quelle="X = 1  # pragma: no mutate\nY = 2  # pragma: no mutate\n")
    assert code == 0
    assert ausschnitte == [None]
    assert capsys.readouterr().out == (
        "  timeout     prozesscode.a.x_f__mutmut_2\n"
        "\n"
        "✓ mutmut: 2 Mutanten bewertet, 1 offen (weiterer Lauf nötig), 2 Zeilen per Pragma "
        "ausgenommen, keiner überlebt (1 ohne Aussage: timeout/suspicious)\n"
        f"{_HINT}\n")


@pytest.mark.aufrufpfad("mutmut-run")
def test_verbose_gibt_die_rohausgabe_aus(tmp_path, monkeypatch, capsys):
    lauf = subprocess.CompletedProcess([], 0, stdout="Running mutation testing\n",
                                       stderr="done\n")
    code, _ = _lauf_mit(monkeypatch, tmp_path, [("prozesscode.a.x_f__mutmut_1", "killed")],
                        "--verbose", lauf=lauf)
    assert code == 0
    assert capsys.readouterr().out == (
        "Running mutation testing\ndone\n✓ mutmut: 1 Mutant bewertet, keiner überlebt\n")


@pytest.mark.aufrufpfad("mutmut-run")
def test_abbruch_ohne_ausgabe_vollstaendige_meldung(tmp_path, monkeypatch, capsys):
    lauf = subprocess.CompletedProcess([], 2, stdout="", stderr="")
    code, ausschnitte = _lauf_mit(monkeypatch, tmp_path, [], lauf=lauf)
    assert code == 1
    assert ausschnitte == []  # alte Ergebnisse im Baum werden gar nicht erst gelesen
    assert capsys.readouterr().out == (
        "✗ mutmut ist abgebrochen (Exit 2): keine Ausgabe\n"
        "  Kein Ergebnis dieses Laufs – die Ursache steht davor: --verbose.\n"
        "  Häufig ein Fehler im Testcode, der nur im Mutantenbaum auftritt (Import, Pfad).\n"
        "  Nennt sie eine Datei, die es im Repo nicht mehr gibt: --frisch (s. raeume_baum).\n"
        f"{_HINT}\n")


# Schluss einer echten Ausgabe von mutmut 3.8.x (S155), Filter auf ein Modul ohne Funktion
# (prozesscode._mutmut_ausnahmen enthält nur eine Tabelle).
_FILTER_LEER = """\
    assert filtered_mutants, f"Filtered for specific mutants, but nothing matches\\n\\nFilter: {mutant_names}"
           ^^^^^^^^^^^^^^^^
AssertionError: Filtered for specific mutants, but nothing matches

Filter: ('prozesscode.a.*',)
"""


@pytest.mark.aufrufpfad("mutmut-run")
def test_modul_ohne_funktion_ist_nichts_zu_pruefen_statt_abbruch(tmp_path, monkeypatch, capsys):
    """S155: Die Abbruch-Meldung schickte auf die Suche nach einem Testfehler, den es nicht gab –
    das Modul hatte schlicht keine mutierbare Funktion."""
    # Given – das Modul existiert, mutmut findet nichts darin
    lauf = subprocess.CompletedProcess([], 1, stdout="", stderr=_FILTER_LEER)
    # When
    code, ausschnitte = _lauf_mit(monkeypatch, tmp_path, [], "--mutate", "prozesscode.a",
                                  "--ratchet", lauf=lauf, quelle="TABELLE = {}\n")
    # Then
    assert code == 0
    assert ausschnitte == []
    assert capsys.readouterr().out == (
        mr._KEINE_MUTANTEN.format(namensraum="prozesscode.a") + "\n" + _HINT + "\n")


@pytest.mark.aufrufpfad("mutmut-run")
def test_filter_auf_ein_fehlendes_modul_bleibt_ein_fehler(tmp_path, monkeypatch, capsys):
    """Gegenprobe: Dieselbe mutmut-Ausgabe bei einem vertippten Namen darf nicht grün werden."""
    lauf = subprocess.CompletedProcess([], 1, stdout="", stderr=_FILTER_LEER)
    code, _ = _lauf_mit(monkeypatch, tmp_path, [], "--mutate", "prozesscode.vertippt",
                        lauf=lauf, quelle="TABELLE = {}\n")
    assert code == 1
    assert capsys.readouterr().out == (
        mr._FILTER_TRIFFT_NICHTS.format(namensraum="prozesscode.vertippt") + "\n" + _HINT + "\n")


@pytest.mark.aufrufpfad("mutmut-run")
def test_modul_ohne_funktion_mit_verbose_zeigt_die_echte_ausgabe(tmp_path, monkeypatch, capsys):
    lauf = subprocess.CompletedProcess([], 1, stdout="", stderr=_FILTER_LEER)
    _lauf_mit(monkeypatch, tmp_path, [], "--mutate", "prozesscode.a", "--verbose",
              lauf=lauf, quelle="TABELLE = {}\n")
    assert capsys.readouterr().out == (
        _FILTER_LEER.rstrip() + "\n" + mr._KEINE_MUTANTEN.format(namensraum="prozesscode.a") + "\n")


@pytest.mark.aufrufpfad("mutmut-run")
def test_dieselbe_ausgabe_ohne_filter_ist_ein_gewoehnlicher_abbruch(tmp_path, monkeypatch, capsys):
    lauf = subprocess.CompletedProcess([], 1, stdout="", stderr=_FILTER_LEER)
    code, _ = _lauf_mit(monkeypatch, tmp_path, [], lauf=lauf, quelle="TABELLE = {}\n")
    assert code == 1
    assert capsys.readouterr().out.startswith("✗ mutmut ist abgebrochen (Exit 1)")


@pytest.mark.aufrufpfad("mutmut-run")
def test_abbruch_mit_verbose_zeigt_die_echte_ausgabe(tmp_path, monkeypatch, capsys):
    lauf = subprocess.CompletedProcess([], 1, stdout=_ABBRUCH_SAMMELN, stderr="")
    code, _ = _lauf_mit(monkeypatch, tmp_path, [], "--verbose", lauf=lauf)
    assert code == 1
    verdikt = mr._ABBRUCH.format(code=1, zeile="Failed to collect list of tests")
    assert capsys.readouterr().out == _ABBRUCH_SAMMELN.rstrip() + "\n" + verdikt + "\n"


@pytest.mark.aufrufpfad("mutmut-run")
def test_show_reicht_ausgabe_und_exit_code_unveraendert_durch(tmp_path, monkeypatch, capsys):
    """Auch stderr und ein Fehler-Exit kommen an – ohne angehängten Zeilenumbruch."""
    binaer = tmp_path / "mutmut"
    binaer.touch()
    monkeypatch.setattr(mr, "MUTMUT", binaer)
    monkeypatch.setattr(mr, "_laufe", lambda *argv: subprocess.CompletedProcess(
        argv, 1, stdout="- alt\n+ neu\n", stderr="Fehler"))
    assert mr.main(["--show", "prozesscode.anchors.x_f__mutmut_3"]) == 1
    assert capsys.readouterr().out == "- alt\n+ neu\nFehler"


@pytest.mark.aufrufpfad("mutmut-run")
def test_ohne_venv_nennt_es_den_weg_zur_umgebung(tmp_path, monkeypatch, capsys):
    fehlt = tmp_path / "fehlt"
    monkeypatch.setattr(mr, "MUTMUT", fehlt)
    monkeypatch.setattr(mr, "_laufe", lambda *a: pytest.fail("ohne venv kein Lauf"))
    assert mr.main([]) == 2
    assert capsys.readouterr().out == (
        f"✗ Werkzeug-Umgebung fehlt ({fehlt}).\n"
        "  Herstellen:\n"
        "    python3 -m venv .venv\n"
        "    .venv/bin/pip install -r requirements-dev.txt\n")


@pytest.mark.aufrufpfad("mutmut-run")
def test_frisch_raeumt_den_baum_ueber_main(tmp_path, monkeypatch):
    (tmp_path / "mutants").mkdir()
    code, _ = _lauf_mit(monkeypatch, tmp_path, [("prozesscode.a.x_f__mutmut_1", "killed")],
                        "--frisch")
    assert code == 0
    assert not (tmp_path / "mutants").exists()


def test_ohne_frisch_bleibt_der_baum(tmp_path, monkeypatch):
    (tmp_path / "mutants").mkdir()
    _lauf_mit(monkeypatch, tmp_path, [("prozesscode.a.x_f__mutmut_1", "killed")])
    assert (tmp_path / "mutants").exists()


def test_der_mutmut_prozess_laeuft_im_repo_mit_zeitdeckel_und_ohne_dumps(monkeypatch):
    """Ohne `cwd` fände mutmut seine `setup.cfg` nicht, ohne `timeout` hinge ein Volllauf
    beliebig lange. Das Core-Limit lässt sich im Mutantenbaum nicht am Kind prüfen: mutmut
    setzt es dort schon für den Testprozess, das Kind erbt es auch ohne `preexec_fn`."""
    aufrufe = []

    class Prozess:
        args, returncode, pid = ["mutmut"], 0, 1

        def communicate(self, timeout=None):
            return "aus", "err"

    monkeypatch.setattr(mr.subprocess, "Popen",
                        lambda cmd, **kw: aufrufe.append((cmd, kw)) or Prozess())
    lauf = mr._laufe("show", "x")
    assert (lauf.args, lauf.returncode, lauf.stdout, lauf.stderr, lauf.speicher) == (
        ["mutmut"], 0, "aus", "err", None)
    assert aufrufe == [([str(mr.MUTMUT), "show", "x"], {
        "cwd": mr.ROOT, "stdout": subprocess.PIPE, "stderr": subprocess.PIPE, "text": True,
        "preexec_fn": mr._ohne_core_dump})]


def test_ein_lauf_ueber_dem_zeitdeckel_wird_beendet(monkeypatch):
    """Ohne Deckel hinge ein Volllauf beliebig lange."""
    beendet = []

    class Haengt:
        args, returncode, pid = ["mutmut"], None, 1

        def communicate(self, timeout=None):
            if beendet:
                return "", ""
            raise subprocess.TimeoutExpired("mutmut", timeout)

        def kill(self):
            beendet.append(True)

    monkeypatch.setattr(mr.subprocess, "Popen", lambda cmd, **kw: Haengt())
    monkeypatch.setattr(mr, "TIMEOUT_S", 0)
    with pytest.raises(subprocess.TimeoutExpired):
        mr._laufe("run")
    assert beendet == [True]


def test_das_core_limit_wird_auf_eins_gesetzt_und_das_harte_bleibt(monkeypatch):
    """0 genügt nicht: Bei einem Pipe-Ziel in `core_pattern` wirkt erst 1 (core(5))."""
    gesetzt = []
    monkeypatch.setattr(mr.resource, "getrlimit",
                        lambda art: (0, 4711) if art == mr.resource.RLIMIT_CORE else None)
    monkeypatch.setattr(mr.resource, "setrlimit", lambda art, wert: gesetzt.append((art, wert)))
    mr._ohne_core_dump()
    assert gesetzt == [(mr.resource.RLIMIT_CORE, (1, 4711))]


# --- Timeouts und Verdächtige ------------------------------------------------
def test_timeouts_gelten_nicht_als_ueberlebende():
    """Ein Timeout sagt nichts über die Testgüte – meist ist es eine Endlosschleife, die
    der Mutant erzeugt hat. Als „überlebt" gezählt wäre es ein Fehlbefund."""
    verdikt, details = mr.baue_verdikt([("a.x__mutmut_1", "timeout"),
                                        ("b.y__mutmut_2", "killed")])
    assert verdikt.startswith("✓")
    assert any("timeout" in z for z in details)
