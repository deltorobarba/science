"""Notebook gates: Zwei-Qubit-Gatter als Familie und ihre Zerlegung in das Gatter eines Prozessors.

Jedes Zwei-Qubit-Gatter U lässt sich schreiben als U = (A1 x A2) exp(i (x XX + y YY + z ZZ)) (B1 x B2) mit
Ein-Qubit-Gattern A, B (KAK-Zerlegung). Die drei Zahlen (x, y, z) mit pi/4 >= x >= y >= |z| sagen, wie stark und in
welcher Form die beiden Qubits wechselwirken; zwei Gatter mit denselben Zahlen unterscheiden sich nur durch
Ein-Qubit-Gatter. Schritte 1 und 2 des Notebooks.
"""
import cirq
import numpy as np
import pandas as pd

Q = cirq.LineQubit.range(2)


def fsim(theta, phi):
    """fSim-Gatter in der Basis 00, 01, 10, 11: 01 und 10 tauschen mit Winkel theta, 11 bekommt die Phase -phi.
    Dieselbe Konvention wie cirq.FSimGate."""
    c, s = np.cos(theta), -1j * np.sin(theta)
    return np.array([[1, 0, 0, 0], [0, c, s, 0], [0, s, c, 0], [0, 0, 0, np.exp(-1j * phi)]])


def rzz(theta):
    """exp(-i theta/2 ZZ): gleiche Bits bekommen die Phase -theta/2, verschiedene +theta/2."""
    return np.diag(np.exp(-0.5j * theta * np.array([1, -1, -1, 1])))


def heisenberg(a, c):
    """exp(-i (a (XX + YY) + c ZZ)): die Wechselwirkung zweier Spins über eine Zeit, in der a und c aufgelaufen sind."""
    x, y, z = (cirq.unitary(g) for g in (cirq.X, cirq.Y, cirq.Z))
    h = a * (np.kron(x, x) + np.kron(y, y)) + c * np.kron(z, z)
    w, v = np.linalg.eigh(h)
    return (v * np.exp(-1j * w)) @ v.conj().T


def named_gates():
    """Die üblichen Zwei-Qubit-Gatter als 4x4-Matrizen."""
    return {
        "CZ = fSim(0, π)": fsim(0, np.pi),
        "CNOT": cirq.unitary(cirq.CNOT),
        "CPHASE(π/2) = fSim(0, π/2)": fsim(0, np.pi / 2),
        "√iSWAP = fSim(−π/4, 0)": cirq.unitary(cirq.SQRT_ISWAP),
        "iSWAP = fSim(−π/2, 0)": cirq.unitary(cirq.ISWAP),
        "Sycamore = fSim(π/2, π/6)": fsim(np.pi / 2, np.pi / 6),
        "Heisenberg(0,3; 0,2)": heisenberg(0.3, 0.2),
        "SWAP": cirq.unitary(cirq.SWAP),
    }


def weyl(u):
    """Die drei Zahlen (x, y, |z|) eines Zwei-Qubit-Gatters mit pi/4 >= x >= y >= |z| >= 0. Das Vorzeichen von z
    unterscheidet nur ein Gatter von seinem Spiegelbild und spielt für die Kosten keine Rolle."""
    x, y, z = cirq.kak_decomposition(u).interaction_coefficients
    return float(x), float(y), abs(float(z))


def cz_rule(u, tol=1e-7):
    """Wie viele CZ braucht das Gatter mindestens? Regel aus (x, y, z): 0, wenn keine Wechselwirkung; 1 nur am Punkt
    (pi/4, 0, 0); 2, wenn z = 0; sonst 3."""
    x, y, z = weyl(u)
    if x < tol:
        return 0
    if abs(x - np.pi / 4) < tol and y < tol:
        return 1
    return 2 if z < tol else 3


def to_cz(u):
    """Zerlegt u in CZ und Ein-Qubit-Gatter. Rückgabe: (Schaltkreis, Zahl der CZ, Fehler der Zerlegung)."""
    kreis = cirq.Circuit(cirq.two_qubit_matrix_to_cz_operations(Q[0], Q[1], u, allow_partial_czs=False))
    return kreis, _zwei(kreis), _fehler(u, kreis)


def to_sqrt_iswap(u):
    """Zerlegt u in √iSWAP und Ein-Qubit-Gatter. Rückgabe wie to_cz."""
    kreis = cirq.Circuit(cirq.two_qubit_matrix_to_sqrt_iswap_operations(Q[0], Q[1], u))
    return kreis, _zwei(kreis), _fehler(u, kreis)


def _zwei(kreis):
    return sum(1 for op in kreis.all_operations() if len(op.qubits) == 2)


def _fehler(u, kreis):
    """1 - |Spur(U† V)| / 4: null, wenn beide Matrizen bis auf eine globale Phase gleich sind."""
    v = kreis.unitary(qubit_order=Q) if len(list(kreis.all_operations())) else np.eye(4)
    return float(abs(1 - abs(np.trace(u.conj().T @ v)) / 4))


def table(gates):
    """Je Gatter: (x, y, z) in Einheiten von pi und die Zahl der Zwei-Qubit-Gatter, die ein Prozessor mit CZ, mit
    √iSWAP oder mit fSim dafür braucht. Ein fSim-Gatter mit frei wählbaren Winkeln trifft jeden Punkt, an dem zwei
    der drei Zahlen gleich sind (x = y oder y = z), mit einem einzigen Gatter."""
    zeilen = {}
    for name, u in gates.items():
        x, y, z = weyl(u)
        _, n_cz, f_cz = to_cz(u)
        _, n_si, f_si = to_sqrt_iswap(u)
        assert n_cz == cz_rule(u), name
        zeilen[name] = {"x / π": x / np.pi, "y / π": y / np.pi, "z / π": z / np.pi, "CZ": n_cz, "√iSWAP": n_si,
                        "fSim": 1 if in_fsim_family(u) else n_cz, "Fehler der Zerlegung": max(f_cz, f_si)}
    return pd.DataFrame(zeilen).T.astype({"CZ": int, "√iSWAP": int, "fSim": int})


def in_fsim_family(u, tol=1e-7):
    """Liegt das Gatter (bis auf Ein-Qubit-Gatter) in der fSim-Familie? Ja, wenn x = y oder y = z."""
    x, y, z = weyl(u)
    return abs(x - y) < tol or abs(y - z) < tol


def random_counts(n=200, seed=0):
    """Zahl der nötigen CZ für n zufällige Zwei-Qubit-Gatter (gleichverteilt über alle Gatter)."""
    return np.array([cz_rule(cirq.testing.random_unitary(4, random_state=seed + k)) for k in range(n)])


def fsim_points(n=13):
    """Punkte (x, y, z) der fSim-Familie auf einem Gitter aus theta in [0, pi/2] und phi in [0, pi]."""
    return np.array([weyl(fsim(t, p)) for t in np.linspace(0, np.pi / 2, n) for p in np.linspace(0, np.pi, n)])
