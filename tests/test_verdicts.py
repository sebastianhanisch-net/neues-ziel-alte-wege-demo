"""Verdikt und Textbausteine an gesetzten Werten: jeder Zweig, jede Schwelle und jede genannte Zahl."""

import pytest

import naw_evaluation as ev


def test_nur_befragt_reicht_eine_regel():
    art, text = ev.verdict_ziel(1, 0.01, 1.0, 1.0, 1.0)
    assert art == "success"
    assert text.startswith("**Nur nachgefahren reicht die alte Regel nicht; je Feld neu befragt, reicht sie.**")
    assert "(Güte: alte Regel 1 %, GPI 100 %.)" in text and text.endswith("Die ziellose Regel findet hier den Weg.")


def test_nur_befragt_mehrere_regeln():
    art, text = ev.verdict_ziel(4, 0.0, 0.97, 1.0, 0.996)
    assert art == "success" and "Keine der Regeln allein reicht; je Feld die passende gefragt, reicht es." in text
    assert "beste alte Regel 0 %, GPI 97 %" in text


def test_nachfahren_reicht_ist_info():
    art, text = ev.verdict_ziel(1, 0.999, 0.999, 1.0, 1.0)
    assert art == "info" and text.startswith("**Hier reicht es, eine alte Regel nachzufahren.**")


def test_schwelle_95_prozent_gilt_inklusive():
    assert ev.verdict_ziel(1, 0.5, 0.95, 1.0, 0.0)[0] == "success"
    assert ev.verdict_ziel(1, 0.95, 0.95, 1.0, 0.0)[0] == "info"
    assert ev.verdict_ziel(1, 0.5, 0.9499, 1.0, 0.0)[0] == "warning"


def test_unterwegs_aber_mit_umweg_und_grenze_bei_der_haelfte():
    art, text = ev.verdict_ziel(2, 0.3, 0.9, 0.5, 1.0)
    assert art == "warning" and "Unterwegs zum Ziel, aber mit Umweg oder nicht sicher." in text
    art, text = ev.verdict_ziel(2, 0.3, 0.9, 0.49, 1.0)
    assert art == "warning" and "geben die alten Regeln kaum einen Hinweis." in text
    assert "gibt die alte Regel kaum einen Hinweis." in ev.verdict_ziel(1, 0.0, 0.0, 0.0, 0.0)[1]


def test_satz_zur_ziellosen_regel_in_drei_faellen():
    assert ev.verdict_ziel(1, 0.0, 1.0, 1.0, 1.0)[1].endswith("Die ziellose Regel findet hier den Weg.")
    assert ev.verdict_ziel(1, 0.0, 1.0, 1.0, 0.5)[1].endswith("Die ziellose Regel schafft es hier nicht.")
    assert ev.verdict_ziel(1, 0.0, 0.2, 0.2, 0.5)[1].endswith("Die ziellose Regel schafft es auch nicht.")


def test_guete_text_rundet_nicht_ueber_die_schwelle_oder_auf_falsche_hundert():
    assert ev.guete_text(1.0) == "100 %" and ev.guete_text(0.999) == "99,9 %"
    assert ev.guete_text(0.97) == "97 %" and ev.guete_text(0.008) == "1 %" and ev.guete_text(0.0) == "0 %"
    assert ev.guete_text(0.9499) == "94,9 %"            # nicht „95 %“, denn die Schwelle ist nicht erreicht
    assert ev.guete_text(0.95) == "95 %"


def test_prozent_nie_hundert_wenn_etwas_fehlt():
    assert ev.prozent(2154 / 2155, 1) == "99,9 %" and ev.prozent(1.0, 1) == "100,0 %" and ev.prozent(0.9999) == "99 %"
    assert ev.prozent(1 - 1e-9) == "100 %"            # Rundungsrest der Rechnung, kein fehlender Fall
    assert ev.prozent(0.516, 1) == "51,6 %" and ev.komma(0.1, 1) == "0,1"


def test_satz_zum_neuplanen_einzahl_und_mehrzahl():
    assert "nach 1 Durchlauf über alle Felder." in ev.satz_planen(1)
    assert "nach 7 Durchläufen über alle Felder." in ev.satz_planen(7)


def test_satz_zur_karte_nennt_die_zaehler():
    a = ev.Ansicht(1, 5, 0, (0.0, 0.0), (1.0, 1.0), (1.0, 1.0), (0,), (0,), (), 75, 6, 53, 75)
    assert ev.satz_karte(1, a) == ("Die alte Regel schafft nachgefahren 6 von 75 neuen Zielen, je Feld befragt sind es 53. "
                                   "Die ziellose Regel, je Feld befragt, schafft in dieser Halle 75 von 75.")
    assert ev.satz_karte(4, a).startswith("Eine der 4 alten Regeln schafft")


def test_satz_ueber_dreissig_hallen():
    text = ev.satz_dreissig(0.1, 1, (187, 2155), (1113, 2155), (2155, 2155))
    assert "die alte Regel nachgefahren 8,7 % (187 von 2155), je Feld befragt 51,6 % (1113 von 2155)" in text
    assert "100,0 % (2155 von 2155)" in text and "Rutschen 0,1" in text
    assert "die beste von 4 alten Regeln" in ev.satz_dreissig(0.0, 4, (1, 2), (1, 2), (2154, 2155))
    assert "99,9 % (2154 von 2155)" in ev.satz_dreissig(0.0, 4, (1, 2), (1, 2), (2154, 2155))


def test_kategorien_ordnen_nach_beste_regel_dann_gpi():
    g = ev.grundlage(3, 0.1)
    kat = ev.kategorien(g, 1)
    beste = ev.beste_alte_alle(g, 1)[:, 0]
    gpi = g.gpi[:, 0, 0]
    for k, b, q in zip(kat, beste, gpi):
        assert k == (ev.NACHGEFAHREN if b >= 0.95 else ev.NUR_GPI if q >= 0.95 else ev.NICHT)


@pytest.mark.parametrize("zeile,K,erwartet", [
    ([[0.2, 0.5], [0.9, 0.3]], 2, 1),       # höhere Güte
    ([[0.9, 0.5], [0.9, 0.7]], 2, 1),       # gleiche Güte: öfter erreicht
    ([[0.9, 0.7], [0.9, 0.7]], 2, 0),       # gleich: die frühere
    ([[0.2, 0.5], [0.9, 0.3]], 1, 0),       # nur die ersten K zählen
])
def test_beste_alte_regel(zeile, K, erwartet):
    import numpy as np
    assert ev.beste_alte(np.array(zeile + [[0.0, 0.0]] * 2), K) == erwartet
