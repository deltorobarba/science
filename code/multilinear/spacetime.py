"""Notebook multilinear: Raumzeit-Algebra Cl(1, 3) und die Maxwell-Gleichungen als eine Gleichung ∇F = J.

Basisvektoren γ₀ (Zeit, Quadrat +1) und γ₁, γ₂, γ₃ (Raum, Quadrat −1), Einheiten mit c = 1. Das Feld ist ein Bivektor
F = E + I·B mit E = Σ Eᵢ γᵢγ₀ und dem Volumenelement I = γ₀γ₁γ₂γ₃, die Ableitung ein Vektor ∇ = γ₀ ∂ₜ − Σ γᵢ ∂ᵢ.
Das Modul rechnet ∇F mit Symbolen (sympy), liest die acht Komponenten ab und vergleicht sie mit den klassischen
Gleichungen; dazu Testfelder und ein Boost als Rotor. Schritt 10. Keine Daten von außen.
"""
import math

import numpy as np
import pandas as pd
import sympy as sp

import geometric
import quotients
from quotients import de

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


def _ausdruck(c):
    """Ein Koeffizient mit Symbolen als kurzer Text: r² für x² + y² + z², Potenzen hochgestellt."""
    r = sp.Symbol("r", positive=True)
    c = sp.factor(sp.simplify(sp.sympify(c).subs(X ** 2 + Y ** 2 + Z ** 2, r ** 2)))
    text = sp.sstr(c).replace("**2", "²").replace("**4", "⁴").replace("**", "^").replace("*", "·").replace("pi", "π").replace("-", "−")
    return text


def _text(element, grad=None):
    """Element mit Symbolen als kurzer Text; mit grad nur der Teil dieses Grads."""
    if grad is not None:
        element = element.grad(grad)
    if not element.teile:
        return "0"
    stuecke = []
    for w, c in sorted(element.teile.items(), key=lambda t: (len(t[0]), t[0])):
        zahl = _ausdruck(c)
        stuecke.append(element.alg.wort(w) if zahl == "1" else f"{zahl}·{element.alg.wort(w)}" if w else zahl)
    return " + ".join(stuecke)


def maxwell_frame():
    """∇F für allgemeine Felder E(t, x, y, z) und B(t, x, y, z): acht Komponenten, verglichen mit den klassischen Gleichungen."""
    alg = algebra()
    e = [sp.Function(f"E{k}")(*KOORDINATEN) for k in "xyz"]
    b = [sp.Function(f"B{k}")(*KOORDINATEN) for k in "xyz"]
    nf = nabla(field(e, b, alg))
    div = lambda v: sum(sp.diff(v[i], k) for i, k in enumerate((X, Y, Z)))
    rot = lambda v: [sp.diff(v[2], Y) - sp.diff(v[1], Z), sp.diff(v[0], Z) - sp.diff(v[2], X), sp.diff(v[1], X) - sp.diff(v[0], Y)]
    pseudo = alg.e(0, 1, 2, 3)
    ampere = [rot(b)[i] - sp.diff(e[i], T) for i in range(3)]
    faraday = [rot(e)[i] + sp.diff(b[i], T) for i in range(3)]
    achsen = "xyz"
    soll = [("γ₀", alg.e(0), div(e), "div E", "ρ", "Gauß"),
            *[(NAMEN[i + 1], alg.e(i + 1), ampere[i], f"(rot B − ∂ₜE)_{achsen[i]}", f"J_{achsen[i]}", "Ampère-Maxwell") for i in range(3)],
            ("I·γ₀", pseudo * alg.e(0), div(b), "div B", "0", "keine Monopole"),
            *[(f"I·{NAMEN[i + 1]}", pseudo * alg.e(i + 1), faraday[i], f"(rot E + ∂ₜB)_{achsen[i]}", "0", "Faraday") for i in range(3)]]
    zeilen, rest = [], nf
    for name, basis, ausdruck, links, rechts, gesetz in soll:
        (wort, vorzeichen), = basis.teile.items()
        koeffizient = nf.teile.get(wort, 0) * vorzeichen       # Koeffizient vor dem Basiselement mit seinem Vorzeichen
        passt = [s for s in (1, -1) if sp.simplify(koeffizient - s * ausdruck) == 0]
        zeilen.append({"Teil von ∇F": name, "Grad": len(wort), "Koeffizient in ∇F": ("−" if passt == [-1] else "") + links if passt else "?",
                       "in J": rechts, "Gesetz": gesetz, "nachgerechnet": "stimmt" if passt else "stimmt nicht"})
        rest = rest - alg.element({wort: nf.teile.get(wort, 0)})
    tabelle = pd.DataFrame(zeilen).set_index("Teil von ∇F")
    return tabelle, f"Weitere Teile von ∇F: {'keine' if not rest.teile else _text(rest)}. Grade im Produkt: {nf.grade()}."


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


def field_frame():
    """∇F für die Testfelder: 0 im Vakuum, sonst die Quelle (Ladungsdichte bei γ₀, Stromdichte bei γᵢ)."""
    alg = algebra()
    zeilen = {}
    for name, (e, b) in test_fields().items():
        f = field(e, b, alg)
        nf = nabla(f)
        zeilen[name] = {"∇F, Grad 1 (Quelle)": _text(nf, 1), "∇F, Grad 3 (muss 0 sein)": _text(nf, 3),
                        "F² = E² − B²": _text((f * f).abbilden(sp.simplify))}
    return pd.DataFrame(zeilen).T


def invariant_text():
    """F² = (E² − B²) + 2 (E·B) I: beide Invarianten des Felds in einem Produkt."""
    alg = algebra()
    e, b = sp.symbols("E1:4", real=True), sp.symbols("B1:4", real=True)
    f2 = (field(e, b, alg) * field(e, b, alg)).abbilden(sp.expand)
    skalar = sp.simplify(f2.skalar() - (sum(x * x for x in e) - sum(x * x for x in b)))
    pseudo = sp.simplify(f2.teile.get((0, 1, 2, 3), 0) - 2 * sum(x * y for x, y in zip(e, b)))
    return (f"F² hat die Grade {f2.grade()}: Zahl minus (E² − B²) = {skalar}, Koeffizient von I minus 2 E·B = {pseudo}.")


def bivector_squares():
    """Die sechs Bivektoren der Raumzeit: drei mit Quadrat +1 (Zeit-Raum), drei mit Quadrat −1 (Raum-Raum)."""
    alg = algebra()
    return {alg.wort(w): (alg.e(*w) * alg.e(*w)).skalar() for w in alg.basis(2)}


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


def boost_frame(e, b, betas):
    """Ein Boost ist ein Rotor mit einem Bivektor vom Quadrat +1: Er mischt E und B, E² − B² und E·B bleiben."""
    alg = algebra()
    f = field([float(c) for c in e], [float(c) for c in b], alg)
    zeilen = {}
    for beta in betas:
        bild, rotor = boost(f, beta)
        e2, b2 = read_field(bild)
        gamma = 1 / math.sqrt(1 - beta ** 2)
        klassisch_e = np.array([e[0], gamma * (e[1] - beta * b[2]), gamma * (e[2] + beta * b[1])])
        klassisch_b = np.array([b[0], gamma * (b[1] + beta * e[2]), gamma * (b[2] - beta * e[1])])
        zeilen[de(beta, "g")] = {"E′": "(" + ", ".join(de(c, ".3f") for c in e2) + ")", "B′": "(" + ", ".join(de(c, ".3f") for c in b2) + ")",
                                 "E′² − B′²": de(e2 @ e2 - b2 @ b2, ".3f"), "E′·B′": de(e2 @ b2, ".3f"),
                                 "gegen die Lehrbuchformel": de(max(np.abs(e2 - klassisch_e).max(), np.abs(b2 - klassisch_b).max()), ".0e"),
                                 "L L̃": de((rotor * geometric.reverse(rotor)).skalar(), ".3f")}
    tabelle = pd.DataFrame(zeilen).T
    tabelle.index.name = "Geschwindigkeit β"
    return tabelle


def boost_curves(e, b, betas):
    """E′ und B′ als Felder über beta (für das Bild)."""
    alg = algebra()
    f = field([float(c) for c in e], [float(c) for c in b], alg)
    werte = [read_field(boost(f, beta)[0]) for beta in betas]
    return np.array([w[0] for w in werte]), np.array([w[1] for w in werte])
