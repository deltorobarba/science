"""Notebook lie: Clock- und Shift-Matrizen, die endliche Fassung der Heisenberg-Gruppe.

Auf d Zuständen schiebt X um einen Platz weiter und Z hängt die Phase ζ^j an, mit ζ = e^{2πi/d}. Die beiden
erfüllen ZX = ζXZ: die Regel der Verschiebungen im Phasenraum, hier ohne Näherung. Für d = 2 sind es die
Pauli-Matrizen X und Z. Dieses Modul baut die Matrizen, die von ihnen erzeugte Gruppe mit d³ Elementen als Tafel und
zählt deren irreduzible Darstellungen. Die Gruppentafel und die Charaktertafel rechnen die Module
groups und characters des Notebooks algebra. Schritte 8 und 9. Keine Daten von außen.
"""
import math

import numpy as np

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
