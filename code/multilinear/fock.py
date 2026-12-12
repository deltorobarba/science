"""Notebook multilinear: die vier Algebren als Zustandsräume und Operatoren von Fermionen und Bosonen.

Die äußere Algebra über n Moden ist der Zustandsraum von Fermionen (ein Basiselement = besetzte Moden, v ∧ v = 0 ist das
Pauli-Verbot), die symmetrische Algebra der von Bosonen (Polynome). Erzeuger und Vernichter sind 'mit einem Vektor
multiplizieren' und 'einen Vektor entfernen'; ihre Summe erfüllt die Relation der Clifford-Algebra, ihr Gegenstück
bei Polynomen (mal x und d/dx) die der Weyl-Algebra. Das Modul baut die Matrizen aus quotients.py und prüft die
Vertauschungsrelationen. Schritt 11. Keine Daten von außen.
"""
import itertools
import math

import numpy as np
import pandas as pd

import quotients
from quotients import de

PAULI = {"I": np.eye(2, dtype=complex), "X": np.array([[0, 1], [1, 0]], dtype=complex),
         "Y": np.array([[0, -1j], [1j, 0]]), "Z": np.array([[1, 0], [0, -1]], dtype=complex)}


def _basis(alg):
    """Alle Basiselemente der Algebra über n Moden, sortiert als Besetzungszahlen (Mode 1 ist das höchste Bit)."""
    n = alg.n
    woerter = [tuple(i for i in range(n) if bits[i]) for bits in itertools.product((0, 1), repeat=n)]
    return woerter, {w: k for k, w in enumerate(woerter)}


def left_matrix(alg, element):
    """Matrix der Multiplikation von links mit element in der Basis der Algebra."""
    woerter, platz = _basis(alg)
    m = np.zeros((len(woerter), len(woerter)))
    for spalte, w in enumerate(woerter):
        for bild, c in (element * alg.e(*w)).teile.items():
            m[platz[bild], spalte] = c
    return m


def fermion_operators(n):
    """Erzeuger a†_i (Keilprodukt mit e_i von links) und Vernichter a_i (die transponierte Matrix) auf Λ über n Moden."""
    alg = quotients.exterior(n)
    erzeuger = [left_matrix(alg, alg.e(i)) for i in range(n)]
    return erzeuger, [m.T for m in erzeuger]


def _anti(a, b):
    return a @ b + b @ a


def fermion_facts(n=3):
    """Vertauschungsrelationen der Fermionen aus dem Keilprodukt, und das Clifford-Produkt als Summe aus Erzeuger und Vernichter."""
    erzeuger, vernichter = fermion_operators(n)
    eins = np.eye(2 ** n)
    regel = max(np.abs(_anti(vernichter[i], erzeuger[j]) - (i == j) * eins).max() for i in range(n) for j in range(n))
    doppelt = max(np.abs(erzeuger[i] @ erzeuger[i]).max() for i in range(n))
    zahl = sum(erzeuger[i] @ vernichter[i] for i in range(n))
    cl = quotients.clifford([1] * n)
    clifford = max(np.abs(left_matrix(cl, cl.e(i)) - (erzeuger[i] + vernichter[i])).max() for i in range(n))
    majorana = majoranas(n)
    regel_m = max(np.abs(_anti(majorana[i], majorana[j]) - 2 * (i == j) * eins).max() for i in range(2 * n) for j in range(2 * n))
    return pd.Series({
        "Zustände (Basiselemente der äußeren Algebra)": 2 ** n,
        "a_i a†_j + a†_j a_i − δ_ij, größter Eintrag": de(regel, "g"),
        "(a†_i)², größter Eintrag (Pauli-Verbot)": de(doppelt, "g"),
        "Eigenwerte der Teilchenzahl Σ a†_i a_i": ", ".join(f"{int(k)} ({v}×)" for k, v in zip(*np.unique(np.round(np.diag(zahl)), return_counts=True))),
        "e_i· in der Clifford-Algebra gegen a†_i + a_i": de(clifford, "g"),
        "2n Majorana-Operatoren: γ_i γ_j + γ_j γ_i − 2 δ_ij": de(regel_m, "g"),
    }, name=f"{n} Moden")


def majoranas(n):
    """2n Operatoren γ mit γ² = 1, die paarweise antivertauschen: a†_i + a_i und i (a†_i − a_i)."""
    erzeuger, vernichter = fermion_operators(n)
    liste = []
    for i in range(n):
        liste += [(erzeuger[i] + vernichter[i]).astype(complex), 1j * (erzeuger[i] - vernichter[i])]
    return liste


def pauli_string(m):
    """Schreibt eine Matrix als Phase mal Pauli-String, falls sie einer ist; sonst None."""
    n = int(math.log2(len(m)))
    treffer = []
    for namen in itertools.product("IXYZ", repeat=n):
        p = PAULI[namen[0]]
        for name in namen[1:]:
            p = np.kron(p, PAULI[name])
        c = np.trace(p.conj().T @ m) / len(m)
        if abs(c) > 1e-9:
            treffer.append(("".join(namen), c))
    return treffer[0] if len(treffer) == 1 and abs(abs(treffer[0][1]) - 1) < 1e-9 else None


def majorana_frame(n=2):
    """Die 2n Majorana-Operatoren als Pauli-Strings (Jordan-Wigner), und was ihre Produkte aufspannen."""
    majorana = majoranas(n)
    phase = {1: "", -1: "−", 1j: "i·", -1j: "−i·"}
    zeilen = {}
    for k, m in enumerate(majorana):
        name, c = pauli_string(m)
        zeilen[f"γ{str(k + 1).translate(quotients.TIEF)}"] = {"aus": ("a†" if k % 2 == 0 else "i(a†") + str(k // 2 + 1).translate(quotients.TIEF)
                                                               + (" + a" if k % 2 == 0 else " − a") + str(k // 2 + 1).translate(quotients.TIEF)
                                                               + ("" if k % 2 == 0 else ")"),
                                                              "Pauli-String": phase[complex(round(c.real), round(c.imag))] + name}
    return pd.DataFrame(zeilen).T


def span_text(groessen=(1, 2, 3)):
    """Produkte der Majorana-Operatoren: 4^n Stück, jedes ein Pauli-String mit Phase, zusammen alle Matrizen."""
    saetze = []
    for n in groessen:
        majorana = majoranas(n)
        produkte, strings = [], set()
        for auswahl in itertools.product((0, 1), repeat=2 * n):
            p = np.eye(2 ** n, dtype=complex)
            for k, an in enumerate(auswahl):
                if an:
                    p = p @ majorana[k]
            produkte.append(p.ravel())
            treffer = pauli_string(p)
            if treffer:
                strings.add(treffer[0])
        rang = np.linalg.matrix_rank(np.array(produkte))
        saetze.append(f"n = {n}: {len(produkte)} Produkte, {len(strings)} verschiedene Pauli-Strings, Rang {rang} = 4^{n}")
    return "Produkte der Majorana-Operatoren. " + "; ".join(saetze) + "."


def boson_facts(grad=8):
    """Polynome in x bis zum Grad grad: 'mal x' und 'd/dx' erfüllen die Relation der Weyl-Algebra, außer in der letzten Zeile der Matrix."""
    mal_x, ableiten = np.zeros((grad + 1, grad + 1)), np.zeros((grad + 1, grad + 1))
    for k in range(grad):
        mal_x[k + 1, k], ableiten[k, k + 1] = 1, k + 1
    kommutator = ableiten @ mal_x - mal_x @ ableiten
    w = quotients.weyl([[0, 1], [-1, 0]], namen=["∂", "x"])
    d, x = w.e(0), w.e(1)
    element = (x * d) * (x * d)                    # in der Algebra umgeordnet
    matrix = lambda e: sum(c * np.linalg.matrix_power(ableiten, wort.count(0)) @ np.linalg.matrix_power(mal_x, wort.count(1))
                           for wort, c in e.teile.items())
    direkt = mal_x @ ableiten @ mal_x @ ableiten
    innen = slice(0, grad - 1)                     # Polynome, bei denen kein Zwischenschritt den Rand erreicht
    return pd.Series({
        "∂x − x∂ in der Weyl-Algebra": str(d * x - x * d),
        "d/dx · x − x · d/dx als Matrix, Diagonale": ", ".join(de(c, "g") for c in np.diag(kommutator)),
        "(x∂)(x∂), in der Algebra umgeordnet": str(element),
        "dasselbe als Matrizen, größte Abweichung": de(np.abs(matrix(element) - direkt)[innen, innen].max(), "g"),
        "x^k, k-mal erzeugt: (a†)^k ≠ 0 für jedes k": "kein Pauli-Verbot",
        "Eigenwerte von x · d/dx (Grad des Polynoms)": ", ".join(de(c, "g") for c in np.diag(mal_x @ ableiten)),
    }, name=f"Polynome bis Grad {grad}")


def count_frame(n, teilchen):
    """Zustände von k Teilchen in n Moden: Fermionen C(n, k), Bosonen C(n + k − 1, k); gezählt an den Basiselementen."""
    aussen, symm = quotients.exterior(n), quotients.symmetric(n)
    tabelle = pd.DataFrame({k: {"Fermionen: Dimension von Λ^k": len(aussen.basis(k)), "C(n, k)": quotients.binomial(n, k),
                                "Bosonen: Dimension von S^k": len(symm.basis(k)), "C(n + k − 1, k)": math.comb(n + k - 1, k)}
                            for k in teilchen}).T
    tabelle.index.name = f"Teilchen k (n = {n})"
    return tabelle


def occupations(n, k):
    """Besetzungen von k Teilchen in n Moden: Listen der Besetzungszahlen für Fermionen und für Bosonen (für das Bild)."""
    zaehle = lambda woerter: [[w.count(i) for i in range(n)] for w in woerter]
    return zaehle(quotients.exterior(n).basis(k)), zaehle(quotients.symmetric(n).basis(k))
