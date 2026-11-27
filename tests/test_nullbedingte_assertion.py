"""Tests für checks/nullbedingte_assertion.py – kein `?.` in einer Kette, die in `.Should()` endet.

LL-S150-1: `ContentType?.MediaType.Should().Be("text/html")` prüfte bei fehlendem Header gar
nichts – `?.` bricht die ganze Kette samt Assertion ab. Erlaubt ist die geklammerte Form
`(ContentType?.MediaType).Should()`, bei der null in die Assertion läuft
(Regel: docs/guidelines/coding-guideline-csharp.md, Anker CGC-null-conditional-assertion).
"""
from pathlib import Path

import pytest

from conftest import make_input
from prozesscode.hooks.checks import nullbedingte_assertion as na

CS_TEST = "Server.Tests/SpaHostingTests.cs"


@pytest.mark.parametrize("zeile", [
    'response.Content.Headers.ContentType?.MediaType.Should().Be("text/html");',
    "ergebnis?.Should().BeNull();",
    'liste?.Items[0].Name.Should().Be("Salz");',
    "quelle?.Hole(1, 2).Wert.Should().Be(3);",
    "x?.A?.B.Should().Be(1);",
    'ergebnis.Should().Satisfy(e => e?.Name.Should().Be("Salz"));',
])
def test_kette_mit_nullbedingtem_zugriff_bis_should_wird_abgewiesen(zeile):
    # Given
    inp = make_input(CS_TEST, f"        {zeile}\n")
    # When
    meldungen = na.check(inp)
    # Then
    assert meldungen == [na.MELDUNG.format(zeilen="1")]


@pytest.mark.parametrize("zeile", [
    '(response.Content.Headers.ContentType?.MediaType).Should().Be("text/html");',
    "var name = person?.Name;",
    "name.Should().Be(\"Salz\");",
    "(liste?.Items[0].Name).Should().BeNull();",
])
def test_geklammerte_oder_getrennte_formen_passieren(zeile):
    inp = make_input(CS_TEST, f"        {zeile}\n")
    assert na.check(inp) == []


def test_jede_betroffene_zeile_wird_genannt():
    # Given
    inhalt = "// Given\nx?.A.Should().Be(1);\nok.Should().Be(2);\ny?.B.Should().Be(3);\n"
    # When
    meldungen = na.check(make_input(CS_TEST, inhalt))
    # Then
    assert meldungen == [na.MELDUNG.format(zeilen="2, 4")]


@pytest.mark.parametrize("pfad", [
    "Server/Api/Endpoints.cs",
    "Client/src/pages/RecipesPage.test.tsx",
])
def test_nur_csharp_tests_werden_geprueft(pfad):
    inp = make_input(pfad, "x?.A.Should().Be(1);\n")
    assert na.check(inp) == []


def test_der_bestand_der_csharp_tests_ist_frei():
    """Echtes Artefakt statt Fixture: Kein bestehender Test darf fälschlich anschlagen – auch
    nicht die geklammerte Form in SpaHostingTests.cs, die den Fall von LL-S150-1 behebt."""
    dateien = sorted(Path("Server.Tests").rglob("*.cs"))
    assert dateien, "Server.Tests nicht gefunden – Test läuft nicht vom Repo-Wurzelverzeichnis"
    treffer = {str(d): na.check(make_input(str(d), d.read_text(encoding="utf-8")))
               for d in dateien}
    assert {d: m for d, m in treffer.items() if m} == {}
