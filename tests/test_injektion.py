"""Tests für _injektion.py – die Messgröße, in der Claude Code Hook-Ausgaben begrenzt."""
from prozesscode._injektion import u16


def test_u16_zaehlt_astrale_zeichen_doppelt():
    """Die Messgröße ist UTF-16 units – sonst misst der Guard etwas anderes als der Cap.

    Gegenprobe zum naheliegenden Fehler, in Zeichen oder Bytes zu messen: 😀 ist EIN
    Zeichen und VIER UTF-8-Bytes, zählt für den Cap aber ZWEI.
    """
    assert u16("A") == 1
    assert u16("ä") == 1          # 2 Bytes, aber 1 unit
    assert u16("😀") == 2         # 1 Zeichen, 4 Bytes, aber 2 units
    assert u16("Aä😀") == 4


def test_u16_grenze_liegt_zwischen_bmp_und_astralebene():
    """U+FFFF ist das letzte Zeichen mit einer unit, U+10000 das erste mit zweien."""
    assert u16(chr(0xFFFF)) == 1
    assert u16(chr(0x10000)) == 2
