"""Tests für _stryker_grenzen.py – Speichergrenze und Parallelität der Stryker-Läufe.

Dass beide Wrapper die Grenze benutzen, prüfen ihre eigenen Tests (`test_dotnet_stryker.py`,
`test_stryker_frontend.py`); hier steht, ob die Grenze beim gestarteten Prozess ankommt.
"""
import shutil
import subprocess
import sys
from importlib import import_module

import pytest

grenzen = import_module("prozesscode._stryker_grenzen")


@pytest.mark.skipif(shutil.which("systemd-run") is None, reason="ohne systemd keine Speichergruppe")
def test_die_speichergrenze_kommt_beim_kind_an():
    """Am echten Prozessstart: Das Kind läuft in einer eigenen cgroup mit `memory.max`."""
    lauf = subprocess.run(
        [*grenzen.SPEICHERGRENZE, sys.executable, "-c",
         "import pathlib; g = pathlib.Path('/proc/self/cgroup').read_text().strip().split('::')[1]; "
         "print(pathlib.Path('/sys/fs/cgroup' + g + '/memory.max').read_text().strip())"],
        capture_output=True, text=True, timeout=60)
    assert lauf.stdout.strip() == str(8 * 1024 ** 3), lauf.stderr


def test_die_parallelitaet_bleibt_unter_der_kernzahl():
    """Ohne Vorgabe startet StrykerJS je Kern einen Prozess (gemessen: 10 Checker und 9 Test-Runner)."""
    assert 1 <= grenzen.PARALLELITAET_BACKEND <= 4
    assert 1 <= grenzen.PARALLELITAET_FRONTEND <= 8
