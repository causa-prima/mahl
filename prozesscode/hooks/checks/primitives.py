"""
Primitive-Obsession-Check: Nackte Built-in-Typen in Domain-Code.

check_blocking: Properties mit nackten Primitives – blockierend (fast immer falsch).
             Dazu Parameter mit nackten Primitives, aber **nur in Entities** (s.u.).
check_nonblocking: Parameter mit nackten Primitives außerhalb von Entities – Hinweis.

Warum die Unterscheidung (Drei-Ebenen-Regel,
`docs/guidelines/coding-guideline-csharp.md#CGC-primitive-obsession`): In
`Server/Domain/` liegen zwei Ebenen mit gegensätzlicher Regel.

  - **Constraint-/Domänentyp** (`NonEmptyNormalizedString`, `IngredientName`): `Create()` nimmt
    Primitives – das *ist* die Validierungsebene. Ein Blocken wäre hier schlicht falsch.
  - **Entity** (`Ingredient`): `Create()` nimmt ausschließlich Domänentypen. Ein rohes
    `Guid`/`string` ist die Verletzung, die dieser Check fangen soll.

Mechanisch getrennt an der `Value`-Property: Ein Typ, der seinen gekapselten Wert über
`public <primitive> Value` freigibt, ist die Kapselung selbst und darf Primitives annehmen.
Fehlt sie, ist der Typ ein Aggregat aus anderen Typen – dort ist ein Primitive ein Leck.
Der Bestand belegt die Trennschärfe: `NonEmptyNormalizedString` hat `Value`, `Ingredient` nicht.
"""
import re
from collections import Counter
from pathlib import Path

from .common import HookInput, repo_relativ, stand_in_git

PRIMITIVE_TYPES = r'(?:string|int|long|double|float|decimal|bool|Guid|uint|short|byte)'
# Beide Property-Formen: `{ get; … }` und expression-bodied `=>`. Die zweite fehlte bis S119 –
# Domain-Typen nutzen durchweg `=>`, der Check lief dort faktisch ins Leere.
PROPERTY_PATTERN = re.compile(
    rf'\bpublic\s+{PRIMITIVE_TYPES}\??\s+\w+\s*(?:\{{\s*get\s*[;{{]|=>)')
# Die Gruppe ist der Parameter selbst (`string line`) – er wird im Hinweis genannt und gezählt.
PARAM_PATTERN = re.compile(rf'(?:[\(,]\s*)({PRIMITIVE_TYPES}\??\s+\w+)')

# Ein Typ mit dieser Property kapselt einen Primitive und darf ihn deshalb annehmen.
VALUE_PROPERTY = re.compile(rf'\bpublic\s+{PRIMITIVE_TYPES}\??\s+Value\s*(?:\{{\s*get\s*[;{{]|=>)')

# Sum-Types (ADR-S018-1) sind eine dritte Kategorie, die die Drei-Ebenen-Regel nicht abbildet:
# weder Aggregat noch Wert-Kapselung. Ihre Value-Träger-Subtypen führen den Payload bewusst als
# Primitive (`NameDuplicateCase(string EnteredName)`), und die `Match<T>`-Signatur nimmt ihn als
# Callback-Parameter entgegen. Ohne diese Ausnahme sperrt der Check `IngredientValidationError.cs`
# vollständig – verifiziert, nicht vermutet.
SUM_TYPE = re.compile(r'\babstract\s+record\b|\bpublic\s+T\s+Match<T>')

# In `Server/Domain/` liegen Entities und Domänentypen; `Server/Types/` nur Constraint-Typen.
ENTITY_PATH = re.compile(r'[/\\]Domain[/\\]')

# Zeilen mit Endpoint-Mapping-Methoden enthalten primitive Typen als Route-Parameter (Pflicht)
ENDPOINT_MAPPING_LINE = re.compile(r'\.Map(?:Get|Post|Put|Delete|Patch|Methods)\b')

# Zeilen mit Error<string> als Rückgabetyp (Factory-Methods dürfen string-Parameter haben)
ERROR_STRING_LINE = re.compile(r'Error<string>')

HINWEIS = (
    "⚠ Primitive-Obsession-Hinweis: neuer Parameter mit nacktem Built-in-Typ in {ort}: {parameter}.\n"
    "Frage je Parameter: Welche Werte wären ungültig? Gibt es solche, gehört das Konzept in "
    "einen Domänentyp (z.B. `RecipeName`, `IngredientId`).\n"
    "Constraint-/Domänentypen nehmen Primitives bewusst als Input – sie validieren sie.\n"
    "Siehe docs/guidelines/coding-guideline-csharp.md#CGC-primitive-obsession"
)


def _filter_lines(content: str, line_filter: re.Pattern) -> str:
    return "\n".join(line for line in content.splitlines() if not line_filter.search(line))


def _is_excluded(inp: HookInput) -> bool:
    return not inp.is_cs or inp.is_domain_excluded or inp.is_test


def _relevant_content(text: str) -> str:
    return _filter_lines(_filter_lines(text, ENDPOINT_MAPPING_LINE), ERROR_STRING_LINE)


def _parameter(text: str) -> list[str]:
    return [" ".join(p.split()) for p in PARAM_PATTERN.findall(_relevant_content(text))]


def _neue_parameter(inp: HookInput) -> list[str]:
    """Die Primitive-Parameter, die dieser Edit/Write hinzufügt – gezählt, nicht als Menge: Steht
    `string name` vorher einmal und nachher zweimal da, ist eines neu.

    Vorher-Stand bei Edit der ersetzte Ausschnitt; bei Write der Stand in HEAD, denn im
    PostToolUse-Hook ist die Datei schon überschrieben. Verschobener Code gilt als neu.
    """
    rel = repo_relativ(inp.file_path)
    vorher = inp.old_content if inp.tool == "Edit" else stand_in_git(rel)
    bekannt = Counter(_parameter(vorher))
    neu = []
    for parameter in _parameter(inp.new_content):
        if bekannt[parameter]:
            bekannt[parameter] -= 1
        else:
            neu.append(parameter)
    return neu


def _file_text(file_path: str) -> str:
    """Bestehender Datei-Inhalt; "" wenn die Datei (noch) nicht existiert oder unlesbar ist."""
    try:
        path = Path(file_path)
        return path.read_text(encoding="utf-8") if path.is_file() else ""
    except OSError:
        return ""


def _in_fragment_or_file(pattern: re.Pattern, content: str, file_path: str) -> bool:
    """Trifft das Muster im Edit-Fragment **oder** in der Gesamtdatei?

    Bei `Edit` enthält `new_content` nur den geänderten Ausschnitt. Wer in `IngredientName.cs`
    allein die `Create`-Zeile anfasst, hätte die `Value`-Property sonst nicht im Blickfeld – und
    der Typ würde fälschlich als Entity behandelt. Das Fragment zählt mit, damit auch der Fall
    trägt, in dem das Merkmal gerade erst hinzugefügt wird.
    """
    return bool(pattern.search(content) or pattern.search(_file_text(file_path)))


def is_value_wrapper(content: str, file_path: str = "") -> bool:
    """True für Constraint-/Domänentypen – sie kapseln einen Primitive und dürfen ihn annehmen."""
    return _in_fragment_or_file(VALUE_PROPERTY, content, file_path)


def is_sum_type(content: str, file_path: str = "") -> bool:
    """True für Sum-Types nach ADR-S018-1 – ihre Payload-Subtypen tragen Primitives bewusst."""
    return _in_fragment_or_file(SUM_TYPE, content, file_path)


def is_entity(inp: HookInput, content: str) -> bool:
    """True für Aggregate in `Server/Domain/` – weder Wert-Kapselung noch Sum-Type
    (`docs/guidelines/coding-guideline-csharp.md#CGC-primitive-obsession`)."""
    if not ENTITY_PATH.search(inp.file_path):
        return False
    return not is_value_wrapper(content, inp.file_path) and not is_sum_type(content, inp.file_path)


def check_blocking(inp: HookInput) -> list[str]:
    """Nackte Primitives als Property – und als Parameter, sofern der Typ eine Entity ist."""
    if _is_excluded(inp):
        return []

    content = _relevant_content(inp.new_content)
    reasons = []

    # Die `Value`-Property eines Constraint-/Domänentyps IST der gekapselte Primitive –
    # sie ist die Schnittstelle nach außen, nicht das Leck. Sum-Types ebenso (ADR-S018-1).
    # Beide Prüfungen sehen Fragment UND Datei; die Rolle des Typs steht nicht im Ausschnitt.
    if (PROPERTY_PATTERN.findall(content)
            and not is_value_wrapper(content, inp.file_path)
            and not is_sum_type(content, inp.file_path)):
        reasons.append(
            "⛔ Primitive-Obsession-Verletzung (blockierend): Nackte Built-in-Typen als Property in Domain-Code erkannt.\n"
            "Kapsle sie in Domänentypen (z.B. `RecipeName`, `IngredientId`).\n"
            "Ausnahme: die `Value`-Property eines Constraint-/Domänentyps – sie gibt den gekapselten Wert frei.\n"
            "Ausgenommen: DTOs (`Server/Dtos/`), `Infrastructure/` (EF-Typen, Helfer), Tests.\n"
            "Siehe docs/guidelines/coding-guideline-csharp.md#CGC-primitive-obsession"
        )

    if PARAM_PATTERN.findall(content) and is_entity(inp, content):
        reasons.append(
            "⛔ Primitive-Obsession-Verletzung (blockierend): Nacktes Built-in als Parameter in einer Entity.\n"
            "Eine Entity nimmt ausschließlich Domänentypen – `Create(Guid id, …)` ist die Verletzung,\n"
            "`Create(IngredientId id, IngredientName name, …)` die Sollform.\n"
            "Constraint-/Domänentypen (erkennbar an `public <primitive> Value`) dürfen Primitives nehmen –\n"
            "sie SIND die Validierungsebene.\n"
            "Siehe docs/guidelines/coding-guideline-csharp.md#CGC-primitive-obsession"
        )

    return reasons


def check_nonblocking(inp: HookInput) -> list[str]:
    """Parameter mit nackten Primitives außerhalb von Entities – Hinweis."""
    if _is_excluded(inp):
        return []

    content = _relevant_content(inp.new_content)
    if not PARAM_PATTERN.findall(content):
        return []
    # In einer Entity ist das blockierend (s.o.) – sonst doppelte Meldung für denselben Fund.
    if is_entity(inp, content):
        return []
    # Ein Constraint-/Domänentyp und ein Sum-Type nehmen Primitives per Konstruktion entgegen.
    # Ohne diese Ausnahme feuerte der Hinweis bei JEDEM guideline-konformen `Create(string)` –
    # ein Signal, das bei korrektem Code immer anspringt, wird gelesen wie keines.
    if is_value_wrapper(content, inp.file_path) or is_sum_type(content, inp.file_path):
        return []

    # RCL-domain-modeling fragt nach NEUEN Parametern. Bestehende Signaturen im Ausschnitt eines Edits
    # lösten den Hinweis sonst bei jedem Edit an derselben Datei aus – und er wurde überlesen.
    neu = _neue_parameter(inp)
    if not neu:
        return []
    ort = repo_relativ(inp.file_path) or inp.file_path
    return [HINWEIS.format(ort=ort, parameter=", ".join(f"`{p}`" for p in neu))]
