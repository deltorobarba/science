"""Notebook dynamics: ein gewünschter Hamiltonian aus einer Pulsfolge (Average Hamiltonian Theory).

Kernspins in einem starken Magnetfeld koppeln über die Dipol-Wechselwirkung H_zz = Summe d_ij (2 Z_i Z_j - X_i X_j -
Y_i Y_j), dazu kommt je Spin eine Frequenzabweichung. Ein kurzer Puls dreht alle Spins um 90 Grad. Aus Sicht der
Spins dreht er den Hamiltonian: Aus H_zz wird H_yy oder H_xx. Wechselt man die Sicht schnell genug, wirkt im Mittel
ein anderer Hamiltonian, hier H_DQ = Summe d_ij (Y_i Y_j - X_i X_j), der Spins paarweise umdreht ("Doppelquanten").
Schiebt man die Phase aller Pulse um 90 Grad, dreht sich sein Vorzeichen um: Die Zeit läuft rückwärts.
Schritt 3 des Notebooks.
"""
import numpy as np
import pandas as pd

import spins

WARTEN = (0.5, 2.0, 1.0, 2.0, 0.5)     # Wartezeiten eines Blocks in Einheiten von tau; dazwischen je ein 90-Grad-Puls
SICHT = ("zz", "yy", "zz", "yy", "zz")  # welchen Hamiltonian die Spins in jeder Wartezeit sehen


def system(n=4, seed=1, offset=1.0):
    """Zufällige Dipol-Kopplungen d_ij (Betrag 0,4 bis 1) und Frequenzabweichungen (bis offset).
    Rückgabe: (d als Dict, Abweichungen als Array)."""
    rng = np.random.default_rng(seed)
    d = {(a, b): float(rng.uniform(0.4, 1.0) * rng.choice([-1, 1])) for a in range(n) for b in range(a + 1, n)}
    return d, offset * rng.uniform(-1, 1, n)


def dipolar(d, n, achse="Z"):
    """H_aa = Summe d_ij (3 A_i A_j - (X_i X_j + Y_i Y_j + Z_i Z_j)) für die Achse a."""
    h = 0
    for (a, b), wert in d.items():
        alle = sum(spins.pair(p, a, b, n) for p in "XYZ")
        h = h + wert * (3 * spins.pair(achse, a, b, n) - alle)
    return h.toarray()


def offsets(w, n, achse="Z"):
    """Summe w_i A_i / 2: jede Frequenzabweichung dreht ihren Spin um die Achse a (im Labor: z)."""
    return sum(0.5 * w[k] * spins.op(achse, k, n) for k in range(n)).toarray()


def natural(d, w, n):
    """Der Hamiltonian, den die Spins ohne Pulse haben: H_zz und die Frequenzabweichungen."""
    return dipolar(d, n, "Z") + offsets(w, n)


def double_quantum(d, n):
    """Der Ziel-Hamiltonian H_DQ = Summe d_ij (Y_i Y_j - X_i X_j)."""
    return sum(wert * (spins.pair("Y", a, b, n) - spins.pair("X", a, b, n)) for (a, b), wert in d.items()).toarray()


def _exp(h, t):
    w, v = np.linalg.eigh(h)
    return (v * np.exp(-1j * w * t)) @ v.conj().T


def pulse(n, phase=0.0, angle=np.pi / 2):
    """Ein Puls auf alle Spins: Drehung um `angle` um die Achse (cos phase, sin phase, 0)."""
    achse = sum(np.cos(phase) * spins.op("X", k, n) + np.sin(phase) * spins.op("Y", k, n) for k in range(n)).toarray()
    return _exp(achse, angle / 2)


def block(h, n, tau, phase=0.0):
    """Ein Block: vier 90-Grad-Pulse mit den Wartezeiten tau/2, 2 tau, tau, 2 tau, tau/2 (zusammen 6 tau).
    Die Spins sehen nacheinander H_zz, H_yy, H_zz, H_yy, H_zz, im Mittel (H_zz + 2 H_yy) / 3 = H_DQ."""
    p = pulse(n, phase)
    u = _exp(h, WARTEN[0] * tau)
    for warten in WARTEN[1:]:
        u = _exp(h, warten * tau) @ p @ u
    return u


def sequence(h, n, tau, blocks, phase=0.0, symmetric=False):
    """`blocks` Blöcke hintereinander. symmetric: Jeder zweite Block dreht in die Gegenrichtung (Pulsphase + 180
    Grad); dann ist die Folge aus acht Pulsen spiegelsymmetrisch in der Zeit, und der Fehler erster Ordnung fällt
    weg."""
    u = np.eye(2 ** n, dtype=complex)
    for k in range(blocks):
        u = block(h, n, tau, phase + (np.pi if symmetric and k % 2 else 0.0)) @ u
    return u


def distance(u, v):
    """Wurzel aus 2 (1 - |Spur(U† V)| / Dimension): die Abweichung U - V im quadratischen Mittel über alle Zustände,
    bis auf eine globale Phase. Sie wächst linear mit dem Fehler, wie die Norm in trotter.py."""
    return float(np.sqrt(2 * abs(1 - abs(np.trace(u.conj().T @ v)) / len(u))))


def average(d, w, n):
    """Das Mittel der Hamiltonians, die die Spins in den fünf Wartezeiten sehen, gewichtet mit den Wartezeiten.
    Die Frequenzabweichungen zeigen nacheinander entlang +z, -y, -z, +y, +z und heben sich auf.
    Rückgabe: größter Eintrag von (Mittel - H_DQ)."""
    z, y = dipolar(d, n, "Z"), dipolar(d, n, "Y")
    oz, oy = offsets(w, n, "Z"), offsets(w, n, "Y")
    sicht = [z + oz, y - oy, z - oz, y + oy, z + oz]
    mittel = sum(g * h for g, h in zip(WARTEN, sicht)) / sum(WARTEN)
    return float(abs(mittel - double_quantum(d, n)).max())


def convergence(d, w, n, blocks=(2, 4, 8, 16, 32, 64), gesamt=2.0):
    """Wie gut trifft die Pulsfolge den Ziel-Hamiltonian? Die Gesamtzeit bleibt gleich, die Zahl der Blöcke wächst
    (tau = gesamt / (6 * Blöcke)). Verglichen wird mit exp(-i H_DQ * gesamt), für die Folge aus vier Pulsen und die
    symmetrische aus acht. Rückgabe: Tabelle je Blockzahl."""
    h, ziel = natural(d, w, n), _exp(double_quantum(d, n), gesamt)
    zeilen = []
    for m in blocks:
        tau = gesamt / (6 * m)
        zeilen.append({"Blöcke": m, "tau": tau, "Pulse": 4 * m,
                       "Abstand, 4 Pulse": distance(sequence(h, n, tau, m), ziel),
                       "Abstand, 8 Pulse": distance(sequence(h, n, tau, m, symmetric=True), ziel)})
    return pd.DataFrame(zeilen).set_index("Blöcke")


def reversal(d, w, n, blocks=(2, 4, 8, 16, 32, 64), gesamt=2.0):
    """Start mit allen Spins in 0. Vorwärts mit Pulsphase 0, dann rückwärts mit Pulsphase 90 Grad: Wie viel vom
    Anfangszustand kommt zurück? Zum Vergleich: nur vorwärts, und zweimal vorwärts. Rückgabe: Tabelle je Blockzahl."""
    h = natural(d, w, n)
    psi = spins.basis_state([0] * n)
    zeilen = []
    for m in blocks:
        tau = gesamt / (6 * m)
        hin = sequence(h, n, tau, m, 0.0, symmetric=True)
        zurueck = sequence(h, n, tau, m, np.pi / 2, symmetric=True)
        zeilen.append({"Blöcke": m, "tau": tau, "nur vorwärts": abs(psi.conj() @ hin @ psi) ** 2,
                       "vorwärts, dann vorwärts": abs(psi.conj() @ hin @ hin @ psi) ** 2,
                       "vorwärts, dann rückwärts": abs(psi.conj() @ zurueck @ hin @ psi) ** 2})
    return pd.DataFrame(zeilen).set_index("Blöcke")
