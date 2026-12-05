"""Notebook noise: zwei Wege, ein verrauschtes Signal zu korrigieren.

(1) Auf das Echo beziehen: Der OTOC wird durch das Echo desselben Schaltkreises ohne Butterfly geteilt. Wirkt das
Rauschen auf beide gleich, kürzt es sich heraus.
(2) Zero-Noise Extrapolation (ZNE): Man macht das Rauschen absichtlich stärker, indem man den Schaltkreis 3- und
5-mal hintereinander ausführt (seine ideale Wirkung ändert das nicht), und verlängert die Messwerte zurück auf
Rauschen null. Schritte 6 und 7 des Notebooks.
"""
import numpy as np
import pandas as pd

import device


def profile(n, depth, geraete, seed=0):
    """Echo und OTOC für jede Lage des Butterfly (Qubits 1 bis n - 1), für jedes Gerät in `geraete` (Dict
    {Name: Noise}). Rückgabe: Tabelle mit dem idealen OTOC, dem rohen Wert und dem Wert geteilt durch das Echo."""
    echo = {name: device.signal(device.mirror(n, depth, seed=seed), g, n) for name, g in geraete.items()}
    zeilen = []
    for j in range(1, n):
        kreis = device.mirror(n, depth, butterfly=j, seed=seed)
        zeile = {"Butterfly auf Qubit": j, "ideal": device.signal(kreis, device.IDEAL, n)}
        for name, g in geraete.items():
            roh = device.signal(kreis, g, n)
            zeile[f"{name}, roh"], zeile[f"{name}, durch Echo"] = roh, roh / echo[name]
        zeilen.append(zeile)
    return pd.DataFrame(zeilen).set_index("Butterfly auf Qubit"), echo


def deviation(tabelle):
    """Mittlere Abweichung vom idealen OTOC (Betrag, über die Lagen des Butterfly) für jede Spalte."""
    return {spalte: float(abs(tabelle[spalte] - tabelle["ideal"]).mean()) for spalte in tabelle.columns if spalte != "ideal"}


def scaled(n, depth, noise, scales=(1, 3, 5), butterfly=None, seed=0):
    """Exakter Wert des Signals, wenn der Schaltkreis 1-, 3-, 5-mal hintereinander läuft."""
    return np.array([device.signal(device.mirror(n, depth, butterfly, seed, repeat=s), noise, n) for s in scales])


def richardson(scales, values):
    """Polynom durch alle Punkte, ausgewertet bei Rauschen null. Rückgabe: (Wert, Gewichte der Messwerte)."""
    scales = np.asarray(scales, dtype=float)
    gewichte = np.array([np.prod([s / (s - t) for s in scales if s != t]) for t in scales])
    return float(gewichte @ np.asarray(values)), gewichte


def exponential(scales, values):
    """Kurve A exp(-b Skala) durch die Punkte (Gerade durch die Logarithmen), ausgewertet bei null. Braucht
    positive Messwerte; sonst fällt sie auf das Polynom zurück."""
    values = np.asarray(values, dtype=float)
    if (values <= 0).any():
        return richardson(scales, values)[0]
    return float(np.exp(np.polyfit(scales, np.log(values), 1)[1]))


def experiment(exakt, ideal, total=30000, reps=4000, seed=0, scales=(1, 3, 5)):
    """Spielt die Messung nach: Die exakten Werte bei den Skalen werden mit endlich vielen Schüssen gemessen und
    dann extrapoliert, `reps`-mal. Ohne Korrektur gehen alle Schüsse in den einfachen Schaltkreis, mit Korrektur
    wird das Budget gleich auf die Skalen verteilt. Rückgabe: Tabelle mit systematischer Abweichung vom idealen
    Wert (Bias) und statistischem Fehler."""
    rng = np.random.default_rng(seed)
    exakt = np.asarray(exakt)

    def messen(werte, shots):
        return 2 * rng.binomial(shots, (1 + werte) / 2, size=(reps, len(werte))) / shots - 1

    roh = messen(exakt[:1], total)[:, 0]
    alle = messen(exakt, total // len(scales))
    verfahren = {"ohne Korrektur": roh,
                 "Gerade durch 1 und 3": np.array([richardson(scales[:2], m[:2])[0] for m in alle]),
                 "Polynom durch 1, 3, 5": alle @ richardson(scales, exakt)[1],
                 "Exponentialkurve": np.array([exponential(scales, m) for m in alle])}
    zeilen = [{"Verfahren": name, "Mittelwert": float(w.mean()), "Bias": float(w.mean() - ideal),
               "statistischer Fehler": float(w.std(ddof=1)),
               "gesamter Fehler": float(np.sqrt((w.mean() - ideal) ** 2 + w.var(ddof=1)))} for name, w in verfahren.items()]
    return pd.DataFrame(zeilen).set_index("Verfahren")
