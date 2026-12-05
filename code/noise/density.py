"""Notebook noise: zwei Arten, einen Zustand mit Fehlern zu rechnen.

(1) Dichtematrix: Ein Zustand aus n Qubits ist eine Matrix aus 4^n Zahlen; jeder Kanal wirkt exakt darauf.
(2) Trajektorien: viele reine Zustände aus je 2^n Zahlen. Bei jedem Kanal wird für jede Trajektorie ausgewürfelt,
welcher Kraus-Operator wirkt; der Mittelwert über die Trajektorien nähert die Dichtematrix an.

Beide Zustände liegen als Tensor vor (eine Achse je Qubit, bei der Dichtematrix erst die Zeilen, dann die Spalten),
damit ein Gatter nur die Achsen seiner Qubits anfasst. Schritt 3 des Notebooks; device.py rechnet damit.
"""
import numpy as np


def apply(tensor, matrix, achsen):
    """Wendet eine Matrix (2^k x 2^k) auf die angegebenen k Achsen eines Tensors an."""
    k = len(achsen)
    ergebnis = np.tensordot(matrix.reshape((2,) * (2 * k)), tensor, axes=(list(range(k, 2 * k)), list(achsen)))
    return np.moveaxis(ergebnis, list(range(k)), list(achsen))


def zero_density(n):
    """Dichtematrix des Zustands 00...0 als Tensor mit 2n Achsen."""
    rho = np.zeros((2,) * (2 * n), dtype=complex)
    rho[(0,) * (2 * n)] = 1
    return rho


def channel(rho, s, qubits):
    """Wendet einen Superoperator s (4^k x 4^k, siehe channels.superoperator) auf die Qubits einer Dichtematrix
    an: Er wirkt auf die Zeilen- und die Spaltenachsen dieser Qubits zugleich."""
    n = rho.ndim // 2
    return apply(rho, s, list(qubits) + [n + q for q in qubits])


def z_value(rho, q):
    """Erwartungswert von Z auf Qubit q."""
    n = rho.ndim // 2
    p = np.einsum("ii->i", rho.reshape(2 ** n, 2 ** n)).real.reshape((2,) * n)
    return float(p.take(0, axis=q).sum() - p.take(1, axis=q).sum())


def zero_states(count, n):
    """`count` reine Zustände 00...0: Achse 0 zählt die Trajektorien, dann eine Achse je Qubit."""
    psi = np.zeros((count,) + (2,) * n, dtype=complex)
    psi[(slice(None),) + (0,) * n] = 1
    return psi


def unitary(psi, u, qubits):
    """Wendet ein Gatter auf alle Trajektorien an."""
    return apply(psi, u, [q + 1 for q in qubits])


def jump(psi, kraus, qubits, rng):
    """Ein Kanal auf Trajektorien: Für jede wird ein Kraus-Operator K ausgewürfelt, mit der Wahrscheinlichkeit
    |K psi|^2 (sie hängt vom Zustand ab), und der Zustand danach wieder auf Länge 1 gebracht."""
    count = len(psi)
    wurf, summe = rng.random(count), np.zeros(count)
    fertig = np.zeros(count, dtype=bool)
    neu = np.empty_like(psi)
    for nr, k in enumerate(kraus):
        phi = unitary(psi, k, qubits)
        p = (abs(phi) ** 2).reshape(count, -1).sum(axis=1)
        summe += p
        wahl = ~fertig & ((wurf < summe) | (nr == len(kraus) - 1))
        neu[wahl] = phi[wahl] / np.sqrt(p[wahl]).reshape((-1,) + (1,) * (psi.ndim - 1))
        fertig |= wahl
    return neu


def z_values(psi, q):
    """Erwartungswert von Z auf Qubit q, einzeln für jede Trajektorie."""
    p = abs(psi) ** 2
    rest = tuple(range(1, p.ndim - 1))
    return p.take(0, axis=q + 1).sum(axis=rest) - p.take(1, axis=q + 1).sum(axis=rest)
