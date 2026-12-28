"""Messreihen über 30 Hallen (Zufalls-Seeds 0..29) nach `naw_daten.json`. Aufruf über `tools/naw_erzeugen.py`; die App rechnet hier nichts.

Abschnitte: haupt (Güte je Rutschen und Zahl alter Regeln, gezeigtes Ziel, Neuplanen, ziellose Regel), daten (Merkmale aus alten Übergängen statt aus
dem wahren Modell; die alten Regeln bleiben die aus dem wahren Modell), achsen (Empfindlichkeit gegen Gleichstandsgrenze und Runden von F)."""

from __future__ import annotations

from functools import lru_cache

import numpy as np

import naw_algorithm as A
import naw_evaluation as ev
import naw_rng as rng
from naw_change import BEL, erlaubt
from naw_constants import BASIS_P, GAMMA, GERADE_NOCH, HALLEN, K_WERTE, P_WERTE, TEP
from naw_world import Welt, rutsch_richtung

ALPHA, EPS, TIE = 0.5, 0.1, 1e-9
QUELLE_SEED = 100                       # Lernlauf in der alten Halle (für die frühen Übergänge)
STROM_ERSATZ = 51
DATEN_ARTEN = ("frueh", "gleich")       # die ersten Übergänge eines Lernlaufs; Zustände und Aktionen gleichverteilt
DATEN_M = (2000, 10000)
TOLERANZEN = (1e-15, 1e-9, 1e-6, 1e-4)
RUNDUNGEN = (1e-4, 1e-2)
ACHSEN_K = (1, 4)


@lru_cache(maxsize=None)
def grund(halle: int, p: float):
    return ev.grundlage(halle, p)


def zaehlen(werte: list) -> dict:
    """werte: je Halle ein Feld (n, 2) aus (Güte, erreicht). Zählungen über alle Ziele und Anteil >= 95 % je Halle."""
    alle = np.concatenate(werte)
    return {
        "n": int(len(alle)),
        "ab95": int((alle[:, 0] >= 0.95 - GERADE_NOCH).sum()),
        "ab99": int((alle[:, 0] >= 0.99 - GERADE_NOCH).sum()),
        "selten": int((alle[:, 1] < 0.5).sum()),
        "je_halle": [float((h[:, 0] >= 0.95 - GERADE_NOCH).mean()) for h in werte],
    }


def abschnitt_haupt(p: float, hallen=HALLEN) -> dict:
    """Alle K für ein Rutschen: beste alte Regel, GPI, ziellose Regel, dazu je Halle das gezeigte Ziel und die Durchläufe beim Neuplanen."""
    grunds = [grund(h, p) for h in hallen]
    out = {"zufall": zaehlen([g.zufall for g in grunds])}
    for K in K_WERTE:
        out[f"beste{K}"] = zaehlen([ev.beste_alte_alle(g, K) for g in grunds])
        out[f"gpi{K}"] = zaehlen([g.gpi[:, K_WERTE.index(K)] for g in grunds])
        a = [ev.ansicht(g, K) for g in grunds]
        out[f"gezeigt{K}"] = [{"halle": g.welt.seed, "ziel": int(g.ziel_neu), "alt": list(x.alt), "gpi": list(x.gpi), "zufall": list(x.zufall)}
                              for g, x in zip(grunds, a)]
    out["durchlaeufe"] = [A.plan_durchlaeufe(g.welt, g.ziel_neu, p)[0] for g in grunds]
    return out


# ------------------------------------------------------------------ Merkmale aus alten Daten

def fruehe_uebergaenge(w: Welt, m: int) -> tuple:
    """Die ersten m Übergänge (Zustand, Aktion, Folgezustand) eines Q-Lernlaufs (alpha 0,5, eps 0,1, Fahrverbot) in der alten Halle
    (Ziel oben rechts). Die Zufallszahlen sind dieselben wie in der Messung der Linie."""
    wahl_je = [[i for i in range(4) if zeile[i]] for zeile in erlaubt(w).tolist()]
    bew, R, term = w.bewegung.tolist(), BEL.tabelle(w).tolist(), w.endzustand.tolist()
    Q = [[0.0] * 4 for _ in range(w.n)]
    u_ersatz = rng.uniform(QUELLE_SEED, STROM_ERSATZ, w.seed, np.arange(m)).tolist()
    vier = np.arange(4, dtype=np.uint64)[None, :]
    s, t, ep, block, out = w.start, 0, 0, None, []
    for g in range(m):
        if t == 0 or block is None:
            z = np.uint64(ep * TEP) + np.arange(TEP, dtype=np.uint64)
            richtung = rutsch_richtung(np.arange(4)[None, :], rng.uniform(QUELLE_SEED, rng.STROM_RUTSCHEN, w.seed, z)[:, None], w.p, "quer").tolist()
            block = (rng.uniform(QUELLE_SEED, rng.STROM_ERKUNDEN, w.seed, z).tolist(),
                     rng.ganzzahl(QUELLE_SEED, rng.STROM_ZUFALLSAKTION, w.seed, z, 4).tolist(), richtung,
                     rng.uniform(QUELLE_SEED, rng.STROM_TIEBREAK, w.seed, z[:, None] * np.uint64(4) + vier).tolist())
        q, wahl = Q[s], wahl_je[s]
        if block[0][t] < EPS:
            a = block[1][t]
            if a not in wahl:
                a = wahl[int(u_ersatz[g] * len(wahl))]
        else:
            grenze = max([q[i] for i in wahl]) - TIE
            beste, a, tie = -1.0, 0, block[3][t]
            for i in wahl:
                if q[i] >= grenze and tie[i] > beste:
                    beste, a = tie[i], i
        d = block[2][t][a]
        s2, r = bew[s][d], R[s][d]
        e = term[s2]
        zielwert = r + (0.0 if e else GAMMA * max([Q[s2][i] for i in wahl_je[s2]]))
        q[a] += ALPHA * (zielwert - q[a])
        out.append((s, a, s2))
        t += 1
        s = s2
        if e or t >= TEP:
            s, t, ep = w.start, 0, ep + 1
    x = np.array(out, dtype=np.int64)
    return x[:, 0], x[:, 1], x[:, 2]


def gleiche_uebergaenge(w: Welt, m: int) -> tuple:
    """m Übergänge, bei denen Zustand und erlaubte Aktion gleichverteilt gezogen sind (als hätte man überall Proben gesammelt)."""
    frei = np.flatnonzero(~w.endzustand)
    s = frei[rng.ganzzahl(100, rng.STROM_DATEN, w.seed, np.arange(m), len(frei))]
    e = erlaubt(w)[s]
    k = rng.ganzzahl(101, rng.STROM_DATEN, w.seed, np.arange(m), e.sum(axis=1))
    a = (np.cumsum(e, axis=1) <= k[:, None]).sum(axis=1)
    d = rutsch_richtung(a, rng.uniform(102, rng.STROM_DATEN, w.seed, np.arange(m)), w.p, "quer")
    return s, a.astype(np.int64), w.bewegung[s, d]


def uebergaenge(w: Welt, art: str, m: int) -> tuple:
    return fruehe_uebergaenge(w, m) if art == "frueh" else gleiche_uebergaenge(w, m)


def modell_aus_daten(S: int, daten: tuple) -> np.ndarray:
    """Häufigkeitsmodell P (S, 4, S) aus Übergängen; nie probierte Paare bleiben stehen."""
    s, a, s2 = daten
    C = np.zeros((S, 4, S))
    np.add.at(C, (s, a, s2), 1.0)
    n = C.sum(axis=2)
    return np.where(n[:, :, None] > 0, C / np.maximum(n, 1)[:, :, None], np.eye(S)[:, None, :])


def plane_alle(Pm: np.ndarray, ziele, maske: np.ndarray, tol: float = 1e-8, maximal: int = 2000) -> np.ndarray:
    """Wertiteration im geschätzten Modell für viele Ziele zugleich (Schritt -1, Ziel +10). Rückgabe (S, Zahl der Ziele): gierige Aktion je Feld,
    bei Gleichstand (1e-9) die erste. Jedes Ziel bleibt nach Erreichen der Toleranz stehen."""
    S, ziele = Pm.shape[0], np.asarray(ziele)
    G = len(ziele)
    flach = Pm.reshape(S * 4, S)
    R = -1.0 + 10.0 * Pm[:, :, ziele]
    V = np.zeros((S, G))
    Q = np.zeros((S, 4, G))
    offen = np.ones(G, dtype=bool)
    for _ in range(maximal):
        idx = np.flatnonzero(offen)
        Qa = R[:, :, idx] + GAMMA * (flach @ V[:, idx]).reshape(S, 4, len(idx))
        Qa[ziele[idx], :, np.arange(len(idx))] = 0.0                  # im Ziel endet die Fahrt
        Qa = np.where(maske[:, :, None], Qa, -np.inf)
        Vn = Qa.max(axis=1)
        Q[:, :, idx] = Qa
        fertig = np.abs(Vn - V[:, idx]).max(axis=0) < tol
        V[:, idx] = Vn
        offen[idx[fertig]] = False
        if not offen.any():
            break
    return (Q >= Q.max(axis=1, keepdims=True) - 1e-9).argmax(axis=1)


def abschnitt_daten(art: str, m: int, hallen=HALLEN) -> dict:
    """Merkmale der alten Regeln (und der ziellosen Regel) aus m alten Übergängen; neu planen im selben Modell. Rutschen 0,1."""
    res = {n: [] for n in ("planen", "gpi1", "gpi4", "zufall")}
    for h in hallen:
        g0 = grund(h, BASIS_P)
        w, maske = g0.welt, g0.maske
        Pm = modell_aus_daten(w.n, uebergaenge(w, art, m))
        F = [A.merkmale(Pm, pi) for pi in g0.regeln]
        plaene = plane_alle(Pm, g0.neu, maske)
        werte = {n: np.zeros((len(g0.neu), 2)) for n in res}
        for i, g in enumerate(g0.neu):
            regeln = {
                "planen": plaene[:, i],
                "gpi1": ev.gpi_regel(F, g0.regeln, 1, g, maske),
                "gpi4": ev.gpi_regel(F, g0.regeln, 4, g, maske),
                "zufall": A.zufalls_regel(Pm, maske, g),
            }
            for n, pi in regeln.items():
                werte[n][i] = ev.guete_und_erreicht(g0.P, pi, w.start, g, g0.vstern[g])
        for n in res:
            res[n].append(werte[n])
    return {n: zaehlen(v) for n, v in res.items()}


# ------------------------------------------------------------------ Empfindlichkeit

def achsen_namen() -> list[str]:
    return [f"tol{t:g}" for t in TOLERANZEN] + [f"rund{r:g}" for r in RUNDUNGEN]


def abschnitt_achsen(K: int, hallen=HALLEN) -> dict:
    """Güte von GPI (Rutschen 0,1), wenn die Gleichstandsgrenze anders liegt oder F vorher gerundet wird."""
    res = {n: [] for n in achsen_namen()}
    for h in hallen:
        g0 = grund(h, BASIS_P)
        w = g0.welt
        werte = {n: np.zeros((len(g0.neu), 2)) for n in res}
        for i, g in enumerate(g0.neu):
            for tol in TOLERANZEN:
                pi = ev.gpi_regel(g0.F, g0.regeln, K, g, g0.maske, tol=tol, rel=tol if tol >= 1e-9 else 1e-10)
                werte[f"tol{tol:g}"][i] = ev.guete_und_erreicht(g0.P, pi, w.start, g, g0.vstern[g])
            for r in RUNDUNGEN:
                pi = ev.gpi_regel(g0.F, g0.regeln, K, g, g0.maske, runde=r)
                werte[f"rund{r:g}"][i] = ev.guete_und_erreicht(g0.P, pi, w.start, g, g0.vstern[g])
        for n in res:
            res[n].append(werte[n])
    return {n: zaehlen(v) for n, v in res.items()}


def abschnitte() -> dict:
    """Name -> Funktion ohne Argumente, in Rechenreihenfolge."""
    out = {f"haupt_{p:g}": (lambda p=p: abschnitt_haupt(p)) for p in P_WERTE}
    out.update({f"achsen_{K}": (lambda K=K: abschnitt_achsen(K)) for K in ACHSEN_K})
    out.update({f"daten_{a}_{m}": (lambda a=a, m=m: abschnitt_daten(a, m)) for a in DATEN_ARTEN for m in DATEN_M})
    return out
