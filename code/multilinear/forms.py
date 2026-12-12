"""Notebook multilinear: Differentialformen. Eine k-Form ordnet an jedem Punkt k Vektoren eine Zahl zu, linear in
jedem Vektor und antisymmetrisch: ein Element der äußeren Algebra über den Kovektoren dx, dy, dz.

Eine Form ist hier ein Wörterbuch {Indizes der Basisform: Koeffizient}, die Koeffizienten sind Ausdrücke in sympy.
Das Modul wertet Formen auf Vektoren aus, bildet die äußere Ableitung d, zieht Formen mit einer Abbildung zurück
(Pullback) und prüft den Satz von Stokes auf einer Ellipse mit Zahlen. Schritt 7. Keine Daten von außen.
"""
import itertools
import math

import numpy as np
import pandas as pd
import sympy as sp

import exterior
from quotients import de

X, Y, Z, T = sp.symbols("x y z t", real=True)
R, PHI, THETA = sp.symbols("r phi theta", positive=True)
RAUM, EBENE, RAUMZEIT = (X, Y, Z), (X, Y), (T, X, Y, Z)
NAMEN = {X: "x", Y: "y", Z: "z", T: "t", R: "r", PHI: "φ", THETA: "θ"}
HOEHE, HOEHE_TEXT = X ** 2 / 2 + Y, "x²/2 + y"     # Funktion für das Bild: Ihre 1-Form df = x dx + dy hängt vom Punkt ab
WIRBEL = {(0,): -Y, (1,): X}                       # α = −y dx + x dy, die 1-Form für den Satz von Stokes


# ----- Rechnen mit Formen -----
def _sortiert(indizes):
    """Sortiert die Indizes einer Basisform: (Vorzeichen, Indizes). Vorzeichen 0, wenn ein Index doppelt vorkommt."""
    indizes, zeichen = list(indizes), 1
    if len(set(indizes)) < len(indizes):
        return 0, ()
    for i in range(len(indizes)):                  # benachbarte Indizes vertauschen, jede Vertauschung wechselt das Vorzeichen
        for j in range(len(indizes) - 1 - i):
            if indizes[j] > indizes[j + 1]:
                indizes[j], indizes[j + 1], zeichen = indizes[j + 1], indizes[j], -zeichen
    return zeichen, tuple(indizes)


def _sammeln(glieder):
    """Fasst Glieder (Indizes, Koeffizient) zu einer Form zusammen und lässt Nullen weg."""
    form = {}
    for indizes, c in glieder:
        zeichen, sortiert = _sortiert(indizes)
        if zeichen:
            form[sortiert] = form.get(sortiert, 0) + zeichen * c
    form = {i: sp.simplify(c) for i, c in form.items()}
    return {i: c for i, c in form.items() if c != 0}


def wedge(a, b):
    """Keilprodukt zweier Formen."""
    return _sammeln((i + j, c * e) for (i, c), (j, e) in itertools.product(a.items(), b.items()))


def minus(a, b):
    """Differenz zweier Formen."""
    return _sammeln(list(a.items()) + [(i, -c) for i, c in b.items()])


def d(form, koordinaten):
    """Äußere Ableitung: d(f dx_I) = Σ_j ∂f/∂x_j dx_j ∧ dx_I. Aus einer k-Form wird eine (k+1)-Form."""
    return _sammeln(((j,) + i, sp.diff(c, x)) for i, c in form.items() for j, x in enumerate(koordinaten))


def value(form, vektoren, punkt=None):
    """Wert einer k-Form auf k Vektoren: je Basisform die Determinante der zugehörigen Komponenten der Vektoren."""
    m = sp.Matrix([list(v) for v in vektoren])     # Zeile a enthält den Vektor a
    summe = sp.sympify(sum(c * m[:, list(i)].det() for i, c in form.items()))
    return sp.simplify(summe.subs(punkt or {}))


def pullback(form, bilder, neue):
    """Zieht eine Form mit der Abbildung (neue Koordinaten) → (alte Koordinaten) zurück. bilder: {alte Koordinate:
    Ausdruck in den neuen}, in der Reihenfolge der alten Koordinaten. Jede alte Koordinate wird eingesetzt, und
    d(alte Koordinate i) wird Σ_j ∂(Bild i)/∂(neue j) d(neue j)."""
    alte = list(bilder)
    glieder = []
    for i, c in form.items():
        c_neu = sp.sympify(c).subs(bilder, simultaneous=True)
        faktoren = [[((j,), sp.diff(bilder[alte[k]], y)) for j, y in enumerate(neue)] for k in i]
        for auswahl in itertools.product(*faktoren):
            glieder.append((sum((g[0] for g in auswahl), ()), c_neu * sp.Mul(*[g[1] for g in auswahl])))
    return _sammeln(glieder)


def _ausdruck(c):
    """sympy-Ausdruck als Text mit Hochzahlen, Malpunkt und echtem Minuszeichen."""
    s = sp.sstr(sp.factor(c))
    for alt, neu in (("**2", "²"), ("**3", "³"), ("*", "·"), ("phi", "φ"), ("theta", "θ"), (" - ", " − ")):
        s = s.replace(alt, neu)
    return "−" + s[1:] if s.startswith("-") else s


def text(form, koordinaten):
    """Form als Text, etwa '2·x·y dx + x² dy + dz'."""
    if not form:
        return "0"
    stuecke = []
    for i, c in sorted(form.items(), key=lambda t: (len(t[0]), t[0])):
        basis = "∧".join("d" + NAMEN[koordinaten[k]] for k in i)
        c = sp.factor(c)
        summe = c.is_Add                           # eine Summe als Koeffizient bekommt Klammern
        negativ = not summe and c.could_extract_minus_sign()
        betrag = _ausdruck(-c if negativ else c)
        betrag = f"({betrag})" if summe else betrag
        glied = basis if betrag == "1" and basis else betrag if not basis else f"{betrag} {basis}"
        stuecke.append((("−" if negativ else "") + glied) if not stuecke else ((" − " if negativ else " + ") + glied))
    return "".join(stuecke)


# ----- Schritt 7 -----
def degree_frame():
    """Formen im Raum nach Grad: wie viele Vektoren eine k-Form nimmt, worüber man sie integriert, welcher Multivektor
    aus Schritt 5 ihr Gegenstück ist, wie viele Basisformen es gibt und was die äußere Ableitung d dort ist."""
    zeilen = {
        "0-Form": ("Funktion f", "keinen Vektor", "Punkt", "Zahl", "1", "Gradient"),
        "1-Form": ("a dx + b dy + c dz", "1 Vektor", "Kurve", "Vektor", "dx, dy, dz", "Rotation"),
        "2-Form": ("a dx∧dy + b dx∧dz + c dy∧dz", "2 Vektoren", "Fläche", "Bivektor", "dx∧dy, dx∧dz, dy∧dz", "Divergenz"),
        "3-Form": ("f dx∧dy∧dz", "3 Vektoren", "Volumen", "Trivektor", "dx∧dy∧dz", "0 (Grad 4 gibt es nicht)"),
    }
    spalten = ["allgemeine Gestalt", "nimmt", "Integral über", "Gegenstück (Schritt 5)", "Basisformen", "d wirkt als"]
    tabelle = pd.DataFrame(zeilen, index=spalten).T
    tabelle.insert(5, "Anzahl C(3, k)", [math.comb(3, k) for k in range(4)])
    tabelle.index.name = "Grad"
    return tabelle


def pairing_facts(u, v, w):
    """Formen auf Vektoren auswerten: Eine Basisform liest eine Komponente des Multivektors ab, eine allgemeine Form
    ist die Summe über alle Komponenten (Paarung von Form und Multivektor)."""
    zahl = lambda c: de(float(c), "g")
    dxdy, dxdz, dydz, volumen = {(0, 1): 1}, {(0, 2): 1}, {(1, 2): 1}, {(0, 1, 2): 1}
    beta = {(0, 1): 3, (0, 2): -1, (1, 2): 2}
    bivektor = exterior.components(exterior.wedge(u, v), 2)
    summe = sum(beta[i] * c for i, c in zip(sorted(beta), bivektor))
    return pd.Series({
        "dx(u), dy(u), dz(u)": ", ".join(zahl(value({(k,): 1}, [u])) for k in range(3)) + ": die Komponenten von u",
        "(dx∧dy)(u, v) = u₁v₂ − u₂v₁": zahl(value(dxdy, [u, v])),
        "(dx∧dy)(v, u)": zahl(value(dxdy, [v, u])),
        "dx∧dy, dx∧dz, dy∧dz auf (u, v)": ", ".join(zahl(value(f, [u, v])) for f in (dxdy, dxdz, dydz)),
        "Komponenten des Bivektors u ∧ v (Schritt 5)": ", ".join(zahl(c) for c in bivektor),
        "β = 3 dx∧dy − dx∧dz + 2 dy∧dz: β(u, v)": zahl(value(beta, [u, v])),
        "Summe β_I · (u ∧ v)_I": zahl(summe),
        "(dx∧dy∧dz)(u, v, w) und det(u, v, w)": f"{zahl(value(volumen, [u, v, w]))} und {zahl(np.linalg.det(np.array([u, v, w], float).T))}",
    }, name=f"u = {tuple(u)}, v = {tuple(v)}, w = {tuple(w)}")


def maxwell_closed():
    """dF für die Feldstärke F = E_x dx∧dt + … + B_x dy∧dz + B_y dz∧dx + B_z dx∧dy in der Raumzeit: Stimmen die
    Koeffizienten mit div B und rot E + ∂ₜB überein?"""
    e = [sp.Function(f"E{k}")(*RAUMZEIT) for k in "xyz"]
    b = [sp.Function(f"B{k}")(*RAUMZEIT) for k in "xyz"]
    feld = _sammeln([((1, 0), e[0]), ((2, 0), e[1]), ((3, 0), e[2]), ((2, 3), b[0]), ((3, 1), b[1]), ((1, 2), b[2])])
    rot = [sp.diff(e[2], Y) - sp.diff(e[1], Z), sp.diff(e[0], Z) - sp.diff(e[2], X), sp.diff(e[1], X) - sp.diff(e[0], Y)]
    faraday = [rot[k] + sp.diff(b[k], T) for k in range(3)]
    div = sp.diff(b[0], X) + sp.diff(b[1], Y) + sp.diff(b[2], Z)
    erwartet = _sammeln([((2, 3, 0), faraday[0]), ((3, 1, 0), faraday[1]), ((1, 2, 0), faraday[2]), ((1, 2, 3), div)])
    return not minus(d(feld, RAUMZEIT), erwartet)


def derivative_facts():
    """Äußere Ableitung an Beispielen und allgemein: d einer Funktion ist der Gradient, d einer 1-Form die Rotation,
    d einer 2-Form die Divergenz, und zweimal d gibt 0."""
    f = X ** 2 * Y + Z
    df = d({(): f}, RAUM)
    p, q, r = (sp.Function(name)(*RAUM) for name in "PQR")
    eins = {(0,): p, (1,): q, (2,): r}
    rot = _sammeln([((1, 2), sp.diff(r, Y) - sp.diff(q, Z)), ((2, 0), sp.diff(p, Z) - sp.diff(r, X)), ((0, 1), sp.diff(q, X) - sp.diff(p, Y))])
    fluss = _sammeln([((1, 2), p), ((2, 0), q), ((0, 1), r)])
    div = {(0, 1, 2): sp.diff(p, X) + sp.diff(q, Y) + sp.diff(r, Z)}
    ja = lambda ok: "stimmt" if ok else "stimmt nicht"
    return pd.Series({
        "f": _ausdruck(f),
        "df": text(df, RAUM),
        "d(df)": text(d(df, RAUM), RAUM),
        "α = −y dx + x dy": "dα = " + text(d(WIRBEL, EBENE), EBENE),
        "d(P dx + Q dy + R dz) gegen rot(P, Q, R)": ja(not minus(d(eins, RAUM), rot)),
        "d(P dy∧dz + Q dz∧dx + R dx∧dy) gegen div(P, Q, R)": ja(not minus(d(fluss, RAUM), div)),
        "d(d(P dx + Q dy + R dz)), also div rot": text(d(d(eins, RAUM), RAUM), RAUM),
        "Feldstärke F in der Raumzeit: dF = 0": "div B = 0 und rot E + ∂ₜB = 0: " + ja(maxwell_closed()),
    }, name="äußere Ableitung d")


POLAR = {X: R * sp.cos(PHI), Y: R * sp.sin(PHI)}
KUGEL = {X: R * sp.sin(THETA) * sp.cos(PHI), Y: R * sp.sin(THETA) * sp.sin(PHI), Z: R * sp.cos(THETA)}


def pullback_facts(a, u, v):
    """Pullback: Eine Abbildung schiebt Vektoren nach vorn und zieht Formen zurück, der Wert bleibt gleich. Für eine
    Matrix A ist das die transponierte Matrix der Unterdeterminanten aus Schritt 6, für einen Wechsel der Koordinaten
    entsteht die Determinante der Jacobi-Matrix."""
    a = np.asarray(a, float)
    u, v = np.asarray(u, float), np.asarray(v, float)
    neu = sp.symbols("y1:4", real=True)
    linear = {alt: sum(sp.nsimplify(a[i, j]) * neu[j] for j in range(3)) for i, alt in enumerate(RAUM)}
    dxdy = {(0, 1): 1}
    gezogen = pullback(dxdy, linear, neu)
    komponenten = np.array([float(gezogen.get(i, 0)) for i in itertools.combinations(range(3), 2)])
    erwartet = exterior.compound(a, 2).T @ np.array([1.0, 0.0, 0.0])
    polar_wirbel = pullback(WIRBEL, POLAR, (R, PHI))
    vertauscht = minus(d(polar_wirbel, (R, PHI)), pullback(d(WIRBEL, EBENE), POLAR, (R, PHI)))
    return pd.Series({
        "ω = dx∧dy, A aus Schritt 6: ω(Au, Av)": de(float(value(dxdy, [a @ u, a @ v])), "g"),
        "zurückgezogene Form: (A*ω)(u, v)": de(float(value(gezogen, [u, v])), "g"),
        "Komponenten von A*ω gegen Λ²(A)ᵀ·ω": de(np.abs(komponenten - erwartet).max(), ".1e"),
        "dx∧dy in Polarkoordinaten": text(pullback(dxdy, POLAR, (R, PHI)), (R, PHI)),
        "dx∧dy∧dz in Kugelkoordinaten": text(pullback({(0, 1, 2): 1}, KUGEL, (R, THETA, PHI)), (R, THETA, PHI)),
        "α = −y dx + x dy in Polarkoordinaten": text(polar_wirbel, (R, PHI)),
        "d(Pullback von α) − Pullback von dα": text(vertauscht, (R, PHI)),
    }, name="Pullback")


def _rand(form, a, b, punkte):
    """∮ der 1-Form über die Ellipse x = a cos s, y = b sin s (Trapezregel, für periodische Funktionen sehr genau)."""
    s = sp.symbols("s", real=True)
    kurve = pullback(form, {X: a * sp.cos(s), Y: b * sp.sin(s)}, (s,))
    werte = sp.lambdify(s, kurve.get((0,), 0), "numpy")(np.linspace(0, 2 * np.pi, punkte, endpoint=False))
    return float(np.mean(werte * np.ones(punkte)) * 2 * np.pi)


def _flaeche(form, a, b, punkte):
    """∫ der 2-Form über die Ellipsenfläche, gerechnet mit der zurückgezogenen Form in x = a r cos φ, y = b r sin φ."""
    innen = pullback(form, {X: a * R * sp.cos(PHI), Y: b * R * sp.sin(PHI)}, (R, PHI))
    knoten, gewichte = np.polynomial.legendre.leggauss(40)
    radien, gewichte = (knoten + 1) / 2, gewichte / 2                    # Gauß-Legendre auf [0, 1]
    winkel = np.linspace(0, 2 * np.pi, punkte, endpoint=False)
    f = sp.lambdify((R, PHI), innen.get((0, 1), 0), "numpy")
    werte = f(radien[:, None], winkel[None, :]) * np.ones((len(radien), punkte))
    return float((gewichte[:, None] * werte).sum() * 2 * np.pi / punkte)


def stokes_values(halbachsen, form=None, punkte=400):
    """Beide Seiten des Satzes von Stokes für eine 1-Form auf der Ellipse mit diesen Halbachsen."""
    form = WIRBEL if form is None else form
    a, b = halbachsen
    return _rand(form, a, b, punkte), _flaeche(d(form, EBENE), a, b, punkte)


def stokes_frame(halbachsen):
    """Satz von Stokes auf einer Ellipse: das Integral einer 1-Form über den Rand gegen das Integral ihrer Ableitung
    über die Fläche, für drei 1-Formen."""
    a, b = halbachsen
    formen = [WIRBEL, d({(): X ** 2 * Y}, EBENE), {(0,): -Y ** 3, (1,): X ** 3}]
    zeilen = {}
    for form in formen:
        rand, innen = stokes_values(halbachsen, form)
        zeilen[text(form, EBENE)] = {"dα": text(d(form, EBENE), EBENE), "Rand: ∮ α": de(rand + 0.0, ".3f").replace("−0,000", "0,000"),
                                     "Fläche: ∫ dα": de(innen + 0.0, ".3f").replace("−0,000", "0,000"), "Differenz": de(abs(rand - innen), ".0e")}
    tabelle = pd.DataFrame(zeilen).T
    tabelle.index.name = f"1-Form α auf der Ellipse {de(a, 'g')} × {de(b, 'g')}"
    return tabelle
