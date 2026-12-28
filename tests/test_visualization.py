"""Die Bilder: die Halle zeigt Ziele und Wege, die Karte zeigt jede Kategorie mit Zeichen."""

import naw_algorithm as A
import naw_constants as C
import naw_evaluation as ev
import naw_visualization as V


def test_halle_zeigt_neues_ziel_alte_ziele_und_beide_wege():
    g = ev.grundlage(3, 0.1)
    w = g.welt
    a = ev.ansicht(g, 2)
    fig = V.figur_halle(w, g.alt4[:2], a.ziel, a.weg_alt, a.weg_gpi, "alt", "gpi")
    assert [t.name for t in fig.data] == ["alt", "gpi"]
    assert [x.text for x in fig.layout.annotations] == ["Start", "Neu", "A1", "A2"]


def test_karte_zeigt_jede_kategorie_mit_zeichen_und_hover_je_ziel():
    g = ev.grundlage(3, 0.1)
    a = ev.ansicht(g, 1)
    beste = ev.beste_alte_alle(g, 1)
    hover = V.hovertexte(g.welt, g.neu, a.kategorie, beste[:, 0], g.gpi[:, 0, 0], g.zufall[:, 0])
    assert len(hover) == len(g.neu) and hover[0].startswith("Zeile ")
    fig = V.figur_karte(g.welt, g.neu, a.kategorie, g.alt4[:1], g.alt4[1:], a.ziel, hover)
    d = fig.to_plotly_json()
    texte = [x["text"] for x in d["layout"]["annotations"]]
    for kat in (ev.NACHGEFAHREN, ev.NUR_GPI, ev.NICHT):
        assert texte.count(V.ZEICHEN[kat]) == a.kategorie.count(kat)
    assert "A1" in texte and "(A2)" in texte and "(A4)" in texte and "Start" in texte
    assert [t["name"] for t in d["data"][1:]] == [f"{V.ZEICHEN[k]} {V.NAMEN[k]}" for k in (0, 1, 2)]
    assert d["layout"]["xaxis"]["fixedrange"] and d["layout"]["yaxis"]["fixedrange"]


def test_unerreichbare_felder_sehen_aus_wie_regale():
    for halle in range(30):
        w = A.halle(halle)
        regale = V._regale(w)
        assert set(regale) == {(r, c) for r in range(10) for c in range(10)} - set(w.zellen)
