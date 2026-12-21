"""Lesen und Schreiben einzelner Learnings in `docs/kaizen/lessons_learned.md`.

Gleiche Begründung wie `obs_entry.py`: Ein Learning wird in nahezu jeder Session geschrieben,
und wer die Datei ändert, muss sie vorher lesen. Über `add()` entsteht der Eintrag stattdessen
formatgetreu aus geprüften Argumenten.

Gelesen wird auch aus den Archiven (`archiv_pfade`); `merkmale` und `filtere` suchen dort einen
früheren gleichen Fall.

Format-Kopplung: `## Session NNN – YYYY-MM-DD`, darunter je Learning ein Bullet
`- **LL-S<NNN>-<n> – Titel**` mit eingerückten Feldzeilen in fester Folge. Kanonisch im Header
der Datei, die Bedeutung der Werte in `docs/kaizen/process.md`. Gelesen wird auch das alte
Format mit drei Tags vor der ID: Solche Einträge stehen bis zur nächsten Retro in der Datei.
"""
import re
from datetime import date
from pathlib import Path
from typing import NamedTuple

from . import doc, eintrag_felder
from .anchors import ist_anker
from .repo_kontext import current_session, repo_root

LL_FILE = "docs/kaizen/lessons_learned.md"
CM_FILE = "docs/kaizen/countermeasures.md"
# Die Retro archiviert die Einträge des Fensters je in eine Datei session_<von>_to_<bis>.md.
ARCHIV_ORDNER = "docs/kaizen/archive"
ARCHIV_MUSTER = "session_*.md"

# Bedeutung und Entscheidungsregeln: docs/kaizen/process.md (Reichweite, Ursache,
# Tätigkeit und Fehlgriff).
STUFE_WERTE = ("GEFANGEN", "DURCHGERUTSCHT")
DURCHGERUTSCHT = "DURCHGERUTSCHT"
GRENZE_WERTE = ("committet", "in Betrieb", "an den User")
GEFUNDEN_WERTE = ("USER", "REVIEW", "AUTOMATIK", "SELBST", "ANDERER AGENT")
TAETIGKEIT_WERTE = ("AUSSAGE", "AUFTRAG", "PRÜFURTEIL", "PROZESSCODE", "PRODUKTCODE", "DOKU",
                    "BETRIEB")
# In Prüfreihenfolge: Der erste zutreffende Wert gilt.
FEHLGRIFF_WERTE = ("SCHUTZ ENTFERNT", "PRÜFUNG UNTAUGLICH", "UNGEPRÜFT", "UNVOLLSTÄNDIG",
                   "ANDERE GRÖSSE", "REGEL VERFEHLT", "AUSFÜHRUNG", "SONSTIGES")
URSACHE_WERTE = ("WERKZEUG", "LÜCKE", "REGEL FALSCH", "NICHT IM KONTEXT",
                 "IM KONTEXT, NICHT ANGEWENDET", "SONSTIGES")
# Bei diesen Ursachen gibt es die Regel, um die es geht – der Anker nennt sie.
URSACHE_MIT_ANKER = ("REGEL FALSCH", "NICHT IM KONTEXT", "IM KONTEXT, NICHT ANGEWENDET")
# Das Werkzeug verhielt sich unerwartet, kein Denkfehler – also kein Fehlgriff.
URSACHE_OHNE_FEHLGRIFF = "WERKZEUG"
# Ist das falsche Erzeugnis das eigene Werkzeug, war es nicht die Ursache, sondern das Erzeugnis.
TAETIGKEIT_EIGENES_WERKZEUG = "PROZESSCODE"
NICHT_IM_KONTEXT = "NICHT IM KONTEXT"
PRINZIP_PRAEFIX = "KPI-"

_CM_ID = re.compile(r"CM-S\d+-\d+")
_SEIT = re.compile(r"S\d{3,}|\?")

STUFE_FEHLER = ("Stufe: seit und Grenze gehören genau zu DURCHGERUTSCHT – dort sind beide Pflicht "
                "(seit: S<NNN> oder ?; Grenze: {grenzen}), bei GEFANGEN fehlen beide.")
FEHLGRIFF_PFLICHT = ("Fehlgriff fehlt. Pflicht außer bei Ursache WERKZEUG; erlaubt, in "
                     "Prüfreihenfolge: {werte}.")
FEHLGRIFF_BEI_WERKZEUG = ("Fehlgriff entfällt bei Ursache WERKZEUG: Kein Denkfehler war beteiligt. "
                          "War doch einer beteiligt, ist die Ursache eine andere.")
WERKZEUG_BEI_PROZESSCODE = (
    "Ursache WERKZEUG passt nicht zu Tätigkeit PROZESSCODE: Das falsche Erzeugnis ist das eigene "
    "Werkzeug, beim Bau riss ein Schritt – Fehlgriff angeben (meist UNVOLLSTÄNDIG: Eingaben, an "
    "die beim Bau nicht gedacht war) und die Ursache nach dem Regelstand zur Bauzeit "
    "(docs/kaizen/process.md#KPR-ursache). Brach es nur, weil sich ein fremdes Werkzeug änderte, "
    "den Fall dem User vorlegen: Für ihn gibt es noch keine Ausnahme.")
ANKER_PFLICHT = ("Ursache {ursache} verlangt einen Anker: die Regel, um die es geht "
                 "(z. B. CGP-echtes-artefakt). Suchen: python3 -m prozesscode.anchors list")
ANKER_VERBOTEN = ("Ursache {ursache} trägt keinen Anker – es gibt keine Regel, die er nennen "
                  "könnte. Gibt es sie doch, passt eine der Ursachen {mit_anker}.")
ANKER_FORM = "Anker: '{anker}' hat nicht die Form eines Ankers (Präfix-slug, z. B. KPR-ursache)."
PRINZIP_NICHT_IM_KONTEXT = ("Anker: Prinzipien ({praefix}…) lädt jeder Session-Start, sie waren im "
                            "Kontext. Entweder die konkrete Regel nennen, die nicht geladen war, "
                            "oder Ursache IM KONTEXT, NICHT ANGEWENDET.")

# Altes Format: drei Tags vor der ID; neues: keine.
_BULLET = re.compile(r"^- \*\*(?:\[[^\]]+\] )*(LL-S\d+-\d+)", re.M)
_SESSION_HEADING = re.compile(r"^## Session (\d+)\b.*$", re.M)
# Nur das neue Format trägt Tätigkeit, Fehlgriff und den Anker der Ursache.
_KOPF_NEU = re.compile(r"\A- \*\*(LL-S\d+-\d+) – (.+?)\*\*[ \t]*$", re.M)
_FELD = r"^  {name}: (.+?)[ \t]*$"
# Der Anker steht direkt hinter dem Wert; was in der Klammer folgt (Beleg, Retro-Vermerk mit
# früherem Anker), gehört nicht dazu.
_URSACHE_ANKER = re.compile(
    r"^  Ursache: (?:" + "|".join(map(re.escape, URSACHE_WERTE)) + r") – (\S+)(?: \(|[ \t]*$)",
    re.M)


class Merkmale(NamedTuple):
    """Woran ein früherer gleicher Fall zu erkennen ist – nur im neuen Format vorhanden."""
    lid: str
    titel: str
    taetigkeit: str | None
    fehlgriff: str | None
    anker: str | None


def ll_path(root: Path | None = None) -> Path:
    return (root or repo_root()) / LL_FILE


def archiv_pfade(root: Path | None = None) -> list[Path]:
    """Die Archive der Learnings, älteste zuerst (die Namen beginnen mit der Session)."""
    return sorted(((root or repo_root()) / ARCHIV_ORDNER).glob(ARCHIV_MUSTER))


def cm_path(root: Path | None = None) -> Path:
    return (root or repo_root()) / CM_FILE


def entry_spans(text: str) -> dict[str, tuple[int, int]]:
    """LL-ID → (Start, Ende) im Text. Ein Eintrag endet vor der nächsten Leerzeile gefolgt
    von einem Bullet oder einer Überschrift – praktisch: vor dem nächsten Bullet/`## `."""
    treffer = list(_BULLET.finditer(text))
    spans = {}
    for i, match in enumerate(treffer):
        # Ein Eintrag endet am nächsten Bullet ODER an der nächsten Session-Überschrift –
        # je nachdem was früher kommt. Ohne die Überschrift schluckt der letzte Eintrag einer
        # Session die Überschrift der folgenden mit.
        grenzen = [len(text)]
        if i + 1 < len(treffer):
            grenzen.append(treffer[i + 1].start())
        if (naechste := _SESSION_HEADING.search(text, match.end())):
            grenzen.append(naechste.start())
        spans[match.group(1)] = (match.start(), min(grenzen))
    return spans


def get(text: str, lid: str) -> str | None:
    span = entry_spans(text).get(lid)
    return text[span[0]:span[1]].rstrip() if span else None


def _feld(eintrag: str, name: str) -> str | None:
    treffer = re.search(_FELD.format(name=name), eintrag, re.M)
    return treffer.group(1) if treffer else None


def merkmale(eintrag: str) -> Merkmale | None:
    """Merkmale eines Eintrags (Text wie von `get`); None für das alte Format."""
    kopf = _KOPF_NEU.search(eintrag)
    if kopf is None:
        return None
    anker = _URSACHE_ANKER.search(eintrag)
    return Merkmale(lid=kopf.group(1), titel=kopf.group(2),
                    taetigkeit=_feld(eintrag, "Tätigkeit"),
                    fehlgriff=_feld(eintrag, "Fehlgriff"),
                    anker=anker.group(1) if anker else None)


def merkmale_aller(texte: list[str]) -> tuple[list[Merkmale], int]:
    """Merkmale aller Einträge im neuen Format, in Lesefolge, und die Zahl der alten."""
    neu, alt = [], 0
    for text in texte:
        for start, ende in entry_spans(text).values():
            if (m := merkmale(text[start:ende])) is None:
                alt += 1
            else:
                neu.append(m)
    return neu, alt


def filtere(eintraege: list[Merkmale], *, anker: str | None = None,
            fehlgriff: str | None = None, taetigkeit: str | None = None) -> list[Merkmale]:
    """Die Einträge, die in jedem angegebenen Merkmal übereinstimmen."""
    gesucht = {"anker": anker, "fehlgriff": fehlgriff, "taetigkeit": taetigkeit}
    return [m for m in eintraege
            if all(getattr(m, feld) == wert for feld, wert in gesucht.items() if wert)]


def next_id(text: str, session: int) -> str:
    belegt = [
        int(m.group(1))
        for lid in entry_spans(text)
        if (m := re.fullmatch(rf"LL-S0*{session}-(\d+)", lid))
    ]
    return f"LL-S{session:03d}-{max(belegt, default=0) + 1}"


def _pruefe(name: str, wert: str, erlaubt: tuple[str, ...]) -> None:
    if wert not in erlaubt:
        raise ValueError(f"{name}: '{wert}' ist nicht zulässig. Erlaubt: {', '.join(erlaubt)}")


def cm_ids(text: str) -> set[str]:
    """Die IDs aller Maßnahmen in `countermeasures.md` – nur Überschriften, nicht Erwähnungen.

    Eine im Fließtext genannte ID belegt keine Existenz; zählte sie mit, ginge jeder
    Verweis auf eine gelöschte Maßnahme als gültig durch.
    """
    return set(re.findall(r"^#{2,3} (CM-S\d+-\d+)", text, re.M))


def cm_nennt(text: str, cm_id: str, lid: str) -> bool:
    """Nennt der Eintrag `cm_id` die LL-ID `lid`? Der Eintrag reicht bis zur nächsten
    Überschrift jeder Ebene – ein Vermerk an der Nachbar-Maßnahme zählt nicht."""
    kopf = re.search(rf"^#{{2,3}} {re.escape(cm_id)}\b.*$", text, re.M)
    if kopf is None:
        return False
    naechste = re.compile(r"^#{1,6}\s", re.M).search(text, kopf.end())
    block = text[kopf.end():naechste.start() if naechste else len(text)]
    # \b hinter der ID: LL-S999-12 ist nicht LL-S999-1.
    return re.search(rf"\b{re.escape(lid)}\b", block) is not None


PROCESS_FILE = "docs/kaizen/process.md"
_BRUCHSTELLEN = "KPR-bruchstellen"


def process_path(root: Path | None = None) -> Path:
    return (root or repo_root()) / PROCESS_FILE


def bruchstellen_massnahmen(process_text: str) -> dict[str, list[str]]:
    """Fehlgriff → Maßnahmen der Bruchstelle, aus der letzten Spalte der Tabelle `KPR-bruchstellen`.

    Die Zuordnung lebt nur dort; leer, wenn Anker oder Tabelle fehlen – der Aufrufer meldet das.
    """
    try:
        text = doc.abschnitt(_BRUCHSTELLEN, process_text)
    except KeyError:
        return {}
    zuordnung: dict[str, list[str]] = {}
    for zeile in text.splitlines():
        if not zeile.startswith("|"):
            continue
        zellen = [z.strip() for z in zeile.split("|")[1:-1]]
        if zellen[0] in FEHLGRIFF_WERTE and (ids := cm_erwaehnt(zellen[-1])):
            zuordnung[zellen[0]] = ids
    return zuordnung


def cm_erwaehnt(text: str) -> list[str]:
    """Die CM-IDs, die ein Freitext nennt, in Reihenfolge und ohne Dubletten."""
    return list(dict.fromkeys(_CM_ID.findall(text)))


def _pruefe_cm_bezug(cm_bezug: str | None) -> str:
    """Gibt den normalisierten Bezug zurück ('' = keiner)."""
    wert = (cm_bezug or "").strip()
    if wert and not _CM_ID.fullmatch(wert):
        raise ValueError(
            f"CM-Bezug: '{wert}' ist keine CM-ID. Freitext ist unzulässig – er benennt keine "
            f"Maßnahme; eine fehlende wird vorher angelegt."
        )
    return wert


def _stufe(stufe: str, seit: str | None, grenze: str | None) -> str:
    _pruefe("Stufe", stufe, STUFE_WERTE)
    durchgerutscht = stufe == DURCHGERUTSCHT
    vollstaendig = (bool(seit and _SEIT.fullmatch(seit.strip()))
                    and grenze in GRENZE_WERTE)
    if durchgerutscht != vollstaendig or (not durchgerutscht and (seit or grenze)):
        raise ValueError(STUFE_FEHLER.format(grenzen=" | ".join(GRENZE_WERTE)))
    return f"{stufe} seit {seit.strip()} ({grenze})" if durchgerutscht else stufe


def _pruefe_fehlgriff(ursache: str, fehlgriff: str | None, taetigkeit: str) -> None:
    if ursache == URSACHE_OHNE_FEHLGRIFF and taetigkeit == TAETIGKEIT_EIGENES_WERKZEUG:
        raise ValueError(WERKZEUG_BEI_PROZESSCODE)
    if ursache == URSACHE_OHNE_FEHLGRIFF:
        if fehlgriff:
            raise ValueError(FEHLGRIFF_BEI_WERKZEUG)
        return
    if not fehlgriff:
        raise ValueError(FEHLGRIFF_PFLICHT.format(werte=", ".join(FEHLGRIFF_WERTE)))
    _pruefe("Fehlgriff", fehlgriff, FEHLGRIFF_WERTE)


def _pruefe_anker(ursache: str, anker: str | None) -> None:
    if ursache not in URSACHE_MIT_ANKER:
        if anker:
            raise ValueError(ANKER_VERBOTEN.format(ursache=ursache,
                                                   mit_anker=", ".join(URSACHE_MIT_ANKER)))
        return
    if not anker:
        raise ValueError(ANKER_PFLICHT.format(ursache=ursache))
    if not ist_anker(anker):
        raise ValueError(ANKER_FORM.format(anker=anker))
    if ursache == NICHT_IM_KONTEXT and anker.startswith(PRINZIP_PRAEFIX):
        raise ValueError(PRINZIP_NICHT_IM_KONTEXT.format(praefix=PRINZIP_PRAEFIX))


def format_entry(lid: str, *, titel: str, quelle: str, stufe: str, gefunden_durch: str,
                 ursache: str, beleg: str, was: str, warum: str, behandelt: str,
                 taetigkeit: str, fehlgriff: str | None = None, anker: str | None = None,
                 seit: str | None = None, grenze: str | None = None,
                 durchgelassen_von: str | None = None, cm_bezug: str | None = None) -> str:
    """Baut einen formatgetreuen Learning-Bullet aus geprüften Feldern."""
    eintrag_felder.pruefe_quelle(quelle, kombinierbar=False)
    stufe_zeile = _stufe(stufe, seit, grenze)
    _pruefe("Gefunden durch", gefunden_durch, GEFUNDEN_WERTE)
    _pruefe("Tätigkeit", taetigkeit, TAETIGKEIT_WERTE)
    _pruefe("Ursache", ursache, URSACHE_WERTE)
    _pruefe_fehlgriff(ursache, fehlgriff, taetigkeit)
    _pruefe_anker(ursache, anker)
    for name, wert in (("Titel", titel), ("Beleg", beleg), ("Was", was), ("Warum", warum),
                       ("Behandelt", behandelt)):
        if not wert.strip():
            raise ValueError(f"{name} darf nicht leer sein.")
    bezug = _pruefe_cm_bezug(cm_bezug)

    gefunden = gefunden_durch + (f"; durchgelassen von: {durchgelassen_von.strip()}"
                                 if durchgelassen_von and durchgelassen_von.strip() else "")
    ursache_zeile = ursache + (f" – {anker}" if anker else "") + f" (geprüft: {beleg.strip()})"
    return (
        f"- **{lid} – {titel.strip()}**\n"
        f"  Quelle: {quelle.strip()}\n"
        f"  Stufe: {stufe_zeile}\n"
        f"  Gefunden durch: {gefunden}\n"
        f"  Tätigkeit: {taetigkeit}\n"
        + (f"  Fehlgriff: {fehlgriff}\n" if fehlgriff else "")
        + f"  Ursache: {ursache_zeile}\n"
        f"  Was: {was.strip()}\n"
        f"  Warum: {warum.strip()}\n"
        f"  Behandelt: {behandelt.strip()}\n"
        + (f"  CM-Bezug: {bezug}\n" if bezug else "")
    )


def session_heading_span(text: str, session: int) -> tuple[int, int] | None:
    """(Start, Ende) des Abschnitts dieser Session – Ende = vor der nächsten Überschrift."""
    for match in _SESSION_HEADING.finditer(text):
        if int(match.group(1)) != session:
            continue
        naechste = _SESSION_HEADING.search(text, match.end())
        return match.start(), naechste.start() if naechste else len(text)
    return None


def add(text: str, session: int, heute: str | None = None, **felder) -> tuple[str, str]:
    """Hängt ein Learning an den Abschnitt dieser Session an (legt ihn bei Bedarf an)."""
    lid = next_id(text, session)
    bullet = format_entry(lid, **felder)
    span = session_heading_span(text, session)

    if span is None:
        datum = heute or date.today().isoformat()
        neu = f"{text.rstrip(chr(10))}\n\n## Session {session} – {datum}\n\n{bullet}"
        return neu, lid

    start, ende = span
    abschnitt = text[start:ende].rstrip("\n")
    return text[:start] + abschnitt + "\n\n" + bullet + text[ende:], lid


def laufende_session(root: Path | None = None) -> int:
    """Nummer der laufenden Session (Mechanik: `repo_kontext.current_session`)."""
    session = current_session(root or repo_root())
    if session is None:
        raise ValueError("Session-Nummer nicht bestimmbar – kein Commit 'Session <NNN>: …' "
                         "in der Historie.")
    return session
