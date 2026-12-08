"""Tests für die Identität eines Mutanten über Läufe hinweg – `mutations_schluessel`.

Die Sperrklinke hält die überlebenden Mutanten selbst fest, nicht ihre Zahl: Sonst bleibt ein
Tausch unsichtbar – ein neuer Überlebender neben einem jetzt getöteten. Der Mutantenname taugt
dafür nicht, denn mutmut nummeriert in Fundreihenfolge je Funktion; eine Zeile mehr am
Funktionsanfang verschiebt jede Nummer dahinter. Wiedererkannt wird deshalb die Mutation.

Die Fixtures sind der Form nachgebaut, in der mutmut 3.9 die Modulkopie unter `mutants/`
schreibt (Trampolin, `…__mutmut_orig`, `…__mutmut_<n>`), damit jeder Test genau seine
Mutation variiert. Gegen eine echte Kopie – mit Klassenmethoden, wie mutmut sie benennt –
läuft `test_eine_echte_modulkopie_liefert_jeden_schluessel`.
"""
import hashlib
import re
from importlib import import_module
from pathlib import Path

mr = import_module("prozesscode.mutmut-run")

_KOPF = '''\
mutants_x__als_code__mutmut: MutantDict = {}  # type: ignore # mutmut generated


@_mutmut_mutated(mutants_x__als_code__mutmut)
def _als_code(text: str) -> str:
    zaeune = re.findall(r"`+", text)
    if not zaeune:
        return f"`{text}`"
    return zaeune

'''


def _funktion(name: str, erste: str, *, davor: str = "", vorgabe: str = "") -> str:
    return (f'def {name}(text: str{vorgabe}) -> str:\n'
            f'    """Inline-Code."""\n'
            f'{davor}'
            f'    zaeune = {erste}\n'
            f'    if not zaeune:\n'
            f'        return f"`{{text}}`"\n'
            f'    return zaeune\n\n')


def _baum(tmp_path, monkeypatch, *funktionen: str, modul="prozesscode/a"):
    pfad = tmp_path / "mutants" / f"{modul}.py"
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(_KOPF + "\n".join(funktionen), encoding="utf-8")
    monkeypatch.setattr(mr, "ROOT", tmp_path)


_ORIG = 're.findall(r"`+", text)'
_M = "prozesscode.a.x__als_code__mutmut_"
_ECHTE_KOPIE = Path(__file__).parent / "fixtures" / "mutmut_kopie_cli.txt"


def test_eine_echte_modulkopie_liefert_jeden_schluessel(tmp_path, monkeypatch):
    """`mutants/prozesscode/_cli.py`, wie mutmut 3.9 sie schrieb: Methoden heißen
    `xǁKlasseǁmethode__mutmut_<n>` und stehen eingerückt in der Klasse. Ein Formatwechsel
    nach einem mutmut-Update fällt hier auf, nicht erst als „nicht lesbar" im Betrieb."""
    _baum(tmp_path, monkeypatch, _ECHTE_KOPIE.read_text(encoding="utf-8"), modul="prozesscode/_cli")
    namen = [f"prozesscode._cli.{n}" for n in re.findall(r"def (\S+__mutmut_\d+)\(",
                                                          _ECHTE_KOPIE.read_text(encoding="utf-8"))]
    schluessel = mr.mutations_schluessel("prozesscode._cli", namen)
    assert len(namen) == 43 and len(set(schluessel.values())) == 43
    erste = "-if option_string is not None:\n+if option_string is None:"
    assert schluessel["prozesscode._cli.xǁ_EinmalWertǁ__call____mutmut_1"] == \
        hashlib.sha256(erste.encode()).hexdigest()[:12]


def test_verschiedene_mutationen_haben_verschiedene_schluessel(tmp_path, monkeypatch):
    _baum(tmp_path, monkeypatch,
          _funktion("x__als_code__mutmut_orig", _ORIG),
          _funktion("x__als_code__mutmut_1", "None"),
          _funktion("x__als_code__mutmut_2", 're.findall(None, text)'),
          _funktion("x__als_code__mutmut_3", 're.findall(r"`+", None)'))
    schluessel = mr.mutations_schluessel("prozesscode.a", [_M + "1", _M + "2", _M + "3"])
    assert len(set(schluessel.values())) == 3
    assert all(len(s) == 12 for s in schluessel.values())


def test_derselbe_mutant_unter_anderer_nummer_und_lage_behaelt_den_schluessel(
        tmp_path, monkeypatch):
    """Der Fall, für den es den Schlüssel gibt: Eine Zeile am Funktionsanfang verschiebt den
    Mutanten im Text und – weil davor ein neuer entsteht – in der Nummer."""
    mutiert = 're.findall(r"`+", None)'
    _baum(tmp_path, monkeypatch,
          _funktion("x__als_code__mutmut_orig", _ORIG),
          _funktion("x__als_code__mutmut_3", mutiert))
    vorher = mr.mutations_schluessel("prozesscode.a", [_M + "3"])[_M + "3"]

    neu_davor = "    text = text.strip()\n"
    _baum(tmp_path, monkeypatch,
          _funktion("x__als_code__mutmut_orig", _ORIG, davor=neu_davor),
          _funktion("x__als_code__mutmut_4", mutiert, davor=neu_davor))
    assert mr.mutations_schluessel("prozesscode.a", [_M + "4"]) == {_M + "4": vorher}


def test_geaenderte_mutierte_zeile_ist_ein_neuer_mutant(tmp_path, monkeypatch):
    """GEGENPROBE: Ändert sich die Zeile selbst, ist es neuer Code – der Schlüssel muss sich
    ändern, sonst deckte ein alter Überlebender einen neuen an derselben Stelle."""
    _baum(tmp_path, monkeypatch,
          _funktion("x__als_code__mutmut_orig", _ORIG),
          _funktion("x__als_code__mutmut_1", "None"))
    vorher = mr.mutations_schluessel("prozesscode.a", [_M + "1"])
    _baum(tmp_path, monkeypatch,
          _funktion("x__als_code__mutmut_orig", 're.findall(r"`{1,}", text)'),
          _funktion("x__als_code__mutmut_1", "None"))
    assert mr.mutations_schluessel("prozesscode.a", [_M + "1"]) != vorher


def test_eine_mutation_im_vorgabewert_hat_einen_eigenen_schluessel(tmp_path, monkeypatch):
    """Der Rumpf ist gleich, nur die `def`-Zeile unterscheidet sich – ohne sie fielen alle
    solchen Mutanten eines Moduls auf denselben leeren Schlüssel."""
    _baum(tmp_path, monkeypatch,
          _funktion("x__als_code__mutmut_orig", _ORIG, vorgabe=" = 'a'"),
          _funktion("x__als_code__mutmut_1", _ORIG, vorgabe=" = 'XXaXX'"),
          _funktion("x__als_code__mutmut_2", _ORIG, vorgabe=" = None"),
          _funktion("x__als_code__mutmut_3", "None", vorgabe=" = 'a'"))
    schluessel = mr.mutations_schluessel("prozesscode.a", [_M + "1", _M + "2", _M + "3"])
    assert len(set(schluessel.values())) == 3


def test_ohne_modulkopie_kein_schluessel(tmp_path, monkeypatch):
    monkeypatch.setattr(mr, "ROOT", tmp_path)
    assert mr.mutations_schluessel("prozesscode.a", [_M + "1"]) is None


def test_ohne_die_funktion_des_mutanten_kein_schluessel(tmp_path, monkeypatch):
    """Eine Modulkopie, die zum Ergebnis nicht passt, liefert keinen halben Schlüsselsatz."""
    _baum(tmp_path, monkeypatch,
          _funktion("x__als_code__mutmut_orig", _ORIG),
          _funktion("x__als_code__mutmut_1", "None"))
    assert mr.mutations_schluessel("prozesscode.a", [_M + "1", _M + "2"]) is None


def test_ohne_das_original_kein_schluessel(tmp_path, monkeypatch):
    _baum(tmp_path, monkeypatch, _funktion("x__als_code__mutmut_1", "None"))
    assert mr.mutations_schluessel("prozesscode.a", [_M + "1"]) is None


def test_unlesbare_modulkopie_kein_schluessel(tmp_path, monkeypatch):
    _baum(tmp_path, monkeypatch, "def kaputt(:\n")
    assert mr.mutations_schluessel("prozesscode.a", [_M + "1"]) is None


def test_ein_modul_mit_bindestrich_liegt_unter_seinem_dateinamen(tmp_path, monkeypatch):
    _baum(tmp_path, monkeypatch,
          _funktion("x__als_code__mutmut_orig", _ORIG),
          _funktion("x__als_code__mutmut_1", "None"), modul="prozesscode/hooks/check-x")
    name = "prozesscode.hooks.check-x.x__als_code__mutmut_1"
    assert set(mr.mutations_schluessel("prozesscode.hooks.check-x", [name])) == {name}


def test_die_mutation_nennt_entfernte_und_eingefuegte_zeile_ohne_einrueckung():
    assert mr._mutation(["def ():", "    a = 1", "    b = 2"],
                        ["def ():", "    a = 1", "        b = 3"]) == "-b = 2\n+b = 3"


def test_die_mutation_nennt_auch_eine_geaenderte_kopfzeile_vollstaendig():
    """Die Kopfzeile ist nicht eingerückt – ein Zeichen zu viel abgeschnitten fiele nur dort auf."""
    assert mr._mutation(["(a=1):", "    pass"], ["(a=2):", "    pass"]) == "-(a=1):\n+(a=2):"


# --- Befunde je Modul --------------------------------------------------------
def test_befunde_je_modul_nur_offene_befunde_sortiert_nach_schluessel(tmp_path, monkeypatch):
    _baum(tmp_path, monkeypatch,
          _funktion("x__als_code__mutmut_orig", _ORIG),
          _funktion("x__als_code__mutmut_1", "None"),
          _funktion("x__als_code__mutmut_2", 're.findall(None, text)'),
          _funktion("x__als_code__mutmut_3", 're.findall(r"`+", None)'))
    schluessel = mr.mutations_schluessel("prozesscode.a", [_M + "2", _M + "3"])
    befunde = mr.befunde_je_modul([(_M + "1", "killed"), (_M + "2", "survived"),
                                   (_M + "3", "no tests"), (_M + "4", "timeout")])
    assert befunde == {"prozesscode.a": sorted((s, n) for n, s in schluessel.items())}


def test_modul_ohne_befund_fehlt_unlesbares_ist_none(tmp_path, monkeypatch):
    """`[]` hieße „keiner überlebt" – für ein Modul, dessen Kopie fehlt, wäre das erfunden."""
    monkeypatch.setattr(mr, "ROOT", tmp_path)
    befunde = mr.befunde_je_modul([("prozesscode.a.x_f__mutmut_1", "killed"),
                                   ("prozesscode.b.x_g__mutmut_1", "survived")])
    assert befunde == {"prozesscode.b": None}
