"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


def test_titel_kennzahlen_und_bilder_beim_start():
    at = _fresh_app()
    assert "Wie weit kommt man mit fertigen Regeln" in at.title[0].value
    assert [m.label for m in at.metric] == ["Alte Regel allein", "Alte Regel je Feld gefragt (GPI)", "Ziellose Regel, je Feld gefragt"]
    assert len(at.get("plotly_chart")) == 2


def test_mit_mehreren_regeln_heissen_die_kennzahlen_in_der_mehrzahl():
    at = _fresh_app()
    at.select_slider(key="k_wahl").set_value(4).run(timeout=TIMEOUT)
    assert [m.label for m in at.metric][:2] == ["Beste alte Regel allein", "Alte Regeln je Feld gefragt (GPI)"]


def test_permalink_setzt_die_regler_und_wird_zurueckgeschrieben():
    at = AppTest.from_file(APP_PATH)
    at.query_params["k"] = "4"
    at.query_params["p"] = "0.3"
    at.query_params["halle"] = "99"
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert at.select_slider(key="k_wahl").value == 4 and at.select_slider(key="p_wahl").value == 0.3 and at.slider(key="halle_wahl").value == 29
    assert at.query_params["halle"] in (["29"], "29")


def test_pdf_entsteht_erst_auf_klick_und_gilt_nur_fuer_die_einstellung():
    at = _fresh_app()
    assert not at.get("download_button")
    at.button(key="pdf_knopf").click().run(timeout=TIMEOUT)
    assert not at.exception and at.get("download_button")
    assert at.session_state["pdf"][1].startswith(b"%PDF")
    at.slider(key="halle_wahl").set_value(4).run(timeout=TIMEOUT)
    assert not at.get("download_button")


def test_andere_halle_waehlt_eine_andere_halle():
    at = _fresh_app()
    vorher = at.slider(key="halle_wahl").value
    next(b for b in at.sidebar.button if "Andere Halle" in b.label).click().run(timeout=TIMEOUT)
    assert not at.exception and at.slider(key="halle_wahl").value != vorher
