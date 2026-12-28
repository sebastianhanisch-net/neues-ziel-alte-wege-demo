# Neues Ziel, alte Regeln – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-neues-ziel-alte-wege-demo.streamlit.app/)**

Diese Demo gehört zur Konzeptreihe „Umlernen: Was nimmt man mit?“. Ein Lagerroboter hat für einige alte Ziele fertige Regeln. Jetzt liegt das Ziel woanders: Wie weit kommt man, wenn man nicht neu plant, sondern auf jedem Feld die passende alte Regel befragt?

Verwandt: [Value Iteration](https://sebastianhanisch-value-iteration-demo.streamlit.app/) rechnet ein bekanntes Modell neu durch; das ist hier der Vergleich „neu planen“.

## Warum dieses Problem

Ein Ziel wechselt öfter als die Halle. Wenn man die Rechenarbeit für ein Ziel schon hinter sich hat, liegt nahe, sie für das nächste mitzuverwenden. Die Frage ist, wie weit das trägt, und woran es hängt.

## Kernfrage

Weiß man zu jeder alten Regel, **wie bald sie jedes Feld zum ersten Mal betritt**, kann man für ein neues Ziel je Feld die beste davon fragen (GPI, verallgemeinerte Verbesserung). Entscheidend ist hier, **wohin die alten Regeln kommen** (und wie fein die Werte aufgelöst sind): Jede alte Regel ist für ihr Ziel die bestmögliche und kennt trotzdem nur ihre Wege, die Güte am eigenen Ziel genügt also nicht. Eine Regel ganz ohne Ziel, die auf jedem Feld zufällig eine erlaubte Richtung wählt, kommt mit demselben Trick fast überall hin. (Die Merkmale sind dafür genau aus dem bekannten Modell ausgerechnet.)

## Modell

* **Halle:** 10 × 10 Felder, etwa 22 % Regale (Zufalls-Seed = „Halle“, 0 bis 29), Start unten links, vier Richtungen. Mit Wahrscheinlichkeit p rutscht der Roboter quer (je Seite p/2); gegen Regal oder Rand bleibt er stehen.
* **Fahrverbot:** Der Roboter fährt nie gegen ein Regal, das er neben sich sieht; rutschen kann er trotzdem dagegen. Das gilt für alle Regeln, das Neuplanen und das Vergleichsmaß.
* **Ziele:** je Halle eine zufällige Reihenfolge aller Felder außer dem Start. Die ersten K sind die alten Ziele (K = 1, 2 oder 4), das fünfte ist das gezeigte neue Ziel. In der Messreihe zählt jedes Feld außer Start und den vier möglichen alten Zielen einmal als neues Ziel (zusammen 2155 bei 30 Hallen).
* **Alte Regeln:** für das jeweilige alte Ziel die beste Regel (Schritt −1, Ziel +10, γ = 0,99), mit dem bekannten Modell ausgerechnet.
* **Güte:** Teil des bestmöglichen Zielwerts am Start (10 Punkte am Ziel, jeder Schritt nimmt 1 % weg). Ab 95 % gilt ein Ziel als geschafft; ohne Rutschen sind das höchstens 5 Schritte Umweg.
* **Ankunft:** Anteil der Fahrten, die das Ziel in höchstens 80 Schritten erreichen.

Die Formeln stehen im 📐-Expander der App.

## Methodik

| Baustein | Inhalt |
|---|---|
| Erstes Betreten F(Feld, Richtung, Ziel) | Erwartung von γ^T, T = Schritt, mit dem das Ziel zum ersten Mal betreten wird, wenn man erst die Richtung und dann immer die alte Regel fährt (nie: 0). Je Ziel ein lineares Gleichungssystem. |
| GPI | je Feld die erlaubte Richtung mit dem größten F über alle alten Regeln; Gleichstand (auf 10⁻⁹): die Richtung der ersten alten Regel, falls sie dabei ist, sonst die erste in fester Reihenfolge |
| Ziellose Regel | wählt jede erlaubte Richtung gleich oft; ihr F kommt aus demselben Gleichungssystem und wird auf die gleiche Weise befragt (mit engerer Gleichstandsgrenze; mit der Grenze der GPI sind die Trefferzahlen dieselben) |
| Neu planen | Wertiteration mit dem bekannten Modell, gezählt werden die Durchläufe über alle Felder bis 95 % Güte |
| Messreihen | 30 Hallen, vorgerechnet in `naw_daten.json` (`tools/naw_erzeugen.py`, mit `--check`); die App rechnet nur die gewählte Halle live |

## Befunde (gemessen, keine Behauptungen)

Die Zahlen stehen in `naw_daten.json` und werden von `tests/test_claims.py` geprüft.

**Anteil der neuen Ziele mit Güte mindestens 95 % (30 Hallen, 2155 Ziele):**

| Rutschen p | alte Regeln K | beste alte Regel, nachgefahren | je Feld befragt (GPI) | GPI: Ankunft in weniger als der Hälfte der Fahrten | gezeigtes Ziel: alte Regel / GPI (von 30 Hallen) |
|---|---|---|---|---|---|
| 0 | 1 | 13,7 % | 30,1 % | 69,9 % | 5 / 9 |
| 0 | 2 | 21,0 % | 38,4 % | 61,2 % | 8 / 11 |
| 0 | 4 | 31,4 % | 50,2 % | 49,1 % | 15 / 17 |
| 0,1 | 1 | 8,7 % | 51,6 % | 44,7 % | 4 / 15 |
| 0,1 | 2 | 14,6 % | 67,7 % | 30,0 % | 6 / 21 |
| 0,1 | 4 | 22,5 % | 84,9 % | 13,2 % | 13 / 27 |
| 0,3 | 1 | 6,0 % | 51,1 % | 41,4 % | 4 / 15 |
| 0,3 | 2 | 10,4 % | 65,5 % | 27,8 % | 6 / 20 |
| 0,3 | 4 | 16,8 % | 81,9 % | 11,7 % | 12 / 25 |

| Frage | Befund |
|---|---|
| Ist GPI in jeder Halle besser als die beste alte Regel? | Ja: in allen 9 Einstellungen in 30 von 30 Hallen (Anteil der Ziele je Halle) |
| Was kann die ziellose Regel, je Feld befragt? | p = 0: 2154 von 2155 Zielen (99,9 %); p = 0,1 und 0,3: 2155 von 2155; das gezeigte Ziel in 30 von 30 Hallen |
| Zählt die Schwelle? (p = 0,1, K = 1) | Bei 99 % statt 95 % sind es 45,6 % statt 51,6 % |
| Wie teuer ist Neuplanen? (gezeigtes Ziel) | Median der Durchläufe über alle Felder bis 95 % Güte: 5,5 (p = 0), 7 (0,1), 7,5 (0,3); 1 bis 14 |
| Was, wenn die Merkmale aus alten Übergängen geschätzt sind? (p = 0,1, 2 000 oder 10 000 Übergänge) | GPI mit 1 Regel 32,0 % bis 47,2 %, mit 4 Regeln 63,4 % bis 81,8 %, ziellos 99,3 % bis 99,9 %; neu planen im selben Modell 99,2 % bis 99,8 %. Die alten Regeln bleiben dabei die aus dem wahren Modell. |
| Wie empfindlich ist der Vergleich? (p = 0,1, K = 1 / 4) | F vor dem Vergleich auf 0,01 gerundet: 36,1 % / 62,9 % statt 51,6 % / 84,9 %. Gleichstandsgrenze von 10⁻¹⁵ bis 10⁻⁴: 54,8 % bis 44,8 % (K = 1), 86,6 % bis 77,8 % (K = 4) |

## Ehrliche Grenzen

* Die Merkmale sind **ausgerechnet**, nicht aus einzelnen Fahrten ohne Modell gelernt. Weit vom Ziel sind die Unterschiede sehr klein; ob geschätzte Werte ohne Modell dafür reichen, ist **nicht gemessen**.
* Neu planen mit dem bekannten Modell schafft jedes Ziel und ist auf 100 Feldern billig. Der Trick spart hier nur das Planen; die Demo empfiehlt ihn nicht.
* Die alten Ziele sind zufällig gewählt. Eine andere Wahl (zum Beispiel weit auseinander liegende Felder) ist nicht gemessen.
* Nur 10 × 10 Felder, keine Gefahrzellen, kein neues Regal.
* Die ziellose Regel ist kein Gegenbeweis für Übung: Sie braucht den Trick, also Werte je Feld, aus dem bekannten oder einem geschätzten Modell ausgerechnet. Allein herumgefahren kommt sie nur durch Zufall an.

## Befunde und Korrekturen gegenüber dem Plan

* Die ziellose Regel schafft bei p = 0 nicht „100 %“, sondern 2154 von 2155 Zielen (ein Ziel fehlt).
* Median der Durchläufe beim Neuplanen: 5,5 / 7 / 7,5 für p = 0 / 0,1 / 0,3 (Plan: 6 / 7 / 8, dort der obere der zwei mittleren Werte).
* Alle übrigen Zahlen der Tabellen stimmen mit den Erwartungen des Plans überein.

## Verifikation

- **Handbeispiel:** Flur 0 bis 4 mit zwei Regeln (F = 0,99 und 0,9801, Werte 9, −100 und 7,91), dazu der Vergleich mit der Zählung aller Besuche (`tests/test_algorithm.py`).
- **Orakel:** jede Kernroutine gegen einen anderen Rechenweg: eigene Übergänge aus den Zellen, eigene Wertiteration (Gauss-Seidel), Merkmale als Fixpunkt, Bewertung durch Fortschreiben der Verteilung, GPI mit Schleifen, Häufigkeitsmodell als Zählung; dazu der Satz von der Verbesserung (GPI nie schlechter als eine alte Regel) und das Fahrverbot (`tests/test_oracle_neues_ziel_alte_wege.py`).
- **Zahlen:** `tests/test_claims.py` baut die Sätze und Tabellen dieser Datei aus `naw_daten.json`, rechnet Stichproben neu und prüft die Presets gegen ihre Auswahlregel.
- **Oberfläche:** AppTest (jeder Button, jeder Regler an den Enden, Permalink, PDF erst auf Klick), Layout, Footer, Nachladen nach einem Update, Bilder (das Hallenbild gegen das der Linie).

## Tests

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `naw_algorithm.py` | alte Regeln, erstes Betreten, GPI, ziellose Regel, Bewerten, Neuplanen, Wege |
| `naw_evaluation.py` | alles je Halle und Rutschen, Ansicht je K, Verdikt und Sätze |
| `naw_messung.py` | Messreihen über 30 Hallen (mit Daten-Modell und Empfindlichkeit) |
| `naw_tabelle.py`, `naw_daten.json` | die vorgerechneten Ergebnisse |
| `tools/naw_erzeugen.py` | erzeugt bzw. prüft `naw_daten.json` |
| `naw_visualization.py` | Halle mit Wegen (Aufruf von `naw_grid.py`) und Karte |
| `naw_rng.py`, `naw_world.py`, `naw_solver.py`, `naw_change.py`, `naw_grid.py` | gemeinsamer Kern der Reihe (Halle, Zufallsquelle, Löser, Fahrverbot, Hallenbild) |
| `naw_presets.py`, `naw_constants.py`, `naw_layout.py`, `naw_pdf_export.py`, `modul_frisch.py` | Regler und Presets, Konstanten, fester Kopf, PDF, Nachladen nach Updates |
| `tests/` | siehe Verifikation |

## Bewusst nicht umgesetzt

* **Zwischenziele** (mehrere alte Regeln nacheinander, Moskovitz u. a. §4.3): nicht gemessen.
* **Gelernte Merkmale** (TD-Lernen aus Fahrten): nicht gebaut.
* **Neues Regal** statt neues Ziel: Dann ändern sich die Übergänge, die Werte stimmen nicht mehr.
* **Größere Hallen und Gefahrzellen.**

## Lokal ausführen

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py --server.port 13302
```

Die Messreihen neu rechnen: `python tools/naw_erzeugen.py` (einige Minuten), prüfen mit `--check`.

Gebaut mit Streamlit, Plotly, NumPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
