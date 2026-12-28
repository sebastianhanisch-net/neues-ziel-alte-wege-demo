"""Presets: vollständig, gültige Werte, Standard-Preset gleich Standardeinstellung; Permalink begrenzt und rastet auf die Stufen ein."""

import naw_constants as C
import naw_presets as P


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_sind_reglerstufen():
    for preset in C.PRESETS.values():
        assert preset["k"] in C.K_WERTE and preset["p"] in C.P_WERTE and C.HALLE_MIN <= preset["halle"] <= C.HALLE_MAX


def test_erstes_preset_ist_die_standardeinstellung():
    erstes = next(iter(C.PRESETS.values()))
    assert erstes == {"k": C.DEFAULT_K, "p": C.DEFAULT_P, "halle": C.DEFAULT_HALLE}


def test_setting_specs_decken_jeden_preset_schluessel():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_permalink_werte_werden_begrenzt_und_rasten_ein():
    spec_k, spec_p, spec_h = P.SETTING_SPECS["k_wahl"], P.SETTING_SPECS["p_wahl"], P.SETTING_SPECS["halle_wahl"]
    assert P.begrenze(spec_k, "3") in (2, 4) and P.begrenze(spec_k, "9") == 4 and P.begrenze(spec_k, "0") == 1
    assert P.begrenze(spec_p, "0.25") == 0.3 and P.begrenze(spec_p, "-1") == 0.0
    assert P.begrenze(spec_h, "99") == 29 and P.begrenze(spec_h, "-5") == 0
    for murks in ("x", "", "nan", "inf"):
        assert P.begrenze(spec_p, murks) is None
    assert P.begrenze(spec_k, "1.5") is None
