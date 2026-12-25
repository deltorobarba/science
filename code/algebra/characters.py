"""Notebook algebra: Darstellungen endlicher Gruppen als Matrizen.

Eine Darstellung ordnet jedem Gruppenelement eine Matrix zu. Dieses Modul schreibt die Symmetrien des Quadrats als
Permutationsmatrizen seiner Ecken und zerlegt sie mit einer festen orthonormalen Basis gleichzeitig in Blöcke.
Schritt 6 des Notebooks. Keine Daten von außen.
"""
import numpy as np


# ----- Permutationsmatrizen -----
def permutation_matrix(perm):
    """Matrix P mit P[perm[i], i] = 1: schiebt den Eintrag von Punkt i auf Punkt perm[i]."""
    p = np.zeros((len(perm), len(perm)))
    p[list(perm), range(len(perm))] = 1
    return p


# ----- Schritt 6: Darstellungstheorie und Blockdiagonalisierung -----
def d4_block_basis():
    """Orthonormale Basiswechsel-Matrix U (Spalten = neue Basisvektoren auf den vier Ecken des Quadrats):
    v₁ = (1, 1, 1, 1)/2 (χ₁, 1D), v₂ = (1, −1, 1, −1)/2 (χ₃, 1D), v₃ = (1, 0, −1, 0)/√2 und v₄ = (0, 1, 0, −1)/√2
    (χ₅, 2D-Block). Alle acht Permutationsmatrizen von D₄ werden unter Uᵀ P U gleichzeitig blockdiagonal (1 + 1 + 2)."""
    s2 = 1 / np.sqrt(2)
    return np.array([[0.5, 0.5, s2, 0.0],
                     [0.5, -0.5, 0.0, s2],
                     [0.5, 0.5, -s2, 0.0],
                     [0.5, -0.5, 0.0, -s2]])


def block_diagonalize(g, basis):
    """Zu jedem Gruppenelement g: Permutationsmatrix P(g) und transformierte Matrix B(g) = Uᵀ P(g) U."""
    ps = [permutation_matrix(p) for p in g.perms]
    bs = [np.round(basis.T @ p @ basis, 10) + 0.0 for p in ps]
    return ps, bs


def representation_text(g, basis):
    """Prüft für alle Paare (a, b) die Darstellungsregel ρ(ab) = ρ(a)ρ(b), die Spur-Invarianz Tr(P) = Tr(Uᵀ P U) und
    dass alle Einträge außerhalb der Blöcke (1, 1, 2) über die ganze Gruppe verschwinden."""
    ps, bs = block_diagonalize(g, basis)
    n = g.order
    hom_ok = sum(np.allclose(bs[g.table[i, j]], bs[i] @ bs[j]) for i in range(n) for j in range(n))
    spur_ok = sum(np.isclose(np.trace(p), np.trace(b)) for p, b in zip(ps, bs))
    mask = np.ones((4, 4), dtype=bool)
    mask[0:1, 0:1] = mask[1:2, 1:2] = mask[2:4, 2:4] = False
    max_ausser = max(float(np.abs(b[mask]).max()) for b in bs)
    return (f"{g.name} auf 4 Ecken: ρ(ab) = ρ(a)ρ(b) für {hom_ok} von {n * n} Paaren, "
            f"Spur Tr(P) = Tr(UᵀPU) für {spur_ok} von {n} Elementen; "
            f"größter Eintrag außerhalb der Blöcke (1 + 1 + 2): {max_ausser:.0e}.")
