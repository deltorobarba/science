"""Notebook multilinear: äußere Algebra. Das Keilprodukt u ∧ v ist die Fläche, die u und v aufspannen, mit Richtung.

Gerechnet wird in der Algebra aus quotients.py mit der Relation v·v = 0. Das Modul liest Flächen und Volumen aus dem
Keilprodukt ab, prüft, ob ein Bivektor eine einzelne Fläche ist, überträgt eine lineare Abbildung auf Flächen (Matrix
der Minoren) und prüft, welche Produkte mit welchen Abbildungen verträglich sind. Schritte 5 und 6. Keine Daten von außen.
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


# ----- Schritt 5 -----
def wedge_facts(u, v, w):
    """Fläche und Volumen aus dem Keilprodukt, daneben Unterdeterminanten und Determinante."""
    u, v, w = (np.asarray(x) for x in (u, v, w))
    uv, uvw = wedge(u, v), wedge(u, v, w)
    winkel = math.acos(np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v)))
    return pd.Series({
        "u ∧ v": str(uv),
        "v ∧ u": str(wedge(v, u)),
        "2×2-Unterdeterminanten von (u, v)": _zeile(minors([u, v])),
        "Fläche: Länge von u ∧ v": de(np.linalg.norm(components(uv, 2)), ".3f"),
        "Fläche: |u| |v| sin(Winkel)": de(np.linalg.norm(u) * np.linalg.norm(v) * math.sin(winkel), ".3f"),
        "u ∧ v ∧ w": str(uvw),
        "Determinante von (u, v, w)": de(np.linalg.det(np.array([u, v, w]).T), "g"),
        "u ∧ v ∧ (2u − 3v)": str(wedge(u, v, 2 * u - 3 * v)),
    }, name=f"u = {tuple(u.tolist())}, v = {tuple(v.tolist())}, w = {tuple(w.tolist())}")


def shape_frame(u, v):
    """Verschiedene Paare von Vektoren mit demselben Keilprodukt: Der Bivektor legt Ebene, Flächeninhalt und Drehsinn fest."""
    u, v = np.asarray(u), np.asarray(v)
    paare = {"u, v": (u, v), "u + v, v (geschert)": (u + v, v), "2u, v/2 (gestreckt)": (2 * u, v / 2),
             "(u + v)/2, v − u (anderes Paar)": ((u + v) / 2, v - u), "v, u (vertauscht)": (v, u)}
    return pd.DataFrame({name: {"erster Vektor": _zeile(a), "zweiter Vektor": _zeile(b), "Keilprodukt": str(wedge(a, b).abbilden(_ganz))}
                         for name, (a, b) in paare.items()}).T


def _ganz(c):
    return int(round(c)) if abs(c - round(c)) < 1e-12 else c


def blade_frame(seed=1):
    """Ist ein Bivektor im ℝ⁴ eine einzelne Fläche u ∧ v? Genau dann, wenn B ∧ B = 0."""
    alg = quotients.exterior(4)
    rng = np.random.default_rng(seed)
    a, b = rng.integers(-3, 4, size=(2, 4))
    e = alg.e
    bivektoren = {"e₁∧e₂ + e₁∧e₃": e(0, 1) + e(0, 2), "u ∧ v mit zufälligen u, v": alg.vektor(a) * alg.vektor(b),
                  "e₁∧e₂ + e₃∧e₄": e(0, 1) + e(2, 3), "e₁∧e₂ + e₃∧e₄ + e₁∧e₄": e(0, 1) + e(2, 3) + e(0, 3)}
    zeilen = {}
    for name, bv in bivektoren.items():
        quadrat = bv * bv
        m = np.zeros((4, 4))
        for (i, j), c in bv.teile.items():
            m[i, j], m[j, i] = c, -c
        zeilen[name] = {"B ∧ B": str(quadrat), "Rang der Matrix von B": np.linalg.matrix_rank(m),
                        "einzelne Fläche": "ja" if not quadrat.teile else "nein, Summe zweier Flächen"}
    return pd.DataFrame(zeilen).T


def grade_frame(groessen):
    """Dimension von Λ^k über n Basisvektoren: Binomialkoeffizienten, zusammen 2^n."""
    hoechster = max(groessen)
    tabelle = pd.DataFrame({n: {f"k = {k}": (len(quotients.exterior(n).basis(k)) if k <= n else "") for k in range(hoechster + 1)}
                            | {"zusammen": 2 ** n} for n in groessen}).T
    tabelle.index.name = "n"
    return tabelle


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


def functor_facts(a, b, u, v):
    """Λ^k macht aus Matrizen wieder Matrizen: verträglich mit dem Keilprodukt und mit dem Matrixprodukt."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = len(a)
    bild = components(wedge(a @ u, a @ v), 2)
    cofaktor = np.linalg.det(a) * np.linalg.inv(a).T
    ordnung = [(1, 2), (0, 2), (0, 1)]             # e₂e₃, e₁e₃, e₁e₂: die Fläche senkrecht zu e₁, e₂, e₃
    woerter = list(itertools.combinations(range(n), 2))
    stelle = [woerter.index(w) for w in ordnung]
    zeichen = np.array([1, -1, 1])
    l2 = compound(a, 2)[np.ix_(stelle, stelle)] * np.outer(zeichen, zeichen)
    return pd.Series({
        "Λ²(A) als Matrix": f"{math.comb(n, 2)}×{math.comb(n, 2)} aus den 2×2-Unterdeterminanten von A",
        "Λ²(A)·(u ∧ v) − (Au) ∧ (Av), größter Eintrag": de(np.abs(compound(a, 2) @ components(wedge(u, v), 2) - bild).max(), ".1e"),
        "Λ²(AB) − Λ²(A)·Λ²(B) (Cauchy-Binet)": de(np.abs(compound(a @ b, 2) - compound(a, 2) @ compound(b, 2)).max(), ".1e"),
        "Λ³(A), eine einzige Zahl": de(compound(a, 3)[0, 0], ".4g"),
        "Determinante von A": de(np.linalg.det(a), ".4g"),
        "Λ²(A) − det(A)·A⁻ᵀ (als Abbildung der Normalen)": de(np.abs(l2 - cofaktor).max(), ".1e"),
    }, name="n = 3")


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


def equivariance_matrix(u, v):
    """Dieselbe Tabelle als Wahrheitswerte (für das Bild)."""
    return equivariance_frame(u, v).map(lambda x: x == "0")


def normal_facts(a, u, v):
    """Die Normale einer Fläche ist kein Vektor: Unter A wird sie mit det(A)·A⁻ᵀ abgebildet, nicht mit A."""
    a, u, v = (np.asarray(x, float) for x in (a, u, v))
    n = np.cross(u, v)
    wahr = np.cross(a @ u, a @ v)
    falsch = a @ n
    winkel = math.degrees(math.acos(np.clip(np.dot(wahr, falsch) / (np.linalg.norm(wahr) * np.linalg.norm(falsch)), -1, 1)))
    return pd.Series({
        "Normale n = u × v": _zeile(n),
        "A·n (wie einen Vektor abgebildet)": _zeile(falsch),
        "Normale der abgebildeten Fläche, (Au) × (Av)": _zeile(wahr),
        "det(A)·A⁻ᵀ·n": _zeile(np.linalg.det(a) * np.linalg.inv(a).T @ n),
        "Winkel zwischen A·n und der wahren Normalen": de(winkel, ".1f") + "°",
        "(A·n) · (Au), müsste 0 sein": de(np.dot(falsch, a @ u), "g"),
    }, name="Scherung")


def hodge_frame(groessen):
    """Der Hodge-Stern macht aus Grad k den Grad n − k. Nur für n = 3 wird aus einer Fläche ein Vektor."""
    zeilen = {}
    for n in groessen:
        zeilen[n] = {"Bivektoren: C(n, 2)": math.comb(n, 2), "Grad von ⋆(u ∧ v)": n - 2, "Dimension dort": math.comb(n, n - 2),
                     "Kreuzprodukt als Vektor": "ja" if n == 3 else "nein"}
    tabelle = pd.DataFrame(zeilen).T
    tabelle.index.name = "n"
    return tabelle
