"""Auswertung einer Halle, Verdikt und Texte. Verdikte und Textbausteine sind reine Funktionen: der Test prüft jede Schwelle und Zahl an gesetzten Werten.

`grundlage(halle, p)` rechnet alles einmal aus (vier alte Regeln, alle neuen Ziele, K = 1, 2, 4, ziellose Regel); `ansicht` liest daraus die
Werte für eine Zahl K. Die Messreihe über 30 Hallen (`naw_messung`) benutzt dieselbe Funktion."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

import naw_algorithm as A
from naw_change import erlaubt
from naw_constants import GERADE_NOCH, K_MAX, K_WERTE, SCHWELLE
from naw_world import Welt

NACHGEFAHREN, NUR_GPI, NICHT = 0, 1, 2
ERREICHT_MIN = 0.5                     # darunter gilt „kaum einen Hinweis“


@dataclass(frozen=True, eq=False)
class Grundlage:
    """Alles, was für eine Halle und ein p nur einmal gerechnet wird.

    alt4: die vier möglichen alten Ziele (die ersten K zählen), neu: die bewerteten neuen Ziele (alle Zustände außer Start und alt4),
    einzel (n, 4, 2): (Güte, erreicht) je alter Regel, gpi (n, 3, 2) je K aus K_WERTE, zufall (n, 2) der ziellosen Regel."""
    welt: Welt
    p: float
    P: np.ndarray
    maske: np.ndarray
    alt4: tuple
    ziel_neu: int
    neu: tuple
    regeln: tuple
    F: tuple
    vstern: dict
    einzel: np.ndarray
    gpi: np.ndarray
    zufall: np.ndarray

    def index(self, g: int) -> int:
        return self.neu.index(g)


def guete_und_erreicht(P, pi, start, g, vs) -> tuple[float, float]:
    V, q = A.bewerte(P, pi, start, g)
    return V / vs, q


def gpi_regel(grund_F, regeln, K: int, g: int, maske, tol: float = A.TOL, rel: float = A.TOL, runde=None) -> np.ndarray:
    """GPI-Regel für das neue Ziel g aus den ersten K alten Regeln; Gleichstand: die Richtung der ersten alten Regel, falls sie dabei ist (siehe `naw_algorithm.gpi`)."""
    return A.gpi(np.stack([f[:, :, g] for f in grund_F[:K]]), regeln[0], maske, tol=tol, rel=rel, runde=runde)


def grundlage(halle: int, p: float) -> Grundlage:
    w = A.halle(halle)
    P = A.offen(w, p)
    maske = erlaubt(w)
    reihe = A.zufalls_ziele(w)
    alt4 = tuple(reihe[:K_MAX])
    ziel_neu = reihe[K_MAX]
    neu = tuple(g for g in range(w.n) if g != w.start and g not in alt4)
    regeln = tuple(A.alte_regel(w, z, p) for z in alt4)
    F = tuple(A.merkmale(P, pi) for pi in regeln)
    vstern = {g: A.v_stern(w, g, p) for g in neu}
    einzel = np.zeros((len(neu), K_MAX, 2))
    gpi = np.zeros((len(neu), len(K_WERTE), 2))
    zufall = np.zeros((len(neu), 2))
    for i, g in enumerate(neu):
        for j, pi in enumerate(regeln):
            einzel[i, j] = guete_und_erreicht(P, pi, w.start, g, vstern[g])
        for j, K in enumerate(K_WERTE):
            gpi[i, j] = guete_und_erreicht(P, gpi_regel(F, regeln, K, g, maske), w.start, g, vstern[g])
        zufall[i] = guete_und_erreicht(P, A.zufalls_regel(P, maske, g), w.start, g, vstern[g])
    return Grundlage(w, float(p), P, maske, alt4, ziel_neu, neu, regeln, F, vstern, einzel, gpi, zufall)


def beste_alte(einzel_zeile: np.ndarray, K: int) -> int:
    """Index der besten der ersten K alten Regeln für ein Ziel: höchste Güte, dann häufiger erreicht, dann die frühere."""
    return max(range(K), key=lambda j: (einzel_zeile[j, 0], einzel_zeile[j, 1], -j))


def beste_alte_alle(grund: Grundlage, K: int) -> np.ndarray:
    """(n, 2): Güte und Erreichensanteil der besten alten Regel je neuem Ziel."""
    return np.array([grund.einzel[i, beste_alte(grund.einzel[i], K)] for i in range(len(grund.neu))])


def geschafft(guete) -> bool:
    return bool(guete >= SCHWELLE - GERADE_NOCH)


def kategorien(grund: Grundlage, K: int) -> np.ndarray:
    """Je neuem Ziel: NACHGEFAHREN (eine alte Regel schafft es), NUR_GPI (erst die befragten Regeln), NICHT."""
    best = beste_alte_alle(grund, K)[:, 0] >= SCHWELLE - GERADE_NOCH
    ggpi = grund.gpi[:, K_WERTE.index(K), 0] >= SCHWELLE - GERADE_NOCH
    return np.where(best, NACHGEFAHREN, np.where(ggpi, NUR_GPI, NICHT))


@dataclass(frozen=True)
class Ansicht:
    K: int
    ziel: int
    alt_regel: int                     # Index (0..K-1) der besten alten Regel für das gezeigte Ziel
    alt: tuple                         # (Güte, erreicht)
    gpi: tuple
    zufall: tuple
    weg_alt: tuple
    weg_gpi: tuple
    kategorie: tuple                   # je neuem Ziel (Reihenfolge wie Grundlage.neu)
    n_ziele: int
    n_alt: int                         # Ziele, die eine alte Regel allein schafft
    n_gpi: int                         # Ziele, die nachgefahren oder mit GPI gehen
    n_zufall: int


def ansicht(grund: Grundlage, K: int) -> Ansicht:
    w, g = grund.welt, grund.ziel_neu
    i = grund.index(g)
    j = beste_alte(grund.einzel[i], K)
    k = K_WERTE.index(K)
    pi_gpi = gpi_regel(grund.F, grund.regeln, K, g, grund.maske)
    kat = kategorien(grund, K)
    return Ansicht(
        K, g, j,
        (float(grund.einzel[i, j, 0]), float(grund.einzel[i, j, 1])),
        (float(grund.gpi[i, k, 0]), float(grund.gpi[i, k, 1])),
        (float(grund.zufall[i, 0]), float(grund.zufall[i, 1])),
        tuple(A.weg(grund.P, grund.regeln[j], w.start, g)),
        tuple(A.weg(grund.P, pi_gpi, w.start, g)),
        tuple(int(x) for x in kat),
        len(grund.neu),
        int((kat == NACHGEFAHREN).sum()),
        int((kat != NICHT).sum()),
        int((grund.zufall[:, 0] >= SCHWELLE - GERADE_NOCH).sum()),
    )


# ------------------------------------------------------------------ Zahlen als Text

def komma(x, stellen: int = 1) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")


def prozent(anteil: float, stellen: int = 0) -> str:
    """Prozentzahl mit Komma. Ein Anteil unter 1 wird nie als 100 % gezeigt (dann abgeschnitten); bis auf 1e-6 an 1 ist 1."""
    text = komma(100 * anteil, stellen)
    if anteil < 1 - 1e-6 and float(text.replace(",", ".")) >= 100:
        text = komma(math.floor(100 * anteil * 10 ** stellen) / 10 ** stellen, stellen)
    return f"{text} %"


def guete_text(g: float) -> str:
    """Güte als Prozentzahl. Wo das Runden über die Schwelle 95 % oder auf ein falsches 100 % führen würde, eine Stelle abgeschnitten."""
    ganz = round(100 * g)
    if (ganz >= 95) != geschafft(g) or (ganz == 100 and g < 1 - 1e-9):
        return f"{komma(math.floor(1000 * g + 1e-9) / 10, 1)} %"
    return f"{ganz} %"


# ------------------------------------------------------------------ Verdikt

def verdict_ziel(K: int, alt: float, gpi: float, erreicht: float, zufall: float) -> tuple[str, str]:
    """Verdikt zum gezeigten neuen Ziel aus der Güte der besten alten Regel, der GPI-Regel (samt Anteil der Fahrten mit Ankunft) und der ziellosen Regel."""
    zahlen = f" (Güte: {'alte Regel' if K == 1 else 'beste alte Regel'} {guete_text(alt)}, GPI {guete_text(gpi)}.)"
    if geschafft(gpi) and not geschafft(alt):
        art = "success"
        text = ("Nur nachgefahren reicht die alte Regel nicht; je Feld neu befragt, reicht sie." if K == 1
                else "Keine der Regeln allein reicht; je Feld die passende gefragt, reicht es.")
    elif geschafft(gpi) and geschafft(alt):
        art, text = "info", "Hier reicht es, eine alte Regel nachzufahren."
    elif erreicht >= ERREICHT_MIN:
        art, text = "warning", "Unterwegs zum Ziel, aber mit Umweg oder nicht sicher."
    else:
        art = "warning"
        text = ("Für dieses Ziel gibt die alte Regel kaum einen Hinweis." if K == 1
                else "Für dieses Ziel geben die alten Regeln kaum einen Hinweis.")
    if geschafft(zufall):
        zweiter = "Die ziellose Regel findet hier den Weg."
    elif geschafft(gpi):
        zweiter = "Die ziellose Regel schafft es hier nicht."
    else:
        zweiter = "Die ziellose Regel schafft es auch nicht."
    return art, f"**{text}**{zahlen} {zweiter}"


def satz_planen(n: int) -> str:
    """Satz zum Neuplanen (n Durchläufe der Wertiteration bis 95 % beim gezeigten Ziel)."""
    wort = "Durchlauf" if n == 1 else "Durchläufen"
    return f"Neu planen mit demselben Modell schafft das Ziel nach {n} {wort} über alle Felder."


def satz_karte(K: int, a: Ansicht) -> str:
    """Zählsatz zur Karte: die alten Regeln, GPI und die ziellose Regel dieser Halle."""
    wer = "Die alte Regel" if K == 1 else f"Eine der {K} alten Regeln"
    return (f"{wer} schafft nachgefahren {a.n_alt} von {a.n_ziele} neuen Zielen, je Feld befragt sind es {a.n_gpi}. "
            f"Die ziellose Regel, je Feld befragt, schafft in dieser Halle {a.n_zufall} von {a.n_ziele}.")


def satz_dreissig(p: float, K: int, alt: tuple, gpi: tuple, zufall: tuple) -> str:
    """Satz über die 30 Hallen: je Tupel (Treffer, Zahl der Ziele). Prozent mit einer Stelle, Zahl der Treffer dahinter."""
    def teil(t):
        return f"{prozent(t[0] / t[1], 1)} ({t[0]} von {t[1]})"
    wer = "die alte Regel" if K == 1 else f"die beste von {K} alten Regeln"
    return (f"Zum Vergleich über 30 Hallen und alle neuen Ziele (Rutschen {komma(p, 1)}): "
            f"{wer} nachgefahren {teil(alt)}, je Feld befragt {teil(gpi)}, die ziellose Regel je Feld befragt {teil(zufall)} mit Güte mindestens 95 %.")
