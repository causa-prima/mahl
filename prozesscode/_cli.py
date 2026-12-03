"""Gemeinsamer Parser der Prozess-Werkzeuge: abgekürzte und wiederholte Einzelwert-Optionen
werden abgewiesen.

argparse nimmt standardmäßig jedes eindeutige Präfix einer Option an. So lief `obs set
--beobachtung` still als `--beobachtung-anhängen` und hängte Text an, statt ihn zu ersetzen.
Mit `allow_abbrev=False` scheitert ein solcher Aufruf laut.

Ebenso lässt argparse bei einer zweimal angegebenen Einzelwert-Option still den letzten Wert
gelten. So maß `mutmut-run --mutate a --mutate b` nur b, und das Verdikt sah nach beiden aus.
Darum speichert hier jede Option mit Einzelwert über `_EinmalWert`, das eine zweite Angabe
abweist. Wiederholbar bleibt, was das Werkzeug ausdrücklich so baut (`action="append"`,
`"count"`, Schalter).

Unterbefehl-Parser erzeugt argparse mit der Klasse des Elternparsers, sie erben beides.
`tests/test_cli_konventionen.py` verbietet direkte `ArgumentParser`-Aufrufe unter `prozesscode/`.
"""
import argparse

MEHRFACH = ("{option} mehrfach angegeben – argparse ließe still nur den letzten Wert gelten. "
            "Einmal angeben; mehrere Werte nimmt ein Werkzeug nur, wo seine Hilfe (--help) es sagt.")


class _EinmalWert(argparse._StoreAction):
    """Speichert wie `store`, weist aber eine zweite Angabe derselben Option ab."""

    def __call__(self, parser, namespace, values, option_string=None):
        if option_string is not None:
            if self.dest in parser.gesehene_optionen:
                parser.error(MEHRFACH.format(option=option_string))
            parser.gesehene_optionen.add(self.dest)
        super().__call__(parser, namespace, values, option_string)


class Parser(argparse.ArgumentParser):
    def __init__(self, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(**kwargs)
        self.gesehene_optionen: set[str] = set()
        # `None` ist argparse' Schlüssel für die Vorgabe-Aktion, also `store` ohne Angabe.
        self.register("action", None, _EinmalWert)
        self.register("action", "store", _EinmalWert)

    def parse_known_args(self, args=None, namespace=None):
        # Je Aufruf neu zählen: Tests und Werkzeuge parsen mit demselben Parser mehrfach.
        self.gesehene_optionen = set()
        return super().parse_known_args(args, namespace)
