"""Konstanten: feste Annahmen, Regler-Werte, Presets und Farben."""

# Welt: 10 x 10, Regale etwa 22 %, Start unten links. „Halle“ ist der Zufalls-Seed der Regale (0..29, die Hallen der Messreihe).
GROESSE = 10
HALLE_MIN, HALLE_MAX = 0, 29
HALLEN = tuple(range(HALLE_MIN, HALLE_MAX + 1))
BASIS_P = 0.1                          # Rutschen der Halle beim Erzeugen und beim Sammeln alter Daten
TEP = 80                               # höchstens so viele Schritte je Fahrt
GAMMA = 0.99
SCHWELLE = 0.95                        # ab dieser Güte gilt ein Ziel als geschafft
GERADE_NOCH = 1e-12                    # Vergleich mit der Schwelle

K_WERTE = (1, 2, 4)                    # Zahl der alten Regeln
K_MAX = max(K_WERTE)
P_WERTE = (0.0, 0.1, 0.3)              # Rutschen
DEFAULT_K, DEFAULT_P, DEFAULT_HALLE = 1, 0.1, 3

PRESETS = {
    "Eine Regel reicht, neu befragt": {"k": 1, "p": 0.1, "halle": 3},
    "Erst mit vier Regeln": {"k": 4, "p": 0.1, "halle": 5},
    "Ohne Rutschen: hier kein Hinweis": {"k": 1, "p": 0.0, "halle": 1},
    "Nachfahren reicht": {"k": 1, "p": 0.1, "halle": 0},
}
PRESET_HELP = {
    "Eine Regel reicht, neu befragt": "Halle 3, eine alte Regel, Rutschen 0,1: nachgefahren schafft sie das neue Ziel nicht, je Feld neu befragt schon. "
                                     "Ausgewählt: die kleinste Hallennummer, bei der das so ist (11 von 30 Hallen).",
    "Erst mit vier Regeln": "Halle 5, Rutschen 0,1: mit einer und mit zwei Regeln nicht geschafft, erst mit vier Regeln je Feld befragt. "
                            "Ausgewählt: die kleinste Hallennummer, bei der das so ist (5 von 30 Hallen).",
    "Ohne Rutschen: hier kein Hinweis": "Halle 1 ohne Rutschen: die alte Regel sagt zum neuen Ziel nichts, mit vier Regeln sieht das anders aus. "
                                        "Ausgewählt: die kleinste Hallennummer ohne Hinweis (21 von 30 Hallen).",
    "Nachfahren reicht": "Halle 0, Rutschen 0,1: das neue Ziel liegt auf dem Weg der alten Regel, Nachfahren genügt. "
                         "Ausgewählt: die kleinste Hallennummer, bei der Nachfahren reicht (4 von 30 Hallen).",
}

# Farben: die alten Regeln Bernstein, GPI Blau, nichts Grau (Farbsehschwäche geprüft; in der Karte stehen zusätzlich Zeichen).
FARBE_ALTREGEL = "#eda100"
FARBE_GPI = "#2a78d6"
FARBE_NICHT = "#d4d4d8"
