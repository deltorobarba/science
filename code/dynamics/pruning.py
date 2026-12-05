"""Notebook dynamics: Gatter streichen, die das Ergebnis eines OTOC nicht ändern können.

Der Schaltkreis eines OTOC: Trotter-Lagen vorwärts, Butterfly (X auf Spin j), dieselben Lagen rückwärts, am Ende Z auf
Spin 0 messen. Zwei Regeln, beide exakt:
1. Lichtkegel des Butterfly. Ein Gatter des Hinwegs, von dem kein Weg über spätere Gatter zu Spin j führt, trifft auf
   dem Rückweg unverändert auf sein Inverses. Beide heben sich auf und fallen weg.
2. Lichtkegel der Messung. Ein Gatter, von dem kein Weg über spätere Gatter zu Spin 0 am Ende führt, kann das
   Messergebnis nicht ändern.
Was bleibt, liegt in beiden Kegeln. Gerechnet wird mit Zustandsvektoren; Gatterfehler sind zufällige Pauli-Fehler
(Trajektorien): nach jedem Zwei-Qubit-Gatter auf jedem der beiden Spins mit Wahrscheinlichkeit p. Schritt 6 des
Notebooks.
"""
import numpy as np
import pandas as pd

import scrambling

_X, _Y, _Z = np.array([[0, 1], [1, 0]]), np.array([[0, -1j], [1j, 0]]), np.diag([1.0, -1.0])


def layers(n, steps):
    """Der Hinweg als Lagen: je Trotter-Schritt erst die geraden Paare (0-1, 2-3, ...), dann die ungeraden."""
    even, odd = [(i, i + 1) for i in range(0, n - 1, 2)], [(i, i + 1) for i in range(1, n - 1, 2)]
    return [even, odd] * steps


def _cone(sequence, support):
    """Geht die Lagen in der gegebenen Reihenfolge durch (von der Quelle weg) und behält die Gatter, die den Kegel
    berühren; jedes behaltene Gatter erweitert ihn um seinen zweiten Spin."""
    support, kept = set(support), []
    for layer in sequence:
        inside = [pair for pair in layer if support & set(pair)]
        for pair in inside:
            support |= set(pair)
        kept.append(inside)
    return kept, support


def prune(n, steps, j):
    """Welche Gatter bleiben? Rückgabe: (Hinweg, Rückweg), je eine Liste von Lagen in der Reihenfolge des Hinwegs
    (der Rückweg spielt seine Lagen in umgekehrter Reihenfolge), und ob der Butterfly selbst bleibt."""
    forward = layers(n, steps)
    in_butterfly_cone, _ = _cone(forward[::-1], {j})                   # Regel 1: vom Butterfly rückwärts durch den Hinweg
    in_butterfly_cone = in_butterfly_cone[::-1]
    back, support = _cone(in_butterfly_cone, {0})                      # Regel 2: von der Messung zurück durch den Rückweg
    if j not in support:                                               # die Störung erreicht die Messung nicht
        return [[] for _ in forward], [[] for _ in forward], False
    kept_forward, _ = _cone(in_butterfly_cone[::-1], support)          # ... und weiter zurück durch den Hinweg
    return kept_forward[::-1], back, True


def count(lagen):
    return sum(len(layer) for layer in lagen)


def _gate(dt):
    """exp(-i dt (XX + YY + ZZ)) auf zwei Spins."""
    h = np.kron(_X, _X) + np.kron(_Y, _Y) + np.kron(_Z, _Z)
    w, v = np.linalg.eigh(h)
    return (v * np.exp(-1j * dt * w)) @ v.conj().T


def _apply(psi, gate, i, n):
    """Wendet ein Gatter auf die Spins i und i+1 aller Zustände (Spalten von psi) an."""
    t = psi.reshape(2 ** i, 4, 2 ** (n - i - 2), psi.shape[1])
    return np.einsum("ab,xbyz->xayz", gate, t).reshape(psi.shape)


def _errors(psi, pair, n, p, rng):
    """Zufällige Pauli-Fehler: auf jedem der beiden Spins mit Wahrscheinlichkeit p ein X, Y oder Z (je Spalte)."""
    index = np.arange(2 ** n)
    for q in pair:
        u = rng.random(psi.shape[1])
        kind = np.where(u < p, 1 + np.floor(3 * u / p), 0).astype(int)       # 0 nichts, 1 X, 2 Z, 3 Y
        mask = 1 << (n - 1 - q)
        with_z, with_x = np.nonzero(kind >= 2)[0], np.nonzero(kind % 2 == 1)[0]
        if len(with_z):
            psi[:, with_z] *= (1 - 2 * ((index & mask) > 0))[:, None]
        if len(with_x):
            psi[:, with_x] = psi[np.ix_(index ^ mask, with_x)]
    return psi


def values(n, steps, dt, j, forward=None, back=None, butterfly=True, p=0.0, states=20, trajectories=1, seed=0):
    """<Z_0> nach Hinweg, Butterfly auf Spin j und Rückweg, für jeden zufälligen Anfangszustand und jede Trajektorie
    (Array (Zustand, Trajektorie)). forward/back: die Lagen, die gespielt werden (ohne Angabe alle)."""
    forward = layers(n, steps) if forward is None else forward
    back = forward if back is None else back
    rng = np.random.default_rng(seed)
    psi = np.repeat(scrambling.random_states(n, states, seed), trajectories, axis=1)
    g, g_inv = _gate(dt), _gate(-dt)
    for layer in forward:
        for pair in layer:
            psi = _apply(psi, g, pair[0], n)
            if p:
                psi = _errors(psi, pair, n, p, rng)
    if butterfly:
        psi = psi[np.arange(2 ** n) ^ (1 << (n - 1 - j))]
    for layer in back[::-1]:
        for pair in layer[::-1]:
            psi = _apply(psi, g_inv, pair[0], n)
            if p:
                psi = _errors(psi, pair, n, p, rng)
    z0 = 1 - 2 * ((np.arange(2 ** n) >> (n - 1)) & 1)
    return ((abs(psi) ** 2).T @ z0).reshape(states, trajectories)


def signal(*args, **kwargs):
    """Mittel von `values` über Anfangszustände und Trajektorien."""
    return float(values(*args, **kwargs).mean())


def scan(n, j, dt, max_steps, p, states=20, trajectories=40):
    """Je Zahl der Trotter-Schritte: Gatter vor und nach dem Streichen, OTOC ohne Fehler und mit Gatterfehlern, dazu
    das Echo (dieselben Gatter ohne Butterfly) mit Gatterfehlern. Rückgabe: (Tabelle, Kontrolle) mit dem größten
    Unterschied der beiden Schaltkreise ohne Fehler und dem größten statistischen Fehler der Werte mit Fehlern
    (Streuung der Trajektorien bei festen Anfangszuständen)."""
    rows, gap, error = [], 0.0, 0.0
    for steps in range(1, max_steps + 1):
        fwd, back, butterfly = prune(n, steps, j)
        full = signal(n, steps, dt, j, states=states)
        gap = max(gap, abs(full - signal(n, steps, dt, j, fwd, back, butterfly, states=states)))
        noisy = dict(p=p, states=states, trajectories=trajectories)
        runs = {"OTOC, alle": values(n, steps, dt, j, **noisy),
                "OTOC, übrig": values(n, steps, dt, j, fwd, back, butterfly, **noisy),
                "Echo, alle": values(n, steps, dt, j, butterfly=False, **noisy),
                "Echo, übrig": values(n, steps, dt, j, fwd, back, False, **noisy)}
        error = max([error] + [float(np.sqrt(v.var(axis=1, ddof=1).mean() / v.size)) for v in runs.values()])
        rows.append({"Schritte": steps, "Gatter, alle": 2 * count(layers(n, steps)), "Gatter, übrig": count(fwd) + count(back),
                     "OTOC ohne Fehler": full} | {name: float(v.mean()) for name, v in runs.items()})
    return pd.DataFrame(rows).set_index("Schritte"), {"unterschied": gap, "fehler": error}
