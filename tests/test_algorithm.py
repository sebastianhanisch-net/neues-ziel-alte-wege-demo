"""Kern gegen das Handbeispiel aus dem Plan (Flur 0 bis 4, Start 2, ohne Rutschen) und gegen einfache Eigenschaften."""

import numpy as np
import pytest

import naw_algorithm as A
import naw_constants as C

W, O = 3, 1                               # Westen, Osten (Norden und Süden führen im Flur ins Leere)
GAMMA = 0.99


def flur():
    """Fünf Felder in einer Reihe; Norden und Süden lassen den Roboter stehen und sind nicht wählbar."""
    P = np.zeros((5, 4, 5))
    for s in range(5):
        for a, t in ((0, s), (O, min(s + 1, 4)), (2, s), (W, max(s - 1, 0))):
            P[s, a, t] = 1.0
    maske = np.zeros((5, 4), dtype=bool)
    maske[:, O] = maske[:, W] = True
    maske[0, W] = maske[4, O] = False
    return P, maske


def nach_osten(maske):
    return np.where(maske[:, O], O, W)


def nach_westen(maske):
    return np.where(maske[:, W], W, O)


def test_handbeispiel_eine_regel_ziel_links_von_der_alten_fahrt():
    """Neues Ziel 1: erst nach Westen ist es nach einem Schritt da (F = 0,99), nach Osten fährt die Regel nie mehr zurück (F = 0)."""
    P, maske = flur()
    F = A.merkmale(P, nach_osten(maske))
    assert F[2, W, 1] == pytest.approx(GAMMA)
    assert F[2, O, 1] == pytest.approx(0.0, abs=1e-12)
    assert A.q_aus_fr(F[2, W, 1]) == pytest.approx(-1 + 10)                        # ein Schritt, dann +10
    assert A.q_aus_fr(F[2, O, 1]) == pytest.approx(-1 / (1 - GAMMA))               # nie: -1 für immer
    assert A.gpi(F[None, :, :, 1], nach_osten(maske), maske)[2] == W


def test_handbeispiel_ziel_hinter_dem_ruecken_kein_hinweis():
    """Neues Ziel 0: die alte Regel (nach Osten) betritt es nach keiner ersten Richtung; Gleichstand, also ihre eigene Richtung (Osten)."""
    P, maske = flur()
    F = A.merkmale(P, nach_osten(maske))
    assert F[2, W, 0] == pytest.approx(0.0, abs=1e-12) and F[2, O, 0] == pytest.approx(0.0, abs=1e-12)
    pi = A.gpi(F[None, :, :, 0], nach_osten(maske), maske)
    assert pi[2] == O
    assert A.bewerte(P, pi, 2, 0) == (pytest.approx(0.0), pytest.approx(0.0))      # nie da


def test_handbeispiel_mit_zweiter_regel_wird_das_ziel_erreicht():
    P, maske = flur()
    ost, west = nach_osten(maske), nach_westen(maske)
    F = np.stack([A.merkmale(P, pi)[:, :, 0] for pi in (ost, west)])
    assert F[1, 2, W] == pytest.approx(GAMMA ** 2)                                  # 0,9801
    assert A.q_aus_fr(F[1, 2, W]) == pytest.approx(-1 + GAMMA * 9)                  # 7,91
    pi = A.gpi(F, ost, maske)
    assert pi[2] == W
    V, erreicht = A.bewerte(P, pi, 2, 0)
    assert V == pytest.approx(10 * GAMMA) and erreicht == pytest.approx(1.0)        # zwei Schritte: 10 * 0,99


def test_handbeispiel_vergleich_mit_der_standardformel():
    """Der Plan nennt zum Vergleich die Zählung aller Besuche bis zum Ende der alten Fahrt (hier eigene Rechnung, nicht Teil der Demo): sie
    zieht auch bei Ziel 0 nach Osten."""
    P, maske = flur()
    ost, ende = nach_osten(maske), 4
    psi = np.zeros((5, 4, 5))                       # psi[s, a, x] = abgezinste Zahl der Betretungen von x
    for _ in range(3000):
        neu = np.zeros_like(psi)
        for s in range(5):
            for a in range(4):
                for t in np.flatnonzero(P[s, a]):
                    neu[s, a] += P[s, a, t] * np.eye(5)[t]
                    if t != ende:
                        neu[s, a] += P[s, a, t] * GAMMA * psi[t, ost[t]]
        psi = neu
    wert = lambda g, a: 10 * psi[2, a, g] - psi[2, a].sum()
    assert wert(1, W) == pytest.approx(6.06, abs=0.01) and wert(1, O) == pytest.approx(-1.99, abs=0.01)
    assert wert(0, O) == pytest.approx(-1.99, abs=0.01) and wert(0, W) == pytest.approx(-3.94, abs=0.01)


def test_gpi_gleichstand_erst_die_erste_alte_regel_dann_der_kleinste_index():
    maske = np.ones((1, 4), dtype=bool)
    F = np.array([[[0.5, 0.5, 0.2, 0.5]]])
    assert A.gpi(F, np.array([3]), maske).tolist() == [3]          # die bevorzugte Richtung ist unter den besten
    assert A.gpi(F, np.array([2]), maske).tolist() == [0]          # sonst der kleinste Index
    fast = np.array([[[0.5, 0.5 + 1e-12, 0.0, 0.0]]])
    assert A.gpi(fast, np.array([0]), maske).tolist() == [0]       # innerhalb der Toleranz: gleich


def test_q_aus_fr_waechst_mit_f():
    f = np.linspace(0, GAMMA, 50)
    assert np.all(np.diff(A.q_aus_fr(f)) > 0)


def test_alte_ziele_sind_die_ersten_einer_festen_reihenfolge_ohne_den_start():
    w = A.halle(3)
    reihe = A.zufalls_ziele(w)
    assert sorted(reihe) == [i for i in range(w.n) if i != w.start]
    assert reihe == A.zufalls_ziele(w)
    assert reihe != A.zufalls_ziele(A.halle(4))


def test_weg_endet_am_ziel_oder_bei_der_ersten_wiederholung():
    P, maske = flur()
    assert A.weg(P, nach_osten(maske), 2, 4) == [2, 3, 4]
    assert A.weg(P, nach_osten(maske), 2, 0) == [2, 3, 4, 3]        # am Ende muss die Regel zurück: erstes schon besuchtes Feld beendet den Weg
    assert A.weg(P, nach_westen(maske), 0, 0) == [0]


def test_neu_planen_liefert_eine_regel_mit_guete_ab_95_prozent():
    for halle in (0, 3, 5):
        w = A.halle(halle)
        ziel = A.zufalls_ziele(w)[C.K_MAX]
        n, pi = A.plan_durchlaeufe(w, ziel, 0.1)
        V, _ = A.bewerte(A.offen(w, 0.1), pi, w.start, ziel)
        assert n >= 1 and V >= 0.95 * A.v_stern(w, ziel, 0.1) - 1e-9
