"""Konstanten des alten LL-Formats für retro_report.py."""

# Impact-Gewichte.
IMPACT_WEIGHTS: dict[str, int] = {
    "KRITISCH": 25,
    "HOCH":     10,
    "MITTEL":    3,
    "GERING":    1,
}

# Regex-Anfang eines Findings: - **[IMPACT] [KATEGORIE] [KONTEXT]
# Ein enges Kontext-Muster verschluckte den offiziellen Tag `C#-Code` still (S155). Der Kontext ist
# deshalb bewusst tolerant (alles bis `]`, Leerraum am Rand entfernt); ob ein Tag gültig ist,
# prüft allein retro_report.unbekannte_tags gegen process.md.
FINDING_PREFIX_RE = (
    r"^\s*-\s+\*\*\[(?P<impact>KRITISCH|HOCH|MITTEL|GERING)\]\s*"
    r"\[(?P<kategorie>[\w-]+)\]\s*"
    r"\[\s*(?P<kontext>[^\]]+?)\s*\]"
)
