"""Notebook multilinear: Tensoren als multilineare Abbildungen und als Zahlenfelder.

Ein Tensor nimmt mehrere Vektoren und ist in jedem linear; seine Komponenten in einer Basis sind ein Zahlenfeld. Das
Modul bildet Tensorprodukte, enthält Gatter als Tensoren, den Boost und den Gang von Uhren in der Schwarzschild-Metrik,
rechnet Komponenten von Vektoren und Kovektoren in eine andere Basis um und zerlegt V ⊗ V und V ⊗ V ⊗ V nach Symmetrie.
Schritte 1, 2 und 7. Keine Daten von außen.
"""
import itertools
import math

import numpy as np
import pandas as pd

from quotients import de

# ----- Schritt 1: Tensorprodukt und Rang -----
def outer(*vektoren):
    """Tensorprodukt von Vektoren: das Feld aller Produkte ihrer Komponenten."""
    ergebnis = np.asarray(vektoren[0])
    for v in vektoren[1:]:
        ergebnis = np.multiply.outer(ergebnis, np.asarray(v))
    return ergebnis


# ----- Schritt 1: Tensoren im Quantencomputer -----
NULL = np.array([1, 0])                                            # Zustand |0⟩: ein Index mit zwei Werten
H = np.array([[1, 1], [1, -1]]) / math.sqrt(2)                     # Hadamard-Gatter: Indizes (Ausgang, Eingang)
CNOT = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]]).reshape(2, 2, 2, 2)      # zwei Ausgänge, zwei Eingänge


def gate_cost(n):
    """Multiplikationen für ein Gatter auf einem von n Qubits: als Matrix auf dem ganzen Zustand (2ⁿ × 2ⁿ) und als
    Kontraktion über einen Index (zwei Produkte je Amplitude)."""
    n = np.asarray(n, float)
    return 4.0 ** n, 2 * 2.0 ** n


# ----- Schritt 1: Tensoren in der Relativitätstheorie (c = 1, Signatur + − − −) -----
GM_ERDE, LICHT, ERDRADIUS, GPS_BAHN = 3.986004418e14, 299792458.0, 6.371e6, 2.6561e7      # m³/s², m/s, m, m


def boost_matrix(beta):
    """Λ für einen Beobachter mit Geschwindigkeit beta entlang x: rechnet einen oberen Index um."""
    g = 1 / math.sqrt(1 - beta ** 2)
    matrix = np.eye(4)
    matrix[:2, :2] = [[g, -g * beta], [-g * beta, g]]
    return matrix


def clock_rate(x, beta=0.0):
    """Gang einer Uhr aus der Schwarzschild-Metrik, dτ/dt = √(g_μν vᵘ vᵛ), beim Radius x (in Schwarzschild-Radien) und
    bei Geschwindigkeit beta quer zum Radius; 1 heißt: wie eine ruhende Uhr weit weg von der Masse."""
    return np.sqrt(1 - 1 / np.asarray(x, float) - beta ** 2)


def trace_text(metrik, t, t_neu):
    """Kontraktion mit der Metrik gegen die bloße Summe der Diagonale, vor und nach dem Wechsel des Beobachters."""
    spur = [np.einsum("mn,mn->", metrik, m) for m in (t, t_neu)]
    return (f"Mit Metrik, g_μν T^μν: {de(spur[0], '.3g')} → {de(spur[1], '.3g')}. "
            f"Ohne Metrik, Summe der Diagonale: {de(np.trace(t), '.3g')} → {de(np.trace(t_neu), '.3g')}.")


def gps_text():
    """Vorsprung einer GPS-Uhr gegen eine Uhr am Boden, aus der Schwarzschild-Metrik der Erde (ohne Erdrotation)."""
    radius = 2 * GM_ERDE / LICHT ** 2
    boden, oben = ERDRADIUS / radius, GPS_BAHN / radius
    tempo = math.sqrt(GM_ERDE / GPS_BAHN) / LICHT
    tag = 86400e6                                                  # Mikrosekunden je Tag
    hoehe, gesamt = ((clock_rate(oben, b) / clock_rate(boden) - 1) * tag for b in (0.0, tempo))
    return (f"GPS-Uhr gegen Uhr am Boden: {de(gesamt, '+.1f')} µs am Tag "
            f"(Höhe {de(hoehe, '+.1f')}, Geschwindigkeit {de(gesamt - hoehe, '+.1f')}).")


# ----- Schritt 2: Vektoren und Kovektoren -----
def basis_change_frame(v, alpha, a):
    """Komponenten eines Vektors und eines Kovektors in der alten Basis und in der neuen (Spalten von A)."""
    v, alpha, a = np.asarray(v, float), np.asarray(alpha, float), np.asarray(a, float)
    v_neu, alpha_neu = np.linalg.solve(a, v), a.T @ alpha
    zeile = lambda x: "(" + ", ".join(de(c, "g") for c in x) + ")"
    return pd.DataFrame({
        "alte Basis": [zeile(v), zeile(alpha), de(alpha @ v, "g"), de(alpha @ v, "g")],
        "neue Basis": [zeile(v_neu), zeile(alpha_neu), de(alpha_neu @ v_neu, "g"), de((np.linalg.solve(a, alpha)) @ v_neu, "g")],
        "Umrechnung": ["A⁻¹ · v", "Aᵀ · α", "bleibt", "ändert sich"],
    }, index=["Vektor v", "Kovektor α", "α(v) = Σ αᵢ vⁱ", "falsch: α wie einen Vektor umrechnen"])


def descent(h, b, start, a, rate, metrik=False):
    """Ein Schritt Gradientenabstieg für f(x) = ½ xᵀHx − bᵀx, gerechnet in den Koordinaten y mit x = A y,
    Ergebnis wieder in x. Mit metrik=True wird das Differential df erst mit H⁻¹ zum Gradienten, einem Vektor (Newton-Schritt)."""
    h, b, start, a = (np.asarray(x, float) for x in (h, b, start, a))
    df = h @ start - b                             # Differential: ein Kovektor, Komponenten in x
    schritt = a.T @ df                             # derselbe Kovektor in y
    if metrik:
        schritt = np.linalg.solve(a.T @ h @ a, schritt)            # Gradient: mit der Metrik H in y zum Vektor gemacht
    return a @ (np.linalg.solve(a, start) - rate * schritt)


# ----- Schritt 7: Symmetrie -----
def split(t):
    """Symmetrischer und antisymmetrischer Teil eines Tensors mit zwei Indizes."""
    t = np.asarray(t, float)
    return (t + t.T) / 2, (t - t.T) / 2


def permutation_operator(n, perm):
    """Matrix auf V ⊗ V ⊗ V (Dimension n³), die die drei Faktoren nach perm vertauscht."""
    woerter = list(itertools.product(range(n), repeat=3))
    platz = {w: k for k, w in enumerate(woerter)}
    p = np.zeros((n ** 3, n ** 3))
    for w in woerter:
        p[platz[tuple(w[perm[k]] for k in range(3))], platz[w]] = 1
    return p


def _signum(perm):
    return (-1) ** sum(perm[i] > perm[j] for i in range(3) for j in range(i + 1, 3))


def projectors(n):
    """Projektoren auf den symmetrischen, den antisymmetrischen und den gemischten Teil von V ⊗ V ⊗ V."""
    perms = list(itertools.permutations(range(3)))
    sym = sum(permutation_operator(n, p) for p in perms) / 6
    alt = sum(_signum(p) * permutation_operator(n, p) for p in perms) / 6
    return sym, alt, np.eye(n ** 3) - sym - alt


def symmetry_frame(groessen):
    """Dimensionen der Teile von V ⊗ V und V ⊗ V ⊗ V, gezählt als Spur der Projektoren, daneben die Formeln."""
    zeilen = {}
    for n in groessen:
        sym, alt, gemischt = projectors(n)
        fehler = max(np.abs(p @ p - p).max() for p in (sym, alt, gemischt))
        zeilen[n] = {"V⊗V: sym + anti": f"{n * (n + 1) // 2} + {n * (n - 1) // 2} = {n * n}",
                     "V⊗V⊗V symmetrisch": round(np.trace(sym)), "Formel C(n+2, 3)": math.comb(n + 2, 3),
                     "antisymmetrisch": round(np.trace(alt)), "Formel C(n, 3)": math.comb(n, 3),
                     "gemischt": round(np.trace(gemischt)), "Summe": n ** 3, "P² − P": de(fehler, ".0e")}
    tabelle = pd.DataFrame(zeilen).T
    tabelle.index.name = "n"
    return tabelle


def mixed_text(n=3):
    """Der gemischte Teil für n = 3: zwei Kopien desselben Raums."""
    gemischt = round(np.trace(projectors(n)[2]))
    return (f"n = {n}: {n ** 3} = {math.comb(n + 2, 3)} + {gemischt // 2} + {gemischt // 2} + {math.comb(n, 3)}. "
            f"Der gemischte Teil besteht aus zwei Kopien eines Raums der Dimension {gemischt // 2}.")
