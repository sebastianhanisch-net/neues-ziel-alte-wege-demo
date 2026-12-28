"""Die zwei Bilder der Demo (Plotly, Achsen fest): die Halle mit den Wegen (`naw_grid.hallenbild`) und die Karte „Welche Ziele gehen?“."""

import plotly.graph_objects as go

import naw_constants as C
from naw_evaluation import NACHGEFAHREN, NICHT, NUR_GPI, guete_text
from naw_grid import FARBE_ALT, FARBE_FELD, FARBE_REGAL, FARBE_START, hallenbild

NAMEN = {NACHGEFAHREN: "schon nachgefahren", NUR_GPI: "nur je Feld befragt (GPI)", NICHT: "auch mit GPI nicht"}
FARBEN = {NACHGEFAHREN: C.FARBE_ALTREGEL, NUR_GPI: C.FARBE_GPI, NICHT: C.FARBE_NICHT}
ZEICHEN = {NACHGEFAHREN: "✓", NUR_GPI: "+", NICHT: "–"}
TEXT_FARBE = {NACHGEFAHREN: "#18181b", NUR_GPI: "#ffffff", NICHT: "#3f3f46"}


def _regale(welt):
    """Regale und die (seltenen) freien Felder, die vom Start aus nie erreichbar sind: beide gehören nicht zur Halle."""
    frei = set(welt.zellen)
    return [(r, c) for r in range(welt.zeilen) for c in range(welt.spalten) if (r, c) not in frei]


def _rechteck(z, farbe, rand=None):
    r, c = z
    return {"type": "rect", "x0": c - 0.47, "x1": c + 0.47, "y0": r - 0.47, "y1": r + 0.47, "fillcolor": farbe,
            "line": {"width": 3, "color": rand} if rand else {"width": 0}, "layer": "above" if rand else "below"}


def _schrift(z, text, farbe, groesse):
    return {"x": z[1], "y": z[0], "text": text, "showarrow": False, "font": {"size": groesse, "color": farbe}}


def _achsen(fig, welt, hoehe_px, shapes, annotations):
    fig.update_xaxes(range=[-0.55, welt.spalten - 0.45], visible=False, fixedrange=True, constrain="domain")
    fig.update_yaxes(range=[welt.zeilen - 0.45, -0.55], visible=False, fixedrange=True, scaleanchor="x")
    fig.update_layout(height=hoehe_px, margin={"l": 0, "r": 0, "t": 4, "b": 4}, plot_bgcolor="rgba(0,0,0,0)", showlegend=True,
                      legend={"orientation": "h", "y": -0.02}, shapes=shapes, annotations=annotations)
    return fig


def figur_halle(welt, alt_zustaende, ziel_neu, weg_alt, weg_gpi, name_alt, name_gpi, hoehe_px=420):
    """Halle mit dem neuen Ziel (grün), den alten Zielen (A1 …, grau) und den beiden Wegen (Zustandsfolgen): das Hallenbild der Linie."""
    ziele = [(welt.zellen[ziel_neu], "Neu")] + [(welt.zellen[z], f"A{i + 1}") for i, z in enumerate(alt_zustaende)]
    wege = [([welt.zellen[s] for s in weg_alt], C.FARBE_ALTREGEL, name_alt), ([welt.zellen[s] for s in weg_gpi], C.FARBE_GPI, name_gpi)]
    return hallenbild(welt.zeilen, welt.spalten, regale=_regale(welt), start=welt.zellen[welt.start], ziele=ziele, wege=wege, hoehe_px=hoehe_px)


def figur_karte(welt, zustaende, kategorie, alt_zustaende, reserve, ziel_neu, hover, hoehe_px=440):
    """Karte: je möglichem neuen Ziel eine Farbe und ein Zeichen. `zustaende` = Zustände der Karte, `kategorie` in derselben Reihenfolge,
    `reserve` = Felder, die erst bei mehr Regeln alte Ziele werden (nie neues Ziel), `hover` = Text je Zustand aus `zustaende`."""
    shapes, annotations = [], []

    def feld(z, farbe, text=None, textfarbe="#18181b", groesse=16):
        shapes.append(_rechteck(z, farbe))
        if text:
            annotations.append(_schrift(z, text, textfarbe, groesse))

    for z in _regale(welt):
        feld(z, FARBE_REGAL)
    for s, kat in zip(zustaende, kategorie):
        feld(welt.zellen[s], FARBEN[kat], ZEICHEN[kat], TEXT_FARBE[kat])
    for i, s in enumerate(alt_zustaende):
        feld(welt.zellen[s], FARBE_ALT, f"A{i + 1}", "#14532d", 11)
    for i, s in enumerate(reserve):
        feld(welt.zellen[s], FARBE_FELD, f"(A{len(alt_zustaende) + i + 1})", "#71717a", 10)
    feld(welt.zellen[welt.start], FARBE_START, "Start", "#1e3a8a", 10)
    if ziel_neu in zustaende:
        shapes.append(_rechteck(welt.zellen[ziel_neu], "rgba(0,0,0,0)", rand="#14532d"))

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[welt.zellen[s][1] for s in zustaende], y=[welt.zellen[s][0] for s in zustaende], mode="markers",
                             marker={"size": 24, "opacity": 0}, showlegend=False, text=hover, hovertemplate="%{text}<extra></extra>"))
    for kat in (NACHGEFAHREN, NUR_GPI, NICHT):
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name=f"{ZEICHEN[kat]} {NAMEN[kat]}",
                                 marker={"size": 13, "symbol": "square", "color": FARBEN[kat]}))
    return _achsen(fig, welt, hoehe_px, shapes, annotations)


def hovertexte(welt, zustaende, kategorie, alt_guete, gpi_guete, zufall_guete):
    """Hover je Zustand der Karte: Kategorie und die drei Güten (beste alte Regel, je Feld befragt, ziellos)."""
    return [(f"Zeile {welt.zellen[g][0] + 1}, Spalte {welt.zellen[g][1] + 1}: {NAMEN[k]}<br>"
             f"alte Regel {guete_text(a)}, GPI {guete_text(b)}, ziellose Regel {guete_text(z)}")
            for g, k, a, b, z in zip(zustaende, kategorie, alt_guete, gpi_guete, zufall_guete)]
