"""`?.` in einer Kette, die in `.Should()` endet, in C#-Tests (blockierend).

Warum (LL-S150-1): Ein Review-Fix machte aus `ContentType!.MediaType.Should()` die Form
`ContentType?.MediaType.Should()`. Ist der Header null, bricht `?.` die ganze Kette ab – die
Assertion läuft nie, der Test bleibt grün. Weder Orchestrator noch zwei Auditoren-Runden sahen es.
Die Regel steht in coding-guideline-csharp.md (Anker CGC-null-conditional-assertion); dieser
Check erzwingt sie, weil der Fehler beim Lesen unsichtbar ist.

Erkannt wird ein `?.`, auf das bis zum `Should()` nur Bestandteile derselben Kette folgen
(Bezeichner, Punkte, Aufrufe, Indexer, Typargumente, `!`). Eine schließende Klammer davor beendet
die Kette – `(x?.Y).Should()` ist die erlaubte Form, null läuft dort in die Assertion.
"""
import re

from .common import HookInput

_KETTE_BIS_SHOULD = re.compile(
    r"\?\.(?:(?:\w+|\([^()]*\)|\[[^\[\]]*\]|<[^<>()]*>|!|\??\.)*\.)?Should\(\)"
)


def check(inp: HookInput) -> list[str]:
    if not (inp.is_cs and inp.is_test):
        return []
    zeilen = [str(nummer) for nummer, zeile in enumerate(inp.new_content.split("\n"), start=1)
              if _KETTE_BIS_SHOULD.search(zeile)]
    return [MELDUNG.format(zeilen=", ".join(zeilen))] if zeilen else []


MELDUNG = (
    "⛔ `?.` in einer Kette bis `.Should()` – die Assertion entfällt bei null (blockierend).\n"
    "Zeile(n) im neuen Text dieses Edits: {zeilen}\n"
    "Den Wert klammern, damit null in die Assertion läuft: `(x?.Y).Should()…` statt "
    "`x?.Y.Should()…`. Regel: docs/guidelines/coding-guideline-csharp.md#CGC-null-conditional-assertion"
)
