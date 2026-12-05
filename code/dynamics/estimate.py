"""Notebook dynamics: einen Erwartungswert aus endlich vielen Messungen schätzen.

Der OTOC ist ein Mittel über viele Anfangszustände, und jeder Zustand wird nur endlich oft gemessen (ein Schuss gibt
+1 oder -1). Der Schätzwert hat deshalb zwei Fehlerquellen: die Streuung von Zustand zu Zustand und das Rauschen der
Schüsse. Dieses Modul rechnet den wahren Wert je Zustand exakt aus und spielt das Experiment darauf nach.
Schritt 7 des Notebooks.
"""
import numpy as np
import pandas as pd

import scrambling
import spins


def values(n, t, j, states=400, eps=0.0, seed=0):
    """Wahrer Wert des Signals (vorwärts, Butterfly auf Spin j, rückwärts, <Z_0>) für jeden von `states` zufälligen
    Anfangszuständen. eps > 0: Auf dem Rückweg ist jede Kopplung um einen zufälligen Bruchteil mit Streuung eps
    falsch. Gleiches seed gibt dieselben Zustände."""
    hin = spins.Evolution(spins.hamiltonian(n))
    psi = scrambling.random_states(n, states, seed)
    vor = hin.v @ (np.exp(-1j * hin.w * t)[:, None] * (hin.v.T @ psi))
    vor = vor[np.arange(len(psi)) ^ (1 << (n - 1 - j))]
    if eps:
        rng = np.random.default_rng(1000 + seed)
        scale = {paar: 1 + eps * rng.normal() for paar in spins.couplings(n)}
        hin = spins.Evolution(spins.hamiltonian(n, scale=scale))
    zurueck = hin.v @ (np.exp(1j * hin.w * t)[:, None] * (hin.v.T @ vor))
    return (abs(zurueck) ** 2).T @ (1 - 2 * spins.bit(0, n))


def measure(c, shots, rng):
    """Spielt die Messung nach: je Zustand `shots` Schüsse, jeder gibt +1 mit Wahrscheinlichkeit (1 + c) / 2.
    Rückgabe: gemessener Mittelwert je Zustand."""
    return 2 * rng.binomial(shots, (1 + np.asarray(c)) / 2) / shots - 1


def predicted_error(c, k, shots):
    """Standardfehler des Mittels über k Zustände mit je `shots` Schüssen:
    Wurzel aus (Streuung der Zustände^2 / k + Mittel von (1 - c^2) / (k * shots))."""
    c = np.asarray(c)
    return float(np.sqrt(c.var(ddof=1) / k + np.mean(1 - c ** 2) / (k * shots)))


def budget(c, total=20000, ks=(10, 20, 50, 100, 200, 500, 1000), reps=2000, seed=0):
    """Dieselbe Zahl von Schüssen, verschieden verteilt: k Zustände mit je total / k Schüssen. Für jede Aufteilung
    wird das Experiment `reps`-mal nachgespielt (Zustände zufällig aus c gezogen). Rückgabe: Tabelle mit dem
    vorhergesagten und dem nachgespielten Fehler."""
    rng = np.random.default_rng(seed)
    c = np.asarray(c)
    zeilen = []
    for k in ks:
        shots = total // k
        wahl = rng.integers(0, len(c), (reps, k))
        schaetzung = measure(c[wahl], shots, rng).mean(axis=1)
        zeilen.append({"Zustände": k, "Schüsse je Zustand": shots, "Fehler vorhergesagt": predicted_error(c, k, shots),
                       "Fehler nachgespielt": float(schaetzung.std(ddof=1)),
                       "Anteil der Zustände": float(c.var(ddof=1) / k / predicted_error(c, k, shots) ** 2)})
    return pd.DataFrame(zeilen).set_index("Zustände")


def paired(c_a, c_b, k=50, shots=200, reps=4000, seed=0):
    """Zwei Einstellungen A und B vergleichen: einmal auf denselben k Zuständen (gepaart), einmal auf verschiedenen.
    Rückgabe: Dict mit dem wahren Unterschied, der Korrelation der Werte je Zustand und dem Fehler des gemessenen
    Unterschieds in beiden Fällen (Streuung über `reps` nachgespielte Experimente)."""
    rng = np.random.default_rng(seed)
    c_a, c_b = np.asarray(c_a), np.asarray(c_b)
    gleich = rng.integers(0, len(c_a), (reps, k))
    anders = rng.integers(0, len(c_a), (reps, k))
    a = measure(c_a[gleich], shots, rng).mean(axis=1)
    gepaart = a - measure(c_b[gleich], shots, rng).mean(axis=1)
    ungepaart = a - measure(c_b[anders], shots, rng).mean(axis=1)
    return {"wahrer Unterschied": float(c_a.mean() - c_b.mean()), "Korrelation": float(np.corrcoef(c_a, c_b)[0, 1]),
            "Fehler gepaart": float(gepaart.std(ddof=1)), "Fehler ungepaart": float(ungepaart.std(ddof=1)),
            "gepaart": gepaart, "ungepaart": ungepaart}
