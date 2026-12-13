"""Notebook qubits: Verschränkung als Rang der Matrix aus Amplituden.

Der Zustand von n Qubits hat 2ⁿ Amplituden (ein Tensor mit n Indizes). Teilt man die Qubits in zwei Hälften, sind die Amplituden eine
Matrix; ihre Singulärwerte heißen Schmidt-Zahlen, ihr Rang ist 1 genau dann, wenn die Hälften nicht verschränkt sind. Das
Modul berechnet den Grundzustand einer Ising-Kette im Querfeld und einen Zufallszustand und zählt, welcher Rang für einen
vorgegebenen Fehler nötig ist. Schritt 10 des Notebooks; eine Rechnung ohne Rauschen und ohne Prozessor.
"""
import numpy as np
from scipy.sparse import identity, kron, csr_matrix
from scipy.sparse.linalg import eigsh

X = csr_matrix([[0.0, 1.0], [1.0, 0.0]])
Z = csr_matrix([[1.0, 0.0], [0.0, -1.0]])

ZWEI_QUBITS = {"Produktzustand a ⊗ b": np.outer([0.6, 0.8], [0.8, 0.6]),
               "teilweise verschränkt": np.array([[0.8, 0.0], [0.36, 0.48]]),
               "Bell-Zustand": np.eye(2) / np.sqrt(2)}


def de(wert, fmt=".2f"):
    """Zahl als Text mit Dezimalkomma."""
    return format(wert, fmt).replace(".", ",")


def schmidt(zustand):
    """Schmidt-Zahlen beim Schnitt in der Mitte: Singulärwerte der Amplituden, gelesen als Matrix links × rechts."""
    zustand = np.asarray(zustand)
    links = 2 ** (int(round(np.log2(zustand.size))) // 2)
    return np.linalg.svd(zustand.reshape(links, -1), compute_uv=False)


def _auf(op, k, n):
    return kron(kron(identity(2 ** k), op), identity(2 ** (n - k - 1)), format="csr")


def ising_ground_state(n, feld):
    """Grundzustand von H = −Σ ZₖZₖ₊₁ − feld · Σ Xₖ für eine offene Kette aus n Qubits."""
    h = sum(-_auf(Z, k, n) @ _auf(Z, k + 1, n) for k in range(n - 1)) - feld * sum(_auf(X, k, n) for k in range(n))
    _, vektor = eigsh(h, k=1, which="SA", v0=np.ones(2 ** n))
    return vektor[:, 0]


def random_state(n, seed=0):
    """Zufälliger Zustand von n Qubits, gleichverteilt auf der Einheitskugel."""
    rng = np.random.default_rng(seed)
    z = rng.normal(size=2 ** n) + 1j * rng.normal(size=2 ** n)
    return z / np.linalg.norm(z)


def error(zahlen, rang):
    """Fehler, wenn nur die größten Schmidt-Zahlen bleiben: Norm der weggelassenen."""
    return float(np.sqrt(np.sum(zahlen[rang:] ** 2)))


def needed_rank(zahlen, fehler):
    """Kleinster Rang, mit dem der Fehler höchstens so groß ist wie vorgegeben."""
    return next(r for r in range(1, len(zahlen) + 1) if error(zahlen, r) <= fehler)


def rank_text(n, feld, fehler, rang=20):
    """Der nötige Rang für Grundzustand und Zufallszustand, und der Speicher eines Matrixproduktzustands für 50 Qubits."""
    kette, zufall = schmidt(ising_ground_state(n, feld)), schmidt(random_state(n))
    speicher = f"{2 * 50 * rang ** 2:,}".replace(",", " ")
    return (f"{n} Qubits, Schnitt in der Mitte, Fehler höchstens {de(fehler, 'g')}: Grundzustand Rang {needed_rank(kette, fehler)}, "
            f"Zufallszustand Rang {needed_rank(zufall, fehler)} (von {len(kette)}).\n"
            f"50 Qubits haben {de(2.0 ** 50 / 1e15, '.1f')} · 10¹⁵ Amplituden; mit Rang χ = {rang} an jedem Schnitt sind es 2nχ² = {speicher} Zahlen.")
