"""Notebook lie: die Gruppe SU(2) der Qubit-Gatter und ihr Verhältnis zu den Drehungen.

SU(2) sind die unitären 2×2-Matrizen mit Determinante 1. Ihre Erzeuger T_k = −iσ_k/2 haben dieselben Klammern wie
die Erzeuger der Drehungen, die Gruppe selbst ist aber doppelt so groß: U und −U geben dieselbe Drehung. Dieses
Modul bildet das Gatter zu einer Drehung, baut die Matrizen zum Spin j aus den Leiteroperatoren und rechnet die
Intensität in einem Interferometer, in dem eine Hälfte des Strahls gedreht wird. Schritt 5; die Pauli-Matrizen
SIGMA nutzt auch das Modul clifford (Schritt 6). Keine Daten von außen.
"""
from fractions import Fraction

import numpy as np
import pandas as pd

from brackets import de

SIGMA = [np.array([[0, 1], [1, 0]], dtype=complex), np.array([[0, -1j], [1j, 0]]), np.array([[1, 0], [0, -1]], dtype=complex)]
T = [-0.5j * s for s in SIGMA]                       # Erzeuger: antihermitesch, Spur 0
NAMEN = ["T_x", "T_y", "T_z"]


def unitary(achse, grad):
    """U = exp(θ n·T) = cos(θ/2) · 1 − i sin(θ/2) · n·σ: das Gatter zur Drehung um die Achse n."""
    n = np.asarray(achse, dtype=float) / np.linalg.norm(achse)
    theta = np.radians(grad)
    return np.cos(theta / 2) * np.eye(2) - 1j * np.sin(theta / 2) * sum(c * s for c, s in zip(n, SIGMA))


# ----- Spin j: die Darstellungen -----
def spin(j):
    """Die Matrizen J_x, J_y, J_z zum Spin j in der Basis m = j, j − 1, …, −j, gebaut aus den Leiteroperatoren
    J₊|m⟩ = √(j(j+1) − m(m+1)) |m+1⟩."""
    d = int(round(2 * j + 1))
    m = j - np.arange(d)
    plus = np.zeros((d, d), dtype=complex)
    for k in range(1, d):
        plus[k - 1, k] = np.sqrt(j * (j + 1) - m[k] * (m[k] + 1))
    minus = plus.conj().T
    return [(plus + minus) / 2, (plus - minus) / 2j, np.diag(m).astype(complex)]


def bruch(j):
    """Spin als Text: 1/2, 1, 3/2."""
    return str(Fraction(j).limit_denominator(2))


def interference_frame(spins, grad):
    """Die Intensität aus interference() als Tabelle: Zeile = Spin, Spalte = Drehwinkel."""
    return pd.DataFrame({f"{de(g, 'g')}°": [de(v + 0.0, ".2f") for v in np.round([interference(j, g)[0] for j in spins], 2)]
                         for g in grad}, index=[f"Spin {bruch(j)}" for j in spins]).rename_axis("Intensität")


def interference(j, grad):
    """Ein Strahl wird geteilt, eine Hälfte um den Winkel θ gedreht (um x, Spin anfangs entlang z), dann wieder
    überlagert. Intensität (1 + Re⟨ψ|U(θ)|ψ⟩)/2 für jeden Winkel. Bei halbzahligem Spin kehrt sie erst nach 720°
    zurück."""
    jx = spin(j)[0]
    werte, vektoren = np.linalg.eigh(jx)
    oben = vektoren.conj().T[:, 0]                                        # Zustand m = j in der Eigenbasis von J_x
    phasen = np.exp(-1j * np.outer(np.radians(np.atleast_1d(grad)), werte))
    return (1 + (phasen * np.abs(oben) ** 2).sum(axis=1).real) / 2
