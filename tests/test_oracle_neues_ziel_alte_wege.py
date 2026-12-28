"""Orakel: jede Kernroutine der Demo gegen einen anderen Rechenweg.

Eigene Übergänge aus den Zellkoordinaten (ohne `naw_world`-Matrizen), eigene Wertiteration (Gauss-Seidel), Merkmale als Fixpunkt statt Lineargleichung,
Bewertung über Iteration, GPI mit Schleifen je Feld, Häufigkeitsmodell als Zählung in einem Wörterbuch."""

from collections import defaultdict

import numpy as np
import pytest

import naw_algorithm as A
import naw_evaluation as ev
import naw_messung as M
from naw_change import erlaubt

GAMMA = 0.99
SCHRITT = ((-1, 0), (0, 1), (1, 0), (0, -1))          # N, O, S, W
HALLEN = (0, 1, 3, 5, 12)


def eigene_welt(w, p):
    """Übergänge und erlaubte Richtungen allein aus den Zellen: quer rutschen je p/2, gegen Regal oder Rand stehen bleiben."""
    index = {z: i for i, z in enumerate(w.zellen)}
    n = len(w.zellen)
    ziel_in = [[index.get((z[0] + dr, z[1] + dc), i) for dr, dc in SCHRITT] for i, z in enumerate(w.zellen)]
    P = np.zeros((n, 4, n))
    for s in range(n):
        for a in range(4):
            for d, q in ((a, 1 - p), ((a + 1) % 4, p / 2), ((a - 1) % 4, p / 2)):
                P[s, a, ziel_in[s][d]] += q
    maske = [[ziel_in[s][a] != s for a in range(4)] for s in range(n)]
    for zeile in maske:
        if not any(zeile):
            zeile[:] = [True] * 4
    return P, np.array(maske)


def werte_iteration(P, maske, g, schritt, ziel_lohn, tol=1e-12):
    """Gauss-Seidel: V und gierige Werte bei Ziel g (endet dort)."""
    n = P.shape[0]
    V = [0.0] * n
    while True:
        delta = 0.0
        for s in range(n):
            if s == g:
                continue
            neu = max(sum(P[s, a, t] * (schritt + (ziel_lohn if t == g else 0.0) + GAMMA * (0.0 if t == g else V[t])) for t in np.flatnonzero(P[s, a]))
                      for a in range(4) if maske[s, a])
            delta = max(delta, abs(neu - V[s]))
            V[s] = neu
        if delta < tol:
            return np.array(V)


def merkmale_fixpunkt(P, pi, runden=3000):
    """h[g, s]: Erwartung von gamma^T bei Start in s (h[g, g] = 1), F = gamma P h; reine Iteration."""
    n = P.shape[0]
    Ppi = P[np.arange(n), pi]
    h = np.eye(n)
    for _ in range(runden):
        h = GAMMA * (h @ Ppi.T)
        np.fill_diagonal(h, 1.0)
    return GAMMA * np.einsum("sat,gt->sag", P, h)


def bewerte_iteration(P, pi, start, g, schritte=80):
    """Güte-Zähler und Ankunft in 80 Schritten durch Fortschreiben der Verteilung."""
    n = P.shape[0]
    d = np.zeros(n)
    d[start] = 1.0
    V, an, da = 0.0, 0.0, 0.0
    for t in range(1, 4000):
        d = d @ P[np.arange(n), pi]
        an = d[g]
        d[g] = 0.0
        V += 10 * GAMMA ** (t - 1) * an
        if t <= schritte:
            da += an
    return V, da


@pytest.mark.parametrize("halle", HALLEN)
@pytest.mark.parametrize("p", (0.0, 0.1, 0.3))
def test_uebergaenge_und_fahrverbot(halle, p):
    w = A.halle(halle)
    P, maske = eigene_welt(w, p)
    assert np.allclose(A.offen(w, p), P, atol=1e-15)
    assert (erlaubt(w) == maske).all()


@pytest.mark.parametrize("halle", (0, 3, 5))
def test_alte_regel_und_bestmoeglicher_wert_gegen_eigene_iteration(halle):
    w = A.halle(halle)
    P, maske = eigene_welt(w, 0.1)
    for ziel in A.zufalls_ziele(w)[:5]:
        V = werte_iteration(P, maske, ziel, -1.0, 10.0)
        pi = A.alte_regel(w, ziel, 0.1)
        ar = np.arange(w.n)
        assert maske[ar, pi].all()
        frei = ar != ziel
        q = np.where(maske, P @ np.where(frei, V, 0.0) * GAMMA - 1.0 + 10.0 * P[:, :, ziel], -np.inf)
        assert np.allclose(q[ar, pi][frei], q.max(axis=1)[frei], atol=1e-6)            # gierig bezüglich der optimalen Werte
        V_guete = werte_iteration(P, maske, ziel, 0.0, 10.0)
        assert A.v_stern(w, ziel, 0.1) == pytest.approx(V_guete[w.start], abs=1e-8)


@pytest.mark.parametrize("halle", HALLEN)
@pytest.mark.parametrize("p", (0.0, 0.3))
def test_merkmale_gegen_fixpunkt(halle, p):
    w = A.halle(halle)
    P = A.offen(w, p)
    pi = A.alte_regel(w, A.zufalls_ziele(w)[0], p)
    assert np.allclose(A.merkmale(P, pi), merkmale_fixpunkt(P, pi), atol=1e-9)


@pytest.mark.parametrize("halle", (0, 3, 5))
def test_bewerten_gegen_fortschreiben_der_verteilung(halle):
    w = A.halle(halle)
    P = A.offen(w, 0.1)
    reihe = A.zufalls_ziele(w)
    pi = A.alte_regel(w, reihe[0], 0.1)
    for g in reihe[4:10]:
        V, da = bewerte_iteration(P, pi, w.start, g)
        V_demo, da_demo = A.bewerte(P, pi, w.start, g)
        assert V_demo == pytest.approx(V, abs=1e-8) and da_demo == pytest.approx(da, abs=1e-10)


def gpi_schleife(F_liste, bevorzugt, maske, tol=1e-9):
    n = bevorzugt.shape[0]
    out = []
    for s in range(n):
        wert = [max(F[s, a] for F in F_liste) if maske[s, a] else None for a in range(4)]
        m = max(v for v in wert if v is not None)
        beste = [a for a in range(4) if wert[a] is not None and wert[a] >= m - tol - tol * abs(m)]
        out.append(int(bevorzugt[s]) if int(bevorzugt[s]) in beste else beste[0])
    return np.array(out)


@pytest.mark.parametrize("halle", HALLEN)
def test_gpi_gegen_schleife_und_nie_eine_verbotene_richtung(halle):
    g0 = ev.grundlage(halle, 0.1)
    ar = np.arange(g0.welt.n)
    for g in g0.neu[::7]:
        for K in (1, 2, 4):
            pi = ev.gpi_regel(g0.F, g0.regeln, K, g, g0.maske)
            assert (pi == gpi_schleife([f[:, :, g] for f in g0.F[:K]], g0.regeln[0], g0.maske)).all()
            assert g0.maske[ar, pi].all()
        assert g0.maske[ar, A.zufalls_regel(g0.P, g0.maske, g)].all()
    for pi in g0.regeln:
        assert g0.maske[ar, pi].all()


@pytest.mark.parametrize("halle", (0, 3, 5))
@pytest.mark.parametrize("p", (0.0, 0.1))
def test_satz_von_der_verbesserung_nie_schlechter_als_eine_alte_regel(halle, p):
    """Barreto u. a. 2017, Satz 1 (exakte Werte): die befragte Regel ist in keinem Feld schlechter als jede alte Regel (Merkmal: erstes Betreten)."""
    w = A.halle(halle)
    g0 = ev.grundlage(halle, p)
    for g in g0.neu[::9]:
        pi = ev.gpi_regel(g0.F, g0.regeln, 4, g, g0.maske)
        h_gpi = merkmale_fixpunkt(g0.P, pi, 1500)[np.arange(w.n), pi, g]
        for alt in g0.regeln:
            h_alt = merkmale_fixpunkt(g0.P, alt, 1500)[np.arange(w.n), alt, g]
            assert (h_gpi >= h_alt - 1e-7).all(), (halle, p, g)


@pytest.mark.parametrize("halle", (0, 5))
def test_ziellose_merkmale_gegen_fixpunkt(halle):
    g0 = ev.grundlage(halle, 0.1)
    n = g0.welt.n
    wahl = g0.maske / g0.maske.sum(axis=1, keepdims=True)
    Pz = np.einsum("sa,sat->st", wahl, g0.P)
    for g in g0.neu[::11]:
        h = np.zeros(n)
        h[g] = 1.0
        for _ in range(5000):
            h = GAMMA * (Pz @ h)
            h[g] = 1.0
        assert np.allclose(A.zufalls_merkmale(g0.P, g0.maske, g), GAMMA * (g0.P @ h), atol=1e-10)


@pytest.mark.parametrize("halle", (0, 3))
def test_neu_planen_zaehlt_wie_eine_eigene_wertiteration(halle):
    w = A.halle(halle)
    P, maske = eigene_welt(w, 0.1)
    ziel = A.zufalls_ziele(w)[4]
    vs = werte_iteration(P, maske, ziel, 0.0, 10.0)[w.start]
    V = np.zeros(w.n)
    for n in range(1, 100):
        Q = np.full((w.n, 4), -np.inf)
        for s in range(w.n):
            if s != ziel:
                for a in range(4):
                    if maske[s, a]:
                        Q[s, a] = -1.0 + 10.0 * P[s, a, ziel] + GAMMA * sum(P[s, a, t] * V[t] for t in np.flatnonzero(P[s, a]) if t != ziel)
        V = np.where(np.arange(w.n) == ziel, 0.0, np.max(Q, axis=1))
        pi = np.array([next((a for a in range(4) if maske[s, a] and Q[s, a] >= Q[s].max() - 1e-9), int(maske[s].argmax())) for s in range(w.n)])
        if bewerte_iteration(P, pi, w.start, ziel)[0] >= 0.95 * vs - 1e-12:
            break
    assert A.plan_durchlaeufe(w, ziel, 0.1)[0] == n


def test_haeufigkeitsmodell_und_planen_fuer_viele_ziele():
    w = A.halle(3)
    daten = M.gleiche_uebergaenge(w, 1500)
    Pm = M.modell_aus_daten(w.n, daten)
    zaehlung, je = defaultdict(int), defaultdict(int)
    for s, a, t in zip(*daten):
        zaehlung[(s, a, t)] += 1
        je[(s, a)] += 1
    for s in range(w.n):
        for a in range(4):
            if je[(s, a)] == 0:
                assert Pm[s, a, s] == 1.0 and Pm[s, a].sum() == 1.0              # nie probiert: bleibt stehen
            else:
                for t in range(w.n):
                    assert Pm[s, a, t] == pytest.approx(zaehlung[(s, a, t)] / je[(s, a)])
    maske = erlaubt(w)
    ziele = A.zufalls_ziele(w)[:5]
    viele = M.plane_alle(Pm, ziele, maske)
    for j, g in enumerate(ziele):
        V = np.zeros(w.n)
        for _ in range(2000):
            Q = np.where(maske, -1.0 + 10.0 * Pm[:, :, g] + GAMMA * (Pm @ V), -np.inf)
            Q[g] = 0.0
            Q = np.where(maske, Q, -np.inf)
            neu = Q.max(axis=1)
            fertig = np.abs(neu - V).max() < 1e-8
            V = neu
            if fertig:
                break
        assert (viele[:, j] == (Q >= Q.max(axis=1, keepdims=True) - 1e-9).argmax(axis=1)).all()


@pytest.mark.parametrize("art", M.DATEN_ARTEN)
def test_alte_uebergaenge_sind_moegliche_fahrten(art):
    w = A.halle(1)
    s, a, t = M.uebergaenge(w, art, 500)
    assert len(s) == len(a) == len(t) == 500
    maske = erlaubt(w)
    assert maske[s, a].all()
    for x, y, z in zip(s, a, t):
        assert z in {w.bewegung[x, d] for d in (y, (y + 1) % 4, (y + 3) % 4)}
    assert not w.endzustand[s].any()
    if art == "frueh":                                                 # aufeinanderfolgende Schritte einer Fahrt hängen zusammen
        assert all(nxt in (cur, w.start) for cur, nxt in zip(t[:-1], s[1:]))
