"""Grenze, an der Claude Code eine Hook-Ausgabe still gegen eine Vorschau tauscht.

Geteilt von allen Hooks, die Text in den Kontext einspielen (heute `session-agenda.py`): Die
Grenze ist eine Eigenschaft von Claude Code, nicht eines einzelnen Hooks – zwei Kopien liefen
beim nächsten Nachmessen auseinander. Nicht betroffen ist ein per `updatedInput` umgeschriebener
Agent-Auftrag (`hooks/stelle-pflichtlektuere-zu.py`, live S169: 162.874 Zeichen vollständig).
"""

# Claude Code verwirft Hook-stdout oberhalb dieser Grenze KOMMENTARLOS: Der Text wandert in
# eine Datei, injiziert wird eine 2.000er-Vorschau, der Hook bekommt Exit 0 und kein Signal.
# Empirisch bestimmt in anthropics/claude-code#84021 (10.000 kommt durch, 10.001 spillt);
# gemessen wird JS `.length`, also UTF-16 code units – NICHT Bytes und NICHT Zeichen.
# Die Grenze ist undokumentiert, nicht konfigurierbar (#50571, #51537) und gilt PRO
# registriertem Command – daher die Aufteilung auf mehrere Hooks desselben Ereignisses.
CAP = 10_000
# So viel injiziert der Runtime im Spill-Fall. Alles, was den Ausfall melden soll, muss
# hierhin passen, sonst verschwindet die Meldung mit dem Rest.
VORSCHAU = 2_000


def u16(text: str) -> int:
    """Länge in UTF-16 code units – die Einheit, in der der Cap misst.

    Astrale Zeichen (Emoji) zählen zwei. `len()` unterschätzt sie deshalb, `len(encode())`
    überschätzt jeden Umlaut. Beides führt zu einem Guard, der etwas anderes misst als die
    Grenze, gegen die er schützt.
    """
    return sum(2 if ord(z) > 0xFFFF else 1 for z in text)
