"""Randfälle an den Reglerenden: jede Zahl alter Regeln, jedes Rutschen, erste und letzte Halle."""

import numpy as np
import pytest

import naw_algorithm as A
import naw_constants as C
import naw_evaluation as ev


@pytest.mark.parametrize("halle", (C.HALLE_MIN, C.HALLE_MAX))
@pytest.mark.parametrize("p", C.P_WERTE)
def test_grundlage_und_ansicht_an_den_reglerenden(halle, p):
    g = ev.grundlage(halle, p)
    assert len(g.alt4) == C.K_MAX and g.ziel_neu not in g.alt4 and g.ziel_neu != g.welt.start
    assert set(g.neu) == set(range(g.welt.n)) - {g.welt.start} - set(g.alt4)
    for K in C.K_WERTE:
        a = ev.ansicht(g, K)
        assert 0 <= a.alt[0] <= 1 + 1e-9 and 0 <= a.gpi[0] <= 1 + 1e-9 and 0 <= a.zufall[0] <= 1 + 1e-9
        assert a.n_alt <= a.n_gpi <= a.n_ziele and a.n_zufall <= a.n_ziele
        assert a.weg_alt[0] == g.welt.start == a.weg_gpi[0]
        assert a.n_ziele == len(g.neu) and len(a.kategorie) == a.n_ziele
        art, text = ev.verdict_ziel(K, a.alt[0], a.gpi[0], a.gpi[1], a.zufall[0])
        assert art in ("success", "info", "warning") and text


def test_mehr_alte_regeln_machen_nie_weniger_ziele_bei_der_besten_regel():
    g = ev.grundlage(3, 0.1)
    z = [ev.beste_alte_alle(g, K)[:, 0] for K in C.K_WERTE]
    assert np.all(z[1] >= z[0] - 1e-12) and np.all(z[2] >= z[1] - 1e-12)


def test_im_alten_ziel_ist_die_alte_regel_am_ziel():
    w = A.halle(3)
    for ziel in A.zufalls_ziele(w)[:4]:
        pi = A.alte_regel(w, ziel, 0.1)
        V, da = A.bewerte(A.offen(w, 0.1), pi, w.start, ziel)
        assert V / A.v_stern(w, ziel, 0.1) == pytest.approx(1.0, abs=1e-6) and da > 0.99
