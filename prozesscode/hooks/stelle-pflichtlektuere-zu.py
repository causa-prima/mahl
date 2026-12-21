#!/usr/bin/env python3
"""Stellt einem Subagenten seine Pflichtlektüre im Auftrag zu, bevor er startet.

Schutzziel: Kein Subagent arbeitet ohne die Dokumente, die er braucht – sonst ist sein ganzer
Lauf umsonst und kostet trotzdem. Eine Leseanweisung reicht dafür nicht: Im Agent-Prompt
befolgten sie 1 von 33 Läufen (gemessen S154). Der Hook macht das Lesen überflüssig, statt es
zu verlangen: Die Texte stehen in der ersten Nachricht des Agenten, bevor er irgendetwas tun kann.

Ereignis **PreToolUse** auf dem Agent-Werkzeug – der einzige Hook, der den Auftrag sieht
(SubagentStart sieht ihn nicht und kann nicht sperren). Er ersetzt den Auftrag per
`updatedInput`: Text des Orchestrators vorn, die Lektüre dahinter. Im Kontext des Orchestrators
bleibt nur seine Zeile (live S169: 406 Zeichen dort, 64.274 beim Subagenten; 162.874 Zeichen
vollständig zugestellt – die 10.000er-Grenze gilt für additionalContext, nicht hier).

Was zugestellt wird:
- **fest je Agenttyp** aus `FEST` – Lektüre, die nicht vom Auftrag abhängt;
- **je Auftrag** aus einer Zeile `Pflichtlektüre: <Kennung>, …` im Prompt. Eine Kennung ist eine
  ADR-ID (wie `decisions.py get`), ein Doku-Anker (der Abschnitt, wie `doc.py get`) oder ein
  Dateipfad des Doku-Bestands (die ganze Datei).

**Fail-closed:** Ist ein Stück nicht zustellbar – unbekannte Kennung, Fehler beim Auflösen,
unlesbare Eingabe –, verweigert der Hook den Start. Ein Agent ohne seine Lektüre liefe auf
falscher Grundlage. Absturz und Timeout fängt `onFailure: "block"` in der Registrierung.
Eine Sperre eines anderen Hooks auf demselben Ereignis (`check-belege`) setzt sich gegen das
`allow` durch (live S169).
"""
import json
import re
import sys
from importlib import import_module

GUIDELINE = "docs/guidelines/coding-guideline-general.md"
GLOSSAR = "docs/reference/glossary.md"
# Was ein Agenttyp unabhängig vom Auftrag braucht. Was vom Auftrag abhängt (Guideline je Sprache
# des Diffs, ADRs, Story), nennt der Orchestrator in der Zeile „Pflichtlektüre:". Die Agent-
# Definitionen verweisen hierher statt die Liste zu wiederholen. Jede Agent-Definition steht hier,
# auch ohne feste Lektüre (leeres Tupel) – ein neuer Typ fällt sonst still durch
# (test_jede_agent_definition_steht_in_fest).
FEST: dict[str, tuple[str, ...]] = {
    "gegenleser": (),          # Lektüre ist die Vorlage selbst, je Auftrag
    "workflow-auditor": (),    # sucht selbst, statt einer festen Liste zu folgen
    "ux-ui-auditor": (),       # die UI-Spezifikation hängt an der Phase → im Auftrag nennen
    # Tech-Stack und Projekt-Struktur: Ohne sie schrieb ein Implementer rohes SQL nach
    # Infrastructure, und der Review-Loop ließ es durch – die Regel stand in keinem Kontext.
    "backend-layer-implementer": (GUIDELINE, GLOSSAR, "ARC-tech-stack", "ARC-projekt-struktur"),
    "frontend-layer-implementer": (GUIDELINE, GLOSSAR),
    "code-quality-auditor": ("ARC-design-philosophy", "ARC-tech-stack", GLOSSAR),
    "test-quality-auditor": ("ARC-design-philosophy",),
    "functional-correctness-auditor": (GLOSSAR,),
    "security-auditor": ("ARC-auth", "NFR-security"),
    "design-auditor": ("docs/reference/architecture.md", GUIDELINE),
}

_MARKER = re.compile(r"^Pflichtlektüre:[ \t]*(.*)$", re.MULTILINE)
GUELTIG = "Accepted"  # ADR-Status, der ohne Warnung zugestellt wird (wie `decisions.py get`)

KOPF = ("=== Pflichtlektüre – vom Hook zugestellt, vollständig; nicht erneut lesen: "
        "{kennungen} ===")
STUECK = "--- {kennung} ---"
WARNUNG_STATUS = "⚠ {kennung} ist {status} – prüfen, ob diese Entscheidung noch gilt."
LEER = ("Zeile „Pflichtlektüre:\" ohne Kennung – Start verweigert. Kennungen nennen "
        "(ADR-ID, Doku-Anker, Dateipfad; kommagetrennt) oder die Zeile entfernen.")
UNBEKANNT = ("Pflichtlektüre nicht zustellbar – Start verweigert, damit der Agent nicht ohne "
             "sie arbeitet:\n{liste}\nKennung korrigieren (ADR: `decisions.py list`, Anker: "
             "`anchors.py list`, Datei: Pfad ab Repo-Wurzel, nur Doku-Bestand) und neu starten.")
UNBEKANNT_FEST = ("Feste Pflichtlektüre dieses Agenttyps nicht zustellbar – Start verweigert:\n"
                  "{liste}\nDer Auftrag kann das nicht beheben: Die Kennung steht in `FEST` in "
                  "prozesscode/hooks/stelle-pflichtlektuere-zu.py (Anker umbenannt, Datei "
                  "verschoben?). Dort korrigieren – test_jede_feste_kennung_ist_im_bestand_aufloesbar "
                  "zeigt welche – oder dem User melden.")
FEHLER = ("stelle-pflichtlektuere-zu: Werkzeugfehler, Pflichtlektüre nicht zustellbar ({fehler}) "
          "– Start verweigert. Den Hook prüfen (python3 -m pytest "
          "tests/test_stelle_pflichtlektuere_zu.py) und dem User melden; der Auftrag kann das "
          "nicht beheben, solange der Agenttyp feste Lektüre hat.")


def _teile(zeile: str) -> list[str]:
    return [t.strip() for t in zeile.split(",") if t.strip()]


def _leerer_marker(prompt: str) -> bool:
    return any(not _teile(zeile) for zeile in _MARKER.findall(prompt))


def _kennungen(prompt: str, typ: str | None) -> list[str]:
    """Feste und genannte Kennungen ohne Dubletten, in Reihenfolge."""
    genannt = [t for zeile in _MARKER.findall(prompt) for t in _teile(zeile)]
    # Dubletten ohne Rücksicht auf Groß-/Kleinschreibung: ADR-IDs sind es, und zwei Anker oder
    # Pfade, die sich nur darin unterscheiden, gibt es im Bestand nicht.
    gesehen: set[str] = set()
    ergebnis = []
    for kennung in [*FEST.get(typ, ()), *genannt]:
        if kennung.casefold() not in gesehen:
            gesehen.add(kennung.casefold())
            ergebnis.append(kennung)
    return ergebnis


def _adrs() -> list[dict]:
    decisions = import_module("prozesscode.decisions")
    text = decisions.ADR_FILE.read_text(encoding="utf-8")  # pragma: no mutate – „UTF-8"/None (Locale UTF-8) lesen dasselbe
    return decisions.parse_entries(text)


def _adr_text(eintrag: dict, kennung: str) -> str:
    if eintrag["status"] == GUELTIG:
        return eintrag["body"]
    return WARNUNG_STATUS.format(kennung=kennung, status=eintrag["status"]) + "\n" + eintrag["body"]


def _aufloesen(kennungen: list[str]) -> tuple[list[tuple[str, str]], list[str]]:
    """(Kennung, Text) je zustellbarem Stück und die Liste der nicht zustellbaren."""
    anchors = import_module("prozesscode.anchors")
    doc = import_module("prozesscode.doc")
    decisions = import_module("prozesscode.decisions")
    bestand = anchors.lies_bestand()
    wo = anchors.index(bestand)
    eintraege = _adrs()
    stuecke, fehlend = [], []
    for kennung in kennungen:
        eintrag = decisions.find_entry(eintraege, kennung)
        if eintrag is not None:
            stuecke.append((kennung, _adr_text(eintrag, kennung)))
        elif kennung in bestand:
            stuecke.append((kennung, bestand[kennung]))
        elif kennung in wo:
            stuecke.append((kennung, doc.abschnitt(kennung, bestand[wo[kennung][0]])))
        else:
            fehlend.append(kennung)
    return stuecke, fehlend


def _anhang(stuecke: list[tuple[str, str]]) -> str:
    teile = [KOPF.format(kennungen=", ".join(k for k, _ in stuecke))]
    teile += [STUECK.format(kennung=k) + "\n" + text.strip() for k, text in stuecke]
    return "\n\n" + "\n\n".join(teile) + "\n"


def _antwort(**felder) -> str:
    # ensure_ascii=False nur der Lesbarkeit von Hand wegen – Claude Code parst beides gleich.
    huelle = {"hookSpecificOutput": {"hookEventName": "PreToolUse", **felder}}
    return json.dumps(huelle, ensure_ascii=False)  # pragma: no mutate – siehe Zeile davor


def _verweigern(grund: str) -> str:
    return _antwort(permissionDecision="deny", permissionDecisionReason=grund)


def antwort(daten: dict) -> str | None:
    """Hook-Antwort als JSON – None, wenn nichts zuzustellen ist."""
    if daten.get("tool_name") != "Agent":
        return None
    eingabe = daten.get("tool_input") or {}
    prompt = eingabe.get("prompt") or ""
    if _leerer_marker(prompt):
        return _verweigern(LEER)
    typ = eingabe.get("subagent_type")
    kennungen = _kennungen(prompt, typ)
    if not kennungen:
        return None
    stuecke, fehlend = _aufloesen(kennungen)
    # Eine feste Kennung behebt kein neuer Auftrag – sie braucht den anderen Ausweg.
    fest = [k for k in fehlend if k in FEST.get(typ, ())]
    if fehlend:
        vorlage = UNBEKANNT_FEST if fest else UNBEKANNT
        return _verweigern(vorlage.format(liste="\n".join(f"  - {k}" for k in fest or fehlend)))
    return _antwort(permissionDecision="allow",
                    updatedInput={**eingabe, "prompt": prompt + _anhang(stuecke)})


def main() -> None:
    try:
        text = antwort(json.load(sys.stdin))
    except Exception as fehler:  # noqa: BLE001 – fail-closed, siehe Modul-Docstring
        text = _verweigern(FEHLER.format(fehler=f"{type(fehler).__name__}: {fehler}"))
    if text:
        print(text)
    sys.exit(0)


if __name__ == "__main__":
    main()
