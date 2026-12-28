"""Jede Zahl in README und App ist belegt: Sie wird aus `naw_daten.json` gebaut (teure Reihen) und an Stichproben neu gerechnet."""

from pathlib import Path
from statistics import median

import pytest

import naw_constants as C
import naw_evaluation as ev
import naw_messung as M
import naw_tabelle as T

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
STICHPROBE = (0, 3, 17)


def _p1(anteil):
    return ev.prozent(anteil, 1)


def _ab95(z):
    return z["ab95"] / z["n"]


def _ok(x):
    return x >= C.SCHWELLE - C.GERADE_NOCH


def test_tabelle_der_hauptzahlen_steht_so_in_der_readme():
    for p in C.P_WERTE:
        h = T.haupt(p)
        for K in C.K_WERTE:
            gz = h[f"gezeigt{K}"]
            zeile = (f"| {ev.komma(p, 0 if p == 0 else 1)} | {K} | {_p1(_ab95(h[f'beste{K}']))} | {_p1(_ab95(h[f'gpi{K}']))} | "
                     f"{_p1(h[f'gpi{K}']['selten'] / h[f'gpi{K}']['n'])} | {sum(_ok(x['alt'][0]) for x in gz)} / {sum(_ok(x['gpi'][0]) for x in gz)} |")
            assert zeile in README, zeile


def test_zahl_der_ziele_und_gpi_in_jeder_halle_besser():
    for p in C.P_WERTE:
        h = T.haupt(p)
        for K in C.K_WERTE:
            assert h[f"beste{K}"]["n"] == 2155
            assert all(g > b + 1e-12 for g, b in zip(h[f"gpi{K}"]["je_halle"], h[f"beste{K}"]["je_halle"])), (p, K)
    assert "2155 bei 30 Hallen" in README and "in allen 9 Einstellungen in 30 von 30 Hallen" in README


def test_ziellose_regel():
    z = {p: T.haupt(p)["zufall"] for p in C.P_WERTE}
    assert (z[0.0]["ab95"], z[0.1]["ab95"], z[0.3]["ab95"]) == (2154, 2155, 2155)
    assert f"p = 0: {z[0.0]['ab95']} von {z[0.0]['n']} Zielen ({_p1(_ab95(z[0.0]))})" in README
    assert "p = 0,1 und 0,3: 2155 von 2155" in README
    for p in C.P_WERTE:
        assert sum(_ok(x["zufall"][0]) for x in T.haupt(p)["gezeigt1"]) == 30
    assert "das gezeigte Ziel in 30 von 30 Hallen" in README


def test_schwelle_99_prozent_und_neuplanen():
    h = T.haupt(0.1)["gpi1"]
    assert f"Bei 99 % statt 95 % sind es {_p1(h['ab99'] / h['n'])} statt {_p1(_ab95(h))}" in README
    med = {p: median(T.haupt(p)["durchlaeufe"]) for p in C.P_WERTE}
    werte = " ".join(ev.komma(med[p], 1).replace(",0", "") for p in C.P_WERTE)
    assert werte == "5,5 7 7,5"
    assert "5,5 (p = 0), 7 (0,1), 7,5 (0,3); 1 bis 14" in README
    assert min(min(T.haupt(p)["durchlaeufe"]) for p in C.P_WERTE) == 1 and max(max(T.haupt(p)["durchlaeufe"]) for p in C.P_WERTE) == 14


def test_daten_modell_in_readme_und_app():
    namen = [f"daten_{a}_{m}" for a in M.DATEN_ARTEN for m in M.DATEN_M]

    def band(was):
        werte = [_ab95(T.abschnitt(n)[was]) for n in namen]
        return f"{_p1(min(werte))} bis {_p1(max(werte))}"

    satz = (f"GPI mit 1 Regel {band('gpi1')}, mit 4 Regeln {band('gpi4')}, ziellos {band('zufall')}; neu planen im selben Modell {band('planen')}.")
    assert satz in README, satz


def test_empfindlichkeit():
    a1, a4 = T.abschnitt("achsen_1"), T.abschnitt("achsen_4")
    h = T.haupt(0.1)
    text = (f"F vor dem Vergleich auf 0,01 gerundet: {_p1(_ab95(a1['rund0.01']))} / {_p1(_ab95(a4['rund0.01']))} statt {_p1(_ab95(h['gpi1']))} / {_p1(_ab95(h['gpi4']))}. "
            f"Gleichstandsgrenze von 10⁻¹⁵ bis 10⁻⁴: {_p1(_ab95(a1['tol1e-15']))} bis {_p1(_ab95(a1['tol0.0001']))} (K = 1), "
            f"{_p1(_ab95(a4['tol1e-15']))} bis {_p1(_ab95(a4['tol0.0001']))} (K = 4)")
    assert text in README, text
    assert _ab95(a1["tol1e-09"]) == _ab95(h["gpi1"]) and _ab95(a4["tol1e-09"]) == _ab95(h["gpi4"])      # Grundeinstellung


@pytest.mark.parametrize("p", C.P_WERTE)
def test_stichprobe_der_hauptreihe_neu_gerechnet(p):
    gespeichert = T.haupt(p)
    neu = M.abschnitt_haupt(p, hallen=STICHPROBE)
    for i, h in enumerate(STICHPROBE):
        for K in C.K_WERTE:
            for was in (f"beste{K}", f"gpi{K}"):
                assert neu[was]["je_halle"][i] == pytest.approx(gespeichert[was]["je_halle"][h], abs=0.03), (p, h, was)
            for feld in ("alt", "gpi", "zufall"):
                assert neu[f"gezeigt{K}"][i][feld] == pytest.approx(gespeichert[f"gezeigt{K}"][h][feld], abs=1e-6), (p, h, K, feld)
            assert neu[f"gezeigt{K}"][i]["ziel"] == gespeichert[f"gezeigt{K}"][h]["ziel"]
        assert neu["zufall"]["je_halle"][i] == pytest.approx(gespeichert["zufall"]["je_halle"][h], abs=0.03)
        assert neu["durchlaeufe"][i] == gespeichert["durchlaeufe"][h]


@pytest.mark.parametrize("art", M.DATEN_ARTEN)
def test_stichprobe_daten_modell_neu_gerechnet(art):
    neu = M.abschnitt_daten(art, 2000, hallen=(0,))
    alt = T.abschnitt(f"daten_{art}_2000")
    for was in ("planen", "gpi1", "gpi4", "zufall"):
        assert neu[was]["je_halle"][0] == pytest.approx(alt[was]["je_halle"][0], abs=0.03), was


def test_stichprobe_empfindlichkeit_neu_gerechnet():
    neu = M.abschnitt_achsen(1, hallen=(0,))
    alt = T.abschnitt("achsen_1")
    for name in M.achsen_namen():
        grenze = 0.15 if name == "tol1e-15" else 0.03        # bei 1e-15 entscheidet Rechenrauschen: je BLAS kann mehr kippen
        assert neu[name]["je_halle"][0] == pytest.approx(alt[name]["je_halle"][0], abs=grenze), name


def test_presets_erfuellen_ihre_auswahlregel_und_die_kleinste_halle():
    h1, h0 = T.haupt(0.1), T.haupt(0.0)
    g1, g2, g4 = h1["gezeigt1"], h1["gezeigt2"], h1["gezeigt4"]
    bedingungen = {
        "Eine Regel reicht, neu befragt": [x["halle"] for x in g1 if _ok(x["gpi"][0]) and not _ok(x["alt"][0])],
        "Erst mit vier Regeln": [a["halle"] for a, b, c in zip(g1, g2, g4)
                                 if not _ok(a["gpi"][0]) and not _ok(b["gpi"][0]) and _ok(c["gpi"][0]) and not _ok(c["alt"][0])],
        "Ohne Rutschen: hier kein Hinweis": [x["halle"] for x in h0["gezeigt1"] if x["gpi"][1] < 0.5],
        "Nachfahren reicht": [x["halle"] for x in g1 if _ok(x["alt"][0])],
    }
    assert list(bedingungen) == list(C.PRESETS)
    for name, hallen in bedingungen.items():
        assert C.PRESETS[name]["halle"] == min(hallen), name
        assert f"({len(hallen)} von 30 Hallen" in C.PRESET_HELP[name], name


@pytest.mark.parametrize("name,art,alt,gpi", [
    ("Eine Regel reicht, neu befragt", "success", "1 %", "100 %"),
    ("Erst mit vier Regeln", "success", "0 %", "97 %"),
    ("Ohne Rutschen: hier kein Hinweis", "warning", "0 %", "0 %"),
    ("Nachfahren reicht", "info", "99,9 %", "99,9 %"),
])
def test_preset_werte_und_verdikt(name, art, alt, gpi):
    preset = C.PRESETS[name]
    g = ev.grundlage(preset["halle"], preset["p"])
    a = ev.ansicht(g, preset["k"])
    assert (ev.guete_text(a.alt[0]), ev.guete_text(a.gpi[0])) == (alt, gpi)
    assert ev.verdict_ziel(preset["k"], a.alt[0], a.gpi[0], a.gpi[1], a.zufall[0])[0] == art


def test_preset_hilfen_beschreiben_was_passiert():
    vier = ev.grundlage(5, 0.1)
    assert ev.ansicht(vier, 1).gpi[1] < 0.5 and ev.ansicht(vier, 2).gpi[1] < 0.5        # „mit einer und mit zwei Regeln nicht geschafft“
    kein = ev.grundlage(1, 0.0)
    assert ev.ansicht(kein, 4).gpi[0] >= 0.95                                            # „mit vier Regeln sieht das anders aus“
    nach = ev.grundlage(0, 0.1)
    a = ev.ansicht(nach, 1)
    assert nach.ziel_neu in a.weg_alt                                                    # „liegt auf dem Weg der alten Regel“


def test_fuenf_prozent_sind_fuenf_schritte_umweg():
    assert C.GAMMA ** 5 >= C.SCHWELLE > C.GAMMA ** 6
    assert "höchstens 5 Schritte Umweg" in README


def test_readme_hat_keine_offenen_stellen():
    assert "TODO" not in README
