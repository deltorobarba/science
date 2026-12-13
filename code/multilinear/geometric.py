"""Notebook multilinear: Geometric Algebra. Das geometrische Produkt zweier Vektoren ist uv = u·v + u∧v.

Gerechnet wird in der Clifford-Algebra aus quotients.py mit einer Basis aus zueinander senkrechten Vektoren (Relationen
e_i e_i = ±1, e_j e_i = −e_i e_j). Das Modul trennt ein Produkt nach Graden, teilt durch Vektoren, vergleicht kleine
Clifford-Algebren mit komplexen Zahlen, Quaternionen und Pauli-Matrizen, spiegelt und dreht mit dem Sandwich-Produkt
und zerlegt eine orthogonale Matrix in Spiegelungen. Schritte 10 und 11. Keine Daten von außen.
"""
import itertools
import math

import numpy as np
import pandas as pd

import quotients
from quotients import de

PAULI = [np.array([[0, 1], [1, 0]], dtype=complex), np.array([[0, -1j], [1j, 0]]), np.array([[1, 0], [0, -1]], dtype=complex)]


def _rund(element, stellen=10):
    """Koeffizienten runden, ganze Zahlen als ganze Zahlen (für die Ausgabe)."""
    def f(c):
        c = round(float(c), stellen)
        return int(c) if c == int(c) else c
    return element.abbilden(f)


def algebra(signatur):
    """Clifford-Algebra zu einer Liste von Quadraten der Basisvektoren, z. B. [1, 1, 1] oder [1, −1, −1, −1]."""
    return quotients.clifford(list(signatur))


def reverse(x):
    """Umkehrung: die Faktoren jedes Monoms in umgekehrter Reihenfolge. Ein Monom vom Grad k bekommt das Vorzeichen (−1)^(k(k−1)/2)."""
    return x.alg.element({w: c * (-1) ** (len(w) * (len(w) - 1) // 2) for w, c in x.teile.items()})


def inverse(x):
    """Inverses eines Vektors oder eines Produkts von Vektoren: x̃ / (x x̃), wenn x x̃ eine Zahl ist."""
    norm = x * reverse(x)
    if norm.grade() != [0]:
        raise ValueError("x·x̃ ist keine Zahl: kein Produkt von Vektoren")
    return reverse(x) / norm.skalar()


def vector_components(x):
    return np.array([x.teile.get((i,), 0) for i in range(x.alg.n)], dtype=float)


def sandwich_matrix(versor):
    """Matrix der Abbildung x → ± V x V⁻¹ auf Vektoren (Minus bei einer ungeraden Zahl von Spiegelungen)."""
    alg = versor.alg
    zeichen = -1 if versor.grade()[0] % 2 else 1
    invers = inverse(versor)
    return np.array([vector_components(zeichen * versor * alg.e(i) * invers) for i in range(alg.n)]).T


# ----- Schritt 10 -----
def _quadrate(alg):
    """Quadrate aller Basiselemente: Zahl der +1 und der −1."""
    plus = minus = 0
    for k in range(alg.n + 1):
        for w in alg.basis(k):
            q = (alg.e(*w) * alg.e(*w)).skalar()
            plus, minus = plus + (q == 1), minus + (q == -1)
    return plus, minus


def _quaternionen(alg, i, j, k):
    eins = alg.eins()
    return all([i * i == -eins, j * j == -eins, k * k == -eins, i * j == k, j * k == i, k * i == j, i * j * k == -eins])


def pauli_check():
    """Vergleicht alle 64 Produkte der Basiselemente von Cl(3) mit den Produkten der Pauli-Matrizen."""
    alg = algebra([1, 1, 1])

    def matrix(element):
        m = np.zeros((2, 2), dtype=complex)
        for w, c in element.teile.items():
            teil = np.eye(2, dtype=complex)
            for i in w:
                teil = teil @ PAULI[i]
            m += c * teil
        return m
    woerter = [w for k in range(4) for w in alg.basis(k)]
    gleich = sum(np.allclose(matrix(alg.e(*a) * alg.e(*b)), matrix(alg.e(*a)) @ matrix(alg.e(*b))) for a in woerter for b in woerter)
    bilder = np.array([np.concatenate([matrix(alg.e(*w)).real.ravel(), matrix(alg.e(*w)).imag.ravel()]) for w in woerter])
    return gleich, len(woerter) ** 2, np.linalg.matrix_rank(bilder), matrix(alg.e(0, 1, 2))


def signature_frame():
    """Kleine Clifford-Algebren und was sie sind: Vorzeichen der Quadrate, bekannte Zahlbereiche als Probe."""
    c01, c02, c20, c30, c13 = algebra([-1]), algebra([-1, -1]), algebra([1, 1]), algebra([1, 1, 1]), algebra([1, -1, -1, -1])
    komplex = c01.e(0) * c01.e(0) == -c01.eins()
    quat = _quaternionen(c02, c02.e(0), c02.e(1), c02.e(0, 1))
    eben = c20.e(0, 1) * c20.e(0, 1) == -c20.eins()
    gerade = _quaternionen(c30, c30.e(2, 1), c30.e(0, 2), c30.e(1, 0))
    gleich, alle, rang, pseudo = pauli_check()
    i_zentral = all(c30.e(0, 1, 2) * c30.e(i) == c30.e(i) * c30.e(0, 1, 2) for i in range(3))
    zeilen = [
        ("Cl(0, 1)", c01, "komplexe Zahlen", f"e₁² = −1: {'ja' if komplex else 'nein'}"),
        ("Cl(0, 2)", c02, "Quaternionen", f"i = e₁, j = e₂, k = e₁e₂ mit ij = k, ijk = −1: {'ja' if quat else 'nein'}"),
        ("Cl(2, 0)", c20, "reelle 2×2-Matrizen", f"(e₁e₂)² = −1: {'ja' if eben else 'nein'}"),
        ("Cl(3, 0)", c30, "Pauli-Matrizen", f"{gleich} von {alle} Produkten wie σ, Rang {rang}"),
        ("Cl(1, 3)", c13, "Raumzeit-Algebra (Dirac-Matrizen)", "siehe Schritt 12"),
    ]
    tabelle = pd.DataFrame([{"Algebra": name, "Dimension": 2 ** alg.n, "Quadrate +1": _quadrate(alg)[0], "Quadrate −1": _quadrate(alg)[1],
                             "bekannt als": bekannt, "Probe": probe} for name, alg, bekannt, probe in zeilen]).set_index("Algebra")
    text = (f"Cl(3, 0): In der Darstellung durch Pauli-Matrizen ist e₁e₂e₃ die Matrix {de(pseudo[0, 0].imag, 'g')}·i·1; es vertauscht mit allen "
            f"Vektoren: {'ja' if i_zentral else 'nein'}. Die imaginäre Einheit i der Quantenmechanik entspricht hier dem Volumenelement. "
            f"Die drei Bivektoren e₃e₂, e₁e₃, e₂e₁ erfüllen die Relationen der Quaternionen i, j, k (ij = k, ijk = −1): {'ja' if gerade else 'nein'}.")
    return tabelle, text


def table(signatur=(1, 1, 1)):
    """Multiplikationstafel der Basiselemente: Vorzeichen und Ergebnis."""
    alg = algebra(signatur)
    woerter = [w for k in range(alg.n + 1) for w in alg.basis(k)]
    zeichen = np.zeros((len(woerter), len(woerter)), dtype=int)
    texte = [["" for _ in woerter] for _ in woerter]
    for (i, a), (j, b) in itertools.product(enumerate(woerter), repeat=2):
        (wort, c), = (alg.e(*a) * alg.e(*b)).teile.items()
        zeichen[i, j], texte[i][j] = c, ("−" if c < 0 else "") + alg.wort(wort)
    return [alg.wort(w) for w in woerter], zeichen, texte


# ----- Schritt 11 -----
def rodrigues(achse, winkel):
    """Drehmatrix im Raum um eine Achse (Winkel in Radiant), zum Vergleich."""
    n = np.asarray(achse, float) / np.linalg.norm(achse)
    k = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
    return np.eye(3) + math.sin(winkel) * k + (1 - math.cos(winkel)) * k @ k


def rotor(n1, n2):
    """Rotor aus zwei Spiegelungen, erst an n1, dann an n2: R = n2 n1. Dreht um das Doppelte des Winkels dazwischen."""
    n1, n2 = np.asarray(n1, float) / np.linalg.norm(n1), np.asarray(n2, float) / np.linalg.norm(n2)
    alg = algebra([1] * len(n1))
    return alg.vektor(n2) * alg.vektor(n1)


def reflections(m, tol=1e-12):
    """Zerlegt eine orthogonale Matrix in höchstens n Spiegelungen (Cartan-Dieudonné, wie Householder-QR):
    gibt die Einheitsvektoren n_1, …, n_k mit M = H(n_1) · … · H(n_k)."""
    m = np.asarray(m, float).copy()
    n, normalen = len(m), []
    for i in range(n):
        differenz = m[:, i] - np.eye(n)[:, i]
        if np.linalg.norm(differenz) < tol:
            continue
        normale = differenz / np.linalg.norm(differenz)
        m = (np.eye(n) - 2 * np.outer(normale, normale)) @ m
        normalen.append(normale)
    return normalen


def reflection_frame(dimensionen, seed=7):
    """Jede orthogonale Matrix ist ein Produkt von höchstens n Spiegelungen; als Produkt von Vektoren ein Versor."""
    rng = np.random.default_rng(seed)
    zeilen = {}
    for n in dimensionen:
        for art in ("Drehung", "mit Spiegelung"):
            q, _ = np.linalg.qr(rng.normal(size=(n, n)))
            if (np.linalg.det(q) < 0) != (art == "mit Spiegelung"):
                q[:, 0] = -q[:, 0]
            normalen = reflections(q)
            alg = algebra([1] * n)
            versor = alg.eins()
            for normale in normalen:
                versor = versor * alg.vektor(normale)
            zeilen[f"n = {n}, {art}"] = {"det": de(np.linalg.det(q), ".0f"), "Spiegelungen": len(normalen),
                                         "Grade im Produkt der Normalen": ", ".join(str(g) for g in _rund(versor, 9).grade()),
                                         "Versor gegen Matrix": de(np.abs(sandwich_matrix(versor) - q).max(), ".0e")}
    return pd.DataFrame(zeilen).T
