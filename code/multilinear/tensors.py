"""Notebook multilinear: Tensoren als multilineare Abbildungen und als Zahlenfelder.

Ein Tensor nimmt mehrere Vektoren und ist in jedem linear; seine Komponenten in einer Basis sind ein Zahlenfeld. Das
Modul bildet Tensorprodukte, enthält die Zerlegung von Strassen für das Produkt zweier 2×2-Matrizen, rechnet Komponenten von Vektoren und Kovektoren in eine
andere Basis um und zerlegt V ⊗ V und V ⊗ V ⊗ V nach Symmetrie. Schritte 1, 2 und 7. Keine Daten von außen.
"""
import itertools
import math

import numpy as np
import pandas as pd

from quotients import de

# ----- Schritt 1: Tensorprodukt und Rang -----
STRASSEN_A = np.array([[1, 0, 0, 1], [0, 0, 1, 1], [1, 0, 0, 0], [0, 0, 0, 1], [1, 1, 0, 0], [-1, 0, 1, 0], [0, 1, 0, -1]])
STRASSEN_B = np.array([[1, 0, 0, 1], [1, 0, 0, 0], [0, 1, 0, -1], [-1, 0, 1, 0], [0, 0, 0, 1], [1, 1, 0, 0], [0, 0, 1, 1]])
STRASSEN_C = np.array([[1, 0, 0, 1], [0, 0, 1, -1], [0, 1, 0, 1], [1, 0, 1, 0], [-1, 1, 0, 0], [0, 0, 0, 1], [1, 0, 0, 0]])
EINTRAEGE = ["11", "12", "21", "22"]


def outer(*vektoren):
    """Tensorprodukt von Vektoren: das Feld aller Produkte ihrer Komponenten."""
    ergebnis = np.asarray(vektoren[0])
    for v in vektoren[1:]:
        ergebnis = np.multiply.outer(ergebnis, np.asarray(v))
    return ergebnis


def exponent_text():
    return (f"Sieben statt acht Produkte auf jeder Stufe: Aufwand n^{de(math.log2(7), '.3f')} statt n³ "
            f"(log₂ 7 = {de(math.log2(7), '.3f')}).")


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
    Ergebnis wieder in x. Mit metrik=True wird der Gradient erst mit H⁻¹ zum Vektor gemacht (Newton-Schritt)."""
    h, b, start, a = (np.asarray(x, float) for x in (h, b, start, a))
    gradient_x = h @ start - b                     # Kovektor: Komponenten in x
    gradient_y = a.T @ gradient_x                  # derselbe Kovektor in y
    if metrik:
        gradient_y = np.linalg.solve(a.T @ h @ a, gradient_y)      # Vektor: mit der Form H in y umgerechnet
    return a @ (np.linalg.solve(a, start) - rate * gradient_y)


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
