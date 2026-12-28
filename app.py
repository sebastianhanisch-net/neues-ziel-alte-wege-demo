"""Neues Ziel, alte Regeln – interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein Lagerroboter hat für einige alte Ziele fertige Regeln. Für ein neues Ziel wird nicht neu geplant, sondern je Feld die alte Regel befragt, die für das
neue Ziel den größten Wert für „früh zum ersten Mal betreten“ hat (GPI, verallgemeinerte Verbesserung). Die Seite zeigt, wie weit man so kommt, und stellt die Regel
daneben, die gar kein Ziel hat. Die Zahlen über 30 Hallen liegen vorgerechnet in `naw_daten.json` (`tools/naw_erzeugen.py`).

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import os
from statistics import median_low

os.environ.setdefault("OMP_NUM_THREADS", "1")       # ein BLAS-Thread vor dem ersten numpy-Import: gleiche Rundung auf jedem Rechner
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import naw_algorithm as A
import naw_constants as C
import naw_evaluation as ev
import naw_tabelle as T
from naw_layout import dunkles_design, kopf_css
from naw_pdf_export import bericht
from naw_presets import init_session_state_defaults, load_permalink_settings, neue_halle, sidebar_presets, sync_query_params
from naw_visualization import figur_halle, figur_karte, hovertexte

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Neues Ziel, alte Regeln – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False, max_entries=40)
def _grundlage(halle, p):
    return ev.grundlage(halle, p)


def _anteil(x):
    return ev.prozent(x, 0)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in naw_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧭 Neues Ziel: Wie weit kommt man mit fertigen Regeln?")

st.markdown(
    """
Ein **Lagerroboter** hat für einige **alte Ziele** fertige **Regeln**: Eine Regel sagt zu jedem Feld, in welche Richtung er fahren soll. Jetzt liegt das Ziel woanders.
Weiß man zu jeder alten Regel, **wie bald sie jedes Feld zum ersten Mal betritt**, kann man für das neue Ziel je Feld die beste davon fragen. Diese Demo zeigt, wie weit
man so kommt, ohne neu zu planen.

Der Roboter fährt nie gegen ein Regal, das er neben sich sieht; rutschen kann er trotzdem dagegen. Alles ist eine Simulation, und die Halle ist dabei vollständig bekannt.
Weiter unten: die Karte **Welche Ziele gehen?**, die **Kernfrage**, **Wo die Annahmen enden** und die **Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert der Trick", expanded=True):
    st.markdown(
        """
1. **Alte Regeln.** Für jedes alte Ziel ist die beste Regel aus dem bekannten Modell der Halle fertig ausgerechnet. Die alten Ziele sind zufällig gewählt. **Alte Regeln K** ist ihre Zahl (1, 2 oder 4).
2. **Erstes Betreten.** Zu jeder Regel wird für jedes Feld, jede Richtung und jedes Ziel ausgerechnet: erst diese Richtung, dann der Regel folgen, wie bald wird das Ziel zum **ersten Mal** betreten?
Je später, desto kleiner die Zahl (jeder Schritt nimmt 1 % weg); wird es nie betreten, ist sie 0.
3. **Je Feld befragen** (GPI, englisch Generalized Policy Improvement, auf Deutsch: verallgemeinerte Verbesserung). Für das neue Ziel nimmt der Roboter auf jedem Feld die Richtung, für die eine der alten Regeln in Punkt 2 die größte Zahl liefert.
Bei Gleichstand zählt die Richtung der ersten alten Regel, falls sie dabei ist, sonst die erste in fester Reihenfolge.
4. **Güte:** welcher Teil des bestmöglichen Zielwerts erreicht wird (10 Punkte am Ziel, jeder Schritt bis dahin nimmt 1 % weg). Ab **95 %** gilt ein Ziel als geschafft; ohne Rutschen sind das höchstens 5 Schritte Umweg.
5. **Ziellose Regel:** Sie kennt kein Ziel und wählt auf jedem Feld zufällig eine erlaubte Richtung. Auch sie wird je Feld befragt. Sie ist der Vergleich, der zeigt, was die alten Ziele beitragen.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    K = st.select_slider("Zahl alter Regeln K", options=C.K_WERTE, key="k_wahl", help="So viele alte Ziele haben eine fertige Regel.")
    p = st.select_slider("Rutschen p", options=C.P_WERTE, key="p_wahl", format_func=lambda x: ev.komma(x, 1),
                         help="Mit dieser Wahrscheinlichkeit weicht der Roboter quer ab (je Seite die Hälfte). Die alten Regeln sind für dasselbe p ausgerechnet.")
    halle = st.slider("Halle (Zufalls-Seed)", C.HALLE_MIN, C.HALLE_MAX, key="halle_wahl", step=1,
                      help="Legt die Regale, die Reihenfolge der Ziele und damit das neue Ziel fest.")
    st.button("🎲 Andere Halle", width="stretch", on_click=neue_halle)

sync_query_params({"k_wahl": K, "p_wahl": p, "halle_wahl": halle})
K, p, halle = int(K), float(p), int(halle)

with st.spinner("Die Regeln werden ausgerechnet …"):
    grund = _grundlage(halle, p)
a = ev.ansicht(grund, K)
w = grund.welt
alt_ziele = grund.alt4[:K]
planen, _ = A.plan_durchlaeufe(w, a.ziel, p)

name_alt = "Alte Regel, nachgefahren" if K == 1 else "Beste alte Regel, nachgefahren"
name_gpi = "Alte Regel, je Feld befragt (GPI)" if K == 1 else "Alte Regeln, je Feld befragt (GPI)"

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis: das neue Ziel in dieser Halle")
st.plotly_chart(figur_halle(w, alt_ziele, a.ziel, a.weg_alt, a.weg_gpi, name_alt, name_gpi), width="stretch", key="bild_halle")
st.caption(
    f"**Neu** (grün) ist das neue Ziel, {'**A1** ist das alte Ziel' if K == 1 else f'**A1** bis **A{K}** sind die alten Ziele'}. Gezeichnet ist der wahrscheinlichste Weg "
    "(in jedem Schritt das wahrscheinlichste Feld). Er endet am neuen Ziel oder sobald er ein Feld zum zweiten Mal betritt; dann führt dieser Weg nicht ans Ziel "
    "(durch Rutschen kann der Roboter trotzdem einmal ankommen)."
)

m1, m2, m3 = st.columns(3)
m1.metric("Alte Regel allein" if K == 1 else "Beste alte Regel allein", ev.guete_text(a.alt[0]), help="Güte: Teil des bestmöglichen Zielwerts.")
m1.caption(f"kommt in {_anteil(a.alt[1])} der Fahrten an")
m2.metric("Alte Regel je Feld gefragt (GPI)" if K == 1 else "Alte Regeln je Feld gefragt (GPI)", ev.guete_text(a.gpi[0]), help="Güte: Teil des bestmöglichen Zielwerts.")
m2.caption(f"kommt in {_anteil(a.gpi[1])} der Fahrten an")
m3.metric("Ziellose Regel, je Feld gefragt", ev.guete_text(a.zufall[0]), help="Die Regel ohne Ziel, mit demselben Trick befragt.")
m3.caption(f"kommt in {_anteil(a.zufall[1])} der Fahrten an")
st.markdown(f"**Güte** ab 95 % heißt: geschafft. „Kommt an“ heißt: in höchstens {C.TEP} Schritten am Ziel. {ev.satz_planen(planen)}")
# Der PDF-Bericht sammelt die Verdikte, die weiter unten entstehen; er wird erst auf Klick erzeugt.
pdf_bereich = st.container()

st.markdown("---")

# --- Karte ---------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🗺️ Welche Ziele gehen?")
st.caption("Jedes Feld der Karte steht einmal für sich als neues Ziel.")
beste = ev.beste_alte_alle(grund, K)
hover = hovertexte(w, grund.neu, a.kategorie, beste[:, 0], grund.gpi[:, C.K_WERTE.index(K), 0], grund.zufall[:, 0])
st.plotly_chart(figur_karte(w, grund.neu, a.kategorie, alt_ziele, grund.alt4[K:], a.ziel, hover), width="stretch", key="bild_karte")
reserve = "" if K == C.K_MAX else " Felder in Klammern sind erst bei mehr Regeln alte Ziele und zählen nie als neues Ziel, damit alle Stufen K auf denselben Zielen verglichen werden."
st.caption(f"✓ schon nachgefahren, + erst je Feld befragt (GPI), – auch mit GPI nicht. Der dicke Rand zeigt das neue Ziel von oben.{reserve}")
st.markdown(ev.satz_karte(K, a))

st.markdown("---")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Wie weit kommt man mit fertigen Regeln?")
art, urteil = ev.verdict_ziel(K, a.alt[0], a.gpi[0], a.gpi[1], a.zufall[0])
getattr(st, art)(urteil)
satz30 = ev.satz_dreissig(p, K, T.treffer(p, f"beste{K}"), T.treffer(p, f"gpi{K}"), T.treffer(p, "zufall"))
st.markdown(satz30)
st.markdown(
    "Jede alte Regel ist für ihr eigenes Ziel die bestmögliche. Trotzdem bleibt über die 30 Hallen, auch je Feld befragt, ein Teil der neuen Ziele offen (in einzelnen Hallen nicht). "
    "Entscheidend ist hier, **wohin** die alten Regeln kommen und wie fein die Werte aufgelöst sind; dass die alten Regeln ihr eigenes Ziel bestmöglich erreichen, genügt nicht. "
    "Die ziellose Regel hat gar kein Ziel, kommt aber fast überall hin. "
    "Das macht sie nicht zur besseren Fahrerin: Sie wird hier nicht einfach gefahren, sondern je Feld befragt, mit genau ausgerechneten Werten."
)

with pdf_bereich:
    einstellung = (K, p, halle)
    if st.button("📄 PDF erstellen", key="pdf_knopf"):
        st.session_state["pdf"] = (einstellung, bericht(
            "Neues Ziel, alte Regeln",
            [("Halle (Zufalls-Seed)", halle), ("Alte Regeln K", K), ("Rutschen p", ev.komma(p, 1)),
             ("Güte beste alte Regel", ev.guete_text(a.alt[0])), ("Güte je Feld befragt (GPI)", ev.guete_text(a.gpi[0])),
             ("Güte ziellose Regel, je Feld befragt", ev.guete_text(a.zufall[0]))],
            [urteil, ev.satz_planen(planen), ev.satz_karte(K, a), satz30]))
    if st.session_state.get("pdf", (None, None))[0] == einstellung:
        st.download_button("📥 PDF herunterladen", st.session_state["pdf"][1], file_name="neues-ziel-alte-regeln.pdf", mime="application/pdf", key="pdf_laden")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
h = T.haupt(0.1)
ach1, ach4 = T.abschnitt("achsen_1"), T.abschnitt("achsen_4")
frueh2, gleich10 = T.abschnitt("daten_frueh_2000"), T.abschnitt("daten_gleich_10000")


def _q(z):
    return ev.prozent(z["ab95"] / z["n"], 1)


def _band(namen, was):
    werte = [T.abschnitt(n)[was]["ab95"] / T.abschnitt(n)[was]["n"] for n in namen]
    return f"{ev.prozent(min(werte), 1)} bis {ev.prozent(max(werte), 1)}"


datennamen = ("daten_frueh_2000", "daten_frueh_10000", "daten_gleich_2000", "daten_gleich_10000")
st.markdown(
    f"""
| Annahme | Was gilt, wenn sie fällt (30 Hallen, Rutschen 0,1, Güte mindestens 95 %) |
|---|---|
| Die Werte sind genau ausgerechnet | Sie kommen aus dem bekannten Modell. Direkt aus Fahrten gelernte Werte (ohne Modell) sind nicht gemessen. Schon gerundet auf 0,01 schafft eine alte Regel je Feld befragt {_q(ach1["rund0.01"])} statt {_q(h["gpi1"])} der Ziele, vier schaffen {_q(ach4["rund0.01"])} statt {_q(h["gpi4"])}. |
| Zwei Werte gelten erst als gleich, wenn sie sich um weniger als 10⁻⁹ unterscheiden | Liegt diese Grenze zwischen 10⁻¹⁵ und 10⁻⁴, schafft eine alte Regel je Feld befragt {ev.prozent(ach1["tol0.0001"]["ab95"] / ach1["tol0.0001"]["n"], 1)} bis {ev.prozent(ach1["tol1e-15"]["ab95"] / ach1["tol1e-15"]["n"], 1)} der Ziele. Ein Teil der Treffer hängt an sehr kleinen Unterschieden. |
| Die Halle ist bekannt | Schätzt man das Modell aus 2 000 oder 10 000 alten Übergängen (die alten Regeln bleiben die aus dem wahren Modell), schafft je Feld befragt eine alte Regel {_band(datennamen, "gpi1")}, vier {_band(datennamen, "gpi4")} und die ziellose {_band(datennamen, "zufall")}. Neu planen im selben Modell schafft {_band(datennamen, "planen")}. |
| Nur das Ziel wandert | Die Werte gelten für genau diese Regale. Ein neues Regal ist hier nicht untersucht. |
| Neu planen wäre zu teuer | Auf 10 × 10 Feldern ist es billig: Beim gezeigten Ziel der 30 Hallen reichen im Median {median_low(h["durchlaeufe"])} Durchläufe über alle Felder ({min(h["durchlaeufe"])} bis {max(h["durchlaeufe"])}). Der Trick spart hier also wenig. Größere Hallen sind nicht gemessen. |
"""
)
st.caption(
    "Grenzen dieser Demo: nur 10 × 10 Felder, keine Gefahrzellen, die Merkmale werden nicht gelernt (kein TD-Lernen) und es werden keine Zwischenziele geplant. "
    "Verwandt: [Value Iteration](https://sebastianhanisch-value-iteration-demo.streamlit.app/) rechnet ein bekanntes Modell neu durch."
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist eine Halle mit Feldern $s$, vier Richtungen $a$ (nur die erlaubten) und dem bekannten Übergang $P(s' \mid s, a)$ mit Rutschen $p$. Gesucht ist für ein neues Ziel $g$
eine Regel, die aus den alten Regeln $\pi_1, \dots, \pi_K$ abgeleitet wird.

| Symbol | Bedeutung |
|---|---|
| $\gamma = 0{,}99$ | Abzinsung: jeder Schritt nimmt 1 % weg |
| $T$ | Nummer des Schritts, mit dem $g$ zum ersten Mal betreten wird |
| $F_k(s,a,g)$ | Erwartung von $\gamma^T$, wenn erst $a$ gefahren wird und dann immer die alte Regel $\pi_k$ (nie betreten: 0) |
| $Q_k(s,a)$ | Wert des Ziels $g$ bei Schritt $-1$ und Ziel $+10$ |

**Erstes Betreten.** Für eine Regel $\pi$ und ein Ziel $g$ löst $h(g) = 1$, $h(s) = \gamma \sum_{s'} P(s' \mid s, \pi(s))\, h(s')$ für $s \ne g$ das Problem; die Regel fährt dabei unbegrenzt weiter. Dann ist
$F(s,a,g) = \gamma \sum_{s'} P(s' \mid s,a)\, h(s')$.

**Wert und Befragung.** Mit Schritt $-1$, Ziel $+10$ ist $Q_k = -\dfrac{1-F_k}{1-\gamma} + \dfrac{10\, F_k}{\gamma}$, monoton wachsend in $F_k$. Die befragte Regel ist
$\pi'(s) \in \arg\max_a \max_k F_k(s,a,g)$ über die erlaubten Richtungen (verallgemeinerte Verbesserung). Bei Gleichstand (auf $10^{-9}$) zählt die Richtung von $\pi_1$, falls sie dabei ist, sonst die erste in fester Reihenfolge. Der Satz dazu (Barreto u. a. 2017, Satz 1, mit exakten Werten) sagt:
$\pi'$ ist in keinem Feld schlechter als jede einzelne alte Regel. Beste Regel heißt das nicht. Barreto u. a. setzen voraus, dass sich zwischen den Aufgaben nur die Belohnung ändert.
Hier endet die Fahrt am neuen Ziel; der Satz gilt trotzdem für die Aufgabe „bis zum ersten Betreten von $g$“, weil $F_k$ genau die Werte der alten Regel in dieser Aufgabe liefert.

**Güte.** $V^{\pi}(s_0)/V^*(s_0)$ mit 10 Punkten am Ziel und sonst nichts, $s_0$ das Startfeld.

**Von Hand (Flur 0 bis 4, Start 2, $p = 0$).** Alte Regel 1 fährt nach Osten. Neues Ziel 1: $F(2,\text{West}) = 0{,}99$, $F(2,\text{Ost}) = 0$, also West. Neues Ziel 0: beide 0, kein Hinweis, der Roboter fährt nach Osten
und kommt nie an. Kommt Regel 2 (nach Westen) dazu: $F(2,\text{West}) = 0{,}99^2 = 0{,}9801$, Wert $-1 + 0{,}99 \cdot 9 = 7{,}91$, das Ziel wird erreicht.

**Die ziellose Regel** wählt jede erlaubte Richtung gleich oft. Ihre Werte kommen aus demselben Gleichungssystem, nur mit dieser Zufallsregel.

**Literatur.** Dayan (1993), *Neural Computation* 5(4), Nachfolger-Darstellung: zählt künftige Besuche unter einer festen Regel. Barreto u. a. (2017), NeurIPS, Successor Features und GPI, Satz 1. Lehnert, Tellex und Littman (2017),
ICML-Workshop (arXiv 1708.00102): Die Darstellung hängt an der Regel, für die sie gelernt wurde. Moskovitz, Wilson und Sahani, arXiv 2109.13863: *First-Occupancy Representation* (erstes Betreten, Def. 3.1, Gl. 9, 14 und 18; §4.3 zum Planen mit
Zwischenzielen). Die hier verwendete Fassung je (Feld, Richtung) ab dem nächsten Schritt ist aus Def. 3.1 abgeleitet.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
