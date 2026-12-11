"""Notebook lie: Clock- und Shift-Matrizen, die endliche Fassung der Heisenberg-Gruppe.

Auf d Zuständen schiebt X um einen Platz weiter und Z hängt die Phase ζ^j an, mit ζ = e^{2πi/d}. Die beiden
erfüllen ZX = ζXZ: die Regel der Verschiebungen im Phasenraum, hier ohne Näherung. Für d = 2 sind es die
Pauli-Matrizen X und Z. Dieses Modul baut die Matrizen, die von ihnen erzeugte Gruppe mit d³ Elementen als Tafel und
zählt deren Klassen und irreduzible Darstellungen. Die Gruppentafel und die Charaktertafel rechnen die Module
groups und characters des Notebooks algebra. Schritte 8, 9 und 13. Keine Daten von außen.
"""
import math

import numpy as np
import pandas as pd

import characters
import groups
from brackets import de


def clock_shift(d):
    """Shift X (|j⟩ → |j + 1⟩ modulo d), Clock Z (|j⟩ → ζ^j |j⟩) und ζ."""
    zeta = np.exp(2j * np.pi / d)
    return np.roll(np.eye(d), 1, axis=0).astype(complex), np.diag(zeta ** np.arange(d)), zeta


def fourier(d):
    """Diskrete Fourier-Transformation als unitäre Matrix: F[j, k] = ζ^{jk}/√d."""
    j = np.arange(d)
    return np.exp(2j * np.pi * np.outer(j, j) / d) / np.sqrt(d)


def operator(a, b, d):
    """Der Weyl-Operator X^a Z^b."""
    x, z, _ = clock_shift(d)
    return np.linalg.matrix_power(x, a % d) @ np.linalg.matrix_power(z, b % d)


def relation_facts(d, seed=3):
    """Was X und Z auf d Zuständen erfüllen."""
    x, z, zeta = clock_shift(d)
    f = fourier(d)
    eins = np.eye(d)
    alle = [operator(a, b, d) for a in range(d) for b in range(d)]
    gram = np.array([[np.trace(p.conj().T @ q) for q in alle] for p in alle])
    rng = np.random.default_rng(seed)
    m = rng.normal(size=(d, d)) + 1j * rng.normal(size=(d, d))
    zurueck = sum(np.trace(p.conj().T @ m) / d * p for p in alle)
    ordnung = next(k for k in range(1, d + 1) if np.allclose(np.linalg.matrix_power(x, k), eins))
    return pd.Series({
        "ZX − ζXZ, größter Eintrag": de(np.abs(z @ x - zeta * x @ z).max(), ".1e"),
        "kleinste Potenz von X, die 1 ergibt": ordnung,
        "Spur von ZX − XZ": de(abs(np.trace(z @ x - x @ z)) + 0.0, ".1e"),
        "F X F† − Z, größter Eintrag": de(np.abs(f @ x @ f.conj().T - z).max(), ".1e"),
        "F Z F† − X⁻¹, größter Eintrag": de(np.abs(f @ z @ f.conj().T - x.conj().T).max(), ".1e"),
        "Spur(P†Q) für die d² Operatoren X^a Z^b": "d auf der Diagonale, sonst 0" if np.allclose(gram, d * np.eye(d * d)) else "nicht orthogonal",
        "Zufallsmatrix aus den d² Operatoren zurückgebaut": de(np.abs(zurueck - m).max(), ".1e"),
    }, name=f"d = {d}")


# ----- Die Gruppe aus X, Z und ζ -----
def elements(d):
    """Alle Elemente ζ^c X^a Z^b als Tripel (a, b, c)."""
    return [(a, b, c) for c in range(d) for a in range(d) for b in range(d)]


def multiply(p, q, d):
    """(ζ^c X^a Z^b)(ζ^c' X^a' Z^b') = ζ^{c + c' + b·a'} X^{a + a'} Z^{b + b'}: Z an X vorbeizuschieben kostet ζ."""
    return (p[0] + q[0]) % d, (p[1] + q[1]) % d, (p[2] + q[2] + p[1] * q[0]) % d


def element_name(e):
    a, b, c = e
    hoch = {0: "", 1: "", 2: "²", 3: "³", 4: "⁴", 5: "⁵", 6: "⁶", 7: "⁷"}
    teile = [f"{buchstabe}{hoch[k]}" for buchstabe, k in (("ζ", c), ("X", a), ("Z", b)) if k]
    return "".join(teile) or "1"


def group(d):
    """Die Gruppe als Tafel (für die Module groups und characters). Element 0 ist das neutrale."""
    el = elements(d)
    nummer = {e: i for i, e in enumerate(el)}
    table = [[nummer[multiply(p, q, d)] for q in el] for p in el]
    return groups.Group(table, [element_name(e) for e in el], f"Heisenberg-Gruppe über Z_{d}")


def table_check(d):
    """Stimmt die Rechenregel für Tripel mit den Matrizen überein? Größte Abweichung über alle Paare."""
    x, z, zeta = clock_shift(d)

    def matrix(e):
        return zeta ** e[2] * operator(e[0], e[1], d)
    el = elements(d)
    return max(float(np.abs(matrix(p) @ matrix(q) - matrix(multiply(p, q, d))).max()) for p in el for q in el)


def class_count(d):
    """Zahl der Konjugationsklassen, durch Ausprobieren: g h g⁻¹ ändert nur die Potenz von ζ, und zwar um
    b_g·a_h − b_h·a_g."""
    klassen = set()
    for a, b, c in elements(d):
        bahn = frozenset((a, b, (c + bg * a - b * ag) % d) for ag in range(d) for bg in range(d))
        klassen.add(bahn)
    return len(klassen)


def irreps_theory(d):
    """Vorhersage: Das Zentrum (die Potenzen von ζ) wirkt in einer irreduziblen Darstellung als Phase ζ^k. Zu jedem
    k gibt es g² Darstellungen der Dimension d/g, mit g = ggT(k, d). Gibt {Dimension: Anzahl}."""
    zahl = {}
    for k in range(d):
        g = math.gcd(k, d)                                  # ggT(0, d) = d: Das Zentrum wirkt gar nicht, Dimension 1
        zahl[d // g] = zahl.get(d // g, 0) + g * g
    return dict(sorted(zahl.items()))


def irreps_table(d):
    """Dieselbe Zählung aus der Charaktertafel der Gruppe: {Dimension: Anzahl}, dazu die Zahl der Darstellungen
    voller Dimension d, deren Spur nur auf dem Zentrum ungleich 0 ist."""
    g = group(d)
    klassen, tafel = characters.character_table(g)
    dims = np.round(tafel[:, 0].real).astype(int)
    zahl = {int(k): int((dims == k).sum()) for k in sorted(set(dims))}
    zentrum = set(g.center())
    zentral = np.array([klasse[0] in zentrum for klasse in klassen])
    nur_zentrum = int(sum((np.abs(zeile[~zentral]) < 1e-6).all() for zeile, k in zip(tafel, dims) if k == d))
    return zahl, nur_zentrum


def count_frame(groessen, tafel_bis=4):
    """Je d: Größe der Gruppe, Klassen, und die irreduziblen Darstellungen nach Dimension (Vorhersage und, für
    kleine d, aus der Charaktertafel)."""
    def text(zahl):
        return ", ".join(f"{n} × Dim. {k}" for k, n in zahl.items())
    zeilen = {}
    for d in groessen:
        theorie = irreps_theory(d)
        zeilen[d] = {"Elemente d³": d ** 3, "Klassen (gezählt)": class_count(d),
                     "irreduzible Darstellungen (Vorhersage)": text(theorie),
                     "Summe der Quadrate": sum(n * k * k for k, n in theorie.items()),
                     "aus der Charaktertafel": text(irreps_table(d)[0]) if d <= tafel_bis else "–"}
    return pd.DataFrame(zeilen).T.rename_axis("d")


def uniqueness_text(d):
    """Die endliche Fassung des Satzes von Stone und von Neumann, aus der Charaktertafel gelesen."""
    zahl, nur_zentrum = irreps_table(d)
    voll = zahl.get(d, 0)
    return (f"d = {d}: Rechenregel der Tripel gegen die Matrizen {de(table_check(d), '.1e')}. Darstellungen der Dimension {d}: "
            f"{voll}; nur auf dem Zentrum eine Spur ungleich 0 haben {nur_zentrum} von {voll}. Die Phase, mit der ζ wirkt, "
            f"legt eine solche Darstellung also fest.")


def phase_table(d):
    """Für das Bild: Exponent k in P·Q = ζ^k Q·P für alle Paare von Weyl-Operatoren, k = b_P·a_Q − a_P·b_Q."""
    paare = [(a, b) for a in range(d) for b in range(d)]
    return np.array([[(p[1] * q[0] - p[0] * q[1]) % d for q in paare] for p in paare]), paare
