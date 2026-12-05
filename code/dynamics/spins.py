"""Notebook dynamics: eine Kette aus Spins und ihre exakte Zeitentwicklung.

Der Hamiltonian koppelt je zwei Spins: H = Summe über Paare von J_ij (X_i X_j + Y_i Y_j + delta Z_i Z_j), wahlweise nur
zwischen Nachbarn oder mit einer Reichweite, die wie 1 / Abstand^alpha abfällt. Für wenige Spins lässt sich die
Entwicklung exakt rechnen (Eigenwerte und Eigenvektoren einer Matrix der Größe 2^n): Das ist die Baseline, gegen die
alle Näherungen des Notebooks geprüft werden. Spin 0 ist das erste Bit eines Basiszustands. Schritt 1 des Notebooks.
"""
import numpy as np
import scipy.sparse as sp

_I = sp.identity(2, format="csr")
_P = {"X": sp.csr_matrix([[0, 1], [1, 0]], dtype=complex), "Y": sp.csr_matrix([[0, -1j], [1j, 0]]),
      "Z": sp.csr_matrix([[1, 0], [0, -1]], dtype=complex)}


def op(name, k, n):
    """Pauli-Operator name ("X", "Y" oder "Z") auf Spin k einer Kette aus n Spins, als dünn besetzte Matrix."""
    out = sp.identity(1, format="csr", dtype=complex)
    for j in range(n):
        out = sp.kron(out, _P[name] if j == k else _I, format="csr")
    return out


def pair(name, i, j, n):
    """Produkt zweier gleicher Pauli-Operatoren auf den Spins i und j, z. B. X_i X_j."""
    return op(name, i, n) @ op(name, j, n)


def couplings(n, alpha=None, j=1.0):
    """Kopplungen J_ij als Dict {(i, j): Wert}. alpha = None: nur Nachbarn; sonst j / Abstand^alpha für alle Paare."""
    if alpha is None:
        return {(i, i + 1): j for i in range(n - 1)}
    return {(a, b): j / (b - a) ** alpha for a in range(n) for b in range(a + 1, n)}


def bond(i, j, n, strength, delta=1.0):
    """Ein einzelner Kopplungsterm strength * (X_i X_j + Y_i Y_j + delta Z_i Z_j) als reelle dichte Matrix."""
    h = strength * (pair("X", i, j, n) + pair("Y", i, j, n) + delta * pair("Z", i, j, n))
    return h.toarray().real


def hamiltonian(n, alpha=None, delta=1.0, j=1.0, scale=None):
    """Der ganze Hamiltonian als reelle dichte Matrix. scale: Dict {(i, j): Faktor} für einzelne Kopplungen
    (Fehlkalibrierung in Schritt 4)."""
    h = np.zeros((2 ** n, 2 ** n))
    for (a, b), wert in couplings(n, alpha, j).items():
        h += bond(a, b, n, wert * (scale or {}).get((a, b), 1.0), delta)
    return h


class Evolution:
    """Exakte Zeitentwicklung unter einem reellen symmetrischen Hamiltonian: einmal diagonalisieren, dann ist jede
    Zeit eine Multiplikation mit Phasen."""

    def __init__(self, h):
        self.w, self.v = np.linalg.eigh(h)

    def state(self, psi, t):
        """Zustand nach der Zeit t (t < 0: rückwärts)."""
        return self.v @ (np.exp(-1j * self.w * t) * (self.v.T @ psi))

    def u(self, t):
        """Die Matrix exp(-i H t)."""
        return (self.v * np.exp(-1j * self.w * t)) @ self.v.T


def basis_state(bits):
    """Produktzustand aus einer Bitfolge, z. B. "0010" (Spin 0 ist das erste Bit)."""
    psi = np.zeros(2 ** len(bits), dtype=complex)
    psi[int("".join(str(b) for b in bits), 2)] = 1.0
    return psi


def bit(k, n):
    """Bit von Spin k in jedem Basiszustand (Array der Länge 2^n)."""
    return (np.arange(2 ** n) >> (n - 1 - k)) & 1


def z_profile(psi):
    """Erwartungswert von Z auf jedem Spin: +1 heißt sicher 0, -1 sicher 1."""
    n = int(np.log2(len(psi)))
    p = abs(psi) ** 2
    return np.array([p @ (1 - 2 * bit(k, n)) for k in range(n)])


def flip(psi, k):
    """Wendet X auf Spin k an (die Amplituden der Basiszustände tauschen paarweise)."""
    n = int(np.log2(len(psi)))
    return psi[np.arange(len(psi)) ^ (1 << (n - 1 - k))]


def spreading(n, times, alpha=None, delta=1.0, start=None):
    """Ein einzelner umgedrehter Spin in der Mitte einer sonst ausgerichteten Kette: Z-Profil zu jeder Zeit.
    Rückgabe: Array (Zeit, Spin) mit dem Anteil, zu dem Spin k umgedreht ist, (1 - <Z_k>) / 2."""
    start = n // 2 if start is None else start
    bits = [1 if k == start else 0 for k in range(n)]
    ev = Evolution(hamiltonian(n, alpha, delta))
    psi0 = basis_state(bits)
    return np.array([(1 - z_profile(ev.state(psi0, t))) / 2 for t in times])


def front(profile, times, start, level=0.02):
    """Wann erreicht die Anregung den Abstand r von der Mitte? Erste Zeit, zu der der Spin im Abstand r zu mehr als
    level umgedreht ist. Rückgabe: (Abstände, Zeiten)."""
    n = profile.shape[1]
    abstand, zeit = [], []
    for r in range(1, min(start, n - 1 - start) + 1):
        ueber = np.nonzero(profile[:, start + r] > level)[0]
        if len(ueber):
            abstand.append(r), zeit.append(times[ueber[0]])
    return np.array(abstand), np.array(zeit)
