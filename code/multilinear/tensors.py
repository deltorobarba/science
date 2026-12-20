"""Notebook multilinear: Tensoren als multilineare Abbildungen und als Zahlenfelder.

Ein Tensor nimmt mehrere Vektoren und ist in jedem linear; seine Komponenten in einer Basis sind ein Zahlenfeld. Das
Modul bildet Tensorprodukte,
rechnet Komponenten von Vektoren, Kovektoren, linearen Abbildungen und Bilinearformen in eine andere Basis um, macht aus
dem Differential mit der Metrik den
Gradienten und zerlegt V ⊗ V und V ⊗ V ⊗ V nach Symmetrie. Schritte 2, 3, 7 und 8. Keine Daten von außen.
"""
import itertools
import math

import numpy as np
import pandas as pd

from quotients import de

# ----- Schritt 8: Tensorprodukt und Rang -----
def outer(*vektoren):
    """Tensorprodukt von Vektoren: das Feld aller Produkte ihrer Komponenten."""
    ergebnis = np.asarray(vektoren[0])
    for v in vektoren[1:]:
        ergebnis = np.multiply.outer(ergebnis, np.asarray(v))
    return ergebnis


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


def basis_change(v, alpha, a, m, g=((1, 0), (0, 1))):
    """Alles, was sich bei einem Basiswechsel umrechnet. f = A hat die neuen Basisvektoren als Spalten (forward),
    b = A⁻¹ die neue Dualbasis als Zeilen (backward). Komponenten in der neuen Basis: Vektor b·v, Kovektor α·f, lineare
    Abbildung b·m·f, Bilinearform fᵀ·g·f. Dazu je in alter und neuer Basis, was gleich bleibt (Paarung α(v), Spur von
    m, g(v, v)), und die Summe der Diagonale von g, die nicht gleich bleibt."""
    v, alpha, f, m, g = (np.asarray(x, float) for x in (v, alpha, a, m, g))
    b = np.linalg.inv(f)
    neu = dict(v=b @ v, alpha=alpha @ f, m=b @ m @ f, g=f.T @ g @ f)
    return dict(f=f, b=b, v=v, alpha=alpha, m=m, g=g, neu=neu,
                paarung=(alpha @ v, neu["alpha"] @ neu["v"]), spur=(np.trace(m), np.trace(neu["m"])),
                quadrat=(v @ g @ v, neu["v"] @ neu["g"] @ neu["v"]), diagonale=(np.trace(g), np.trace(neu["g"])))


def descent(h, b, start, a, rate, metrik=False):
    """Ein Schritt Gradientenabstieg für f(x) = ½ xᵀHx − bᵀx, gerechnet in den Koordinaten y mit x = A y,
    Ergebnis wieder in x. Mit metrik=True wird das Differential df erst mit H⁻¹ zum Gradienten, einem Vektor (Newton-Schritt)."""
    h, b, start, a = (np.asarray(x, float) for x in (h, b, start, a))
    df = h @ start - b                             # Differential: ein Kovektor, Komponenten in x
    schritt = a.T @ df                             # derselbe Kovektor in y
    if metrik:
        schritt = np.linalg.solve(a.T @ h @ a, schritt)            # Gradient: mit der Metrik H in y zum Vektor gemacht
    return a @ (np.linalg.solve(a, start) - rate * schritt)


# ----- Schritt 3: Differential und Gradient -----
def gradient(alpha, a):
    """Differential und Gradient der linearen Funktion f(x) = α(x) in der Basis aus den Spalten von A: die Komponenten
    Aᵀα von df (die partiellen Ableitungen), die Metrik g = AᵀA (das Skalarprodukt in dieser Basis), der Gradient g⁻¹ df
    (ein Vektor) und der Anstieg von f je Schritt der Länge 1 längs des Gradienten und längs der partiellen Ableitungen."""
    alpha, a = np.asarray(alpha, float), np.asarray(a, float)
    df, g = a.T @ alpha, a.T @ a
    grad = np.linalg.solve(g, df)
    laenge = lambda v: math.sqrt(v @ g @ v)        # Länge eines Vektors, gemessen mit der Metrik
    return df, g, grad, df @ grad / laenge(grad), df @ df / laenge(df)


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
