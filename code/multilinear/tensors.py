"""Notebook multilinear: Tensoren als multilineare Abbildungen und als Zahlenfelder.

Ein Tensor nimmt mehrere Vektoren und ist in jedem linear; seine Komponenten in einer Basis sind ein Zahlenfeld. Das
Modul bildet Tensorprodukte, zählt den Rang (kleinste Zahl von Produkttensoren, die den Tensor ergeben), prüft die
Zerlegung von Strassen für das Produkt zweier 2×2-Matrizen, rechnet Komponenten von Vektoren und Kovektoren in eine
andere Basis um und zerlegt V ⊗ V und V ⊗ V ⊗ V nach Symmetrie. Schritte 1 bis 3. Keine Daten von außen.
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


def product_frame(u, v, namen=("a", "b")):
    """Die Komponenten von u ⊗ v als Tabelle: Zeile i, Spalte j ist u_i · v_j, der Koeffizient von e_i ⊗ e_j."""
    return pd.DataFrame(outer(u, v), index=[f"{n} ⊗" for n in namen[:len(u)]], columns=list(namen[:len(v)]))


def multilinear_facts(n=3, seed=1):
    """Ein zufälliger Tensor mit drei Eingängen: linear in jedem Eingang, n³ Komponenten, Produkttensor als Sonderfall."""
    rng = np.random.default_rng(seed)
    t = rng.normal(size=(n, n, n))
    u, u2, v, w = rng.normal(size=(4, n))
    wert = lambda a, b, c: np.einsum("ijk,i,j,k->", t, a, b, c)
    linear = max(abs(wert(2 * u + 3 * u2, v, w) - 2 * wert(u, v, w) - 3 * wert(u2, v, w)),
                 abs(wert(v, 2 * u + 3 * u2, w) - 2 * wert(v, u, w) - 3 * wert(v, u2, w)),
                 abs(wert(v, w, 2 * u + 3 * u2) - 2 * wert(v, w, u) - 3 * wert(v, w, u2)))
    produkt = outer(u, v, w)
    return pd.Series({
        "Komponenten bei n = 3 für 1, 2, 3, 4 Eingänge": ", ".join(str(n ** k) for k in (1, 2, 3, 4)),
        "T(2u + 3u′, v, w) − 2 T(u, v, w) − 3 T(u′, v, w)": de(linear, ".1e"),
        "Zahlen für einen Produkttensor u ⊗ v ⊗ w": f"{3 * n} statt {n ** 3}",
        "u ⊗ v ⊗ w auf (x, y, z) gegen (u·x)(v·y)(w·z)": de(abs(np.einsum("ijk,i,j,k->", produkt, u2, v, w)
                                                              - (u @ u2) * (v @ v) * (w @ w)), ".1e"),
    }, name="Tensor mit drei Eingängen")


def matrix_rank_terms(m, tol=1e-10):
    """Rang einer Matrix: Zahl der Produkttensoren σ_k · u_k ⊗ v_k in der Singulärwertzerlegung."""
    return int((np.linalg.svd(np.asarray(m, dtype=float), compute_uv=False) > tol).sum())


def matmul_tensor(n=2):
    """Der Tensor des Matrixprodukts C = A·B für n×n-Matrizen: Eintrag 1, wo a_ij · b_jk zu c_ik beiträgt."""
    t = np.zeros((n * n, n * n, n * n), dtype=int)
    for i, j, k in itertools.product(range(n), repeat=3):
        t[i * n + j, j * n + k, i * n + k] = 1
    return t


def strassen_tensor():
    """Summe der sieben Produkttensoren von Strassen."""
    return np.einsum("ra,rb,rc->abc", STRASSEN_A, STRASSEN_B, STRASSEN_C)


def strassen_multiply(a, b, zaehler):
    """Produkt zweier 2^k × 2^k-Matrizen mit sieben Produkten je Stufe; zaehler[0] zählt die Produkte von Zahlen."""
    n = len(a)
    if n == 1:
        zaehler[0] += 1
        return a * b
    h = n // 2
    bloecke_a = [a[:h, :h], a[:h, h:], a[h:, :h], a[h:, h:]]
    bloecke_b = [b[:h, :h], b[:h, h:], b[h:, :h], b[h:, h:]]
    m = [strassen_multiply(sum(c * x for c, x in zip(za, bloecke_a) if c), sum(c * x for c, x in zip(zb, bloecke_b) if c), zaehler)
         for za, zb in zip(STRASSEN_A, STRASSEN_B)]
    c = [sum(STRASSEN_C[r, e] * m[r] for r in range(7) if STRASSEN_C[r, e]) for e in range(4)]
    return np.block([[c[0], c[1]], [c[2], c[3]]])


def rank_frame(u, v, groesse=64, seed=1):
    """Rang als kleinste Zahl von Produkttensoren: Matrizen über die Singulärwerte, das 2×2-Matrixprodukt nach Strassen."""
    rng = np.random.default_rng(seed)
    a, b = rng.integers(-9, 10, size=(2, groesse, groesse))
    zaehler = [0]
    stimmt = np.array_equal(strassen_multiply(a, b, zaehler), a @ b)
    stufen = int(math.log2(groesse))
    zerlegung = np.array_equal(strassen_tensor(), matmul_tensor(2))
    n_lora, r_lora = 4096, 8
    return pd.DataFrame([
        {"Tensor": "u ⊗ v", "Komponenten": "4", "Rang": "1", "Befund": "jede Zeile ist ein Vielfaches von v"},
        {"Tensor": "u ⊗ v + v ⊗ u", "Komponenten": "4", "Rang": str(matrix_rank_terms(outer(u, v) + outer(v, u))), "Befund": "kein Produkt mehr"},
        {"Tensor": f"Summe von {r_lora} Produkten, n = {n_lora} (LoRA)", "Komponenten": tausend(n_lora ** 2), "Rang": str(r_lora),
         "Befund": f"{tausend(2 * n_lora * r_lora)} gespeicherte Zahlen"},
        {"Tensor": "Produkt zweier 2×2-Matrizen", "Komponenten": "64", "Rang": "7",
         "Befund": f"8 Einsen, 7 Produkte genügen: {'stimmt' if zerlegung else 'stimmt nicht'}"},
        {"Tensor": f"Produkt zweier {groesse}×{groesse}-Matrizen", "Komponenten": tausend(groesse ** 6), "Rang": f"≤ {tausend(7 ** stufen)}",
         "Befund": f"{tausend(zaehler[0])} statt {tausend(8 ** stufen)} Produkte, {'richtig' if stimmt else 'falsch'}"},
    ]).set_index("Tensor")


def tausend(n):
    """Ganze Zahl mit Leerzeichen zwischen den Tausendern."""
    return f"{n:,}".replace(",", " ")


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


def invariants_frame(a, seed=2):
    """Was eine Kontraktion ohne Metrik darf: Die Spur einer linearen Abbildung bleibt, die 'Spur' einer Form nicht."""
    rng = np.random.default_rng(seed)
    a = np.asarray(a, float)
    n = len(a)
    m, g = rng.integers(-3, 4, size=(n, n)).astype(float), np.eye(n)
    m_neu, g_neu = np.linalg.solve(a, m @ a), a.T @ g @ a
    return pd.DataFrame({
        "Typ": ["ein Index oben, einer unten", "zwei Indizes unten"],
        "Umrechnung": ["A⁻¹ M A", "Aᵀ g A"],
        "Spur alt": [de(np.trace(m), "g"), de(np.trace(g), "g")],
        "Spur neu": [de(np.trace(m_neu), "g"), de(np.trace(g_neu), "g")],
        "Determinante alt, neu": [f"{de(np.linalg.det(m), '.3g')}, {de(np.linalg.det(m_neu), '.3g')}",
                                  f"{de(np.linalg.det(g), '.3g')}, {de(np.linalg.det(g_neu), '.3g')}"],
    }, index=["lineare Abbildung M", "Skalarprodukt g"])


def descent(h, b, start, a, rate, metrik=False):
    """Ein Schritt Gradientenabstieg für f(x) = ½ xᵀHx − bᵀx, gerechnet in den Koordinaten y mit x = A y,
    Ergebnis wieder in x. Mit metrik=True wird der Gradient erst mit H⁻¹ zum Vektor gemacht (Newton-Schritt)."""
    h, b, start, a = (np.asarray(x, float) for x in (h, b, start, a))
    gradient_x = h @ start - b                     # Kovektor: Komponenten in x
    gradient_y = a.T @ gradient_x                  # derselbe Kovektor in y
    if metrik:
        gradient_y = np.linalg.solve(a.T @ h @ a, gradient_y)      # Vektor: mit der Form H in y umgerechnet
    return a @ (np.linalg.solve(a, start) - rate * gradient_y)


def gradient_facts(h, b, start, a, rate=0.1):
    """Gradientenabstieg hängt von den Koordinaten ab, weil der Gradient ein Kovektor ist; mit einer Metrik nicht."""
    eins = np.eye(len(a))
    ohne = np.linalg.norm(descent(h, b, start, a, rate) - descent(h, b, start, eins, rate))
    mit = np.linalg.norm(descent(h, b, start, a, rate, True) - descent(h, b, start, eins, rate, True))
    punkt = lambda x: "(" + ", ".join(de(c, ".3f") for c in x) + ")"
    return pd.Series({
        "Schritt in den Koordinaten x": punkt(descent(h, b, start, eins, rate)),
        "derselbe Schritt in y gerechnet (x = A y)": punkt(descent(h, b, start, a, rate)),
        "Abstand der beiden Ergebnisse": de(ohne, ".3f"),
        "Abstand, wenn eine Metrik den Gradienten umrechnet": de(mit, ".1e"),
    }, name=f"ein Schritt, Lernrate {de(rate, 'g')}")


# ----- Schritt 3: Symmetrie -----
def split(t):
    """Symmetrischer und antisymmetrischer Teil eines Tensors mit zwei Indizes."""
    t = np.asarray(t, float)
    return (t + t.T) / 2, (t - t.T) / 2


def split_facts(u, v):
    """u ⊗ v = symmetrischer + antisymmetrischer Teil; im Raum trägt der antisymmetrische das Kreuzprodukt."""
    t = outer(u, v).astype(float)
    s, a = split(t)
    n = len(u)
    spur = np.trace(t)
    zeile = lambda x: "(" + ", ".join(de(c, "g") for c in x) + ")"
    return pd.Series({
        "Komponenten von u ⊗ v": n * n,
        "symmetrischer Teil, unabhängige Zahlen": n * (n + 1) // 2,
        "antisymmetrischer Teil, unabhängige Zahlen": n * (n - 1) // 2,
        "antisymmetrischer Teil: (A₂₃, A₃₁, A₁₂) · 2": zeile(2 * np.array([a[1, 2], a[2, 0], a[0, 1]])),
        "Kreuzprodukt u × v": zeile(np.cross(u, v)),
        "Spur von u ⊗ v und Skalarprodukt u · v": f"{de(spur, 'g')} und {de(np.dot(u, v), 'g')}",
        "mit Metrik: Spur + spurfrei + antisymmetrisch": f"1 + {n * (n + 1) // 2 - 1} + {n * (n - 1) // 2} = {n * n}",
    }, name=f"u = {tuple(u)}, v = {tuple(v)}")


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
