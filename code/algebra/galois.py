"""Notebook algebra: Galois-Theorie — Symmetrien von Nullstellen, Hauptsatz und Auflösbarkeit.

Die Symmetrien der Nullstellen eines Polynoms, die alle Rechenregeln (+ und ·) erhalten, bilden seine Galois-Gruppe.
Dieses Modul rechnet das Grundbeispiel x³ − 2 = 0 im Zerfällungskörper ℚ(∛2, ω) exakt über den rationalen Zahlen durch
(alle sechs Automorphismen, ihre Gruppe S₃ und alle sechs Fixkörper des Hauptsatzes), prüft die Auflösbarkeit von S₂
bis S₅ sowie der Frobenius-Gruppe F₂₀ über die Kommutatorreihe, beweist über die Konjugationsklassen von A₅, dass A₅
keinen echten Normalteiler hat, und bestimmt mit Schritt 9 (Faktorisierung modulo p nach Dedekind) die Galois-Gruppe
konkreter Grad-5-Polynome wie x⁵ − 4x + 2. Schritt 12 des Notebooks. Keine Daten von außen.
"""
from fractions import Fraction
import itertools

import numpy as np
import pandas as pd

import fields
import groups

HOCH = groups.HOCH
TIEF = groups.TIEF

# ----- Exakte Arithmetik im Zerfällungskörper L = ℚ(∛2, ω) von x³ − 2 -----
# Basis: e₀=1, e₁=α, e₂=α², e₃=ω, e₄=ωα, e₅=ωα² mit α = ∛2 (α³ = 2) und ω² = −1 − ω.
BASIS_NAMEN = ["1", "∛2", "∛4", "ω", "ω∛2", "ω∛4"]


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


def cubic_facts():
    """Prüfzahlen zu Gal(ℚ(∛2, ω)/ℚ): 6 Automorphismen, alle Basisprodukte erhalten, isomorph zu S₃, Hauptsatz."""
    g, _, checks = cubic_galois()
    tafel = correspondence_frame()
    return pd.Series({
        "Polynom": "x³ − 2 (Eisenstein p = 2: irreduzibel)",
        "Zerfällungskörper": "L = ℚ(∛2, ω), Grad [L : ℚ] = 6",
        "Körperautomorphismen": f"{g.order} ({sum(checks)} von {36 * g.order} Basisprodukten exakt)",
        "Galois-Gruppe isomorph zu": "S₃ (und D₃)" if groups.isomorphism(g, groups.symmetric(3)) is not None else "nein",
        "Untergruppen ↔ Zwischenkörper": f"{len(tafel)} ↔ {len(tafel)}, Produkt überall {int(tafel['|H| · [L^H : ℚ]'].min())}",
        "Wurzelturm über Normalteiler": "S₃ ▷ A₃ ▷ {e}  (Z₂, Z₃ ↔ √−3, ∛2)",
    }, name="x³ − 2")


# ----- Auflösbarkeit: Kommutatorreihe und Einfachheit von A₅ -----
def subgroup_as_group(g, h, name=None):
    """Macht aus einer Untergruppe H (Menge von Elementnummern) eine eigene Group."""
    elemente = sorted(h)
    wo = {x: i for i, x in enumerate(elemente)}
    table = [[wo[int(g.table[a, b])] for b in elemente] for a in elemente]
    return groups.Group(table, [g.names[x] for x in elemente], name or f"H({len(h)})",
                        [g.perms[x] for x in elemente] if g.perms is not None else None)


def commutator_subgroup(g, h=None):
    """Kommutator-Untergruppe [H, H], erzeugt von allen a·b·a⁻¹·b⁻¹ mit a, b ∈ H."""
    menge = sorted(range(g.order) if h is None else h)
    comms = set()
    for a in menge:
        ia = int(g.inv[a])
        for b in menge:
            ib = int(g.inv[b])
            comms.add(int(g.table[g.table[g.table[a, b], ia], ib]))
    return g.generate(comms)


def derived_series(g):
    """Kommutatorreihe G = G⁽⁰⁾ ▷ G⁽¹⁾ ▷ G⁽²⁾ ▷ … bis sie nicht mehr kleiner wird.

    Eine Gruppe ist genau dann auflösbar, wenn die Reihe bei {e} (Ordnung 1) ankommt.
    """
    reihe = [frozenset(range(g.order))]
    while True:
        nxt = commutator_subgroup(g, reihe[-1])
        if nxt == reihe[-1]:
            break
        reihe.append(nxt)
    return reihe


def frobenius_20():
    """Frobenius-Gruppe F₂₀ = Z₅ ⋊ Z₄ (Ordnung 20): die Galois-Gruppe von x⁵ − 2 über ℚ.

    Erzeugt durch den 5-Zyklus (1 2 3 4 5) (Multiplikation mit ζ₅) und den 4-Zyklus (2 3 5 4) (ζ₅ ↦ ζ₅²).
    """
    z5, z4 = (1, 2, 3, 4, 0), (0, 2, 4, 1, 3)
    perms = sorted(groups.closure([z5, z4]), key=lambda p: (sum(i != x for i, x in enumerate(p)), p))
    return groups.Group.from_perms(perms, "F₂₀")


def _quotient_name(q):
    """Erkennt kleine abelsche Faktorgruppen für die Tabelle (Z₂, Z₃, Z₄, Z₅, Z₂×Z₂)."""
    if q.order == 1:
        return "{e}"
    for k in (2, 3, 4, 5):
        if q.order == k and groups.isomorphism(q, groups.cyclic(k)) is not None:
            return "Z" + str(k).translate(TIEF)
    if q.order == 4 and groups.isomorphism(q, groups.direct_product(groups.cyclic(2), groups.cyclic(2))) is not None:
        return "Z₂×Z₂"
    return f"Ordnung {q.order}"


def solvability_frame():
    """Kommutatorreihen von S₂, S₃, S₄, F₂₀ (auflösbar) gegen S₅ (bleibt bei A₅ stecken)."""
    kandidaten = [
        ("S₂ (Grad 2, allgemein)", groups.symmetric(2)),
        ("S₃ (Grad 3, allgemein)", groups.symmetric(3)),
        ("S₄ (Grad 4, allgemein)", groups.symmetric(4)),
        ("F₂₀ (x⁵ − 2, speziell)", frobenius_20()),
        ("S₅ (Grad 5, allgemein)", groups.symmetric(5)),
    ]
    zeilen = {}
    for titel, g in kandidaten:
        reihe = derived_series(g)
        ordnungen = [len(h) for h in reihe]
        quotienten = []
        for a, b in zip(reihe, reihe[1:]):
            ga = subgroup_as_group(g, a)
            wo = {x: i for i, x in enumerate(sorted(a))}
            hb = frozenset(wo[x] for x in b)
            quotienten.append(_quotient_name(ga.quotient(hb)))
        aufloesbar = ordnungen[-1] == 1
        zeilen[titel] = {
            "Ordnung": g.order,
            "Kommutatorreihe": " → ".join(map(str, ordnungen)) + ("" if aufloesbar else " (fest bei A₅)"),
            "abelsche Faktoren": ", ".join(quotienten) if aufloesbar else f"{quotienten[0]}, dann fest bei A₅",
            "auflösbar": "ja" if aufloesbar else "nein",
        }
    return pd.DataFrame(zeilen).T


def a5_simplicity_data():
    """Beweis, dass A₅ einfach ist (keinen echten Normalteiler hat), allein aus Konjugationsklassen und Lagrange.

    Jeder Normalteiler von A₅ ist eine Vereinigung voller Konjugationsklassen, die {e} enthält, und seine Größe muss
    60 teilen. Wir prüfen alle 2⁴ = 16 Teilsummen aus {1} + {12, 12, 15, 20}.
    """
    a5 = groups.alternating(5)
    groessen = sorted(len(k) for k in a5.conjugacy_classes())
    rest = groessen[1:]
    teiler = [d for d in range(1, a5.order + 1) if a5.order % d == 0]
    summen = sorted({1 + sum(sub) for r in range(len(rest) + 1) for sub in itertools.combinations(rest, r)})
    echte_treffer = [s for s in summen if 1 < s < a5.order and a5.order % s == 0]
    return {"order": a5.order, "class_sizes": groessen, "divisors": teiler, "sums": summen, "proper_hits": echte_treffer}


# ----- Konkretes Grad-5-Polynom über Dedekind (Faktorisierung mod p aus fields.py) -----
def _poly_gcd(a, b, p):
    while b:
        a, b = b, fields.poly_mod(a, b, p)
    if not a:
        return ()
    inv = pow(a[-1], -1, p)
    return tuple((c * inv) % p for c in a)


def _poly_div(a, b, p):
    """Quotient a / b über GF(p), wenn b teilt a."""
    r, q = list(a), []
    inv = pow(b[-1], -1, p)
    while len(r) >= len(b):
        faktor = r[-1] * inv % p
        q.append(faktor)
        for i, x in enumerate(b):
            r[len(r) - len(b) + i] = (r[len(r) - len(b) + i] - faktor * x) % p
        r.pop()
    return fields.poly_trim(list(reversed(q)))


def factor_degrees_mod_p(coeffs, p):
    """Grade der irreduziblen Faktoren von f(x) über GF(p) (None bei mehrfachen Faktoren / Verzweigung)."""
    f = fields.poly_trim([c % p for c in coeffs])
    if len(f) != len(coeffs):
        return None
    deriv = fields.poly_trim([(i * c) % p for i, c in enumerate(f)][1:])
    if len(_poly_gcd(f, deriv, p)) > 1:
        return None
    grade, rest = [], f
    for d in range(1, len(rest)):
        if len(rest) - 1 < 2 * d:
            if len(rest) > 1:
                grade.append(len(rest) - 1)
            break
        for irred in fields.irreducible(p, d):
            while len(rest) > d and fields.poly_mod(rest, irred, p) == ():
                rest = _poly_div(rest, irred, p)
                grade.append(d)
    return tuple(sorted(grade))


def poly_str_int(coeffs):
    """Ganzzahliges Polynom (niedrigster Grad zuerst) lesbar als Text: x⁵ − 4x + 2."""
    teile = []
    for grad in range(len(coeffs) - 1, -1, -1):
        c = coeffs[grad]
        if not c:
            continue
        vorz, betrag = ("−" if c < 0 else "+"), abs(c)
        kern = "" if grad == 0 else "x" + ("" if grad == 1 else str(grad).translate(HOCH))
        zahl = "" if (betrag == 1 and grad > 0) else str(betrag)
        teile.append((("−" if c < 0 else "") + zahl + kern) if not teile else f" {vorz} {zahl}{kern}")
    return "".join(teile) or "0"


def quintic_analysis(coeffs, primzahlen=(2, 3, 5, 7)):
    """Analysiert ein normiertes Grad-5-Polynom über ℚ: Nullstellen in ℂ, Faktorisierung modulo p (Dedekind) und
    Nachweis von Gal(f) = S₅, wenn ein 5-Zyklus und eine Transposition auftreten."""
    wurzeln = np.roots(list(reversed(coeffs)))
    reell = sorted([w.real for w in wurzeln if abs(w.imag) < 1e-7])
    komplex = sorted([w for w in wurzeln if abs(w.imag) >= 1e-7], key=lambda z: (round(z.real, 5), -z.imag))
    mod_typen = {p: factor_degrees_mod_p(coeffs, p) for p in primzahlen}
    hat_5 = any(t == (5,) for t in mod_typen.values() if t is not None)
    trans_quelle = []
    if len(reell) == 3 and len(komplex) == 2:
        trans_quelle.append("komplexe Konjugation")
    for p, t in mod_typen.items():
        if t in ((2, 3), (1, 1, 1, 2)):
            trans_quelle.append(f"mod {p}: {t}")
    erzeugt = len(groups.closure([(1, 2, 3, 4, 0), (0, 1, 2, 4, 3)])) if (hat_5 and trans_quelle) else None
    return {
        "name": poly_str_int(coeffs),
        "roots": wurzeln,
        "real": reell,
        "complex": komplex,
        "mod_types": mod_typen,
        "has_5_cycle": hat_5,
        "transposition_sources": trans_quelle,
        "generated_order": erzeugt,
    }


def quintic_frame(polynome, primzahlen=(2, 3, 5, 7)):
    """Vergleichstabelle mehrerer Grad-5-Polynome: reelle/komplexe Nullstellen, Zerlegung mod p, Galois-Gruppe."""
    zeilen = {}
    for coeffs in polynome:
        info = quintic_analysis(coeffs, primzahlen)
        eintrag = {"reell / komplex": f"{len(info['real'])} / {len(info['complex'])}"}
        for p in primzahlen:
            t = info["mod_types"][p]
            eintrag[f"mod {p}"] = "verzweigt" if t is None else "+".join(map(str, t))
        if info["generated_order"] == 120:
            eintrag["Galois-Gruppe"] = "S₅ (120, nicht auflösbar)"
        elif coeffs == (-2, 0, 0, 0, 0, 1):
            eintrag["Galois-Gruppe"] = "F₂₀ (20, auflösbar: ⁵√2)"
        else:
            eintrag["Galois-Gruppe"] = "echte Untergruppe von S₅"
        zeilen[info["name"]] = eintrag
    return pd.DataFrame(zeilen).T


def a5_text():
    """Fasst den Beweis für A₅ und das konkrete Grad-5-Beispiel in zwei Sätzen zusammen."""
    d = a5_simplicity_data()
    return (f"A₅ hat 60 Elemente in fünf Konjugationsklassen der Größen {', '.join(map(str, d['class_sizes']))}. "
            f"Alle 16 Teilsummen mit der 1 ergeben die {len(d['sums'])} Werte {', '.join(map(str, d['sums']))}: "
            f"Keine echte Summe zwischen 1 und 60 teilt 60 ({len(d['proper_hits'])} Treffer), "
            f"also hat A₅ keinen echten Normalteiler. Ein 5-Zyklus und eine Transposition erzeugen "
            f"{len(groups.closure([(1, 2, 3, 4, 0), (0, 1, 2, 4, 3)]))} Permutationen, also ganz S₅.")
