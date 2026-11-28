#!/usr/bin/env python3
"""PreToolUse-Check (über dispatch-edit-write): Edit, dessen `new_string` auf Leerraum endet.

Schutzziel: Ein Edit verklebt nicht still zwei Tokens, weil Claude Code Leerraum am Ende von
`new_string` verwirft.

Warum (LL-S154-4): Claude Code schreibt Leerzeichen und Tabs am Zeilenende von `new_string` nicht
in die Datei; `old_string` vergleicht dagegen exakt (gemessen 2.1.332 und in S155, auch mit Tab).
Am Ende von `new_string` stößt der Text dann an das Folgende: Aus `"ShoppingListItems" (` wurde
`"ShoppingListItems"(` im Roh-SQL einer Migration.

Erkannt wird der Verlust am exakt verglichenen `old_string`: Endet er auf Leerraum, `new_string`
aber nicht, wurde der Leerraum verschluckt – denn im Hook-Input fehlt er bei `new_string` schon
(Live-Gegenprobe S155: ein Edit mit `new_string` „ende2 " passierte den Hook unbemerkt). Ohne
Leerraum im `old_string` ist der Verlust unsichtbar; diese Lücke bleibt.

Bewusst nur dieser Fall: Leerraum am Ende innerer Zeilen und bei Write geht ebenfalls verloren,
steht dort aber vor einem Zeilenumbruch bzw. am Dateiende und verklebt nichts.

Anknüpfung an Claude Code: docs/process/claude-code-anknuepfung.md, Zeile „Zeichentreue von
Edit". Behebt Claude Code das Verhalten, fällt das in der monatlichen Durchsicht auf – dann
kann dieser Check entfallen.
"""
from .checks import guard_log

_LEERRAUM = (" ", "\t")


def check(data: dict) -> str | None:
    if data.get("tool_name") != "Edit":
        return None
    # Ohne Ersatzwerte: Ein Edit trägt beide Felder immer; fehlt eines, wirft der Zugriff, und der
    # Dispatcher überspringt den Check (fail-open je Check).
    alt = data["tool_input"]["old_string"]
    neu = data["tool_input"]["new_string"]
    # Live-Gegenprobe S155: Der Leerraum am Ende von new_string fehlt schon im Hook-Input. Sichtbar
    # bleibt der Verlust nur, wenn old_string auf Leerraum endet und new_string nicht mehr – der Fall
    # von LL-S154-4. Ein leerer new_string ist ein Löschen und darf den Leerraum mitnehmen.
    verschluckt = alt.endswith(_LEERRAUM) and neu != "" and not neu.endswith(_LEERRAUM)
    if neu.endswith(_LEERRAUM):
        # Melder für die Abhängigkeits-Durchsicht: Erreicht der Leerraum den Hook, hat Claude Code
        # sein Verhalten geändert – dann nachmessen, ob er auch geschrieben wird.
        guard_log.protokolliere("check-edit-leerraum:leerraum-im-hook-input")
        return MELDUNG
    return MELDUNG if verschluckt else None


MELDUNG = (
    "⛔ Leerraum am Ende von `new_string` geht verloren – Claude Code schreibt ihn nicht, der Text "
    "verklebt mit dem Folgenden (erkannt: `old_string` endet auf Leerraum, `new_string` nicht).\n"
    "`old_string` und `new_string` bis zum nächsten sichtbaren Zeichen fassen, z. B. "
    "`\"Items\" (` statt `\"Items\" `. Hintergrund: docs/process/claude-code-anknuepfung.md "
    "(Zeichentreue von Edit)."
)
