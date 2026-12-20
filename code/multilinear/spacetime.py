"""Notebook multilinear: Raumzeit-Algebra Cl(1, 3) und die Maxwell-Gleichungen als eine Gleichung ∇F = J.

Basisvektoren γ₀ (Zeit, Quadrat +1) und γ₁, γ₂, γ₃ (Raum, Quadrat −1), Einheiten mit c = 1. Das Feld ist ein Bivektor
F = E + I·B mit E = Σ Eᵢ γᵢγ₀ und dem Volumenelement I = γ₀γ₁γ₂γ₃, die Ableitung ein Vektor ∇ = γ₀ ∂ₜ − Σ γᵢ ∂ᵢ.
Das Modul rechnet ∇F mit Symbolen (sympy) für mehrere Testfelder und einen Boost als Rotor. Schritt 16. Keine Daten von außen.
"""
import math

import numpy as np
import sympy as sp

import geometric
import quotients

T, X, Y, Z = KOORDINATEN = sp.symbols("t x y z", real=True)
NAMEN = ["γ₀", "γ₁", "γ₂", "γ₃"]


def algebra():
    return quotients.clifford([1, -1, -1, -1], namen=NAMEN)


def field(e, b, alg=None):
    """Der Feld-Bivektor F = E + I·B aus den Komponenten des elektrischen und des magnetischen Felds."""
    alg = alg or algebra()
    pseudo = alg.e(0, 1, 2, 3)
    f = alg.element({})
    for i in range(3):
        sigma = alg.e(i + 1, 0)
        f = f + sigma * e[i] + pseudo * sigma * b[i]
    return f


def nabla(f):
    """∇F = γ₀ ∂ₜF − Σ γᵢ ∂ᵢF, Koeffizienten vereinfacht."""
    alg = f.alg
    ergebnis = alg.e(0) * f.abbilden(lambda c: sp.diff(c, T))
    for i, koordinate in enumerate((X, Y, Z), start=1):
        ergebnis = ergebnis - alg.e(i) * f.abbilden(lambda c: sp.diff(c, koordinate))
    return ergebnis.abbilden(sp.simplify)


def test_fields():
    """Felder, an denen ∇F ausgerechnet wird."""
    k, q, rho, j = sp.symbols("k q ρ J", positive=True)
    r = sp.sqrt(X ** 2 + Y ** 2 + Z ** 2)
    welle = sp.cos(k * (Z - T))
    return {
        "ebene Welle entlang z": ([welle, 0, 0], [0, welle, 0]),
        "dieselbe Welle, B umgedreht": ([welle, 0, 0], [0, -welle, 0]),
        "Punktladung, außerhalb": ([q * X / (4 * sp.pi * r ** 3), q * Y / (4 * sp.pi * r ** 3), q * Z / (4 * sp.pi * r ** 3)], [0, 0, 0]),
        "gleichmäßig geladene Kugel, innen": ([rho * X / 3, rho * Y / 3, rho * Z / 3], [0, 0, 0]),
        "Draht mit Stromdichte J entlang z, innen": ([0, 0, 0], [-j * Y / 2, j * X / 2, 0]),
    }


def squares():
    """Quadrate aller 16 Basiswörter, nach Grad geordnet (für das Bild)."""
    alg = algebra()
    return [[(alg.wort(w), (alg.e(*w) * alg.e(*w)).skalar()) for w in alg.basis(k)] for k in range(5)]


def read_field(f):
    """Liest E und B aus einem Feld-Bivektor zurück."""
    alg = f.alg
    pseudo = alg.e(0, 1, 2, 3)
    e, b = [], []
    for i in range(3):
        (w_e, z_e), = alg.e(i + 1, 0).teile.items()
        (w_b, z_b), = (pseudo * alg.e(i + 1, 0)).teile.items()
        e.append(f.teile.get(w_e, 0) * z_e), b.append(f.teile.get(w_b, 0) * z_b)
    return np.array(e, dtype=float), np.array(b, dtype=float)


def boost(f, beta):
    """Feld für einen Beobachter mit Geschwindigkeit beta entlang x: F → L̃ F L mit dem Rotor L = exp(φ γ₁γ₀/2).
    Weil (γ₁γ₀)² = +1 ist, wird die Exponentialreihe zu cosh(φ/2) + sinh(φ/2)·γ₁γ₀."""
    alg = f.alg
    halb = math.atanh(beta) / 2
    rotor = alg.eins() * math.cosh(halb) + alg.e(1, 0) * math.sinh(halb)
    return geometric.reverse(rotor) * f * rotor, rotor


def boost_curves(e, b, betas):
    """E′ und B′ als Felder über beta (für das Bild)."""
    alg = algebra()
    f = field([float(c) for c in e], [float(c) for c in b], alg)
    werte = [read_field(boost(f, beta)[0]) for beta in betas]
    return np.array([w[0] for w in werte]), np.array([w[1] for w in werte])
