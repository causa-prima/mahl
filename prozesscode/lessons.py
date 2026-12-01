#!/usr/bin/env python3
"""Zugriff auf einzelne Learnings – lesen und erfassen.

Statt `docs/kaizen/lessons_learned.md` ganz zu lesen, um einen Eintrag zu sehen oder einen
neuen anzuhängen. Der neue Eintrag entsteht formatgetreu; die Bedeutung der Felder steht in
`docs/kaizen/process.md`, das Format im Header der Datei.

Beispiele:
  python3 -m prozesscode.lessons get LL-S113-1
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
    CM_BEZUG_NEU,
    FEHLGRIFF_WERTE,
    GEFUNDEN_WERTE,
    GRENZE_WERTE,
    STUFE_WERTE,
    TAETIGKEIT_WERTE,
    URSACHE_MIT_ANKER,
    URSACHE_WERTE,
    add,
    cm_erwaehnt,
    cm_ids,
    cm_nennt,
    cm_path,
    get,
    laufende_session,
    ll_path,
)

ANKER_FEHLT = ("Anker: '{anker}' ist nirgends im Repo definiert. Suchen: "
               "python3 -m prozesscode.anchors list")
CM_BEZUG_FEHLT = ("CM-Bezug: '{bezug}' existiert nicht in docs/kaizen/countermeasures.md. "
                  "Entweder die richtige ID nennen oder '" + CM_BEZUG_NEU + "', wenn die "
                  "Maßnahme erst noch entstehen muss.")
VERMERK_FEHLT = ("CM-Bezug: {cm_id} nennt {lid} noch nicht. Erst dort vermerken – Rückfall oder "
                 "neue Maßnahme, mit der ID {lid} (docs/kaizen/process.md, Reaktion auf einen "
                 "Defekt) –, dann erneut erfassen.")
BEHANDELT_UNBEKANNT = ("Behandelt: {ids} gibt es nicht in docs/kaizen/countermeasures.md. "
                       "Vorhandene Maßnahmen: python3 -m prozesscode.cm list")


def cmd_get(args) -> int:
    text = ll_path().read_text(encoding="utf-8")
    fehlend = []
    for i, lid in enumerate(args.ids):
        eintrag = get(text, lid)
        if eintrag is None:
            fehlend.append(lid)
            continue
        if i:
            print()
        print(eintrag)
    if fehlend:
        print(f"Nicht gefunden: {', '.join(fehlend)}", file=sys.stderr)
        return 1
    return 0


def _pruefe_massnahmen(bezug: str | None, behandelt: str, lid: str) -> None:
    """Jede genannte Maßnahme muss es geben, und die unter CM-Bezug muss den Eintrag schon
    nennen: Der Bezug behauptet einen Vermerk, und die Reaktion verlangt ihn vor dem Eintrag
    (process.md, Reaktion auf einen Defekt). Eine bloße Erwähnung in `Behandelt` behauptet
    keinen – sie muss nur existieren."""
    bezug = (bezug or "").strip()
    erwaehnt = cm_erwaehnt(behandelt)
    if bezug in ("", CM_BEZUG_NEU) and not erwaehnt:
        return
    text = cm_path().read_text(encoding="utf-8")
    bekannt = cm_ids(text)
    if bezug not in ("", CM_BEZUG_NEU):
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
    if args.cm_bezug and args.cm_bezug.strip() == CM_BEZUG_NEU:
        print("  ⚠ CM-Bezug 'neu' – die Maßnahme muss noch entstehen "
              "(spätestens in der nächsten Retro nach countermeasures.md übertragen).")
    return 0


def main() -> None:
    parser = Parser(
        description="Einzelne Learnings lesen und erfassen.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="befehl", required=True)

    p_get = sub.add_parser("get", help="Volltext eines oder mehrerer Learnings")
    p_get.add_argument("ids", nargs="+", metavar="LL-ID")
    p_get.set_defaults(func=cmd_get)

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
                       help="Fix-Commit / Maßnahme | Rückfall an CM-… | keine Pflicht "
                            "(gefangen, erstmals) | begründet keine: <Grund>")
    p_add.add_argument("--cm-bezug", dest="cm_bezug", metavar="CM-ID|neu",
                       help=f"optional: die Maßnahme, an der der Rückfall vermerkt ist, oder "
                            f"'{CM_BEZUG_NEU}', wenn sie erst entstehen muss.")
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
