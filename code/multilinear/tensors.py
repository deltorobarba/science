"""Notebook multilinear: Tensoren als multilineare Abbildungen und als Zahlenfelder.

Ein Tensor nimmt mehrere Vektoren und ist in jedem linear; seine Komponenten in einer Basis sind ein Zahlenfeld. Das
Modul bildet Tensorprodukte, enthält Gatter als Tensoren und die Bra-Ket-Rechnung, berechnet die Kosten eines Index, den
mehrere Eingänge an Orten der Ebene teilen (Schnittränge, halber Umfang, mittlerer Schatten),
rechnet Komponenten von Vektoren und Kovektoren in eine andere Basis um, macht aus dem Differential mit der Metrik den
Gradienten und zerlegt V ⊗ V und V ⊗ V ⊗ V nach Symmetrie. Schritte 1, 2, 3, 8 und 13. Keine Daten von außen.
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


# ----- Schritt 8: Symmetrie -----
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


# ----- Schritt 13: Arithmetic Tensor Geometry, geteilte Indizes in der Ebene -----
def diagonal(eingaenge, d=2):
    """Diagonaltensor Σⱼ eⱼ ⊗ … ⊗ eⱼ: ein Index mit d Werten, den alle Eingänge teilen. Zwei Eingänge geben die
    Einheitsmatrix (ein Draht), drei den GHZ-Tensor."""
    t = np.zeros((d,) * eingaenge, dtype=int)
    t[(np.arange(d),) * eingaenge] = 1
    return t


def cut_ranks(t):
    """Rang von t über jeden Schnitt: Die Eingänge werden in zwei Gruppen geteilt, jede Gruppe zu einem Index
    zusammengefasst, und die entstehende Matrix hat einen Rang. Schlüssel ist die linke Gruppe."""
    n, raenge = t.ndim, {}
    for k in range(1, n // 2 + 1):
        for links in itertools.combinations(range(n), k):
            if 2 * k == n and 0 not in links:              # jede Zerlegung nur einmal
                continue
            rechts = tuple(i for i in range(n) if i not in links)
            matrix = np.transpose(t, links + rechts).reshape(int(np.prod([t.shape[i] for i in links])), -1)
            raenge[links] = int(np.linalg.matrix_rank(matrix))
    return raenge


def half_perimeter(orte):
    """Halber Umfang der konvexen Hülle von zwei oder drei Punkten; für zwei Punkte ist das ihr Abstand."""
    orte = np.asarray(orte, float)
    if len(orte) not in (2, 3):
        raise ValueError("nur für zwei oder drei Punkte")
    return sum(np.linalg.norm(p - q) for p, q in itertools.combinations(orte, 2)) / (len(orte) - 1)


def shadow(orte, winkel):
    """Länge des Schattens der Punkte auf einer Geraden mit dem gegebenen Winkel (Bogenmaß). So viele parallele
    Schnitte je Längeneinheit trennen die Punkte in dieser Richtung."""
    richtung = np.stack([np.cos(winkel), np.sin(winkel)], axis=-1)
    werte = richtung @ np.asarray(orte, float).T
    return werte.max(axis=-1) - werte.min(axis=-1)


def index_cost(orte, d=2, stufen=3600):
    """Kosten eines geteilten Index mit d Werten: mittlerer Schatten über alle Richtungen mal π/2, mal log₂ d Bit.
    Für konvexe Figuren ist das nach Cauchy der halbe Umfang."""
    winkel = np.linspace(0, np.pi, stufen, endpoint=False)
    return float(np.pi / 2 * shadow(orte, winkel).mean() * math.log2(d))


def sharing_frame(beispiele, d=2):
    """Je Beispiel (Name → Orte der Eingänge): Form des Diagonaltensors, Rang über jeden Schnitt, halber Umfang und die
    Kosten aus dem mittleren Schatten."""
    zeilen = []
    for name, orte in beispiele.items():
        t = diagonal(len(orte), d)
        zeilen.append({"geteilter Index": name, "Eingänge": len(orte), "Form": " × ".join(map(str, t.shape)),
                       "Rang je Schnitt": ", ".join(map(str, cut_ranks(t).values())),
                       "halber Umfang": de(half_perimeter(orte), ".3f"),
                       "mittlerer Schatten · π/2": de(index_cost(orte, d), ".3f")})
    return pd.DataFrame(zeilen).set_index("geteilter Index")
