"""Speichergrenze und feste Parallelität für die Stryker-Läufe (Backend und Frontend).

Schutzziel: Ein Stryker-Lauf darf die WSL-VM nicht in den Speichermangel treiben. Läuft der
Speicher der VM voll, trifft der OOM-Kill auch die Agenten-Sitzung (mit mutmut am 18.11.2026
geschehen). In einer eigenen Gruppe mit fester Grenze beendet ein OOM nur den Lauf.

Warum feste Werte: Ohne Vorgabe startet StrykerJS je Kern einen Prozess (Lauf vom 25.11.2026:
10 Checker und 9 Test-Runner), Stryker.NET laut Doku die halbe Kernzahl (ungeprüft). Frontend
und Backend dürfen parallel laufen – der Lock gilt je Wrapper –, und genau dabei brachen am
23.11.2026 zwei Läufe wegen Speicherknappheit ab. Beide Grenzen zusammen (2 × 8 GB) bleiben
deshalb unter den 22 GB RAM der VM. Das Gegenstück für mutmut steht in `mutmut-run.py` (12 GB).
"""

# Derselbe Wert heißt je Stryker etwas anderes: StrykerJS teilt ihn auf Checker und Test-Runner
# auf (bei 4: je 2, Lauf vom 28.11.2026 – 12:37 min statt rund 6), Stryker.NET nimmt alle für
# Test-Runner (bei 4: 5:49 min, parallel zum Frontend). Den Schutz trägt die Speichergrenze; die
# Parallelität soll nur den Normalfall unter ihr halten.
PARALLELITAET_BACKEND = 4
PARALLELITAET_FRONTEND = 8
SPEICHERGRENZE = ("systemd-run", "--user", "--scope", "--quiet",
                  "-p", "MemoryHigh=7G", "-p", "MemoryMax=8G", "-p", "MemorySwapMax=2G")


def mit_parallelitaet(stryker_befehl: list[str], parallelitaet: int) -> list[str]:
    """Der Stryker-Aufruf mit fester Parallelität – beide Stryker kennen `--concurrency`."""
    return [*stryker_befehl, "--concurrency", str(parallelitaet)]


def begrenzt(stryker_befehl: list[str]) -> list[str]:
    """Der Prozessstart in eigener Speichergruppe."""
    return [*SPEICHERGRENZE, *stryker_befehl]
