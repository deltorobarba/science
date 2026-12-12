"""Notebook multilinear: Geometric Algebra. Das geometrische Produkt zweier Vektoren ist uv = u·v + u∧v.

Gerechnet wird in der Clifford-Algebra aus quotients.py mit einer Basis aus zueinander senkrechten Vektoren (Relationen
e_i e_i = ±1, e_j e_i = −e_i e_j). Das Modul trennt ein Produkt nach Graden, teilt durch Vektoren, vergleicht kleine
Clifford-Algebren mit komplexen Zahlen, Quaternionen und Pauli-Matrizen, spiegelt und dreht mit dem Sandwich-Produkt
und zerlegt eine orthogonale Matrix in Spiegelungen. Schritte 8 und 9. Keine Daten von außen.
"""
import itertools
import math

import numpy as np
import pandas as pd

import quotients
from quotients import de

PAULI = [np.array([[0, 1], [1, 0]], dtype=complex), np.array([[0, -1j], [1j, 0]]), np.array([[1, 0], [0, -1]], dtype=complex)]


def _zeile(x, fmt="g"):
    return "(" + ", ".join(de(c, fmt) for c in x) + ")"


def _rund(element, stellen=10):
    """Koeffizienten runden, ganze Zahlen als ganze Zahlen (für die Ausgabe)."""
    def f(c):
        c = round(float(c), stellen)
        return int(c) if c == int(c) else c
    return element.abbilden(f)


def algebra(signatur):
    """Clifford-Algebra zu einer Liste von Quadraten der Basisvektoren, z. B. [1, 1, 1] oder [1, −1, −1, −1]."""
    return quotients.clifford(list(signatur))


def reverse(x):
    """Umkehrung: die Faktoren jedes Monoms in umgekehrter Reihenfolge. Ein Monom vom Grad k bekommt das Vorzeichen (−1)^(k(k−1)/2)."""
    return x.alg.element({w: c * (-1) ** (len(w) * (len(w) - 1) // 2) for w, c in x.teile.items()})


def wedge(a, b):
    """Keilprodukt in der Clifford-Algebra: vom Produkt der Teile mit Grad r und s der Teil mit Grad r + s."""
    summe = a.alg.element({})
    for r, s in itertools.product(a.grade(), b.grade()):
        summe = summe + (a.grad(r) * b.grad(s)).grad(r + s)
    return summe


def inverse(x):
    """Inverses eines Vektors oder eines Produkts von Vektoren: x̃ / (x x̃), wenn x x̃ eine Zahl ist."""
    norm = x * reverse(x)
    if norm.grade() != [0]:
        raise ValueError("x·x̃ ist keine Zahl: kein Produkt von Vektoren")
    return reverse(x) / norm.skalar()


def vector_components(x):
    return np.array([x.teile.get((i,), 0) for i in range(x.alg.n)], dtype=float)


def exp_bivector(b, glieder=40):
    """Exponentialreihe eines Bivektors in der Algebra."""
    summe, potenz = b.alg.eins(), b.alg.eins()
    for k in range(1, glieder):
        potenz = potenz * b / k
        summe = summe + potenz
    return summe


def sandwich_matrix(versor):
    """Matrix der Abbildung x → ± V x V⁻¹ auf Vektoren (Minus bei einer ungeraden Zahl von Spiegelungen)."""
    alg = versor.alg
    zeichen = -1 if versor.grade()[0] % 2 else 1
    invers = inverse(versor)
    return np.array([vector_components(zeichen * versor * alg.e(i) * invers) for i in range(alg.n)]).T


# ----- Schritt 8 -----
def product_facts(u, v):
    """Das geometrische Produkt zweier Vektoren: symmetrischer Teil Skalarprodukt, antisymmetrischer Teil Keilprodukt."""
    alg = quotients.clifford([1] * len(u), namen=["a", "b", "c"][:len(u)] if len(u) <= 3 else None)
    a, b = alg.vektor(u), alg.vektor(v)
    ab, ba = a * b, b * a
    winkel = math.degrees(math.acos(np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v))))
    flaeche = math.sqrt(sum(c * c for w, c in ab.teile.items() if len(w) == 2))
    return pd.Series({
        "uv": str(ab),
        "vu": str(ba),
        "(uv + vu)/2 = u·v": str(_rund((ab + ba) / 2)),
        "(uv − vu)/2 = u∧v": str(_rund((ab - ba) / 2)),
        "(uv)(vu) = |u|²|v|²": str(ab * ba),
        "(u·v)² + |u∧v|²": de(ab.skalar() ** 2 + flaeche ** 2, "g"),
        "Winkel aus den beiden Teilen von uv": de(math.degrees(math.atan2(flaeche, ab.skalar())), ".2f") + "°",
        "Winkel zwischen u und v": de(winkel, ".2f") + "°",
        "u⁻¹ = u/|u|²": str(_rund(inverse(a))),
        "u⁻¹ u": str(_rund(inverse(a) * a)),
    }, name=f"u = {tuple(u)}, v = {tuple(v)}")


def division_facts(seed=3):
    """Durch einen Vektor teilen: Aus a und dem Produkt ax kommt x zurück; aus a·x oder a∧x allein nicht."""
    alg = quotients.clifford([1, 1], namen=["e₁", "e₂"])
    produkt = 3 * alg.eins() + 2 * alg.e(0, 1)
    x = inverse(alg.e(0)) * produkt
    rng = np.random.default_rng(seed)
    g3 = algebra([1, 1, 1])
    a, y = rng.normal(size=(2, 3))
    zurueck = inverse(g3.vektor(a)) * (g3.vektor(a) * g3.vektor(y))
    return pd.Series({
        "Beispiel: a = e₁, ax = 3 + 2·e₁e₂": "x = a⁻¹(ax) = " + str(x),
        "Probe: a·x": str(alg.e(0) * x),
        "zufällige a, x im Raum: |a⁻¹(ax) − x|": de((zurueck - g3.vektor(y)).betrag(), ".1e"),
        "Lösungen x von a·x = 3 allein (n = 3)": "eine Ebene (2 freie Zahlen)",
        "Lösungen x von a∧x = B allein (n = 3)": "eine Gerade (1 freie Zahl)",
    }, name="Division")


def _quadrate(alg):
    """Quadrate aller Basiselemente: Zahl der +1 und der −1."""
    plus = minus = 0
    for k in range(alg.n + 1):
        for w in alg.basis(k):
            q = (alg.e(*w) * alg.e(*w)).skalar()
            plus, minus = plus + (q == 1), minus + (q == -1)
    return plus, minus


def _quaternionen(alg, i, j, k):
    eins = alg.eins()
    return all([i * i == -eins, j * j == -eins, k * k == -eins, i * j == k, j * k == i, k * i == j, i * j * k == -eins])


def pauli_check():
    """Vergleicht alle 64 Produkte der Basiselemente von Cl(3) mit den Produkten der Pauli-Matrizen."""
    alg = algebra([1, 1, 1])

    def matrix(element):
        m = np.zeros((2, 2), dtype=complex)
        for w, c in element.teile.items():
            teil = np.eye(2, dtype=complex)
            for i in w:
                teil = teil @ PAULI[i]
            m += c * teil
        return m
    woerter = [w for k in range(4) for w in alg.basis(k)]
    gleich = sum(np.allclose(matrix(alg.e(*a) * alg.e(*b)), matrix(alg.e(*a)) @ matrix(alg.e(*b))) for a in woerter for b in woerter)
    bilder = np.array([np.concatenate([matrix(alg.e(*w)).real.ravel(), matrix(alg.e(*w)).imag.ravel()]) for w in woerter])
    return gleich, len(woerter) ** 2, np.linalg.matrix_rank(bilder), matrix(alg.e(0, 1, 2))


def signature_frame():
    """Kleine Clifford-Algebren und was sie sind: Vorzeichen der Quadrate, bekannte Zahlbereiche als Probe."""
    c01, c02, c20, c30, c13 = algebra([-1]), algebra([-1, -1]), algebra([1, 1]), algebra([1, 1, 1]), algebra([1, -1, -1, -1])
    komplex = c01.e(0) * c01.e(0) == -c01.eins()
    quat = _quaternionen(c02, c02.e(0), c02.e(1), c02.e(0, 1))
    eben = c20.e(0, 1) * c20.e(0, 1) == -c20.eins()
    gerade = _quaternionen(c30, c30.e(2, 1), c30.e(0, 2), c30.e(1, 0))
    gleich, alle, rang, pseudo = pauli_check()
    i_zentral = all(c30.e(0, 1, 2) * c30.e(i) == c30.e(i) * c30.e(0, 1, 2) for i in range(3))
    zeilen = [
        ("Cl(0, 1)", c01, "komplexe Zahlen", f"e₁² = −1: {'ja' if komplex else 'nein'}"),
        ("Cl(0, 2)", c02, "Quaternionen", f"i = e₁, j = e₂, k = e₁e₂ mit ij = k, ijk = −1: {'ja' if quat else 'nein'}"),
        ("Cl(2, 0)", c20, "reelle 2×2-Matrizen", f"(e₁e₂)² = −1: {'ja' if eben else 'nein'}"),
        ("Cl(3, 0)", c30, "Pauli-Matrizen", f"{gleich} von {alle} Produkten wie σ, Rang {rang}"),
        ("Cl(1, 3)", c13, "Raumzeit-Algebra (Dirac-Matrizen)", "siehe Schritt 10"),
    ]
    tabelle = pd.DataFrame([{"Algebra": name, "Dimension": 2 ** alg.n, "Quadrate +1": _quadrate(alg)[0], "Quadrate −1": _quadrate(alg)[1],
                             "bekannt als": bekannt, "Probe": probe} for name, alg, bekannt, probe in zeilen]).set_index("Algebra")
    text = (f"Cl(3, 0): In der Darstellung durch Pauli-Matrizen ist e₁e₂e₃ die Matrix {de(pseudo[0, 0].imag, 'g')}·i·1; es vertauscht mit allen "
            f"Vektoren: {'ja' if i_zentral else 'nein'}. Die imaginäre Einheit i der Quantenmechanik entspricht hier dem Volumenelement. "
            f"Die drei Bivektoren e₃e₂, e₁e₃, e₂e₁ erfüllen die Relationen der Quaternionen i, j, k (ij = k, ijk = −1): {'ja' if gerade else 'nein'}.")
    return tabelle, text


def table(signatur=(1, 1, 1)):
    """Multiplikationstafel der Basiselemente: Vorzeichen und Ergebnis."""
    alg = algebra(signatur)
    woerter = [w for k in range(alg.n + 1) for w in alg.basis(k)]
    zeichen = np.zeros((len(woerter), len(woerter)), dtype=int)
    texte = [["" for _ in woerter] for _ in woerter]
    for (i, a), (j, b) in itertools.product(enumerate(woerter), repeat=2):
        (wort, c), = (alg.e(*a) * alg.e(*b)).teile.items()
        zeichen[i, j], texte[i][j] = c, ("−" if c < 0 else "") + alg.wort(wort)
    return [alg.wort(w) for w in woerter], zeichen, texte


# ----- Schritt 9 -----
def rodrigues(achse, winkel):
    """Drehmatrix im Raum um eine Achse (Winkel in Radiant), zum Vergleich."""
    n = np.asarray(achse, float) / np.linalg.norm(achse)
    k = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
    return np.eye(3) + math.sin(winkel) * k + (1 - math.cos(winkel)) * k @ k


def reflection_facts(n, x):
    """Spiegelung an der Ebene senkrecht zu n: x → −n x n, gegen die Householder-Matrix 1 − 2 n nᵀ."""
    n, x = np.asarray(n, float), np.asarray(x, float)
    n = n / np.linalg.norm(n)
    alg = algebra([1] * len(n))
    bild = vector_components(-alg.vektor(n) * alg.vektor(x) * alg.vektor(n))
    householder = (np.eye(len(n)) - 2 * np.outer(n, n)) @ x
    return pd.Series({
        "x": _zeile(x),
        "−n x n": _zeile(bild, ".3f"),
        "(1 − 2 n nᵀ) x (Householder)": _zeile(householder, ".3f"),
        "Anteil entlang n vorher, nachher": f"{de(x @ n, '.3f')}, {de(bild @ n, '.3f')}",
        "Länge vorher, nachher": f"{de(np.linalg.norm(x), '.3f')}, {de(np.linalg.norm(bild), '.3f')}",
    }, name="Spiegelung")


def rotor(n1, n2):
    """Rotor aus zwei Spiegelungen, erst an n1, dann an n2: R = n2 n1. Dreht um das Doppelte des Winkels dazwischen."""
    n1, n2 = np.asarray(n1, float) / np.linalg.norm(n1), np.asarray(n2, float) / np.linalg.norm(n2)
    alg = algebra([1] * len(n1))
    return alg.vektor(n2) * alg.vektor(n1)


def rotation_frame(dimensionen, grad=25, seed=5):
    """Dieselbe Formel R x R̃ in jeder Dimension: zwei Spiegel im Winkel grad, Probe der Drehung um das Doppelte."""
    rng = np.random.default_rng(seed)
    zeilen = {}
    for n in dimensionen:
        q, _ = np.linalg.qr(rng.normal(size=(n, n)))
        n1, quer = q[:, 0], q[:, 1]
        n2 = math.cos(math.radians(grad)) * n1 + math.sin(math.radians(grad)) * quer
        r = rotor(n1, n2)
        m = sandwich_matrix(r)
        gedreht = math.degrees(math.acos(np.clip(n1 @ m @ n1, -1, 1)))
        fest = max((np.abs(m @ q[:, k] - q[:, k]).max() for k in range(2, n)), default=0.0)
        zeilen[n] = {"Zahlen im Rotor": len(r.teile), "Zahlen in der Matrix": n * n, "Drehwinkel in der Ebene": de(gedreht, ".2f") + "°",
                     "RᵀR − 1": de(np.abs(m.T @ m - np.eye(n)).max(), ".0e"), "senkrecht zur Ebene bewegt": de(fest, ".0e"),
                     "det": de(np.linalg.det(m), ".3f")}
    tabelle = pd.DataFrame(zeilen).T
    tabelle.index.name = "Dimension"
    return tabelle


def rotor_facts(n1, n2, n3):
    """Im Raum: Rotor gegen Rodrigues-Matrix, Rotor als Exponential eines Bivektors, Hintereinanderausführung, R und −R."""
    r = rotor(n1, n2)
    alg = r.alg
    a, b = np.asarray(n1, float) / np.linalg.norm(n1), np.asarray(n2, float) / np.linalg.norm(n2)
    halber = math.acos(np.clip(a @ b, -1, 1))
    achse = np.cross(a, b)
    ebene = wedge(alg.vektor(a), alg.vektor(b)) / math.sin(halber)           # Einheitsbivektor der Drehebene, von n1 nach n2
    s = rotor(n2, n3)
    return pd.Series({
        "Winkel zwischen den Spiegeln, Drehwinkel": f"{de(math.degrees(halber), '.2f')}°, {de(2 * math.degrees(halber), '.2f')}°",
        "R = n₂n₁": str(_rund(r, 4)),
        "R x R̃ gegen die Rodrigues-Matrix": de(np.abs(sandwich_matrix(r) - rodrigues(achse, 2 * halber)).max(), ".1e"),
        "R gegen exp(−θ B/2), B Einheitsfläche der Ebene": de((r - exp_bivector(ebene * (-halber))).betrag(), ".1e"),
        "R R̃": str(_rund(r * reverse(r))),
        "Matrix von S·R gegen Produkt der Matrizen": de(np.abs(sandwich_matrix(s * r) - sandwich_matrix(s) @ sandwich_matrix(r)).max(), ".1e"),
        "Matrix von −R gegen Matrix von R": de(np.abs(sandwich_matrix(-r) - sandwich_matrix(r)).max(), ".1e"),
    }, name="Rotor im Raum")


def reflections(m, tol=1e-12):
    """Zerlegt eine orthogonale Matrix in höchstens n Spiegelungen (Cartan-Dieudonné, wie Householder-QR):
    gibt die Einheitsvektoren n_1, …, n_k mit M = H(n_1) · … · H(n_k)."""
    m = np.asarray(m, float).copy()
    n, normalen = len(m), []
    for i in range(n):
        differenz = m[:, i] - np.eye(n)[:, i]
        if np.linalg.norm(differenz) < tol:
            continue
        normale = differenz / np.linalg.norm(differenz)
        m = (np.eye(n) - 2 * np.outer(normale, normale)) @ m
        normalen.append(normale)
    return normalen


def reflection_frame(dimensionen, seed=7):
    """Jede orthogonale Matrix ist ein Produkt von höchstens n Spiegelungen; als Produkt von Vektoren ein Versor."""
    rng = np.random.default_rng(seed)
    zeilen = {}
    for n in dimensionen:
        for art in ("Drehung", "mit Spiegelung"):
            q, _ = np.linalg.qr(rng.normal(size=(n, n)))
            if (np.linalg.det(q) < 0) != (art == "mit Spiegelung"):
                q[:, 0] = -q[:, 0]
            normalen = reflections(q)
            alg = algebra([1] * n)
            versor = alg.eins()
            for normale in normalen:
                versor = versor * alg.vektor(normale)
            zeilen[f"n = {n}, {art}"] = {"det": de(np.linalg.det(q), ".0f"), "Spiegelungen": len(normalen),
                                         "Grade im Produkt der Normalen": ", ".join(str(g) for g in _rund(versor, 9).grade()),
                                         "Versor gegen Matrix": de(np.abs(sandwich_matrix(versor) - q).max(), ".0e")}
    return pd.DataFrame(zeilen).T


def bivector_brackets():
    """Bivektoren bilden unter dem Kommutator eine Lie-Algebra: im Raum die der Drehungen."""
    alg = quotients.clifford([1, 1, 1])
    t = {"T_x": alg.e(2, 1) / 2, "T_y": alg.e(0, 2) / 2, "T_z": alg.e(1, 0) / 2}

    def name(element):
        for n, b in t.items():
            if element == b:
                return n
            if element == -b:
                return "−" + n
        return "0" if not element.teile else str(element)
    return pd.DataFrame({n2: {n1: name(a * b - b * a) for n1, a in t.items()} for n2, b in t.items()}).rename_axis("[Zeile, Spalte]")
