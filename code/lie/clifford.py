"""Notebook lie: Pauli-Matrizen und das Hadamard-Gatter H für den Vergleich mit Shift, Clock und Fourier-Matrix bei
d = 2 (Schritt 6). Keine Daten von außen.
"""
import numpy as np

import su2

PAULI = {"I": np.eye(2, dtype=complex), "X": su2.SIGMA[0], "Y": su2.SIGMA[1], "Z": su2.SIGMA[2]}
H = np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2)
