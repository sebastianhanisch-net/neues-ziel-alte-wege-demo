"""Zugriff auf die vorgerechneten Messreihen (`naw_daten.json`, erzeugt von `tools/naw_erzeugen.py`)."""

import json
from functools import lru_cache
from pathlib import Path

DATEI = Path(__file__).resolve().parent / "naw_daten.json"


@lru_cache(maxsize=1)
def daten() -> dict:
    return json.loads(DATEI.read_text(encoding="utf-8"))


def abschnitt(name: str) -> dict:
    return daten()[name]


def haupt(p: float) -> dict:
    return abschnitt(f"haupt_{p:g}")


def treffer(p: float, was: str) -> tuple[int, int]:
    """(Ziele mit Güte >= 95 %, Zahl der Ziele) für `was` = „beste1“, „gpi4“, „zufall“ und ein Rutschen p."""
    z = haupt(p)[was]
    return z["ab95"], z["n"]
