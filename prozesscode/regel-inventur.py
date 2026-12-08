"""Regel-Inventur: welche Scheibe des Regelbestands die Retro prüft – mit Rohdaten, ohne Urteil.

Die Retro prüft reihum den ganzen Regelbestand auf Kosten und Nutzen (Kaizen-Skill, Schritt
„Regelbestand aufräumen", Prüfkarte). Der Bestand ist in feste Scheiben geteilt; jede
Retro nimmt eine. Welche dran ist, folgt aus der Zeile `Regel-Inventur: <Scheibe> (Modell <id>)`
in der letzten Retro-Commit-Nachricht, die eine trägt: Lässt eine Retro den Schritt aus, kommt
dieselbe Scheibe wieder, statt still übersprungen zu werden.

Je Datei der Scheibe: Zeichen und wie oft sie in den jüngsten Sessions geladen wurde
(Hauptsession und Subagenten getrennt; ein Log zählt einmal). Geladen heißt: Read der Datei,
Aufruf des Skills, Spawn eines Subagenten dieses Typs oder einer ihrer Anker kam in den Kontext
(wie bei regelquellen, über den ganzen Log statt seit dem letzten Compact). Je Abschnitt mit
Anker: Zeichen, Zahl der LL und der CM, die ihn nennen, und eingehende Verweise.

Grenzen (bewusst):
- Geladen ist nicht angewendet, und ein fehlender LL-Bezug belegt keine Wirkungslosigkeit –
  LL erfassen nur Fehlschläge.
- Eine Datei, die nur per cat/sed/grep gelesen wurde und keinen Anker hat, zählt nicht als
  geladen; ein Read zählt dagegen als Versuch, auch fehlgeschlagen oder nur in Teilen. Logs im
  alten Format ohne `rendered` fallen aus dem Nenner (ausgewiesen); ein Log ganz ohne Anhänge
  zählt mit.
- Subagenten über `agentType` aus ihrer meta.json. Logs vor etwa 2026-11-20 tragen dort teils
  frei vergebene Namen (`cq-run3`) – ein großes Fenster zählt Agentendefinitionen zu niedrig.
- Die laufende Session liegt im Fenster: Die Retro selbst lädt Kaizen-Skill, process.md und
  principles.md mit. Sortiert wird nach letzter Änderung des Logs.
- LL nennen einen Anker unter dem Namen, den er damals trug; ein umbenannter zählt dort nicht.
- Keine Herkunft (Prüfpunkt „Herkunft und Wirkung"): 326 Anker kamen mit einem Sammel-Commit (26e2429, S124), die Anker-Zeile
  sagt nichts über das Alter der Regel. Herkunft per `git log -S '<kennzeichnender Satz>'`.

Beispiele:
  python3 -m prozesscode.regel-inventur                  # fällige Scheibe
  python3 -m prozesscode.regel-inventur --uebersicht
  python3 -m prozesscode.regel-inventur --scheibe kaizen --sessions 20
"""
import argparse
import json
import re
import sys
from collections import Counter
from fnmatch import fnmatchcase
from pathlib import Path
from typing import NamedTuple

from . import _session_logs, anchors, cm, doc, lessons_entry, regelquellen, repo_kontext
from ._cli import Parser

BESTAND_MUSTER = ("AGENTS.md", "docs/kaizen/principles.md", "docs/kaizen/process.md",
                  ".claude/skills/*.md", ".claude/agents/*.md", "docs/guidelines/*.md",
                  "docs/process/*.md")

# Rund 90–130k Zeichen je Scheibe; ein Umlauf dauert so rund 40 Sessions (so vom User gewählt).
# Die Reihenfolge ist die Rotation: Eine neue Scheibe ans Ende, sonst rückt der Nachfolger der
# zuletzt geprüften still weiter.
SCHEIBEN = {
    "immer-geladen": ("AGENTS.md", "docs/kaizen/principles.md", ".claude/agents/*",
                      ".claude/skills/committing/*", ".claude/skills/write-code/*"),
    "kaizen": ("docs/kaizen/process.md", ".claude/skills/kaizen/*",
               ".claude/skills/draining-observations/*", ".claude/skills/closing-session/*"),
    "szenario": (".claude/skills/implementing-scenario/*", ".claude/skills/gherkin-workshop/*"),
    "code-guidelines": ("docs/guidelines/coding-guideline-csharp.md",
                        "docs/guidelines/coding-guideline-typescript.md",
                        "docs/guidelines/coding-guideline-general.md", "docs/guidelines/csharp-*"),
    "prozess": ("docs/process/tdd-process.md", "docs/process/dev-workflow.md",
                "docs/process/e2e-testing.md", "docs/process/nfr.md"),
    "reviews-ux-python": (".claude/skills/review-*", ".claude/skills/design-an-interface/*",
                          "docs/process/review-checklist.md", "docs/guidelines/coding-guideline-ux.md",
                          "docs/guidelines/coding-guideline-python.md",
                          "docs/process/claude-code-anknuepfung.md", "docs/process/probelauf-code-mode.md"),
}

INVENTUR_GREP = "^Regel-Inventur: "
INVENTUR_RE = re.compile(r"^Regel-Inventur:\s*(\S+)", re.M)
SESSIONS_VORGABE = 10


class Unvollstaendig(Exception):
    pass


def bestand(dateien: list[str]) -> list[str]:
    """Die Regeltexte unter den Repo-Dateien, in der Reihenfolge der Eingabe."""
    return [d for d in dateien if d.endswith(".md") and any(fnmatchcase(d, m) for m in BESTAND_MUSTER)]


def zuordnung(dateien: list[str]) -> dict[str, list[str]]:
    """Scheibe → Dateien. Jede Datei des Bestands in genau einer, sonst fiele sie aus der Rotation."""
    ergebnis: dict[str, list[str]] = {name: [] for name in SCHEIBEN}
    ohne, mehrfach = [], []
    for datei in bestand(dateien):
        treffer = [n for n, muster in SCHEIBEN.items() if any(fnmatchcase(datei, m) for m in muster)]
        if len(treffer) > 1:
            mehrfach.append(f"{datei} ({', '.join(treffer)})")
        for name in treffer:
            ergebnis[name].append(datei)
        if not treffer:
            ohne.append(datei)
    if ohne:
        raise Unvollstaendig(OHNE_SCHEIBE.format(dateien=", ".join(ohne)))
    if mehrfach:
        raise Unvollstaendig(MEHRFACH.format(dateien=", ".join(mehrfach)))
    return ergebnis


def _lies(pfad: Path) -> str:
    return pfad.read_text(encoding="utf-8")  # pragma: no mutate – UTF-8 ist auch die Vorgabe, äquivalent


def faellige_scheibe(root: Path) -> tuple[str, str | None]:
    """(fällige Scheibe, zuletzt geprüfte) aus der jüngsten Commit-Nachricht mit Inventur-Zeile."""
    namen = list(SCHEIBEN)
    letzte = INVENTUR_RE.search(repo_kontext.git(root, "log", "--grep", INVENTUR_GREP, "--format=%B"))
    if letzte is None:
        return namen[0], None
    if letzte.group(1) not in SCHEIBEN:
        raise Unvollstaendig(UNBEKANNTE_SCHEIBE.format(name=letzte.group(1), namen=", ".join(namen)))
    return namen[(namen.index(letzte.group(1)) + 1) % len(namen)], letzte.group(1)


def _gelesen_und_skills(log: Path) -> set[str]:
    dateien = set()
    for record in _session_logs.load_records(log):
        inhalt = (record.get("message") or {}).get("content")
        for block in inhalt if isinstance(inhalt, list) else []:
            if not isinstance(block, dict):
                continue
            if (block.get("type") == "tool_use" and block.get("name") == "Read"
                    and (pfad := (block.get("input") or {}).get("file_path"))):
                dateien.add(_session_logs.relative_path(pfad))
            text = block.get("text")
            if text and (skill := regelquellen.skill_name(record, text)) is not None:
                dateien.add(f".claude/skills/{skill}/SKILL.md")
    return dateien


def _agentendefinition(log: Path) -> set[str]:
    meta = log.with_name(log.stem + ".meta.json")
    if not meta.is_file():
        return set()
    typ = json.loads(_lies(meta)).get("agentType")
    return {f".claude/agents/{typ}.md"} if typ else set()


def geladene_dateien(log: Path, anker_datei: dict[str, str]) -> set[str] | None:
    """Dateien, die dieser Log in den Kontext brachte – None, wenn der Log das nicht belegen kann."""
    auswertung = regelquellen.auswerten(log, None, seit_compact=False)  # pragma: no mutate – None wirkt wie False
    if auswertung.ohne_rendered:
        return None
    ueber_anker = {anker_datei[a] for q in auswertung.quellen
                   for a in regelquellen.geladene_anker(q.text) if a in anker_datei}
    return ueber_anker | _gelesen_und_skills(log) | _agentendefinition(log)


class Ladung(NamedTuple):
    haupt: dict[str, int]
    sub: dict[str, int]
    n_haupt: int
    n_sub: int
    ausgelassen: int


def ladung(log_dir: Path, sessions: int, anker_datei: dict[str, str]) -> Ladung:
    """In wie vielen Logs der jüngsten `sessions` Sessions jede Datei geladen wurde."""
    hauptlogs = sorted(log_dir.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)[-sessions:]
    zaehler = {"haupt": Counter(), "sub": Counter()}
    anzahl, ausgelassen = Counter(), 0
    for haupt in hauptlogs:
        subs = sorted((log_dir / haupt.stem / "subagents").glob("agent-*.jsonl"))
        for art, log in [("haupt", haupt)] + [("sub", s) for s in subs]:
            dateien = geladene_dateien(log, anker_datei)
            if dateien is None:
                ausgelassen += 1
                continue
            zaehler[art].update(dateien)
            anzahl[art] += 1
    return Ladung(dict(zaehler["haupt"]), dict(zaehler["sub"]), anzahl["haupt"], anzahl["sub"], ausgelassen)


class Bezuege:
    """Wie oft LL, CM und andere Dateien einen Anker nennen – ganz, nicht nur seinen Anfang."""

    def __init__(self, ll_texte: list[str], cm_text: str, bestand_texte: dict[str, str]):
        self._ll = [text[von:bis] for text in ll_texte
                    for von, bis in lessons_entry.entry_spans(text).values()]
        self._cm = [block for *_kopf, block in cm.eintraege(cm_text)]
        if not self._ll or not self._cm:
            raise Unvollstaendig(KEINE_EINTRAEGE)
        self._verweise = Counter((ziel, datei) for datei, text in bestand_texte.items()
                                 for ziel, _nr, _pfad in anchors.verweise_aus(datei, text))

    def je_anker(self, anker: str, eigene_datei: str) -> tuple[int, int, int]:
        # Verweise aus der eigenen Datei (Inhaltstabelle, Rückverweise) zählen nicht.
        verweise = sum(n for (ziel, datei), n in self._verweise.items()
                       if ziel == anker and datei != eigene_datei)
        return (sum(1 for e in self._ll if regelquellen.genannt(anker, e)),
                sum(1 for e in self._cm if regelquellen.genannt(anker, e)), verweise)


def _datei_zeilen(datei: str, text: str, ladung_: Ladung, bezuege: Bezuege) -> list[str]:
    zeilen = [DATEI.format(pfad=datei, zeichen=len(text),
                           haupt=f"{ladung_.haupt.get(datei, 0)}/{ladung_.n_haupt}",
                           sub=f"{ladung_.sub.get(datei, 0)}/{ladung_.n_sub}")]
    for abschnitt in doc.toc(text):
        if abschnitt["anker"]:
            ll, cms, verweise = bezuege.je_anker(abschnitt["anker"], datei)
            zeilen.append(ABSCHNITT.format(anker=abschnitt["anker"], zeichen=abschnitt["zeichen"],
                                           ll=ll, cm=cms, verweise=verweise))
    return zeilen


def _kontext(root: Path) -> tuple[dict[str, str], Bezuege]:
    texte = anchors.lies_bestand(root)
    ll_pfade = [lessons_entry.ll_path(root), *lessons_entry.archiv_pfade(root)]
    # Fehlt eine der Dateien, scheitert das laut – ohne sie zählten alle Bezüge still null.
    bezuege = Bezuege([_lies(p) for p in ll_pfade], _lies(lessons_entry.cm_path(root)), texte)
    return {a: ds[0] for a, ds in anchors.index(texte).items()}, bezuege


def bericht(root: Path, name: str, zuletzt: str | None, dateien: list[str], sessions: int) -> list[str]:
    anker_datei, bezuege = _kontext(root)
    ladung_ = ladung(_session_logs.project_log_dir(), sessions, anker_datei)
    ausgelassen = AUSGELASSEN.format(n=ladung_.ausgelassen) if ladung_.ausgelassen else ""
    zeilen = [KOPF.format(name=name, nr=list(SCHEIBEN).index(name) + 1, gesamt=len(SCHEIBEN),
                          zuletzt=zuletzt or "–"),
              LADUNG.format(n=sessions, ausgelassen=ausgelassen), SPALTEN]
    for datei in dateien:
        zeilen += _datei_zeilen(datei, _lies(root / datei), ladung_, bezuege)
    return zeilen + [GRENZEN]


def uebersicht(root: Path, scheiben: dict[str, list[str]], faellig: str, zuletzt: str | None) -> list[str]:
    def marke(name: str) -> str:
        return FAELLIG if name == faellig else ZULETZT if name == zuletzt else ""
    return [UEBERSICHT.format(name=name, dateien=len(dateien), marke=marke(name),
                              zeichen=sum(len(_lies(root / d)) for d in dateien))
            for name, dateien in scheiben.items()]


def _positiv(wert: str) -> int:
    zahl = int(wert)
    if zahl < 1:
        raise argparse.ArgumentTypeError(NICHT_POSITIV.format(wert=wert))
    return zahl


def main() -> int:
    kopf, rest = __doc__.split("\n", 1)
    parser = Parser(description=kopf, epilog=rest, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scheibe", choices=list(SCHEIBEN), help=HILFE_SCHEIBE)
    parser.add_argument("--sessions", type=_positiv, default=SESSIONS_VORGABE, help=HILFE_SESSIONS)
    parser.add_argument("--uebersicht", action="store_true", help=HILFE_UEBERSICHT)
    args = parser.parse_args()
    root = repo_kontext.repo_root()
    try:
        scheiben = zuordnung(repo_kontext.dateien(root))
        faellig, zuletzt = faellige_scheibe(root)
    except (Unvollstaendig, RuntimeError) as fehler:
        print(fehler, file=sys.stderr)
        return 2
    name = args.scheibe or faellig
    zeilen = (uebersicht(root, scheiben, faellig, zuletzt) if args.uebersicht
              else bericht(root, name, zuletzt, scheiben[name], args.sessions))
    print("\n".join(zeilen))
    return 0


KEINE_EINTRAEGE = ("In lessons_learned.md samt Archiven oder in countermeasures.md wurde kein einziger "
                   "Eintrag erkannt – vermutlich ein geändertes Format (lessons_entry.entry_spans, "
                   "cm.eintraege). Ohne Einträge zeigten alle Bezüge still 0.")
OHNE_SCHEIBE = ("Keiner Scheibe zugeordnet: {dateien}. In SCHEIBEN (prozesscode/regel-inventur.py) "
                "eintragen – sonst fiele die Datei still aus der Regel-Inventur.")
MEHRFACH = "Mehreren Scheiben zugeordnet: {dateien}. Die Muster in SCHEIBEN überschneiden sich."
UNBEKANNTE_SCHEIBE = ("Die letzte Inventur-Zeile nennt die Scheibe „{name}“, die es nicht gibt (bekannt: "
                      "{namen}). Umbenannt? Dann SCHEIBEN anpassen oder die nächste Scheibe mit --scheibe wählen.")
NICHT_POSITIV = "{wert}: mindestens 1 Session"
HILFE_SCHEIBE = "diese Scheibe statt der fälligen"
HILFE_SESSIONS = f"Fenster der Ladehäufigkeit in Sessions (Vorgabe {SESSIONS_VORGABE})"
HILFE_UEBERSICHT = "alle Scheiben mit Umfang"
KOPF = "Regel-Inventur – Scheibe „{name}“ ({nr}/{gesamt}); zuletzt geprüft: {zuletzt}"
LADUNG = "Geladen in den jüngsten {n} Sessions (Hauptlogs | Subagenten-Logs){ausgelassen}:"
AUSGELASSEN = "; {n} Logs ohne gerendertes Format nicht gezählt"
SPALTEN = f"{'Datei / Abschnitt':<62} {'Zeichen':>8} {'Haupt':>7} {'Sub':>7}   LL  CM  Verw."
DATEI = "{pfad:<62} {zeichen:>8} {haupt:>7} {sub:>7}"
# Die Spalten Haupt und Sub bleiben je Abschnitt leer: Geladen wird gezählt je Datei.
ABSCHNITT = "  {anker:<60} {zeichen:>8}" + " " * 16 + "  {ll:>3} {cm:>3} {verweise:>5}"
GRENZEN = ("Rohdaten, kein Urteil – geladen ist nicht angewendet; ein fehlender LL-Bezug belegt keine "
           "Wirkungslosigkeit; Herkunft per git log -S auf einen kennzeichnenden Satz (Grenzen: --help).")
UEBERSICHT = "{name:<20} {dateien:>3} Dateien {zeichen:>8} Zeichen  {marke}"
FAELLIG = "← fällig"
ZULETZT = "(zuletzt geprüft)"


if __name__ == "__main__":
    sys.exit(main())
