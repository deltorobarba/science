"""Notebook dynamics: Echo und OTOC.

Echo: vorwärts entwickeln, rückwärts entwickeln, nachsehen, ob der Anfangszustand wieder da ist. Gelingt die Umkehr
nicht genau (hier: jede Kopplung ist beim Rückweg um einen kleinen Bruchteil falsch), fehlt umso mehr, je länger die
Entwicklung war. OTOC (out-of-time-order correlator): dasselbe Echo, aber zwischen Hin- und Rückweg wird ein Spin j
umgedreht ("Butterfly"). Gemessen wird am Ende Spin 0. Solange sich die Störung noch nicht bis zu Spin 0 ausgebreitet
hat, merkt er nichts; danach kommt er nicht mehr zurück. Schritte 4 und 5 des Notebooks.
"""
import numpy as np
import pandas as pd

import spins


def neel(n):
    """Der Zustand 0101...: benachbarte Spins zeigen entgegengesetzt."""
    return spins.basis_state([k % 2 for k in range(n)])


def echo(n, times, epsilons, alpha=None, seed=0):
    """Anteil des Anfangszustands (Néel), der nach Hin- und Rückweg wieder da ist. Auf dem Rückweg ist jede
    Kopplung um einen zufälligen Bruchteil mit Streuung eps falsch. Rückgabe: Tabelle (Zeit, eps)."""
    rng = np.random.default_rng(seed)
    hin = spins.Evolution(spins.hamiltonian(n, alpha))
    abweichung = {paar: rng.normal() for paar in spins.couplings(n, alpha)}
    psi0 = neel(n)
    spalten = {}
    for eps in epsilons:
        scale = {paar: 1 + eps * wert for paar, wert in abweichung.items()}
        zurueck = spins.Evolution(spins.hamiltonian(n, alpha, scale=scale))
        spalten[eps] = [abs(psi0.conj() @ zurueck.state(hin.state(psi0, t), -t)) ** 2 for t in times]
    return pd.DataFrame(spalten, index=pd.Index(times, name="Zeit"))


def random_states(n, count, seed=0):
    """Zufällige Produktzustände in der Z-Basis mit Spin 0 in 0, als Spalten einer Matrix (2^n, count)."""
    rng = np.random.default_rng(seed)
    psi = np.zeros((2 ** n, count), dtype=complex)
    for k in range(count):
        bits = [0] + list(rng.integers(0, 2, n - 1))
        psi[int("".join(str(b) for b in bits), 2), k] = 1.0
    return psi


def otoc_values(ev, psi, t, j):
    """Für jeden Anfangszustand (Spalte von psi): vorwärts über t, Spin j umdrehen, rückwärts über t, <Z_0> messen.
    j = None: ohne Butterfly (reines Echo, gibt 1). Rückgabe: Array mit einem Wert je Zustand."""
    n = int(np.log2(len(psi)))
    vor = ev.v @ (np.exp(-1j * ev.w * t)[:, None] * (ev.v.T @ psi))
    if j is not None:
        vor = vor[np.arange(len(psi)) ^ (1 << (n - 1 - j))]
    zurueck = ev.v @ (np.exp(1j * ev.w * t)[:, None] * (ev.v.T @ vor))
    return (abs(zurueck) ** 2).T @ (1 - 2 * spins.bit(0, n))


def otoc(n, times, alpha=None, states=20, seed=0):
    """OTOC als Karte: Mittel über zufällige Anfangszustände von <Z_0> nach vorwärts, Butterfly auf Spin j,
    rückwärts. Rückgabe: Array (Zeit, j) für j = 1 ... n - 1; 1 = Spin 0 merkt nichts, 0 = völlig verwürfelt."""
    ev = spins.Evolution(spins.hamiltonian(n, alpha))
    psi = random_states(n, states, seed)
    return np.array([[otoc_values(ev, psi, t, j).mean() for j in range(1, n)] for t in times])


def arrival(karte, times, level=0.9):
    """Wann erreicht die Störung Spin 0? Für jeden Abstand j die erste Zeit, zu der der OTOC unter `level` fällt.
    Rückgabe: (Abstände, Zeiten)."""
    abstand, zeit = [], []
    for j in range(karte.shape[1]):
        unter = np.nonzero(karte[:, j] < level)[0]
        if len(unter):
            abstand.append(j + 1), zeit.append(times[unter[0]])
    return np.array(abstand), np.array(zeit)
