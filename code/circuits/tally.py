"""Notebook circuits: Zählungen auswerten (Anteile, statistische Fehler, Korrelationen, Vergleich mit einem Modell).

Eine Zählung ist ein Wörterbuch {Bitfolge: Anzahl}, wie Qiskit es liefert. Jeder Fehler ist der Standardfehler eines
Anteils p aus n Schüssen, Wurzel aus p (1 - p) / n. Die Daten kommen aus dem Notebook (Simulationen und Läufe).
"""
import numpy as np
import pandas as pd
from scipy.stats import binom


def share(counts, good):
    """Anteil der Schüsse mit einem Ergebnis aus `good` und sein Standardfehler."""
    n = sum(counts.values())
    p = sum(counts.get(g, 0) for g in good) / n
    return p, float(np.sqrt(p * (1 - p) / n))


def fraction(k, n):
    """Anteil k von n und sein Standardfehler (für Zählungen aus Cirq, die keine Bitfolgen als Schlüssel haben)."""
    return k / n, float(np.sqrt(k / n * (1 - k / n) / n))


def wrong(counts):
    """Anteil der Ergebnisse mit ungleichen Bits (01 und 10). Beim Bell-Zustand kommen sie nur durch Fehler vor."""
    return share(counts, ("01", "10"))


def returned(counts):
    """Anteil der Schüsse, bei denen alle Bits 0 sind (die Rückkehr beim Echo), und sein Standardfehler."""
    return share(counts, ("0" * len(next(iter(counts))),))


def correlation(counts):
    """Mittelwert des Produkts der beiden Messwerte (+1 für Bit 0, -1 für Bit 1) und sein Standardfehler.
    Gleiche Bits zählen +1, ungleiche -1: in der Z-Basis ist das ⟨ZZ⟩, mit Hadamards vor der Messung ⟨XX⟩."""
    p, fehler = wrong(counts)
    return 1 - 2 * p, 2 * fehler


def tail(k, n, p):
    """Wahrscheinlichkeit, in n Schüssen k oder mehr falsche Ergebnisse zu sehen, wenn ihr Anteil in Wahrheit p ist."""
    return float(binom.sf(k - 1, n, p))


def shots_needed(p_modell, p_gemessen, sigmas=3):
    """Schüsse, ab denen ein gemessener Anteil p_gemessen um `sigmas` Standardfehler vom Modellwert p_modell abweicht."""
    return int(np.ceil(sigmas ** 2 * p_gemessen * (1 - p_gemessen) / (p_gemessen - p_modell) ** 2))


def table(sources):
    """Zählungen mehrerer Quellen nebeneinander: je Ergebnis 00 bis 11 die Anzahl, darunter die Schüsse und die Zahl
    falscher Ergebnisse (01 und 10)."""
    spalten = {}
    for name, counts in sources.items():
        spalten[name] = [counts.get(b, 0) for b in ("00", "01", "10", "11")] + [
            sum(counts.values()), counts.get("01", 0) + counts.get("10", 0)]
    return pd.DataFrame(spalten, index=["00", "01", "10", "11", "Schüsse", "falsche Ergebnisse (01 und 10)"])


def correlations(sources):
    """Tabelle der Korrelationen. sources: {Name: (Zählung in der Z-Basis, Zählung in der X-Basis)}.
    Die letzte Spalte ist die untere Schranke der Fidelity zum Bell-Zustand, (⟨ZZ⟩ + ⟨XX⟩) / 2."""
    zeilen = {}
    for name, (z, x) in sources.items():
        zz, xx = correlation(z)[0], correlation(x)[0]
        zeilen[name] = {"⟨ZZ⟩": zz, "⟨XX⟩": xx, "Fidelity mindestens": (zz + xx) / 2}
    return pd.DataFrame(zeilen).T


def report(plan, results):
    """Messgrößen eines Laufs je Quelle. plan: Namen der Schaltkreise in der Reihenfolge des Laufs (die ersten beiden
    sind der Bell-Zustand in der Z- und in der X-Basis, danach die Echos); results: {Quelle: Liste der Zählungen}."""
    namen = list(plan)
    spalten = {}
    for quelle, zaehlungen in results.items():
        z, x = zaehlungen[0], zaehlungen[1]
        werte = {"Bell: falsche Ergebnisse (%)": tuple(100 * w for w in wrong(z)),
                 "Bell: ⟨ZZ⟩": correlation(z), "Bell: ⟨XX⟩": correlation(x),
                 "Bell: Fidelity mindestens": ((correlation(z)[0] + correlation(x)[0]) / 2,
                                               float(np.hypot(correlation(z)[1], correlation(x)[1]) / 2))}
        for name, counts in zip(namen[2:], zaehlungen[2:]):
            werte[f"{name}: Rückkehr"] = returned(counts)
        spalten[quelle] = {k: f"{w:.3f} ± {f:.3f}" for k, (w, f) in werte.items()}
    return pd.DataFrame(spalten)
