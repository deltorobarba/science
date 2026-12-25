"""Notebook algebra: Galois-Theorie, Symmetrien von Nullstellen und der Hauptsatz am Beispiel x³ − 2.

Die Symmetrien der Nullstellen eines Polynoms, die Addition und Multiplikation erhalten, bilden seine Galois-Gruppe.
Dieses Modul rechnet x³ − 2 im Zerfällungskörper ℚ(∛2, ω) exakt über den rationalen Zahlen durch: alle sechs
Automorphismen, ihre Gruppe S₃ und zu jeder Untergruppe den Fixkörper. Schritt 13 des Notebooks. Keine Daten von außen.
"""
from fractions import Fraction

import pandas as pd

import groups

# ----- Exakte Arithmetik im Zerfällungskörper L = ℚ(∛2, ω) von x³ − 2 -----
# Basis: e₀=1, e₁=α, e₂=α², e₃=ω, e₄=ωα, e₅=ωα² mit α = ∛2 (α³ = 2) und ω² = −1 − ω.


def _mul_basis(i, j):
    """Produkt zweier Basiselemente e_i · e_j als Liste von 6 Brüchen."""
    w_i, a_i = divmod(i, 3)
    w_j, a_j = divmod(j, 3)
    a = a_i + a_j
    skalar = Fraction(2 if a >= 3 else 1)
    a %= 3
    w = w_i + w_j
    v = [Fraction(0)] * 6
    if w < 2:
        v[3 * w + a] = skalar
    else:                                          # ω² = −1 − ω
        v[a] = -skalar
        v[3 + a] = -skalar
    return v


def _mul_L(u, v):
    """Exaktes Produkt zweier Elemente in ℚ(∛2, ω)."""
    res = [Fraction(0)] * 6
    for i, ci in enumerate(u):
        if ci:
            for j, cj in enumerate(v):
                if cj:
                    p = _mul_basis(i, j)
                    c = ci * cj
                    for k in range(6):
                        res[k] += c * p[k]
    return res


def _auto_matrix(a, b):
    """6×6-Matrix (über Fraction) des Kandidaten σ(∛2) = ω^a · ∛2, σ(ω) = ω^b (a ∈ {0, 1, 2}, b ∈ {1, 2})."""
    eins = [Fraction(1), Fraction(0), Fraction(0), Fraction(0), Fraction(0), Fraction(0)]
    alpha = [Fraction(0), Fraction(1), Fraction(0), Fraction(0), Fraction(0), Fraction(0)]
    omega = [Fraction(0), Fraction(0), Fraction(0), Fraction(1), Fraction(0), Fraction(0)]
    omega2 = [Fraction(-1), Fraction(0), Fraction(0), Fraction(-1), Fraction(0), Fraction(0)]
    w_pot = [eins, omega, omega2]
    bild_a = _mul_L(w_pot[a], alpha)
    bild_w = w_pot[b]
    a_pot = [eins, bild_a, _mul_L(bild_a, bild_a)]
    spalten = [_mul_L(eins if w == 0 else bild_w, a_pot[k]) for w in (0, 1) for k in (0, 1, 2)]
    return [[spalten[j][i] for j in range(6)] for i in range(6)]


def _apply_mat(mat, v):
    return [sum(mat[i][j] * v[j] for j in range(6)) for i in range(6)]


def _check_hom(mat):
    """Prüft exakt σ(e_i · e_j) = σ(e_i) · σ(e_j) für alle 36 Paare der Basis."""
    basis = [[Fraction(1 if i == k else 0) for i in range(6)] for k in range(6)]
    ok = 0
    for i in range(6):
        si = _apply_mat(mat, basis[i])
        for j in range(6):
            sj = _apply_mat(mat, basis[j])
            if _apply_mat(mat, _mul_basis(i, j)) == _mul_L(si, sj):
                ok += 1
    return ok


def _nullspace_q(rows, n_cols=6):
    """Exakter Kern einer Matrix über Fraction (Gauß-Elimination), gibt Basisvektoren zurück."""
    m = [list(r) for r in rows]
    pivots, r = [], 0
    for c in range(n_cols):
        piv = next((i for i in range(r, len(m)) if m[i][c] != 0), None)
        if piv is None:
            continue
        m[r], m[piv] = m[piv], m[r]
        inv = Fraction(1, m[r][c])
        m[r] = [x * inv for x in m[r]]
        for i in range(len(m)):
            if i != r and m[i][c] != 0:
                f = m[i][c]
                m[i] = [m[i][j] - f * m[r][j] for j in range(n_cols)]
        pivots.append((r, c))
        r += 1
    piv_cols = {c for _, c in pivots}
    basis = []
    for free in range(n_cols):
        if free in piv_cols:
            continue
        v = [Fraction(0)] * n_cols
        v[free] = Fraction(1)
        for row_idx, col_idx in pivots:
            v[col_idx] = -m[row_idx][free]
        basis.append(v)
    return basis


def cubic_galois():
    """Baut die Galois-Gruppe von x³ − 2 über ℚ exakt aus den sechs Körperautomorphismen von ℚ(∛2, ω).

    Nullstellen sind α₁ = ∛2 (Index 0), α₂ = ω∛2 (Index 1), α₃ = ω²∛2 (Index 2).
    """
    alpha = [Fraction(0), Fraction(1), Fraction(0), Fraction(0), Fraction(0), Fraction(0)]
    omega = [Fraction(0), Fraction(0), Fraction(0), Fraction(1), Fraction(0), Fraction(0)]
    omega2 = [Fraction(-1), Fraction(0), Fraction(0), Fraction(-1), Fraction(0), Fraction(0)]
    wurzeln = [alpha, _mul_L(omega, alpha), _mul_L(omega2, alpha)]
    spez = [("e", 0, 1), ("r", 1, 1), ("r²", 2, 1), ("s", 0, 2), ("sr", 2, 2), ("sr²", 1, 2)]
    matrizen, perms, namen, checks = [], [], [], []
    for name, a, b in spez:
        m = _auto_matrix(a, b)
        perms.append(tuple(wurzeln.index(_apply_mat(m, w)) for w in wurzeln))
        matrizen.append(m)
        namen.append(name)
        checks.append(_check_hom(m))
    return groups.Group.from_perms(perms, "Gal(x³−2)", namen), matrizen, checks


def _fixed_field_name(g, h):
    """Verständlicher Name des Fixkörpers L^H zu einer Untergruppe H von Gal(x³ − 2)."""
    if len(h) == 6:
        return "ℚ"
    if len(h) == 1:
        return "ℚ(∛2, ω)"
    if len(h) == 3:
        return "ℚ(ω)"
    spiegelung = next(x for x in h if x != g.identity)
    fix_idx = next(i for i, img in enumerate(g.perms[spiegelung]) if img == i)
    return ["ℚ(∛2)", "ℚ(ω∛2)", "ℚ(ω²∛2)"][fix_idx]


def correspondence_frame():
    """Hauptsatz der Galois-Theorie an x³ − 2: jede Untergruppe H von Gal(x³ − 2) mit ihrem exakt berechneten
    Fixkörper L^H, Grad [L^H : ℚ], |H| · [L^H : ℚ] und ob H Normalteiler (↔ L^H normale Erweiterung) ist."""
    g, matrizen, _ = cubic_galois()
    zeilen = []
    for h in sorted(g.subgroups(), key=lambda u: (-len(u), sorted(u))):
        gleichungen = []
        for idx in h:
            m = matrizen[idx]
            for i in range(6):
                gleichungen.append([m[i][j] - (Fraction(1) if i == j else Fraction(0)) for j in range(6)])
        grad = len(_nullspace_q(gleichungen, 6))
        normal = g.is_normal(h)
        zeilen.append({
            "Untergruppe H": g.text(h),
            "|H|": len(h),
            "Normalteiler": "ja" if normal else "nein",
            "Fixkörper L^H": _fixed_field_name(g, h),
            "Grad [L^H : ℚ]": grad,
            "|H| · [L^H : ℚ]": len(h) * grad,
            "Erweiterung normal": "ja (Galois)" if normal else "nein",
        })
    return pd.DataFrame(zeilen)
