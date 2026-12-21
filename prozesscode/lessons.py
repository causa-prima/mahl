#!/usr/bin/env python3
"""Zugriff auf einzelne Learnings – lesen, suchen und erfassen.

Statt `docs/kaizen/lessons_learned.md` ganz zu lesen, um einen Eintrag zu sehen oder einen
neuen anzuhängen. Der neue Eintrag entsteht formatgetreu; die Bedeutung der Felder steht in
`docs/kaizen/process.md`, das Format im Header der Datei.

`get` und `list` lesen die aktuelle Datei und die Archive (docs/kaizen/archive/session_*.md).
`list` sucht einen früheren gleichen Fall über Merkmale statt Wörter – eine Wiederholung
wechselt oft den Gegenstand, nicht aber Regel, Fehlgriff und Tätigkeit. Die Merkmale trägt nur
das Format ab S156; ältere Einträge zählt `list` und nennt ihre Zahl.

Beispiele:
  python3 -m prozesscode.lessons get LL-S113-1
  python3 -m prozesscode.lessons list --anker KPI-kommunikation --fehlgriff UNGEPRÜFT
  python3 -m prozesscode.lessons add --titel "…" --quelle Orchestrator \\
      --stufe DURCHGERUTSCHT --seit S157 --grenze committet --gefunden-durch REVIEW \\
      --taetigkeit DOKU --fehlgriff UNVOLLSTÄNDIG \\
      --ursache "IM KONTEXT, NICHT ANGEWENDET" --anker KPI-kommunikation \\
      --beleg "…" --was "…" --warum "…" --behandelt "…"
"""
import argparse
import sys


from . import anchors
from ._cli import Parser
from .lessons_entry import (  # noqa: E402
    FEHLGRIFF_WERTE,
    GEFUNDEN_WERTE,
    GRENZE_WERTE,
    STUFE_WERTE,
    TAETIGKEIT_WERTE,
    URSACHE_MIT_ANKER,
    URSACHE_WERTE,
    add,
    archiv_pfade,
    bruchstellen_massnahmen,
    cm_erwaehnt,
    cm_ids,
    cm_nennt,
    cm_path,
    filtere,
    get,
    laufende_session,
    ll_path,
    merkmale_aller,
    process_path,
)

ANKER_FEHLT = ("Anker: '{anker}' ist nirgends im Repo definiert. Suchen: "
               "python3 -m prozesscode.anchors list")
CM_BEZUG_FEHLT = ("CM-Bezug: '{bezug}' existiert nicht in docs/kaizen/countermeasures.md. Die "
                  "richtige ID nennen; fehlt die Maßnahme noch, zuerst anlegen (Status OFFEN mit "
                  "Termin, wenn sie nicht bis Session-Ende steht).")
VERMERK_FEHLT = ("CM-Bezug: {cm_id} nennt {lid} noch nicht. Erst dort vermerken – Rückfall oder "
                 "neue Maßnahme, mit der ID {lid} (docs/kaizen/process.md, Reaktion auf einen "
                 "Defekt) –, dann erneut erfassen.")
BEHANDELT_UNBEKANNT = ("Behandelt: {ids} gibt es nicht in docs/kaizen/countermeasures.md. "
                       "Vorhandene Maßnahmen: python3 -m prozesscode.cm list")
NICHT_GEFUNDEN = "Nicht gefunden (lessons_learned.md und Archive): {ids}"
TREFFER = "{lid} – {titel}  [{taetigkeit} · {fehlgriff} · {anker}]"
KEINE_TREFFER = "Keine Treffer."
UMFANG = ("Durchsucht: {neu} Einträge im neuen Format ({von}–{bis}) aus lessons_learned.md und "
          "den Archiven; {alt} ältere Einträge ohne diese Felder nicht durchsucht.")
UMFANG_LEER = ("Durchsucht: keine Einträge im neuen Format; {alt} ältere Einträge ohne diese "
               "Felder nicht durchsucht.")
FEHLT = "–"
BRUCHSTELLE_HINWEIS = ("Hinweis: Fehlgriff {fehlgriff} ist eine Bruchstelle der Aussagekette – "
                       "Maßnahme {ids} (docs/kaizen/process.md#KPR-bruchstellen). Ist der Fall "
                       "ein Rückfall, dort vermerken (python3 -m prozesscode.cm get {erste}) und "
                       "im Eintrag `CM-Bezug: {erste}` ergänzen; sonst nichts zu tun.")
BRUCHSTELLEN_UNLESBAR = ("Hinweis: Tabelle KPR-bruchstellen in docs/kaizen/process.md nicht "
                         "lesbar – ob der Fall ein Rückfall einer Bruchstellen-Maßnahme ist, "
                         "selbst prüfen und die Tabelle (Spalte „Maßnahme\") reparieren.")


def _bestand() -> list[str]:
    """Archive, älteste zuerst, dann die aktuelle Datei."""
    return [p.read_text(encoding="utf-8") for p in [*archiv_pfade(), ll_path()]]


def cmd_get(args) -> int:
    texte = _bestand()
    fehlend = []
    for i, lid in enumerate(args.ids):
        eintrag = next((e for text in reversed(texte) if (e := get(text, lid))), None)
        if eintrag is None:
            fehlend.append(lid)
            continue
        if i:
            print()
        print(eintrag)
    if fehlend:
        print(NICHT_GEFUNDEN.format(ids=", ".join(fehlend)), file=sys.stderr)
        return 1
    return 0


def _session(lid: str) -> int:
    return int(lid.split("-")[1].removeprefix("S"))


def cmd_list(args) -> int:
    neu, alt = merkmale_aller(_bestand())
    treffer = filtere(neu, anker=args.anker, fehlgriff=args.fehlgriff, taetigkeit=args.taetigkeit)
    for m in treffer:
        print(TREFFER.format(lid=m.lid, titel=m.titel, taetigkeit=m.taetigkeit or FEHLT,
                             fehlgriff=m.fehlgriff or FEHLT, anker=m.anker or FEHLT))
    if not treffer:
        print(KEINE_TREFFER)
    if neu:
        sessions = [_session(m.lid) for m in neu]
        print(UMFANG.format(neu=len(neu), von=f"S{min(sessions):03d}",
                            bis=f"S{max(sessions):03d}", alt=alt))
    else:
        print(UMFANG_LEER.format(alt=alt))
    return 0


def _pruefe_massnahmen(bezug: str | None, behandelt: str, lid: str) -> None:
    """Jede genannte Maßnahme muss es geben, und die unter CM-Bezug muss den Eintrag schon
    nennen: Der Bezug behauptet einen Vermerk, und die Reaktion verlangt ihn vor dem Eintrag
    (process.md, Reaktion auf einen Defekt). Eine bloße Erwähnung in `Behandelt` behauptet
    keinen – sie muss nur existieren."""
    bezug = (bezug or "").strip()
    erwaehnt = cm_erwaehnt(behandelt)
    if not bezug and not erwaehnt:
        return
    text = cm_path().read_text(encoding="utf-8")
    bekannt = cm_ids(text)
    if bezug:
        if bezug not in bekannt:
            raise ValueError(CM_BEZUG_FEHLT.format(bezug=bezug))
        if not cm_nennt(text, bezug, lid):
            raise ValueError(VERMERK_FEHLT.format(cm_id=bezug, lid=lid))
    if unbekannt := [cm_id for cm_id in erwaehnt if cm_id not in bekannt]:
        raise ValueError(BEHANDELT_UNBEKANNT.format(ids=", ".join(unbekannt)))


def _pruefe_anker_existenz(anker: str | None) -> None:
    """Die Form prüft das Modul; ob es den Abschnitt gibt, nur der Bestand."""
    if anker and anker.strip() not in anchors.index(anchors.lies_bestand()):
        raise ValueError(ANKER_FEHLT.format(anker=anker.strip()))


def cmd_add(args) -> int:
    _pruefe_anker_existenz(args.anker)
    path = ll_path()
    neu, lid = add(
        path.read_text(encoding="utf-8"),
        args.session or laufende_session(),
        titel=args.titel,
        quelle=args.quelle,
        stufe=args.stufe,
        seit=args.seit,
        grenze=args.grenze,
        gefunden_durch=args.gefunden_durch,
        durchgelassen_von=args.durchgelassen_von,
        taetigkeit=args.taetigkeit,
        fehlgriff=args.fehlgriff,
        ursache=args.ursache,
        anker=args.anker,
        beleg=args.beleg,
        was=args.was,
        warum=args.warum,
        behandelt=args.behandelt,
        cm_bezug=args.cm_bezug,
    )
    # Nach der Formprüfung, vor dem Schreiben: Erst hier steht die ID fest, die der Vermerk nennt.
    _pruefe_massnahmen(args.cm_bezug, args.behandelt, lid)
    path.write_text(neu, encoding="utf-8")
    print(f"✓ {lid} erfasst.")
    if not args.cm_bezug:
        _bruchstellen_hinweis(args.fehlgriff)
    return 0


def _bruchstellen_hinweis(fehlgriff: str | None) -> None:
    """Nennt die Maßnahme der Bruchstelle – nicht sperrend, nicht jeder Fall ist ein Rückfall."""
    text = process_path().read_text(encoding="utf-8")  # pragma: no mutate – UTF-8 ist auch die Vorgabe, äquivalent
    zuordnung = bruchstellen_massnahmen(text)
    if not zuordnung:
        print(BRUCHSTELLEN_UNLESBAR)
    elif fehlgriff in zuordnung:
        ids = zuordnung[fehlgriff]
        print(BRUCHSTELLE_HINWEIS.format(fehlgriff=fehlgriff, ids=", ".join(ids), erste=ids[0]))


def main() -> None:
    parser = Parser(
        description="Einzelne Learnings lesen und erfassen.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="befehl", required=True)

    p_get = sub.add_parser("get", help="Volltext eines oder mehrerer Learnings, auch archivierter")
    p_get.add_argument("ids", nargs="+", metavar="LL-ID")
    p_get.set_defaults(func=cmd_get)

    p_list = sub.add_parser("list", help="früheren gleichen Fall suchen: Einträge ab S156, die "
                            "in allen angegebenen Merkmalen übereinstimmen")
    p_list.add_argument("--anker", help="die Regel aus der Ursache, z. B. KPI-kommunikation")
    p_list.add_argument("--fehlgriff", choices=FEHLGRIFF_WERTE)
    p_list.add_argument("--taetigkeit", choices=TAETIGKEIT_WERTE)
    p_list.set_defaults(func=cmd_list)

    p_add = sub.add_parser("add", help="neues Learning erfassen")
    p_add.add_argument("--titel", required=True)
    p_add.add_argument("--quelle", required=True, help="User | Subagent | Orchestrator")
    p_add.add_argument("--stufe", required=True, choices=STUFE_WERTE)
    p_add.add_argument("--seit", metavar="S<NNN>|?", help="nur bei DURCHGERUTSCHT, dort Pflicht")
    p_add.add_argument("--grenze", choices=GRENZE_WERTE, help="nur bei DURCHGERUTSCHT, dort Pflicht")
    p_add.add_argument("--gefunden-durch", dest="gefunden_durch", required=True,
                       choices=GEFUNDEN_WERTE)
    p_add.add_argument("--durchgelassen-von", dest="durchgelassen_von",
                       help="wo erkennbar: der Schritt, der es hätte finden müssen")
    p_add.add_argument("--taetigkeit", required=True, choices=TAETIGKEIT_WERTE,
                       help="wobei das falsche Ergebnis zuerst entstand")
    # Wertebereich und Pflicht hängen an der Ursache – das prüft lessons_entry mit Begründung.
    p_add.add_argument("--fehlgriff", help="in Prüfreihenfolge, der erste zutreffende: "
                       + " | ".join(FEHLGRIFF_WERTE) + ". Entfällt bei Ursache WERKZEUG.")
    p_add.add_argument("--ursache", required=True, choices=URSACHE_WERTE)
    p_add.add_argument("--anker", help="die Regel, um die es geht – Pflicht bei "
                       + " | ".join(URSACHE_MIT_ANKER) + ", sonst nicht erlaubt")
    p_add.add_argument("--beleg", required=True, help="woran die Ursache am Log geprüft ist")
    p_add.add_argument("--was", required=True, help="falsches Ergebnis und Folgen")
    p_add.add_argument("--warum", required=True, help="wie es dazu kam, ein bis zwei Sätze")
    p_add.add_argument("--behandelt", required=True,
                       help="Fix-Commit / Maßnahme | Rückfall an CM-… | "
                            "begründet keine: <Grund>")
    p_add.add_argument("--cm-bezug", dest="cm_bezug", metavar="CM-ID",
                       help="optional: die Maßnahme, an der der Rückfall vermerkt oder die neue "
                            "Maßnahme angelegt ist – sie muss die neue LL-ID schon nennen.")
    p_add.add_argument("--session", type=int, help="überschreibt die erkannte Session-Nummer")
    p_add.set_defaults(func=cmd_add)

    args = parser.parse_args()
    try:
        sys.exit(args.func(args))
    except ValueError as fehler:
        print(f"✗ {fehler}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
