#!/usr/bin/env python3
"""
Mutationstest des Prozess-Codes (mutmut) – mit Verdikt statt Rohausgabe.

Verwendung:
  python3 -m prozesscode.mutmut-run --mutate prozesscode.hooks.check-td-capture
  python3 -m prozesscode.mutmut-run --mutate prozesscode.anchors.pruefe
  python3 -m prozesscode.mutmut-run                 # alles (Stunden – siehe unten)
  python3 -m prozesscode.mutmut-run --verbose
  python3 -m prozesscode.mutmut-run --ergebnisse --mutate prozesscode.anchors  # kein Lauf

`--mutate` nimmt einen Mutanten-Namensraum, keinen Dateipfad: mutmut adressiert Mutanten
über den **Modulpfad** (`prozesscode.hooks.check-td-capture.x_pruefe__mutmut_3`). Genau
deshalb liegt der Prozess-Code seit S129 in einem Paket – unter `.claude/` war er für
mutmut unerreichbar, weil `.claude` wegen des führenden Punkts kein gültiger Paketname ist.

**Der Volllauf ist kein Gate** (siehe `coding-guideline-python.md`, „Was nicht gilt"): Er
mutiert 15.000 Zeilen gegen eine 1.000er-Suite; das ist eine Sichtung für die Retro oder für
eine gezielte Frage an ein Modul. Gate ist nur die Sperrklinke je geändertem Modul (unten).

**`--ratchet` – die Sperrklinke.** Ein einzelner Lauf sagt, dass 34 Mutanten überleben,
aber nicht, ob es dieselben sind wie beim letzten Mal. `--ratchet` hält je Modul die
überlebenden Mutanten selbst in `mutation-baseline.json` fest und meldet jeden, der dort nicht
steht, als `✗`: **Kein Mutant darf neu überleben** – auch nicht im Tausch gegen einen, der jetzt
getötet wird, und in einem neuen Modul überlebt keiner. Neuer Code wird damit vollständig
getötet; die Altlast bleibt stehen, bis jemand sie abbaut, und wächst nicht. Wiedererkannt wird
ein Mutant an seiner Mutation (entfernte und eingefügte Zeile), nicht an seiner Nummer – die
verschiebt sich, sobald sich davor etwas in der Funktion ändert (s. `mutations_schluessel`).

**Pflicht vor jedem Commit**, der ein Modul des Prozess-Codes ändert (Skill `committing`),
aber kein Hook je Edit; Grund und Laufzeiten in `docs/process/dev-workflow.md#DEV-python-werkzeuge`.

**Was die Statusarten bedeuten** – die Unterscheidung trägt die ganze Aussage:
  survived   Der Mutant lief, alle Tests blieben grün. Eine Lücke im Test, nicht im Code.
  no tests   Kein Test berührt die Stelle. Eine Lücke in der Abdeckung.
  timeout    Der Mutant erzeugte eine Endlosschleife o.ä. – oder die Tests liefen länger als
             mutmut schätzte (Grenze: `timeout_constant` in setup.cfg). Sagt nichts über die
             Testgüte; häufen sich Timeouts bei grünen Mutanten, ist die Grenze zu knapp.
  suspicious Lief ungewöhnlich lange, ohne zu scheitern. Wie timeout: kein Befund.
"""
import argparse
import ast
import difflib
import hashlib
import json
import resource
import shutil
import subprocess
import sys
import time
import tokenize
from collections import Counter
from pathlib import Path

from ._cli import Parser
from ._mutmut_ausnahmen import UNTER_MUTMUT_UEBERSPRUNGEN
from ._wrapper_output import emit

ROOT = Path(__file__).resolve().parent.parent
MUTMUT = ROOT / ".venv" / "bin" / "mutmut"

# Die festgehaltenen Stände der Sperrklinke. Getrackt, weil der Vergleich über Sessions
# hinweg tragen muss – eine Baseline im gitignorierten `mutants/` wäre nach jedem
# `--frisch` weg und die Klinke damit stumm.
BASELINE = Path(__file__).resolve().parent / "mutation-baseline.json"

# Hochzählen, sobald der Wrapper anders wertet, welche Mutanten zählen – wie ein mutmut-Update
# ändert das den Nenner, und die Klinke muss neu ansetzen statt zu vergleichen (s. `ratchet`).
# Stand 2: jeder Mutant zählt; Ausnahmen stehen im Code (Modulkonstante, Pragma).
# Stand 3: SIGXCPU (-24) ist ein Timeout wie bei mutmut 3.8, kein getöteter Mutant.
WERTUNG_STAND = 3

# Ein Volllauf kann Stunden dauern; der Deckel ist eine Reißleine, keine Erwartung.
TIMEOUT_S = 4 * 60 * 60

# Speicher eines Laufs. Ohne Vorgabe startet mutmut je CPU-Kern einen Worker – hier 20,
# jeder mit 1–3 GB RAM und Swap. Am 18.11.2026 lief so der Speicher der WSL-VM voll; der OOM-Kill
# traf die cgroup, in der auch claude läuft, und systemd beendete daraufhin die ganze Distro.
# Deshalb wenige Worker und eine eigene Gruppe mit fester Grenze: Ein OOM beendet dann nur den
# Lauf (OOMPolicy=stop der Gruppe), nicht die Sitzung. Die Werte stammen aus der Analyse des
# Vorfalls; die .wslconfig (22 GB RAM, 16 GB Swap) weiter zu erhöhen half schon im Juli nicht.
WORKER = 4
SPEICHERGRENZE = ("systemd-run", "--user", "--scope", "--quiet",
                  "-p", "MemoryHigh=10G", "-p", "MemoryMax=12G", "-p", "MemorySwapMax=4G")

# Ob ein Lauf an MemoryHigh stößt, zeigt der Zähler von app.slice nicht – er zählt die
# Stryker-Gruppen mit (memory.events ist hierarchisch). Deshalb liest der Wrapper während des
# Laufs die Gruppe seines Kindes: Sie verschwindet mit dem Prozess, die letzte Abfrage zählt.
CGROUP_WURZEL = Path("/sys/fs/cgroup")
ABFRAGE_S = 5
SPEICHER = "\n  Speicher: Spitze {spitze:.1f} GB (gedrosselt ab 10G, beendet bei 12G), {gedrosselt}× gedrosselt"
GEBREMST = (" – der Lauf wurde gebremst. Läuft das öfter: WORKER senken oder klären, welcher "
            "Test so viel Speicher braucht.")

MAX_ZEILEN = 15
_ALLE_ZEIGEN = (" – alle ohne neuen Lauf: python3 -m prozesscode.mutmut-run --ergebnisse "
                "[--mutate …]")
_KEIN_ERGEBNIS = (
    "✗ Kein Ergebnis für {ausschnitt} im Mutantenbaum: Der letzte Lauf galt einem anderen "
    "Ausschnitt, und ein Lauf mit --frisch räumt die Ergebnisse aller übrigen – oder der "
    "Ausschnitt trifft nichts. Erst laufen lassen: python3 -m prozesscode.mutmut-run "
    "--mutate <namensraum>")
_HILFE_ERGEBNISSE = "Alle Befunde des letzten Laufs zeigen (ungedeckelt), kein Lauf"
_HILFE_RATCHET = "Kein Mutant darf neu überleben – Vergleich mit der Baseline (s. Modul-Docstring)"
_HILFE_FRISCH = "mutants/ vorher wegwerfen (nach gelöschten Dateien – s. raeume_baum)"
_LETZTER_STAND = ("\n  (Stand des letzten Laufs, kein neuer Lauf – nach einer Änderung an Code "
                  "oder Tests veraltet)")

# Exit-Code eines Mutantenlaufs → Status. Nachbau von `mutmut.stats.status_by_exit_code`,
# bewusst hier und nicht importiert: mutmut liegt im venv, die Werkzeuge laufen auch unter dem
# System-Python – und vor 3.8 fehlte in mutmuts Tabelle -9, `results` starb daran mitten in der
# Ausgabe. Der Nachbau altert mit der Version; ein Test hält ihn gegen die installierte Tabelle.
STATUS_JE_EXIT_CODE: dict[int | None, str] = {
    1: "killed", 3: "killed",
    0: "survived",
    5: "no tests", 33: "no tests",
    2: "check was interrupted by user",
    34: "skipped", 35: "suspicious",
    36: "timeout", 255: "timeout",
    -24: "timeout", 24: "timeout", 152: "timeout",   # SIGXCPU – Zeitlimit, kein Testbefund
    37: "caught by type check",
    # Hart beendet (Endlosschleife, Speicherfraß) – über die Tests sagt das nichts.
    -11: "segfault", -9: "segfault",
    None: "not checked",
}

# Ein Code, den auch dieser Nachbau nicht kennt. Er darf höchstens einen Mutanten
# unbewertbar machen, nie die Auswertung aller übrigen (genau das war der mutmut-Bug).
UNBEKANNT = "unbekannt"

# Mutanten außerhalb des gelaufenen Ausschnitts. Sie gehören in keinen Nenner – sie wurden
# nicht gemessen.
NICHT_BEWERTET = "not checked"

# Der Normalfall. Steht in keiner Liste: 130 grüne Zeilen wären reines Rauschen.
GETOETET = "killed"

# Ein Befund ist nur, was eine Lücke belegt. Timeout und suspicious sagen etwas über den
# Mutanten aus, nicht über die Tests – sie als „überlebt" zu zählen wäre ein Fehlbefund.
BEFUND = ("survived", "no tests")

_ABBRUCH = (
    "✗ mutmut ist abgebrochen (Exit {code}): {zeile}\n"
    "  Kein Ergebnis dieses Laufs – die Ursache steht davor: --verbose.\n"
    "  Häufig ein Fehler im Testcode, der nur im Mutantenbaum auftritt (Import, Pfad).\n"
    "  Nennt sie eine Datei, die es im Repo nicht mehr gibt: --frisch (s. raeume_baum)."
)
# mutmut bricht mit dieser Assertion ab, wenn der Filter keinen Mutanten trifft – bei einem Modul
# ohne Funktion genauso wie bei einem vertippten Namen. Unterschieden wird an der Datei (S155).
_NICHTS_GETROFFEN = "Filtered for specific mutants, but nothing matches"
_KEINE_MUTANTEN = (
    "○ Keine Mutanten in {namensraum} – das Modul enthält keine Funktion, die mutmut mutieren\n"
    "  könnte (etwa nur eine Tabelle). Nichts zu prüfen; die Sperrklinke ist damit erfüllt."
)
_FILTER_TRIFFT_NICHTS = (
    "✗ Der Filter trifft nichts: {namensraum} gibt es nicht als Modul – Namensraum vertippt?\n"
    "  Form: prozesscode.<modul> bzw. prozesscode.hooks.<name> (Datei ohne .py)."
)
_SPEICHER_VOLL = (
    "\n  SIGKILL: vermutlich die Speichergrenze der Gruppe (SPEICHERGRENZE, MemoryMax=12G).\n"
    "  Prüfen: dmesg | grep -E 'Out of memory|oom-kill'. Nicht die Grenze anheben, sondern\n"
    "  WORKER senken oder klären, warum ein Worker so viel Speicher braucht."
)
_FEHLT = (
    "✗ Werkzeug-Umgebung fehlt ({pfad}).\n"
    "  Herstellen:\n"
    "    python3 -m venv .venv\n"
    "    .venv/bin/pip install -r requirements-dev.txt"
)


def lies_ergebnisse(ausschnitt: str | None = None) -> list[tuple[str, str]]:
    """(Mutantenname, Status) aus den `.meta`-Dateien des Mutantenbaums.

    **Nicht** über `mutmut results`, obwohl das dieselbe Quelle liest: Ein Mutant mit
    Exit `-9` (SIGKILL) bringt jenen Befehl mit `KeyError: -9` zu Fall – und zwar MITTEN
    in der Ausgabe. Der Wrapper las daraufhin 86 statt 646 Mutanten und bildete daraus
    einen Score, ohne etwas zu merken. Direkt gelesen entfällt der Absturz, der Subprozess
    über 11.000 Zeilen ebenfalls.

    `ausschnitt` beschränkt auf einen Namensraum. Nötig, weil der Baum kumulativ ist: Er
    hält, was JE bewertet wurde – ohne den Filter meldete ein Lauf auf Modul B die
    Überlebenden des vorigen Laufs auf Modul A als frischen Befund mit.

    Fail-open je Datei: Eine unlesbare `.meta` kostet ihr Modul, nicht alle.
    """
    paare: list[tuple[str, str]] = []
    for pfad in sorted((ROOT / "mutants").rglob("*.py.meta")):
        try:
            daten = json.loads(pfad.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        for name, code in daten.get("exit_code_by_key", {}).items():
            paare.append((name, STATUS_JE_EXIT_CODE.get(code, UNBEKANNT)))

    if ausschnitt is None:
        return paare
    return [(name, status) for name, status in paare
            if name == ausschnitt or name.startswith(ausschnitt + ".")]


def _ist_mutantenname(ausschnitt: str) -> bool:
    """`…x_f__mutmut_3` benennt genau einen Mutanten, `prozesscode.anchors` einen Namensraum."""
    return "__mutmut_" in ausschnitt


def baue_verdikt(eintraege: list[tuple[str, str]], pragmas: int = 0,
                 grenze: int | None = MAX_ZEILEN) -> tuple[str, list[str] | None]:
    """Verdikt und Detailzeilen aus den Ergebnissen; `grenze=None` listet alle Befunde.

    Nenner ist die Zahl der tatsächlich BEWERTETEN Mutanten – `not checked` lag außerhalb
    des Ausschnitts und ist nicht gemessen worden.

    `pragmas` sind die per `# pragma: no mutate` ausgenommenen Zeilen. mutmut erzeugt dort
    keine Mutanten und zählt sie nirgends – ungenannt wüchse die Ausnahme unbemerkt.
    """
    bewertet = [(n, s) for n, s in eintraege if s != NICHT_BEWERTET]
    auffaellig = [(n, s) for n, s in bewertet if s != GETOETET]

    nach_status = Counter(s for _n, s in auffaellig)

    befunde = [(n, s) for n, s in auffaellig if s in BEFUND]
    umfang = f"{len(bewertet)} Mutant{'' if len(bewertet) == 1 else 'en'} bewertet"
    # Ein Lauf über ein großes Modul kommt nicht in einem Durchgang durch (gemessen: 242 von
    # 646 bei `check-bash-permission`). Ungenannt läse sich der Nenner wie das ganze Modul,
    # und der Score gälte für einen Ausschnitt, dessen Größe niemand kennt.
    offen = sum(1 for _n, s in eintraege if s == NICHT_BEWERTET)
    if offen:
        umfang += f", {offen} offen (weiterer Lauf nötig)"
    if pragmas:
        umfang += f", {pragmas} Zeile{'' if pragmas == 1 else 'n'} per Pragma ausgenommen"

    if not bewertet:
        # Keine Messung ist kein bestandener Lauf – „keiner überlebt" über eine leere Menge
        # wäre falsch-grün (S133: `--mutate …x_main` traf nichts).
        return (f"✗ mutmut: {umfang} – der Ausschnitt trifft keinen Mutanten. Die Namen haben "
                f"die Form `<paket>.<modul>.x_<funktion>__mutmut_<n>`; `--mutate` nimmt einen "
                f"Modul-Namensraum wie `prozesscode.anchors`."), None

    zeilen = [f"  {status:11s} {name}" for name, status in auffaellig][:grenze]
    if grenze is not None and len(auffaellig) > grenze:
        zeilen.append(f"  … und {len(auffaellig) - grenze} weitere{_ALLE_ZEIGEN}")

    if not befunde:
        offen = sum(n for k, n in nach_status.items() if k not in BEFUND)
        verdikt = f"✓ mutmut: {umfang}, keiner überlebt"
        if offen:
            verdikt += f" ({offen} ohne Aussage: timeout/suspicious)"
        return verdikt, zeilen or None

    teile = []
    if nach_status["survived"]:
        teile.append(f"{nach_status['survived']} überlebt")
    if nach_status["no tests"]:
        teile.append(f"{nach_status['no tests']} ohne deckenden Test")
    zeilen.append(
        "  „überlebt\" heißt: die Änderung an dieser Stelle bricht keinen Test – die Lücke "
        "liegt im Test.\n"
        "  „ohne deckenden Test\" heißt: kein Test berührt die Stelle überhaupt.\n"
        "  Eine Stelle ansehen: python3 -m prozesscode.mutmut-run --show <name>\n"
        "  Liegt sie in einem Meldungstext: als Modulkonstante auslagern (dort mutiert mutmut "
        "nicht) oder eigene Anweisung mit `# pragma: no mutate – <Grund>` am Ende (mitten "
        "in einem mehrzeiligen Ausdruck liest mutmut es nicht)."
    )
    return f"✗ mutmut: {umfang}, {', '.join(teile)}", zeilen


# --- Ausnahmen per Pragma ----------------------------------------------------

def pragma_zeilen(modul: str) -> int:
    """Zahl der `# pragma: no mutate`-Kommentare in der Quelle eines Moduls.

    Gezählt werden Kommentar-Token, nicht Textzeilen: mutmut liest das Pragma nur aus
    Kommentaren, ein String oder Docstring, der es erwähnt, nimmt nichts aus. Und nur außerhalb
    von Klammern – am Ende einer Anweisung oder auf eigener Zeile davor; mitten in einem
    mehrzeiligen Ausdruck übergeht mutmut den Kommentar.
    Fail-open: Eine fehlende oder unlesbare Quelle zählt null, statt den Lauf abzubrechen.
    """
    pfad = ROOT / (modul.replace(".", "/") + ".py")
    tiefe = anzahl = 0
    try:
        with pfad.open(encoding="utf-8") as quelle:
            for token in tokenize.generate_tokens(quelle.readline):
                if token.type == tokenize.OP and token.string in ("(", "[", "{"):
                    tiefe += 1
                elif token.type == tokenize.OP and token.string in (")", "]", "}"):
                    tiefe -= 1
                elif (token.type == tokenize.COMMENT and tiefe == 0
                      and "pragma:" in token.string and "no mutate" in token.string):
                    anzahl += 1
    except (OSError, SyntaxError, tokenize.TokenError):
        return 0
    return anzahl


# --- Sperrklinke -------------------------------------------------------------

def score(eintraege: list[tuple[str, str]]) -> tuple[int, int]:
    """(getötet, beurteilbar) – der Bruch, in dem die Testgüte eines Moduls gemessen wird.

    Beurteilbar sind getötete und überlebende Mutanten sowie die ohne deckenden Test:
    Bei allen dreien hat der Lauf etwas über die Tests erfahren. `timeout` und `suspicious`
    sagen etwas über den Mutanten aus, `not checked` gar nichts – beide stehen außerhalb
    des Bruchs, sonst verschöben sie den Score, ohne dass sich an den Tests etwas ändert.
    """
    beurteilbar = [s for _n, s in eintraege if s == GETOETET or s in BEFUND]
    return sum(1 for s in beurteilbar if s == GETOETET), len(beurteilbar)


def nach_modul(eintraege: list[tuple[str, str]]) -> dict[str, tuple[int, int]]:
    """{Modulpfad: (getötet, beurteilbar)} – die Baseline lebt je Modul, nicht je Lauf.

    Je Modul, weil mutmut dateigranular invalidiert: Eine geänderte Zeile wirft die
    Ergebnisse genau einer Datei weg, und genau deren Score ist danach neu zu vergleichen.
    """
    je_modul: dict[str, list[tuple[str, str]]] = {}
    for name, status in eintraege:
        je_modul.setdefault(name.rsplit(".", 1)[0], []).append((name, status))
    return {modul: score(paare) for modul, paare in je_modul.items()}


def offene_je_modul(eintraege: list[tuple[str, str]]) -> dict[str, int]:
    """{Modulpfad: Zahl der nicht bewerteten Mutanten} – der Nenner-Vorbehalt der Klinke.

    Je Modul und nicht je Lauf, aus demselben Grund wie `nach_modul`: Ein Teillauf in einem
    Modul darf die Aussage über ein anderes nicht entwerten.
    """
    je_modul: dict[str, int] = {}
    for name, status in eintraege:
        modul = name.rsplit(".", 1)[0]
        je_modul[modul] = je_modul.get(modul, 0) + (1 if status == NICHT_BEWERTET else 0)
    return je_modul


def _mutation(original: list[str], mutant: list[str]) -> str:
    """Entfernte und eingefügte Zeilen, ohne Einrückung – ohne Lage und ohne Nachbarzeilen."""
    return "\n".join(z[0] + z[2:].strip() for z in difflib.ndiff(original, mutant)
                     if z.startswith(("- ", "+ ")))


def mutations_schluessel(modul: str, namen: list[str]) -> dict[str, str] | None:
    """{Mutantenname: Schlüssel seiner Mutation} aus dem Mutantenbaum; `None`, wenn unlesbar.

    Der Name taugt nicht als Identität: mutmut nummeriert die Mutanten einer Funktion in
    Fundreihenfolge (`file_mutation.function_trampoline_arrangement`), eine Zeile mehr am
    Funktionsanfang verschiebt jede Nummer dahinter. Der Schlüssel ist deshalb die Mutation
    selbst – der Unterschied zwischen `…__mutmut_orig` und `…__mutmut_<n>`, die mutmut beide
    in die Kopie des Moduls unter `mutants/` schreibt. Er bleibt gleich, wenn Code davor oder
    daneben sich ändert, die Funktion umbenannt oder die Datei umformatiert wird; er ändert
    sich, sobald die mutierte Zeile selbst sich ändert – dann ist es neuer Code.

    Gleiche Mutationen an zwei Stellen eines Moduls ergeben denselben Schlüssel; die Klinke
    zählt deshalb je Schlüssel (`Counter`), nicht nur ob er vorkommt. Was bleibt: Wird an der
    einen Stelle getötet, während an der anderen dieselbe Mutation neu überlebt, sieht die
    Klinke keinen Tausch. Der Funktionsname im Schlüssel schlösse das, machte aber jedes
    Umbenennen und jedes Herausziehen einer Hilfsfunktion zum Fehlalarm über Altlast – und
    damit das Aufräumen teurer, das die Altlast abbaut. Gleiche Zeilen samt gleicher Mutation
    in zwei Funktionen, im selben Lauf gegenläufig, halte ich für den selteneren Fall (nicht
    gemessen).
    """
    pfad = ROOT / "mutants" / (modul.replace(".", "/") + ".py")
    try:
        quelle = pfad.read_bytes().decode()
        baum = ast.parse(quelle)
    except (OSError, SyntaxError, ValueError):
        return None
    zeilen = quelle.splitlines()
    # Ab der `def`-Zeile, ohne den Namen: Auch eine Mutation im Vorgabewert zählt.
    fassungen = {}
    for n in ast.walk(baum):
        if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef):
            # Der Name steht einmal in der Zeile: partition und rpartition liefern dasselbe, und
            # jede der beiden Formen bekäme die andere als nicht tötbaren Mutanten.
            kopf = zeilen[n.lineno - 1].partition(n.name)[2]  # pragma: no mutate – s. oben
            fassungen[n.name] = [kopf, *zeilen[n.lineno:n.end_lineno]]
    schluessel = {}
    for name in namen:
        kurz = name.rpartition(".")[2]
        original = fassungen.get(kurz.rpartition("_")[0] + "_orig")
        mutant = fassungen.get(kurz)
        if original is None or mutant is None:
            return None
        text = _mutation(original, mutant)
        schluessel[name] = hashlib.sha256(text.encode()).hexdigest()[:12]
    return schluessel


def befunde_je_modul(eintraege: list[tuple[str, str]]
                     ) -> dict[str, list[tuple[str, str]] | None]:
    """{Modul: [(Schlüssel, Name)] der offenen Befunde}; `None`, wo der Baum unlesbar ist.

    Ein Modul ohne Befund fehlt – `[]` und „nicht lesbar" sind verschiedene Aussagen.
    """
    namen: dict[str, list[str]] = {}
    for name, status in eintraege:
        if status in BEFUND:
            namen.setdefault(name.rsplit(".", 1)[0], []).append(name)
    befunde: dict[str, list[tuple[str, str]] | None] = {}
    for modul, liste in namen.items():
        schluessel = mutations_schluessel(modul, liste)
        befunde[modul] = (None if schluessel is None
                          else sorted((schluessel[n], n) for n in liste))
    return befunde


def _prozent(getoetet: int, beurteilbar: int) -> str:
    return f"{100 * getoetet / beurteilbar:.1f} %" if beurteilbar else "–"


def messung() -> str:
    """Kennung des Messinstruments: mutmut-Version und Stand des Textfilters.

    Die Version steht im Namen des `dist-info`-Ordners im venv – der Wrapper läuft unter dem
    System-Python, das mutmut nicht importieren kann. Fail-open: ohne Ordner `mutmut ?`.
    """
    venv_lib = MUTMUT.parent.parent / "lib"
    ordner = sorted(venv_lib.glob("python*/site-packages/mutmut-*.dist-info"))
    version = ordner[-1].name.removeprefix("mutmut-").removesuffix(".dist-info") if ordner else "?"
    return f"mutmut {version}, Wertung {WERTUNG_STAND}"


def _vergleiche(modul: str, gemessen: tuple[int, int], befunde: list[tuple[str, str]],
                vorher: dict | None, messung: str | None) -> tuple[list[str], bool, dict | None]:
    """Ein vollständig gelaufenes Modul gegen seinen Baseline-Eintrag.

    Rückgabe: (Meldezeilen, gerissen, fortzuschreibender Eintrag oder None).
    """
    getoetet, beurteilbar = gemessen
    jetzt = _prozent(getoetet, beurteilbar)
    eintrag = {"getoetet": getoetet, "beurteilbar": beurteilbar,
               "ueberlebend": sorted(s for s, _n in befunde),
               **({"messung": messung} if messung is not None else {})}

    if vorher is None:
        if not befunde:
            return [f"  {modul}: {jetzt} – neu aufgenommen"], False, eintrag
        return ([f"  {modul}: {jetzt} – neues Modul, {len(befunde)} Mutant(en) nicht getötet  "
                 f"NEU ÜBERLEBT", *(f"    {n}" for _s, n in befunde)], True, None)

    if messung is not None and vorher.get("messung") != messung:
        return ([f"  {modul}: {jetzt} – Baseline neu gesetzt (Messung "
                 f"{vorher.get('messung', 'ohne Kennung')} → {messung}), kein Vergleich"],
                False, eintrag)

    vorher_prozent = _prozent(vorher["getoetet"], vorher["beurteilbar"])
    if "ueberlebend" not in vorher:
        # Eintrag aus der Zeit, als nur gezählt wurde: Welcher Mutant neu ist, lässt sich
        # nicht sagen, nur ob es mehr geworden sind.
        vorher_offen = vorher["beurteilbar"] - vorher["getoetet"]
        if len(befunde) > vorher_offen:
            return ([f"  {modul}: {vorher_offen} → {len(befunde)} offene Befunde  NEU ÜBERLEBT "
                     f"(die Baseline kennt nur die Zahl, nicht welche – alle: --ergebnisse)"],
                    True, None)
        return ([f"  {modul}: {vorher_prozent} → {jetzt}  (Überlebende erstmals einzeln "
                 f"festgehalten)"], False, eintrag)

    neue = Counter(eintrag["ueberlebend"]) - Counter(vorher["ueberlebend"])
    if neue:
        return ([f"  {modul}: {vorher_prozent} → {jetzt}  NEU ÜBERLEBT: {neue.total()}",
                 *(f"    {n}" for s, n in befunde if s in neue)], True, None)
    if all(eintrag[k] == vorher[k] for k in ("getoetet", "beurteilbar", "ueberlebend")):
        return [f"  {modul}: {jetzt} – unverändert"], False, None
    return [f"  {modul}: {vorher_prozent} → {jetzt}  (Baseline nachgezogen)"], False, eintrag


def ratchet(gemessen: dict[str, tuple[int, int]],
            baseline: dict,
            befunde: dict[str, list[tuple[str, str]] | None],
            offen: dict[str, int] | None = None,
            messung: str | None = None) -> tuple[list[str], bool, dict | None]:
    """Vergleicht die überlebenden Mutanten je Modul gegen die Baseline.

    Rückgabe: (Meldezeilen, gerissen, fortzuschreibende Baseline oder None).
    `befunde` je Modul aus `befunde_je_modul`: fehlt ein Modul, hat es keinen Befund.

    **Gerissen heißt: Ein Mutant überlebt, der nicht in der Baseline steht** – verglichen je
    Schlüssel der Mutation (`mutations_schluessel`), nicht als Zahl. Eine Zahl verdeckt den
    Tausch: Ein neuer Überlebender neben einem jetzt getöteten lässt den Score gleich, und wer
    den Code nicht kennt, sieht nicht, dass eine Prüfung ungetestet dazugekommen ist. In einem
    Modul ohne Baseline-Eintrag – neuem Code – überlebt deshalb gar keiner.

    **Weniger Überlebende werden fortgeschrieben**, ebenso ein geänderter Score bei denselben
    Überlebenden (gelöschter oder neuer, getöteter Code). Gleichstand geht durch – sonst wäre
    es eine Steigerungspflicht für jede Änderung an einem Modul mit Altlast.

    **Ein unvollständiger Lauf wird nicht verglichen** (`offen`, S130). Kam der Lauf nicht
    durch alle Mutanten, steht der Score über einem anderen Nenner als die Baseline – die
    Differenz misst dann den Ausschnitt, nicht die Tests. Belegt an
    `check-bash-permission`: 237 bewertet gegen eine Baseline von 241, gemeldet als
    „53.5 % → 53.0 % VERSCHLECHTERT". Eine erfundene Verschlechterung ist teurer als keine
    Aussage – sie lässt Tests schreiben, die keine Lücke schließen, und stumpft die Klinke
    für den echten Fall ab. Fortgeschrieben wird dann ebenfalls nicht, auch keine
    Verbesserung: Ein günstiger Ausschnitt als neue Messlatte deckte jeden späteren
    Rückschritt bis auf dieses Niveau.

    **Ein anderes Messinstrument wird nicht verglichen** (`messung`): mutmut 3.8 erzeugte
    für dasselbe Modul 94 statt 39 Mutanten. Weicht die Kennung der Baseline ab (oder fehlt
    sie), wird neu gesetzt und das so benannt – ein Rückschritt, der zeitgleich mit dem
    Wechsel entstand, bleibt dabei unentdeckt; ein Vergleich über zwei Instrumente fände ihn
    aber ebenso wenig. `None` prüft keine Kennung.
    """
    offen = offen or {}
    zeilen: list[str] = []
    verschlechtert = False
    neu = dict(baseline)  # fremde Module bleiben unberührt – ein Ausschnitt löscht nichts

    for modul in sorted(gemessen):
        getoetet, beurteilbar = gemessen[modul]
        if not beurteilbar:
            zeilen.append(f"  {modul}: kein bewerteter Mutant – nichts zu vergleichen")
            continue

        if offen.get(modul):
            zeilen.append(f"  {modul}: {_prozent(getoetet, beurteilbar)} über "
                          f"{beurteilbar} von {beurteilbar + offen[modul]} Mutanten – "
                          f"Lauf unvollständig, kein Vergleich mit der Baseline")
            zeilen.append("    Erneut laufen lassen; bleibt die Zahl stehen, kommt mutmut "
                          "auf diesem Modul nicht durch – dann ist die Klinke hier ohne "
                          "Aussage, und das Modul braucht eine eigene Untersuchung.")
            continue

        liste = befunde.get(modul, [])
        if liste is None:
            zeilen.append(f"  {modul}: {_prozent(getoetet, beurteilbar)} – Mutationen im "
                          f"Mutantenbaum nicht lesbar, kein Vergleich mit der Baseline "
                          f"(Abhilfe: --frisch)")
            continue

        modul_zeilen, gerissen, eintrag = _vergleiche(
            modul, (getoetet, beurteilbar), liste, baseline.get(modul), messung)
        zeilen += modul_zeilen
        verschlechtert |= gerissen
        if eintrag is not None:
            neu[modul] = eintrag

    # Eine gerissene Klinke schreibt NIE fort: Sonst wäre der schlechtere Stand beim
    # nächsten Lauf die neue Messlatte, und der Rückschritt hätte sich selbst legalisiert.
    if verschlechtert or neu == baseline:
        return zeilen, verschlechtert, None
    return zeilen, verschlechtert, neu


def klinken_verdikt(befund: str, *, schlechter: bool, nachgezogen: bool,
                    ohne_aussage: list[str] | None = None) -> tuple[str, int]:
    """Bei `--ratchet` entscheidet die Klinke über ✓/✗, nicht die Zahl der Befunde.

    Ein Modul mit 31 überlebenden Mutanten ist ein bekannter Zustand, kein neuer Fehler –
    die Klinke fragt, ob einer NEU überlebt. Bliebe das Befund-✗ stehen, meldete
    `--ratchet` auf jedem Modul mit Altlast dauerhaft rot und gäbe kein Signal mehr, das
    sich vom Rauschen abhebt. Der Befund selbst bleibt als Zeile darunter sichtbar.

    **Nicht verglichen ist nicht gehalten** (`ohne_aussage`): Kam der Lauf in einem
    Modul nicht durch oder ist seine Mutation nicht lesbar, wird es nicht verglichen (siehe
    `ratchet`) – ein ✓ läse sich dann als Beleg für Tests, die nie gegen den fehlenden Teil
    liefen. Ein Rückschritt in einem verglichenen Modul geht trotzdem vor: Er ist ein Befund,
    der fehlende Vergleich nur keiner.
    """
    nackt = befund.lstrip("✓✗ ")
    if schlechter:
        return (f"✗ Sperrklinke gerissen – ein Mutant überlebt, der nicht in der Baseline "
                f"steht (oben mit NEU ÜBERLEBT). Töten, oder ist er äquivalent: Code so "
                f"umformen, dass er nicht entsteht, sonst Pragma mit Grund\n  {nackt}"), 1
    if ohne_aussage:
        return (f"⚠ Sperrklinke ohne Aussage für {', '.join(ohne_aussage)} – kein Vergleich "
                f"(Einzelheiten oben)\n  {nackt}"), 1
    nachsatz = " (Baseline nachgezogen)" if nachgezogen else ""
    return f"✓ Sperrklinke gehalten{nachsatz}\n  {nackt}", 0


def lies_baseline() -> dict:
    """Die festgehaltenen Stände je Modul (Score und Überlebende), oder `{}`.

    Fail-open: Eine fehlende oder unlesbare Datei heißt „kein Vorher", nicht „Abbruch" –
    sonst nähme ein kaputtes JSON das Werkzeug mit, das den Befund liefern soll.
    """
    try:
        return json.loads(BASELINE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def schreibe_baseline(stand: dict) -> None:
    BASELINE.write_text(json.dumps(stand, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def ausnahmen_nachsatz() -> str:
    """Nennt die übersprungenen Tests im Verdikt – sonst wüchse die Liste unbemerkt.

    Eine Ausnahme, die nur in einer Datei steht, wird zur Formalie (OBS-S112-8). Hier steht
    sie in jedem Ergebnis, das jemand ansieht.
    """
    n = len(UNTER_MUTMUT_UEBERSPRUNGEN)
    if not n:
        return ""
    return (f"\n  ({n} Test(e) unter mutmut übersprungen – Begründungen in "
            f"prozesscode/_mutmut_ausnahmen.py)")


def raeume_baum() -> None:
    """Wirft `mutants/` weg – den Arbeitsbaum, den mutmut selbst anlegt und wiederverwendet.

    Nur nach einer GELÖSCHTEN Datei nötig: mutmut kopiert in den Baum, entfernt dort aber
    nichts – eine kaputte, im Repo schon gelöschte Testdatei bricht jeden Lauf weiter ab.
    Geänderte Quell- und Testdateien erkennt mutmut (ab 3.9) selbst und erhebt ihre
    Ergebnisse und die Test-Zuordnung neu (geprüft mit 3.9.0 in beide Richtungen: Test entfernt, Test zurück).
    """
    shutil.rmtree(ROOT / "mutants", ignore_errors=True)


def _ohne_core_dump() -> None:
    """Kein Core-Dump für mutmut und seine Worker.

    mutmut beendet hängende Mutanten mit SIGXCPU, und das schreibt einen Dump. Unter WSL leitet
    `core_pattern` ihn als Datei nach Windows (`wsl-crashes`), einige hundert MB je Mutant. Ein
    Lauf über den Bash-Guard verbrachte so 95 % seiner Worker-Zeit mit 60 Timeouts.
    0 genügt nicht: Bei einem Pipe-Ziel wirkt erst 1 (core(5)).
    mutmut zählt den Mutanten weiterhin als Timeout (Exit -24).
    """
    _, hart = resource.getrlimit(resource.RLIMIT_CORE)
    resource.setrlimit(resource.RLIMIT_CORE, (1, hart))


def _befehl(argv: tuple[str, ...]) -> list[str]:
    """Der Mutationslauf in eigener Speichergruppe (SPEICHERGRENZE); `show` und die übrigen
    Abfragen brauchen keine."""
    praefix = SPEICHERGRENZE if argv[:1] == ("run",) else ()
    return [*praefix, str(MUTMUT), *argv]


def _auswerten(ausschnitt: str | None, grenze: int | None = MAX_ZEILEN):
    """Ergebnisse aus dem Mutantenbaum samt Verdikt und Detailzeilen."""
    eintraege = lies_ergebnisse(ausschnitt)
    pragmas = sum(pragma_zeilen(modul) for modul in {n.rsplit(".", 1)[0] for n, _s in eintraege})
    return eintraege, *baue_verdikt(eintraege, pragmas, grenze)


class Lauf(subprocess.CompletedProcess):
    """Ein beendeter Prozess samt (Spitze in Byte, Anzahl Drosselungen) seiner Speichergruppe."""
    speicher: tuple[int, int] | None = None


def _text(pfad: Path) -> str:
    return pfad.read_text(encoding="utf-8")  # pragma: no mutate – „UTF-8"/None (Locale UTF-8) lesen dasselbe


def _gruppenpfad(cgroup: str) -> Path | None:
    """Die cgroup-v2-Gruppe aus dem Inhalt von /proc/<pid>/cgroup (Zeile `0::/<pfad>`)."""
    for zeile in cgroup.splitlines():
        if zeile.startswith("0::"):
            return Path(str(CGROUP_WURZEL) + zeile[3:])
    return None


def _gruppe_des_laufs(pid: int) -> Path | None:
    """Die eigene Gruppe des Kindes – keine, solange es noch die des Aufrufers teilt."""
    try:
        kind = _gruppenpfad(_text(Path(f"/proc/{pid}/cgroup")))
        eigene = _gruppenpfad(_text(Path("/proc/self/cgroup")))
    except OSError:
        return None
    return None if kind == eigene else kind


def _lies_speicher(gruppe: Path) -> tuple[int, int] | None:
    try:
        spitze = int(_text(gruppe / "memory.peak"))
        ereignisse = dict(zeile.split() for zeile in _text(gruppe / "memory.events").splitlines())
        return spitze, int(ereignisse["high"])
    except (OSError, ValueError, KeyError):
        return None


def _laufe(*argv: str, messen: bool = False) -> Lauf:
    """Startet mutmut; mit `messen` liest es dabei die Speichergruppe des Laufs ab."""
    prozess = subprocess.Popen(_befehl(argv), cwd=ROOT, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True, preexec_fn=_ohne_core_dump)
    speicher, ende = None, time.monotonic() + TIMEOUT_S
    while True:
        try:
            # Nach einem Timeout geht beim erneuten Aufruf keine Ausgabe verloren (subprocess-Doku).
            ausgabe, fehler = prozess.communicate(timeout=ABFRAGE_S)
            break
        except subprocess.TimeoutExpired:
            if time.monotonic() > ende:  # pragma: no mutate – „>="/">" unterscheidet nur ein Nanosekunden-Gleichstand
                prozess.kill()
                prozess.communicate()
                raise
            gruppe = _gruppe_des_laufs(prozess.pid) if messen else None
            speicher = (_lies_speicher(gruppe) if gruppe else None) or speicher
    lauf = Lauf(prozess.args, prozess.returncode, ausgabe, fehler)
    lauf.speicher = speicher
    return lauf


def _speicher_zeile(lauf: subprocess.CompletedProcess) -> str:
    speicher = getattr(lauf, "speicher", None)  # die Tests reichen auch schlichte Prozesse
    if speicher is None:
        return ""
    spitze, gedrosselt = speicher
    zeile = SPEICHER.format(spitze=spitze / 2**30, gedrosselt=gedrosselt)
    return zeile + GEBREMST if gedrosselt else zeile


def main(argv: list[str] | None = None) -> int:
    parser = Parser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    # `append`, um eine Wiederholung zu erkennen: Als einfaches Argument gewänne die letzte still,
    # und `--ratchet` meldete „gehalten" für Module, die nie gemessen wurden.
    parser.add_argument("--mutate", metavar="NAMENSRAUM", action="append",
                        help="Nur diesen Mutanten-Namensraum, z.B. prozesscode.anchors")
    parser.add_argument("--ratchet", action="store_true",
                        help=_HILFE_RATCHET)
    parser.add_argument("--frisch", action="store_true",
                        help=_HILFE_FRISCH)
    parser.add_argument("--verbose", action="store_true", help="Vollständige Ausgabe")
    # Die Liste im Verdikt ist gedeckelt, und jeder andere Aufruf startet einen Lauf.
    parser.add_argument("--ergebnisse", action="store_true", help=_HILFE_ERGEBNISSE)
    # Der Rohaufruf `mutmut show` ist per Bash-Hook gesperrt (dort zusammen mit run/results);
    # ohne diesen Weg zeigte das Verdikt auf eine Sackgasse.
    parser.add_argument("--show", metavar="MUTANT",
                        help="Diff eines Mutanten zeigen (Name aus dem Verdikt), kein Lauf")
    # Springt ein Mutant zwischen zwei Läufen um, wackelt einer der Tests, die mutmut für ihn
    # auswählt – nur mutmut weiß, welche das sind.
    parser.add_argument("--tests-for", metavar="MUTANT",
                        help="Tests nennen, die mutmut für diesen Mutanten auswählt, kein Lauf")
    args = parser.parse_args(argv)
    if args.mutate and len(args.mutate) > 1:
        parser.error(f"--mutate nimmt einen Namensraum je Aufruf – für "
                     f"{' und '.join(args.mutate)} je einen eigenen Aufruf")
    args.mutate = args.mutate[0] if args.mutate else None

    if args.ergebnisse:
        for gesetzt, name in ((args.ratchet, "--ratchet"), (args.frisch, "--frisch")):
            if gesetzt:
                parser.error(f"--ergebnisse startet keinen Lauf – {name} entfällt")
        eintraege, verdikt, details = _auswerten(args.mutate, grenze=None)
        if all(s == NICHT_BEWERTET for _n, s in eintraege):
            print(_KEIN_ERGEBNIS.format(ausschnitt=args.mutate or "den Prozess-Code"))
            return 1
        print("\n".join([*(details or []), verdikt + _LETZTER_STAND]))
        return 1 if verdikt.startswith("✗") else 0

    if not MUTMUT.is_file():
        print(_FEHLT.format(pfad=MUTMUT))
        return 2

    if args.show or args.tests_for:
        gezeigt = (_laufe("show", args.show) if args.show
                   else _laufe("tests-for-mutant", args.tests_for))
        print(gezeigt.stdout + gezeigt.stderr, end="")
        return gezeigt.returncode

    if args.frisch:
        raeume_baum()

    filter_ = []
    if args.mutate:
        filter_ = [args.mutate if _ist_mutantenname(args.mutate) else f"{args.mutate}.*"]
    lauf = _laufe("run", "--max-children", str(WORKER), *filter_, messen=True)
    lauf_ausgabe = lauf.stdout + lauf.stderr

    # Bricht der Lauf ab (kaputte Suite, fehlende Stats, Absturz), sagt jede Zahl danach
    # nichts: Die Ergebnisse im Baum stammen aus einem früheren Lauf. Erkannt am Exit-Code –
    # mutmut endet nur in seinen Abbruchpfaden mit ≠ 0, ihre Texte wechseln je Version.
    if lauf.returncode != 0 and args.mutate and _NICHTS_GETROFFEN in lauf_ausgabe:
        datei = ROOT / (args.mutate.replace(".", "/") + ".py")
        vorlage = _KEINE_MUTANTEN if datei.is_file() else _FILTER_TRIFFT_NICHTS
        emit(verbose=args.verbose, output=lauf_ausgabe, verdict=vorlage.format(namensraum=args.mutate))
        return 0 if datei.is_file() else 1
    if lauf.returncode != 0:
        zeilen = lauf_ausgabe.strip().splitlines()
        verdikt = _ABBRUCH.format(code=lauf.returncode,
                                  zeile=zeilen[-1] if zeilen else "keine Ausgabe")
        if lauf.returncode in (-9, 137):  # SIGKILL – direkt oder über eine Shell
            verdikt += _SPEICHER_VOLL
        verdikt += _speicher_zeile(lauf)
        emit(verbose=args.verbose, output=lauf_ausgabe, verdict=verdikt)
        return 1

    eintraege, verdikt, details = _auswerten(args.mutate)
    code = 1 if verdikt.startswith("✗") else 0

    if args.ratchet:
        gemessen, offen = nach_modul(eintraege), offene_je_modul(eintraege)
        befunde = befunde_je_modul(eintraege)
        zeilen, schlechter, fortschreibung = ratchet(gemessen, lies_baseline(), befunde,
                                                     offen, messung())
        if fortschreibung is not None:
            schreibe_baseline(fortschreibung)
        details = (details or []) + [""] + zeilen
        # --verbose zeigt die Rohausgabe statt der Details; die Tabelle je Modul entsteht
        # aber erst hier und stünde sonst nirgends.
        lauf_ausgabe = "\n".join([lauf_ausgabe.rstrip(), *zeilen])
        ohne_aussage = sorted(m for m, (_g, beurteilbar) in gemessen.items()
                              if beurteilbar and (offen.get(m) or befunde.get(m, []) is None))
        verdikt, code = klinken_verdikt(verdikt, schlechter=schlechter,
                                        nachgezogen=fortschreibung is not None,
                                        ohne_aussage=ohne_aussage)

    if args.mutate:
        verdikt += f"\n  (Ausschnitt: {args.mutate})"
    verdikt += _speicher_zeile(lauf) + ausnahmen_nachsatz()

    emit(verbose=args.verbose, output=lauf_ausgabe, verdict=verdikt, details=details)
    return code


if __name__ == "__main__":
    sys.exit(main())
