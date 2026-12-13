"""Notebook multilinear: äußere Algebra. Das Keilprodukt u ∧ v ist die Fläche, die u und v aufspannen, mit Richtung.

Gerechnet wird in der Algebra aus quotients.py mit der Relation v·v = 0. Das Modul liest Flächen und Volumen aus dem
Keilprodukt ab, prüft, ob ein Bivektor eine einzelne Fläche ist, überträgt eine lineare Abbildung auf Flächen (Matrix
der Minoren), prüft, welche Produkte mit welchen Abbildungen verträglich sind, und vergleicht Determinante und Permanente.
Schritte 6 und 8. Keine Daten von außen.
"""
import itertools
import math

import numpy as np
import pandas as pd

import quotients
from quotients import de


def _zeile(x, fmt="g"):
    return "(" + ", ".join(de(c, fmt) for c in x) + ")"


def wedge(*vektoren):
    """Keilprodukt von Vektoren als Element der äußeren Algebra."""
    alg = quotients.exterior(len(vektoren[0]))
    ergebnis = alg.eins()
    for v in vektoren:
        ergebnis = ergebnis * alg.vektor(v)
    return ergebnis


def components(element, grad):
    """Koeffizienten eines Elements vom Grad grad in der Basis der aufsteigend sortierten Monome."""
    return np.array([element.teile.get(w, 0) for w in element.alg.basis(grad)], dtype=float)


def minors(vektoren):
    """Alle größtmöglichen Unterdeterminanten der Matrix mit diesen Vektoren als Spalten (Plücker-Koordinaten)."""
    m = np.array(vektoren, dtype=float).T
    k = m.shape[1]
    return np.array([np.linalg.det(m[list(zeilen)]) for zeilen in itertools.combinations(range(m.shape[0]), k)])


# ----- Schritt 8 -----
def wedge_frame(u, v, w):
    """Das Keilprodukt an Beispielen, eine Zeile je Aussage: Fläche, Drehsinn, derselbe Bivektor aus anderen Vektoren,
    Volumen, ein Bivektor im ℝ⁴, der keine einzelne Fläche ist, und die Dimensionen je Grad."""
    u, v, w = (np.asarray(x) for x in (u, v, w))
    uv, e = wedge(u, v), quotients.exterior(4).e
    anderes_paar = [wedge(a, b).abbilden(_ganz) for a, b in ((u + v, v), (2 * u, v / 2))]
    gleich = all(x == uv for x in anderes_paar)
    b = e(0, 1) + e(2, 3)
    dimensionen = [len(quotients.exterior(4).basis(k)) for k in range(5)]
    zeilen = {
        "u ∧ v": (str(uv), f"Fläche; Unterdeterminanten {_zeile(minors([u, v]))}"),
        "Länge von u ∧ v": (de(np.linalg.norm(components(uv, 2)), ".3f"), "Inhalt des Parallelogramms aus u und v"),
        "v ∧ u": (str(wedge(v, u)), "Drehsinn umgekehrt"),
        "(u + v) ∧ v und 2u ∧ v/2": (str(anderes_paar[0]), "geschert, gestreckt: derselbe Bivektor" if gleich else "verschieden"),
        "u ∧ v ∧ (2u − 3v)": (str(wedge(u, v, 2 * u - 3 * v)), "alle drei in einer Ebene: kein Volumen"),
        "u ∧ v ∧ w": (str(wedge(u, v, w)), f"Volumen = Determinante {de(np.linalg.det(np.array([u, v, w]).T), 'g')}"),
        "B ∧ B für B = e₁∧e₂ + e₃∧e₄": (str(b * b), "nicht 0: B ist keine einzelne Fläche"),
        "Dimension von Λᵏ, n = 4": (", ".join(map(str, dimensionen)), f"Grad 0 bis 4, zusammen 2ⁿ = {sum(dimensionen)}"),
    }
    return pd.DataFrame(zeilen, index=["Ergebnis", "Bedeutung"]).T


def _ganz(c):
    return int(round(c)) if abs(c - round(c)) < 1e-12 else c


def permutation_terms(m):
    """Die n! Produkte einer n×n-Matrix: je Permutation die Spalte zu jeder Zeile, das Vorzeichen und das Produkt der Einträge."""
    m = np.asarray(m, float)
    n = len(m)
    terme = []
    for p in itertools.permutations(range(n)):
        vorzeichen = (-1) ** sum(p[i] > p[j] for i in range(n) for j in range(i + 1, n))
        terme.append((p, vorzeichen, float(np.prod([m[i, p[i]] for i in range(n)]))))
    return sorted(terme, key=lambda t: -t[1])


def permanent(m):
    """Permanente: die Summe aller n! Produkte ohne Vorzeichen."""
    return sum(wert for _, _, wert in permutation_terms(m))


def top_coefficients(*vektoren):
    """Koeffizient von e₁e₂…eₙ im Produkt der n Vektoren, in der äußeren und in der symmetrischen Algebra."""
    n, ergebnis = len(vektoren), []
    for alg in (quotients.exterior(n), quotients.symmetric(n)):
        produkt = alg.eins()
        for v in vektoren:
            produkt = produkt * alg.vektor([_ganz(float(c)) for c in v])
        ergebnis.append(produkt.teile.get(tuple(range(n)), 0))
    return ergebnis


def determinant_text(*vektoren):
    aussen, symmetrisch = top_coefficients(*vektoren)
    return (f"Koeffizient von e₁e₂e₃ in u·v·w: äußere Algebra {de(aussen, 'g')} (Determinante {de(np.linalg.det(np.array(vektoren, float)), 'g')}), "
            f"symmetrische Algebra {de(symmetrisch, 'g')} (Permanente {de(permanent(vektoren), 'g')}).")


def beam_splitter():
    """Zwei Teilchen treffen auf einen Strahlteiler 50:50, je eines an jedem Eingang. Wahrscheinlichkeit, dass an jedem
    Ausgang eines ankommt: |det U|² für Fermionen, |perm U|² für Bosonen, sonst die Summe der beiden Wege."""
    u = np.array([[1.0, 1.0], [1.0, -1.0]]) / np.sqrt(2)
    wege = [wert for _, _, wert in permutation_terms(u)]
    return {"Fermionen\n|det U|²": np.linalg.det(u) ** 2, "unterscheidbar\nSumme der Wege": sum(w ** 2 for w in wege), "Bosonen\n|perm U|²": permanent(u) ** 2}


# ----- Schritt 6 -----
def compound(a, k):
    """Λ^k(A): die Matrix aller k×k-Unterdeterminanten von A, Zeilen und Spalten nach aufsteigenden Indexmengen."""
    a = np.asarray(a, dtype=float)
    woerter = list(itertools.combinations(range(len(a)), k))
    return np.array([[np.linalg.det(a[np.ix_(z, s)]) for s in woerter] for z in woerter])


def push(element, a):
    """Überträgt eine lineare Abbildung A auf ein Element: jedes Monom e_i e_j … wird zu A e_i ∧ A e_j ∧ …"""
    a = np.asarray(a, dtype=float)
    alg = quotients.exterior(element.alg.n)
    bild = alg.element({})
    for wort, c in element.teile.items():
        teil = alg.eins() * c
        for i in wort:
            teil = teil * alg.vektor(a[:, i])
        bild = bild + teil
    return bild


ABBILDUNGEN = {
    "Drehung um 40°": lambda: _drehung((1, 2, 2), 40),
    "Spiegelung x → −x": lambda: np.diag([-1.0, 1.0, 1.0]),
    "Streckung mal 2": lambda: 2 * np.eye(3),
    "Scherung x → x + y": lambda: np.array([[1.0, 1.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]),
}


def _drehung(achse, grad):
    n = np.asarray(achse, float) / np.linalg.norm(achse)
    k = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
    t = math.radians(grad)
    return np.eye(3) + math.sin(t) * k + (1 - math.cos(t)) * k @ k


def equivariance_frame(u, v):
    """Welches Produkt ist mit welcher Abbildung f verträglich? Je Zelle der Abstand zwischen 'erst abbilden, dann multiplizieren'
    und 'erst multiplizieren, dann abbilden' (0 = verträglich)."""
    u, v = np.asarray(u, float), np.asarray(v, float)
    cl = quotients.clifford([1, 1, 1])
    zeilen = {}
    for name, bau in ABBILDUNGEN.items():
        a = bau()
        keil = np.abs(components(wedge(a @ u, a @ v), 2) - compound(a, 2) @ components(wedge(u, v), 2)).max()
        skalar = abs(np.dot(a @ u, a @ v) - np.dot(u, v))
        kreuz = np.abs(np.cross(a @ u, a @ v) - a @ np.cross(u, v)).max()
        produkt = cl.vektor(a @ u) * cl.vektor(a @ v)                # geometrisches Produkt der Bilder
        erwartet = np.dot(u, v) + cl.element(push(wedge(u, v), a).teile)       # Bild von uv = u·v + u∧v, Grad für Grad
        zeilen[name] = {"Keilprodukt": keil, "Skalarprodukt": skalar, "Kreuzprodukt": kreuz, "geometrisches Produkt": (produkt - erwartet).betrag()}
    return pd.DataFrame(zeilen).T.map(lambda x: "0" if x < 1e-9 else de(x, ".2f"))
