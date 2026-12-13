"""Notebook lie: Pauli-Matrizen, die Gatter H und T und die Größe der Clifford-Gruppe.

Ein Clifford-Gatter bildet jeden Pauli P auf einen Pauli U P U† ab. Bis auf Paulis und Phase sind die
Clifford-Gatter auf n Qubits die symplektischen 2n×2n-Matrizen über GF(2); dieses Modul gibt ihre Anzahl. Das
Hadamard-Gatter H ist ein Clifford-Gatter, das Gatter T nicht. Schritte 8 und 9. Keine Daten von außen.
"""
import numpy as np

import su2

PAULI = {"I": np.eye(2, dtype=complex), "X": su2.SIGMA[0], "Y": su2.SIGMA[1], "Z": su2.SIGMA[2]}
H = np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2)
T = np.diag([1, np.exp(1j * np.pi / 4)])


def sp_order(n):
    """Ordnung der symplektischen Gruppe Sp(2n, 2): 2^{n²} · (4 − 1)(4² − 1) … (4ⁿ − 1)."""
    ordnung = 2 ** (n * n)
    for k in range(1, n + 1):
        ordnung *= 4 ** k - 1
    return ordnung
