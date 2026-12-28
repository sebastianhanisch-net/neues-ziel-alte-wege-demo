"""Kern der Demo: alte Regeln für neue Ziele. Nur numpy.

Die Regeln der alten Ziele werden mit dem bekannten Modell fertig ausgerechnet. Für ein neues Ziel wird nichts neu geplant, sondern je Feld
eine der alten Regeln befragt (GPI, verallgemeinerte Verbesserung). Das Merkmal dafür ist das „erste Betreten“:
F[Feld, Aktion, Ziel] = Erwartung von gamma^T, T = Schritt, mit dem das Ziel zum ersten Mal betreten wird, wenn man erst die Aktion und dann
immer die Regel fährt (nie: 0). Die Regel fährt dabei unbegrenzt weiter. Das Fahrverbot (`naw_change.erlaubt`) gilt überall."""

from __future__ import annotations

import numpy as np

import naw_rng as rng
from naw_change import BEL, STROM_AENDERUNG, erlaubt, loese_erlaubt, mit_ziel
from naw_constants import BASIS_P, GAMMA, GERADE_NOCH, GROESSE, SCHWELLE, TEP
from naw_world import Belohnung, Welt, _uebergang, neue_welt, rutsch_matrix

TOL = 1e-9
MESS = Belohnung(schritt=0.0, ziel=10.0, gamma=GAMMA)      # Maß der Güte: 10 Punkte am Ziel, je Schritt 1 % weniger
STROM_REIHENFOLGE_OFFSET = 10


# ------------------------------------------------------------------ Halle und Ziele

def halle(seed: int) -> Welt:
    """Die Halle zum Zufalls-Seed `seed` (10 x 10, Regale etwa 22 %, Start unten links)."""
    return neue_welt(GROESSE, seed=int(seed), p=BASIS_P)


def zufalls_ziele(w: Welt, seed: int = 1) -> list[int]:
    """Alle Zustände außer dem Start in zufälliger, je Halle fester Reihenfolge. Die alten Ziele sind die ersten K, das gezeigte neue Ziel ist das fünfte."""
    u = rng.uniform(seed, STROM_AENDERUNG, w.seed, STROM_REIHENFOLGE_OFFSET + np.arange(w.n))
    return sorted((i for i in range(w.n) if i != w.start), key=lambda i: (float(u[i]), i))


def offen(w: Welt, p: float) -> np.ndarray:
    """Übergänge ohne jedes Ende: P (S, 4, S) aus der Geometrie und der Rutschwahrscheinlichkeit p."""
    return _uebergang(w.geometrie, rutsch_matrix(p, "quer"))


def alte_regel(w: Welt, ziel: int, p: float) -> np.ndarray:
    """Optimale Regel (Schritt -1, Ziel +10) für die Halle mit diesem Ziel, mit Fahrverbot; im Ziel selbst die erste erlaubte Aktion."""
    return loese_erlaubt(mit_ziel(w, ziel).mit_rutschen(p), BEL)[2]


# ------------------------------------------------------------------ Merkmale und GPI

def merkmale(P: np.ndarray, pi: np.ndarray) -> np.ndarray:
    """F (S, 4, G) des ersten Betretens für die Regel pi; je Ziel g ein lineares System h = gamma P_pi h mit h[g] = 1."""
    S = P.shape[0]
    ar = np.arange(S)
    Ppi = P[ar, pi]
    einheit = np.eye(S)
    M = np.repeat((einheit - GAMMA * Ppi)[None], S, axis=0)          # je g ein System
    M[ar, ar, :] = einheit
    rhs = np.zeros((S, S, 1))
    rhs[ar, ar, 0] = 1.0
    h = np.linalg.solve(M, rhs)[..., 0]                              # h[g, s]
    return GAMMA * np.einsum("sat,gt->sag", P, h)


def q_aus_fr(f: np.ndarray) -> np.ndarray:
    """Wert im neuen Ziel aus F (Schritt -1, Ziel +10, gamma 0,99): -(1 - F)/(1 - gamma) + 10 F / gamma. Monoton wachsend in F."""
    return -(1.0 - f) / (1.0 - GAMMA) + 10.0 * f / GAMMA


def gpi(F_stapel: np.ndarray, bevorzugt: np.ndarray, maske: np.ndarray, tol: float = TOL, rel: float = TOL, runde: float | None = None) -> np.ndarray:
    """Verallgemeinerte Verbesserung: je Feld die erlaubte Aktion mit dem höchsten F über alle alten Regeln. F_stapel (K, S, 4).
    Gleichstand (>= Maximum - tol - rel * |Maximum|): die Aktion der bevorzugten (ersten) alten Regel, sonst der kleinste Index.
    `runde` rundet F vorher (Empfindlichkeitsmessung)."""
    Q = np.max(F_stapel, axis=0)
    if runde is not None:
        Q = np.round(Q / runde) * runde
    Q = np.where(maske, Q, -1e18)
    m = Q.max(axis=1, keepdims=True)
    gut = Q >= m - tol - rel * np.abs(m)
    ar = np.arange(Q.shape[0])
    return np.where(gut[ar, bevorzugt], bevorzugt, gut.argmax(axis=1))


def zufalls_merkmale(P: np.ndarray, maske: np.ndarray, g: int) -> np.ndarray:
    """F (S, 4) der ziellosen Regel (gleichverteilt unter den erlaubten Richtungen) für das Ziel g: erst a, dann immer würfeln."""
    S = P.shape[0]
    wahl = maske / maske.sum(axis=1, keepdims=True)
    Pz = np.einsum("sa,sat->st", wahl, P)
    rest = Pz.copy()
    rest[:, g] = 0.0
    u = np.linalg.solve(np.eye(S) - GAMMA * rest, GAMMA * Pz[:, g])
    ziel = u.copy()
    ziel[g] = 1.0
    return GAMMA * (P @ ziel)


def zufalls_regel(P: np.ndarray, maske: np.ndarray, g: int) -> np.ndarray:
    """Die ziellose Regel je Feld befragt: beste erlaubte Richtung nach ihrem F. Gleichstand (auf 12 Stellen): die erste erlaubte Richtung."""
    return gpi(zufalls_merkmale(P, maske, g)[None], maske.argmax(axis=1), maske, tol=0.0, rel=1e-12)


# ------------------------------------------------------------------ Bewerten

def bewerte(P: np.ndarray, pi: np.ndarray, start: int, g: int) -> tuple[float, float]:
    """(Wert am Start unter MESS, Wahrscheinlichkeit, g innerhalb von 80 Schritten zu erreichen)."""
    S = len(pi)
    Ppi = P[np.arange(S), pi].copy()
    Ppi[g] = 0.0
    V = np.linalg.solve(np.eye(S) - GAMMA * Ppi, 10.0 * Ppi[:, g])
    Ppi[g, g] = 1.0
    d = np.zeros(S)
    d[start] = 1.0
    for _ in range(TEP):
        d = d @ Ppi
    return float(V[start]), float(d[g])


def v_stern(w: Welt, ziel: int, p: float) -> float:
    """Bestmöglicher Wert am Start unter MESS für dieses Ziel (mit Fahrverbot)."""
    return float(loese_erlaubt(mit_ziel(w, ziel).mit_rutschen(p), MESS)[0][w.start])


def plan_durchlaeufe(w: Welt, ziel: int, p: float, schwelle: float = SCHWELLE, maximal: int = 2000) -> tuple[int, np.ndarray]:
    """Neu planen mit bekanntem Modell: (Durchläufe der Wertiteration über alle Felder, bis die gierige Regel am Start >= schwelle erreicht, Regel).
    Geplant wird mit Schritt -1 / Ziel +10, gemessen mit MESS."""
    welt = mit_ziel(w, ziel).mit_rutschen(p)
    R = welt.erwartet(BEL.tabelle(welt))
    ende = welt.endzustand
    maske = erlaubt(w)
    vs = v_stern(w, ziel, p)
    offene = offen(w, p)
    V = np.zeros(w.n)
    n = 0
    pi = maske.argmax(axis=1)
    for n in range(1, maximal + 1):
        Q = np.where(maske, R + GAMMA * (welt.P @ (V * ~ende)), -np.inf)
        V = Q.max(axis=1) * ~ende
        pi = (Q >= Q.max(axis=1, keepdims=True) - TOL).argmax(axis=1).astype(np.int64)
        if bewerte(offene, pi, w.start, ziel)[0] / vs >= schwelle - GERADE_NOCH:
            return n, pi
    return maximal + 1, pi


def weg(P: np.ndarray, pi: np.ndarray, start: int, g: int, maximal: int = TEP) -> list[int]:
    """Wahrscheinlichster Weg der Regel pi (je Schritt der wahrscheinlichste Folgezustand) bis g oder bis zur ersten Wiederholung."""
    s, out = start, [start]
    for _ in range(maximal):
        if s == g:
            break
        s = int(np.argmax(P[s, pi[s]]))
        if s in out:
            out.append(s)
            break
        out.append(s)
    return out
