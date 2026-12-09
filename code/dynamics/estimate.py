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

