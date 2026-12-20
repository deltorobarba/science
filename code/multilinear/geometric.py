"""Notebook multilinear: Clifford-Algebra und Geometric Algebra. Das Produkt zweier Vektoren ist uv = g(u, v) + u∧v.

Gerechnet wird in der Clifford-Algebra aus quotients.py mit einer Basis aus zueinander senkrechten Vektoren (Relationen
e_i e_i = ±1, e_j e_i = −e_i e_j). Das Modul vergleicht kleine Clifford-Algebren mit komplexen Zahlen, Quaternionen und
Pauli-Matrizen, bestimmt den Typ von Cl(p, q) als Matrixalgebra, stellt die Multiplikationstafel der Basiselemente auf
und kehrt die Reihenfolge der Faktoren um (reverse, für den Boost in spacetime.py). Schritte 14 und 15. Keine Daten
von außen.
"""
import itertools
import math

import numpy as np
import pandas as pd

import quotients
from quotients import de

PAULI = [np.array([[0, 1], [1, 0]], dtype=complex), np.array([[0, -1j], [1j, 0]]), np.array([[1, 0], [0, -1]], dtype=complex)]


def algebra(signatur):
    """Clifford-Algebra zu einer Liste von Quadraten der Basisvektoren, z. B. [1, 1, 1] oder [1, −1, −1, −1]."""
    return quotients.clifford(list(signatur))


def reverse(x):
    """Umkehrung: die Faktoren jedes Monoms in umgekehrter Reihenfolge. Ein Monom vom Grad k bekommt das Vorzeichen (−1)^(k(k−1)/2)."""
    return x.alg.element({w: c * (-1) ** (len(w) * (len(w) - 1) // 2) for w, c in x.teile.items()})


# ----- Schritt 14: Clifford-Algebren nach Signatur -----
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


TYPEN = ["ℝ", "²ℝ", "ℝ", "ℂ", "ℍ", "²ℍ", "ℍ", "ℂ"]              # Typ von Cl(p, q) nach (p − q) mod 8


def classify(p, q):
    """Typ von Cl(p, q) als Matrixalgebra, aus der Algebra selbst bestimmt. Die Quadrate der Basiselemente sind die
    Signatur der Spurform: mehr +1 als −1 heißt reell, mehr −1 quaternionisch, gleich viele komplex. Zwei Kopien (²)
    entstehen, wenn der Pseudoskalar mit allen Vektoren vertauscht und das Quadrat +1 hat.
    Rückgabe: (Körper mit Marke, etwa 'ℂ' oder '²ℝ', Größe N der Matrizen, Quadrat des Pseudoskalars)."""
    n = p + q
    alg = algebra([1] * p + [-1] * q)
    plus, minus = _quadrate(alg)
    pseudo = alg.e(*range(n))
    quadrat = (pseudo * pseudo).skalar()
    zentral = all(pseudo * alg.e(i) == alg.e(i) * pseudo for i in range(n))
    doppelt = n > 0 and zentral and quadrat == 1
    koerper = "ℝ" if plus > minus else "ℍ" if plus < minus else "ℂ"
    groesse = math.isqrt(2 ** n // (2 if doppelt else 1) // {"ℝ": 1, "ℂ": 2, "ℍ": 4}[koerper])
    return ("²" if doppelt else "") + koerper, groesse, quadrat


def type_text(p, q):
    """Der Typ als Text: 'ℂ', 'ℝ(2)', '²ℍ(2)'."""
    koerper, groesse, _ = classify(p, q)
    return koerper + (f"({groesse})" if groesse > 1 else "")


def periodicity_check(groesse=4):
    """Stimmt der berechnete Typ für alle p, q bis groesse mit der Regel 'nur (p − q) mod 8 zählt' überein?"""
    return all(classify(p, q)[0] == TYPEN[(p - q) % 8] for p in range(groesse + 1) for q in range(groesse + 1))


def product_rows(u, v, signaturen=((1, 1), (1, -1), (-1, -1))):
    """Das Clifford-Produkt u·v zweier Vektoren der Ebene in mehreren Signaturen: Name, Quadrate, g(u, v), u·v, (ab)²."""
    zeilen = []
    for sig in signaturen:
        alg = quotients.clifford(list(sig), ("a", "b"))
        x, y, ab = alg.vektor(u), alg.vektor(v), alg.e(0, 1)
        zeilen.append({"name": f"Cl({sum(s > 0 for s in sig)}, {sum(s < 0 for s in sig)})", "quadrate": sig,
                       "form": ((x * y + y * x) / 2).skalar(), "produkt": str(x * y), "flaeche": (ab * ab).skalar()})
    return zeilen


def signature_frame():
    """Clifford-Algebren kleiner Dimension und was sie sind: Vorzeichen der Quadrate, Typ als Matrixalgebra, der
    bekannte Name und eine Probe. Der Text nennt die Proben zu Cl(3, 0) und zur Periode 8."""
    c01, c02, c20, c30 = algebra([-1]), algebra([-1, -1]), algebra([1, 1]), algebra([1, 1, 1])
    c13, c31, c41 = algebra([1, -1, -1, -1]), algebra([1, 1, 1, -1]), algebra([1, 1, 1, 1, -1])
    komplex = c01.e(0) * c01.e(0) == -c01.eins()
    quat = _quaternionen(c02, c02.e(0), c02.e(1), c02.e(0, 1))
    eben = c20.e(0, 1) * c20.e(0, 1) == -c20.eins()
    gerade = _quaternionen(c30, c30.e(2, 1), c30.e(0, 2), c30.e(1, 0))
    gleich, alle, rang, pseudo = pauli_check()
    i_zentral = all(c30.e(0, 1, 2) * c30.e(i) == c30.e(i) * c30.e(0, 1, 2) for i in range(3))
    i13, i41 = c13.e(0, 1, 2, 3), c41.e(0, 1, 2, 3, 4)
    raumzeit = i13 * i13 == -c13.eins() and all(i13 * c13.e(i) == -(c13.e(i) * i13) for i in range(4))
    konform = i41 * i41 == -c41.eins() and all(i41 * c41.e(i) == c41.e(i) * i41 for i in range(5))
    zeilen = [
        ((0, 1), c01, "komplexe Zahlen", f"e₁² = −1: {'ja' if komplex else 'nein'}"),
        ((0, 2), c02, "Quaternionen", f"i = e₁, j = e₂, k = e₁e₂ mit ij = k, ijk = −1: {'ja' if quat else 'nein'}"),
        ((2, 0), c20, "Geometric Algebra der Ebene", f"(e₁e₂)² = −1: {'ja' if eben else 'nein'}"),
        ((3, 0), c30, "Geometric Algebra des Raums, Pauli-Matrizen", f"{gleich} von {alle} Produkten wie σ, Rang {rang}"),
        ((1, 3), c13, "Spacetime Algebra, Dirac-Matrizen", f"I² = −1, I·v = −v·I: {'ja' if raumzeit else 'nein'}"),
        ((3, 1), c31, "Raumzeit mit Vorzeichen −, +, +, +", "anderer Typ als Cl(1, 3)"),
        ((4, 1), c41, "konforme Geometric Algebra", f"I² = −1, I·v = v·I: {'ja' if konform else 'nein'}"),
    ]
    tabelle = pd.DataFrame([{"Algebra": f"Cl({p}, {q})", "Dimension": 2 ** alg.n, "Quadrate +1": _quadrate(alg)[0],
                             "Quadrate −1": _quadrate(alg)[1], "Typ": type_text(p, q), "bekannt als": bekannt, "Probe": probe}
                            for (p, q), alg, bekannt, probe in zeilen]).set_index("Algebra")
    text = (f"Cl(3, 0): In der Darstellung durch Pauli-Matrizen ist e₁e₂e₃ die Matrix {de(pseudo[0, 0].imag, 'g')}·i·1; es vertauscht mit allen "
            f"Vektoren: {'ja' if i_zentral else 'nein'}. Die imaginäre Einheit i der Quantenmechanik entspricht hier dem Volumenelement. "
            f"Die drei Bivektoren e₃e₂, e₁e₃, e₂e₁ erfüllen die Relationen der Quaternionen i, j, k (ij = k, ijk = −1): {'ja' if gerade else 'nein'}.\n"
            f"Typ: ℝ(2) sind die reellen 2×2-Matrizen, ² heißt zwei Kopien. Für alle p, q bis 4 hängt der berechnete Typ nur von "
            f"(p − q) mod 8 ab: {'ja' if periodicity_check() else 'nein'}.")
    return tabelle, text


# ----- Schritt 15: Multiplikationstafel -----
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
